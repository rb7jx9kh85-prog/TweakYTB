import os
import unittest
from unittest.mock import patch
from xml.etree import ElementTree as ET
import server


@patch.dict(os.environ,YOUTUBE_API_KEY='fixture-only')
class Discovery(unittest.TestCase):
    @patch('youtube.request')
    def test_search(self,request):
        key = 'video123456'
        snippet = dict(title='A &amp; B',description='<film>',channelTitle='Test',
                       publishedAt='2024-01-01T00:00:00Z')
        request.return_value = [dict(id=dict(videoId=key),snippet=snippet)]
        xml = server.feed('http://192.168.1.2:4000','/feeds/api/videos',{'q':['inédit']})
        request.assert_any_call('search',type='video',q='inédit',maxResults=50)
        self.assertNotIn('fixture-only',xml)
        self.assertNotIn('media:content',xml)
        self.assertIn('[INDISPONIBLE] A & B',ET.fromstring(xml).find('.//{*}entry/{*}title').text)
        request.return_value = [dict(id=key,snippet=snippet)]
        self.assertIn('watch?v='+key,server.feed('','/feeds/api/videos/'+key,{}))
        self.assertIn(key,server.feed('','/feeds/api/standardfeeds/most_viewed',{}))
        request.assert_called_with('videos',chart='mostPopular',maxResults=50)

    @patch('youtube.request',side_effect=OSError('fixture-only'))
    def test_http_error(self,request):
        from threading import Thread
        from http.client import HTTPConnection
        with server.ThreadingHTTPServer(('127.0.0.1',0),server.Handler) as http:
            http.base = 'http://127.0.0.1:'+str(http.server_port)
            worker = Thread(target=http.handle_request)
            worker.start()
            client = HTTPConnection('127.0.0.1',http.server_port,timeout=5)
            client.request('GET','/feeds/api/videos?q=demo')
            response = client.getresponse()
            self.assertEqual(response.status,502)
            self.assertNotIn(b'fixture-only',response.read())
            client.close()
            worker.join()


class PublicFeed(unittest.TestCase):
    @patch.dict(os.environ, YOUTUBE_API_KEY='')
    def test_public(self):
        notice = ('iPhone 3GS', 'Apple', '2009', '2009-06-08T00:00:00Z', 'AppleID', '42', None)
        with patch.object(server,'public',{'video123456':notice,'video123457':notice}):
            result = ET.fromstring(server.feed('',server.api+'videos/',{'vq':['iPhone 3GS 2009']}))
            self.assertEqual(len(result.findall('{*}entry')),3)
            first = result.find('{*}entry')
            self.assertEqual(first.find('{*}statistics').get('viewCount'),'42')
            self.assertIsNone(first.find('.//{*}group/{*}content'))
            related = server.feed('',server.api+'videos/video123456/related',{})
            self.assertIn('video123457',related)
            self.assertNotIn('video123456</yt:videoid>',related)
            self.assertEqual(server.youtube.seconds('PT20M2S'),1202)
