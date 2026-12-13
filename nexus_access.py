"""Local capability tokens for a trusted host; no public network endpoint or identity provider."""
import hashlib
import math
import secrets
import sqlite3
import time
from nexus_memory import Memory, Scope, identifier


class Access:
    def __init__(self,path,clock=time.time):
        self.db=sqlite3.connect(path);self.clock=clock
        self.db.execute('CREATE TABLE IF NOT EXISTS capabilities (digest TEXT PRIMARY KEY, tenant TEXT, owner TEXT, role TEXT, expires REAL)');self.db.commit()
    def close(self):self.db.close()
    def _now(self):
        v=float(self.clock())
        if not math.isfinite(v):raise ValueError('Invalid clock')
        return v
    def issue(self,scope,role,ttl=900):
        """Trusted local administrator only. Never expose this method to untrusted callers."""
        if not isinstance(scope,Scope) or role not in ('reader','writer') or type(ttl) is not int or not 1<=ttl<=3600:raise ValueError('Invalid capability')
        token=secrets.token_urlsafe(32)
        with self.db:self.db.execute('INSERT INTO capabilities VALUES (?,?,?,?,?)',(self._digest(token),scope.tenant,scope.owner,role,self._now()+ttl))
        return token
    @staticmethod
    def _digest(token):
        if not isinstance(token,str) or len(token)!=43 or not all(c.isascii() and (c.isalnum() or c in '-_') for c in token):raise PermissionError('Invalid capability')
        return hashlib.sha256(token.encode('ascii')).hexdigest()
    def resolve(self,token,write=False):
        row=self.db.execute('SELECT tenant,owner,role FROM capabilities WHERE digest=? AND expires>?',(self._digest(token),self._now())).fetchone()
        if not row or row[2] not in ('reader','writer') or (write and row[2]!='writer'):raise PermissionError('Access denied')
        return Scope(row[0],row[1])
    def revoke(self,token):
        with self.db:return self.db.execute('DELETE FROM capabilities WHERE digest=?',(self._digest(token),)).rowcount==1


class ScopedMemory:
    """Facade derives scope from capability, never accepts a caller-selected tenant."""
    def __init__(self,access,path):self.access,self.path=access,path
    def _call(self,token,method,*args,write=False,**kwargs):
        store=Memory(self.path,self.access.resolve(token,write=write),self.access.clock)
        try:return getattr(store,method)(*args,**kwargs)
        finally:store.close()
    def search(self,token,question,k=3):return self._call(token,'search',question,k)
    def verify(self,token,citation):return self._call(token,'verify',citation)
    def put(self,token,ident,text,*,consent,ttl=3600):return self._call(token,'put',ident,text,consent=consent,ttl=ttl,write=True)
    def forget(self,token,ident):return self._call(token,'forget',ident,write=True)
