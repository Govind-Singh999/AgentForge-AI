"""Keyed audit chain for a trusted single-coordinator local host."""
import hashlib
import hmac
import json
import sqlite3

ZERO = '0' * 64


class AuditChain:
    def __init__(self, path, key):
        if not isinstance(key, bytes) or len(key) < 32:
            raise ValueError('External audit key of at least 32 bytes required')
        self.key = key
        self.db = sqlite3.connect(path)
        self.db.execute('CREATE TABLE IF NOT EXISTS chain (seq INTEGER PRIMARY KEY, event TEXT, mac TEXT)')
        self.db.commit()

    def close(self):
        self.db.close()

    def _mac(self, seq, event, previous):
        payload = json.dumps([seq, event, previous], separators=(',', ':')).encode()
        return hmac.new(self.key, payload, hashlib.sha256).hexdigest()

    def verify(self, anchor=None):
        seq, previous = 0, ZERO
        for n, event, mac in self.db.execute('SELECT seq,event,mac FROM chain ORDER BY seq'):
            if n != seq + 1 or not hmac.compare_digest(self._mac(n, event, previous), mac):
                raise ValueError('Audit integrity failure')
            seq, previous = n, mac
        tip = {'seq': seq, 'mac': previous}
        if anchor is not None and tip != anchor:
            raise ValueError('Audit anchor mismatch')
        return tip

    def append(self, event):
        raw = json.dumps(event, sort_keys=True, separators=(',', ':'), allow_nan=False)
        if len(raw) > 4096:
            raise ValueError('Audit event too large')
        with self.db:
            self.db.execute('BEGIN IMMEDIATE')
            tip = self.verify()
            seq = tip['seq'] + 1
            mac = self._mac(seq, raw, tip['mac'])
            self.db.execute('INSERT INTO chain VALUES (?,?,?)', (seq, raw, mac))
        return {'seq': seq, 'mac': mac}
