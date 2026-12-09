"""Local-first, approval-gated assistant; only registered read-only tools."""
import argparse
import json
import re
import sqlite3
import urllib.request
from pathlib import Path

SYSTEM = ('Return JSON with action and text only. Action is reply or search. '
          'For reply, text is your answer; for search, text is a literal search term. '
          'Never claim a tool ran. A human must approve search. No other tools exist.')


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        raise ValueError('Redirect refused')


class Ollama:
    def __init__(self, model, port=11434):
        if not re.fullmatch(r'[a-zA-Z0-9_./:-]{1,120}', model) or 'cloud' in model.lower():
            raise ValueError('Choose an installed local model, not a cloud model')
        if type(port) is not int or not 1 <= port <= 65535:
            raise ValueError('Invalid port')
        self.model = model
        self.url = f'http://127.0.0.1:{port}/api/chat'
        self.opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), NoRedirect())

    def __call__(self, messages):
        payload = {'model': self.model, 'messages': messages, 'stream': False,
                   'format': 'json', 'options': {'temperature': 0}}
        req = urllib.request.Request(self.url, json.dumps(payload).encode(),
                                     {'Content-Type': 'application/json'})
        with self.opener.open(req, timeout=60) as response:
            raw = response.read(1000001)
        if len(raw) > 1000000:
            raise ValueError('Response too large')
        return json.loads(raw)['message']['content']


def proposal(raw):
    obj = json.loads(raw)
    if (not isinstance(obj, dict) or set(obj) != {'action', 'text'} or
            obj['action'] not in ('reply', 'search') or not isinstance(obj['text'], str) or
            not obj['text'].strip() or len(obj['text']) > (120 if obj['action'] == 'search' else 8000)):
        raise ValueError('Invalid model proposal')
    return obj


def search(root, term):
    """Literal substring lookup in an operator-selected trusted TXT folder."""
    root = Path(root)
    if root.is_symlink() or not root.is_dir():
        raise ValueError('Choose a trusted document directory')
    hits = []
    files = sorted(root.glob('*.txt'))[:100]
    for path in files:
        if path.is_symlink() or not path.is_file() or path.stat().st_size > 100000:
            continue
        try:
            with path.open(encoding='utf-8') as handle:
                text = handle.read(100001)
        except (OSError, UnicodeError):
            continue
        if len(text) > 100000:
            continue
        for number, line in enumerate(text.splitlines(), 1):
            if term.casefold() in line.casefold():
                hits.append({'source': path.name, 'line': number, 'excerpt': line[:500]})
                if len(hits) == 5:
                    return hits
    return hits


class Assistant:
    def __init__(self, db, root, model):
        self.root, self.model = root, model
        self.db = sqlite3.connect(db)
        with self.db:
            self.db.execute('CREATE TABLE IF NOT EXISTS turns (id INTEGER PRIMARY KEY, user TEXT, reply TEXT)')

    def close(self):
        self.db.close()

    def clear(self):
        with self.db:
            self.db.execute('DELETE FROM turns')

    def ask(self, question, approve=lambda _: False):
        if not isinstance(question, str) or not question.strip() or len(question) > 4000:
            raise ValueError('Invalid question')
        messages = [{'role': 'system', 'content': SYSTEM}]
        rows = self.db.execute('SELECT user,reply FROM turns ORDER BY id DESC LIMIT 6').fetchall()
        for user, reply in reversed(rows):
            messages.extend([{'role': 'user', 'content': user}, {'role': 'assistant', 'content': reply}])
        messages.append({'role': 'user', 'content': question})
        action = proposal(self.model(messages))
        hits = []
        if action['action'] == 'reply':
            status, reply = 'reply', action['text']
        elif approve(dict(action)) is not True:
            status, reply = 'denied', 'Local search was not approved.'
        else:
            hits = search(self.root, action['text'])
            status, reply = 'searched', f'Local search returned {len(hits)} excerpts.'
        # Do not persist raw tool evidence or feed it back into the model.
        with self.db:
            self.db.execute('INSERT INTO turns(user,reply) VALUES (?,?)', (question, reply))
        return {'status': status, 'reply': reply, 'evidence': hits}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--model', required=True)
    p.add_argument('--docs', type=Path, default=Path('examples/docs'))
    p.add_argument('--db', default='memory.db')
    p.add_argument('--clear', action='store_true')
    a = p.parse_args()
    engine = Assistant(a.db, a.docs, Ollama(a.model))
    try:
        if a.clear:
            engine.clear()
            return
        def approve(action):
            print('Proposed local search:', json.dumps(action, ensure_ascii=True))
            return input('Approve this exact search? [y/N] ').strip().lower() == 'y'
        while True:
            try:
                question = input('You> ')
                if question == '/exit':
                    break
                print(json.dumps(engine.ask(question, approve), indent=2))
            except (EOFError, KeyboardInterrupt):
                break
            except Exception as exc:
                print('Request failed:', type(exc).__name__)
    finally:
        engine.close()


if __name__ == '__main__':
    main()
