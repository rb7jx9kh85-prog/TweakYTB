"""Public YouTube notices, loaded once per launch, without an API key."""
import json
import xml.etree.ElementTree as ET
from urllib.request import build_opener
from youtube import NoRedirect

APPLE = 'UCE_M8A5yxnLfW0KghEeajjw'


def fetch(url, limit=1048576):
    with build_opener(NoRedirect).open(url, timeout=5) as response:
        data = response.read(limit+1)
        if len(data)>limit:
            raise ValueError('Response too large')
        return data


def load():
    items = {}
    try:
        root = ET.fromstring(fetch('https://www.youtube.com/feeds/videos.xml?channel_id='+APPLE))
        for e in root.findall('{*}entry')[:15]:
            stats = e.find('.//{*}statistics')
            views = stats.get('views') if stats is not None else None
            items[e.findtext('{*}videoId')] = (e.findtext('{*}title'), 'Apple',
                e.findtext('.//{*}description',''),e.findtext('{*}published'),APPLE,views,None)
    except (OSError,ValueError,ET.ParseError):
        print('Flux Apple indisponible')
    for key,date in [('E4aQpczZC00','2009-06-08'),('jMJkYB3CBSQ','2009-06-08')]:
        try:
            data = json.loads(fetch('https://www.youtube.com/oembed?url=https://www.youtube.com/watch?v='+key+'&format=json'))
            items[key] = (data['title'],data['author_name'],'iPhone 3GS 2009',date+'T00:00:00Z','',None,None)
        except (OSError,ValueError,KeyError):
            print('Notice 2009 indisponible')
    return items
