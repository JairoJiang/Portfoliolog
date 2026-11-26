import http.client
import json
import tempfile
import threading
import unittest
from pathlib import Path
import server
import auth


class AuthenticationTests(unittest.TestCase):
    def test_login_gate_logout_and_wrong_password(self):
        original = server.DATA
        with tempfile.TemporaryDirectory(dir=original) as temporary:
            server.DATA = Path(temporary)
            instance = server.LocalServer(('127.0.0.1', 0), server.Handler)
            server.PORT = instance.server_port
            server.ORIGIN = f'http://127.0.0.1:{server.PORT}'
            thread = threading.Thread(target=instance.serve_forever, daemon=True)
            thread.start()
            def request(method, path, payload=None, cookie=''):
                connection = http.client.HTTPConnection('127.0.0.1', server.PORT, timeout=5)
                headers = {'Origin': server.ORIGIN, 'X-CMS-Token': server.TOKEN, 'Content-Type': 'application/json', 'Cookie': cookie}
                connection.request(method, path, json.dumps(payload) if payload is not None else None, headers)
                response = connection.getresponse()
                result = (response.status, response.getheader('Set-Cookie'), response.read())
                connection.close()
                return result
            try:
                self.assertEqual(request('GET', '/api/documents')[0], 401)
                self.assertEqual(request('POST', '/api/build', {})[0], 401)
                password = 'test-only-strong-password'
                status, cookie, _ = request('POST', '/api/setup', {'password': password})
                self.assertEqual(status, 200)
                self.assertIn('HttpOnly', cookie)
                self.assertNotIn(password, (server.DATA / 'auth.json').read_text())
                self.assertTrue(auth.authenticated(cookie))
                self.assertEqual(request('POST', '/api/login', {'password': 'wrong-password'})[0], 400)
                self.assertEqual(request('POST', '/api/setup', {'password': password})[0], 400)
                self.assertEqual(request('POST', '/api/logout', {}, cookie)[0], 200)
                self.assertFalse(auth.authenticated(cookie))
                self.assertEqual(request('POST', '/api/login', {'password': password})[0], 200)
            finally:
                instance.shutdown()
                instance.server_close()
                thread.join()
                server.DATA = original
                auth.SESSIONS.clear()
                auth.FAILURES.clear()


if __name__ == '__main__':
    unittest.main()
