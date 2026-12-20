import os
import discovery
from functools import lru_cache
public = {}
import youtube
import argparse
import ipaddress
import json
import re
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlsplit
from xml.sax.saxutils import escape

catalog = json.loads(Path('catalog.json').read_text())
for key, (_, channel, _) in catalog.items():
    if not re.fullmatch('[a-zA-Z0-9_-]{11}', key) or not re.fullmatch('[a-zA-Z0-9_-]+', channel):
        raise ValueError(key)

ns = ('xmlns="http://www.w3.org/2005/Atom" xmlns:media="http://search.yahoo.com/mrss/" '
      'xmlns:yt="http://gdata.youtube.com/schemas/2007" xmlns:gd="http://schemas.google.com/g/2005" '
      'xmlns:openSearch="http://a9.com/-/spec/opensearch/1.1/"')
stamp = '2026-01-01T00:00:00Z'
api = '/feeds/api/'


def asset(key, ext):
    return Path('media')/(key+'.'+ext)


def ready(key):
    return all(asset(key, ext).is_file() for ext in ('mp4','json','jpg'))


def entry(base, key, remote=None):
    stamp = remote[3] if remote else "2026-01-01T00:00:00Z"
    title, author, desc = map(escape, remote[:3] if remote else catalog[key])
    url = base+api+'videos/'+key
    media = ''
    state = ''
    stats = ''
    channel = author
    if not remote and ready(key):
        media = f'<media:player url="{base}/getvideo/{key}"/>'
        seconds = int(asset(key,'json').read_text())
        media += f'<media:thumbnail url="{base}/thumb/{key}" width="160" height="90"/><yt:duration seconds="{seconds}"/>'
        for fmt in (3,8):
            media += (f'<media:content url="{base}/getvideo/{key}" medium="video" type="video/mp4" '
                      f'duration="{seconds}" expression="full" isDefault="{str(fmt==3).lower()}" yt:format="{fmt}"/>')
    else:
        state = '<app:control xmlns:app="http://www.w3.org/2007/app"><yt:state name="restricted" reasonCode="limitedSyndication">Indisponible</yt:state></app:control>'
        title = '[INDISPONIBLE] ' +title
        desc = 'Aucune source autorisée disponible. '+desc
    if remote:
        media = f'<media:thumbnail url="{base}/thumbnail/{key}" width="120" height="90"/>'
        channel = escape(remote[4] or author)
        if str(remote[5]).isdigit():
            stats = f'<yt:statistics viewCount="{remote[5]}"/>'
        if remote[6]:
            media += f'<yt:duration seconds="{remote[6]}"/>'
    alternate = f'<link rel="alternate" href="https://www.youtube.com/watch?v={key}"/>' if remote else ''
    return f"""<entry {ns}>
<id>{url}</id>{alternate}<published>{stamp}</published><updated>{stamp}</updated>
<category scheme="http://schemas.google.com/g/2005#kind" term="http://gdata.youtube.com/schemas/2007#video"/>
<title type="text">{title}</title><content type="text">{desc}</content>
<author><name>{author}</name><uri>{base}{api}users/{channel}</uri></author>
<link rel="self" href="{url}" type="application/atom+xml"/>
<link rel="http://gdata.youtube.com/schemas/2007#video.related" href="{url}/related" type="application/atom+xml"/>
<media:group><media:title type="plain">{title}</media:title><media:description type="plain">{desc}</media:description>
<media:credit role="uploader" scheme="urn:youtube">{author}</media:credit><yt:videoid>{key}</yt:videoid>{media}</media:group>{stats}{state}</entry>"""


def feed(base, path, params):
    route = path[len(api):].rstrip('/').split('/')
    if len(route)>=2 and route[0]=='videos' and route[1] in public:
        if len(route)==2:
            return entry(base,route[1],public[route[1]])
        if route[2:]==['related']:
            route = ['users',public[route[1]][4] or 'unknown','uploads']
    remote = {}
    keys = list(catalog)
    if os.getenv('YOUTUBE_API_KEY') and route[0] in ('standardfeeds','videos') and len(route)<=3 and (
            route[0]=='standardfeeds' or route==['videos'] or (len(route)==2 and route[1] not in catalog)):
        try:
            remote = youtube.lookup(route,params)
        except (OSError,ValueError,KeyError,TypeError) as exc:
            raise ConnectionError('YouTube metadata unavailable') from exc
        if route[0]=='videos' and len(route)==2:
            return entry(base,route[1],remote[route[1]]) if route[1] in remote else None
    if route == ['videos']:
        words = params.get('q',params.get('vq',['']))[0].casefold().split()
        keys = [k for k in keys if all(w in ' '.join(catalog[k]).casefold() for w in words)]
    elif route[0]=='standardfeeds' and len(route) in (2,3) and route[-1] in (
            'recently_featured','most_popular','most_viewed','top_rated','most_recent'):
        pass  # curated local order
    elif route[0]=='videos' and len(route)>1 and route[1] in catalog:
        if len(route)==2:
            return entry(base, route[1])
        if route[2:]!=['related']:
            return
        keys = [k for k in keys if k!=route[1] and catalog[k][1]==catalog[route[1]][1]]
    elif len(route)==3 and route[0]=='users' and route[2]=='uploads':
        keys = [k for k in keys if catalog[k][1]==route[1]]
    else:
        return
    if public:
        if route==['videos']:
            remote = {k:v for k,v in public.items() if all(w in ' '.join(v[:3]).casefold() for w in words)}
        elif route[0]=='standardfeeds':
            remote = dict(sorted(public.items(),key=lambda pair:int(pair[1][5] or 0),reverse=True))
        elif route[0]=='users':
            remote = {k:v for k,v in public.items() if route[1] in (v[4],v[1]) and '/'+k+'/' not in path}
        keys = list(remote)+keys
    keys.extend(k for k in remote if k not in keys)
    start = max(1,int(params.get('start-index',['1'])[0]))
    size = min(50,max(1,int(params.get('max-results',['25'])[0])))
    entries = ''.join(entry(base,k,remote.get(k) if k not in catalog else None) for k in keys[start-1:start-1+size])
    return f"""<feed {ns}><id>{escape(base+path)}</id><updated>{stamp}</updated><title>YouTube Revival</title>
<openSearch:totalResults>{len(keys)}</openSearch:totalResults><openSearch:startIndex>{start}</openSearch:startIndex>
<openSearch:itemsPerPage>{size}</openSearch:itemsPerPage>{entries}</feed>"""


@lru_cache(maxsize=32)
def thumbnail(key):
    data = discovery.fetch('https://i.ytimg.com/vi/'+key+'/default.jpg',131072)
    if not data.startswith(b'\xff\xd8'):
        raise ValueError('JPEG')
    return data


class Handler(BaseHTTPRequestHandler):
    def log_message(self,*args):
        pass

    def do_HEAD(self):
        self.do_GET()

    def do_GET(self):
        try:
            u = urlsplit(self.path)
            match = re.fullmatch('/thumbnail/([a-zA-Z0-9_-]{11})',u.path)
            if match and (match[1] in public or os.getenv('YOUTUBE_API_KEY')):
                try:
                    data = thumbnail(match[1])
                except (OSError,ValueError):
                    return self.send_error(502)
                self.send_response(200)
                self.send_header('Content-Type','image/jpeg')
                self.send_header('Content-Length',str(len(data)))
                self.end_headers()
                if self.command=='GET':
                    self.wfile.write(data)
                return
            if u.path.startswith(api):
                xml = feed(self.server.base,u.path,parse_qs(u.query,max_num_fields=64))
                if xml:
                    data = xml.encode()
                    self.send_response(200)
                    self.send_header('Content-Type','application/atom+xml; charset=utf-8')
                    self.send_header('Content-Length',str(len(data)))
                    self.end_headers()
                    if self.command=='GET':
                        self.wfile.write(data)
                    return
            m = re.fullmatch('/(getvideo|thumb)/([a-zA-Z0-9_-]{11})',u.path)
            if m and m[2] in catalog and ready(m[2]):
                return self.stream(m[2],m[1]=='thumb')
            self.send_error(404)
        except ConnectionError as exc:
            if not isinstance(exc,(BrokenPipeError,ConnectionResetError)):
                self.send_error(502)
        except ValueError:
            self.send_error(400)


    def stream(self,key,image):
        path = asset(key,'jpg' if image else 'mp4')
        n = path.stat().st_size
        a,b = 0,n-1
        header = self.headers.get('Range')
        if header:
            m = re.fullmatch(r'bytes=([0-9]{0,18})-([0-9]{0,18})',header)
            if m and any(m.groups()):
                if m[1]:
                    a = int(m[1])
                    if m[2]:
                        b = min(b,int(m[2]))
                else:
                    a = max(0,n-int(m[2]))
            else:
                a = n
            if a>b:
                self.send_response(416)
                self.send_header('Content-Range',f'bytes */{n}')
                self.send_header('Content-Length','0')
                self.end_headers()
                return
        self.send_response(206 if header else 200)
        if header:
            self.send_header('Content-Range',f'bytes {a}-{b}/{n}')
        self.send_header('Accept-Ranges','bytes')
        self.send_header('Content-Type','image/jpeg' if image else 'video/mp4')
        left = b-a+1
        self.send_header('Content-Length',str(left))
        self.end_headers()
        if self.command=='GET':
            with path.open('rb') as f:
                f.seek(a)
                while left:
                    block = f.read(min(left,65536))
                    if not block:
                        break
                    self.wfile.write(block)
                    left -= len(block)


if __name__=='__main__':
    p = argparse.ArgumentParser()
    p.add_argument('ip',type=ipaddress.IPv4Address)
    p.add_argument('--public',action='store_true')
    args = p.parse_args()
    ip = args.ip
    if args.public and not os.getenv('YOUTUBE_API_KEY'):
        public = discovery.load()
        print(len(public),'notices YouTube chargées',flush=True)
    if str(ip) != '127.0.0.1' and not any(ip in ipaddress.ip_network(net) for net in ('10.0.0.0/8','172.16.0.0/12','192.168.0.0/16')):
        p.error('IPv4 privée du Mac requise')
    with ThreadingHTTPServer((str(ip),4000),Handler) as s:
        s.base = f'http://{ip}:4000'
        print(s.base+api+'videos',flush=True)
        s.serve_forever()
