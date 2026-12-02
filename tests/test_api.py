import pytest
from fastapi.testclient import TestClient

from app.database import Base, engine
from app.main import app

client = TestClient(app)


@pytest.fixture(autouse=True)
def clean_database():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    yield


def test_demo_learning_flow():
    profile_res = client.post("/api/profile", json={"name": "Demo Student", "subject": "english"})
    assert profile_res.status_code == 200
    profile = profile_res.json()["profile"]
    profile_id = profile["id"]

    questions_res = client.get("/api/assessment/questions", params={"subject": "english"})
    assert questions_res.status_code == 200
    assert len(questions_res.json()["questions"]) == 5

    assessment_res = client.post("/api/assessment/submit", json={
        "profile_id": profile_id,
        "answers": [
            "I am a student and I study English.",
            "went",
            "I stayed home because it rained.",
            "Present Simple is for habits. Past Simple is for the past.",
            "Speaking is difficult for me because I need practice.",
        ],
    })
    assert assessment_res.status_code == 200
    assert assessment_res.json()["profile"]["level"] in {"beginner", "intermediate", "advanced"}

    quiz_res = client.post(f"/api/quiz/generate?profile_id={profile_id}")
    assert quiz_res.status_code == 200
    quiz = quiz_res.json()
    assert len(quiz["questions"]) == 5
    assert "correct_index" not in quiz["questions"][0]

    submit_res = client.post("/api/quiz/submit", json={
        "profile_id": profile_id,
        "quiz_id": quiz["quiz_id"],
        "answers": [1, 2, 0, 1, 1],
    })
    assert submit_res.status_code == 200
    assert submit_res.json()["total"] == 5

    chat_res = client.post("/api/chat/stream", json={
        "profile_id": profile_id,
        "message": "Present Simple mavzusini tushuntir.",
        "elapsed_seconds": 12,
        "pasted": False,
    })
    assert chat_res.status_code == 200
    assert "event: chunk" in chat_res.text
    assert "event: done" in chat_res.text

    progress_res = client.get(f"/api/progress/{profile_id}")
    assert progress_res.status_code == 200
    assert progress_res.json()["quiz_count"] == 1


def test_suspicious_signal_is_not_a_block():
    profile_res = client.post("/api/profile", json={"name": "Signal Student", "subject": "sat_math"})
    profile_id = profile_res.json()["profile"]["id"]
    res = client.post("/api/chat/stream", json={
        "profile_id": profile_id,
        "message": "Mana tayyor javob. " + ("Bu matn uzun. " * 12),
        "elapsed_seconds": 1.2,
        "pasted": True,
    })
    assert res.status_code == 200
    assert '"flagged": true' in res.text
