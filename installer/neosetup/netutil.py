"""LAN helpers: client filter, own LAN address, GDM discovery, choice of the PMS address, read-only PMS probes."""
import ipaddress
import json
import os
import re
import socket
import struct
import urllib.request
import xml.etree.ElementTree as ET

GDM_PORT = 32414
GDM_GROUP = '239.0.0.250'
GDM_QUERY = b'M-SEARCH * HTTP/1.1\r\n\r\n'
JSON_DEPTH = 64                # deepest nesting accepted in JSON from outside (real answers: about 10)
_JSON_TOKENS = re.compile(r'[\[\]{}"\\]')


def json_loads(data, max_depth=JSON_DEPTH):
    """json.loads with a nesting limit that does not depend on the Python version: up to 3.13 json raised RecursionError on
    deep input (not a ValueError: handlers died with a traceback), 3.14+ parses 30 000 levels without complaint. The depth
    is checked first by one linear pass over brackets and quotes (no recursion, strings skipped). Raises ValueError (also
    UnicodeDecodeError, a ValueError) on bad or too deep input."""
    s = data.decode('utf-8') if isinstance(data, (bytes, bytearray)) else data
    if s.count('[') + s.count('{') > max_depth:
        depth, in_str, skip = 0, False, -1
        for m in _JSON_TOKENS.finditer(s):
            i, c = m.start(), m.group()
            if i == skip: continue                        # the character after a backslash
            if in_str:
                if c == '\\': skip = i + 1
                elif c == '"': in_str = False
            elif c == '"': in_str = True
            elif c in '[{':
                depth += 1
                if depth > max_depth: raise ValueError('json too deep')
            elif c in ']}': depth -= 1
    try: return json.loads(s)
    except RecursionError: raise ValueError('json too deep')


def _ip(addr):
    try: ip = ipaddress.ip_address(str(addr).split('%')[0])
    except ValueError: return None
    if getattr(ip, 'ipv4_mapped', None): ip = ip.ipv4_mapped
    return ip


def is_private_ip(addr):
    """RFC 1918 / link-local / loopback (IPv4 and IPv6 ULA). Public addresses -> False."""
    ip = _ip(addr)
    return bool(ip) and (ip.is_private or ip.is_link_local or ip.is_loopback) and not ip.is_unspecified


def is_private_ipv4(addr):
    ip = _ip(addr)
    return bool(ip) and ip.version == 4 and (ip.is_private or ip.is_link_local) and not ip.is_loopback \
        and not ip.is_unspecified and not ip.is_multicast


def is_net_ipv4(addr):
    """IPv4 literal usable as a server address (private OR public; not unspecified/loopback/multicast/reserved).
    Used only for servers OTHER people shared with the user ("Weitere Server"), which are usually on the internet."""
    ip = _ip(addr)
    return bool(ip) and ip.version == 4 and str(ip) == str(addr) and not (ip.is_unspecified or ip.is_loopback
                                                                       or ip.is_multicast or ip.is_reserved)


def lan_client_ok(addr, allow=None):
    """Sync/update servers: only loopback or private/link-local clients; with an allow-list only those (+ loopback)."""
    ip = _ip(addr)
    if not ip: return False
    if ip.is_loopback: return True
    if allow: return str(ip) in allow
    return (ip.is_private or ip.is_link_local) and not ip.is_unspecified and not ip.is_multicast


def container_gateway(marks=('/.dockerenv', '/run/.containerenv'), route_file='/proc/net/route'):
    """Docker/Podman in bridge mode (no --net=host): every home-network client reaches the helper through NAT, so the helper
    sees the container's default gateway (a 172.17.x.x address) instead of the TV. -> that gateway address, or '' (not in a
    container, or host networking: then the gateway is the home router, which never calls the helper).
    Only the standard Linux files are read; anything unexpected -> ''."""
    if not any(os.path.exists(m) for m in marks): return ''
    try:
        with open(route_file, encoding='ascii', errors='replace') as f: lines = f.read(64 << 10).splitlines()[1:]
    except OSError:
        return ''
    for ln in lines:
        p = ln.split()
        if len(p) >= 3 and p[1] == '00000000' and re.fullmatch(r'[0-9A-Fa-f]{8}', p[2]) and p[2] != '00000000':
            gw = socket.inet_ntoa(struct.pack('<I', int(p[2], 16)))
            return gw if is_private_ipv4(gw) else ''
    return ''


def own_lan_ip(towards=None):
    """Address of this computer on the LAN (route towards the PMS if known). UDP connect sends no packet."""
    for target in ([towards] if towards else []) + ['192.168.0.1', '10.0.0.1']:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        try:
            s.connect((target, 9))
            ip = s.getsockname()[0]
            if is_private_ipv4(ip): return ip
        except OSError:
            pass
        finally:
            s.close()
    return None


# ---------- GDM (Plex "G'Day Mate" LAN discovery) ----------
def parse_gdm(data, sender_ip):
    """Reply to M-SEARCH -> {machineIdentifier, name, port, address} or None."""
    try: text = data.decode('utf-8', 'replace')
    except AttributeError: return None
    lines = text.replace('\r', '').split('\n')
    if not lines or ' 200 ' not in lines[0] + ' ': return None
    h = {}
    for ln in lines[1:]:
        if ':' in ln:
            k, v = ln.split(':', 1)
            h[k.strip().lower()] = v.strip()
    mid = h.get('resource-identifier', '')
    try: port = int(h.get('port', '32400'))
    except ValueError: return None
    if not mid or 'server' not in h.get('content-type', 'plex/media-server') or not (0 < port < 65536): return None
    if not is_private_ipv4(sender_ip): return None
    return {'machineIdentifier': mid, 'name': h.get('name', ''), 'port': port, 'address': sender_ip}


def gdm_discover(timeout=1.5):
    hits = {}
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
        s.setsockopt(socket.IPPROTO_IP, socket.IP_MULTICAST_TTL, 1)
        s.settimeout(timeout)
        for target in (GDM_GROUP, '255.255.255.255'):
            try: s.sendto(GDM_QUERY, (target, GDM_PORT))
            except OSError: pass
        while True:
            try: data, (addr, _) = s.recvfrom(4096)
            except (socket.timeout, OSError): break
            r = parse_gdm(data, addr)
            if r: hits.setdefault((r['machineIdentifier'], r['address']), r)
    finally:
        s.close()
    return list(hits.values())


# ---------- address choice ----------
def candidate_uris(server, gdm_hits):
    """Plain-http LAN URIs for a server, best first: GDM answers (seen on this LAN), then plex.tv 'local'
    connections, then other private addresses. Public addresses are never used (token would cross the internet
    in clear text, security review S5)."""
    out = []
    def add(addr, port):
        if is_private_ipv4(addr):
            u = 'http://%s:%d' % (addr, port)
            if u not in out: out.append(u)
    for g in gdm_hits:
        if g['machineIdentifier'] == server['machineIdentifier']: add(g['address'], g['port'])
    for c in server.get('connections', []):
        if c['local']: add(c['address'], c['port'])
    for c in server.get('connections', []):
        add(c['address'], c['port'])
    return out


def merge_servers(resources, gdm_hits):
    """Servers for the UI: plex.tv resources (owned first) annotated with LAN URIs; GDM-only servers are listed
    as 'not on your account' so the user understands why they cannot be chosen."""
    known = set(r['machineIdentifier'] for r in resources)
    out = []
    for r in sorted(resources, key=lambda r: (not r['owned'], r['name'].lower())):
        out.append(dict(r, uris=candidate_uris(r, gdm_hits), lan=any(g['machineIdentifier'] == r['machineIdentifier'] for g in gdm_hits)))
    for g in gdm_hits:
        if g['machineIdentifier'] not in known:
            known.add(g['machineIdentifier'])
            out.append({'machineIdentifier': g['machineIdentifier'], 'name': g['name'], 'version': '', 'owned': False,
                        'token': None, 'connections': [], 'uris': candidate_uris({'machineIdentifier': g['machineIdentifier']}, [g]),
                        'lan': True, 'foreign': True})
    return out


def other_candidate_uris(server, limit=8):
    """Plain-http URIs for a server shared with the user ("Weitere Server"): every non-relay IPv4 connection from plex.tv
    resources (relay connections need TLS, live-checked: plain http to the relay port is refused). Local addresses first
    (same LAN), then remote ones; the TV checks /identity (machineIdentifier) before it sends a token anywhere."""
    out = []
    for local in (True, False):
        for c in server.get('connections', []):
            if bool(c.get('local')) == local and is_net_ipv4(c.get('address')):
                u = 'http://%s:%d' % (c['address'], c['port'])
                if u not in out: out.append(u)
    return out[:limit]


# ---------- read-only PMS probes ----------
def http_get(url, headers=None, timeout=3):
    req = urllib.request.Request(url, headers=headers or {})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.status, r.read(1 << 20)


def parse_identity(data):
    """PMS /identity (JSON or XML) -> machineIdentifier or None."""
    try:
        d = json_loads(data)
        return (d.get('MediaContainer') or {}).get('machineIdentifier')
    except (ValueError, AttributeError, UnicodeDecodeError):
        pass
    try: return ET.fromstring(data).get('machineIdentifier')
    except ET.ParseError: return None


def probe_identity(uri, get=http_get):
    """GET {uri}/identity without token (only private addresses). Returns machineIdentifier or None."""
    host = uri.split('//', 1)[-1].rsplit(':', 1)[0]
    if not uri.startswith('http://') or not is_private_ipv4(host): return None
    try:
        status, data = get(uri + '/identity', {'Accept': 'application/json'})
    except Exception:
        return None
    return parse_identity(data) if status == 200 else None


def probe_identity_net(uri, get=http_get):
    """Like probe_identity, but also for public IPv4 addresses (shared servers). Without token; read-only."""
    host = uri.split('//', 1)[-1].rsplit(':', 1)[0]
    if not uri.startswith('http://') or not is_net_ipv4(host): return None
    try:
        status, data = get(uri + '/identity', {'Accept': 'application/json'})
    except Exception:
        return None
    return parse_identity(data) if status == 200 else None


def pick_reachable(uris, machine_id, get=http_get):
    """First URI whose /identity answers with the expected machineIdentifier, else None."""
    for u in uris:
        if probe_identity(u, get) == machine_id: return u
    return None


def count_sections(uri, token, get=http_get):
    """Number of libraries visible with this token (read-only check for the summary), None on error."""
    try:
        status, data = get(uri + '/library/sections', {'Accept': 'application/json', 'X-Plex-Token': token})
        if status != 200: return None
        return int((json.loads(data.decode('utf-8')).get('MediaContainer') or {}).get('size', 0))
    except Exception:
        return None


# ---------- SSDP / UPnP discovery (Panasonic Viera, see viera.py) ----------
# Model: the GDM scan above. Panasonic Viera TVs answer SSDP M-SEARCH and advertise themselves as a Panasonic/VIERA
# device (SERVER header and the device description carry "Panasonic" / "VIERA"). We use the scan only to pre-fill the
# TV address field in the Viera panel; the user can always type the address by hand, and nothing depends on it.
SSDP_ADDR = '239.255.255.250'
SSDP_PORT = 1900
SSDP_QUERY = (b'M-SEARCH * HTTP/1.1\r\nHOST: 239.255.255.250:1900\r\nMAN: "ssdp:discover"\r\n'
              b'MX: 2\r\nST: ssdp:all\r\n\r\n')


def parse_ssdp(data, sender_ip):
    """An SSDP reply (HTTP/1.1 200 or a NOTIFY) -> the sender's IP if it looks like a Panasonic Viera, else None.
    We only read the text headers (SERVER / ST / USN / LOCATION) for "panasonic" or "viera"; only private IPv4
    senders are accepted (a public answer is never used). No follow-up request is made - this stays cheap and offline-safe."""
    try: text = data.decode('utf-8', 'replace')
    except AttributeError: return None
    low = text.lower()
    if 'panasonic' not in low and 'viera' not in low: return None
    if not is_private_ipv4(sender_ip): return None
    return sender_ip


def ssdp_discover(timeout=2.0):
    """Short SSDP scan of the LAN for Panasonic Viera TVs -> list of candidate private IPv4 addresses (deduped, order
    kept). Never blocks for long and never raises on a missing/odd network (returns []); the UI must not depend on it."""
    found, seen = [], set()
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
        try: s.setsockopt(socket.IPPROTO_IP, socket.IP_MULTICAST_TTL, 2)
        except OSError: pass
        s.settimeout(timeout)
        for target in (SSDP_ADDR, '255.255.255.255'):
            try: s.sendto(SSDP_QUERY, (target, SSDP_PORT))
            except OSError: pass
        while True:
            try: data, (addr, _) = s.recvfrom(4096)
            except (socket.timeout, OSError): break
            ip = parse_ssdp(data, addr)
            if ip and ip not in seen:
                seen.add(ip); found.append(ip)
    finally:
        s.close()
    return found


def upstream_dns(resolv='/etc/resolv.conf'):
    """Best guess for the home resolver the Viera DNS forwards every other query to: the first non-loopback
    `nameserver` in /etc/resolv.conf, else the first one listed, else None (the caller falls back to its own LAN IP).
    On macOS /etc/resolv.conf mirrors the active resolver, so this is the router/ISP DNS the TV would use anyway."""
    try:
        with open(resolv, encoding='ascii', errors='replace') as f:
            lines = f.read(64 << 10).splitlines()
    except OSError:
        return None
    fallback = None
    for ln in lines:
        ln = ln.strip()
        if ln.startswith('nameserver'):
            parts = ln.split()
            if len(parts) >= 2 and _ip(parts[1]):
                fallback = fallback or parts[1]
                if not parts[1].startswith('127.'): return parts[1]
    return fallback
