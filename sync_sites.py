"""Add every new website found in IIS to the dashboard and the IIS controller lists.

Run on the VPS after installing new websites (Add New Websites.cmd does this).
It only adds websites. It never removes or changes the ones already listed.
A website is picked up when its IIS folder is C:\\Sites\\BusinessWebsites\\<repo>\\publish
(ASP.NET) or ...\\<repo>\\site (static HTML) and it has one *.duckdns.org host name.
"""
import json, ntpath, os, re, shutil, subprocess, sys
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SITES_DIR = os.environ.get('WB_SITES', r'C:\Sites\BusinessWebsites')
CONTROLLER = Path(os.environ.get('WB_CONTROLLER', r'C:\Tools\WebBloom-IIS'))
APPCMD = Path(os.environ.get('WINDIR', r'C:\Windows')) / 'System32' / 'inetsrv' / 'appcmd.exe'
HOST = re.compile(r'[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.duckdns\.org')


def read(path):
    return json.loads(Path(path).read_text(encoding='utf-8-sig'))


def iis_sites(xml_text):
    """[(iis name, {host names}, physical folder)] from `appcmd list site /config /xml`."""
    out = []
    for site in ET.fromstring(xml_text).iter('site'):
        hosts = {b.get('bindingInformation', '').split(':', 2)[-1].lower() for b in site.iter('binding')}
        hosts.discard('')
        vdir = next(site.iter('virtualDirectory'), None)
        folder = os.path.expandvars(vdir.get('physicalPath', '')) if vdir is not None else ''
        out.append((site.get('name', ''), hosts, folder))
    return out


def local(folder):
    """Windows path to a path this script can open (the same path on Windows)."""
    return Path(folder) if os.name == 'nt' else Path(os.environ.get('WB_FAKE_ROOT', '/')) / folder.replace('\\', '/').replace(':', '')


def photo(key, source):
    if not source.is_file() or source.suffix.lower() not in ('.webp', '.jpeg', '.jpg', '.png'):
        return ''
    target = ROOT / 'public' / 'img' / (key + source.suffix.lower())
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(source, target)
    return '/img/' + target.name


def describe(key, iis_name, host, folder, kind):
    base = local(folder)
    if kind == 'publish':
        c = read(base / 'Content' / 'catalog.json')
        phone = re.sub(r'\D', '', c.get('businessWhatsApp') or (c.get('phone') if c.get('contactMode') == 'whatsapp' else '') or '')
        shown = re.sub(r'\D', '', c.get('displayPhone') or '')
        direct = 'https://wa.me/' + phone if phone else ('tel:+' + shown if shown.startswith('961') else 'Unavailable')
        hero = (c.get('hero') or '').lstrip('/')
        return dict(id=key, name=c.get('brand') or key, domain=host, planned=False,
                    category=c.get('category') or 'Boutique', count=len(c.get('products', [])), iis=iis_name,
                    image=photo(key, base / 'wwwroot' / hero) if hero else '', ig=c.get('instagram') or '',
                    direct=direct, ref='main')
    c = read(base / 'catalog.json')
    title = re.search(r'<title>([^<]*)', (base / 'index.html').read_text(encoding='utf-8', errors='ignore'))
    name = title.group(1).split('·')[-1].split('|')[-1].strip() if title else key
    return dict(id=key, name=name or key, domain=host, planned=True, category='Shop', count=len(c),
                iis='', image=photo(key, base / c[0]['img']) if c else '', ig='', direct='Unavailable', ref='main')


def sync(xml_text):
    path = ROOT / 'sites.json'
    sites = read(path)
    known_ids = {s['id'] for s in sites}
    known_hosts = {s['domain'] for s in sites}
    prefix = SITES_DIR.rstrip('\\').lower() + '\\'
    added, skipped = [], []
    for iis_name, hosts, folder in iis_sites(xml_text):
        f = ntpath.normpath(folder).rstrip('\\')
        if not f.lower().startswith(prefix):
            continue
        parts = f[len(prefix):].split('\\')
        if len(parts) != 2 or parts[1].lower() not in ('publish', 'site'):
            continue
        key, kind = parts[0].lower(), parts[1].lower()
        if key in known_ids:
            continue
        if not re.fullmatch(r'[a-z0-9-]+', key):
            skipped.append(f'{key}: folder name must be lowercase letters, digits and dashes'); continue
        if len(hosts) != 1 or not HOST.fullmatch(next(iter(hosts))):
            skipped.append(f'{key}: needs exactly one *.duckdns.org host in IIS (has {", ".join(sorted(hosts)) or "none"})'); continue
        host = next(iter(hosts))
        if host in known_hosts:
            skipped.append(f'{key}: {host} is already used by another website'); continue
        try:
            entry = describe(key, iis_name, host, f, kind)
        except (OSError, ValueError, KeyError, IndexError) as e:
            skipped.append(f'{key}: could not read the shop files ({e.__class__.__name__})'); continue
        if not entry['image']:
            skipped.append(f'{key}: no shop photo found'); continue
        sites.append(entry); known_ids.add(key); known_hosts.add(host); added.append(entry)
    if added:
        sites.sort(key=lambda s: s['name'].lower())
        text = json.dumps(sites, indent=2)
        for target in (path, ROOT / 'Control' / 'inventory.json', CONTROLLER / 'inventory.json'):
            if target == path or target.is_file():
                if target.is_file():
                    shutil.copyfile(target, str(target) + '.bak')
                target.write_text(text, encoding='utf8')
    return sites, added, skipped


if __name__ == '__main__':
    xml_text = sys.stdin.read() if '--stdin' in sys.argv else subprocess.run(
        [str(APPCMD), 'list', 'site', '/config', '/xml'], capture_output=True, text=True, check=True).stdout
    sites, added, skipped = sync(xml_text)
    for s in added:
        print('Added   ', s['name'], '-', s['domain'])
    for line in skipped:
        print('Skipped ', line)
    print(f'{len(added)} new, {len(sites)} websites in total.')
    if added:
        print('Restart the controller and the dashboard to see them.')
