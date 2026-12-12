"""Deterministic NLP/rule-based resume extraction & skill normalization utilities.

Preserves existing public entry points:
    extract_candidate_data(text, fallback_name, job_skills) -> dict
    score_candidate(candidate, resume_text, job) -> dict
    find_skills(text, extra_skills) -> list[str]
    normalize_skill(skill) -> str
    normalize_skill_list(skills) -> list[str]
"""

from __future__ import annotations

import math
import re
from collections import Counter
from datetime import datetime, timezone

# Kept aligned with configurable defaults in app.core.config
WEIGHTS = {
    "required_skills": 0.50,
    "preferred_skills": 0.15,
    "experience": 0.20,
    "education": 0.05,
    "semantic": 0.10,
}

# --------------------------------------------------------------------------
# Technical & Soft Skills Vocabulary + Canonical Normalization
# --------------------------------------------------------------------------
SKILL_VOCAB = [
    # languages
    "Python", "Java", "JavaScript", "TypeScript", "C++", "C#", "Go",
    "Rust", "Ruby", "PHP", "Swift", "Kotlin", "Scala", "R", "MATLAB", "Bash",
    # data stores
    "SQL", "NoSQL", "MongoDB", "PostgreSQL", "MySQL", "Redis", "SQLite",
    "Oracle", "Elasticsearch", "Cassandra", "DynamoDB",
    # web / frameworks
    "React", "Angular", "Vue", "Next.js", "Node.js", "Express", "Django",
    "Flask", "FastAPI", "Spring Boot", "Spring", ".NET", "HTML", "CSS",
    "Tailwind CSS", "Sass", "Redux", "GraphQL", "REST API", "gRPC",
    "Microservices", "React Native", "Flutter", "Android", "iOS",
    # cloud / devops
    "Docker", "Kubernetes", "AWS", "Azure", "GCP", "Terraform", "Ansible",
    "Jenkins", "CI/CD", "Git", "GitHub", "GitLab", "Linux", "DevOps",
    "MLOps", "Kafka", "RabbitMQ", "Nginx",
    # data / ml
    "Spark", "Hadoop", "Airflow", "Pandas", "NumPy", "scikit-learn",
    "TensorFlow", "PyTorch", "Keras", "NLP", "Machine Learning",
    "Deep Learning", "Computer Vision", "LLM", "OpenCV", "Data Analysis",
    "Data Visualization", "Statistics", "Tableau", "Power BI", "Excel",
    # quality / process
    "Selenium", "Pytest", "JUnit", "Cypress", "Agile", "Scrum", "Jira",
    "System Design", "Unit Testing",
    # product / business
    "Figma", "UI/UX", "Product Management", "Product Strategy",
    "Project Management", "SEO", "Salesforce", "SAP", "Recruitment",
    "Content Marketing", "Firebase",
]

SOFT_SKILL_VOCAB = [
    "Communication",
    "Leadership",
    "Teamwork",
    "Collaboration",
    "Problem Solving",
    "Critical Thinking",
    "Mentoring",
    "Stakeholder Management",
    "Time Management",
    "Adaptability",
    "Presentation",
    "Conflict Resolution",
]

# canonical (lowercase) -> aliases that should count as the same skill
SKILL_ALIASES = {
    "javascript": ["js", "ecmascript", "java script"],
    "typescript": ["ts"],
    "postgresql": ["postgres", "psql", "postgre sql"],
    "mongodb": ["mongo", "mongo db"],
    "kubernetes": ["k8s"],
    "node.js": ["nodejs", "node", "node js"],
    "next.js": ["nextjs", "next js"],
    "react": ["reactjs", "react.js"],
    "vue": ["vuejs", "vue.js"],
    "angular": ["angularjs", "angular.js"],
    "machine learning": ["ml"],
    "deep learning": ["dl"],
    "nlp": ["natural language processing"],
    "aws": ["amazon web services"],
    "gcp": ["google cloud", "google cloud platform"],
    "azure": ["microsoft azure"],
    "ci/cd": ["cicd", "ci-cd", "continuous integration", "continuous delivery"],
    "go": ["golang"],
    "scikit-learn": ["sklearn", "scikit learn"],
    "rest api": ["restful", "restful api", "rest apis", "restful apis"],
    "ui/ux": ["ux", "ui ux", "ui-ux"],
    "tailwind css": ["tailwind", "tailwindcss"],
    "llm": ["llms", "large language model", "large language models"],
    "spring boot": ["springboot"],
    ".net": ["dotnet", ".net core"],
    "c++": ["cpp"],
    "c#": ["csharp"],
    "html": ["html5"],
    "css": ["css3"],
    "docker": ["containerization", "containers"],
    "pytest": ["py.test"],
    "fastapi": ["fast api"],
    "pytorch": ["torch"],
    "tensorflow": ["tf"],
}

_CANON_DISPLAY: dict[str, str] = {s.lower(): s for s in SKILL_VOCAB + SOFT_SKILL_VOCAB}
_ALIAS_TO_CANON: dict[str, str] = {}
for _canon, _aliases in SKILL_ALIASES.items():
    _CANON_DISPLAY.setdefault(_canon, _canon.title())
    for _a in _aliases:
        _ALIAS_TO_CANON.setdefault(_a.lower(), _canon)


def _canonical(skill: str) -> str:
    cleaned = re.sub(r"\s+", " ", (skill or "").strip()).lower()
    return _ALIAS_TO_CANON.get(cleaned, cleaned)


def normalize_skill(skill: str) -> str:
    """Normalize a skill to its canonical display form while preserving custom skills."""
    raw = re.sub(r"\s+", " ", (skill or "").strip())
    if not raw:
        return ""
    canon = _canonical(raw)
    return _CANON_DISPLAY.get(canon, raw)


def normalize_skill_list(skills: list[str] | None) -> list[str]:
    """Normalize and deduplicate a list of skills preserving first-seen order."""
    seen: set[str] = set()
    normalized: list[str] = []
    for item in skills or []:
        if not item:
            continue
        display = normalize_skill(str(item))
        if not display:
            continue
        canon = _canonical(display)
        if canon not in seen:
            seen.add(canon)
            normalized.append(display)
    return normalized


def _variants(canonical: str) -> list[str]:
    names = {canonical}
    names.update(SKILL_ALIASES.get(canonical, []))
    return sorted(names, key=len, reverse=True)


_pattern_cache: dict[str, re.Pattern] = {}


def _skill_pattern(canonical: str) -> re.Pattern:
    """Word-boundary pattern for a skill and its aliases."""
    cached = _pattern_cache.get(canonical)
    if cached is not None:
        return cached
    parts = []
    for name in _variants(canonical):
        if name.isalpha() and len(name) <= 2:
            forms = "|".join(dict.fromkeys([re.escape(name.upper()), re.escape(name.capitalize())]))
            parts.append(f"(?-i:{forms})")
        else:
            parts.append(re.escape(name))
    body = "|".join(parts)
    pattern = re.compile(
        rf"(?<![A-Za-z0-9+#])(?:{body})(?![A-Za-z0-9+#])",
        re.IGNORECASE,
    )
    _pattern_cache[canonical] = pattern
    return pattern


def _has_skill(text: str, skill: str) -> bool:
    if not text or not skill:
        return False
    return bool(_skill_pattern(_canonical(skill)).search(text))


def candidate_has_skill(candidate_skills: list[str], resume_text: str, target_skill: str) -> bool:
    """Check both normalized extracted candidate skills and resume text."""
    target_canon = _canonical(target_skill)
    for item in candidate_skills or []:
        if _canonical(item) == target_canon:
            return True
    return _has_skill(resume_text, target_skill)


def find_skills(text: str, extra_skills: list[str] | None = None) -> list[str]:
    """Extract and normalize technical skills from text."""
    found: dict[str, str] = {}
    for skill in list(extra_skills or []) + SKILL_VOCAB:
        cleaned = str(skill or "").strip()
        if not cleaned:
            continue
        canon = _canonical(cleaned)
        if canon in found:
            continue
        if _has_skill(text, cleaned):
            found[canon] = normalize_skill(cleaned)
    return list(found.values())


def find_soft_skills(text: str) -> list[str]:
    found: dict[str, str] = {}
    for skill in SOFT_SKILL_VOCAB:
        canon = _canonical(skill)
        if canon not in found and _has_skill(text, skill):
            found[canon] = skill
    return list(found.values())


# --------------------------------------------------------------------------
# Contact details / name / location
# --------------------------------------------------------------------------
_EMAIL_RE = re.compile(r"[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}")
_PHONE_RE = re.compile(
    r"(?<!\d)(?:\+?\d{1,3}[\s.\-]?)?(?:\(?\d{2,5}\)?[\s.\-]?)\d{3,5}[\s.\-]?\d{3,5}(?!\d)"
)
_NAME_SKIP = re.compile(
    r"resume|curriculum|vitae|\bcv\b|profile|summary|objective|report|http|www\.|@|linkedin|github|portfolio|location|address",
    re.IGNORECASE,
)
_LOCATION_LABEL_RE = re.compile(
    r"(?:location|address|based\s+in|city)\s*[:\-]\s*([A-Za-z .,'\-]{2,60})",
    re.IGNORECASE,
)
_CITY_STATE_RE = re.compile(
    r"\b([A-Z][a-zA-Z.\-]+(?:\s+[A-Z][a-zA-Z.\-]+){0,2}),\s*([A-Z]{2}|India|USA|UK|Canada|Germany|Singapore|Australia|Remote)\b"
)


def _extract_email(text: str) -> str | None:
    match = _EMAIL_RE.search(text or "")
    return match.group(0) if match else None


def _extract_phone(text: str) -> str | None:
    for match in _PHONE_RE.finditer(text or ""):
        digits = re.sub(r"\D", "", match.group(0))
        if 10 <= len(digits) <= 13:
            return match.group(0).strip()
    return None


def _extract_location(text: str) -> str | None:
    lines = [ln.strip() for ln in (text or "").splitlines() if ln.strip()]
    for line in lines[:12]:
        labeled = _LOCATION_LABEL_RE.search(line)
        if labeled:
            return labeled.group(1).strip(" ,.-|")
        city_match = _CITY_STATE_RE.search(line)
        if city_match and "@" not in line and "http" not in line.lower():
            return f"{city_match.group(1)}, {city_match.group(2)}"
    return None


def _clean_filename_stem(filename: str) -> str:
    stem = re.sub(r"\.[A-Za-z0-9]+$", "", filename or "")
    stem = re.sub(r"[_\-.]+", " ", stem)
    stem = re.sub(r"(?i)\b(resume|cv|final|updated|new|copy)\b", " ", stem)
    stem = re.sub(r"\s+", " ", stem).strip()
    return stem.title() if re.fullmatch(r"[A-Za-z ]{3,40}", stem) else ""


def _extract_name(text: str, fallback_name: str) -> str | None:
    lines = [ln.strip() for ln in (text or "").splitlines() if ln.strip()]
    for line in lines[:10]:
        if _NAME_SKIP.search(line) or any(ch.isdigit() for ch in line):
            continue
        words = line.replace(",", " ").split()
        if not 2 <= len(words) <= 4:
            continue
        if not all(re.fullmatch(r"[A-Za-z][A-Za-z.'\-]*", w) for w in words):
            continue
        if line.isupper() or all(w[0].isupper() for w in words):
            return line.title() if line.isupper() else line
    cleaned = _clean_filename_stem(fallback_name)
    return cleaned or None


# --------------------------------------------------------------------------
# Education & Qualifications
# --------------------------------------------------------------------------
_EDU_SAFE = [
    (4, re.compile(r"\b(?:ph\.?\s?d|doctorate|doctoral)\b", re.I)),
    (3, re.compile(r"\b(?:master(?:'?s)?|m\.?\s?tech|m\.?\s?sc|mba|mca|m\.?\s?eng)\b", re.I)),
    (2, re.compile(r"\b(?:bachelor(?:'?s)?|b\.?\s?tech|b\.?\s?sc|bca|bba|b\.?\s?com|b\.?\s?eng|undergraduate)\b", re.I)),
    (1, re.compile(r"\b(?:diploma|associate(?:'?s)? degree)\b", re.I)),
]
_EDU_CASED = [
    (3, re.compile(r"(?<![A-Za-z])(?:M\.E\.?|M\.S\.?|MS|ME)(?![A-Za-z])")),
    (2, re.compile(r"(?<![A-Za-z])(?:B\.E\.?|B\.S\.?|BS|BE)(?![A-Za-z])")),
]


def _education_level(line: str) -> int:
    level = 0
    for lvl, rx in _EDU_SAFE + _EDU_CASED:
        if rx.search(line or ""):
            level = max(level, lvl)
    return level


def _extract_education(text: str) -> list[str]:
    seen, result = set(), []
    for raw in (text or "").splitlines():
        line = re.sub(r"\s+", " ", raw).strip(" •-–\t")
        if not line or len(line) > 140:
            continue
        if _education_level(line) and line.lower() not in seen:
            seen.add(line.lower())
            result.append(line)
        if len(result) >= 6:
            break
    return result


# --------------------------------------------------------------------------
# Section splitting (Projects, Certifications, Experience, Internships)
# --------------------------------------------------------------------------
_SECTION_HEADERS = {
    "experience": re.compile(r"^(?:work\s+)?experience|employment(?:\s+history)?|career\s+history$", re.I),
    "internships": re.compile(r"^internships?$", re.I),
    "projects": re.compile(r"^(?:key\s+|notable\s+|academic\s+|personal\s+)?projects?$", re.I),
    "certifications": re.compile(r"^certifications?(?:\s*&\s*licenses?)?|licenses?(?:\s*&\s*certifications?)?|credentials$", re.I),
    "education": re.compile(r"^education(?:\s*&\s*qualifications?)?|academic\s+background$", re.I),
    "skills": re.compile(r"^(?:technical\s+|core\s+)?skills(?:\s*&\s*tools)?|competencies$", re.I),
    "summary": re.compile(r"^(?:professional\s+)?summary|profile|objective|about(?:\s+me)?$", re.I),
}


def _split_sections(text: str) -> dict[str, list[str]]:
    sections: dict[str, list[str]] = {"_header": []}
    current = "_header"
    for raw in (text or "").splitlines():
        cleaned = re.sub(r"\s+", " ", raw).strip(" :•-–\t")
        if not cleaned:
            continue
        matched_section = None
        if len(cleaned) <= 45:
            for sec_name, rx in _SECTION_HEADERS.items():
                if rx.match(cleaned):
                    matched_section = sec_name
                    break
        if matched_section:
            current = matched_section
            sections.setdefault(current, [])
        else:
            sections.setdefault(current, []).append(raw.strip())
    return sections


def _extract_projects(text: str, extra_skills: list[str] | None = None) -> list[dict]:
    sections = _split_sections(text)
    lines = sections.get("projects", [])
    if not lines:
        return []

    projects: list[dict] = []
    current_title = ""
    current_bullets: list[str] = []

    def _flush():
        if not current_title and not current_bullets:
            return
        name = current_title or (current_bullets[0][:70] if current_bullets else "Project")
        summary = " ".join(current_bullets).strip()
        combined = f"{name} {summary}"
        tech = find_skills(combined, extra_skills)
        projects.append(
            {
                "name": name[:120],
                "summary": summary[:400],
                "tech": tech[:10],
            }
        )

    for raw in lines:
        stripped = re.sub(r"\s+", " ", raw).strip()
        if not stripped:
            continue
        is_bullet = stripped.startswith(("•", "-", "*", "–", "▪"))
        clean_line = stripped.lstrip("•-*–▪ \t")
        if not is_bullet and len(clean_line) <= 95 and not current_title:
            current_title = clean_line
        elif not is_bullet and len(clean_line) <= 95 and (current_bullets or len(projects) < 6):
            _flush()
            current_title = clean_line
            current_bullets = []
        else:
            current_bullets.append(clean_line)
        if len(projects) >= 8:
            break

    _flush()
    return projects[:8]


_CERT_LINE_RE = re.compile(
    r"\b(?:certified|certification|certificate|aws\s+certified|azure\s+|gcp\s+|pmp|scrum\s+master|cka|ckad|coursera|udemy|deeplearning\.ai)\b",
    re.IGNORECASE,
)


def _extract_certifications(text: str) -> list[str]:
    sections = _split_sections(text)
    seen: set[str] = set()
    certs: list[str] = []

    for raw in sections.get("certifications", []):
        line = re.sub(r"\s+", " ", raw).strip(" •-*–\t")
        if line and len(line) <= 150 and line.lower() not in seen:
            seen.add(line.lower())
            certs.append(line)

    if not certs:
        for raw in (text or "").splitlines():
            line = re.sub(r"\s+", " ", raw).strip(" •-*–\t")
            if line and 6 <= len(line) <= 140 and _CERT_LINE_RE.search(line):
                if line.lower() not in seen:
                    seen.add(line.lower())
                    certs.append(line)
            if len(certs) >= 8:
                break

    return certs[:10]


# --------------------------------------------------------------------------
# Experience & Internships
# --------------------------------------------------------------------------
_MONTHS = {
    m: i
    for i, m in enumerate(
        ["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"], 1
    )
}
_MONTH_RX = r"(?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\.?"
_RANGE_RE = re.compile(
    rf"(?:(?P<m1>{_MONTH_RX})[\s,]+)?(?P<y1>(?:19|20)\d{{2}})\s*(?:-|–|—|to)\s*"
    rf"(?:(?P<m2>{_MONTH_RX})[\s,]+)?(?P<y2>(?:19|20)\d{{2}}|present|current|now|ongoing|till date)",
    re.IGNORECASE,
)
_EXPLICIT_YEARS = [
    re.compile(
        r"(\d{1,2}(?:\.\d)?)\s*\+?\s*(?:years?|yrs?)(?:\s+of)?\s+(?:[A-Za-z/&\-]+\s+){0,3}experience",
        re.IGNORECASE,
    ),
    re.compile(
        r"experience[^.\n]{0,30}?(\d{1,2}(?:\.\d)?)\s*\+?\s*(?:years?|yrs?)",
        re.IGNORECASE,
    ),
]
_EDU_LINE_HINT = re.compile(
    r"university|college|institute|school|b\.?tech|m\.?tech|bachelor|master|diploma|"
    r"degree|ph\.?d|b\.?sc|m\.?sc|\bmba\b|graduat|gpa|cgpa|class\s+x",
    re.IGNORECASE,
)
_INTERN_RE = re.compile(r"\b(?:intern|internship|trainee|apprentice)\b", re.IGNORECASE)


def _month_index(year: int, month_token: str | None, default_month: int) -> int:
    month = default_month
    if month_token:
        month = _MONTHS.get(month_token[:3].lower(), default_month)
    return year * 12 + month


def _years_from_date_ranges(text: str) -> float:
    now = datetime.now(timezone.utc)
    now_idx = now.year * 12 + now.month
    spans: list[tuple[int, int]] = []
    for line in (text or "").splitlines():
        if _EDU_LINE_HINT.search(line):
            continue
        for m in _RANGE_RE.finditer(line):
            start = _month_index(int(m.group("y1")), m.group("m1"), 1)
            end_token = m.group("y2").lower()
            if end_token.isdigit():
                end = _month_index(int(end_token), m.group("m2"), 12)
            else:
                end = now_idx
            end = min(end, now_idx)
            if end > start:
                spans.append((start, end))
    if not spans:
        return 0.0
    spans.sort()
    merged = [list(spans[0])]
    for s, e in spans[1:]:
        if s <= merged[-1][1]:
            merged[-1][1] = max(merged[-1][1], e)
        else:
            merged.append([s, e])
    return sum(e - s for s, e in merged) / 12.0


def _estimate_experience_years(text: str) -> float | None:
    explicit = 0.0
    for rx in _EXPLICIT_YEARS:
        for m in rx.finditer(text or ""):
            explicit = max(explicit, float(m.group(1)))
    computed = _years_from_date_ranges(text)
    years = max(explicit, computed)
    if years <= 0:
        return None
    return round(min(years, 45.0), 1)


def _extract_experience_and_internships(text: str) -> tuple[list[str], list[str]]:
    sections = _split_sections(text)
    exp_result, exp_seen = [], set()
    intern_result, intern_seen = [], set()

    for raw in sections.get("internships", []):
        line = re.sub(r"\s+", " ", raw).strip(" •-–\t")
        if line and len(line) <= 200 and line.lower() not in intern_seen:
            intern_seen.add(line.lower())
            intern_result.append(line)

    for raw in (text or "").splitlines():
        line = re.sub(r"\s+", " ", raw).strip(" •-–\t")
        if not line or len(line) > 200 or _EDU_LINE_HINT.search(line):
            continue
        if _RANGE_RE.search(line):
            if _INTERN_RE.search(line):
                if line.lower() not in intern_seen:
                    intern_seen.add(line.lower())
                    intern_result.append(line)
            elif line.lower() not in exp_seen:
                exp_seen.add(line.lower())
                exp_result.append(line)
        if len(exp_result) >= 10 and len(intern_result) >= 6:
            break

    return exp_result[:10], intern_result[:6]


def build_relevant_resume_text(candidate: dict, fallback_text: str) -> str:
    """Build focused resume representation for semantic matching to avoid keyword stuffing."""
    parts: list[str] = []
    if candidate.get("skills"):
        parts.append("Skills: " + ", ".join(candidate["skills"]))
    if candidate.get("experience"):
        parts.append("Experience: " + " | ".join(candidate["experience"]))
    if candidate.get("internships"):
        parts.append("Internships: " + " | ".join(candidate["internships"]))
    for proj in candidate.get("projects") or []:
        if isinstance(proj, dict):
            parts.append(f"Project {proj.get('name', '')}: {proj.get('summary', '')} {' '.join(proj.get('tech', []))}")
        else:
            parts.append(str(proj))
    if candidate.get("education"):
        parts.append("Education: " + " | ".join(candidate["education"]))
    if candidate.get("certifications"):
        parts.append("Certifications: " + " | ".join(candidate["certifications"]))

    sections = _split_sections(fallback_text or "")
    for sec in ("summary", "experience", "projects", "skills", "education"):
        if sections.get(sec):
            parts.append(" ".join(sections[sec]))

    focused = "\n".join(parts).strip()
    return focused if len(focused) >= 80 else (fallback_text or "")


# --------------------------------------------------------------------------
# Term-frequency fallback cosine similarity
# --------------------------------------------------------------------------
_STOPWORDS = frozenset(
    """a an and are as at be been by for from has have in is it its of on or that the
    this to was were will with we you your our their they he she i my me not but if
    then than so such can may must should would about into over per also other
    more most any all each using use used work working experience years year
    responsible ability strong good new etc job role team candidate required
    requirements preferred skills skill""".split()
)
_TOKEN_RE = re.compile(r"[a-z][a-z0-9+#.]{1,}")


def _term_vector(text: str) -> Counter:
    tokens = [t.strip(".") for t in _TOKEN_RE.findall((text or "").lower())]
    counts = Counter(t for t in tokens if len(t) > 2 and t not in _STOPWORDS)
    return Counter({t: 1.0 + math.log(c) for t, c in counts.items()})


def _cosine(a: Counter, b: Counter) -> float:
    if not a or not b:
        return 0.0
    dot = sum(a[t] * b[t] for t in a.keys() & b.keys())
    na = math.sqrt(sum(v * v for v in a.values()))
    nb = math.sqrt(sum(v * v for v in b.values()))
    return dot / (na * nb) if na and nb else 0.0


# --------------------------------------------------------------------------
# Public API
# --------------------------------------------------------------------------
def extract_candidate_data(
    text: str,
    fallback_name: str = "",
    job_skills: list[str] | None = None,
) -> dict:
    """Turn raw resume text into structured candidate fields (deterministic baseline)."""
    text = text or ""
    exp_lines, intern_lines = _extract_experience_and_internships(text)
    education = _extract_education(text)
    certifications = _extract_certifications(text)
    projects = _extract_projects(text, job_skills)
    qualifications = list(dict.fromkeys(education + certifications))

    return {
        "name": _extract_name(text, fallback_name),
        "email": _extract_email(text),
        "phone": _extract_phone(text),
        "location": _extract_location(text),
        "skills": find_skills(text, job_skills),
        "soft_skills": find_soft_skills(text),
        "education": education,
        "qualifications": qualifications,
        "experience": exp_lines,
        "internships": intern_lines,
        "projects": projects,
        "certifications": certifications,
        "experience_years": _estimate_experience_years(text),
    }


def score_candidate(candidate: dict, resume_text: str, job: dict) -> dict:
    """Delegate to the centralized explainable scoring service."""
    from app.services.scoring_service import score_candidate_against_job

    return score_candidate_against_job(candidate, resume_text, job)
