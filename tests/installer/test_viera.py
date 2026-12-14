"""Panasonic Viera capability (neosetup/viera.py): the per-TV store + bridge, the start-page/init.json serving, the
single-TV HTTP allow-list with the one accepted app-container host, and the forwarding DNS server. Only our own files
are served, only to the configured TV, and only one dead hostname is answered; everything else is forwarded unchanged."""
import json
import os
import socket
import struct
import tempfile
import unittest

import helpers as H  # noqa: F401  (sys.path + isolated settings folder)
from neosetup import viera


SETUP = '{"server":"demo","token":"SECRET-TOKEN"}'
TV_IP = '192.168.100.50'                         # a private address; tests connect via loopback, which is always allowed


def http(port, target, method='GET', host='127.0.0.1', body=b'', extra=b''):
    req = method.encode() + b' ' + target + b' HTTP/1.1\r\nHost: ' + host.encode() + b'\r\n'
    if body:
        req += b'Content-Length: ' + str(len(body)).encode() + b'\r\n'
    req += b'Connection: close\r\n' + extra + b'\r\n' + body
    s = socket.create_connection(('127.0.0.1', port), timeout=3)
    try:
        s.sendall(req)
        out = b''
        while True:
            try: chunk = s.recv(65536)
            except socket.timeout: break
            if not chunk: break
            out += chunk
        return out
    finally:
        s.close()


def status(resp):
    try: return int(resp.split(b' ', 2)[1])
    except (IndexError, ValueError): return None


def split_body(resp):
    return resp.split(b'\r\n\r\n', 1)[1] if b'\r\n\r\n' in resp else b''


class Store(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp()
        self.path = os.path.join(self.dir, 'sub', 'viera-store.json')

    def test_write_read_delete(self):
        st = viera.VieraStore(self.path, SETUP)
        self.assertTrue(st.write('settings.json', '{"a":1}'))
        self.assertEqual(st.read('settings.json'), '{"a":1}')
        st.write('settings.json', None)
        self.assertIsNone(st.read('settings.json'))

    def test_setup_is_read_only(self):
        st = viera.VieraStore(self.path, SETUP)
        self.assertEqual(st.read('setup.json'), SETUP)
        self.assertFalse(st.write('setup.json', 'HACKED'))      # the tokens file can never be overwritten via the store
        self.assertEqual(st.read('setup.json'), SETUP)
        self.assertEqual(st.files()['setup.json'], SETUP)       # but it IS offered to the app on load

    def test_rejects_paths(self):
        st = viera.VieraStore(self.path, SETUP)
        for bad in ('../x', 'a/b', '.hidden', ''):
            self.assertFalse(st.write(bad, 'x'))

    def test_persists(self):
        viera.VieraStore(self.path, SETUP).write('k.json', 'v')
        self.assertEqual(viera.VieraStore(self.path, SETUP).read('k.json'), 'v')
        if os.name != 'nt':   # POSIX owner-only mode; Windows has no chmod(0600) equivalent
            self.assertEqual(oct(os.stat(self.path).st_mode & 0o777), '0o600')


class Bridge(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp()
        self.api = viera.VieraApi(viera.VieraStore(os.path.join(self.dir, 's.json'), SETUP), {})

    def call(self, op, args=None):
        body = json.dumps({'v': 1, 'id': 7, 'op': op, 'args': args or {}}).encode()
        st, obj = self.api.handle('POST', '/pn-bridge', {}, TV_IP, body)
        self.assertEqual(st, 200)
        return obj

    def test_load_has_setup(self):
        env = self.call('store.load')
        self.assertTrue(env['ok'])
        self.assertEqual(env['id'], 7)
        self.assertEqual(env['data']['files']['setup.json'], SETUP)

    def test_write_then_load(self):
        self.assertTrue(self.call('store.write', {'name': 'p.json', 'text': 'hi'})['ok'])
        self.assertEqual(self.call('store.load')['data']['files']['p.json'], 'hi')
        self.assertEqual(self.call('store.read', {'name': 'p.json'})['data']['text'], 'hi')

    def test_write_setup_rejected(self):
        env = self.call('store.write', {'name': 'setup.json', 'text': 'x'})
        self.assertFalse(env['ok'])
        self.assertEqual(env['error']['code'], 'bad_name')

    def test_bad_op(self):
        self.assertEqual(self.call('nope')['error']['code'], 'bad_op')

    def test_path_current(self):
        self.assertEqual(self.call('path.current')['data']['status'], 'satisfied')

    def test_log_sink(self):
        st, raw = self.api.handle('POST', '/r/kc/38', {}, TV_IP, b'x')
        self.assertEqual(st, 204)

    def test_static_falls_through(self):
        self.assertIsNone(self.api.handle('GET', '/app.min.js', {}, TV_IP))


class Build(unittest.TestCase):
    def test_inject_and_read(self):
        d = tempfile.mkdtemp()
        with open(os.path.join(d, 'index.html'), 'w') as f:
            f.write('<html><head><!--PN_NATIVE--></head><body>x</body></html>')
        with open(os.path.join(d, 'app.min.js'), 'w') as f:
            f.write('APP')
        os.makedirs(os.path.join(d, 'loader'))
        with open(os.path.join(d, 'loader', 'boot.js'), 'w') as f:
            f.write('BOOT')
        files, index = viera.read_build(d)
        self.assertIn('/app.min.js', files)
        self.assertEqual(files['/app.min.js'][1], 'application/javascript')
        self.assertIn('/loader/boot.js', files)
        self.assertIsNotNone(index)
        html = viera.inject_native(index.decode(), viera.native('private', {'setup.json': SETUP}))
        self.assertIn('window.PN_NATIVE=', html)
        self.assertIn('tv-viera', html)
        self.assertNotIn('<!--PN_NATIVE-->', html)
        self.assertNotIn('</script', html.split('window.PN_NATIVE=')[1].split(';</script>')[0])  # no raw </ in the JSON


class Server(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp()
        www = os.path.join(self.d, 'www')
        os.makedirs(os.path.join(www, 'loader'))
        with open(os.path.join(www, 'index.html'), 'w') as f:
            f.write('<html><head><!--PN_NATIVE--></head><body>home</body></html>')
        with open(os.path.join(www, 'app.min.js'), 'w') as f:
            f.write('APPJS')
        self.srv = viera.VieraServer(www, SETUP, 'private', TV_IP, '127.0.0.1', '127.0.0.1',
                                     os.path.join(self.d, 'store.json'), http_port=0, dns_port=0)
        self.srv.http.start()                        # HTTP only for these tests; DNS tested separately
        self.port = self.srv.http.port

    def tearDown(self):
        self.srv.http.stop()

    def test_host_accepted(self):
        r = http(self.port, b'/init.json', host=viera.VIERA_HOST)
        self.assertEqual(status(r), 200)
        self.assertEqual(json.loads(split_body(r))['mode'], 'key')

    def test_foreign_host_rejected(self):
        self.assertEqual(status(http(self.port, b'/init.json', host='evil.example.com')), 403)

    def test_start_page_injected(self):
        r = http(self.port, b'/panasonic.html-vod_h264_pd,live_h264_hls_sb', host=viera.VIERA_HOST)
        self.assertEqual(status(r), 200)
        self.assertIn(b'window.PN_NATIVE=', split_body(r))

    def test_static_served(self):
        r = http(self.port, b'/app.min.js', host=viera.VIERA_HOST)
        self.assertEqual(status(r), 200)
        self.assertEqual(split_body(r), b'APPJS')

    def test_bridge_load(self):
        body = json.dumps({'v': 1, 'id': 1, 'op': 'store.load'}).encode()
        r = http(self.port, b'/pn-bridge', method='POST', host=viera.VIERA_HOST, body=body)
        self.assertEqual(status(r), 200)
        self.assertEqual(json.loads(split_body(r))['data']['files']['setup.json'], SETUP)

    def test_unknown_404(self):
        self.assertEqual(status(http(self.port, b'/nope.bin', host=viera.VIERA_HOST)), 404)


class Dns(unittest.TestCase):
    def setUp(self):
        # a fake upstream resolver: answers any query with A 9.9.9.9 so we can prove forwarding happened
        self.up = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.up.bind(('127.0.0.1', 0))
        self.up_port = self.up.getsockname()[1]
        self._run = True
        import threading
        self.t = threading.Thread(target=self._upstream, daemon=True)
        self.t.start()
        self.dns = viera.VieraDns('203.0.113.7', ('127.0.0.1', self.up_port), port=0, bind='127.0.0.1')
        self.dns.start()

    def tearDown(self):
        self.dns.stop()
        self._run = False
        self.up.close()

    def _upstream(self):
        while self._run:
            try:
                pkt, addr = self.up.recvfrom(4096)
            except OSError:
                break
            _n, _q, end = viera._qname(pkt)
            self.up.sendto(viera._a_answer(pkt, end, '9.9.9.9'), addr)

    def query(self, name, qtype=1):
        pkt = b'\xab\xcd\x01\x00\x00\x01\x00\x00\x00\x00\x00\x00'
        for part in name.split('.'):
            pkt += bytes([len(part)]) + part.encode()
        pkt += b'\x00' + struct.pack('>HH', qtype, 1)
        c = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        c.settimeout(3)
        c.sendto(pkt, ('127.0.0.1', self.dns.port))
        reply, _ = c.recvfrom(4096)
        c.close()
        return reply

    def _answer_ip(self, reply):
        return socket.inet_ntoa(reply[-4:])

    def test_hijack_a(self):
        self.assertEqual(self._answer_ip(self.query(viera.VIERA_HOST, 1)), '203.0.113.7')

    def test_hijack_aaaa_empty(self):
        reply = self.query(viera.VIERA_HOST, 28)
        self.assertEqual(struct.unpack('>H', reply[6:8])[0], 0)       # ANCOUNT == 0 (no IPv6 answer)

    def test_other_forwarded(self):
        self.assertEqual(self._answer_ip(self.query('example.com', 1)), '9.9.9.9')


if __name__ == '__main__':
    unittest.main()
