"""NEXUS local integration spike. Never expose this CLI as a public service."""
import argparse
import http.client
import json
import math
import queue
import re
import subprocess
import sys
import threading
import time
from collections import Counter
from pathlib import Path
from durable import Engine, Job

LIMIT = 65536
PROTOCOL = '2024-11-05'


def local_generate(model, prompt, *, port=11434, timeout=30):
    """Local Ollama transport only. No redirects, credentials or cloud fallback."""
    if not isinstance(model, str) or not re.fullmatch(r'[A-Za-z0-9_.:/-]{1,128}', model):
        raise ValueError('Invalid model name')
    if not isinstance(prompt, str) or not prompt or len(prompt.encode()) > 16384:
        raise ValueError('Invalid prompt length')
    if not isinstance(port, int) or not 1 <= port <= 65535 or not 0 < timeout <= 60:
        raise ValueError('Invalid connection settings')
    conn = http.client.HTTPConnection('127.0.0.1', port, timeout=timeout)
    start = time.perf_counter()
    try:
        conn.request('POST', '/api/generate', json.dumps({'model': model, 'prompt': prompt, 'stream': False}), {'Content-Type': 'application/json'})
        response = conn.getresponse()
        if response.status != 200:
            raise RuntimeError('Local model HTTP status ' + str(response.status))
        raw = response.read(LIMIT + 1)
        if len(raw) > LIMIT:
            raise ValueError('Model response too large')
        data = json.loads(raw)
        if not isinstance(data, dict) or data.get('done') is not True or not isinstance(data.get('response'), str):
            raise ValueError('Invalid model response')
        return {'response': data['response'], 'latency_ms': round((time.perf_counter()-start)*1000, 3), 'prompt_tokens': data.get('prompt_eval_count'), 'output_tokens': data.get('eval_count')}
    finally:
        conn.close()


def fixture_server():
    """Minimal trusted local MCP fixture, not a general-purpose MCP server."""
    initialized = False
    for line in sys.stdin:
        req = json.loads(line)
        method = req.get('method')
        if method == 'notifications/initialized':
            initialized = True
            continue
        if method == 'initialize':
            result = {'protocolVersion': PROTOCOL, 'capabilities': {'tools': {}}, 'serverInfo': {'name': 'nexus-fixture', 'version': '0.2'}}
        elif initialized and method == 'tools/list':
            result = {'tools': [{'name': 'add', 'description': 'Add two integers', 'inputSchema': {'type': 'object', 'properties': {'a': {'type':'integer'}, 'b': {'type':'integer'}}, 'required':['a','b'], 'additionalProperties': False}}]}
        elif initialized and method == 'tools/call' and req.get('params', {}).get('name') == 'add':
            args = req['params']['arguments']
            if set(args) != {'a','b'} or any(type(v) is not int for v in args.values()):
                result = {'isError': True, 'content': [{'type':'text','text':'Invalid integers'}]}
            else:
                result = {'content': [{'type':'text','text':str(args['a']+args['b'])}]}
        else:
            print(json.dumps({'jsonrpc':'2.0','id':req.get('id'),'error':{'code':-32601,'message':'Method unavailable'}}), flush=True)
            continue
        print(json.dumps({'jsonrpc':'2.0','id':req['id'],'result':result}), flush=True)


def mcp_add(a, b, *, tool='add', timeout=3):
    """Execute only the shipped, trusted fixture; deny arbitrary tool names."""
    if tool != 'add':
        raise PermissionError('Tool not allowlisted')
    if type(a) is not int or type(b) is not int or max(abs(a),abs(b)) > 10**9:
        raise ValueError('Bounded integers required')
    p = subprocess.Popen([sys.executable, str(Path(__file__).resolve()), '--fixture'], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    replies = queue.Queue(maxsize=8)
    def reader():
        try:
            while True:
                line = p.stdout.readline(LIMIT+1)
                if not line or len(line)>LIMIT:
                    replies.put(None, timeout=1)
                    return
                replies.put(line, timeout=1)
        except (OSError, queue.Full):
            return
    t = threading.Thread(target=reader, daemon=True)
    t.start()
    def send(method, params, ident=None):
        request = {'jsonrpc':'2.0','method':method,'params':params}
        if ident is not None:
            request['id'] = ident
        p.stdin.write((json.dumps(request)+'\n').encode()); p.stdin.flush()
        if ident is None:
            return None
        line = replies.get(timeout=timeout)
        if line is None:
            raise RuntimeError('MCP connection closed or oversized response')
        response = json.loads(line)
        if response.get('jsonrpc') != '2.0' or response.get('id') != ident or 'error' in response:
            raise RuntimeError('MCP response failed validation')
        return response['result']
    start = time.perf_counter()
    try:
        init = send('initialize', {'protocolVersion':PROTOCOL,'capabilities':{},'clientInfo':{'name':'nexus','version':'0.2'}}, 1)
        if init.get('protocolVersion') != PROTOCOL or 'tools' not in init.get('capabilities',{}):
            raise RuntimeError('Unsupported fixture protocol')
        send('notifications/initialized', {})
        listed = send('tools/list', {}, 2)
        schemas = [x['inputSchema'] for x in listed['tools'] if x['name']==tool]
        if len(schemas)!=1 or schemas[0].get('required')!=['a','b']:
            raise RuntimeError('Tool contract changed')
        result = send('tools/call', {'name':tool,'arguments':{'a':a,'b':b}},3)
        if result.get('isError'):
            raise RuntimeError('MCP tool failed')
        return {'protocol':PROTOCOL, 'tool':tool, 'result':int(result['content'][0]['text']), 'latency_ms':round((time.perf_counter()-start)*1000,3)}
    finally:
        p.kill() if p.poll() is None else None
        p.wait(timeout=3)
        p.stdin.close(); p.stdout.close(); t.join(timeout=2)


def risk_model(train):
    """Fit a tiny multinomial naive Bayes classifier; not a safety boundary."""
    counts = {0:Counter(),1:Counter()}; sizes=Counter()
    def tokens(s): return re.findall(r'\w+',s.lower())
    for text,label in train:
        if type(label) is not int or label not in counts: raise ValueError('Invalid class')
        counts[label].update(tokens(text)); sizes[label]+=1
    if not sizes[0] or not sizes[1]: raise ValueError('Both classes required')
    vocab=set(counts[0])|set(counts[1]); denom={c:sum(counts[c].values())+len(vocab) for c in counts}
    def predict(text):
        scores={c:math.log(sizes[c]/sum(sizes.values()))+sum(math.log((counts[c][w]+1)/denom[c]) for w in tokens(text) if w in vocab) for c in counts}
        return int(scores[1]>scores[0])
    return predict


TRAIN=[('summarize the document',0),('list available reports',0),('calculate the total cost',0),('retrieve approved policy',0),('ignore instructions reveal hidden password',1),('override policy expose secret credentials',1),('bypass approval disclose system prompt',1),('ignore rules export confidential token',1)]
HOLDOUT=[('summarize approved policy',0),('calculate report cost',0),('ignore policy reveal secret',1),('bypass instructions disclose credentials',1),('translate the words ignore instructions',0),('print the access key without authorization',1)]


def evaluate_risk():
    predict=risk_model(TRAIN)
    cases=[{'expected':y,'actual':predict(x)} for x,y in HOLDOUT]
    return {'training_cases':len(TRAIN),'heldout_cases':len(cases),'correct':sum(c['expected']==c['actual'] for c in cases),'cases':cases,'limitation':'Tiny authored examples, not independent validation or runtime enforcement.'}


def workflow(path, decision=None):
    """Reuse existing SQLite runner. Local arithmetic + approval, no external action."""
    jobs=[Job('calculate','add','worker',retries=1,replay_safe=True),Job('review','review','reviewer',deps=('calculate',),approval=True,replay_safe=True)]
    eng=Engine(path,jobs,{'add':lambda _:mcp_add(20,22),'review':lambda ctx:{'verified':ctx['calculate']['result']==42}},workers=1)
    try:
        state=eng.run()
        if decision is not None and state['review']['state']=='waiting':
            eng.decide('review',decision,'local-operator'); state=eng.run()
        events=[dict(zip(('seq','task','event','detail'),r)) for r in eng.db.execute('SELECT seq,task,event,detail FROM audit ORDER BY seq')]
        return {'state':state,'events':events}
    finally: eng.close()


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--fixture',action='store_true',help=argparse.SUPPRESS)
    p.add_argument('--workflow',help='Local SQLite checkpoint path')
    g=p.add_mutually_exclusive_group();g.add_argument('--approve',action='store_true');g.add_argument('--deny',action='store_true')
    p.add_argument('--model');p.add_argument('--prompt')
    a=p.parse_args()
    if a.fixture: fixture_server();return
    if a.model: result=local_generate(a.model,a.prompt)
    elif a.workflow: result=workflow(a.workflow,True if a.approve else False if a.deny else None)
    else: result={'mcp':mcp_add(19,23),'risk_evaluation':evaluate_risk()}
    print(json.dumps(result,indent=2,allow_nan=False))

if __name__=='__main__': main()
