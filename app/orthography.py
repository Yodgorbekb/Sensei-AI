"""Normalizer for the user's requested 28-letter Uzbek Latin orthography.

New-letter mappings:
    O' -> Ö, G' -> Ğ, Sh -> Ş, Ch -> Ç
Apostrophe used as a tutuq mark becomes U+02BC (ʼ).
"""
from __future__ import annotations

import re

TUTUQ = "ʼ"

# Common English and technical terms that should remain unchanged when they
# appear inside otherwise Uzbek explanations.
ENGLISH_PROTECTED = {
    "IELTS", "SAT", "Writing", "Math", "English", "Task", "Essay", "Reading",
    "Listening", "Speaking", "Grammar", "Vocabulary", "Feedback", "Thesis",
    "Introduction", "Conclusion", "API", "JSON", "YouTube", "Gemini", "AI",
    "Python", "FastAPI", "SQLAlchemy", "SQLite", "Google", "Inter", "Quiz",
    "Test", "Score", "Level", "Streak", "Prompt", "Video", "Option", "Options",
    "Task 1", "Task 2", "Band", "Band Score", "Equation", "Variable", "Algebra",
    "Geometry", "Derivative", "Integral", "Percentage", "Sentence", "Paragraph",
    "Topic Sentence", "Linking Words", "Multiple Choice", "Present Simple", "Past Simple",
    "Present Perfect", "Future Simple", "Conditionals", "Passive Voice", "Article",
    "Countable", "Uncountable", "Main Idea", "Overview", "Data", "Chart", "Table",
    "Question", "Questions", "Answer", "Answers", "Correct", "Incorrect", "Beginner",
    "Intermediate", "Advanced", "Browser", "Frontend", "Backend", "Database", "CSS",
    "HTML", "JavaScript", "Markdown", "YouTube URL", "API Key", "AI model",
    "check", "checks", "checked", "checking", "choose", "choosing", "choice",
    "school", "schools", "teacher", "teachers", "each", "which", "much", "such",
    "show", "shows", "shown", "short", "should", "share", "shared", "shape", "shapes",
    "chapter", "chemistry", "character", "machine", "search", "research", "chat",
    "channel", "challenge", "children", "child", "schedule", "schema", "scheme",
    "technical", "technology", "architecture", "approach", "achieve", "achievement",
}


def normalize_new_uzbek(text: str | None) -> str:
    """Convert common old Uzbek Latin spellings to the requested new letters.

    This is intentionally conservative around English academic/technical terms.
    Gemini is also instructed to generate the new orthography at source.
    """
    if not text:
        return ""

    protected: dict[str, str] = {}
    # Protect complete English terms before transforming Uzbek digraphs.
    pattern = re.compile(
        r"(?<![A-Za-z])(" + "|".join(re.escape(x) for x in sorted(ENGLISH_PROTECTED, key=len, reverse=True)) + r")(?![A-Za-z])",
        re.IGNORECASE,
    )

    def hold(match: re.Match) -> str:
        key = f"ZXQPROTECTED{len(protected)}QXZ"
        protected[key] = match.group(0)
        return key

    text = pattern.sub(hold, text)

    # Normalize apostrophe variants first.
    text = text.replace("ʻ", "'").replace("‘", "'").replace("’", "'").replace("`", "'")
    text = re.sub(r"(?i)o'(?=[a-z])", lambda m: "Ö" if m.group(0)[0].isupper() else "ö", text)
    text = re.sub(r"(?i)g'(?=[a-z])", lambda m: "Ğ" if m.group(0)[0].isupper() else "ğ", text)
    # Any remaining apostrophe between letters is the tutuq mark.
    text = re.sub(r"(?<=[A-Za-z])'(?=[A-Za-z])", TUTUQ, text)

    # Digraphs. Case is preserved according to the first letter.
    text = re.sub(r"(?i)sh", lambda m: "Ş" if m.group(0).isupper() or m.group(0)[0].isupper() else "ş", text)
    text = re.sub(r"(?i)ch", lambda m: "Ç" if m.group(0).isupper() or m.group(0)[0].isupper() else "ç", text)

    for key, value in protected.items():
        text = text.replace(key, value)
    return text


def name_key(name: str) -> str:
    normalized = normalize_new_uzbek(name).casefold()
    normalized = re.sub(r"\s+", " ", normalized).strip()
    return normalized
