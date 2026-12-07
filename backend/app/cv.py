from pathlib import Path
from pypdf import PdfReader
from docx import Document
import re

def extract_text(path: str) -> str:
    p = Path(path)
    if p.suffix.lower() == ".pdf":
        return "\n".join(page.extract_text() or "" for page in PdfReader(path).pages)
    if p.suffix.lower() == ".docx":
        return "\n".join(x.text for x in Document(path).paragraphs)
    raise ValueError("Only PDF and DOCX CV files are supported")

def extract_skills(text: str) -> list[str]:
    catalog = ["accounting", "finance", "excel", "python", "java", "sql", "project management",
               "communication", "leadership", "marketing", "human resources", "procurement",
               "monitoring and evaluation", "data analysis", "customer service", "logistics",
               "public health", "nursing", "teaching", "engineering", "sales", "auditing",
               "research", "report writing", "computer skills", "networking", "programming"]
    lowered = text.lower()
    return [skill for skill in catalog if re.search(r"\b" + re.escape(skill) + r"\b", lowered)]
