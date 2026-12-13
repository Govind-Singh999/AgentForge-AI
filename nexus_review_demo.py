"""Disposable local review demonstration using the existing SDK."""
import json
import secrets
import tempfile
import threading
from pathlib import Path
from nexus_api import serve
from nexus_memory import Scope
from nexus_plan_api import PlanAPI, ReviewAccess
from nexus_sdk import Client


def main():
    with tempfile.TemporaryDirectory() as directory:
        p = Path(directory)
        access = ReviewAccess(p/'access.db')
        writer = access.issue(Scope('demo','author'),'writer')
        reviewer = access.issue(Scope('demo','reviewer'),'reviewer')
        access.close()
        ready = threading.Event()
        state = {}
        def worker():
            api = PlanAPI(p/'access.db',p/'memory.db',p/'audit.db',p/'plans',secrets.token_bytes(32))
            server = serve(api); state['server'] = server; ready.set()
            try: server.serve_forever(poll_interval=.05)
            finally: server.server_close(); api.close()
        thread = threading.Thread(target=worker,daemon=True); thread.start()
        if not ready.wait(5): raise RuntimeError('Local server failed to start')
        server = state['server']
        author = Client(server.server_port,writer); review = Client(server.server_port,reviewer)
        nodes = [{'id':'a','op':'constant','value':6},{'id':'b','op':'constant','value':7},{'id':'c','op':'multiply','deps':['a','b']},{'id':'d','op':'mcp_add','deps':['c','a']}]
        try:
            before = author.call('plan/start',id='example',reviewer='reviewer',nodes=nodes)
            try: author.call('plan/decide',id='example',owner='author',allow=True)
            except RuntimeError as error:
                if not str(error).startswith('403:'): raise
                denial = str(error)
            else: raise AssertionError('Self approval was accepted')
            reviewed = review.call('plan/status',id='example',owner='author')
            after = review.call('plan/decide',id='example',owner='author',allow=True)
            assert before['result'] is None and after['result']==48
            print(json.dumps({'before':before,'self_approval':denial,'reviewed':reviewed,'after':after},indent=2))
        finally: server.shutdown(); thread.join(5)

if __name__ == '__main__': main()
