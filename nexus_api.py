"""Local-only NEXUS JSON API. Trusted operator provisions capabilities out of band."""
import base64
import binascii
import json
import sqlite3
import tempfile
import time
import wave
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from governance import inspect
from nexus_access import Access, ScopedMemory
from nexus_eval_metrics import run as score
from nexus_finops import reconcile
from nexus_runtime import mcp_add
from nexus_voicebench import analyze_wav

MAX_BODY = 262144
ROUTES = {
    'memory/search': (False, {'question'}, {'k'}),
    'memory/put': (True, {'ident','text','consent'}, {'ttl'}),
    'memory/forget': (True, {'ident'}, set()),
    'memory/verify': (False, {'citation'}, set()),
    'governance/inspect': (False, {'prompt','response'}, {'required','forbidden'}),
    'evaluation/score': (False, {'cases'}, set()),
    'finops/reconcile': (False, {'events','rates','budget_usd'}, set()),
    'mcp/add': (True, {'a','b'}, set()),
    'voice/analyze': (False, {'wav_base64'}, set()),
}


class API:
    def __init__(self, access_path, memory_path, audit_path):
        self.access = Access(access_path)
        self.memory = ScopedMemory(self.access, memory_path)
        self.audit = sqlite3.connect(audit_path)
        self.audit.execute('CREATE TABLE IF NOT EXISTS api_audit (seq INTEGER PRIMARY KEY, tenant TEXT, owner TEXT, operation TEXT, outcome TEXT, elapsed_ms REAL)')
        self.audit.commit()

    def close(self):
        self.access.close(); self.audit.close()

    def call(self, token, operation, data):
        start = time.monotonic()
        if operation not in ROUTES:
            raise KeyError('Unknown operation')
        write, required, optional = ROUTES[operation]
        scope = self.access.resolve(token, write=write)
        outcome = 'error'
        try:
            if not isinstance(data, dict) or not required <= data.keys() <= required | optional:
                raise ValueError('Invalid input fields')
            if operation.startswith('memory/'):
                result = getattr(self.memory, operation.split('/')[1])(token, **data)
            elif operation == 'governance/inspect':
                if any(not isinstance(data[k],str) or len(data[k])>8192 for k in ('prompt','response')):
                    raise ValueError('Invalid text')
                result = inspect(data)
            elif operation == 'evaluation/score':
                cases = data['cases']
                if not isinstance(cases,list) or not 1<=len(cases)<=100:
                    raise ValueError('Invalid cases')
                ids = set()
                for c in cases:
                    if not isinstance(c,dict) or set(c) != {'id','actual','expected'} or any(not isinstance(v,str) or len(v)>8192 for v in c.values()) or not c['id'] or c['id'] in ids:
                        raise ValueError('Invalid case')
                    ids.add(c['id'])
                result = score(data)
            elif operation == 'finops/reconcile':
                result = reconcile(**data)
            elif operation == 'mcp/add':
                result = mcp_add(**data)
            elif operation == 'voice/analyze':
                encoded = data['wav_base64']
                if not isinstance(encoded,str) or len(encoded)>MAX_BODY:
                    raise ValueError('Invalid audio')
                raw = base64.b64decode(encoded, validate=True)
                with tempfile.TemporaryDirectory() as directory:
                    p = Path(directory)/'sample.wav'; p.write_bytes(raw)
                    result = analyze_wav(p)
            outcome = 'ok'
            return result
        finally:
            with self.audit:
                self.audit.execute('INSERT INTO api_audit(tenant,owner,operation,outcome,elapsed_ms) VALUES (?,?,?,?,?)', (scope.tenant,scope.owner,operation,outcome,round((time.monotonic()-start)*1000,3)))


def serve(api, port=0):
    """Single-threaded loopback HTTP; not production or browser-facing. Caller owns lifecycle."""
    class Handler(BaseHTTPRequestHandler):
        def setup(self):
            self.request.settimeout(5)
            super().setup()
        def log_message(self,*args): pass
        def reply(self,status,payload):
            raw=json.dumps(payload,allow_nan=False).encode()
            self.send_response(status); self.send_header('Content-Type','application/json')
            self.send_header('Cache-Control','no-store'); self.send_header('X-Content-Type-Options','nosniff')
            self.send_header('Content-Length',str(len(raw))); self.end_headers(); self.wfile.write(raw)
        def do_POST(self):
            if any(len(self.headers.get_all(name,[]))>1 for name in ('Host','Authorization','Content-Type')):
                return self.reply(400,{'error':'ambiguous_headers'})
            expected='127.0.0.1:'+str(self.server.server_port)
            if self.headers.get('Host')!=expected or self.headers.get('Origin') is not None:
                return self.reply(403,{'error':'host_or_origin_denied'})
            if self.headers.get('Transfer-Encoding') is not None or len(self.headers.get_all('Content-Length',[]))!=1:
                return self.reply(400,{'error':'invalid_framing'})
            auth=self.headers.get('Authorization','')
            if not auth.startswith('Bearer '):return self.reply(401,{'error':'unauthorized'})
            if self.headers.get_content_type()!='application/json':return self.reply(415,{'error':'json_required'})
            try:
                length=int(self.headers['Content-Length'])
                if not 0<length<=MAX_BODY:return self.reply(413,{'error':'body_limit'})
                raw=self.rfile.read(length)
                if len(raw)!=length:raise ValueError('Incomplete body')
                def reject_constant(value):raise ValueError('Nonfinite JSON')
                def unique_pairs(pairs):
                    obj={}
                    for key,value in pairs:
                        if key in obj:raise ValueError('Duplicate JSON key')
                        obj[key]=value
                    return obj
                data=json.loads(raw,parse_constant=reject_constant,object_pairs_hook=unique_pairs)
                if not self.path.startswith('/v1/'):raise KeyError('Unknown route')
                result=api.call(auth[7:],self.path[4:],data)
                self.reply(200,{'result':result})
            except PermissionError:self.reply(403,{'error':'access_denied'})
            except KeyError:self.reply(404,{'error':'unknown_route_or_field'})
            except (ValueError,TypeError,UnicodeError,binascii.Error,wave.Error,EOFError,RecursionError):self.reply(400,{'error':'invalid_input'})
            except Exception:self.reply(500,{'error':'local_execution_failed'})
        def do_GET(self):self.reply(405,{'error':'post_required'})
    return HTTPServer(('127.0.0.1',port),Handler)
