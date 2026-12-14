"""Setup state machine behind the web UI. Holds tokens in memory only; public_state() never contains tokens."""
import concurrent.futures
import json
import os
import re
import time
import uuid

from . import brand
from . import helper as helpermod
from . import ext, netutil, package, service, settings, viera, vieraservice, vierawww
from .lanserver import LanServer, SYNC_PORT, UPDATE_PORT, port_in_use, sync_files, update_files
from .plextv import PlexError, PlexTV, build_profiles


OTHERS_USABLE = ('ok', 'unreachable')      # https-only servers and servers without an address cannot be used by the TV


class StepError(Exception):
    def __init__(self, code, detail=''):
        Exception.__init__(self, code)
        self.code, self.detail = code, detail


class Wizard(object):
    def __init__(self, base_loader, extras=None, prefs=None, plextv_factory=PlexTV, http_get=netutil.http_get,
                 gdm=netutil.gdm_discover, lan_ip=netutil.own_lan_ip, sync_port=SYNC_PORT, update_port=UPDATE_PORT,
                 settings_file=None, helper_file=None, helper_fetch=None, service_ctx=None,
                 ssdp=netutil.ssdp_discover, viera_www=None, viera_factory=viera.VieraServer,
                 viera_store_file=None, viera_upstream=None, viera_fetch=None, viera_embedded=None, viera_repo=None):
        prefs = prefs or {}
        self.base_loader = base_loader          # callable -> list of (name, bytes) (release package entries)
        self.settings_file = settings_file
        self.remember = bool(prefs)
        self.client_id = prefs.get('clientIdentifier') or 'plexneo-' + uuid.uuid4().hex[:20]
        self.lang = prefs.get('lang') or ''
        self.tv_address = prefs.get('tvAddress') or ''
        self.extra_specs = list(extras or prefs.get('extras') or [])
        self.plex = plextv_factory(self.client_id)
        self.http_get, self.gdm, self.lan_ip = http_get, gdm, lan_ip
        self.sync = LanServer('sync', sync_port, lock_path='/widgetlist.xml')
        self.update = LanServer('update', update_port)
        # optional helper (neosetup/helper.py): shares the update port; survives finish() (own token copies)
        self.helper_file = helper_file
        self.helper_fetch = helper_fetch
        try:
            self.helper_store = helpermod.Store.load(helper_file)
            self.helper_remember = True
        except (OSError, ValueError):
            self.helper_store, self.helper_remember = None, True
        self.helper_wanted = self.helper_store is not None
        # TV address of an earlier setup that was not remembered in the settings: keep it (the TV keeps working unchanged)
        if not self.tv_address and self.helper_store and self.helper_store.allow: self.tv_address = self.helper_store.allow
        self.tv_fetched = ''                   # address that downloaded the app package just now (the TV; sync lock)
        self.sync.on_fetch = self._fetched
        self.helper_address = ''               # other device (NAS) running the helper; '' = this computer
        self.helper_skipped = []               # profile titles without watchlist (Plex PIN)
        self.helper = None
        self._service_ctx = service_ctx        # installed helper (service.py); created on first use
        self.service_report = None             # last install/remove report for the page
        self.sign_new = False                  # "Create a new signing key" pressed, no app package with it yet
        # Panasonic Viera capability (experimental, viera.py): runs while the program is open; survives finish() like the
        # in-process helper (it keeps its OWN copy of setup.json), stopped on shutdown()/quit.
        self.ssdp = ssdp
        self.viera_www = viera_www              # explicit built dir; None -> resolved by _viera_www_dir (vierawww.py)
        self.viera_fetch = viera_fetch          # download function (tests: fake); None -> vierawww.urllib_fetch
        self.viera_embedded = viera_embedded    # callable -> payload/viera.zip bytes or None; None -> vierawww.embedded
        self.viera_repo = viera_repo            # repo checkout with dist/tv-viera/<brand>; None -> the one this file is in
        self._viera_has_embedded = None         # cached: does this build embed payload/viera.zip?
        self.viera_package = None               # last installed package (manual or download): version + SHA-256 for the page
        self.viera_factory = viera_factory
        self.viera_store_file = viera_store_file
        self.viera_upstream = viera_upstream
        self.viera = None                       # running VieraServer (or None)
        self.viera_tv = []                      # configured TV addresses (private IPv4, one or several)
        self.viera_discovered = []              # last SSDP discovery result (candidate IPs)
        self.reset()

    # ---------- helpers ----------
    def reset(self):
        """Forget everything from plex.tv (tokens included)."""
        self.pins = {}
        self.token = None
        self.account = None
        self.servers = []
        self.home = []
        self.server = None
        self.uris = []
        self.profiles = []
        self.package = None
        self.widgetlist = None
        self.extras = []
        self.computer_ip = None
        self.build_info = None
        self.others = []                        # "Weitere Server": servers others shared with the chosen profiles
        self.others_scanned = False
        self.others_skipped = []                # profile titles that could not be checked (Plex PIN)
        if getattr(self, 'sync', None) and self.sync.running: self.sync.stop()
        ext.reset(self)

    def _fetched(self, addr, path):
        """Sync server served a file: the device that downloads the app package is the TV (only the device that fetched
        widgetlist.xml first gets it, see LanServer.lock_path). Extensions may bind the helper to it (ext.tv_fetched)."""
        if path != '/' + brand.package_name() or addr.startswith('127.') or addr == '::1': return
        self.tv_fetched = addr
        ext.tv_fetched(self, addr)

    def _need(self, what):
        if what == 'login' and not self.token: raise StepError('not_logged_in')
        if what == 'server' and not self.server: raise StepError('no_server')
        if what == 'package' and not self.package: raise StepError('no_package')

    # ---------- step a: login ----------
    def login_start(self, kind):
        if kind not in ('auth', 'link'): raise StepError('bad_input')
        p = self.plex.create_pin(strong=(kind == 'auth'))
        p['created'] = time.time()
        self.pins[kind] = p
        if kind == 'auth': return {'url': self.plex.auth_url(p['code'])}
        return {'code': p['code'], 'url': 'https://plex.tv/link'}

    def login_poll(self):
        if self.token: return {'done': True}
        if not self.pins: raise StepError('no_pin')
        for kind, p in list(self.pins.items()):
            if time.time() - p['created'] > p['expiresIn']:
                del self.pins[kind]; continue
            tok = self.plex.check_pin(p['id'])
            if tok:
                self._logged_in(tok)
                return {'done': True}
        if not self.pins: raise StepError('pin_expired')
        return {'done': False}

    def _logged_in(self, token):
        self.token = token
        self.pins = {}
        self.account = self.plex.user(token)
        self.refresh_servers()

    def refresh_servers(self):
        self._need('login')
        res = self.plex.resources(self.token)
        try: hits = self.gdm()
        except OSError: hits = []
        self.servers = netutil.merge_servers(res, hits)
        return self.servers

    # ---------- steps b + c: server + profiles ----------
    def choose_server(self, machine_id):
        self._need('login')
        srv = next((s for s in self.servers if s['machineIdentifier'] == machine_id), None)
        if not srv: raise StepError('bad_input')
        if not srv.get('owned') or not srv.get('token'): raise StepError('not_owner')
        if not srv['uris']: raise StepError('no_lan_address')
        uri = netutil.pick_reachable(srv['uris'], machine_id, self.http_get)
        if not uri: raise StepError('unreachable')
        home = self.plex.home_users(self.token)
        self.home = home
        # only Plex Home users: tokens of other shared accounts (friends) are dropped while parsing, never kept
        shared = self.plex.shared_servers(self.token, machine_id, [u['id'] for u in home if not u['guest']])
        self.server = srv
        self.uris = [uri] + [u for u in srv['uris'] if u != uri]
        self.profiles = self._check_profiles(uri, build_profiles(self.account, home, shared, srv['token']))
        self.package = None
        return self.profiles

    def _check_profiles(self, uri, profiles):
        """Read-only check of every token at the PMS: number of libraries it sees (None = token not accepted)."""
        def one(p):
            p['libraries'] = netutil.count_sections(uri, p['token'], self.http_get) if p['token'] else None
            if p['libraries'] is None: p['include'] = False
            return p
        with concurrent.futures.ThreadPoolExecutor(4) as ex:
            return list(ex.map(one, profiles))

    def set_profiles(self, include_ids):
        self._need('server')
        if not isinstance(include_ids, list) or not all(isinstance(i, int) for i in include_ids): raise StepError('bad_input')
        wanted = set(include_ids)
        new = [p['id'] in wanted and bool(p['token']) and p.get('libraries') is not None for p in self.profiles]
        if not any(new): raise StepError('no_profiles')
        for p, inc in zip(self.profiles, new): p['include'] = inc
        self.package = None
        self.others, self.others_scanned, self.others_skipped = [], False, []     # depends on the profiles: search again

    def set_extras(self, specs):
        if not isinstance(specs, list) or len(specs) > 10 or not all(isinstance(s, str) and len(s) < 1024 for s in specs):
            raise StepError('bad_input')
        apps = []
        for s in specs:
            if not s.strip(): continue
            path, wid = package.parse_extra_spec(s)
            try: apps.append(package.read_extra_app(path, wid))
            except package.PackageError as e: raise StepError(e.code, e.detail)
        self.extra_specs = [s for s in specs if s.strip()]
        self.extras = apps
        self.package = None
        return [{'id': a['id'], 'title': a['title'], 'file': a['file']} for a in apps]

    def set_tv_address(self, addr):
        addr = (addr or '').strip()
        if addr and not netutil.is_private_ipv4(addr): raise StepError('bad_input')
        self.tv_address = addr
        self.sync.allow = set([addr]) if addr else set()
        self.update.allow = set([addr]) if addr else set()

    # ---------- optional: other servers ("Weitere Server") ----------
    def others_scan(self):
        """Servers OTHER people shared with the chosen profiles (owned=false in each profile's own plex.tv resources).
        Only the user's own access: owner = this sign-in, Plex Home profiles WITHOUT a Plex PIN via switch (same rule as the
        helper; the setup never asks for PINs), friends never. Every server is checked read-only from this computer over
        plain http (GET /identity, no token). Default: not included (checkbox in the summary)."""
        self._need('server')
        own = self.server['machineIdentifier']
        old = dict((e['machineIdentifier'], e.get('include')) for e in self.others)
        protected = dict((u['id'], u.get('protected')) for u in self.home)
        found, skipped = {}, []

        def collect(p, token):
            for r in self.plex.resources(token):
                mid = r['machineIdentifier']
                if r['owned'] or mid == own or not r.get('token'): continue
                e = found.setdefault(mid, {'machineIdentifier': mid, 'name': r['name'] or mid[:8], 'httpsRequired': r.get('httpsRequired', False),
                                           'connections': r['connections'], 'tokens': {}, 'profiles': [], 'include': bool(old.get(mid))})
                e['tokens'][p['id']] = r['token']
                e['profiles'].append(p['title'])

        for p in self.profiles:
            if not p.get('include') or not p.get('token'): continue
            if p['kind'] == 'owner':
                collect(p, self.token)
            elif p['kind'] == 'home':
                if protected.get(p['id']): skipped.append(p['title']); continue
                try: collect(p, self.plex.switch_home_user(self.token, p['id']))
                except PlexError: skipped.append(p['title'])
        others = sorted(found.values(), key=lambda e: e['name'].lower())

        def probe(e):
            e['uris'] = netutil.other_candidate_uris(e)
            if e['httpsRequired']: e['status'], e['reachable'] = 'https', 0
            elif not e['uris']: e['status'], e['reachable'] = 'none', 0
            else:
                ok = [u for u in e['uris'] if netutil.probe_identity_net(u, self.http_get) == e['machineIdentifier']]
                e['uris'] = ok + [u for u in e['uris'] if u not in ok]          # reachable addresses first
                e['status'], e['reachable'] = ('ok' if ok else 'unreachable'), len(ok)
            if e['status'] not in OTHERS_USABLE: e['include'] = False
            return e
        if others:
            with concurrent.futures.ThreadPoolExecutor(4) as ex: others = list(ex.map(probe, others))
        self.others, self.others_scanned, self.others_skipped = others, True, skipped
        self.package = None
        return None

    def set_others(self, ids):
        """ids: machineIdentifiers to include (checkboxes). Servers that require https (or have no address) cannot be chosen."""
        if not isinstance(ids, list) or len(ids) > 50 or not all(isinstance(i, str) and len(i) <= 64 for i in ids): raise StepError('bad_input')
        wanted = set(ids)
        for e in self.others: e['include'] = e['machineIdentifier'] in wanted and e['status'] in OTHERS_USABLE
        self.package = None

    # ---------- steps d + e: summary + package ----------
    def build(self, reset_pins=False):
        """reset_pins: checkbox "Reset app PINs" (way out of a forgotten main-profile PIN); default keeps the PINs on the TV."""
        self._need('server')
        if self.extra_specs and not self.extras: self.set_extras(self.extra_specs)
        pms_host = self.uris[0].split('//', 1)[1].rsplit(':', 1)[0]
        ip = self.lan_ip(pms_host)
        if not ip: raise StepError('no_lan_ip')
        try:
            base = self.base_loader()
            hcfg = self._prepare_helper(ip) if self.helper_wanted else None
            cfg = package.make_config(self.client_id, self.server, self.uris, self.profiles, ip, self.update.port,
                                      reset_pins=bool(reset_pins), helper=hcfg, others=self.others)
            ext.config(self, cfg)                 # optional extensions of the edition (ext.py); public: nothing
            data = package.build_package(base, cfg)
        except package.PackageError as e:
            raise StepError(e.code, e.detail)
        apps = [{'id': brand.widget_id(), 'title': brand.name(), 'file': brand.package_name(), 'size': len(data)}]
        apps += [{'id': a['id'], 'title': a['title'], 'file': a['file'], 'size': len(a['data'])} for a in self.extras]
        self.widgetlist = package.widgetlist(ip, apps)
        self.package, self.computer_ip = data, ip
        self.app_js = dict(package.release_entries(base)).get('app.js', b'')
        self.app_version = package.app_version(base)
        self.build_info = {'size': len(data), 'profiles': len(cfg['profiles']), 'apps': [a['title'] for a in apps],
                           'appVersion': self.app_version, 'resetPins': bool(reset_pins), 'helper': bool(hcfg),
                           'others': [e['name'] for e in self.others if e.get('include')]}
        if hcfg: self.sign_new = False
        if self.sync.running: self._load_sync()
        return self.build_info

    # ---------- step f: sync ----------
    def _load_sync(self):
        pk = {brand.package_name(): self.package}
        for a in self.extras: pk[a['file']] = a['data']
        self.sync.set_files(sync_files(self.widgetlist, pk))

    def sync_start(self):
        self._need('package')
        self._load_sync()
        try: self.sync.start()
        except OSError as e:
            busy = getattr(e, 'errno', 0) in (48, 98, 10048) or port_in_use(self.sync.port)
            raise StepError('port_busy' if busy else 'port_denied', str(self.sync.port))

    def sync_stop(self):
        self.sync.stop()
        self.sync.unlock()

    # ---------- step g: update server ----------
    def update_start(self):
        if not getattr(self, 'app_js', None):
            try:
                base = self.base_loader()
            except package.PackageError as e:
                raise StepError(e.code, e.detail)
            self.app_js = dict(package.release_entries(base)).get('app.js', b'')
            self.app_version = package.app_version(base)
        self.update.set_files(update_files(self.app_js, self.app_version))
        if self.helper: self.helper.update_on = True
        try: self.update.start()
        except OSError: raise StepError('port_busy', str(self.update.port))

    def update_stop(self):
        self.update.set_files({})
        if self.helper: self.helper.update_on = False
        if not self.update.api: self.update.stop()

    # ---------- optional helper (watchlist + Discover rows; neosetup/helper.py) ----------
    def set_helper(self, enabled, remember=True, address=''):
        address = (address or '').strip()
        if address and not netutil.is_private_ipv4(address): raise StepError('bad_input')
        self.helper_wanted, self.helper_remember, self.helper_address = bool(enabled), bool(remember), address
        self.package = None
        if not enabled:
            self.helper_stop()
            if self.helper_store and service.load_prefs(self.service_ctx()):
                self.helper_uninstall()             # installed permanently: remove all of it, not only the access file
            self.helper_store = None
            helpermod.Store.forget(self.helper_file)

    def _prepare_helper(self, ip):
        """Collect the plex.tv tokens for the helper: owner = this sign-in; Plex Home profiles WITHOUT a Plex PIN via
        switch (the setup never asks for PINs). Key stays the same on re-setup (TVs keep working)."""
        old = self.helper_store
        store = helpermod.Store(old.key if old else None, allow=self.tv_address, sign=old.sign if old else '',
                                sign_old=old.sign_old if old else None)
        store.new_sign()                         # signing key (protocol 2): once, kept on every new setup
        protected = dict((u['id'], u.get('protected')) for u in self.home)
        skipped = []
        for p in self.profiles:
            if not p.get('include') or not p.get('token'): continue
            if p['kind'] == 'owner':
                store.add(p['uuid'] or 'owner', self.token, p['title'], 'owner'); continue
            if p['kind'] != 'home' or protected.get(p['id']):
                skipped.append(p['title']); continue
            try: store.add(p['uuid'], self.plex.switch_home_user(self.token, p['id']), p['title'], 'home')
            except Exception: skipped.append(p['title'])
        if not store.profiles: return None
        if old: store.extra = dict(old.extra)
        ext.helper_store(self, store)
        self.helper_store, self.helper_skipped = store, skipped
        if self.helper_remember: self.save_helper(store)
        else: helpermod.Store.forget(self.helper_file)
        if self.helper: self.helper.store = store
        host = self.helper_address or ip
        return {'url': 'http://%s:%d' % (host, self.update.port or helpermod.HELPER_PORT), 'key': store.key, 'sign': store.sign}

    def save_helper(self, store, change=None):
        """Save the helper file without losing what an installed helper wrote into it meanwhile (fields of ext.live_keys, e.g.
        the TVs it bound - an old copy would remove them and the TV would be refused): see helper.save_fresh. Returns the path."""
        path = self.helper_file or helpermod.store_path()
        helpermod.save_fresh(store, path, ext.live_keys(), change)
        return path

    # ---------- installed helper (background service, service.py) ----------
    def service_ctx(self):
        if self._service_ctx is None: self._service_ctx = service.Ctx()
        return self._service_ctx

    def service_state(self):
        try:
            st = service.status(self.service_ctx(), self.helper_file)
        except Exception:                       # never break the page because of the system check
            return {'installed': False, 'running': False, 'background': False, 'os': service.platform_key(), 'error': True}
        return dict((k, st[k]) for k in ('os', 'installed', 'autostart', 'running', 'background', 'tray', 'trayPossible',
                                         'mode', 'port', 'log', 'program', 'settingsDir', 'sameVersion', 'name'))

    def helper_install(self, tray=True, lang=None):
        """Button "Helfer dauerhaft installieren": needs the remembered access file (made by "Create app package").
        lang: language of the page = language of the helper's name ("<Name> Helfer"/"<Name> Helper") in the system."""
        if not self.helper_store: raise StepError('no_helper')
        ctx = self.service_ctx()
        if lang in ('de', 'en') or self.lang: ctx.lang = lang if lang in ('de', 'en') else self.lang
        if not self.helper_remember:
            self.helper_remember = True
        hfile = self.save_helper(self.helper_store)
        if self.helper: self.helper_stop()                    # free the port for the background helper
        r = service.install(ctx, hfile, self.update.port if self.update.port else helpermod.HELPER_PORT, bool(tray))
        self.service_report = r.to_json()
        return self.service_report

    def helper_uninstall(self, keep_access=False):
        """Button "Helfer entfernen": autostart, program copy, its settings, access file, plex.tv device entry."""
        if not keep_access: self.helper_stop()
        r = service.uninstall(self.service_ctx(), keep_access=bool(keep_access), helper_file=self.helper_file or helpermod.store_path())
        if not keep_access:
            self.helper_store, self.helper_wanted = None, False
            self.package = None
        self.service_report = r.to_json()
        return self.service_report

    def helper_new_sign(self):
        """Button "Create a new signing key" (helper card): the helper refuses every app package made before it (401 no_sig, the
        TV says "create the app package again") - for when an old package or the computer's helper.json may have been copied.
        Profiles, the TV binding of an edition (extra) and the shared key stay. Every TV needs a new app package afterwards."""
        st = self.helper_store
        if not st: raise StepError('no_helper')
        if self.helper_remember: self.save_helper(st, lambda s: s.rotate_sign())   # an installed helper reads it within seconds
        else: st.rotate_sign()
        if self.helper: self.helper.store = st
        self.package = None
        if self.sync.running: self.sync_stop()                   # the package loaded there still has the old key
        self.sign_new = True
        return {'ok': True}

    def helper_tray(self, on):
        try: service.set_tray(self.service_ctx(), bool(on))
        except service.ServiceError as e: raise StepError(e.code)

    def helper_bg(self, run):
        """Start/stop the installed helper now (autostart stays as it is)."""
        ctx = self.service_ctx()
        try:
            if run:
                if self.helper: self.helper_stop()
                service.start_now(ctx)
                service.wait_running(ctx, self.service_state()['port'], 8.0)
            else:
                service.stop_running(ctx)
        except service.ServiceError as e:
            raise StepError(e.code)

    def helper_start(self):
        if not self.helper_store: raise StepError('no_helper')
        if self.service_state().get('background'): raise StepError('helper_background')
        self.helper = helpermod.Helper(self.helper_store, 'plexneo-helper-' + self.client_id[-12:], fetch=self.helper_fetch)
        self.helper.update_on = '/update/app.js' in self.update.files
        if self.helper_remember: self.helper.store_path = self.helper_file
        if self.helper_store.allow: self.update.allow = set([self.helper_store.allow])
        self.update.api = self.helper
        try: self.update.start()
        except OSError:
            self.update.api = None
            raise StepError('port_busy', str(self.update.port))

    def helper_stop(self):
        self.update.api = None
        self.helper = None
        if not self.update.files: self.update.stop()

    # ---------- Panasonic Viera (experimental): viera.py engine wired to the signed-in state ----------
    def _viera_dev_dir(self):
        root = self.viera_repo or os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        return os.path.join(root, 'dist', 'tv-viera', brand.CURRENT['id'])

    def _viera_settings_dir(self):
        return self._viera_ctx().settings_dir()

    def _viera_keep(self):
        """Unpacked folders that must survive a cleanup: the one a prepared root daemon serves from (its config "www")
        and the one the running in-process service uses."""
        keep = []
        try:
            cfg = vieraservice.read_config(vieraservice.config_path(self._viera_ctx()))
            if cfg: keep.append(cfg['www'])
        except Exception:
            pass
        if self.viera and self.viera.running and getattr(self, '_viera_running_www', None): keep.append(self._viera_running_www)
        return keep

    def _viera_embedded_bytes(self):
        data = (self.viera_embedded or vierawww.embedded)()
        self._viera_has_embedded = bool(data)
        return data

    def _viera_local_dir(self):
        """Web app folder available without unpacking or network: explicit viera_www -> dist/tv-viera/<brand> of a repo
        checkout (development) -> an unpacked copy for this version in the settings folder. None if there is none."""
        if self.viera_www: return self.viera_www
        dev = self._viera_dev_dir()
        if os.path.isfile(os.path.join(dev, 'index.html')): return dev
        mine = vierawww.version_dir(self._viera_settings_dir())
        if vierawww.ready(mine): return mine
        return None

    def _viera_www_dir(self, fetch=False):
        """The built Viera web app for this brand and version (order in vierawww.py): local folder -> embedded
        payload/viera.zip (unpacked once) -> with fetch=True the release download (only when an action needs it, never at
        program start). Raises StepError (no_build, or the download/package error) when nothing is available."""
        d = self._viera_local_dir()
        if d: return d
        sd = self._viera_settings_dir()
        try:
            data = self._viera_embedded_bytes()
            if data:
                try:
                    return vierawww.install(data, sd, self._viera_keep())['dir']
                except vierawww.WwwError:
                    pass                        # stale embedded package (other version/brand): try the download
            if not fetch: raise StepError('no_build')
            info = vierawww.download(sd, self.viera_fetch, self._viera_keep())
        except vierawww.WwwError as e:
            raise StepError(e.code, e.detail)
        except OSError as e:                    # settings folder not writable etc.
            raise StepError('viera_disk', str(e)[:120])
        self.viera_package = {'version': info['version'], 'sha256': info['sha256'], 'source': 'download'}
        return info['dir']

    def viera_upload(self, data):
        """A package the user picked in the page (computers that cannot reach GitHub): checked by its stamp (version +
        brand), unpacked like a download. The SHA-256 is shown so it can be compared with SHA256SUMS of the release."""
        if not isinstance(data, (bytes, bytearray)) or not data: raise StepError('bad_input')
        try:
            info = vierawww.install(bytes(data), self._viera_settings_dir(), self._viera_keep())
        except vierawww.WwwError as e:
            raise StepError(e.code, e.detail)
        except OSError as e:
            raise StepError('viera_disk', str(e)[:120])
        self.viera_package = {'version': info['version'], 'sha256': info['sha256'], 'source': 'manual'}
        return dict(self.viera_package, files=info['files'])

    def _viera_has_profiles(self):
        return any(p.get('include') and p.get('token') and p.get('kind') in ('owner', 'home') for p in self.profiles)

    def _viera_ctx(self):
        return self.service_ctx()

    def viera_setup_text(self):
        """The setup.json TEXT for the chosen server + profiles - the SAME tokens/server the Samsung package embeds
        (package.make_config / the build() path), produced from the signed-in state. The Viera web server serves this
        text to the configured TV only (viera.py enforces it). No computer/helper block: the Viera app reads it directly."""
        self._need('server')
        cfg = package.make_config(self.client_id, self.server, self.uris, self.profiles, others=self.others)
        if not cfg.get('profiles'): raise StepError('no_profiles')
        return json.dumps(cfg, indent=1, ensure_ascii=False)

    def _viera_addrs(self, addresses):
        if isinstance(addresses, str):
            parts = re.split(r'[\s,]+', addresses.strip())
        elif isinstance(addresses, list):
            parts = []
            for a in addresses:
                if not isinstance(a, str): raise StepError('bad_input')
                parts += re.split(r'[\s,]+', a.strip())
        else:
            raise StepError('bad_input')
        return [p for p in parts if p]

    def viera_set_tv(self, addresses):
        """Validate the TV address(es): one or several private IPv4 addresses (several Panasonic TVs share one helper).
        A public address is refused (the tokens must never leave the home network)."""
        ips = self._viera_addrs(addresses)
        for ip in ips:
            if not netutil.is_private_ipv4(ip): raise StepError('bad_input')
        self.viera_tv = list(dict.fromkeys(ips))      # dedupe, keep order
        return self.viera_tv

    def viera_discover(self):
        """Scan the LAN for a Panasonic Viera via SSDP/UPnP; returns candidate private IPv4 addresses to pre-fill the
        field. Never blocks the UI for long and never raises on no network (returns []); pre-fills only when nothing set."""
        try: ips = self.ssdp()
        except OSError: ips = []
        ips = [ip for ip in dict.fromkeys(ips or []) if netutil.is_private_ipv4(ip)]
        self.viera_discovered = ips
        if ips and not self.viera_tv: self.viera_tv = list(ips)
        return ips

    def _viera_own_ip(self):
        towards = None
        if self.uris:
            try: towards = self.uris[0].split('//', 1)[1].rsplit(':', 1)[0]
            except IndexError: towards = None
        return self.computer_ip or self.lan_ip(towards)

    def viera_start(self):
        """Start the Viera DNS (:53) + web server (:80) for the configured TV(s). Reports clearly if the built dir is
        absent (building it is out of scope) or the ports need root."""
        if self.viera and self.viera.running: return self.viera_state()
        setup_text = self.viera_setup_text()                   # raises no_server / no_profiles
        if not self.viera_tv: raise StepError('no_tv')
        own = self._viera_own_ip()
        if not own: raise StepError('no_lan_ip')
        www = self._viera_www_dir(fetch=True)                  # may load the release package once (vierawww.py)
        if not os.path.isfile(os.path.join(www, 'index.html')): raise StepError('no_build')
        upstream = self.viera_upstream or netutil.upstream_dns() or own
        store = self.viera_store_file or os.path.join(settings.settings_dir(), 'viera-store.json')
        srv = self.viera_factory(www, setup_text, brand.CURRENT['id'], list(self.viera_tv), own, upstream, store)
        try:
            srv.start()
        except OSError as e:
            busy = getattr(e, 'errno', 0) in (48, 98, 10048) or port_in_use(80)
            raise StepError('port_busy' if busy else 'port_denied', '53/80')
        self.viera = srv
        self._viera_running_www = www
        return self.viera_state()

    def viera_stop(self):
        if self.viera:
            self.viera.stop()
        self.viera = None

    def viera_autostart(self, enable):
        """Prepare (or remove) the root autostart files (vieraservice.py). Preparing writes a root-only config + a unit
        the user loads with sudo; it needs no root itself. Returns the service state (incl. the sudo commands to show)."""
        ctx = self._viera_ctx()
        if not enable:
            return vieraservice.remove(ctx)
        if not vieraservice.status(ctx)['supported']: raise StepError('viera_unsupported')
        if not self.viera_tv: raise StepError('no_tv')
        own = self._viera_own_ip()
        if not own: raise StepError('no_lan_ip')
        setup_text = self.viera_setup_text()                   # raises no_server / no_profiles before any download
        www = self._viera_www_dir(fetch=True)                  # the root daemon serves from this folder
        if not os.path.isfile(os.path.join(www, 'index.html')): raise StepError('no_build')
        cfg = {'tvIps': list(self.viera_tv), 'www': www, 'ownIp': own,
               'upstream': self.viera_upstream or netutil.upstream_dns() or own,
               'brand': brand.CURRENT['id'], 'setupText': setup_text}
        return vieraservice.prepare(ctx, cfg)

    def viera_state(self):
        """Page state for the Viera panel (never tokens): configured?, running?, TV + discovered addresses, own LAN IP,
        where the web app comes from (www: ready = available here, embedded = unpacked from this program on first start,
        download = loaded once from the release on first start; the page then also offers the manual package), and the
        autostart (service) state with its sudo commands. Never downloads anything itself."""
        try: www = self._viera_local_dir()
        except Exception: www = None
        if www: src = 'ready'
        else:
            if self._viera_has_embedded is None:
                try: self._viera_embedded_bytes()
                except Exception: self._viera_has_embedded = False
            src = 'embedded' if self._viera_has_embedded else 'download'
        try: svc = vieraservice.status(self._viera_ctx())
        except Exception: svc = {'os': service.platform_key(), 'supported': False, 'prepared': False, 'installed': False, 'error': True}
        return {'experimental': True, 'host': viera.VIERA_HOST,
                'configured': bool(self.server) and self._viera_has_profiles(),
                'running': bool(self.viera and self.viera.running),
                'tv': list(self.viera_tv), 'discovered': list(self.viera_discovered),
                'ownIp': self._viera_own_ip(),
                'build': src != 'download', 'buildDir': www or '', 'www': src,
                'package': vierawww.zip_name(), 'releasePage': vierawww.release_page(), 'lastPackage': self.viera_package,
                'service': svc}

    def finish(self):
        """Setup done: stop the sync server and drop all setup tokens from memory (the TV has its copy). A running
        optional helper keeps its own plex.tv tokens of the chosen profiles (memory, or the 0600 file if remembered).
        A running Viera server keeps its own copy of setup.json too and is only stopped on shutdown()/quit."""
        self.sync_stop()
        self.reset()

    def shutdown(self):
        """Program ends (Ctrl+C or the "Quit" button): stop every server and forget all tokens in memory."""
        self.sync_stop()
        self.helper_stop()
        self.viera_stop()
        self.update.set_files({})
        self.update.stop()
        self.reset()

    # ---------- preferences ----------
    def set_prefs(self, lang=None, remember=None):
        if lang is not None:
            if lang not in ('de', 'en'): raise StepError('bad_input')
            self.lang = lang
        if remember is not None: self.remember = bool(remember)
        if self.remember:
            settings.save({'clientIdentifier': self.client_id, 'lang': self.lang, 'extras': self.extra_specs,
                           'tvAddress': self.tv_address}, self.settings_file)
        else:
            settings.forget(self.settings_file)

    # ---------- UI state (no tokens!) ----------
    def public_state(self):
        def ev(srv):
            return [{'t': int(t), 'client': c, 'path': p, 'status': s} for t, c, p, s in srv.events[-30:]]
        return {
            'clientId': self.client_id[:8] + '…',
            'lang': self.lang, 'remember': self.remember, 'tvAddress': self.tv_address, 'tvFetched': self.tv_fetched,
            'pending': sorted(self.pins),
            'loggedIn': bool(self.token),
            'account': {'title': self.account['title'], 'thumb': self.account['thumb']} if self.account else None,
            'servers': [{'id': s['machineIdentifier'], 'name': s['name'], 'owned': s['owned'], 'lan': s['lan'],
                         'foreign': bool(s.get('foreign')), 'uris': s['uris'], 'version': s.get('version', '')}
                        for s in self.servers],
            'server': {'id': self.server['machineIdentifier'], 'name': self.server['name'], 'uri': self.uris[0]} if self.server else None,
            'profiles': [{'id': p['id'], 'title': p['title'], 'thumb': p['thumb'], 'kind': p['kind'], 'include': p['include'],
                          'hasToken': bool(p['token']), 'libraries': p.get('libraries'), 'restricted': p['restricted']}
                         for p in self.profiles],
            'extras': [{'id': a['id'], 'title': a['title'], 'file': a['file']} for a in self.extras],
            # other servers: names, status and profile titles only (no tokens, no addresses)
            'others': {'scanned': self.others_scanned, 'skipped': self.others_skipped,
                       'list': [{'id': e['machineIdentifier'], 'name': e['name'], 'status': e['status'], 'include': bool(e.get('include')),
                                 'profiles': e['profiles'], 'reachable': e.get('reachable', 0)} for e in self.others]},
            'extraSpecs': self.extra_specs,
            'package': self.build_info,
            'computer': self.computer_ip,
            'sync': {'running': self.sync.running, 'port': self.sync.port, 'lockedTo': self.sync.locked_to, 'events': ev(self.sync)},
            'update': {'running': self.update.running and bool(self.update.files), 'port': self.update.port, 'events': ev(self.update)},
            'helper': {'configured': bool(self.helper_store), 'wanted': self.helper_wanted, 'remember': self.helper_remember,
                       'address': self.helper_address, 'running': bool(self.update.running and self.update.api),
                       'port': self.update.port, 'profiles': self.helper_store.summary() if self.helper_store else [],
                       'skipped': self.helper_skipped, 'events': ev(self.update) if self.update.api else [],
                       'service': self.service_state(), 'report': self.service_report, 'signNew': self.sign_new},
            'viera': self.viera_state(),
            'ext': ext.state(self),
        }
