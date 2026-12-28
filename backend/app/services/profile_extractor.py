"""
ProfileExtractor — rule-based extraction of candidate profile fields from resume raw_text.

Uses regex and heuristics. Returns None for any field that cannot be reliably extracted.
"""
import re
from typing import Any, Optional


# Degree keywords (ordered longest-first to avoid partial matches)
DEGREE_KEYWORDS = [
    "B.Tech", "B.E.", "M.Tech", "M.E.", "BCA", "MCA",
    "B.Sc", "M.Sc", "MBA", "B.Com", "M.Com", "B.A.", "M.A.",
    "PhD", "Ph.D", "Diploma", "B.Arch", "M.Arch",
    "MBBS", "BDS", "B.Pharm", "M.Pharm","B.E",
]

# City names commonly found in Indian resumes
CITY_NAMES = [
    "Bengaluru", "Bangalore", "Hyderabad", "Chennai", "Mumbai", "Pune",
    "Delhi", "New Delhi", "Kolkata", "Ahmedabad", "Jaipur", "Surat",
    "Lucknow", "Kanpur", "Nagpur", "Visakhapatnam", "Mysuru", "Mysore",
    "Mangaluru", "Mangalore", "Kochi", "Coimbatore", "Noida", "Gurugram",
    "Gurgaon", "Patna", "Bhopal", "Indore", "Vadodara",
]

# Common section header names — used for multi-strategy section detection
SECTION_ALIASES = {
    "skills": ["skills", "technical skills", "key skills", "core skills",
               "skill set", "technologies", "tools", "technical expertise",
               "areas of expertise", "competencies"],
    "experience": ["experience", "work experience", "professional experience",
                   "employment", "employment history", "career history",
                   "work history", "internship", "internships"],
    "education": ["education", "educational background", "academic background",
                  "qualification", "qualifications", "academic qualifications"],
    "projects": ["projects", "academic projects", "personal projects",
                 "key projects", "project work", "project experience"],
    "certifications": ["certifications", "certificates", "certification",
                       "achievements", "accomplishments", "courses"],
}

# Experience level classification boundaries
FRESHER_MAX = 12       # 0–12 months → Fresher
LIMITED_EXP_MAX = 36   # 13–36 months → Limited Experience
# > 36 months → Experienced


def classify_experience_level(total_exp_months: int) -> str:
    """Classify experience level from total months of experience."""
    if total_exp_months <= FRESHER_MAX:
        return "Fresher"
    elif total_exp_months <= LIMITED_EXP_MAX:
        return "Limited Experience"
    else:
        return "Experienced"


class ProfileExtractor:
    """Extract structured profile fields from raw resume text."""

    @staticmethod
    def extract(raw_text: str) -> dict[str, Any]:
        """Return a dict of extracted fields. Unknown fields are None."""
        lines = [line.strip() for line in raw_text.splitlines() if line.strip()]

        return {
            "full_name": ProfileExtractor._extract_name(lines),
            "email": ProfileExtractor._extract_email(raw_text),
            "phone": ProfileExtractor._extract_phone(raw_text),
            "location": ProfileExtractor._extract_location(raw_text),
            "highest_qualification": ProfileExtractor._extract_degree(raw_text),
            "field_of_study": ProfileExtractor._extract_field_of_study(raw_text),
            "graduation_year": ProfileExtractor._extract_graduation_year(raw_text),
            "skills": ProfileExtractor._extract_skills(raw_text),
            "certifications": ProfileExtractor._extract_certifications(raw_text),
            "work_experience_entries": ProfileExtractor._extract_work_experience(raw_text),
            "projects": ProfileExtractor._extract_projects(raw_text),
            "total_exp_months": ProfileExtractor._compute_total_exp_months(raw_text),
        }

    # ------------------------------------------------------------------ #
    # Field extractors                                                     #
    # ------------------------------------------------------------------ #

    @staticmethod
    def _extract_name(lines: list[str]) -> Optional[str]:
        """Return the candidate's name from the first few lines."""
        # Lines that are clearly not a name
        skip_re = re.compile(
            r"(resume|curriculum vitae|\bcv\b|name\s*:|email|phone|mobile|address"
            r"|objective|summary|profile|linkedin|github|www\.|http|@)",
            re.IGNORECASE,
        )
        for line in lines[:8]:
            if skip_re.search(line):
                continue
            words = line.split()
            if len(words) < 1 or len(words) > 6:
                continue
            # Must be mostly letters (allow dots, hyphens, apostrophes)
            clean = re.sub(r"[.\-\s']", "", line)
            if not clean.isalpha():
                continue
            # At least one word must start with a capital letter
            if any(w[0].isupper() for w in words if w):
                return line
        return None

    @staticmethod
    def _extract_email(text: str) -> Optional[str]:
        match = re.search(r"[\w.+\-]+@[\w\-]+\.[\w.]+", text)
        return match.group(0) if match else None

    @staticmethod
    def _extract_phone(text: str) -> Optional[str]:
        """Match Indian phone formats."""
        # Try 10-digit starting with 6-9 (with optional +91 / 0 prefix)
        pattern = re.compile(
            r"(?:\+91[\s\-]?|0)?[6-9]\d{9}"
        )
        match = pattern.search(text)
        if match:
            digits = re.sub(r"\D", "", match.group(0))
            # Return last 10 digits
            return digits[-10:]
        return None

    @staticmethod
    def _extract_location(text: str) -> Optional[str]:
        # Explicit label
        for label in ("location", "address", "city", "place"):
            loc_match = re.search(
                r"(?i)" + re.escape(label) + r"\s*[:\-]\s*(.{3,80})", text
            )
            if loc_match:
                val = loc_match.group(1).split("\n")[0].strip()
                if val:
                    return val

        # Look for known city names
        for city in CITY_NAMES:
            if re.search(r"\b" + re.escape(city) + r"\b", text, re.IGNORECASE):
                return city
        return None

    @staticmethod
    def _extract_degree(text: str) -> Optional[str]:
        for degree in DEGREE_KEYWORDS:
            if re.search(r"\b" + re.escape(degree) + r"\b", text, re.IGNORECASE):
                return degree
        return None

    @staticmethod
    def _extract_field_of_study(text: str) -> Optional[str]:
        """Return the text near a degree keyword that indicates the field."""
        for degree in DEGREE_KEYWORDS:
            # Pattern: "B.Tech in Computer Science" or "B.Tech (Computer Science)"
            pattern = re.compile(
                r"\b" + re.escape(degree) + r"\b"
                r"[\s,]*(?:in|of|-)?\s*[\(\[]?\s*([A-Za-z][A-Za-z\s&/]{2,60}?)[\)\]]?"
                r"(?:\s*[-,\n]|$)",
                re.IGNORECASE,
            )
            match = pattern.search(text)
            if match:
                field = match.group(1).strip().rstrip(".,;")
                # Avoid false positives like years
                if field and not re.match(r"^\d", field):
                    return field
        return None

    @staticmethod
    def _extract_graduation_year(text: str) -> Optional[int]:
        """Find a 4-digit year (1980–2030) near a degree keyword."""
        for degree in DEGREE_KEYWORDS:
            deg_match = re.search(r"\b" + re.escape(degree) + r"\b", text, re.IGNORECASE)
            if deg_match:
                surrounding = text[max(0, deg_match.start() - 100): deg_match.end() + 150]
                year_match = re.search(r"\b(19[8-9]\d|20[0-3]\d)\b", surrounding)
                if year_match:
                    return int(year_match.group(1))
        # Fallback: any 4-digit year
        year_match = re.search(r"\b(19[8-9]\d|20[0-3]\d)\b", text)
        return int(year_match.group(1)) if year_match else None

    @staticmethod
    def _extract_skills(text: str) -> Optional[list[str]]:
        """Extract skills from a Skills section or inline skill lists."""
        section = ProfileExtractor._extract_section(text, SECTION_ALIASES["skills"])

        if not section:
            # Fallback: look for inline "Skills: Python, Flask, SQL" pattern
            inline = re.search(
                r"(?i)(?:skills?|technologies?|tools?)\s*[:\-]\s*(.+?)(?:\n\n|\Z)",
                text, re.DOTALL
            )
            if inline:
                section = inline.group(1)

        if not section:
            return None

        # Split by comma, newline, pipe, semicolon, bullet, slash
        raw = re.split(r"[,\n|;•·\t/]+", section)
        skills = []
        for s in raw:
            s = s.strip().strip("•·-–—*").strip()
            # Skip empty, too short, or obviously not skill names
            if len(s) < 2 or len(s) > 60:
                continue
            # Skip lines that look like section headers or sentences
            if re.search(r"\b(and|the|with|using|for|from|to|in|at|on)\b", s, re.I) and len(s) > 20:
                continue
            if s:
                skills.append(s)
        return skills if skills else None

    @staticmethod
    def _extract_certifications(text: str) -> Optional[list[str]]:
        """Extract certification names from a Certifications section."""
        section = ProfileExtractor._extract_section(text, SECTION_ALIASES["certifications"])
        if not section:
            return None

        lines = [line.strip().strip("•·-–—*").strip() for line in section.splitlines() if line.strip()]
        certs = [line for line in lines if len(line) > 4]
        return certs if certs else None

    @staticmethod
    def _extract_work_experience(text: str) -> Optional[list[dict]]:
        """Extract job title + duration pairs from an Experience section."""
        section = ProfileExtractor._extract_section(text, SECTION_ALIASES["experience"])
        if not section:
            return None

        entries = []
        date_pattern = re.compile(
            r"((?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*[\s,]+\d{4}"
            r"|\d{4})\s*[-–—to]+\s*((?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)"
            r"[a-z]*[\s,]+\d{4}|\d{4}|Present|Current|Now)",
            re.IGNORECASE,
        )

        lines = [line.strip() for line in section.splitlines() if line.strip()]
        for i, line in enumerate(lines):
            date_match = date_pattern.search(line)
            if date_match:
                duration = f"{date_match.group(1)} – {date_match.group(2)}"
                title_part = line[: date_match.start()].strip() or (lines[i + 1] if i + 1 < len(lines) else "")
                title_part = re.sub(r"[:\-–—|]+$", "", title_part).strip()
                if title_part:
                    entries.append({"job_title": title_part, "duration": duration})

        return entries if entries else None

    @staticmethod
    def _extract_projects(text: str) -> Optional[list[dict]]:
        """Extract project title + description from a Projects section."""
        section = ProfileExtractor._extract_section(text, SECTION_ALIASES["projects"])
        if not section:
            return None

        entries = []
        lines = [line.strip() for line in section.splitlines() if line.strip()]

        current_title: Optional[str] = None
        current_desc_parts: list[str] = []

        for line in lines:
            clean = line.strip("•·-–—*").strip()
            if not clean:
                continue
            if len(clean) < 80 and not clean.endswith(",") and clean[0].isupper():
                if current_title:
                    entries.append({
                        "title": current_title,
                        "description": " ".join(current_desc_parts).strip() or None,
                    })
                current_title = clean
                current_desc_parts = []
            else:
                current_desc_parts.append(clean)

        if current_title:
            entries.append({
                "title": current_title,
                "description": " ".join(current_desc_parts).strip() or None,
            })

        return entries if entries else None

    # ------------------------------------------------------------------ #
    # Experience month computation                                         #
    # ------------------------------------------------------------------ #

    @staticmethod
    def _compute_total_exp_months(text: str) -> int:
        """Estimate total experience in months from date ranges in experience section."""
        section = ProfileExtractor._extract_section(text, SECTION_ALIASES["experience"])
        if not section:
            return 0

        from datetime import datetime

        date_pattern = re.compile(
            r"((?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*[\s,]+\d{4}"
            r"|\d{4})\s*[-–—to]+\s*((?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)"
            r"[a-z]*[\s,]+\d{4}|\d{4}|Present|Current|Now)",
            re.IGNORECASE,
        )

        MONTH_ABBR = {
            "jan": 1, "feb": 2, "mar": 3, "apr": 4, "may": 5, "jun": 6,
            "jul": 7, "aug": 8, "sep": 9, "oct": 10, "nov": 11, "dec": 12,
        }

        def parse_date(s: str) -> Optional[datetime]:
            s = s.strip()
            if re.match(r"(?i)(present|current|now)", s):
                return datetime.now()
            m = re.match(r"([A-Za-z]+)\s+(\d{4})", s)
            if m:
                month = MONTH_ABBR.get(m.group(1)[:3].lower())
                if month:
                    return datetime(int(m.group(2)), month, 1)
            m = re.match(r"(\d{4})$", s)
            if m:
                return datetime(int(m.group(1)), 1, 1)
            return None

        total_months = 0
        for match in date_pattern.finditer(section):
            start_dt = parse_date(match.group(1))
            end_dt = parse_date(match.group(2))
            if start_dt and end_dt and end_dt >= start_dt:
                months = (end_dt.year - start_dt.year) * 12 + (end_dt.month - start_dt.month)
                total_months += max(0, months)

        return total_months

    # ------------------------------------------------------------------ #
    # Section extractor — multi-strategy                                   #
    # ------------------------------------------------------------------ #

    @staticmethod
    def _extract_section(text: str, section_headers: list[str]) -> Optional[str]:
        """
        Extract text under a section heading.

        Strategy 1: Header on its own line (strict).
        Strategy 2: Header at start of line followed by colon/dash then content on same line.
        Strategy 3: ALL-CAPS header line.
        """
        header_pattern = "|".join(re.escape(h) for h in section_headers)

        # Strategy 1 — header alone on a line (may have colon)
        lone_re = re.compile(
            r"^[ \t]*(?:" + header_pattern + r")\s*[:\-]?\s*$",
            re.IGNORECASE | re.MULTILINE,
        )

        # Strategy 2 — "Skills: Python, Java" (content on same line after colon)
        inline_re = re.compile(
            r"^[ \t]*(?:" + header_pattern + r")\s*[:\-]\s*(.+)",
            re.IGNORECASE | re.MULTILINE,
        )

        # Strategy 3 — ALL CAPS header like "SKILLS" or "TECHNICAL SKILLS"
        allcaps_headers = [h.upper() for h in section_headers]
        allcaps_pattern = "|".join(re.escape(h) for h in allcaps_headers)
        allcaps_re = re.compile(
            r"^[ \t]*(?:" + allcaps_pattern + r")\s*[:\-]?\s*$",
            re.MULTILINE,
        )

        # Generic next-section detector (title-case or ALL-CAPS short line)
        next_section_re = re.compile(
            r"^[ \t]*(?:[A-Z][A-Za-z\s]{2,40}|[A-Z\s]{4,40})[:\-]?\s*$",
            re.MULTILINE,
        )

        def _slice_from(match_obj):
            start = match_obj.end()
            next_m = next_section_re.search(text, start + 1)
            end = next_m.start() if next_m else len(text)
            return text[start:end].strip() or None

        m = lone_re.search(text) or allcaps_re.search(text)
        if m:
            result = _slice_from(m)
            if result:
                return result

        # Inline header — combine first-line content with subsequent lines
        m2 = inline_re.search(text)
        if m2:
            first_line = m2.group(1).strip()
            rest_start = m2.end()
            next_m = next_section_re.search(text, rest_start + 1)
            rest_end = next_m.start() if next_m else len(text)
            rest = text[rest_start:rest_end].strip()
            combined = (first_line + "\n" + rest).strip()
            return combined or None

        return None
