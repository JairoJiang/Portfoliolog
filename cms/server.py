import datetime
import hashlib
import json
import os
from pathlib import Path
import re
import secrets
import shutil
import sqlite3
import subprocess
import sys
import threading
import socket
sys.path.insert(0, str(Path(__file__).resolve().parent))
import auth
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / '.cms'
DATA.mkdir(exist_ok=True)
sys.path.insert(0, str(DATA / 'vendor'))
import yaml

GROUPS = ['essays', 'projects', 'books', 'notes', 'knowledge', 'about', 'now']
TOKEN = secrets.token_urlsafe(32)
PORT = int(os.environ.get('CMS_PORT', '4322'))
ORIGIN = f'http://127.0.0.1:{PORT}'
DATABASE = DATA / 'content.sqlite3'
WRITE_LOCK = threading.Lock()


def find_node():
    candidates = [os.environ.get('CMS_NODE_PATH'), shutil.which('node')]
    if os.name == 'nt':
        candidates.append(str(Path.home() / '.cache/codex-runtimes/codex-primary-runtime/dependencies/node/bin/node.exe'))
        candidates.append(str(Path(os.environ.get('ProgramFiles', 'C:/Program Files')) / 'nodejs/node.exe'))
    else:
        candidates.extend(['/opt/homebrew/bin/node', '/usr/local/bin/node'])
    for candidate in candidates:
        if candidate and Path(candidate).is_file():
            return candidate
    raise ValueError('未找到 Node.js。请安装 Node.js 24，或设置 CMS_NODE_PATH 为 node 程序完整路径后重启后台。')


class ClosingConnection(sqlite3.Connection):
    def __exit__(self, *arguments):
        try:
            return super().__exit__(*arguments)
        finally:
            self.close()


def connect():
    connection = sqlite3.connect(DATABASE, factory=ClosingConnection)
    connection.row_factory = sqlite3.Row
    return connection


def initialize():
    with connect() as connection:
        connection.executescript('CREATE TABLE IF NOT EXISTS documents (id INTEGER PRIMARY KEY, collection TEXT NOT NULL, filename TEXT NOT NULL, metadata TEXT NOT NULL, body TEXT NOT NULL, revision INTEGER NOT NULL DEFAULT 1, UNIQUE(collection,filename)); CREATE TABLE IF NOT EXISTS history (id INTEGER PRIMARY KEY, document_id INTEGER, metadata TEXT, body TEXT, saved TEXT); CREATE TABLE IF NOT EXISTS exports (path TEXT PRIMARY KEY, digest TEXT NOT NULL);')
        if connection.execute('SELECT COUNT(*) FROM documents').fetchone()[0]:
            return
        for group in GROUPS:
            for source in (ROOT / 'src/content' / group).glob('*.md'):
                parts = source.read_text(encoding='utf-8-sig').split('---', 2)
                if len(parts) != 3:
                    continue
                metadata = yaml.safe_load(parts[1])
                connection.execute('INSERT INTO documents(collection,filename,metadata,body) VALUES (?,?,?,?)', (group, source.name, json.dumps(metadata, ensure_ascii=False, default=str), parts[2].strip()))
                relative = source.relative_to(ROOT).as_posix()
                connection.execute('INSERT OR REPLACE INTO exports VALUES (?,?)', (relative, hashlib.sha256(source.read_bytes()).hexdigest()))


def validate(payload):
    metadata = payload['metadata']
    if payload['collection'] not in GROUPS:
        raise ValueError('未知内容栏目')
    for key in ['title', 'slug', 'translationKey', 'date', 'lang']:
        if not isinstance(metadata.get(key), str) or not metadata[key].strip():
            raise ValueError(f'请填写 {key}')
    if metadata['lang'] not in ['zh', 'en'] or not re.fullmatch('[a-z0-9]+(?:-[a-z0-9]+)*', metadata['slug']):
        raise ValueError('语言必须为 zh/en，网址标识只能使用小写字母、数字和短横线')
    datetime.date.fromisoformat(metadata['date'])
    for key in ['draft', 'featured']:
        if not isinstance(metadata.get(key, False), bool):
            raise ValueError(f'{key} 必须为布尔值')
    for key in ['tags', 'techStack']:
        if key in metadata and (not isinstance(metadata[key], list) or not all(isinstance(value, str) for value in metadata[key])):
            raise ValueError(f'{key} 必须为文字列表')
    skills = metadata.get('skills', [])
    if not isinstance(skills, list) or len(skills) > 50:
        raise ValueError('技能列表最多 50 项')
    for skill in skills:
        if not isinstance(skill, dict) or not isinstance(skill.get('name'), str) or not 1 <= len(skill['name'].strip()) <= 50 or not isinstance(skill.get('lit'), bool):
            raise ValueError('技能需要名称和点亮状态')
    for plan in metadata.get('plans', []):
        if not isinstance(plan, dict) or not isinstance(plan.get('title'), str) or not plan['title'].strip():
            raise ValueError('请填写计划名称')
        for key in ['completed', 'target']:
            value = plan.get(key)
            if isinstance(value, bool) or not isinstance(value, (int, float)) or not __import__('math').isfinite(value) or value < 0 or (key == 'target' and value == 0):
                raise ValueError('计划完成量须为非负数，目标须大于零')
    if not isinstance(payload.get('body'), str):
        raise ValueError('正文必须为文本')


def save(payload):
    validate(payload)
    with connect() as connection:
        for row in connection.execute('SELECT * FROM documents WHERE collection=?', (payload['collection'],)):
            metadata = json.loads(row['metadata'])
            if row['id'] != payload.get('id') and metadata['lang'] == payload['metadata']['lang'] and (metadata['slug'] == payload['metadata']['slug'] or metadata['translationKey'] == payload['metadata']['translationKey']):
                raise ValueError('同一栏目和语言中，网址标识和翻译关联标识不能重复')
        serialized = json.dumps(payload['metadata'], ensure_ascii=False)
        if payload.get('id'):
            old = connection.execute('SELECT * FROM documents WHERE id=?', (payload['id'],)).fetchone()
            if not old or old['revision'] != payload.get('revision'):
                raise ValueError('内容已在其他标签页更新，请刷新后重试')
            if old['collection'] != payload['collection']:
                raise ValueError('已有内容不能更改栏目')
            connection.execute('INSERT INTO history(document_id,metadata,body,saved) VALUES (?,?,?,?)', (old['id'], old['metadata'], old['body'], datetime.datetime.now().isoformat()))
            connection.execute('UPDATE documents SET metadata=?,body=?,revision=revision+1 WHERE id=?', (serialized, payload['body'], old['id']))
            return old['id']
        filename = f"cms-{secrets.token_hex(8)}.md"
        return connection.execute('INSERT INTO documents(collection,filename,metadata,body) VALUES (?,?,?,?)', (payload['collection'], filename, serialized, payload['body'])).lastrowid


def export_content():
    with connect() as connection:
        exports = dict(connection.execute('SELECT path,digest FROM exports').fetchall())
        for relative, digest in exports.items():
            target = ROOT / relative
            if target.exists() and hashlib.sha256(target.read_bytes()).hexdigest() != digest:
                raise ValueError(f'{relative} 在后台之外被修改，请先备份并解决冲突；未覆盖文件')
        backup = DATA / 'backups' / datetime.datetime.now().strftime('%Y%m%d-%H%M%S-%f')
        backup.mkdir(parents=True)
        shutil.copytree(ROOT / 'src/content', backup / 'content')
        with sqlite3.connect(backup / 'content.sqlite3', factory=ClosingConnection) as destination:
            connection.backup(destination)
        for row in connection.execute('SELECT * FROM documents').fetchall():
            metadata = json.loads(row['metadata'])
            target = ROOT / 'src/content' / row['collection'] / row['filename']
            relative = target.relative_to(ROOT).as_posix()
            if metadata.get('draft', False):
                if relative in exports and target.exists():
                    target.unlink()
                connection.execute('DELETE FROM exports WHERE path=?', (relative,))
                continue
            if target.exists() and relative not in exports:
                raise ValueError('发现未跟踪的同名文件，停止导出')
            target.parent.mkdir(parents=True, exist_ok=True)
            content = '---\n' + yaml.safe_dump(metadata, allow_unicode=True, sort_keys=False) + '---\n\n' + row['body'] + '\n'
            temporary = target.with_suffix('.tmp')
            temporary.write_text(content, encoding='utf-8')
            temporary.replace(target)
            connection.execute('INSERT OR REPLACE INTO exports VALUES (?,?)', (relative, hashlib.sha256(target.read_bytes()).hexdigest()))
        return '已备份数据库和原内容，并导出发布内容。草稿仅保留在本地数据库。'


class Handler(BaseHTTPRequestHandler):
    def reply(self, payload, status=200, cookie=None):
        encoded = json.dumps(payload, ensure_ascii=False).encode()
        self.send_response(status)
        self.send_header('Content-Type', 'application/json; charset=utf-8')
        self.send_header('Cache-Control', 'no-store')
        if cookie:
            self.send_header('Set-Cookie', cookie)
        self.end_headers()
        self.wfile.write(encoded)

    def allowed(self):
        return self.headers.get('Host') == f'127.0.0.1:{PORT}'

    def do_GET(self):
        if not self.allowed():
            return self.reply({'error': '无效主机'}, 403)
        path = urlparse(self.path).path
        logged_in = auth.authenticated(self.headers.get('Cookie'))
        if path != '/' and not logged_in:
            return self.reply({'error': '请先登录后台'}, 401)
        if path == '/':
            page = (ROOT / 'cms/index.html').read_text(encoding='utf-8').replace('__TOKEN__', TOKEN)
            if not logged_in:
                setup = not (DATA / 'auth.json').exists()
                page = (ROOT / 'cms/login.html').read_text(encoding='utf-8').replace('__TOKEN__', TOKEN).replace('__TITLE__', '设置后台密码' if setup else '登录后台').replace('__SETUP__', 'true' if setup else 'false').replace('__AUTOCOMPLETE__', 'new-password' if setup else 'current-password')
            self.send_response(200)
            self.send_header('Content-Type', 'text/html; charset=utf-8')
            self.send_header('Cache-Control', 'no-store')
            self.send_header('X-Frame-Options', 'DENY')
            self.end_headers()
            self.wfile.write(page.encode())
        elif path == '/api/documents':
            with connect() as connection:
                result = [dict(row) for row in connection.execute('SELECT * FROM documents ORDER BY id DESC')]
                for row in result:
                    row['metadata'] = json.loads(row['metadata'])
                self.reply([row for row in result if not row['metadata'].get('deleted')])
        elif path.startswith('/api/history/'):
            with connect() as connection:
                self.reply([dict(row) for row in connection.execute('SELECT * FROM history WHERE document_id=? ORDER BY id DESC LIMIT 30', (path.split('/')[-1],))])
        else:
            self.reply({'error': '不存在'}, 404)

    def do_POST(self):
        with WRITE_LOCK:
            self.handle_post()

    def handle_post(self):
        if not self.allowed() or self.headers.get('Origin') != ORIGIN or self.headers.get('X-CMS-Token') != TOKEN:
            return self.reply({'error': '请从本机后台操作'}, 403)
        try:
            size = int(self.headers.get('Content-Length', '0'))
            if size > 2_000_000:
                raise ValueError('内容过大')
            payload = json.loads(self.rfile.read(size))
            if self.path in ['/api/login', '/api/setup']:
                session = auth.authenticate(DATA, payload.get('password'), self.path == '/api/setup')
                return self.reply({'message': '登录成功'}, cookie=f'cms_session={session}; HttpOnly; SameSite=Strict; Path=/; Max-Age=28800')
            if not auth.authenticated(self.headers.get('Cookie')):
                return self.reply({'error': '登录已失效，请刷新并登录；请先复制未保存内容'}, 401)
            if self.path == '/api/logout':
                auth.SESSIONS.pop(auth.session_token(self.headers.get('Cookie')), None)
                return self.reply({'message': '已退出'}, cookie='cms_session=; HttpOnly; SameSite=Strict; Path=/; Max-Age=0')
            if self.path == '/api/save':
                self.reply({'id': save(payload), 'message': '已保存到本地数据库'})
            elif self.path == '/api/delete':
                with connect() as connection:
                    row = connection.execute('SELECT * FROM documents WHERE id=?', (payload.get('id'),)).fetchone()
                    if not row or row['revision'] != payload.get('revision'):
                        raise ValueError('内容已发生变化，请刷新后重试')
                    metadata = json.loads(row['metadata'])
                    metadata.update(draft=True, deleted=True)
                    document = dict(row)
                    document['metadata'] = metadata
                save(document)
                export_content()
                self.reply({'message': '内容已移入回收状态；点击构建网站更新静态预览。数据库保留备份。'})
            elif self.path == '/api/export':
                self.reply({'message': export_content()})
            elif self.path == '/api/build':
                node = find_node()
                message = export_content()
                result = subprocess.run([node, str(ROOT / 'node_modules/astro/astro.js'), 'build'], cwd=ROOT, env={**os.environ, 'ASTRO_TELEMETRY_DISABLED': '1'}, capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=180)
                if result.returncode:
                    raise ValueError('构建失败，请安装网站依赖后重试：\n' + (result.stdout + result.stderr)[-6000:])
                self.reply({'message': message + '\n构建成功，dist 可用于部署。'})
            else:
                self.reply({'error': '不存在'}, 404)
        except Exception as error:
            self.reply({'error': str(error)}, 400)


class LocalServer(ThreadingHTTPServer):
    allow_reuse_address = False

    def server_bind(self):
        if hasattr(socket, 'SO_EXCLUSIVEADDRUSE'):
            self.socket.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
        super().server_bind()


if __name__ == '__main__':
    initialize()
    server = LocalServer(('127.0.0.1', PORT), Handler)
    print(f'本地内容后台：{ORIGIN}（保持此窗口打开）', flush=True)
    server.serve_forever()
