"""The user-facing Panasonic Viera flow wired on top of the viera.py engine: the new wizard methods (setup.json text
from the signed-in state, TV-address validation, SSDP discovery, state shape, start/stop with ephemeral ports), the
web-UI action wiring, and the root autostart generator (vieraservice.py). Everything deterministic and offline."""
import json
import os
import shutil
import socket
import struct
import tempfile
import unittest

import helpers as H
import test_webui
from neosetup import netutil, service, viera, vieraservice
from neosetup.plextv import PlexTV
from neosetup.wizard import Wizard, StepError

GDM = [{'machineIdentifier': H.MID, 'address': '192.0.2.20', 'port': 32400, 'name': 'Home Server'}]

SSDP_VIERA = (b'HTTP/1.1 200 OK\r\nCACHE-CONTROL: max-age=1800\r\n'
              b'LOCATION: http://192.168.1.77:55000/dmr/ddd.xml\r\n'
              b'SERVER: Linux/4.9 UPnP/1.0 Panasonic-VIERA/1.0\r\n'
              b'ST: urn:schemas-upnp-org:device:MediaRenderer:1\r\nUSN: uuid:4d-77\r\n\r\n')
SSDP_ROUTER = (b'HTTP/1.1 200 OK\r\nLOCATION: http://192.168.1.1:49000/igd.xml\r\n'
               b'SERVER: FRITZ!Box UPnP/1.0\r\nST: urn:schemas-upnp-org:device:InternetGatewayDevice:1\r\n\r\n')


def http(port, target, method='GET', host='127.0.0.1', body=b''):
    req = method.encode() + b' ' + target + b' HTTP/1.1\r\nHost: ' + host.encode() + b'\r\n'
    if body: req += b'Content-Length: ' + str(len(body)).encode() + b'\r\n'
    req += b'Connection: close\r\n\r\n' + body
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


def built_www():
    """A tiny built tv-viera dir (index.html with the PN_NATIVE marker + one static file + a loader file)."""
    d = tempfile.mkdtemp()
    os.makedirs(os.path.join(d, 'loader'))
    with open(os.path.join(d, 'index.html'), 'w') as f:
        f.write('<html><head><!--PN_NATIVE--></head><body>home</body></html>')
    with open(os.path.join(d, 'app.min.js'), 'w') as f: f.write('APPJS')
    with open(os.path.join(d, 'loader', 'boot.js'), 'w') as f: f.write('BOOT')
    return d


class Parsing(unittest.TestCase):
    def test_parse_ssdp_panasonic(self):
        self.assertEqual(netutil.parse_ssdp(SSDP_VIERA, '192.168.1.77'), '192.168.1.77')

    def test_parse_ssdp_non_panasonic(self):
        self.assertIsNone(netutil.parse_ssdp(SSDP_ROUTER, '192.168.1.1'))

    def test_parse_ssdp_public_sender_ignored(self):
        self.assertIsNone(netutil.parse_ssdp(SSDP_VIERA, '8.8.8.8'))

    def test_upstream_dns(self):
        d = tempfile.mkdtemp()
        p = os.path.join(d, 'resolv.conf')
        with open(p, 'w') as f: f.write('nameserver 127.0.0.53\nnameserver 192.168.0.1\n')
        self.assertEqual(netutil.upstream_dns(p), '192.168.0.1')      # first non-loopback preferred
        with open(p, 'w') as f: f.write('nameserver 127.0.0.53\n')
        self.assertEqual(netutil.upstream_dns(p), '127.0.0.53')       # loopback only -> fall back to it
        self.assertIsNone(netutil.upstream_dns(os.path.join(d, 'nope')))


class WizardFlow(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp()
        self.www = built_www()
        self.fetch = H.FakeFetch(after=2)
        self.pms = H.FakePMS()
        self.w = Wizard(H.base_entries, prefs={}, plextv_factory=lambda cid: PlexTV(cid, fetch=self.fetch),
                        http_get=self.pms, gdm=lambda: GDM, lan_ip=lambda towards: '192.0.2.10',
                        sync_port=0, update_port=0, settings_file=os.path.join(self.dir, 's.json'),
                        viera_www=self.www, viera_upstream='127.0.0.1', viera_store_file=os.path.join(self.dir, 'vstore.json'),
                        viera_factory=lambda *a, **k: viera.VieraServer(*a, http_port=0, dns_port=0, **k),
                        ssdp=lambda: ['192.168.1.77', '8.8.8.8', '192.168.1.77'])

    def tearDown(self):
        self.w.shutdown()
        shutil.rmtree(self.dir, ignore_errors=True)
        shutil.rmtree(self.www, ignore_errors=True)

    def login_choose(self):
        self.w.login_start('auth'); self.w.login_poll(); self.w.login_poll()
        self.w.choose_server(H.MID)
        self.w.set_profiles([1, 2])

    def test_setup_text_needs_server(self):
        self.assertRaises(StepError, self.w.viera_setup_text)   # not logged in / no server

    def test_setup_text_from_signed_in_state(self):
        self.login_choose()
        cfg = json.loads(self.w.viera_setup_text())
        self.assertEqual(cfg['kind'], 'plexneo-setup')
        self.assertEqual(cfg['server']['machineIdentifier'], H.MID)
        self.assertEqual(cfg['server']['uris'], ['http://192.0.2.20:32400'])
        self.assertEqual(dict((p['title'], p['token']) for p in cfg['profiles']),
                         {'Owner': H.OWNER_TOK, 'Kid': H.KID_TOK})
        self.assertNotIn(H.FRIEND_TOK, json.dumps(cfg))          # friends never on the TV
        self.assertNotIn(H.ACCOUNT_TOK, json.dumps(cfg))

    def test_tv_validation_several_and_public(self):
        self.assertEqual(self.w.viera_set_tv('192.168.1.50, 192.168.1.51'), ['192.168.1.50', '192.168.1.51'])
        self.assertEqual(self.w.viera_set_tv(['192.168.1.60', '192.168.1.60', '10.0.0.4']), ['192.168.1.60', '10.0.0.4'])
        self.assertRaises(StepError, self.w.viera_set_tv, '8.8.8.8')
        self.assertRaises(StepError, self.w.viera_set_tv, 'tv.local')
        self.assertRaises(StepError, self.w.viera_set_tv, ['192.168.1.9', '1.2.3.4'])
        self.assertRaises(StepError, self.w.viera_set_tv, 5)

    def test_discover_filters_and_prefills(self):
        found = self.w.viera_discover()
        self.assertEqual(found, ['192.168.1.77'])               # public dropped, deduped
        self.assertEqual(self.w.viera_discovered, ['192.168.1.77'])
        self.assertEqual(self.w.viera_tv, ['192.168.1.77'])     # pre-filled because nothing was set
        self.w.viera_set_tv('192.168.1.50')
        self.w.ssdp = lambda: ['192.168.1.99']
        self.w.viera_discover()
        self.assertEqual(self.w.viera_tv, ['192.168.1.50'])     # not overwritten once set

    def test_discover_never_raises_on_no_network(self):
        self.w.ssdp = lambda: (_ for _ in ()).throw(OSError('no multicast route'))
        self.assertEqual(self.w.viera_discover(), [])

    def test_state_shape(self):
        st = self.w.viera_state()
        self.assertTrue(st['experimental'])
        self.assertEqual(st['host'], viera.VIERA_HOST)
        self.assertFalse(st['configured'])                      # no server yet
        self.assertFalse(st['running'])
        self.assertTrue(st['build'])
        self.assertIn('service', st)
        self.login_choose()
        self.assertTrue(self.w.viera_state()['configured'])

    def test_start_requires_tv_and_build(self):
        self.login_choose()
        self.assertRaises(StepError, self.w.viera_start)        # no TV address -> no_tv
        self.w.viera_set_tv('192.168.1.50')
        self.w.viera_www = tempfile.mkdtemp()                   # empty dir -> no_build
        with self.assertRaises(StepError) as c: self.w.viera_start()
        self.assertEqual(c.exception.code, 'no_build')

    def test_start_serves_setup_to_tv_then_stop(self):
        self.login_choose()
        self.w.viera_set_tv('192.168.1.50')
        st = self.w.viera_start()
        self.assertTrue(st['running'])
        self.assertEqual(st['ownIp'], '192.0.2.10')
        self.assertTrue(self.w.viera.running)
        # the engine serves our setup.json (tokens) over the single-TV HTTP server (loopback is always allowed)
        port = self.w.viera.http.port
        body = json.dumps({'v': 1, 'id': 1, 'op': 'store.load'}).encode()
        r = http(port, b'/pn-bridge', method='POST', host=viera.VIERA_HOST, body=body)
        files = json.loads(r.split(b'\r\n\r\n', 1)[1])['data']['files']
        self.assertEqual(json.loads(files['setup.json'])['server']['machineIdentifier'], H.MID)
        self.assertEqual(http(port, b'/init.json', host=viera.VIERA_HOST).split(b' ', 2)[1], b'200')
        self.w.viera_stop()
        self.assertFalse(self.w.viera_state()['running'])

    def test_shutdown_stops_viera(self):
        self.login_choose()
        self.w.viera_set_tv('192.168.1.50')
        self.w.viera_start()
        self.w.shutdown()
        self.assertIsNone(self.w.viera)


class Autostart(unittest.TestCase):
    """vieraservice.py: generate the root autostart unit + config, show the sudo command, remove again. No root used."""
    def ctx(self, platform):
        d = tempfile.mkdtemp()
        return service.Ctx(platform=platform, home=d, env={'PLEXNEO_SETUP_DIR': d})

    def cfg(self):
        return {'tvIps': ['192.168.1.50'], 'www': '/opt/app/dist/tv-viera/private', 'ownIp': '192.168.1.10',
                'upstream': '192.168.1.1', 'brand': 'private', 'setupText': '{"token":"SECRET-TOKEN"}'}

    def test_make_config_validation(self):
        self.assertRaises(ValueError, vieraservice.make_config, {'tvIps': [], 'www': 'x', 'ownIp': 'x', 'upstream': 'x', 'brand': 'x', 'setupText': 'x', 'store': 's'})
        full = vieraservice.make_config(dict(self.cfg(), store='/s/viera-store.json'))
        self.assertEqual(full['kind'], 'plexneo-viera-daemon')
        self.assertEqual(full['screen'], '1280x720')

    def test_prepare_writes_config_and_unit_mac(self):
        ctx = self.ctx('darwin')
        st = vieraservice.prepare(ctx, self.cfg())
        self.assertTrue(st['supported'] and st['prepared'])
        self.assertFalse(st['installed'])                       # the system copy is only made by the sudo command
        self.assertTrue(st['systemPath'].endswith('.plist'))
        self.assertIn('launchctl bootstrap system', st['commands']['install'])
        # the config holds the tokens and must be owner-only (POSIX; Windows has no chmod(0600) equivalent)
        if os.name != 'nt':
            self.assertEqual(oct(os.stat(st['configPath']).st_mode & 0o777), '0o600')
        back = vieraservice.read_config(st['configPath'])
        self.assertEqual(back['tvIps'], ['192.168.1.50'])
        self.assertIn('SECRET-TOKEN', back['setupText'])
        with open(st['unitPath'], 'rb') as f: plist = f.read()
        self.assertIn(b'--viera-daemon', plist)
        self.assertIn(st['configPath'].encode(), plist)
        vieraservice.remove(ctx)
        self.assertFalse(vieraservice.status(ctx)['prepared'])

    def test_prepare_writes_unit_linux(self):
        ctx = self.ctx('linux')
        st = vieraservice.prepare(ctx, self.cfg())
        self.assertTrue(st['systemPath'].endswith('.service'))
        self.assertIn('systemctl enable --now', st['commands']['install'])
        with open(st['unitPath'], encoding='utf-8') as f: unit = f.read()
        self.assertIn('User=root', unit)                        # ports 53/80 need root
        self.assertIn('--viera-daemon', unit)
        self.assertIn('ExecStart=', unit)

    def test_windows_unsupported(self):
        st = vieraservice.status(self.ctx('win32'))
        self.assertFalse(st['supported'])
        self.assertEqual(st['commands'], {})

    def test_run_daemon_bad_config(self):
        self.assertEqual(vieraservice.run_daemon(os.path.join(tempfile.mkdtemp(), 'nope.json')), 2)


class WebWiring(test_webui.Base):
    """The /api/viera_* actions over real HTTP, and the viera state in public_state() (never any token)."""
    def setUp(self):
        test_webui.Base.setUp(self)
        self.www = built_www()
        self.w.viera_www = self.www
        self.w.viera_upstream = '127.0.0.1'
        self.w.viera_store_file = os.path.join(self.dir, 'vstore.json')
        self.w.viera_factory = lambda *a, **k: viera.VieraServer(*a, http_port=0, dns_port=0, **k)
        self.w.ssdp = lambda: ['192.168.5.9', '9.9.9.9']
        self.w.lan_ip = lambda towards: '192.0.2.10'
        self.w._service_ctx = service.Ctx(platform='linux', home=self.dir, env=dict(os.environ, PLEXNEO_SETUP_DIR=self.dir))

    def tearDown(self):
        test_webui.Base.tearDown(self)
        shutil.rmtree(self.www, ignore_errors=True)

    def ready(self):
        self.login()
        self.ok('choose_server', {'id': H.MID})
        self.ok('profiles', {'ids': [1, 2]})

    def test_actions_wired(self):
        self.ready()
        st = self.ok('state')['state']['viera']
        self.assertTrue(st['experimental'] and st['configured'] and st['build'])

        self.assertEqual(self.ok('viera_discover')['result'], ['192.168.5.9'])   # public dropped
        self.assertEqual(self.ok('state')['state']['viera']['tv'], ['192.168.5.9'])

        _, d = self.call('viera_tv', {'addresses': '8.8.8.8'})                    # public refused
        self.assertEqual(d['error'], 'bad_input')
        self.ok('viera_tv', {'addresses': '192.168.5.9, 192.168.5.10'})
        self.assertEqual(self.ok('state')['state']['viera']['tv'], ['192.168.5.9', '192.168.5.10'])

        d = self.ok('viera_start')
        self.assertTrue(d['state']['viera']['running'])
        self.assertEqual(d['state']['viera']['ownIp'], '192.0.2.10')
        d = self.ok('viera_stop')
        self.assertFalse(d['state']['viera']['running'])

    def test_autostart_action(self):
        self.ready()
        self.ok('viera_tv', {'addresses': '192.168.5.9'})
        d = self.ok('viera_autostart', {'enable': True})
        sv = d['state']['viera']['service']
        self.assertTrue(sv['prepared'])
        self.assertIn('systemctl', sv['commands']['install'])
        d = self.ok('viera_autostart', {'enable': False})
        self.assertFalse(d['state']['viera']['service']['prepared'])

    def test_no_tokens_in_viera_responses(self):
        self.ready()
        self.ok('viera_tv', {'addresses': '192.168.5.9'})
        self.ok('viera_start')
        self.ok('viera_autostart', {'enable': True})           # writes tokens to a 0600 file, never to the response
        self.ok('state')
        for body in self.seen:
            for tok in (H.OWNER_TOK, H.KID_TOK, H.FRIEND_TOK, H.ACCOUNT_TOK):
                self.assertNotIn(tok.encode(), body)


if __name__ == '__main__':
    unittest.main()
