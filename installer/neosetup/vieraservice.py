"""Autostart (persistence) for the Panasonic Viera capability - honest about the root requirement.

The optional helper (service.py) binds one non-privileged port (32499) and installs a per-user autostart without any
special rights. The Viera capability is different: it needs the DNS port 53 and the web port 80, and binding ports
below 1024 needs ROOT. Silently installing a root service behind a button would be surprising and hard to undo, so
this module takes the honest, auditable path instead:

  * it GENERATES a ready-to-use autostart unit (a macOS LaunchDaemon, or a Linux systemd *system* unit) plus a small
    root-only config file, both written into the per-user settings folder, and
  * it hands the user the exact one-line `sudo` command that loads it (shown in the Viera panel).

The generated unit starts this very program with `--viera-daemon <config>`, which rebuilds the VieraServer from the
config and runs it (see run_daemon / app.py). Everything stays offline and testable: writing the files needs no root,
only the final load command does.

HONEST CONSEQUENCE (wired into the UI): while the service runs, the TV's DNS for the one hijacked hostname points at
this computer. If the computer is off or the service is down, the TV can no longer resolve that hostname and - until
its DNS is set back - loses the Viera app's path to Plex. Everything else on the TV keeps working (every other
hostname is forwarded unchanged), but the computer must stay on for the Viera app. Remove the autostart to undo it.

Windows is not offered an automatic unit here (no comparable "run as SYSTEM on boot, bind :53/:80" one-liner); the
panel explains the manual route instead. Only this program's own files/paths are touched; nothing needs root to set up.
"""
import json
import os
import re
import sys
import time

from . import brand, service


def platform_key():
    return service.platform_key()


def label(ctx):
    """launchd label / systemd unit base, per brand, distinct from the helper's ("...helper"): io.github.<owner>.<slug>.viera."""
    owner = re.sub(r'[^a-z0-9-]', '', (brand.CURRENT.get('repo') or 'local/x').split('/')[0].lower()) or 'local'
    return 'io.github.%s.%s.viera' % (owner, brand.CURRENT['slug'])


def config_path(ctx):
    return ctx.p.join(ctx.settings_dir(), 'viera-daemon.json')


def store_path(ctx):
    return ctx.p.join(ctx.settings_dir(), 'viera-store.json')


def log_path(ctx):
    return ctx.p.join(ctx.settings_dir(), 'viera.log')


def staged_unit(ctx):
    """The generated unit file in the settings folder (the user copies it to the system path with sudo)."""
    if ctx.os == 'mac': return ctx.p.join(ctx.settings_dir(), label(ctx) + '.plist')
    if ctx.os == 'linux': return ctx.p.join(ctx.settings_dir(), label(ctx) + '.service')
    return ''


def system_path(ctx):
    """Where the unit must live to run on boot (root-owned)."""
    if ctx.os == 'mac': return '/Library/LaunchDaemons/' + label(ctx) + '.plist'
    if ctx.os == 'linux': return '/etc/systemd/system/' + label(ctx) + '.service'
    return ''


def program_args(ctx, cfg_path):
    """Command the autostart runs: this program with --viera-daemon <config> (no icon, runs as root)."""
    pg = ctx.program
    if pg['kind'] == 'exe':
        args = [pg['src']]
    else:
        args = [pg['python'] or sys.executable, pg['src']]
    args += ['--viera-daemon', cfg_path]
    if ctx.env.get('PLEXNEO_SETUP_DIR'):
        args += ['--setup-dir', ctx.env['PLEXNEO_SETUP_DIR']]
    return args


def launchd_plist(ctx, args):
    import plistlib
    return plistlib.dumps({
        'Label': label(ctx), 'ProgramArguments': list(args), 'RunAtLoad': True,
        'KeepAlive': True, 'ProcessType': 'Background',
        'StandardOutPath': log_path(ctx), 'StandardErrorPath': log_path(ctx),
    })


def systemd_unit(ctx, args):
    return ('[Unit]\n'
            'Description=%s Panasonic Viera DNS + web (experimental, home network only)\n'
            'After=network.target\n\n'
            '[Service]\n'
            'Type=simple\n'
            'User=root\n'                       # ports 53 and 80 need root
            'ExecStart=%s\n'
            'Restart=on-failure\n'
            'RestartSec=15\n\n'
            '[Install]\n'
            'WantedBy=multi-user.target\n') % (brand.name(), ' '.join(service._systemd_quote(a) for a in args))


def unit_text(ctx, args):
    if ctx.os == 'mac': return launchd_plist(ctx, args)
    if ctx.os == 'linux': return systemd_unit(ctx, args).encode('utf-8')
    return b''


def commands(ctx):
    """The exact sudo commands the panel shows (load / remove). Empty dict on an unsupported OS."""
    lb, sp, up = label(ctx), system_path(ctx), staged_unit(ctx)
    if ctx.os == 'mac':
        return {'install': 'sudo cp "%s" "%s" && sudo launchctl bootstrap system "%s"' % (up, sp, sp),
                'remove': 'sudo launchctl bootout system/%s; sudo rm "%s"' % (lb, sp)}
    if ctx.os == 'linux':
        return {'install': 'sudo cp "%s" "%s" && sudo systemctl daemon-reload && sudo systemctl enable --now %s.service' % (up, sp, lb),
                'remove': 'sudo systemctl disable --now %s.service; sudo rm "%s"; sudo systemctl daemon-reload' % (lb, sp)}
    return {}


def make_config(cfg):
    """Validate + normalise the config the daemon reads. Raises ValueError on anything missing/odd."""
    tv = cfg.get('tvIps') or []
    if not isinstance(tv, list) or not tv or not all(isinstance(x, str) for x in tv):
        raise ValueError('tvIps')
    for k in ('www', 'ownIp', 'upstream', 'brand', 'setupText', 'store'):
        if not isinstance(cfg.get(k), str) or not cfg[k]:
            raise ValueError(k)
    return {'kind': 'plexneo-viera-daemon', 'schema': 1, 'tvIps': list(tv), 'www': cfg['www'], 'ownIp': cfg['ownIp'],
            'upstream': cfg['upstream'], 'brand': cfg['brand'], 'store': cfg['store'],
            'screen': cfg.get('screen') or '1280x720', 'setupText': cfg['setupText']}


def read_config(path):
    try:
        with open(path, encoding='utf-8') as f: d = json.load(f)
    except (OSError, ValueError):
        return None
    if not isinstance(d, dict) or d.get('kind') != 'plexneo-viera-daemon': return None
    try: return make_config(d)
    except ValueError: return None


def prepare(ctx, cfg):
    """Write the root-only config (tokens, 0600) and the autostart unit into the settings folder, ready to be loaded
    with the shown sudo command. Returns the status plus the files written. Needs NO root (only the load step does)."""
    full = dict(make_config(dict(cfg, store=store_path(ctx))))
    sd = ctx.settings_dir()
    os.makedirs(sd, exist_ok=True)
    _write(config_path(ctx), json.dumps(full, indent=1).encode('utf-8'), 0o600)   # setupText = tokens -> owner-only
    _write(staged_unit(ctx), unit_text(ctx, program_args(ctx, config_path(ctx))), 0o644)
    return status(ctx)


def remove(ctx):
    """Delete the generated config + staged unit from the settings folder (the system copy is removed by the shown
    sudo command - we never touch root-owned files here)."""
    for p in (config_path(ctx), staged_unit(ctx)):
        if p:
            try: os.remove(p)
            except OSError: pass
    return status(ctx)


def status(ctx):
    osk = ctx.os
    sp, up = system_path(ctx), staged_unit(ctx)
    prepared = bool(up) and os.path.isfile(config_path(ctx)) and os.path.isfile(up)
    installed = bool(sp) and os.path.isfile(sp)
    return {'os': osk, 'supported': osk in ('mac', 'linux'), 'prepared': prepared, 'installed': installed,
            'configPath': config_path(ctx), 'unitPath': up, 'systemPath': sp, 'label': label(ctx),
            'commands': commands(ctx)}


def _write(path, data, mode):
    tmp = path + '.tmp'
    with open(tmp, 'wb') as f: f.write(data)
    try: os.chmod(tmp, mode)
    except OSError: pass
    os.replace(tmp, path)


def run_daemon(cfg_path):
    """Entry point of the generated autostart unit (app.py --viera-daemon): rebuild the VieraServer from the config
    and run it until stopped. Runs as root (ports 53 + 80). Reports to stdout/the unit's log."""
    from . import viera
    cfg = read_config(cfg_path)
    if not cfg:
        sys.stderr.write('viera daemon: config missing or invalid: %s\n' % cfg_path)
        return 2
    srv = viera.VieraServer(cfg['www'], cfg['setupText'], cfg['brand'], cfg['tvIps'], cfg['ownIp'], cfg['upstream'],
                            store_path=cfg['store'], screen=cfg['screen'])
    try:
        srv.start()
    except OSError as e:
        sys.stderr.write('viera daemon: cannot bind ports 53/80 (need root?): %s\n' % e)
        return 1
    sys.stdout.write('%s Viera daemon running: DNS :%d + web :%d for %s -> %s\n' % (
        brand.name(), srv.dns.port, srv.http.port, cfg['tvIps'], cfg['ownIp']))
    sys.stdout.flush()
    try:
        while True: time.sleep(3600)
    except KeyboardInterrupt:
        pass
    finally:
        srv.stop()
    return 0
