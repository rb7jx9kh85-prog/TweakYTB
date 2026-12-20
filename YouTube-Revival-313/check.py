import subprocess
import sys
import xml.etree.ElementTree as ET
from pathlib import Path
from urllib.request import build_opener, ProxyHandler, Request
from urllib.error import HTTPError

ip = sys.argv[1]
base = 'http://'+ip+':4000'
client = build_opener(ProxyHandler({}))


def get(path,status=200,span=None,method='GET'):
    headers = {'Range':'bytes='+span} if span else {}
    try:
        r = client.open(Request(path if path.startswith(base+'/') else base+path,
                                headers=headers,method=method),timeout=5)
    except HTTPError as error:
        r = error
    with r:
        assert r.status==status,(path,r.status)
        data = r.read()
        if method!='HEAD':
            assert len(data)==int(r.headers['Content-Length'])
        return data


proc = subprocess.Popen([sys.executable,'server.py',ip],stdout=subprocess.PIPE)
try:
    assert proc.stdout.readline().decode().strip()==base+'/feeds/api/videos'
    assert proc.poll() is None
    videos = '/feeds/api/videos'
    result = ET.fromstring(get(videos+'?q=iPhone+3GS+2009'))
    item, = result.findall('{*}entry')
    detail = ET.fromstring(get(item.find('{*}id').text))
    assert get(detail.find('.//{*}thumbnail').get('url')).startswith(b'\xff\xd8')
    url = detail.find('.//{*}group/{*}content').get('url')
    movie = get(url)
    assert movie==Path('media/test3130001.mp4').read_bytes()
    assert movie.index(b'moov')<movie.index(b'mdat')
    assert get(url,method='HEAD')==b''
    assert get(url,206,'0-1')==movie[:2]
    assert get(url,206,'12000-')==movie[12000:]
    assert get(url,206,'-250')==movie[-250:]
    get(url,416,'999999999-')
    print('OK search, detail, JPEG, MP4, HEAD, Range')
    for k in ['test3130002','long3130001']:
        assert get('/getvideo/'+k,206,'-10')==Path('media/'+k+'.mp4').read_bytes()[-10:]
        print('OK',k)
    for f in Path("media").glob("*.mp4"):
        streams = subprocess.check_output(["ffprobe","-v","error","-show_entries","stream=codec_name,profile","-of","csv",str(f)])
        assert b"h264,Constrained Baseline" in streams and b"aac,LC" in streams, streams
    for key, offset in [("test3130001",2),("test3130002",6),("long3130001",1200)]:
        subprocess.run(["ffmpeg","-nostdin","-loglevel","error","-xerror","-ss",str(offset),
                        "-i",base+"/getvideo/"+key,"-t","1","-map","0:v","-map","0:a","-f","null","-"],check=True)
    print("OK HTTP decode, audio and video")
    for route in ['standardfeeds/US/most_viewed','standardfeeds/recently_featured',
                  'users/Atelier/uploads','videos/test3130001/related']:
        assert ET.fromstring(get('/feeds/api/'+route)).findall('{*}entry')
    unavailable = get(videos+'/missing0313')
    assert b'INDISPONIBLE' in unavailable and b'media:content' not in unavailable
    get('/getvideo/missing0313',404)
    get(videos+'?max-results=x',400)
    get('/../catalog.json',404)
    print('OK feeds, errors, unavailable')
finally:
    if proc.poll() is None:
        proc.terminate()
    proc.wait()
