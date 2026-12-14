"""The built Viera web app (index.html, app.min.js, loader/, i18n/, images; a few MB) that the Viera service serves to
the TV. It is NOT part of the normal download: only people who use the Panasonic Viera path need it. Sources, in order
(wizard._viera_www_dir):

  1. an explicit folder (tests, --viera-www style overrides),
  2. dist/tv-viera/<brand> next to a repo checkout (development),
  3. an already unpacked copy for THIS version: <settings folder>/viera-www/<version>/,
  4. payload/viera.zip embedded in the build (private/repo builds; installer/build.py payload),
  5. the release file <slug>-tv-viera.zip of the same version from GitHub, checked against SHA256SUMS of that release
     (only when an action needs it, never at program start),
  6. or a package the user picked by hand in the page (computers that cannot reach GitHub; webui /api/viera_upload).

Every package carries viera-build.json {"kind": "plexneo-viera-www", "schema": 1, "version", "brand"} and is accepted only
for this program's version and brand. Unpacking is strict (no absolute paths, no "..", no backslashes, no links, limits on
file count and size) and goes into a temporary folder that is renamed when complete. Older version folders are removed,
except one that a prepared autostart (root daemon, vieraservice.py) still serves from."""
import hashlib
import io
import json
import os
import pkgutil
import re
import shutil
import ssl
import stat
import tempfile
import urllib.error
import urllib.request
import zipfile

from . import VERSION, brand

STAMP = 'viera-build.json'
KIND = 'plexneo-viera-www'
MAX_ZIP = 40 << 20           # download / upload limit of the package
MAX_SUMS = 64 << 10          # SHA256SUMS of a release
MAX_FILES = 2000
MAX_TOTAL = 120 << 20        # unpacked size
TIMEOUT = 30
DIR = 'viera-www'
_SEG_RE = re.compile(r'^[A-Za-z0-9._@+-][A-Za-z0-9 ._@+-]{0,127}$')


class WwwError(Exception):
    """code = error key the page translates (viera_offline, viera_not_found, viera_hash, viera_nosum, viera_pkg_version,
    viera_pkg_brand, viera_pkg_bad, bad_zip, unsafe_entry, too_large); detail = short, never secret."""
    def __init__(self, code, detail=''):
        Exception.__init__(self, code)
        self.code, self.detail = code, detail


def zip_name():
    return '%s-tv-viera.zip' % brand.CURRENT['slug']


def release_url(name, version=None):
    return 'https://github.com/%s/releases/download/v%s/%s' % (brand.CURRENT.get('repo') or '', version or VERSION, name)


def release_page(version=None):
    return 'https://github.com/%s/releases/tag/v%s' % (brand.CURRENT.get('repo') or '', version or VERSION)


def root_dir(settings_dir):
    return os.path.join(settings_dir, DIR)


def version_dir(settings_dir, version=None):
    return os.path.join(root_dir(settings_dir), version or VERSION)


# ---------------------------------------------------------------- download (stdlib only)
def urllib_fetch(url, limit, timeout=TIMEOUT):
    """GET url (https, system certificates and proxy settings, redirects to GitHub's download host allowed) and return at
    most `limit` bytes; more -> too_large. Errors become WwwError codes the page explains."""
    req = urllib.request.Request(url, headers={'User-Agent': '%s-Setup/%s' % (brand.CURRENT['slug'], VERSION),
                                               'Accept': 'application/octet-stream'})
    try:
        with urllib.request.urlopen(req, timeout=timeout, context=ssl.create_default_context()) as r:
            data = r.read(limit + 1)
    except urllib.error.HTTPError as e:
        raise WwwError('viera_not_found' if e.code in (401, 403, 404) else 'viera_offline', 'HTTP %d' % e.code)
    except (urllib.error.URLError, OSError, ValueError) as e:
        raise WwwError('viera_offline', str(getattr(e, 'reason', e))[:120])
    if len(data) > limit: raise WwwError('too_large', '%d MB' % (limit >> 20))
    return data


def sum_for(text, name):
    """The SHA-256 of `name` in a SHA256SUMS text ("<64 hex>  <name>" per line, installer/build.py write_sums), or None."""
    for line in text.splitlines():
        m = re.match(r'^([0-9a-fA-F]{64}) [ *](.+?)\s*$', line)
        if m and m.group(2) == name: return m.group(1).lower()
    return None


def download(settings_dir, fetch=None, keep=()):
    """Load <slug>-tv-viera.zip of this version from the release, check it against SHA256SUMS of the same release, unpack."""
    fetch = fetch or urllib_fetch
    name = zip_name()
    sums = fetch(release_url('SHA256SUMS'), MAX_SUMS)
    want = sum_for(sums.decode('utf-8', 'replace'), name)
    if not want: raise WwwError('viera_nosum', name)
    data = fetch(release_url(name), MAX_ZIP)
    got = hashlib.sha256(data).hexdigest()
    if got != want: raise WwwError('viera_hash', name)
    return install(data, settings_dir, keep)


def embedded():
    """payload/viera.zip of this build (private/repo builds) or None."""
    try: return pkgutil.get_data('neosetup', 'payload/viera.zip')
    except (OSError, ValueError): return None



# ---------------------------------------------------------------- package checks + safe unpack
def check_stamp(raw):
    try:
        st = json.loads(raw.decode('utf-8'))
    except (ValueError, UnicodeDecodeError, AttributeError):
        raise WwwError('viera_pkg_bad', STAMP)
    if not isinstance(st, dict) or st.get('kind') != KIND or st.get('schema') != 1:
        raise WwwError('viera_pkg_bad', STAMP)
    v, b = st.get('version'), st.get('brand')
    if v != VERSION: raise WwwError('viera_pkg_version', '%s|%s' % (str(v)[:32], VERSION))
    if b != brand.CURRENT['id']: raise WwwError('viera_pkg_brand', '%s|%s' % (str(b)[:32], brand.CURRENT['id']))
    return st


def safe_members(z):
    """File members of the zip after the safety checks (directories skipped). Raises unsafe_entry / too_large."""
    out, seen, total = [], set(), 0
    infos = z.infolist()
    if len(infos) > MAX_FILES: raise WwwError('too_large', '%d files' % len(infos))
    for i in infos:
        n = i.filename
        mode = (i.external_attr >> 16) & 0o170000
        if mode == stat.S_IFLNK: raise WwwError('unsafe_entry', n[:80])
        if n.endswith('/'):
            n = n[:-1]
            if not n: continue
            is_dir = True
        else:
            is_dir = False
        parts = n.split('/')
        if (n.startswith('/') or '\\' in n or ':' in n or '\x00' in n
                or any(p in ('', '.', '..') or not _SEG_RE.match(p) for p in parts)):
            raise WwwError('unsafe_entry', n[:80])
        if is_dir: continue
        key = n.lower()
        if key in seen: raise WwwError('unsafe_entry', n[:80])
        seen.add(key)
        total += i.file_size
        if total > MAX_TOTAL: raise WwwError('too_large', '%d MB' % (MAX_TOTAL >> 20))
        out.append(i)
    return out


def install(data, settings_dir, keep=()):
    """Check + unpack a package into <settings>/viera-www/<version>/ (temp folder, then rename). Returns
    {'dir', 'sha256', 'version', 'files'}."""
    if len(data) > MAX_ZIP: raise WwwError('too_large', '%d MB' % (MAX_ZIP >> 20))
    sha = hashlib.sha256(data).hexdigest()
    try:
        z = zipfile.ZipFile(io.BytesIO(data))
    except (zipfile.BadZipFile, ValueError, OSError):
        raise WwwError('bad_zip')
    with z:
        members = safe_members(z)
        names = set(i.filename for i in members)
        if STAMP not in names: raise WwwError('viera_pkg_bad', STAMP)
        try: stamp = check_stamp(z.read(STAMP))
        except (zipfile.BadZipFile, RuntimeError, OSError, EOFError): raise WwwError('bad_zip')
        if 'index.html' not in names: raise WwwError('viera_pkg_bad', 'index.html')
        root = root_dir(settings_dir)
        os.makedirs(root, exist_ok=True)
        tmp = tempfile.mkdtemp(prefix='.tmp-', dir=root)
        try:
            written = 0
            for i in members:
                dst = os.path.join(tmp, *i.filename.split('/'))
                os.makedirs(os.path.dirname(dst), exist_ok=True)
                with z.open(i) as src, open(dst, 'wb') as f:
                    while True:
                        chunk = src.read(1 << 16)
                        if not chunk: break
                        written += len(chunk)       # the real size, not the one the zip claims
                        if written > MAX_TOTAL: raise WwwError('too_large', '%d MB' % (MAX_TOTAL >> 20))
                        f.write(chunk)
            dest = version_dir(settings_dir, stamp['version'])
            if os.path.isdir(dest):
                old = tempfile.mkdtemp(prefix='.tmp-', dir=root)
                os.rmdir(old)
                os.replace(dest, old)
                shutil.rmtree(old, ignore_errors=True)
            os.replace(tmp, dest)
        except (zipfile.BadZipFile, RuntimeError, EOFError, zipfile.LargeZipFile):
            shutil.rmtree(tmp, ignore_errors=True)
            raise WwwError('bad_zip')
        except BaseException:
            shutil.rmtree(tmp, ignore_errors=True)
            raise
    cleanup(settings_dir, [dest] + list(keep or ()))
    return {'dir': dest, 'sha256': sha, 'version': stamp['version'], 'files': len(members)}


def ready(path):
    """A usable unpacked copy: index.html + a stamp for this version and brand."""
    if not path or not os.path.isfile(os.path.join(path, 'index.html')): return False
    try:
        with open(os.path.join(path, STAMP), 'rb') as f: check_stamp(f.read(4096))
    except (OSError, WwwError):
        return False
    return True


def _norm(p):
    return os.path.normcase(os.path.abspath(p))


def cleanup(settings_dir, keep=()):
    """Remove older unpacked versions and leftover temp folders; never a folder in `keep` (current one, the folder a
    prepared root daemon serves from, the folder a running service uses)."""
    root = root_dir(settings_dir)
    keep_n = set(_norm(k) for k in keep if k)
    try: names = os.listdir(root)
    except OSError: return []
    gone = []
    for n in names:
        p = os.path.join(root, n)
        if _norm(p) in keep_n or not os.path.isdir(p) or os.path.islink(p): continue
        shutil.rmtree(p, ignore_errors=True)
        gone.append(n)
    return gone
