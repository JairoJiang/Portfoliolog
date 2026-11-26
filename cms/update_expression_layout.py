import datetime
import hashlib
import json
import re
import sqlite3
from pathlib import Path
import server

source = Path('D:/文档/WorkLearn/表达输出.md')
text = source.read_text(encoding='utf-8-sig')
headings = list(re.finditer(r'^## (Oct|Nov)\.?\s+(\d+)\s*$', text, re.M))
images = {}
for asset in source.parent.rglob('*'):
    if asset.is_file() and asset.suffix.lower() in ['.jpg', '.png', '.jpeg']:
        images.setdefault(asset.name, asset)
backup = server.DATA / 'backups' / ('expression-layout-' + datetime.datetime.now().strftime('%Y%m%d-%H%M%S'))
backup.mkdir(parents=True)
with server.connect() as connection, sqlite3.connect(backup / 'content.sqlite3') as destination:
    connection.backup(destination)
count = 0
for position, heading in enumerate(headings):
    date = f"2026-{'10' if heading[1]=='Oct' else '11'}-{int(heading[2]):02d}"
    section = text[heading.end():headings[position+1].start() if position+1<len(headings) else len(text)]
    names = re.findall(r'!\[\[([^\]|]+)(?:\|[^\]]*)?\]\]', section)
    urls = []
    for name in names:
        asset = images[name]
        url = '/images/expressions/' + hashlib.sha256(asset.read_bytes()).hexdigest()[:20] + asset.suffix.lower()
        assert (server.ROOT / 'public' / url.lstrip('/')).is_file(), url
        urls.append(url)
    with server.connect() as connection:
        row = connection.execute('SELECT * FROM documents WHERE collection=? AND filename=?', ('essays', f'expression-{date}.md')).fetchone()
        if not row:
            raise RuntimeError('Missing imported document ' + date)
        metadata = json.loads(row['metadata'])
        metadata['tags'] = ['个人成长']
        metadata['hideDetailCover'] = True
        body = re.sub(r'!\[[^\]]*\]\(/images/expressions/[^)]+\)', '', row['body']).strip()
        body += ''.join(f'\n\n![原文配图 {number+1}]({url})' for number, url in enumerate(urls))
        target = server.ROOT / 'src/content/essays' / row['filename']
        relative = target.relative_to(server.ROOT).as_posix()
        tracked = connection.execute('SELECT digest FROM exports WHERE path=?', (relative,)).fetchone()
        if target.exists() and (not tracked or hashlib.sha256(target.read_bytes()).hexdigest() != tracked['digest']):
            raise RuntimeError('External edit conflict: ' + relative)
        connection.execute('INSERT INTO history(document_id,metadata,body,saved) VALUES (?,?,?,?)', (row['id'], row['metadata'], row['body'], datetime.datetime.now().isoformat()))
        connection.execute('UPDATE documents SET metadata=?,body=?,revision=revision+1 WHERE id=?', (json.dumps(metadata, ensure_ascii=False), body, row['id']))
        if not metadata.get('draft'):
            if target.exists():
                (backup / row['filename']).write_bytes(target.read_bytes())
            target.write_text('---\n'+server.yaml.safe_dump(metadata, allow_unicode=True, sort_keys=False)+'---\n\n'+body+'\n', encoding='utf-8')
            connection.execute('INSERT OR REPLACE INTO exports VALUES (?,?)', (relative, hashlib.sha256(target.read_bytes()).hexdigest()))
        count += 1
print(f'Updated {count} documents; preserved titles and prose; backed up database and source files.')
