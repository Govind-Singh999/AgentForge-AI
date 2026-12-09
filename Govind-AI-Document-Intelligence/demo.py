"""Generate fictional documents and evaluate retrieval with known locations."""
import json
import tempfile
from pathlib import Path
from docx import Document
from reportlab.pdfgen import canvas
from document_intelligence import extract, search, verify


def fixtures(root):
    pdf = root / 'policy.pdf'
    c = canvas.Canvas(str(pdf))
    c.drawString(72, 720, 'Synthetic audit retention: 90 days.')
    c.showPage()
    c.drawString(72, 720, 'Synthetic incident escalation: 24 hours.')
    c.save()
    docx = root / 'procedure.docx'
    d = Document(); d.add_paragraph('Synthetic backup schedule: weekly.')
    d.add_table(rows=1, cols=1).cell(0, 0).text = 'Recovery exercise: quarterly.'
    d.save(docx)
    return pdf, docx


def evaluate(root):
    paths = fixtures(root)
    docs = [extract(p) for p in paths]
    cases = [('audit retention', 'policy.pdf', 'page:1'),
             ('incident escalation', 'policy.pdf', 'page:2'),
             ('backup schedule', 'procedure.docx', 'paragraph:1'),
             ('recovery exercise', 'procedure.docx', 'table:1/row:1/cell:1')]
    matched = verified = 0
    for query, source, location in cases:
        hits = search(docs, query, 1)['evidence']
        matched += bool(hits and (hits[0]['source'], hits[0]['locator']) == (source, location))
        verified += bool(hits and verify(root / hits[0]['source'], hits[0]))
    unknown = ['spacecraft launch', 'volcano forecast']
    abstained = sum(search(docs, q)['status'] == 'insufficient_evidence' for q in unknown)
    return {'answerable': len(cases), 'top1_location_matches': matched, 'verified_top1_citations': verified,
            'unanswerable': len(unknown), 'abstained': abstained}


if __name__ == '__main__':
    with tempfile.TemporaryDirectory() as folder:
        print(json.dumps(evaluate(Path(folder)), indent=2))
