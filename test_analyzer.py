"""Unit tests for resume extraction, masking, and ATS scoring."""

import io
import json
from pathlib import Path
import unittest
from docx import Document

from src.extractor import (
    extract_candidate_info,
    extract_skills,
    mask_contact,
    read_uploaded_file,
    required_years,
    resume_years,
)
from src.model import analyze_resume, categorize


class DummyUpload:
    """Minimal upload stub mimicking Streamlit's UploadedFile."""

    def __init__(self, name: str, data: bytes):
        self.name = name
        self._data = data

    def getvalue(self) -> bytes:
        return self._data


class TestExtractor(unittest.TestCase):
    def test_mask_contact(self):
        text = "Contact me at ahmad@example.com or +92 300 1234567."
        masked = mask_contact(text)
        self.assertIn("[EMAIL REDACTED]", masked)
        self.assertIn("[PHONE REDACTED]", masked)
        self.assertNotIn("ahmad@example.com", masked)

    def test_extract_skills_and_experience(self):
        text = "3+ years experience in Python, SQL, Machine Learning, and Streamlit."
        skills = extract_skills(text)
        self.assertEqual(skills, ["machine learning", "python", "sql", "streamlit"])
        self.assertEqual(resume_years(text), 3.0)
        self.assertEqual(required_years("Requires 2-4 years of experience"), 2.0)

    def test_extract_candidate_info(self):
        resume = (
            "Muhammad Ahmad\n"
            "Lahore, Pakistan\n"
            "ahmad.dev@example.com | +92 300 1234567\n"
            "Education: Bachelor of Science in Computer Science\n"
            "Experience: 4 years in Python and NLP\n"
        )
        info = extract_candidate_info(resume)
        self.assertEqual(info["name"], "Muhammad Ahmad")
        self.assertEqual(info["email"], "ahmad.dev@example.com")
        self.assertIn("Bachelor", info["education"])
        self.assertEqual(info["location"], "Lahore, Pakistan")

    def test_read_docx_including_tables(self):
        doc = Document()
        doc.add_paragraph("Muhammad Ahmad")
        table = doc.add_table(rows=1, cols=2)
        table.cell(0, 0).text = "Python"
        table.cell(0, 1).text = "Docker"
        buf = io.BytesIO()
        doc.save(buf)
        extracted = read_uploaded_file(DummyUpload("resume.docx", buf.getvalue()))
        self.assertIn("Muhammad Ahmad", extracted)
        self.assertIn("Python", extracted)
        self.assertIn("Docker", extracted)


class TestModel(unittest.TestCase):
    def test_categorize(self):
        self.assertEqual(categorize(75.0), ("Strong Match", "GREEN"))
        self.assertEqual(categorize(55.0), ("Moderate Match", "YELLOW"))
        self.assertEqual(categorize(25.0), ("Weak Match", "RED"))

    def test_analyze_resume_tfidf(self):
        resume = (
            "Muhammad Ahmad\n"
            "Summary\nExperience: 3 years in Python, NLP, Scikit-learn, Streamlit, SQL.\n"
            "Education: Bachelor of Science in Computer Science.\n"
            "Skills: Python, NLP, Scikit-learn, Streamlit, SQL.\n"
            "Projects: Built an AI Resume Matching System.\n"
            "Certification: Applied Data Science."
        )
        jd_partial = (
            "Looking for an NLP Engineer with 2+ years experience in Python, NLP, "
            "Scikit-learn, Docker, and Bachelor's degree."
        )
        partial = analyze_resume(resume, jd_partial, model_name="tfidf")
        self.assertGreaterEqual(partial["ats_score"], 50.0)
        self.assertIn("python", partial["matched"])
        self.assertIn("docker", partial["missing"])
        self.assertEqual(partial["engine_used"], "tfidf")
        self.assertIsNone(partial["engine_warning"])

        jd_full = (
            "Looking for an NLP Engineer with 2+ years experience in Python, NLP, "
            "Scikit-learn, Streamlit, SQL, and Bachelor's degree to build an AI Resume Matching System."
        )
        full = analyze_resume(resume, jd_full, model_name="tfidf")
        self.assertGreaterEqual(full["ats_score"], 70.0)
        self.assertEqual(full["status"], "Strong Match")

    def test_trained_60_resume_model(self):
        root = Path(__file__).resolve().parent.parent
        dataset = json.loads((root / "data" / "training_resumes_60.json").read_text(encoding="utf-8"))
        self.assertEqual(len(dataset), 60)
        self.assertEqual(len({d["resume_text"] for d in dataset}), 60)

        js_raw = (root / "docs" / "trained_model.js").read_text(encoding="utf-8")
        self.assertTrue(js_raw.startswith("window.TRAINED_ATS_MODEL = "))
        js_payload = json.loads(js_raw.removeprefix("window.TRAINED_ATS_MODEL = ").rstrip(";\n"))
        self.assertEqual(js_payload["datasetSize"], 60)
        self.assertEqual(len(js_payload["weights"]), 5)

        sample = dataset[0]
        result = analyze_resume(sample["resume_text"], sample["job_description"], model_name="trained_60")
        self.assertEqual(result["engine_used"], "trained_60")
        self.assertIsNone(result["engine_warning"])
        self.assertGreaterEqual(result["ats_score"], 0.0)
        self.assertLessEqual(result["ats_score"], 100.0)


if __name__ == "__main__":
    unittest.main()
