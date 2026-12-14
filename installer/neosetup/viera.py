"""Panasonic Viera mode (experimental): run Plex Neo as a real full-screen, remote-controlled app on an older
Panasonic Viera Smart TV whose own app servers Panasonic switched off.

How it works (see public/docs/install/tv-viera.md): one discontinued app container on the TV loads its start page over
plain HTTP from a hostname whose servers are gone. A small forwarding DNS server (:53) on this computer answers that one
hostname with this computer's LAN address; a web server (:80) then serves our own init.json (asks the container for KEY
mode: real remote keys, no mouse pointer) and the built tv-viera web app (dist/tv-viera/<brand>/), plus the setup.json
with the Plex tokens. Everything stays on the home network; only the configured TV address is served (the tokens never go
anywhere else). Every other hostname is forwarded to the real resolver unchanged, so the TV keeps its internet.

This module only serves our OWN files and never ships any manufacturer code or assets. It redirects a single dead
hostname so the owner's own, discontinued device can reach the owner's own media again (interoperability / repair).

Reuses lanserver.LanServer (LAN filter + single-TV lock) for the HTTP part; the dynamic store bridge is a small api
object attached to it (the same hook the optional helper uses on the update port).
"""
import json
import os
import socket
import struct
import threading

from . import netutil
from .lanserver import LanServer, Raw

# The one discontinued app-container host we answer for. Its real servers are gone (plain HTTP, no certificate, no login).
VIERA_HOST = 'tv.digitalconcerthall.com'
HTTP_PORT = 80
DNS_PORT = 53
DNS_TTL = 60

# caps advertised to the web app in PN_NATIVE.hello (the adapter in platforms/tv-viera decides the rest at runtime)
HELLO_CAPS = {'tls12': False, 'secureStore': False, 'touch': False, 'textInput': False, 'helper': True, 'setupFile': True}

_CTYPES = {
    'html': 'text/html; charset=utf-8', 'js': 'application/javascript', 'mjs': 'application/javascript',
    'json': 'application/json', 'css': 'text/css', 'png': 'image/png', 'jpg': 'image/jpeg', 'jpeg': 'image/jpeg',
    'gif': 'image/gif', 'svg': 'image/svg+xml', 'webp': 'image/webp', 'ico': 'image/x-icon',
    'woff': 'font/woff', 'woff2': 'font/woff2', 'ttf': 'font/ttf', 'txt': 'text/plain; charset=utf-8',
    'map': 'application/json',
}


def ctype_for(name):
    return _CTYPES.get(name.rsplit('.', 1)[-1].lower(), 'application/octet-stream')


def init_config(screen='1280x720', ua=None):
    """The init.json the container reads before the start page. 'key' mode = the page gets real keydown/keyup events from
    the remote and no mouse pointer (what we want); cursor off; rendering/resolution at the app grid so the TV upscales."""
    return {
        'rendering_size': screen, 'resolution': screen, 'mode': 'key',
        'keyboard': {'use': True}, 'cursor': {'use': False},
        'user_agent': ua or 'Mozilla/5.0 (FreeBSD; U; Viera; de-DE) AppleWebKit/537.36',
    }


def native(brand, files, caps=None):
    """PN_NATIVE: what the loader (platforms/tv-viera/loader) reads at start. 'files' includes setup.json (tokens)."""
    return {'v': 1,
            'hello': {'bridge': 1, 'platform': 'tv-viera', 'app': {'brand': brand}, 'caps': dict(caps or HELLO_CAPS)},
            'store': {'files': dict(files or {})}}


def inject_native(html, native_obj):
    """Put window.PN_NATIVE before the loader scripts (the index.html carries a <!--PN_NATIVE--> marker)."""
    inj = '<script>window.PN_NATIVE=' + json.dumps(native_obj, ensure_ascii=False).replace('</', '<\\/') + ';</script>'
    return html.replace('<!--PN_NATIVE-->', inj)


def valid_store_name(name):
    """A writable store file: a plain file name, never a path, never a dot-file, never the read-only setup.json."""
    return bool(name) and '/' not in name and '\\' not in name and not name.startswith('.') and name != 'setup.json'


class VieraStore(object):
    """Small per-TV store the web app writes through the bridge (app settings etc.). One JSON file on disk; setup.json
    (the Plex tokens) is NOT in here - it is read-only and provided by the caller, merged in on load()."""
    def __init__(self, path, setup_text=None):
        self.path = path
        self.setup_text = setup_text
        self._files = {}
        self._lock = threading.Lock()
        self._load()

    def _load(self):
        try:
            with open(self.path, encoding='utf-8') as f:
                data = json.load(f)
            if isinstance(data, dict):
                self._files = {k: v for k, v in data.items() if isinstance(k, str) and isinstance(v, str) and valid_store_name(k)}
        except (OSError, ValueError):
            self._files = {}

    def _save(self):
        tmp = self.path + '.tmp'
        d = os.path.dirname(self.path)
        if d and not os.path.isdir(d):
            os.makedirs(d, exist_ok=True)
        with open(tmp, 'w', encoding='utf-8') as f:
            json.dump(self._files, f, ensure_ascii=False)
        os.replace(tmp, self.path)
        try:
            os.chmod(self.path, 0o600)   # may contain app settings; keep it private like the helper file
        except OSError:
            pass

    def files(self):
        """All files the app can read: the writable ones plus the read-only setup.json (tokens)."""
        with self._lock:
            out = dict(self._files)
        if self.setup_text is not None:
            out['setup.json'] = self.setup_text
        return out

    def read(self, name):
        if name == 'setup.json':
            return self.setup_text
        with self._lock:
            return self._files.get(name)

    def write(self, name, text):
        if not valid_store_name(name):
            return False
        with self._lock:
            if text is None:
                self._files.pop(name, None)
            else:
                self._files[name] = text
            self._save()
        return True


class VieraApi(object):
    """Attached to the HTTP LanServer as its `api`: owns the dynamic routes (the store bridge and the log sink) and the
    start page / init.json; returns None for everything else so LanServer serves the static build files."""
    def __init__(self, store, pages, log=None):
        self.store = store
        self.pages = pages           # {'/init.json': (bytes, ctype), '/': (bytes, ctype), ...} dynamic-but-cheap answers
        self._log = log

    # --- LanServer api contract ---
    def open_path(self, path):
        return False                 # nothing is open to the whole LAN; only the configured TV (allow-list) is served

    def is_nat(self, addr):
        return False

    def body_limit(self, method, path):
        p = path.split('?', 1)[0]
        if method == 'POST' and p == '/pn-bridge':
            return 256 * 1024        # store writes (app settings) carry a small JSON body
        return 1024

    def handle(self, method, path, headers, client, body=b''):
        p = path.split('?', 1)[0]
        if method == 'POST' and p == '/pn-bridge':
            return self._bridge(body)
        if p == '/pn-log' or p == '/log' or p == '/r' or p.startswith('/r/'):
            return (204, Raw(b'', 'text/plain'))          # the app's log sink (diagnostics) - accepted, not stored
        if method in ('GET', 'HEAD'):
            page = self.pages.get(p)
            if page is None and p.startswith('/panasonic.html'):
                page = self.pages.get('/')                # the container asks for /panasonic.html-<profiles>; serve the start page
            if page is not None:
                data, ct = page
                return (200, Raw(data, ct, [('Cache-Control', 'no-store')]))
        return None                                        # fall through to the static build files

    # --- the store bridge (shim.js -> POST /pn-bridge) ---
    def _bridge(self, body):
        try:
            msg = json.loads((body or b'').decode('utf-8', 'replace'))
        except ValueError:
            msg = {}
        op = msg.get('op')
        args = msg.get('args') or {}
        mid = msg.get('id')
        data, err = {}, None
        if op == 'store.write':
            name = str(args.get('name') or '')
            if not valid_store_name(name):
                err = 'bad_name'
            else:
                self.store.write(name, args.get('text'))
                data = {'secure': False}
        elif op == 'store.load':
            data = {'files': self.store.files()}
        elif op == 'store.read':
            data = {'text': self.store.read(str(args.get('name') or '')), 'secure': False}
        elif op == 'sys.log':
            if self._log:
                self._log('app: ' + str(args.get('msg'))[:300])
        elif op == 'path.current':
            data = {'status': 'satisfied', 'wired': True, 'seq': 1}
        else:
            err = 'bad_op'
        env = {'v': 1, 'id': mid, 'ok': err is None}
        if err:
            env['error'] = {'code': err, 'message': err}
        else:
            env['data'] = data
        return (200, env)


def read_build(www_dir):
    """Read a built tv-viera web app (dist/tv-viera/<brand>/) into {'/rel/path': (bytes, ctype)}; index.html stays raw
    (the caller injects PN_NATIVE and serves it dynamically)."""
    files, index_html = {}, None
    base = os.path.abspath(www_dir)
    for root, _dirs, names in os.walk(base):
        for n in names:
            full = os.path.join(root, n)
            rel = '/' + os.path.relpath(full, base).replace(os.sep, '/')
            with open(full, 'rb') as f:
                data = f.read()
            if rel == '/index.html':
                index_html = data
                continue
            files[rel] = (data, ctype_for(n))
    return files, index_html


class VieraDns(object):
    """Forwarding DNS server (UDP). Answers A for the one hijacked hostname with our LAN address; AAAA for it with an
    empty answer (no IPv6, so the TV takes the A record); forwards every other query to the real resolver unchanged, so
    the TV keeps full internet. Only private/link-local clients are answered (public addresses are ignored)."""
    def __init__(self, own_ip, upstream, hosts=(VIERA_HOST,), port=DNS_PORT, bind='0.0.0.0'):
        self.own_ip = own_ip
        self.upstream = (upstream, 53) if isinstance(upstream, str) else tuple(upstream)
        self.hosts = set(h.lower().rstrip('.') for h in hosts)
        self.port, self.bind = port, bind
        self._sock = None
        self._thread = None

    @property
    def running(self):
        return self._sock is not None

    def start(self):
        if self._sock:
            return
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        s.bind((self.bind, self.port))        # raises OSError (port busy / not permitted) - caller reports it
        self.port = s.getsockname()[1]        # actual port when started with 0 (tests)
        self._sock = s
        self._thread = threading.Thread(target=self._serve, name='viera-dns', daemon=True)
        self._thread.start()

    def stop(self):
        s, self._sock = self._sock, None
        if s:
            try: s.close()
            except OSError: pass

    def _serve(self):
        sock = self._sock
        while self._sock is sock:
            try:
                pkt, addr = sock.recvfrom(4096)
            except OSError:
                break
            threading.Thread(target=self._handle, args=(sock, pkt, addr), daemon=True).start()

    def _handle(self, sock, pkt, addr):
        if not netutil.is_private_ip(addr[0]):
            return                              # only home-network clients
        try:
            name, qtype, end = _qname(pkt)
        except Exception:
            return
        try:
            if name in self.hosts and qtype == 1:
                sock.sendto(_a_answer(pkt, end, self.own_ip), addr)
                return
            if name in self.hosts and qtype == 28:
                sock.sendto(_empty_answer(pkt, end), addr)
                return
            self._forward(sock, pkt, addr)
        except OSError:
            pass

    def _forward(self, sock, pkt, addr):
        u = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        u.settimeout(4)
        try:
            u.sendto(pkt, self.upstream)
            reply, _ = u.recvfrom(4096)
            sock.sendto(reply, addr)
        except OSError:
            pass
        finally:
            u.close()


def _qname(pkt):
    i, labels = 12, []
    while pkt[i]:
        n = pkt[i]
        labels.append(pkt[i + 1:i + 1 + n].decode('ascii', 'replace'))
        i += n + 1
    qtype = struct.unpack('>H', pkt[i + 1:i + 3])[0]
    return '.'.join(labels).lower().rstrip('.'), qtype, i + 5


def _a_answer(pkt, end, ip):
    hdr = pkt[:2] + b'\x81\x80' + pkt[4:6] + b'\x00\x01\x00\x00\x00\x00'
    rr = b'\xc0\x0c\x00\x01\x00\x01' + struct.pack('>I', DNS_TTL) + b'\x00\x04' + socket.inet_aton(ip)
    return hdr + pkt[12:end] + rr


def _empty_answer(pkt, end):
    return pkt[:2] + b'\x81\x80' + pkt[4:6] + b'\x00\x00\x00\x00\x00\x00' + pkt[12:end]


class VieraServer(object):
    """The whole Viera capability: the forwarding DNS (:53) + the HTTP server (:80, single TV only) that serves init.json,
    the tv-viera web app and the Plex setup.json. Build it from a finished build directory, a setup.json text and the TV
    address, then start()."""
    def __init__(self, www_dir, setup_text, brand, tv_ips, own_ip, upstream, store_path,
                 caps=None, screen='1280x720', http_port=HTTP_PORT, dns_port=DNS_PORT, host=VIERA_HOST, log=None):
        # tv_ips: one address (str) or several (list) - several Panasonic TVs can share one helper, each on the allow-list
        ips = [tv_ips] if isinstance(tv_ips, str) else list(tv_ips)
        ips = [ip for ip in ips if ip]
        if not ips or not all(netutil.is_private_ipv4(ip) for ip in ips):
            raise ValueError('tv_ips must be one or more private IPv4 addresses')
        self.host = host
        self.store = VieraStore(store_path, setup_text)
        files, index_html = read_build(www_dir)
        if index_html is None:
            raise ValueError('index.html not found in ' + www_dir)
        nat = native(brand, self.store.files(), caps)
        page = inject_native(index_html.decode('utf-8'), nat).encode('utf-8')
        init = json.dumps(init_config(screen)).encode('utf-8')
        pages = {'/': (page, _CTYPES['html']), '/index.html': (page, _CTYPES['html']),
                 '/init.json': (init, _CTYPES['json'])}
        self.http = LanServer('viera', http_port, allow=ips, hosts=[host])
        self.http.set_files(files)
        self.http.api = VieraApi(self.store, pages, log=log)
        self.dns = VieraDns(own_ip, upstream, hosts=[host], port=dns_port)

    @property
    def running(self):
        return self.http.running and self.dns.running

    def start(self):
        self.dns.start()
        try:
            self.http.start()
        except OSError:
            self.dns.stop()
            raise

    def stop(self):
        self.http.stop()
        self.dns.stop()
