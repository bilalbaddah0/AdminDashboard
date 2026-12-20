"""Read the two approved review sets. Rebuild the standalone dashboard inventory."""
from pathlib import Path
import csv,json,shutil
root=Path(__file__).resolve().parent
old=root.parent/'ContactReview30'
new=root.parent/'PrivateReview9'
assets=root/'public'/'img'
assets.mkdir(parents=True,exist_ok=True)
def read(f):return json.loads(f.read_text(encoding='utf-8-sig'))
def rows(f):return list(csv.DictReader(f.open(encoding='utf-8-sig')))
def photo(n,path):
 assert path.is_file() and path.suffix in ('.webp','.jpeg','.jpg','.png')
 shutil.copyfile(path,assets/(n+path.suffix))
 return '/img/'+n+path.suffix
sites=[]
contacts={r['repo']:r for r in rows(old/'verified.csv')}
commits=read(old/'contact-commits.json')
for n in 'mantoujet-al-sendyana mawasem-al-day3aa mounet-em-dib ravan-by-jinan thimar-al-reef artisaura aunty-scrunchies beit-el-hrajle dino-can-bake majdamouna c-bio-jaoude cali-lotion-candle cuisine-et-delices jarful-of-taste kana-simply-handmade khan-al-khawaja lebanese-blackberries men-boustani the-foodie-and-the-woodie the-studio-oat goudar kanafar olisud qemam thymescape l-atelier-du-beurre mellas my-loaf up-a-notch z-greens'.split():
 c=read(old/n/'src/Content/catalog.json')
 conf=read(old/n/'deployment/site.json')
 host={'kanafar':'kanafarr','mellas':'mellass'}.get(n,n)+'.duckdns.org'
 assert conf['slug']==n and conf['domain']==host
 sites.append(dict(id=n,name=conf['name'],domain=host,planned=False,category=c['category'],count=len(c['products']),iis=conf['iisName'],image=photo(n,old/n/'src/wwwroot'/c['hero'].lstrip('/')),ig=c['instagram'],direct=contacts[n]['direct'],ref=commits[n]))
newnames=["icon-tripoli","vanomode-lb","lilys-corner-lb","prettyoutletms","shebold-lb","scent-withlove","nour-fashion-beirut","sportcenter-lb","kicksports-lb"]
for r in rows(new/'PRIVATE-REVIEW.csv'):
 n=r['repo'].split('/')[1]
 assert n in newnames and r['hostname']==n+'.duckdns.org'
 c=read(new/n/'catalog.json')
 category=('Fashion' if n in newnames[:4]+[newnames[6]] else 'Sportswear' if n in newnames[-2:] else 'Fragrance')
 sites.append(dict(id=n,name=r['shop'],domain=r['hostname'],planned=True,category=category,count=len(c),iis='',image=photo(n,new/n/c[0]['img']),ig=r['profile'],direct=('tel:+961'+r['contact'][4:] if r['contact'].startswith('tel:') else r['contact']),ref={'sportcenter-lb':'c5df7117e06912a3fc9143d684369de65703650e','kicksports-lb':'32284f5a03fc5fd1427b7b9dd10c06840dc83de6'}.get(n,r['commit'])))
assert len(sites)==len(set(s['domain'] for s in sites))==39
(root/'sites.json').write_text(json.dumps(sorted(sites,key=lambda s:s['name']),indent=2),encoding='utf8')
shutil.copyfile(new/'icon-tripoli/sans.woff2',root/'public/sans.woff2')
shutil.copyfile(new/'icon-tripoli/dmsans-OFL.txt',root/'public/dmsans-OFL.txt')
print(len(sites),'sites')


