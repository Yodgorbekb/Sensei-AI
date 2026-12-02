from __future__ import annotations

import json
import re
from typing import Any, Iterator

from .config import settings
from .orthography import normalize_new_uzbek

try:
    from google import genai
    from google.genai import types
except Exception:  # SDK is optional for demo mode.
    genai = None
    types = None

_client = None


def get_client():
    global _client
    if not settings.gemini_api_key or genai is None:
        return None
    if _client is None:
        _client = genai.Client(api_key=settings.gemini_api_key)
    return _client


def ai_mode() -> str:
    return "gemini" if get_client() else "demo"


def _generate_text(prompt: str, system_instruction: str = "", json_mode: bool = False) -> str:
    client = get_client()
    if not client:
        raise RuntimeError("Gemini API kaliti sozlanmagan.")
    prompt = normalize_new_uzbek(prompt)
    system_instruction = normalize_new_uzbek(system_instruction)
    config_args: dict[str, Any] = {
        "system_instruction": system_instruction or "Javobni faqat yangi o‘zbek lotin alifbosida yoz.",
        "temperature": 0.55,
        "max_output_tokens": 1800,
    }
    if json_mode:
        config_args["response_mime_type"] = "application/json"
    response = client.models.generate_content(
        model=settings.gemini_model,
        contents=prompt,
        config=types.GenerateContentConfig(**config_args),
    )
    text = getattr(response, "text", None)
    if not text:
        raise RuntimeError("Gemini javob qaytarmadi.")
    return normalize_new_uzbek(text.strip())


def generate_assessment(prompt: str) -> dict[str, Any]:
    raw = _generate_text(prompt, json_mode=True)
    data = _parse_json(raw)
    level = data.get("level", "beginner")
    if level not in {"beginner", "intermediate", "advanced"}:
        level = "beginner"
    return {
        "level": level,
        "summary": normalize_new_uzbek(str(data.get("summary", "Daraja aniqlandi."))),
        "strengths": _clean_string_list(data.get("strengths", []), 5),
        "weak_topics": _clean_string_list(data.get("weak_topics", []), 6),
        "advice": normalize_new_uzbek(str(data.get("advice", "Bitta mavzudan boshlaymiz."))),
    }


def generate_quiz(prompt: str) -> dict[str, Any]:
    raw = _generate_text(prompt, json_mode=True)
    data = _parse_json(raw)
    questions = data.get("questions", [])
    if len(questions) != 5:
        raise ValueError("Quiz savollari soni 5 ta emas.")
    cleaned = []
    for item in questions:
        options = item.get("options", [])
        correct_index = int(item.get("correct_index", -1))
        if len(options) != 4 or correct_index not in range(4):
            raise ValueError("Quiz savoli formati noto‘g‘ri.")
        cleaned.append({
            "question": normalize_new_uzbek(str(item.get("question", ""))),
            "options": [normalize_new_uzbek(str(x)) for x in options],
            "correct_index": correct_index,
            "explanation": normalize_new_uzbek(str(item.get("explanation", ""))),
            "topic": normalize_new_uzbek(str(item.get("topic", "Umumiy mavzu"))),
        })
    return {"title": normalize_new_uzbek(str(data.get("title", "Sensei quiz"))), "questions": cleaned}


def generate_video_summary(youtube_url: str, prompt: str) -> dict[str, Any]:
    client = get_client()
    if not client:
        raise RuntimeError("Video tahlili uchun GEMINI_API_KEY sozlang. Hozir DEMO REJIMidasan.")

    # The current Gemini video-understanding guide passes public YouTube URLs
    # through the Interactions API as a video input with a URI.
    prompt = normalize_new_uzbek(prompt)
    interaction = client.interactions.create(
        model=settings.gemini_model,
        input=[
            {"type": "text", "text": prompt},
            {"type": "video", "uri": youtube_url},
        ],
    )
    raw = getattr(interaction, "output_text", None)
    if not raw:
        raise RuntimeError("Video bo‘yicha javob olinmadi. Havola ommaviy ekanini tekshir.")
    data = _parse_json(normalize_new_uzbek(raw))
    summary = _clean_string_list(data.get("summary", []), 7)
    if len(summary) < 5:
        raise ValueError("Video konspekti to‘liq kelmadi. Boshqa ommaviy video havolasini sinab ko‘r.")
    terms = data.get("terms", [])[:10]
    quiz = data.get("quiz", [])[:3]
    clean_terms = [{
        "term": normalize_new_uzbek(str(t.get("term", ""))),
        "meaning": normalize_new_uzbek(str(t.get("meaning", ""))),
    } for t in terms if isinstance(t, dict)]
    clean_quiz = []
    for q in quiz:
        if isinstance(q, dict) and len(q.get("options", [])) == 4:
            ci = int(q.get("correct_index", -1))
            if ci in range(4):
                clean_quiz.append({
                    "question": normalize_new_uzbek(str(q.get("question", ""))),
                    "options": [normalize_new_uzbek(str(v)) for v in q["options"]],
                    "correct_index": ci,
                    "explanation": normalize_new_uzbek(str(q.get("explanation", ""))),
                })
    if len(clean_quiz) != 3:
        raise ValueError("Videodan 3 ta quiz savoli ajratilmadi.")
    return {
        "title": normalize_new_uzbek(str(data.get("title", "Video konspekti"))),
        "summary": summary,
        "terms": clean_terms,
        "quiz": clean_quiz,
    }


def stream_gemini_chat(prompt: str, system_instruction: str) -> Iterator[str]:
    prompt = normalize_new_uzbek(prompt)
    system_instruction = normalize_new_uzbek(system_instruction)
    client = get_client()
    if not client:
        raise RuntimeError("Gemini API kaliti sozlanmagan.")
    config = types.GenerateContentConfig(
        system_instruction=system_instruction,
        temperature=0.6,
        max_output_tokens=900,
    )
    for chunk in client.models.generate_content_stream(
        model=settings.gemini_model,
        contents=prompt,
        config=config,
    ):
        piece = getattr(chunk, "text", None)
        if piece:
            yield piece


def _parse_json(text: str) -> dict[str, Any]:
    text = text.strip()
    if text.startswith("```"):
        text = re.sub(r"^```(?:json)?\s*|\s*```$", "", text, flags=re.IGNORECASE | re.DOTALL)
    try:
        data = json.loads(text)
    except json.JSONDecodeError:
        start = text.find("{")
        end = text.rfind("}")
        if start < 0 or end <= start:
            raise ValueError("AI JSON formatida javob bermadi.")
        data = json.loads(text[start:end + 1])
    if not isinstance(data, dict):
        raise ValueError("AI javobi JSON obyekt emas.")
    return data


def _clean_string_list(value: Any, limit: int) -> list[str]:
    if not isinstance(value, list):
        return []
    return [normalize_new_uzbek(str(item)) for item in value[:limit] if str(item).strip()]
