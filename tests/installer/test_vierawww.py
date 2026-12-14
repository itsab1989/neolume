"""The Viera web app as a separate release file (neosetup/vierawww.py): where the helper finds it (explicit folder ->
repo checkout -> unpacked copy -> embedded payload -> download), the download checked against SHA256SUMS, the stamp
(version + brand), the strict unpacking, the cleanup that keeps the folder a root daemon serves from, the manual upload
in the page (/api/viera_upload) and `installer/build.py viera-zip`. Offline: every download goes to a fake."""
import hashlib
import http.client
import importlib.util
import io
import json
import os
import shutil
import tempfile
import unittest
import zipfile

import helpers as H
import test_webui
from neosetup import VERSION, brand, service, viera, vieraservice, vierawww, webui
from neosetup.plextv import PlexTV
from neosetup.wizard import Wizard, StepError

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
spec = importlib.util.spec_from_file_location('neobuild_viera', os.path.join(ROOT, 'installer', 'build.py'))
build = importlib.util.module_from_spec(spec)
spec.loader.exec_module(build)

GDM = [{'machineIdentifier': H.MID, 'address': '192.0.2.20', 'port': 32400, 'name': 'Home Server'}]


def stamp(version=None, bid=None, kind='plexneo-viera-www'):
    return json.dumps({'kind': kind, 'schema': 1, 'version': version or VERSION, 'brand': bid or brand.CURRENT['id']}).encode()


def pkg(files=None, version=None, bid=None, raw=None, no_stamp=False):
    """A Viera package zip in memory. raw: extra (ZipInfo|name, data) entries added as they are (unsafe tests)."""
    files = files if files is not None else {'index.html': b'<html>viera</html>', 'app.min.js': b'APP', 'loader/boot.js': b'BOOT'}
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, 'w', zipfile.ZIP_DEFLATED) as z:
        for n, d in sorted(files.items()): z.writestr(n, d)
        if not no_stamp: z.writestr('viera-build.json', stamp(version, bid))
        for n, d in raw or []:
            if isinstance(n, str):               # keep the name exactly (ZipInfo turns "\\" into "/" on Windows)
                zi = zipfile.ZipInfo(n)
                zi.filename = n
                n = zi
            z.writestr(n, d)
    return buf.getvalue()


def sums(entries):
    return ''.join('%s  %s\n' % (hashlib.sha256(d).hexdigest(), n) for n, d in entries).encode()


class FakeRelease(object):
    """Stands in for vierawww.urllib_fetch: serves SHA256SUMS + the package of one release; records the URLs."""
    def __init__(self, data, sums_text=None, missing=()):
        self.data, self.calls, self.missing = data, [], missing
        self.sums = sums_text if sums_text is not None else sums([('other-file.zip', b'x'), (vierawww.zip_name(), data)])

    def __call__(self, url, limit):
        self.calls.append(url)
        name = url.rsplit('/', 1)[1]
        if name in self.missing: raise vierawww.WwwError('viera_not_found', 'HTTP 404')
        if name == 'SHA256SUMS': return self.sums
        if name == vierawww.zip_name(): return self.data
        raise vierawww.WwwError('viera_not_found', 'HTTP 404')


class Unpack(unittest.TestCase):
    def setUp(self):
        self.sd = tempfile.mkdtemp()

    def tearDown(self):
        shutil.rmtree(self.sd, ignore_errors=True)

    def code(self, data):
        with self.assertRaises(vierawww.WwwError) as c: vierawww.install(data, self.sd)
        return c.exception

    def test_install_and_ready(self):
        info = vierawww.install(pkg(), self.sd)
        self.assertEqual(info['dir'], vierawww.version_dir(self.sd))
        self.assertEqual(info['version'], VERSION)
        self.assertEqual(info['sha256'], hashlib.sha256(pkg()).hexdigest())
        with open(os.path.join(info['dir'], 'loader', 'boot.js'), 'rb') as f: self.assertEqual(f.read(), b'BOOT')
        self.assertTrue(vierawww.ready(info['dir']))
        self.assertEqual([n for n in os.listdir(vierawww.root_dir(self.sd))], [VERSION])     # no temp folder left
        vierawww.install(pkg({'index.html': b'new'}), self.sd)                              # same version again: replaced
        with open(os.path.join(info['dir'], 'index.html'), 'rb') as f: self.assertEqual(f.read(), b'new')
        self.assertFalse(os.path.exists(os.path.join(info['dir'], 'app.min.js')))

    def test_stamp_version_and_brand(self):
        e = self.code(pkg(version='0.0.1'))
        self.assertEqual(e.code, 'viera_pkg_version')
        self.assertEqual(e.detail, '0.0.1|' + VERSION)                  # the page says "package X, your program Y"
        self.assertEqual(self.code(pkg(bid='otherbrand')).code, 'viera_pkg_brand')
        self.assertEqual(self.code(pkg(no_stamp=True)).code, 'viera_pkg_bad')
        self.assertEqual(self.code(pkg({'app.min.js': b'x'})).code, 'viera_pkg_bad')       # no index.html
        self.assertEqual(self.code(b'not a zip').code, 'bad_zip')
        self.assertFalse(os.path.isdir(vierawww.version_dir(self.sd)))
        bad = io.BytesIO()
        with zipfile.ZipFile(bad, 'w') as z:
            z.writestr('index.html', b'x'); z.writestr('viera-build.json', stamp(kind='something-else'))
        self.assertEqual(self.code(bad.getvalue()).code, 'viera_pkg_bad')

    def test_unsafe_entries(self):
        names = ['../evil.js', '/abs.js', 'a/../../b', 'C:/x.js', 'a//b', './x', '..\\evil.js', 'a\\..\\..\\b']
        # On Windows zipfile itself turns '\\' into '/' (writing AND reading), so 'loader\\x.js' becomes the harmless
        # 'loader/x.js' there (inside the target folder) - only elsewhere is the raw backslash name refused. The '..\\'
        # variants above are refused everywhere (they become '../' on Windows).
        if os.name != 'nt': names.append('loader\\x.js')
        for n in names:
            self.assertEqual(self.code(pkg(raw=[(n, b'x')])).code, 'unsafe_entry', n)
        link = zipfile.ZipInfo('loader/link')
        link.external_attr = (0o120777 << 16)
        self.assertEqual(self.code(pkg(raw=[(link, b'/etc/passwd')])).code, 'unsafe_entry')
        self.assertEqual(self.code(pkg(raw=[('INDEX.html', b'dup')])).code, 'unsafe_entry')   # case-insensitive duplicate
        self.assertFalse(os.path.isdir(vierawww.version_dir(self.sd)))
        self.assertEqual(os.listdir(vierawww.root_dir(self.sd)) if os.path.isdir(vierawww.root_dir(self.sd)) else [], [])

    def test_limits(self):
        old = vierawww.MAX_FILES, vierawww.MAX_TOTAL
        try:
            vierawww.MAX_FILES = 3
            self.assertEqual(self.code(pkg()).code, 'too_large')        # 4 entries
            vierawww.MAX_FILES = old[0]
            vierawww.MAX_TOTAL = 10
            self.assertEqual(self.code(pkg({'index.html': b'x' * 50})).code, 'too_large')
        finally:
            vierawww.MAX_FILES, vierawww.MAX_TOTAL = old

    def test_cleanup_keeps_referenced(self):
        root = vierawww.root_dir(self.sd)
        for v in ('0.8.0', '0.9.0', '.tmp-left'):
            os.makedirs(os.path.join(root, v))
        vierawww.install(pkg(), self.sd, keep=[os.path.join(root, '0.9.0')])
        self.assertEqual(sorted(os.listdir(root)), sorted(['0.9.0', VERSION]))

    def test_sum_for(self):
        h = 'a' * 64
        txt = 'b' * 64 + '  neolume-setup.pyz\n' + h + '  ' + vierawww.zip_name() + '\n'
        self.assertEqual(vierawww.sum_for(txt, vierawww.zip_name()), h)
        self.assertEqual(vierawww.sum_for(txt.replace(h, h.upper()), vierawww.zip_name()), h)
        self.assertIsNone(vierawww.sum_for(txt, 'x-' + vierawww.zip_name()))
        self.assertIsNone(vierawww.sum_for('garbage\n', vierawww.zip_name()))


class Download(unittest.TestCase):
    def setUp(self):
        self.sd = tempfile.mkdtemp()

    def tearDown(self):
        shutil.rmtree(self.sd, ignore_errors=True)

    def test_ok_urls_of_this_version(self):
        f = FakeRelease(pkg())
        info = vierawww.download(self.sd, f)
        self.assertTrue(vierawww.ready(info['dir']))
        base = 'https://github.com/%s/releases/download/v%s/' % (brand.CURRENT['repo'], VERSION)
        self.assertEqual(f.calls, [base + 'SHA256SUMS', base + brand.CURRENT['slug'] + '-tv-viera.zip'])

    def test_hash_mismatch(self):
        f = FakeRelease(pkg(), sums_text=sums([(vierawww.zip_name(), b'something else')]))
        with self.assertRaises(vierawww.WwwError) as c: vierawww.download(self.sd, f)
        self.assertEqual(c.exception.code, 'viera_hash')
        self.assertFalse(os.path.isdir(vierawww.version_dir(self.sd)))

    def test_missing_line(self):
        f = FakeRelease(pkg(), sums_text=sums([('neolume-setup.pyz', b'x')]))
        with self.assertRaises(vierawww.WwwError) as c: vierawww.download(self.sd, f)
        self.assertEqual(c.exception.code, 'viera_nosum')
        self.assertEqual(len(f.calls), 1)                       # the package itself is not even fetched

    def test_not_found(self):
        f = FakeRelease(pkg(), missing=(vierawww.zip_name(),))
        with self.assertRaises(vierawww.WwwError) as c: vierawww.download(self.sd, f)
        self.assertEqual(c.exception.code, 'viera_not_found')

    def test_stamp_still_checked(self):
        data = pkg(version='0.0.1')
        with self.assertRaises(vierawww.WwwError) as c: vierawww.download(self.sd, FakeRelease(data))
        self.assertEqual(c.exception.code, 'viera_pkg_version')


class Resolution(unittest.TestCase):
    """wizard._viera_www_dir: explicit -> repo checkout -> unpacked copy -> embedded payload -> download (actions only)."""
    def setUp(self):
        self.dir = tempfile.mkdtemp()
        self.sd = os.path.join(self.dir, 'settings')
        self.repo = os.path.join(self.dir, 'repo')
        self.embedded = None
        self.release = FakeRelease(pkg({'index.html': b'downloaded'}))
        self.w = Wizard(H.base_entries, prefs={}, plextv_factory=lambda cid: PlexTV(cid, fetch=H.FakeFetch(after=2)),
                        http_get=H.FakePMS(), gdm=lambda: GDM, lan_ip=lambda towards: '192.0.2.10',
                        sync_port=0, update_port=0, settings_file=os.path.join(self.dir, 's.json'),
                        helper_file=os.path.join(self.dir, 'h.json'),
                        service_ctx=service.Ctx(platform='linux', home=self.dir, env={'PLEXNEO_SETUP_DIR': self.sd}),
                        viera_repo=self.repo, viera_fetch=self.release, viera_embedded=lambda: self.embedded,
                        viera_upstream='127.0.0.1', viera_store_file=os.path.join(self.dir, 'vstore.json'),
                        viera_factory=lambda *a, **k: viera.VieraServer(*a, http_port=0, dns_port=0, **k))

    def tearDown(self):
        self.w.shutdown()
        shutil.rmtree(self.dir, ignore_errors=True)

    def index(self, d):
        with open(os.path.join(d, 'index.html'), 'rb') as f: return f.read()

    def make_dev(self):
        d = os.path.join(self.repo, 'dist', 'tv-viera', brand.CURRENT['id'])
        os.makedirs(d)
        with open(os.path.join(d, 'index.html'), 'wb') as f: f.write(b'dev')
        return d

    def test_nothing_state_says_download_without_network(self):
        st = self.w.viera_state()
        self.assertEqual(st['www'], 'download')
        self.assertFalse(st['build'])
        self.assertEqual(st['package'], brand.CURRENT['slug'] + '-tv-viera.zip')
        self.assertIn('/releases/tag/v' + VERSION, st['releasePage'])
        self.assertEqual(self.release.calls, [])                # state never downloads
        with self.assertRaises(StepError) as c: self.w._viera_www_dir()
        self.assertEqual(c.exception.code, 'no_build')
        self.assertEqual(self.release.calls, [])

    def test_download_when_an_action_needs_it(self):
        d = self.w._viera_www_dir(fetch=True)
        self.assertEqual(d, vierawww.version_dir(self.sd))
        self.assertEqual(self.index(d), b'downloaded')
        self.assertEqual(len(self.release.calls), 2)
        self.assertEqual(self.w.viera_package['source'], 'download')
        self.assertEqual(self.w.viera_state()['www'], 'ready')
        self.w._viera_www_dir(fetch=True)                       # unpacked copy now: no second download
        self.assertEqual(len(self.release.calls), 2)

    def test_download_errors_become_step_errors(self):
        self.w.viera_fetch = FakeRelease(pkg(), sums_text=sums([(vierawww.zip_name(), b'x')]))
        with self.assertRaises(StepError) as c: self.w._viera_www_dir(fetch=True)
        self.assertEqual(c.exception.code, 'viera_hash')
        def offline(url, limit): raise vierawww.WwwError('viera_offline', 'timed out')
        self.w.viera_fetch = offline
        with self.assertRaises(StepError) as c: self.w._viera_www_dir(fetch=True)
        self.assertEqual(c.exception.code, 'viera_offline')

    def test_embedded_before_download(self):
        self.embedded = pkg({'index.html': b'embedded'})
        self.assertEqual(self.w.viera_state()['www'], 'embedded')
        self.assertTrue(self.w.viera_state()['build'])
        self.assertEqual(self.index(self.w._viera_www_dir()), b'embedded')      # no fetch needed for the embedded one
        self.assertEqual(self.release.calls, [])

    def test_stale_embedded_falls_back_to_download(self):
        self.embedded = pkg({'index.html': b'old'}, version='0.0.1')
        self.assertEqual(self.index(self.w._viera_www_dir(fetch=True)), b'downloaded')

    def test_unpacked_before_embedded(self):
        vierawww.install(pkg({'index.html': b'unpacked'}), self.sd)
        self.embedded = pkg({'index.html': b'embedded'})
        self.assertEqual(self.index(self.w._viera_www_dir(fetch=True)), b'unpacked')
        self.assertEqual(self.release.calls, [])

    def test_repo_checkout_before_unpacked(self):
        vierawww.install(pkg({'index.html': b'unpacked'}), self.sd)
        dev = self.make_dev()
        self.assertEqual(self.w._viera_www_dir(fetch=True), dev)

    def test_explicit_first(self):
        self.make_dev()
        self.w.viera_www = os.path.join(self.dir, 'explicit')
        self.assertEqual(self.w._viera_www_dir(fetch=True), self.w.viera_www)

    def test_start_downloads_once_and_serves(self):
        self.w.login_start('auth'); self.w.login_poll(); self.w.login_poll()
        self.w.choose_server(H.MID)
        self.w.set_profiles([1, 2])
        self.w.viera_set_tv('192.168.1.50')
        st = self.w.viera_start()
        self.assertTrue(st['running'])
        self.assertEqual(self.w._viera_running_www, vierawww.version_dir(self.sd))
        self.assertEqual(len(self.release.calls), 2)

    def test_autostart_uses_resolved_folder_and_cleanup_keeps_it(self):
        self.w.login_start('auth'); self.w.login_poll(); self.w.login_poll()
        self.w.choose_server(H.MID)
        self.w.set_profiles([1, 2])
        self.w.viera_set_tv('192.168.1.50')
        # an older version that a prepared root daemon still serves from
        old = vierawww.version_dir(self.sd, '0.9.0')
        os.makedirs(old)
        os.makedirs(vierawww.version_dir(self.sd, '0.8.0'))
        ctx = self.w._viera_ctx()
        vieraservice.prepare(ctx, {'tvIps': ['192.168.1.50'], 'www': old, 'ownIp': '192.0.2.10', 'upstream': '192.0.2.1',
                                   'brand': brand.CURRENT['id'], 'setupText': '{}'})
        self.w.viera_autostart(True)                                # downloads, unpacks, writes the new config
        cfg = vieraservice.read_config(vieraservice.config_path(ctx))
        self.assertEqual(cfg['www'], vierawww.version_dir(self.sd))
        self.assertTrue(os.path.isdir(old))                         # the daemon may still run from it until reloaded
        self.assertFalse(os.path.isdir(vierawww.version_dir(self.sd, '0.8.0')))

    def test_upload(self):
        res = self.w.viera_upload(pkg({'index.html': b'manual'}))
        self.assertEqual(res['version'], VERSION)
        self.assertEqual(res['sha256'], hashlib.sha256(pkg({'index.html': b'manual'})).hexdigest())
        self.assertEqual(self.w.viera_state()['lastPackage']['source'], 'manual')
        self.assertEqual(self.index(self.w._viera_www_dir()), b'manual')
        with self.assertRaises(StepError) as c: self.w.viera_upload(pkg(version='0.0.1'))
        self.assertEqual(c.exception.code, 'viera_pkg_version')
        self.assertRaises(StepError, self.w.viera_upload, b'')


class UploadAction(test_webui.Base):
    """/api/viera_upload: raw bytes, same Host/Origin/CSRF checks as every action, own size limit and content type."""
    def setUp(self):
        test_webui.Base.setUp(self)
        self.sd = os.path.join(self.dir, 'settings')
        self.w._service_ctx = service.Ctx(platform='linux', home=self.dir, env={'PLEXNEO_SETUP_DIR': self.sd})
        self.w.viera_embedded = lambda: None

    def post(self, body, **hdr):
        h = {'Host': self.host, 'Content-Type': 'application/octet-stream', 'X-Neo-Csrf': self.ui.csrf}
        h.update(hdr)
        h = dict((k, v) for k, v in h.items() if v is not None)
        st, data, _ = test_webui.raw(self.port, 'POST', '/api/viera_upload', h, body)
        self.seen.append(data)
        return st, json.loads(data)

    def test_upload_ok(self):
        data = pkg()
        st, d = self.post(data)
        self.assertEqual(st, 200, d)
        self.assertTrue(d['ok'], d)
        self.assertEqual(d['result']['sha256'], hashlib.sha256(data).hexdigest())
        self.assertEqual(d['state']['viera']['www'], 'ready')

    def test_package_errors(self):
        st, d = self.post(pkg(version='0.0.1'))
        self.assertEqual((st, d['ok'], d['error']), (200, False, 'viera_pkg_version'))
        st, d = self.post(b'PK not really')
        self.assertEqual(d['error'], 'bad_zip')

    def test_request_checks(self):
        data = pkg()
        self.assertEqual(self.post(data, **{'X-Neo-Csrf': 'wrong'})[0], 403)
        self.assertEqual(self.post(data, **{'X-Neo-Csrf': None})[0], 403)
        self.assertEqual(self.post(data, Origin='http://evil.example')[0], 403)
        self.assertEqual(self.post(data, Host='evil.example')[0], 403)
        self.assertEqual(self.post(data, **{'Content-Type': 'application/json'})[0], 415)
        self.assertEqual(self.post(b'')[0], 413)
        old = webui.MAX_UPLOAD
        try:
            webui.MAX_UPLOAD = 100
            st, d = self.post(data)
            self.assertEqual((st, d['error']), (413, 'too_large'))
        finally:
            webui.MAX_UPLOAD = old
        self.assertFalse(os.path.isdir(vierawww.version_dir(self.sd)))     # nothing unpacked by refused requests


class BuildVieraZip(unittest.TestCase):
    """installer/build.py viera-zip: deterministic zip of dist/tv-viera/<brand> + stamp, same local.json check as the payload."""
    def setUp(self):
        self.dir = tempfile.mkdtemp()
        self.src = os.path.join(self.dir, 'dist', 'tv-viera', 'public')
        os.makedirs(os.path.join(self.src, 'loader', 'player'))
        for n, d in (('index.html', b'<html></html>'), ('app.min.js', b'var a=1;'), ('loader/player/video.js', b'V'),
                     ('icons.png', b'\x89PNG'), ('viera-build.json', b'old stamp is replaced')):
            with open(os.path.join(self.src, *n.split('/')), 'wb') as f: f.write(d)

    def tearDown(self):
        shutil.rmtree(self.dir, ignore_errors=True)

    def test_zip_is_deterministic_and_stamped(self):
        a = build.viera_zip_bytes(self.src, 'public', '9.8.7', root=self.dir)
        self.assertEqual(a, build.viera_zip_bytes(self.src, 'public', '9.8.7', root=self.dir))
        z = zipfile.ZipFile(io.BytesIO(a))
        self.assertEqual(z.namelist(), sorted(['app.min.js', 'icons.png', 'index.html', 'loader/player/video.js', 'viera-build.json']))
        self.assertEqual(json.loads(z.read('viera-build.json')),
                         {'kind': 'plexneo-viera-www', 'schema': 1, 'version': '9.8.7', 'brand': 'public'})
        self.assertTrue(all(i.date_time == (2026, 1, 1, 0, 0, 0) for i in z.infolist()))

    def test_round_trip_with_helper(self):
        data = build.viera_zip_bytes(self.src, brand.CURRENT['id'], VERSION, root=self.dir)
        sd = os.path.join(self.dir, 'sd')
        info = vierawww.install(data, sd)
        self.assertTrue(vierawww.ready(info['dir']))

    def test_local_json_leak_refused(self):
        with open(os.path.join(self.dir, 'local.json'), 'w') as f: json.dump({'pms': 'http://192.0.2.77:32400'}, f)
        with open(os.path.join(self.src, 'app.min.js'), 'w') as f: f.write('var pms="http://192.0.2.77:32400";')
        with self.assertRaises(SystemExit) as c: build.viera_zip_bytes(self.src, 'public', '1.0.0', root=self.dir)
        self.assertIn('local.json', str(c.exception.code))

    def test_missing_index_and_links_refused(self):
        os.remove(os.path.join(self.src, 'index.html'))
        self.assertRaises(SystemExit, build.viera_zip_bytes, self.src, 'public', '1.0.0', self.dir)
        if os.name != 'nt':                  # creating symlinks needs extra rights on Windows
            with open(os.path.join(self.src, 'index.html'), 'w') as f: f.write('x')
            os.symlink('/etc/hosts', os.path.join(self.src, 'hosts'))
            self.assertRaises(SystemExit, build.viera_zip_bytes, self.src, 'public', '1.0.0', self.dir)

    def test_command_refuses_missing_dist(self):
        old, old_brand = build.viera_src, dict(brand.CURRENT)
        env_slug = os.environ.pop('APP_SLUG', None)   # CI sets APP_SLUG for its own brand; it would override --brand here
        try:
            build.viera_src = lambda bid: os.path.join(self.dir, 'nope')
            with self.assertRaises(SystemExit) as c: build.main(['viera-zip', '--brand', 'public', '--out', self.dir])
            self.assertIn('build-www.sh', str(c.exception.code))
            build.viera_src = lambda bid: self.src
            build.main(['viera-zip', '--brand', 'public', '--out', os.path.join(self.dir, 'out')])
            self.assertEqual(os.listdir(os.path.join(self.dir, 'out')), ['neolume-tv-viera.zip'])
        finally:
            if env_slug is not None: os.environ['APP_SLUG'] = env_slug
            build.viera_src = old
            brand.CURRENT.clear(); brand.CURRENT.update(old_brand)


if __name__ == '__main__':
    unittest.main()
