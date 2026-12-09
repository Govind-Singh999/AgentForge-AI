"""Local document evidence search for trusted PDF and DOCX files."""
import argparse
import hashlib
import io
import json
import re
import zipfile
from pathlib import Path

from docx import Document
from pypdf import PdfReader

LIMIT = 10 * 1024 * 1024


def sha(data):
    return hashlib.sha256(data).hexdigest()


def extract(path):
    path = Path(path)
    if path.is_symlink() or not path.is_file() or path.suffix.lower() not in ('.pdf', '.docx'):
        raise ValueError('Expected a trusted PDF or DOCX file')
    with path.open('rb') as handle:
        raw = handle.read(LIMIT + 1)
    if len(raw) > LIMIT:
        raise ValueError('File exceeds 10 MiB limit')
    stream = io.BytesIO(raw)
    units = []
    if path.suffix.lower() == '.pdf':
        pdf = PdfReader(stream)
        if pdf.is_encrypted or len(pdf.pages) > 100:
            raise ValueError('Encrypted or oversized PDF')
        for i, page in enumerate(pdf.pages, 1):
            units.append((f'page:{i}', page.extract_text() or ''))
    else:
        with zipfile.ZipFile(stream) as archive:
            entries = archive.infolist()
            if len(entries) > 1000 or sum(e.file_size for e in entries) > 50 * LIMIT // 10:
                raise ValueError('DOCX expansion limit exceeded')
        stream.seek(0)
        doc = Document(stream)
        units.extend((f'paragraph:{i}', p.text) for i, p in enumerate(doc.paragraphs, 1))
        for t, table in enumerate(doc.tables, 1):
            for r, row in enumerate(table.rows, 1):
                for c, cell in enumerate(row.cells, 1):
                    units.append((f'table:{t}/row:{r}/cell:{c}', cell.text))
    return {'source': path.name, 'document_sha256': sha(raw),
            'units': [{'locator': loc, 'text': text} for loc, text in units]}


def tokens(text):
    return set(re.findall(r'\w+', text.casefold()))


def search(documents, query, k=5):
    if not isinstance(query, str) or not tokens(query) or type(k) is not int or not 1 <= k <= 50:
        raise ValueError('Nonempty query and k in 1..50 required')
    terms = tokens(query)
    hits = []
    for doc in documents:
        for unit in doc['units']:
            for n, line in enumerate(unit['text'].splitlines(), 1):
                coverage = len(terms & tokens(line)) / len(terms)
                if coverage >= 0.5 and coverage > 0:
                    hits.append({'source': doc['source'], 'document_sha256': doc['document_sha256'],
                                 'locator': unit['locator'], 'line': n, 'excerpt': line,
                                 'excerpt_sha256': sha(line.encode()), 'score': coverage})
    hits.sort(key=lambda h: (-h['score'], h['source'], h['document_sha256'], h['locator'], h['line']))
    return {'status': 'evidence_found' if hits else 'insufficient_evidence', 'evidence': hits[:k]}


def verify(path, citation):
    """Re-extract caller-selected file; verify identity, location and exact excerpt."""
    doc = extract(path)
    try:
        if citation['source'] != doc['source'] or citation['document_sha256'] != doc['document_sha256']:
            return False
        number = citation['line']
        if type(number) is not int or number < 1:
            return False
        for unit in doc['units']:
            if unit['locator'] == citation['locator']:
                lines = unit['text'].splitlines()
                return (number <= len(lines) and lines[number - 1] == citation['excerpt']
                        and sha(lines[number - 1].encode()) == citation['excerpt_sha256'])
    except (KeyError, TypeError):
        return False
    return False


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('query'); p.add_argument('files', nargs='+', type=Path)
    p.add_argument('--top-k', type=int, default=5)
    args = p.parse_args()
    print(json.dumps(search([extract(f) for f in args.files], args.query, args.top_k), indent=2))


if __name__ == '__main__':
    main()
