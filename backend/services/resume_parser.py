"""Resume parsing: PDF / DOCX / TXT -> structured fields.

Heuristic, dependency-light parser. PDF via pypdf, DOCX via python-docx,
both imported lazily so the API can boot without them installed.
"""
from __future__ import annotations

import io
import logging
import re

from backend.schemas.core import ParsedResume
from backend.services.skills_lexicon import SKILL_LEXICON

logger = logging.getLogger(__name__)

SECTION_HEADERS = {
    "education": re.compile(r"^\s*(education|academics?|qualifications?)\b", re.I),
    "experience": re.compile(r"^\s*(work\s+)?(experience|employment|history)\b", re.I),
    "projects": re.compile(r"^\s*(projects?|portfolio)\b", re.I),
    "skills": re.compile(r"^\s*(technical\s+)?skills?\b", re.I),
    "summary": re.compile(r"^\s*(summary|objective|profile|about)\b", re.I),
}
EMAIL_RE = re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+")
PHONE_RE = re.compile(r"(\+?\d[\d\s().-]{7,}\d)")


def extract_text(filename: str, data: bytes) -> str:
    """Extract raw text from PDF, DOCX or TXT bytes."""
    lower = filename.lower()
    if lower.endswith(".pdf"):
        try:
            from pypdf import PdfReader
        except ImportError as exc:  # pragma: no cover
            raise RuntimeError("pypdf is required for PDF resumes: pip install pypdf") from exc
        reader = PdfReader(io.BytesIO(data))
        return "\n".join((page.extract_text() or "") for page in reader.pages)
    if lower.endswith(".docx"):
        try:
            import docx
        except ImportError as exc:  # pragma: no cover
            raise RuntimeError("python-docx is required for DOCX resumes") from exc
        document = docx.Document(io.BytesIO(data))
        return "\n".join(p.text for p in document.paragraphs)
    # default: treat as text
    return data.decode("utf-8", errors="replace")


def extract_skills(text: str) -> list[str]:
    """Match against a curated skill lexicon (case-insensitive, word-bounded)."""
    found: list[str] = []
    lowered = text.lower()
    for skill in SKILL_LEXICON:
        pattern = r"(?<![\w+#])" + re.escape(skill.lower()) + r"(?![\w+#])"
        if re.search(pattern, lowered):
            found.append(skill)
    return sorted(set(found), key=str.lower)


def parse_resume(filename: str, data: bytes) -> tuple[str, ParsedResume]:
    """Return (raw_text, structured ParsedResume)."""
    text = extract_text(filename, data)
    lines = [ln.strip() for ln in text.splitlines()]

    sections: dict[str, list[str]] = {k: [] for k in SECTION_HEADERS}
    current: str | None = None
    for line in lines:
        if not line:
            continue
        matched = next((name for name, rx in SECTION_HEADERS.items() if rx.match(line)), None)
        if matched:
            current = matched
            continue
        if current:
            sections[current].append(line)

    email = EMAIL_RE.search(text)
    phone = PHONE_RE.search(text)
    first_line = next((ln for ln in lines if ln), "")

    parsed = ParsedResume(
        name=first_line[:120],
        email=email.group(0) if email else "",
        phone=phone.group(1).strip() if phone else "",
        skills=extract_skills(text),
        education=sections["education"][:20],
        experience=sections["experience"][:40],
        projects=sections["projects"][:20],
        summary=" ".join(sections["summary"])[:1000],
    )
    return text, parsed
