"""Opt-in public metadata only. No playback extraction."""
import html
import json
import os
import re
import time
from threading import Lock
from urllib.parse import urlencode
from urllib.request import Request, build_opener, HTTPRedirectHandler


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


cache = {}
lock = Lock()


def request(resource, **params):
    url = 'https://www.googleapis.com/youtube/v3/'+resource+'?'+urlencode(dict(part='snippet' if resource=='search' else 'snippet,contentDetails,statistics', **params))
    with lock:
        now = time.monotonic()
        for key in list(cache):
            if cache[key][0] <= now:
                del cache[key]
        if url not in cache:
            req = Request(url, headers={'X-Goog-Api-Key':os.environ['YOUTUBE_API_KEY']})
            with build_opener(NoRedirect).open(req,timeout=6) as response:
                items = json.load(response)['items']
            if len(cache)>=32:
                del cache[next(iter(cache))]
            cache[url] = now+300, items
        return cache[url][1]


def lookup(route, params):
    if route == ['videos'] or route[0]=='standardfeeds':
        q = params.get('q',params.get('vq',['']))[0].strip() if route==['videos'] else ''
        items = (request('search', type='video', q=q[:180], maxResults=50) if q else
                 request('videos',chart='mostPopular',maxResults=50))
    elif len(route)==2 and route[0]=='videos' and re.fullmatch('[a-zA-Z0-9_-]{11}',route[1]):
        items = request('videos',id=route[1])
    else:
        return {}
    if items and isinstance(items[0]['id'],dict):
        items = request('videos',id=','.join(i['id']['videoId'] for i in items))
    results = {}
    for item in items:
        key = item['id']
        if isinstance(key,dict):
            key = key['videoId']
        if re.fullmatch('[a-zA-Z0-9_-]{11}',key):
            s = item['snippet']
            results[key] = (html.unescape(s['title']),s['channelTitle'],s['description'],s['publishedAt'],
                            s.get('channelId',''),item.get('statistics',{}).get('viewCount'),
                            seconds(item.get('contentDetails',{}).get('duration','')))
    return results


def seconds(duration):
    m = re.fullmatch(r'P(?:(\d+)D)?T(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?',duration)
    if m:
        return sum(int(v or 0)*w for v,w in zip(m.groups(),(86400,3600,60,1)))
