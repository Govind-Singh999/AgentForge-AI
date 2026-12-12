"""Opt-in bounded numeric DAG API with independently assigned reviewer capabilities."""
import hashlib
import json
import secrets
import sqlite3
from pathlib import Path
from durable import Engine, Job
from nexus_access import Access, ScopedMemory
from nexus_api import API, ROUTES
from nexus_integrity import AuditChain
from nexus_memory import Scope, identifier
from nexus_runtime import mcp_add

OPS = {'plan/start', 'plan/status', 'plan/decide'}
LIMIT = 10**9


class ReviewAccess(Access):
    def issue(self, scope, role, ttl=900):
        if role != 'reviewer':
            return super().issue(scope, role, ttl)
        if not isinstance(scope, Scope) or type(ttl) is not int or not 1 <= ttl <= 3600:
            raise ValueError('Invalid capability')
        token = secrets.token_urlsafe(32)
        with self.db:
            self.db.execute('INSERT INTO capabilities VALUES (?,?,?,?,?)', (self._digest(token), scope.tenant, scope.owner, role, self._now()+ttl))
        return token

    def actor(self, token):
        row = self.db.execute('SELECT tenant,owner,role FROM capabilities WHERE digest=? AND expires>?', (self._digest(token), self._now())).fetchone()
        if not row or row[2] not in ('reader','writer','reviewer'):
            raise PermissionError('Access denied')
        return Scope(*row[:2]), row[2]


def bounded(value):
    if type(value) is not int or abs(value) > LIMIT:
        raise ValueError('Bounded integer required')
    return value


def validate(nodes):
    if not isinstance(nodes, list) or not 1 <= len(nodes) <= 8:
        raise ValueError('One to eight nodes required')
    ids = set()
    for n in nodes:
        if not isinstance(n, dict) or n.get('op') not in ('constant','add','multiply','mcp_add'):
            raise ValueError('Unknown operation')
        ident = identifier(n.get('id'))
        if ident in ids or ident == 'release':
            raise ValueError('Duplicate or reserved ID')
        if n['op'] == 'constant':
            if set(n) != {'id','op','value'}: raise ValueError('Invalid constant')
            bounded(n['value'])
        else:
            if set(n) != {'id','op','deps'} or not isinstance(n['deps'],list) or len(n['deps']) != 2 or any(not isinstance(d,str) or d not in ids for d in n['deps']):
                raise ValueError('Two earlier dependencies required')
        ids.add(ident)
    return nodes


def execute_node(node, values):
    if node['op'] == 'constant': return node['value']
    a,b = (values[d] for d in node['deps'])
    if node['op'] == 'mcp_add': return bounded(mcp_add(a,b)['result'])
    return bounded(a*b if node['op'] == 'multiply' else a+b)


class PlanAPI(API):
    """Retains nine base operations; intentionally excludes legacy self-approval routes."""
    def __init__(self, access_path, memory_path, audit_path, plan_dir, audit_key):
        super().__init__(access_path, memory_path, audit_path)
        self.access.close()
        self.access = ReviewAccess(access_path)
        self.memory = ScopedMemory(self.access, memory_path)
        self.root = Path(plan_dir); self.root.mkdir(parents=True, exist_ok=True)
        self.registry = sqlite3.connect(self.root/'plans.db')
        self.registry.execute('CREATE TABLE IF NOT EXISTS plans (tenant TEXT, owner TEXT, id TEXT, reviewer TEXT, spec TEXT, PRIMARY KEY(tenant,owner,id))')
        self.registry.commit()
        self.chain = AuditChain(audit_path, audit_key)

    def close(self):
        self.registry.close(); self.chain.close(); super().close()

    def _plan(self, scope, role, operation, data):
        fields = {'plan/start':{'id','reviewer','nodes'},'plan/status':{'id','owner'},'plan/decide':{'id','owner','allow'}}
        if not isinstance(data,dict) or set(data) != fields[operation]: raise ValueError('Invalid fields')
        ident = identifier(data['id'])
        owner = scope.owner if operation == 'plan/start' else identifier(data['owner'])
        key = (scope.tenant,owner,ident)
        if operation == 'plan/start' and role != 'writer': raise PermissionError('Writer required')
        if operation == 'plan/decide' and (role != 'reviewer' or scope.owner == owner): raise PermissionError('Independent reviewer required')
        row = self.registry.execute('SELECT reviewer,spec FROM plans WHERE tenant=? AND owner=? AND id=?',key).fetchone()
        if operation == 'plan/start':
            reviewer = identifier(data['reviewer'])
            if reviewer == owner: raise PermissionError('Independent reviewer required')
            spec = json.dumps(validate(data['nodes']),sort_keys=True,separators=(',',':'))
            if row is not None and row != (reviewer,spec): raise ValueError('Plan changed')
            if row is None:
                with self.registry:
                    if self.registry.execute('SELECT count(*) FROM plans WHERE tenant=? AND owner=?',key[:2]).fetchone()[0]>=100: raise ValueError('Capacity reached')
                    self.registry.execute('INSERT INTO plans VALUES (?,?,?,?,?)',(*key,reviewer,spec))
                row = reviewer,spec
        if row is None: raise KeyError('Unknown plan')
        reviewer,spec = row
        if role == 'reviewer':
            if scope.owner != reviewer: raise PermissionError('Not assigned reviewer')
        elif scope.owner != owner: raise PermissionError('Not plan owner')
        nodes = validate(json.loads(spec))
        jobs = [Job(n['id'],n['id'],'numeric',deps=tuple(dict.fromkeys(n.get('deps',[]))),replay_safe=True) for n in nodes]
        jobs.append(Job('release','release','review',deps=tuple(n['id'] for n in nodes),approval=True,replay_safe=True))
        tools = {n['id']: lambda ctx,n=n:execute_node(n,ctx) for n in nodes}
        tools['release'] = lambda ctx:ctx[nodes[-1]['id']]
        path = self.root/(hashlib.sha256(json.dumps(key).encode()).hexdigest()+'.db')
        engine = Engine(path,jobs,tools,workers=1)
        try:
            if operation == 'plan/decide': engine.decide('release',data['allow'],scope.owner)
            if operation != 'plan/status': engine.run()
            state = engine.snapshot()
            return {'id':ident,'owner':owner,'reviewer':reviewer,'nodes':nodes,'states':{i:r['state'] for i,r in state.items()},'result':state['release']['value'] if state['release']['state']=='ok' else None}
        finally: engine.close()

    def call(self,token,operation,data):
        self.chain.verify()
        event = {'operation':operation if operation in OPS or operation in ROUTES else 'unknown','outcome':'error'}
        try:
            scope,role = self.access.actor(token)
            event.update(tenant=scope.tenant,owner=scope.owner,role=role)
            if operation in OPS: result = self._plan(scope,role,operation,data)
            elif operation in ROUTES and role != 'reviewer': result = super().call(token,operation,data)
            elif operation in ROUTES: raise PermissionError('Reviewer has no general access')
            else: raise KeyError('Unknown route')
            event['outcome']='ok'; return result
        except PermissionError:
            event['outcome']='denied'; raise
        finally: self.chain.append(event)
