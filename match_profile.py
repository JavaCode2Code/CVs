#!/usr/bin/env python3
"""Compare a resume with a Java backend developer profile.

Supports plain-text and Microsoft Word .docx resumes. Uses only Python's
standard library, so no package installation is required.
"""

from __future__ import annotations

import argparse
import math
import re
import sys
import zipfile
from collections import Counter
from pathlib import Path
from xml.etree import ElementTree

# Recognized profile skills and common names used for them in resumes.
SKILL_PATTERNS: dict[str, tuple[str, ...]] = {
    "Java": (r"\bjava\b",),
    "Spring / Spring Boot": (r"\bspring(?:\s+boot)?\b", r"\bspringboot\b"),
    "REST APIs": (r"\brest(?:ful)?\s+(?:api|apis|web services)\b",),
    "Microservices": (r"\bmicroservices?\b",),
    "SQL / relational databases": (r"\bsql\b", r"\b(?:postgres(?:ql)?|mysql|oracle)\b"),
    "JPA / Hibernate": (r"\bjpa\b", r"\bhibernate\b"),
    "Build tools (Maven / Gradle)": (r"\bmaven\b", r"\bgradle\b"),
    "Automated testing": (r"\b(?:junit|mockito|unit testing|automated testing)\b",),
    "Docker / containers": (r"\bdocker\b", r"\bcontainers?\b"),
    "Cloud (AWS / Azure / GCP)": (r"\b(?:aws|azure|gcp|google cloud)\b",),
    "Kafka / messaging": (r"\bkafka\b", r"\b(?:rabbitmq|messaging)\b"),
    "Git / version control": (r"\bgit\b", r"\bversion control\b"),
    "CI/CD": (r"\bci\s*/\s*cd\b", r"\bcontinuous integration\b", r"\bcontinuous delivery\b"),
}

TOKEN_PATTERN = re.compile(r"[a-z][a-z0-9+#.-]*", re.IGNORECASE)
DOCX_NS = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"


def read_docx(path: Path) -> str:
    """Extract paragraph text from a .docx file using its underlying XML."""
    try:
        with zipfile.ZipFile(path) as archive:
            xml = archive.read("word/document.xml")
    except (OSError, KeyError, zipfile.BadZipFile) as exc:
        raise ValueError(f"Could not read a valid DOCX file: {path}") from exc

    root = ElementTree.fromstring(xml)
    paragraphs = []
    for paragraph in root.iter(f"{DOCX_NS}p"):
        text = "".join(node.text or "" for node in paragraph.iter(f"{DOCX_NS}t"))
        if text.strip():
            paragraphs.append(text)
    return "\n".join(paragraphs)


def read_document(path: Path) -> str:
    if not path.is_file():
        raise ValueError(f"File not found: {path}")
    if path.suffix.lower() == ".docx":
        text = read_docx(path)
    else:
        try:
            text = path.read_text(encoding="utf-8")
        except UnicodeDecodeError as exc:
            raise ValueError(f"{path} is not UTF-8 text; use a .docx resume instead") from exc
    if not text.strip():
        raise ValueError(f"No readable text found in: {path}")
    return text


def tokens(text: str) -> list[str]:
    return [token.lower() for token in TOKEN_PATTERN.findall(text)]


def cosine_tfidf_similarity(left: str, right: str) -> float:
    """Return cosine similarity of two documents using smoothed TF-IDF."""
    left_counts, right_counts = Counter(tokens(left)), Counter(tokens(right))
    vocabulary = left_counts.keys() | right_counts.keys()
    if not vocabulary:
        return 0.0

    left_vector: dict[str, float] = {}
    right_vector: dict[str, float] = {}
    for term in vocabulary:
        document_frequency = int(term in left_counts) + int(term in right_counts)
        idf = math.log((1 + 2) / (1 + document_frequency)) + 1
        left_vector[term] = left_counts[term] * idf
        right_vector[term] = right_counts[term] * idf

    dot = sum(left_vector[term] * right_vector[term] for term in vocabulary)
    left_norm = math.sqrt(sum(value * value for value in left_vector.values()))
    right_norm = math.sqrt(sum(value * value for value in right_vector.values()))
    if not left_norm or not right_norm:
        return 0.0
    return dot / (left_norm * right_norm)


def find_skills(text: str) -> list[str]:
    return [
        skill
        for skill, patterns in SKILL_PATTERNS.items()
        if any(re.search(pattern, text, re.IGNORECASE) for pattern in patterns)
    ]


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Score a resume against a Java backend developer job profile."
    )
    parser.add_argument(
        "resume", nargs="?", type=Path, default=Path("Sateesh_Meena_ATS_Resume.docx"),
        help="resume file (.docx or UTF-8 text; default: %(default)s)",
    )
    parser.add_argument(
        "job_description", nargs="?", type=Path, default=Path("job_description.txt"),
        help="job description text file (default: %(default)s)",
    )
    args = parser.parse_args()

    try:
        resume_text = read_document(args.resume)
        job_text = read_document(args.job_description)
    except ValueError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 2

    resume_skills = find_skills(resume_text)
    required_skills = find_skills(job_text)
    matched_skills = [skill for skill in required_skills if skill in resume_skills]
    coverage = len(matched_skills) / len(required_skills) if required_skills else 0.0
    similarity = cosine_tfidf_similarity(resume_text, job_text)
    overall = 0.6 * similarity + 0.4 * coverage

    print(f"Resume: {args.resume}")
    print(f"Job profile: {args.job_description}")
    print(f"Overall match: {overall:.1%}")
    print(f"Text similarity: {similarity:.1%}")
    print(f"Required skill coverage: {coverage:.1%} ({len(matched_skills)}/{len(required_skills)})")
    print("Matched skills: " + (", ".join(matched_skills) if matched_skills else "None detected"))
    missing_skills = [skill for skill in required_skills if skill not in resume_skills]
    print("Skills not detected: " + (", ".join(missing_skills) if missing_skills else "None"))
    if not required_skills:
        print("Note: no recognized Java backend skills were found in the job description.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
