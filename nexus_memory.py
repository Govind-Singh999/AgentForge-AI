"""Local scoped memory and extractive evidence. Trusted host supplies scope; not authentication."""
import hashlib
import math
import re
import sqlite3
import time
from dataclasses import dataclass
from governance import normalize, signals, PRIVACY, INJECTION
from rag import Chunk, Index


def identifier(value):
    if not isinstance(value, str) or not re.fullmatch(r'[A-Za-z0-9_-]{1,64}', value):
        raise ValueError('Invalid identifier')
    return value


def bounded(text):
    if not isinstance(text, str) or not text.strip() or len(text) > 8192:
        raise ValueError('Expected bounded nonempty text')
    return text


def digest(text):
    return hashlib.sha256(text.encode('utf-8')).hexdigest()


@dataclass(frozen=True)
class Scope:
    tenant: str
    owner: str

    def __post_init__(self):
        identifier(self.tenant)
        identifier(self.owner)


class Memory:
    def __init__(self, path, scope, clock=time.time):
        if not isinstance(scope, Scope):
            raise ValueError('Trusted scope required')
        self.scope, self.clock = scope, clock
        self.db = sqlite3.connect(path)
        self.db.execute('PRAGMA secure_delete=ON')
        self.db.execute('CREATE TABLE IF NOT EXISTS memory (tenant TEXT, owner TEXT, id TEXT, text TEXT, digest TEXT, expires REAL, PRIMARY KEY(tenant,owner,id))')
        self.db.commit()

    def close(self):
        self.db.close()

    def _key(self):
        return self.scope.tenant, self.scope.owner

    def _now(self):
        now = float(self.clock())
        if not math.isfinite(now):
            raise ValueError('Invalid clock')
        return now

    def put(self, ident, text, *, consent, ttl=3600):
        identifier(ident)
        bounded(text)
        if consent is not True or type(ttl) is not int or not 1 <= ttl <= 86400 * 30:
            raise ValueError('Explicit consent and bounded retention required')
        flags = signals(text, PRIVACY) + signals(text, INJECTION)
        if flags:
            return {'status':'review_required','flags':flags,'stored':False}
        now = self._now()
        with self.db:
            self.db.execute('BEGIN IMMEDIATE')
            self.db.execute('DELETE FROM memory WHERE tenant=? AND owner=? AND expires<=?', (*self._key(), now))
            count = self.db.execute('SELECT count(*) FROM memory WHERE tenant=? AND owner=?', self._key()).fetchone()[0]
            exists = self.db.execute('SELECT 1 FROM memory WHERE tenant=? AND owner=? AND id=?', (*self._key(), ident)).fetchone()
            if count >= 256 and not exists:
                raise ValueError('Scope capacity reached')
            self.db.execute('INSERT OR REPLACE INTO memory VALUES (?,?,?,?,?,?)', (*self._key(),ident,text,digest(text),now+ttl))
        return {'status':'stored','stored':True,'expires':now+ttl}

    def search(self, question, k=3):
        bounded(question)
        if type(k) is not int or not 1 <= k <= 20:
            raise ValueError('k must be 1..20')
        if signals(question, PRIVACY) or signals(question, INJECTION):
            return {'status':'review_required','evidence':[]}
        rows = self.db.execute('SELECT id,text,digest FROM memory WHERE tenant=? AND owner=? AND expires>? ORDER BY id', (*self._key(), self._now())).fetchall()
        # Filter before building ranking statistics; do not score inaccessible records.
        chunks = [Chunk(i,1,t) for i,t,h in rows if digest(t)==h]
        hits = Index(chunks).search(question,k=k)
        evidence = [{'id':c.source,'excerpt':c.text,'sha256':digest(c.text),'score':round(s,6)} for s,coverage,c in hits if s>=.25 and coverage>=.5]
        return {'status':'evidence_found' if evidence else 'insufficient_evidence','evidence':evidence}

    def verify(self, citation):
        try:
            ident = identifier(citation['id'])
            row = self.db.execute('SELECT text,digest FROM memory WHERE tenant=? AND owner=? AND id=? AND expires>?', (*self._key(),ident,self._now())).fetchone()
            return bool(row and citation['excerpt']==row[0] and citation['sha256']==row[1]==digest(row[0]))
        except (ValueError, KeyError, TypeError):
            return False

    def forget(self, ident):
        identifier(ident)
        with self.db:
            return self.db.execute('DELETE FROM memory WHERE tenant=? AND owner=? AND id=?',(*self._key(),ident)).rowcount==1

    def purge_expired(self):
        with self.db:
            return self.db.execute('DELETE FROM memory WHERE tenant=? AND owner=? AND expires<=?',(*self._key(),self._now())).rowcount
