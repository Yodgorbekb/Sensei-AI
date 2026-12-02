from __future__ import annotations

from pydantic import BaseModel, Field, field_validator


SUPPORTED_SUBJECTS = {"ielts_writing", "sat_math", "english"}


class ProfileCreate(BaseModel):
    name: str = Field(min_length=2, max_length=80)
    subject: str

    @field_validator("name")
    @classmethod
    def clean_name(cls, value: str) -> str:
        value = " ".join(value.strip().split())
        if len(value) < 2:
            raise ValueError("Ism kamida 2 ta belgidan iborat bo‘lsin.")
        return value

    @field_validator("subject")
    @classmethod
    def validate_subject(cls, value: str) -> str:
        if value not in SUPPORTED_SUBJECTS:
            raise ValueError("Hozircha tanlangan fan mavjud emas.")
        return value


class AssessmentSubmit(BaseModel):
    profile_id: int
    answers: list[str] = Field(min_length=5, max_length=5)


class ChatRequest(BaseModel):
    profile_id: int
    message: str = Field(min_length=1, max_length=5000)
    elapsed_seconds: float = Field(default=10, ge=0, le=86400)
    pasted: bool = False


class QuizSubmit(BaseModel):
    profile_id: int
    quiz_id: str
    answers: list[int] = Field(min_length=5, max_length=5)


class VideoRequest(BaseModel):
    profile_id: int
    youtube_url: str = Field(min_length=10, max_length=500)
