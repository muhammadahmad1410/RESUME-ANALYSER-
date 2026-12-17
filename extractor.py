"""File reading, text cleaning, PII masking, and structured field extraction."""

import html
import io
import re
from docx import Document
from pdfminer.high_level import extract_text

from src.config import EDU_LEVELS, PRETTY_SKILLS, SKILL_PATTERNS


def read_uploaded_file(uploaded_file) -> str:
    """Read PDF, DOCX, or TXT upload and return plain text while preserving line breaks."""
    if uploaded_file is None:
        return ""
    name = uploaded_file.name.lower()
    data = uploaded_file.getvalue()
    if name.endswith(".pdf"):
        return extract_text(io.BytesIO(data))
    if name.endswith(".docx"):
        doc = Document(io.BytesIO(data))
        parts = [p.text for p in doc.paragraphs if p.text.strip()]
        for table in doc.tables:
            for row in table.rows:
                row_text = " | ".join(cell.text.strip() for cell in row.cells if cell.text.strip())
                if row_text:
                    parts.append(row_text)
        return "\n".join(parts)
    if name.endswith(".txt"):
        return data.decode("utf-8", errors="ignore")
    return ""


def mask_contact(text: str) -> str:
    """Redact emails and phone numbers for safe UI preview."""
    text = re.sub(r"[\w.+-]+@[\w-]+\.[\w.-]+", "[EMAIL REDACTED]", text)
    text = re.sub(r"(?<!\w)(?:\+?\d[\d\s().-]{7,}\d)(?!\w)", "[PHONE REDACTED]", text)
    return text


def clean_text(text: str) -> str:
    """Collapse repeated whitespace into single spaces."""
    return re.sub(r"\s+", " ", text).strip()


def esc(value) -> str:
    """HTML-escape arbitrary text for safe rendering."""
    return html.escape(str(value))


def pretty_skill(skill: str) -> str:
    """Return display-formatted skill name."""
    return PRETTY_SKILLS.get(skill, skill.title())


def extract_skills(text: str) -> list[str]:
    """Return sorted list of recognized skills found in text."""
    low = text.lower()
    return sorted(s for s, pattern in SKILL_PATTERNS.items() if pattern.search(low))


def skill_count(text: str, skill: str) -> int:
    """Count occurrences of a recognized skill in text."""
    return len(SKILL_PATTERNS[skill].findall(text.lower()))


def section_score(text: str) -> float:
    """Score presence of standard resume section headings (0-100)."""
    low = text.lower()
    sections = ["experience", "education", "skills", "projects", "summary", "certification"]
    return round(sum(1 for s in sections if s in low) / len(sections) * 100, 1)


def resume_years(text: str) -> float:
    """Extract maximum years of experience mentioned in a resume."""
    vals = [float(v) for v in re.findall(r"(\d+(?:\.\d+)?)\s*\+?\s*(?:years?|yrs?)", text.lower())]
    return max(vals) if vals else 0.0


def required_years(text: str) -> float:
    """Extract required years of experience mentioned in a job description."""
    low = text.lower()
    range_pat = r"(\d+)\s*(?:-|–|to)\s*\d+\s*\+?\s*(?:years?|yrs?)"
    vals = [float(a) for a in re.findall(range_pat, low)]
    stripped = re.sub(range_pat, " ", low)
    vals += [float(v) for v in re.findall(r"(\d+)\s*\+?\s*(?:years?|yrs?)", stripped)]
    return max(vals) if vals else 0.0


def edu_levels(text: str) -> set[int]:
    """Return set of education level ranks detected in text."""
    low = text.lower()
    found = set()
    for lvl, pat in EDU_LEVELS:
        if re.search(r"(?<![a-z])(?:" + pat + r")(?![a-z])", low):
            found.add(lvl)
    return found


def education_text(text: str) -> str:
    """Extract a short snippet describing the candidate's degree."""
    m = re.search(
        r"(?i)(?<![a-z])(b\.?\s?tech|b\.?\s?sc|bca|bba|b\.?com|bachelor[^\n,;|]{0,40}|"
        r"m\.?\s?tech|m\.?\s?sc|mca|mba|master[^\n,;|]{0,40}|ph\.?d)[^\n,;|]{0,45}",
        text,
    )
    return clean_text(m.group(0))[:60] if m else "Not found"


def guess_name(text: str) -> str:
    """Heuristically extract candidate name from the top lines of a resume."""
    for line in text.splitlines()[:8]:
        cleaned = line.strip()
        if (
            2 <= len(cleaned.split()) <= 4
            and re.fullmatch(r"[A-Za-z][A-Za-z .'-]+", cleaned)
            and not re.search(r"resume|curriculum|vitae|profile|summary|objective", cleaned, re.I)
        ):
            return cleaned.title() if cleaned.isupper() else cleaned
    return "Not found"


def guess_phone(text: str) -> str:
    """Extract a plausible phone number from text."""
    for m in re.finditer(r"(?<!\w)\+?\d[\d\s().-]{8,}\d(?!\w)", text):
        digits = re.sub(r"\D", "", m.group(0))
        if 9 <= len(digits) <= 13:
            return clean_text(m.group(0))
    return "Not found"


def guess_email(text: str) -> str:
    """Extract the first email address from text."""
    m = re.search(r"[\w.+-]+@[\w-]+\.[\w.-]+", text)
    return m.group(0) if m else "Not found"


def guess_location(text: str) -> str:
    """Heuristically extract candidate city/location from resume header."""
    head = text[:700]
    m = re.search(r"(?i)(?:location|address|city)\s*[:\-]\s*([^\n|]{3,60})", head)
    if m:
        return m.group(1).strip()
    m = re.search(r"\b([A-Z][a-z]+(?: [A-Z][a-z]+)?),\s*([A-Z][a-z]+(?: [A-Z][a-z]+)?|[A-Z]{2})\b", head)
    return m.group(0) if m else "Not found"


def extract_candidate_info(resume_text: str) -> dict[str, str]:
    """Extract structured candidate metadata from resume text."""
    return {
        "name": guess_name(resume_text),
        "email": guess_email(resume_text),
        "phone": guess_phone(resume_text),
        "education": education_text(resume_text),
        "location": guess_location(resume_text),
    }
