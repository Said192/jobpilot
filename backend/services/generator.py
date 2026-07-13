"""Tailored resume / cover-letter generation and resume analysis.

Uses the optional LLM when available; otherwise deterministic templates —
clearly labeled so nothing pretends to be AI when it is not.
"""
from __future__ import annotations

from backend.schemas.core import AnalyzeResponse
from backend.services import llm
from backend.services.matcher import skill_gap

COVER_TEMPLATE = """Dear Hiring Manager,

I am writing to apply for the {title} position at {company}. My background includes {top_skills}, which aligns directly with the requirements described in your posting.

{gap_line}

I would welcome the opportunity to discuss how I can contribute to {company}. Thank you for your time and consideration.

Sincerely,
{name}"""

RESUME_TEMPLATE = """{name}
{email} | {phone}

SUMMARY
{summary}

SKILLS (prioritized for this role)
{skills}

EXPERIENCE
{experience}

PROJECTS
{projects}

EDUCATION
{education}"""


def generate_cover_letter(parsed: dict, job_title: str, company: str,
                          job_desc: str, tone: str = "professional") -> tuple[str, bool]:
    """Return (text, llm_used)."""
    prompt = (
        f"Write a concise, {tone}, ATS-friendly cover letter (max 300 words) for the role "
        f"'{job_title}' at {company}.\n\nJob description:\n{job_desc[:4000]}\n\n"
        f"Candidate profile (JSON):\n{parsed}\n\nUse only facts from the profile. No placeholders."
    )
    text = llm.complete(prompt, system="You are an expert career writer.")
    if text:
        return text.strip(), True

    matched, _missing = skill_gap(parsed.get("skills", []), job_desc)
    top = ", ".join((matched or parsed.get("skills", []))[:5]) or "relevant technical experience"
    gap_line = ("My hands-on experience with " + ", ".join(matched[:3]) +
                " maps directly onto your stack.") if matched else \
        "I am a fast learner and eager to close any remaining skill gaps quickly."
    return COVER_TEMPLATE.format(
        title=job_title, company=company, top_skills=top,
        gap_line=gap_line, name=parsed.get("name", "Candidate"),
    ), False


def generate_tailored_resume(parsed: dict, job_title: str, company: str,
                             job_desc: str) -> tuple[str, bool]:
    prompt = (
        f"Rewrite this resume, tailored for '{job_title}' at {company}. Keep it truthful, "
        f"ATS-friendly, plain text with clear section headers.\n\nJob description:\n"
        f"{job_desc[:4000]}\n\nResume (JSON):\n{parsed}"
    )
    text = llm.complete(prompt, system="You are an expert resume writer.")
    if text:
        return text.strip(), True

    matched, _ = skill_gap(parsed.get("skills", []), job_desc)
    ordered_skills = matched + [s for s in parsed.get("skills", []) if s not in matched]
    return RESUME_TEMPLATE.format(
        name=parsed.get("name", "Candidate"), email=parsed.get("email", ""),
        phone=parsed.get("phone", ""), summary=parsed.get("summary", "") or
        f"Candidate targeting {job_title} roles.",
        skills=", ".join(ordered_skills) or "—",
        experience="\n".join(parsed.get("experience", [])) or "—",
        projects="\n".join(parsed.get("projects", [])) or "—",
        education="\n".join(parsed.get("education", [])) or "—",
    ), False


def analyze_resume(parsed: dict, raw_text: str, job_desc: str = "") -> AnalyzeResponse:
    """Heuristic ATS-style analysis; LLM enriches notes when available.

    The ATS score is a transparent heuristic (keyword coverage + structure),
    not a real ATS simulation.
    """
    skills = parsed.get("skills", [])
    strengths, weaknesses = [], []
    score = 40
    if skills:
        strengths.append(f"{len(skills)} recognizable skills detected")
        score += min(len(skills) * 2, 20)
    else:
        weaknesses.append("No recognizable skills section — add an explicit Skills section")
    if parsed.get("email"):
        score += 5
    else:
        weaknesses.append("No contact email found")
    for section in ("experience", "education", "projects"):
        if parsed.get(section):
            strengths.append(f"Has a clear {section} section")
            score += 5
        else:
            weaknesses.append(f"Missing or unlabeled {section} section")
    if len(raw_text.split()) < 120:
        weaknesses.append("Resume is very short (<120 words)")
        score -= 10

    missing: list[str] = []
    if job_desc:
        matched, missing = skill_gap(skills, job_desc)
        cov = len(matched) / max(1, len(matched) + len(missing))
        score = int(0.6 * score + 40 * cov)
        if missing:
            weaknesses.append("Missing keywords for this job: " + ", ".join(missing[:10]))

    notes = llm.complete(
        f"Give 3 short, specific improvement tips for this resume:\n{raw_text[:3000]}",
        system="You are a resume coach. Be terse and concrete.", max_tokens=300) or ""
    return AnalyzeResponse(
        strengths=strengths, weaknesses=weaknesses, missing_keywords=missing[:20],
        ats_score=max(0, min(100, score)), notes=notes, llm_used=bool(notes),
    )
