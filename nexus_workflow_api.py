"""Opt-in local API extension: scoped, fixed workflows and keyed audit integrity."""
import hashlib
import json
import sqlite3
from pathlib import Path
from durable import Engine, Job
from nexus_api import API, ROUTES
from nexus_integrity import AuditChain
from nexus_memory import identifier
from nexus_runtime import mcp_add

WORKFLOW_ROUTES = {'workflow/start', 'workflow/status', 'workflow/decide'}


class WorkflowAPI(API):
    def __init__(self, access_path, memory_path, audit_path, workflow_dir, audit_key):
        super().__init__(access_path, memory_path, audit_path)
        self.root = Path(workflow_dir)
        self.root.mkdir(parents=True, exist_ok=True)
        self.chain = AuditChain(audit_path, audit_key)
        self.registry = sqlite3.connect(self.root / 'registry.db')
        self.registry.execute('CREATE TABLE IF NOT EXISTS workflows (tenant TEXT, owner TEXT, id TEXT, a INTEGER, b INTEGER, PRIMARY KEY(tenant,owner,id))')
        self.registry.commit()

    def close(self):
        self.registry.close(); self.chain.close(); super().close()

    def _workflow(self, scope, operation, data):
        fields = {'workflow/start': {'id','a','b'}, 'workflow/status': {'id'}, 'workflow/decide': {'id','allow'}}
        if not isinstance(data, dict) or set(data) != fields[operation]:
            raise ValueError('Invalid workflow fields')
        ident = identifier(data['id'])
        key = (scope.tenant, scope.owner, ident)
        row = self.registry.execute('SELECT a,b FROM workflows WHERE tenant=? AND owner=? AND id=?', key).fetchone()
        if operation == 'workflow/start':
            a,b = data['a'],data['b']
            if any(type(x) is not int or abs(x)>10**9 for x in (a,b)):
                raise ValueError('Bounded integers required')
            if row is not None and row != (a,b):
                raise ValueError('Workflow input changed')
            if row is None:
                with self.registry:
                    count = self.registry.execute('SELECT count(*) FROM workflows WHERE tenant=? AND owner=?',key[:2]).fetchone()[0]
                    if count >= 100: raise ValueError('Workflow capacity reached')
                    self.registry.execute('INSERT INTO workflows VALUES (?,?,?,?,?)', (*key,a,b))
            row = (a,b)
        if row is None: raise KeyError('Unknown workflow')
        path = self.root / (hashlib.sha256(json.dumps(key).encode()).hexdigest()+'.db')
        jobs = [Job('calculate','add','calculator',retries=1,replay_safe=True), Job('release','release','review',deps=('calculate',),approval=True,replay_safe=True)]
        tools = {'add': lambda _: mcp_add(*row)['result'], 'release': lambda values: values['calculate']}
        engine = Engine(path,jobs,tools,workers=1)
        try:
            if operation == 'workflow/decide':
                engine.decide('release',data['allow'],scope.owner)
            if operation != 'workflow/status': engine.run()
            state = engine.snapshot()
            # Before approval, do not expose the intermediate value via API.
            return {'id': ident, 'states': {i:r['state'] for i,r in state.items()}, 'result': state['release']['value'] if state['release']['state']=='ok' else None}
        finally: engine.close()

    def call(self, token, operation, data):
        # Detect edits before executing. External anchor checks are an operator responsibility.
        self.chain.verify()
        known = operation in WORKFLOW_ROUTES or operation in ROUTES
        event = {'operation': operation if known else 'unknown', 'outcome':'error'}
        try:
            if not known: raise KeyError('Unknown operation')
            write = operation != 'workflow/status' if operation in WORKFLOW_ROUTES else ROUTES[operation][0]
            scope = self.access.resolve(token,write=write)
            event.update(tenant=scope.tenant,owner=scope.owner)
            result = self._workflow(scope,operation,data) if operation in WORKFLOW_ROUTES else super().call(token,operation,data)
            event['outcome']='ok'
            return result
        except PermissionError:
            event['outcome']='denied'; raise
        finally:
            self.chain.append(event)
