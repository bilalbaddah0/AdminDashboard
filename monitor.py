"""HTTPS homepage checks. Targets come from the local inventory only."""
import http.client, ssl, socket, time, re, html, ipaddress, unicodedata, json
from pathlib import Path
ROOT=Path(__file__).resolve().parent
SITES={x['id']:x for x in json.loads((ROOT/'sites.json').read_text(encoding='utf-8-sig'))}
assert len(SITES)==39 and len({s['domain'] for s in SITES.values()})==39
for key,s in SITES.items():
    if not re.fullmatch(r'[a-z0-9-]+',key) or s['domain']!={'kanafar':'kanafarr','mellas':'mellass'}.get(key,key)+'.duckdns.org':
        raise ValueError('Invalid site inventory')
TLS=ssl.create_default_context()
class PublicConnection(http.client.HTTPSConnection):
    def connect(self):
        addresses=socket.getaddrinfo(self.host,443,type=socket.SOCK_STREAM)
        if not addresses or any(not ipaddress.ip_address(a[4][0]).is_global or ipaddress.ip_address(a[4][0]).is_multicast for a in addresses):
            raise ValueError("Non-public address")
        family,kind,proto,_,addr=sorted(addresses,key=lambda a:a[0]!=socket.AF_INET)[0]
        raw=socket.socket(family,kind,proto)
        try:
            raw.settimeout(self.timeout)
            raw.connect(addr)
            self.sock=self._context.wrap_socket(raw,server_hostname=self.host)
        except Exception:
            raw.close()
            raise

def normalize(s):
    return re.sub('[^a-z0-9]','',unicodedata.normalize('NFKD',html.unescape(s)).lower())
def matches(site,body):
    title=re.search(r'<title[^>]*>([^<]+)</title>',body,re.I)
    if not title:return False
    return normalize(site['name']) in normalize(title[1])
def probe(key):
    site=SITES[key]
    conn=PublicConnection(site['domain'],timeout=8,context=TLS)
    start=time.monotonic()
    verified=False
    result={'id':key,'code':None,'expires':None,'ms':None}
    try:
        conn.request('GET','/',headers={'User-Agent':'WebBloom-Monitor/1.0','Accept':'text/html','Connection':'close'})
        result['expires']=int(ssl.cert_time_to_seconds(conn.sock.getpeercert()['notAfter']))
        response=conn.getresponse()
        result['ms']=max(1,round(1000*(time.monotonic()-start)))
        result['code']=response.status
        if response.status!=200:
            detail='HTTP '+str(response.status)+(' · Redirect not followed' if 300<=response.status<400 else '')
        elif response.headers.get_content_type()!='text/html':
            detail='Expected an HTML homepage'
        elif not matches(site,response.read(32768).decode('utf8','replace')):
            detail='Homepage title did not match the shop'
        else:
            verified=True
            detail='HTTPS and homepage title verified'
    except socket.gaierror:detail='DNS lookup failed'
    except ssl.SSLCertVerificationError:detail='Certificate validation failed'
    except ssl.SSLError:detail='TLS handshake failed'
    except TimeoutError:detail='Connection timed out'
    except ConnectionRefusedError:detail='Connection refused'
    except ConnectionResetError:detail='Connection reset'
    except ValueError:detail='Non-public address blocked'
    except (OSError,http.client.HTTPException):detail='No valid HTTPS response'
    finally:conn.close()
    result.update(status='online' if verified else 'attention',detail=detail,checked=int(time.time()))
    return result

