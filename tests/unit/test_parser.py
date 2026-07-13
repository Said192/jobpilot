from backend.services.resume_parser import extract_skills, parse_resume
from tests.conftest import SAMPLE_RESUME


def test_parse_txt_resume():
    raw, parsed = parse_resume("resume.txt", SAMPLE_RESUME.encode())
    assert parsed.email == "jane.doe@example.com"
    assert "Python" in parsed.skills
    assert "FastAPI" in parsed.skills
    assert parsed.experience, "experience section should be captured"
    assert parsed.education, "education section should be captured"
    assert raw.startswith("Jane Doe")


def test_extract_skills_word_boundaries():
    # "Java" must not fire inside "JavaScript"
    skills = extract_skills("I write JavaScript daily.")
    assert "JavaScript" in skills
    assert "Java" not in skills


def test_extract_skills_cpp_and_csharp():
    skills = extract_skills("Comfortable with C++ and C# but not plain talk of code.")
    assert "C++" in skills and "C#" in skills
