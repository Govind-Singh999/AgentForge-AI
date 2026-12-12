"""Small standard-library client for the loopback-only NEXUS API."""
import http.client
import json

class Client:
    def __init__(self,port,token):
        if type(port) is not int or not 1<=port<=65535:raise ValueError('Invalid port')
        self.port,self.token=port,token
    def call(self,operation,**data):
        conn=http.client.HTTPConnection('127.0.0.1',self.port,timeout=15)
        try:
            conn.request('POST','/v1/'+operation,json.dumps(data,allow_nan=False),{'Authorization':'Bearer '+self.token,'Content-Type':'application/json'})
            response=conn.getresponse();raw=response.read(2_000_001)
            if len(raw)>2_000_000:raise RuntimeError('Response limit')
            payload=json.loads(raw)
            if response.status!=200:raise RuntimeError(str(response.status)+': '+payload.get('error','request_failed'))
            return payload['result']
        finally:conn.close()
