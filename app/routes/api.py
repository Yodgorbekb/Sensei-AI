from __future__ import annotations

import json
import re
import uuid
from datetime import date, timedelta
from typing import Any

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from sqlalchemy import desc, select, delete, func
from sqlalchemy.orm import Session

from .. import ai
from ..database import get_db, SessionLocal
from ..demo_data import get_assessment_questions, get_demo_quiz
from ..models import ChatMessage, QuizAttempt, QuizDraft, StudentProfile
from ..orthography import name_key, normalize_new_uzbek
from ..prompts import build_assessment_prompt, build_quiz_prompt, build_tutor_prompt, build_video_prompt
from ..schemas import AssessmentSubmit, ChatRequest, ProfileCreate, QuizSubmit, VideoRequest

router = APIRouter(prefix="/api", tags=["Sensei AI API"])

LEVEL_LABELS = {
    "beginner": "Boşlanğiç",
    "intermediate": "Örta",
    "advanced": "Yuqori",
    "not_assessed": "Aniqlanmagan",
}
SUBJECT_LABELS = {
    "ielts_writing": "IELTS Writing",
    "sat_math": "SAT Math",
    "english": "Ingliz tili",
}


def parse_json_list(value: str | None) -> list:
    try:
        result = json.loads(value or "[]")
        return result if isinstance(result, list) else []
    except (json.JSONDecodeError, TypeError):
        return []


def profile_payload(profile: StudentProfile) -> dict[str, Any]:
    accuracy = round((profile.correct_answers / profile.total_answers) * 100) if profile.total_answers else 0
    return {
        "id": profile.id,
        "name": normalize_new_uzbek(profile.name),
        "subject": profile.subject,
        "subject_label": SUBJECT_LABELS.get(profile.subject, profile.subject),
        "level": profile.level,
        "level_label": LEVEL_LABELS.get(profile.level, LEVEL_LABELS["not_assessed"]),
        "level_summary": normalize_new_uzbek(profile.level_summary),
        "strengths": [normalize_new_uzbek(x) for x in parse_json_list(profile.strengths_json)],
        "weak_topics": [normalize_new_uzbek(x) for x in parse_json_list(profile.weak_topics_json)],
        "correct_answers": profile.correct_answers,
        "total_answers": profile.total_answers,
        "accuracy": accuracy,
        "streak_days": profile.streak_days,
        "last_active_date": profile.last_active_date.isoformat() if profile.last_active_date else None,
    }


def get_profile_or_404(db: Session, profile_id: int) -> StudentProfile:
    profile = db.get(StudentProfile, profile_id)
    if not profile:
        raise HTTPException(status_code=404, detail="O‘quvchi profili topilmadi.")
    return profile


def touch_profile(profile: StudentProfile) -> None:
    today = date.today()
    if profile.last_active_date == today:
        return
    if profile.last_active_date == today - timedelta(days=1):
        profile.streak_days += 1
    else:
        profile.streak_days = 1
    profile.last_active_date = today


def detect_suspicious(message: str, elapsed_seconds: float, pasted: bool) -> tuple[bool, list[str]]:
    reasons: list[str] = []
    normalized = message.casefold()
    ready_answer_phrases = [
        "javobni ayt", "faqat javob", "tayyor javob", "yechib ber", "yeçib ber",
        "answer only", "give me the answer", "just the answer", "solve it for me",
    ]
    if pasted:
        reasons.append("Matn joylashtirish hodisasi qayd etildi")
    if elapsed_seconds < 3 and len(message.strip()) > 100:
        reasons.append("Javob juda qisqa vaqtda yuborildi")
    if any(phrase in normalized for phrase in ready_answer_phrases):
        reasons.append("Tayyor javob so‘rovi aniqlandi")
    return bool(reasons), reasons


def demo_chat_reply(profile: StudentProfile, message: str, suspicious: bool, weak_topics: list[str]) -> str:
    if suspicious:
        return (
            f"{profile.name}, bir narsani muloyim so‘rasam: bu javobni o‘zing yozdingmi yoki tayyor matndan foydalandingmi? "
            "Balki mavzu qiyin tuyulgandir — bu tabiiy. Seni ayblamayman. Qaysi qismi chalkash bo‘ldi? "
            "Keling, eng kichik qadamdan birga boshlaymiz."
        )
    subject = profile.subject
    text = message.casefold()
    if subject == "sat_math":
        if any(x in text for x in ["3x", "tenglama", "equation", "algebra"]):
            return (
                "Yaxshi, keling, buni shoshmasdan ko‘ramiz. Maqsad — x ni yolg‘iz qoldirish. "
                "Avval x bilan birga turgan qo‘shiluvchini qarama-qarshi amal bilan yo‘qotamiz. "
                "Masalan, tenglamaning ikki tomonidan bir xil sonni ayirish mumkin. "
                "Sening misolingda avval qaysi sonni ayirish kerak?"
            )
        return (
            "Keling, masalani kichik qismlarga ajratamiz. Avval savolda nima topilishi kerakligini o‘z so‘zing bilan ayt. "
            "Keyin berilgan maʼlumotlarni ajratamiz va bitta amal tanlaymiz. "
            "Hozircha hisoblashga shoshilma: nomaʼlum qiymat qaysi?"
        )
    if subject == "ielts_writing":
        if any(x in text for x in ["introduction", "essay", "writing", "task 2"]):
            return (
                "Yaxshi, IELTS Writing'da fikrni tartibli qurish muhim. Men senga tayyor introduction yozib bermayman; "
                "avval o‘z pozitsiyangni aniqlaymiz. Savoldagi asosiy mavzuga munosabating qanday: agree, disagree yoki partly agree? "
                "Bitta sodda gap bilan yozib ko‘r."
            )
        return (
            "Yaxshi urinish. Avval fikringni aniq qilamiz, keyin uni grammatik jihatdan kuchaytiramiz. "
            "Bitta asosiy fikr va uni qo‘llab-quvvatlaydigan bitta sabab tanla. "
            "Seningcha, o‘quvchi bu paragrafdan nimani tushunishi kerak?"
        )
    if any(x in text for x in ["yesterday", "present simple", "past simple", "grammar"]):
        return (
            "Keling, gapdagi vaqt belgisiga eʼtibor beramiz. Masalan, yesterday odatda o‘tgan vaqtni bildiradi. "
            "Shunda feʼlning qaysi shakli kerak bo‘ladi: hozirgi shaklmi yoki Past Simple shaklimi? "
            "Avval o‘zing tanla, keyin sababini birga tekshiramiz."
        )
    if weak_topics:
        topic = weak_topics[0]
        return (
            f"Bugun avval {topic} mavzusini mustahkamlaymiz. Men javobni darhol aytmayman; "
            "birinchi kichik ishorani beraman. Savoldagi asosiy belgini topa olasanmi? "
            "O‘zingning taxminingni yoz, keyin uni birga tekshiramiz."
        )
    return (
        "Yaxshi, fikringni eshitdim. Keling, buni bir kichik qadamga ajratamiz. "
        "Avval o‘zing nimani tushunganingni ayt, keyin qiyin joyini birga ochamiz. "
        "Senga hozir qaysi qism eng tushunarsiz tuyulyapti?"
    )


@router.get("/health")
def health():
    return {
        "status": "ok",
        "app": "Sensei AI",
        "mode": ai.ai_mode(),
        "model": ai.settings.gemini_model if ai.ai_mode() == "gemini" else None,
        "message": "Sensei AI ishlayapti.",
    }


@router.post("/profile")
def create_or_get_profile(payload: ProfileCreate, db: Session = Depends(get_db)):
    key = name_key(payload.name)
    profile = db.scalar(select(StudentProfile).where(StudentProfile.name_key == key))
    clean_name = normalize_new_uzbek(payload.name)
    if profile:
        profile.subject = payload.subject
        profile.name = clean_name
    else:
        profile = StudentProfile(name=clean_name, name_key=key, subject=payload.subject)
        db.add(profile)
    touch_profile(profile)
    db.commit()
    db.refresh(profile)
    return {"profile": profile_payload(profile), "mode": ai.ai_mode()}


@router.get("/profile/{profile_id}")
def get_profile(profile_id: int, db: Session = Depends(get_db)):
    profile = get_profile_or_404(db, profile_id)
    return {"profile": profile_payload(profile), "mode": ai.ai_mode()}


@router.get("/assessment/questions")
def assessment_questions(subject: str):
    if subject not in SUBJECT_LABELS:
        raise HTTPException(status_code=400, detail="Bu fan hozircha mavjud emas.")
    return {"subject": subject, "questions": get_assessment_questions(subject)}


@router.post("/assessment/submit")
def assessment_submit(payload: AssessmentSubmit, db: Session = Depends(get_db)):
    profile = get_profile_or_404(db, payload.profile_id)
    questions = get_assessment_questions(profile.subject)
    if len(payload.answers) != 5:
        raise HTTPException(status_code=400, detail="5 ta savolning barchasiga javob ber.")
    answers = [normalize_new_uzbek(x.strip()) for x in payload.answers]
    prompt = build_assessment_prompt(profile.subject, profile.name, questions, answers)
    try:
        result = ai.generate_assessment(prompt)
        mode = "gemini"
    except Exception:
        word_count = sum(len(re.findall(r"\w+", answer)) for answer in answers)
        avg = word_count / 5
        if avg < 4:
            level = "beginner"
            summary = "Asosiy tushunchalardan boshlash foydali bo‘ladi. Shoshilmay, har bir qadamni mustahkamlaymiz."
            strengths = ["Savollarga javob berishga urinding"]
            weak_topics = ["Asosiy tushunchalar", "Mustaqil izohlash"]
        elif avg < 11:
            level = "intermediate"
            summary = "Asosiy bilimlaring bor. Endi aniqlik va mustaqil fikrlashni kuchaytiramiz."
            strengths = ["Fikr bildira olasan", "Asosiy tushunchalarni taniysan"]
            weak_topics = ["Aniq izohlash", "Murakkab topshiriqlar"]
        else:
            level = "advanced"
            summary = "Javoblaring batafsil. Endi murakkab savollar va nozik xatolar ustida ishlaymiz."
            strengths = ["Batafsil fikr bildirish", "Mustaqil izohlash"]
            weak_topics = ["Aniqlik", "Murakkab qo‘llash"]
        result = {"level": level, "summary": normalize_new_uzbek(summary), "strengths": [normalize_new_uzbek(x) for x in strengths], "weak_topics": [normalize_new_uzbek(x) for x in weak_topics], "advice": "Bitta mavzuni tanlaymiz va uni kichik mashqlar bilan mustahkamlaymiz."}
        mode = "demo"
    profile.level = result["level"]
    profile.level_summary = normalize_new_uzbek(result["summary"])
    profile.strengths_json = json.dumps(result["strengths"], ensure_ascii=False)
    profile.weak_topics_json = json.dumps(result["weak_topics"], ensure_ascii=False)
    touch_profile(profile)
    db.commit()
    db.refresh(profile)
    return {"profile": profile_payload(profile), "assessment": result, "mode": mode}


@router.get("/chat/history/{profile_id}")
def chat_history(profile_id: int, db: Session = Depends(get_db)):
    get_profile_or_404(db, profile_id)
    messages = db.scalars(
        select(ChatMessage).where(ChatMessage.profile_id == profile_id).order_by(ChatMessage.created_at.asc()).limit(100)
    ).all()
    return {"messages": [{"id": m.id, "role": m.role, "content": normalize_new_uzbek(m.content), "flagged": m.flagged, "created_at": m.created_at.isoformat()} for m in messages]}


@router.post("/chat/stream")
def chat_stream(payload: ChatRequest, db: Session = Depends(get_db)):
    profile = get_profile_or_404(db, payload.profile_id)
    weak_topics = parse_json_list(profile.weak_topics_json)
    suspicious, reasons = detect_suspicious(payload.message, payload.elapsed_seconds, payload.pasted)
    user_message = normalize_new_uzbek(payload.message.strip())
    db.add(ChatMessage(
        profile_id=profile.id,
        role="user",
        content=user_message,
        flagged=suspicious,
        elapsed_seconds=payload.elapsed_seconds,
        pasted=payload.pasted,
    ))
    touch_profile(profile)
    previous = db.scalars(
        select(ChatMessage).where(ChatMessage.profile_id == profile.id).order_by(desc(ChatMessage.created_at)).limit(12)
    ).all()
    previous = list(reversed(previous))
    db.commit()

    history_text = "\n".join(
        ("O‘quvchi: " if m.role == "user" else "Sensei: ") + m.content
        for m in previous[:-1]
    )
    prompt = (
        f"Oldingi suhbat:\n{history_text}\n\nO‘quvchining yangi xabari: {user_message}\n"
        "Sensei, javob ber. Tayyor yechimni ochma; o‘quvchini bitta keyingi qadamga yo‘naltir."
    )
    system_prompt = build_tutor_prompt(profile.subject, profile.name, LEVEL_LABELS.get(profile.level, "Aniqlanmagan"), weak_topics, suspicious)

    def event_stream():
        full_text = ""
        used_mode = "gemini"
        yield "event: start\ndata: {}\n\n"
        try:
            if ai.ai_mode() == "gemini":
                for piece in ai.stream_gemini_chat(prompt, system_prompt):
                    full_text += piece
                    safe_piece = normalize_new_uzbek(piece)
                    data = json.dumps({"text": safe_piece}, ensure_ascii=False)
                    yield f"event: chunk\ndata: {data}\n\n"
            else:
                raise RuntimeError("demo")
        except Exception:
            used_mode = "demo"
            full_text = normalize_new_uzbek(demo_chat_reply(profile, user_message, suspicious, weak_topics))
            # Stream the demo answer in small chunks to preserve the same UI feel.
            words = full_text.split(" ")
            for i in range(0, len(words), 3):
                piece = " ".join(words[i:i + 3]) + (" " if i + 3 < len(words) else "")
                data = json.dumps({"text": piece}, ensure_ascii=False)
                yield f"event: chunk\ndata: {data}\n\n"
        full_text = normalize_new_uzbek(full_text).strip()
        with SessionLocal() as session:
            session.add(ChatMessage(profile_id=profile.id, role="assistant", content=full_text, flagged=suspicious))
            db_profile = session.get(StudentProfile, profile.id)
            if db_profile:
                touch_profile(db_profile)
            session.commit()
        done = {"flagged": suspicious, "reasons": reasons, "mode": used_mode, "mentor_note": suspicious}
        yield f"event: done\ndata: {json.dumps(done, ensure_ascii=False)}\n\n"

    return StreamingResponse(event_stream(), media_type="text/event-stream", headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})


@router.post("/quiz/generate")
def quiz_generate(profile_id: int, db: Session = Depends(get_db)):
    profile = get_profile_or_404(db, profile_id)
    weak_topics = parse_json_list(profile.weak_topics_json)
    prompt = build_quiz_prompt(profile.subject, LEVEL_LABELS.get(profile.level, "Başlang‘iç"), weak_topics)
    try:
        quiz = ai.generate_quiz(prompt)
        mode = "gemini"
    except Exception:
        quiz = get_demo_quiz(profile.subject)
        mode = "demo"
    quiz_id = str(uuid.uuid4())
    draft = QuizDraft(
        quiz_id=quiz_id,
        profile_id=profile.id,
        title=quiz["title"],
        questions_json=json.dumps(quiz["questions"], ensure_ascii=False),
    )
    db.add(draft)
    touch_profile(profile)
    db.commit()
    public_questions = [
        {"question": q["question"], "options": q["options"], "topic": q["topic"]}
        for q in quiz["questions"]
    ]
    return {"quiz_id": quiz_id, "title": quiz["title"], "questions": public_questions, "mode": mode}


@router.post("/quiz/submit")
def quiz_submit(payload: QuizSubmit, db: Session = Depends(get_db)):
    profile = get_profile_or_404(db, payload.profile_id)
    draft = db.get(QuizDraft, payload.quiz_id)
    if not draft or draft.profile_id != profile.id:
        raise HTTPException(status_code=404, detail="Quiz topilmadi. Yangisini boshlang.")
    if draft.submitted:
        raise HTTPException(status_code=409, detail="Bu quiz allaqachon tekshirilgan.")
    questions = json.loads(draft.questions_json)
    if len(questions) != 5 or len(payload.answers) != 5:
        raise HTTPException(status_code=400, detail="5 ta savolning barchasiga javob ber.")
    score = 0
    weak_topics: list[str] = []
    review = []
    for index, question in enumerate(questions):
        chosen = payload.answers[index]
        correct = int(question["correct_index"])
        is_correct = chosen == correct
        if is_correct:
            score += 1
        else:
            weak_topics.append(question.get("topic", "Umumiy mavzu"))
        review.append({
            "question": question["question"],
            "chosen_index": chosen,
            "correct_index": correct,
            "is_correct": is_correct,
            "explanation": question["explanation"],
            "topic": question.get("topic", "Umumiy mavzu"),
        })
    weak_topics = list(dict.fromkeys(weak_topics))
    existing_weak = parse_json_list(profile.weak_topics_json)
    # Recent errors are prioritized; keep a compact profile memory.
    merged_weak = list(dict.fromkeys(weak_topics + existing_weak))[:8]
    profile.weak_topics_json = json.dumps(merged_weak, ensure_ascii=False)
    profile.correct_answers += score
    profile.total_answers += len(questions)
    touch_profile(profile)
    draft.submitted = True
    attempt = QuizAttempt(
        profile_id=profile.id,
        subject=profile.subject,
        score=score,
        total=len(questions),
        questions_json=draft.questions_json,
        answers_json=json.dumps(payload.answers),
        weak_topics_json=json.dumps(weak_topics, ensure_ascii=False),
    )
    db.add(attempt)
    db.commit()
    return {
        "score": score,
        "total": len(questions),
        "percent": round(score / len(questions) * 100),
        "review": review,
        "weak_topics": [normalize_new_uzbek(x) for x in weak_topics],
        "profile": profile_payload(profile),
    }


@router.post("/video/summary")
def video_summary(payload: VideoRequest, db: Session = Depends(get_db)):
    profile = get_profile_or_404(db, payload.profile_id)
    url = payload.youtube_url.strip()
    if not re.match(r"^https?://(www\.)?(youtube\.com/watch\?v=|youtu\.be/|youtube\.com/shorts/)", url):
        raise HTTPException(status_code=400, detail="Ommaviy YouTube havolasini kiriting.")
    prompt = build_video_prompt(profile.name, profile.subject)
    try:
        result = ai.generate_video_summary(url, prompt)
    except Exception as exc:
        detail = normalize_new_uzbek(str(exc))
        raise HTTPException(status_code=422, detail=detail or "Video tahlilida xatolik yuz berdi.")
    note_text = result["title"] + "\n" + "\n".join(result["summary"])
    db.add(ChatMessage(profile_id=profile.id, role="assistant", content=normalize_new_uzbek("Video konspekti: " + note_text)))
    touch_profile(profile)
    db.commit()
    return {"summary": result, "mode": ai.ai_mode()}


@router.get("/progress/{profile_id}")
def progress(profile_id: int, db: Session = Depends(get_db)):
    profile = get_profile_or_404(db, profile_id)
    quizzes = db.scalars(select(QuizAttempt).where(QuizAttempt.profile_id == profile.id).order_by(desc(QuizAttempt.created_at)).limit(10)).all()
    history = [
        {"score": q.score, "total": q.total, "percent": round(q.score / q.total * 100) if q.total else 0, "date": q.created_at.date().isoformat()}
        for q in reversed(quizzes)
    ]
    recent_weak: list[str] = []
    for quiz in quizzes:
        recent_weak.extend(parse_json_list(quiz.weak_topics_json))
    if recent_weak:
        counts: dict[str, int] = {}
        for topic in recent_weak:
            counts[topic] = counts.get(topic, 0) + 1
        weak_ranked = sorted(counts.items(), key=lambda item: item[1], reverse=True)[:6]
        weak = [normalize_new_uzbek(topic) for topic, _ in weak_ranked]
    else:
        weak = [normalize_new_uzbek(x) for x in parse_json_list(profile.weak_topics_json)]
    return {
        "profile": profile_payload(profile),
        "quiz_history": history,
        "weak_topics": weak,
        "quiz_count": len(quizzes),
        "message_count": db.scalar(select(func.count(ChatMessage.id)).where(ChatMessage.profile_id == profile.id)) or 0,
    }


@router.delete("/chat/clear/{profile_id}")
def clear_chat(profile_id: int, db: Session = Depends(get_db)):
    get_profile_or_404(db, profile_id)
    db.execute(delete(ChatMessage).where(ChatMessage.profile_id == profile_id))
    db.commit()
    return {"ok": True, "message": "Chat tarixi tozalandi."}
