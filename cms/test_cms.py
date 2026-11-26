import importlib.util
import tempfile
import unittest
from pathlib import Path

spec = importlib.util.spec_from_file_location('cms_server', Path(__file__).with_name('server.py'))
server = importlib.util.module_from_spec(spec)
spec.loader.exec_module(server)


class ContentTests(unittest.TestCase):
    def test_plan_validation(self):
        payload = {'collection': 'now', 'metadata': {'title': '计划', 'slug': 'now', 'translationKey': 'now', 'lang': 'zh', 'date': '2026-11-23', 'plans': [{'title': '阅读', 'completed': 2, 'target': 10}]}, 'body': ''}
        server.validate(payload)
        payload['metadata']['plans'][0]['target'] = 0
        with self.assertRaises(ValueError):
            server.validate(payload)

    def test_engagement_duplicate_events(self):
        import sqlite3
        connection = sqlite3.connect(':memory:')
        schema = Path(__file__).resolve().parent.parent / 'services/engagement/schema.sql'
        connection.executescript(schema.read_text(encoding='utf-8'))
        for visitor in ['reader-one', 'reader-one', 'reader-two']:
            connection.execute('INSERT OR IGNORE INTO events VALUES (?,?,?)', ('essays:test', visitor, 'like'))
        self.assertEqual(connection.execute('SELECT COUNT(*) FROM events').fetchone()[0], 2)
        connection.close()

    def test_save_history_drafts_and_conflict(self):
        with tempfile.TemporaryDirectory(dir=server.DATA) as temporary:
            server.ROOT = Path(temporary)
            server.DATA = server.ROOT / '.cms'
            server.DATA.mkdir()
            server.DATABASE = server.DATA / 'test.sqlite3'
            (server.ROOT / 'src/content').mkdir(parents=True)
            server.initialize()
            payload = {'collection': 'essays', 'metadata': {'title': '测试', 'slug': 'test', 'translationKey': 'test', 'lang': 'zh', 'date': '2026-11-22', 'draft': True}, 'body': '测试正文'}
            identity = server.save(payload)
            server.export_content()
            self.assertEqual(list((server.ROOT / 'src/content').rglob('*.md')), [])
            payload.update(id=identity, revision=1)
            payload['metadata']['draft'] = False
            server.save(payload)
            with self.assertRaises(ValueError):
                server.save(payload)
            server.export_content()
            output = next((server.ROOT / 'src/content').rglob('*.md'))
            self.assertIn('测试正文', output.read_text(encoding='utf-8'))
            with server.connect() as connection:
                self.assertEqual(connection.execute('SELECT COUNT(*) FROM history').fetchone()[0], 1)
            output.write_text('external edit', encoding='utf-8')
            with self.assertRaises(ValueError):
                server.export_content()


if __name__ == '__main__':
    unittest.main()
