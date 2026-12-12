import tempfile
import unittest
from pathlib import Path
from nexus_api import API
from nexus_memory import Scope
from nexus_plan_api import ReviewAccess

class LegacyRoleTests(unittest.TestCase):
    def test_reviewer_denied_by_base_api(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d); access=ReviewAccess(p/'access');scope=Scope('demo','reviewer');w=access.issue(scope,'writer');r=access.issue(scope,'reviewer');access.close()
            api=API(p/'access',p/'memory',p/'audit')
            try:
                api.call(w,'memory/put',{'ident':'policy','text':'Audit policy retention','consent':True})
                with self.assertRaises(PermissionError):api.call(r,'memory/search',{'question':'audit policy'})
            finally:api.close()
    def test_unknown_role_denied(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d); access=ReviewAccess(p/'access');t=access.issue(Scope('demo','user'),'reader');access.db.execute("UPDATE capabilities SET role='unknown'");access.db.commit()
            try:
                with self.assertRaises(PermissionError):access.resolve(t)
            finally:access.close()
