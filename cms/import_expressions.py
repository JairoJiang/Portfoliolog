import datetime
import hashlib
import json
from pathlib import Path
import re
import shutil
import sqlite3
import server

SOURCE = Path('D:/文档/WorkLearn/表达输出.md')
text = SOURCE.read_text(encoding='utf-8-sig')
headings = list(re.finditer(r'^## (Oct|Nov)\.?\s+(\d+)\s*$', text, re.M))
references = set(re.findall(r'!\[\[([^\]|]+)(?:\|[^\]]*)?\]\]', text))
index = {}
for asset in SOURCE.parent.rglob('*'):
    if asset.is_file() and asset.name in references:
        index.setdefault(asset.name, []).append(asset)
missing = references - index.keys()
if missing:
    raise RuntimeError('Missing images: ' + repr(sorted(missing)))
for name, paths in index.items():
    if len({hashlib.sha256(path.read_bytes()).hexdigest() for path in paths}) != 1:
        raise RuntimeError('Ambiguous image: ' + name)
server.initialize()
backup = server.DATA / 'backups' / ('expressions-' + datetime.datetime.now().strftime('%Y%m%d-%H%M%S'))
backup.mkdir(parents=True)
shutil.copy2(SOURCE, backup / 'source.md')
with server.connect() as connection, sqlite3.connect(backup / 'content.sqlite3') as destination:
    connection.backup(destination)
(backup / 'undated-fragments.md').write_text(text[:headings[0].start()].strip(), encoding='utf-8')
assets = server.ROOT / 'public/images/expressions'
assets.mkdir(parents=True, exist_ok=True)
urls = {}
for name, paths in index.items():
    payload = paths[0].read_bytes()
    filename = hashlib.sha256(payload).hexdigest()[:20] + paths[0].suffix.lower()
    target = assets / filename
    if not target.exists():
        shutil.copy2(paths[0], target)
    urls[name] = '/images/expressions/' + filename
report = []
for position, heading in enumerate(headings):
    date = f"2026-{'10' if heading[1]=='Oct' else '11'}-{int(heading[2]):02d}"
    body = text[heading.end():headings[position+1].start() if position+1<len(headings) else len(text)].strip()
    embeds = re.findall(r'!\[\[([^\]|]+)(?:\|[^\]]*)?\]\]', body)
    cover = urls[embeds[0]] if embeds else ''
    if embeds:
        body = re.sub(r'!\[\[' + re.escape(embeds[0]) + r'(?:\|[^\]]*)?\]\]', '', body, count=1)
    body = re.sub(r'!\[\[([^\]|]+)(?:\|[^\]]*)?\]\]', lambda match: f'![原文配图]({urls[match[1]]})', body).strip()
    first = next((line.strip() for line in body.splitlines() if line.strip()), '')
    metadata = {'title': f'朋友圈随笔 · {date}', 'slug': f'expression-{date}', 'translationKey': f'expression-{date}', 'lang': 'zh', 'date': date, 'description': first[:100], 'category': '朋友圈随笔', 'tags': ['朋友圈', '表达输出'], 'draft': False, 'featured': False, 'cover': cover, 'sourceDateHeading': heading[0].strip(), 'dateYearBasis': '2026 inferred from attached image filenames'}
    filename = f'expression-{date}.md'
    relative = 'src/content/essays/' + filename
    target = server.ROOT / relative
    with server.connect() as connection:
        exists = connection.execute('SELECT id FROM documents WHERE collection=? AND filename=?', ('essays', filename)).fetchone()
        if exists:
            report.append({'date': date, 'status': 'already imported'})
            continue
        if target.exists():
            raise RuntimeError('Existing file: ' + str(target))
        server.validate({'collection': 'essays', 'metadata': metadata, 'body': body})
        serialized = '---\n' + server.yaml.safe_dump(metadata, allow_unicode=True, sort_keys=False) + '---\n\n' + body + '\n'
        target.write_text(serialized, encoding='utf-8')
        connection.execute('INSERT INTO documents(collection,filename,metadata,body) VALUES (?,?,?,?)', ('essays', filename, json.dumps(metadata, ensure_ascii=False), body))
        connection.execute('INSERT INTO exports(path,digest) VALUES (?,?)', (relative, hashlib.sha256(target.read_bytes()).hexdigest()))
        report.append({'date': date, 'status': 'imported', 'images': len(embeds), 'cover': cover})
(backup / 'report.json').write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf-8')
print(json.dumps({'articles': len(headings), 'images': len(urls), 'imported': sum(item['status']=='imported' for item in report), 'withCover': sum(bool(item.get('cover')) for item in report), 'backup': str(backup)}, ensure_ascii=False))
