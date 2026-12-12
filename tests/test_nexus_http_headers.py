import http.client
import unittest
import test_nexus_v06 as harness

class HeaderTests(unittest.TestCase):
    setUp=harness.APITests.setUp
    tearDown=harness.APITests.tearDown
    def send(self, extra):
        port=self.server.server_port
        c=http.client.HTTPConnection('127.0.0.1',port,timeout=5)
        body=b'{"question":"audit"}'
        try:
            c.putrequest('POST','/v1/memory/search',skip_host=True)
            for k,v in [('Host',f'127.0.0.1:{port}'),('Authorization','Bearer '+self.writer),('Content-Type','application/json'),('Content-Length',str(len(body)))]+extra:
                c.putheader(k,v)
            c.endheaders(body)
            r=c.getresponse();r.read();return r.status
        finally:c.close()
    def test_duplicate_host(self):self.assertEqual(self.send([('Host','other.invalid')]),400)
    def test_duplicate_authorization(self):self.assertEqual(self.send([('Authorization','Bearer invalid')]),400)
    def test_duplicate_content_type(self):self.assertEqual(self.send([('Content-Type','text/plain')]),400)
    def test_normal(self):self.assertEqual(self.send([]),200)
