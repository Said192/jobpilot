"""Export generated documents to DOCX (python-docx) and PDF (ReportLab).

ReportLab was chosen over WeasyPrint to avoid system libs (pango/cairo).
Both libs are imported lazily; missing libs raise a clear message.
"""
from __future__ import annotations

import pathlib

OUTPUT_DIR = pathlib.Path("data/exports")


def _ensure_dir() -> pathlib.Path:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    return OUTPUT_DIR


def to_docx(title: str, body: str, filename: str) -> str:
    try:
        import docx
    except ImportError as exc:  # pragma: no cover
        raise RuntimeError("python-docx not installed: pip install python-docx") from exc
    path = _ensure_dir() / filename
    document = docx.Document()
    document.add_heading(title, level=1)
    for para in body.split("\n\n"):
        document.add_paragraph(para.strip())
    document.save(path)
    return str(path)


def to_pdf(title: str, body: str, filename: str) -> str:
    try:
        from reportlab.lib.pagesizes import A4
        from reportlab.lib.styles import getSampleStyleSheet
        from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer
    except ImportError as exc:  # pragma: no cover
        raise RuntimeError("reportlab not installed: pip install reportlab") from exc
    path = _ensure_dir() / filename
    styles = getSampleStyleSheet()
    doc = SimpleDocTemplate(str(path), pagesize=A4)
    flow = [Paragraph(title, styles["Title"]), Spacer(1, 12)]
    for para in body.split("\n\n"):
        flow += [Paragraph(para.strip().replace("\n", "<br/>"), styles["BodyText"]), Spacer(1, 8)]
    doc.build(flow)
    return str(path)
