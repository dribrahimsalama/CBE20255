from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field
from enum import Enum


class ReviewStatus(str, Enum):
    draft = "draft"
    pending = "pending_review"
    published = "published"


class QuestionBase(BaseModel):
    year: int
    subject: str
    topic: str
    page: int
    image_path: str
    text: str
    ocr_confidence: Optional[str] = None
    source_pdf: Optional[str] = None
    status: ReviewStatus = ReviewStatus.draft


class QuestionCreate(QuestionBase):
    pass


class QuestionUpdate(BaseModel):
    year: Optional[int] = None
    subject: Optional[str] = None
    topic: Optional[str] = None
    page: Optional[int] = None
    image_path: Optional[str] = None
    text: Optional[str] = None
    ocr_confidence: Optional[str] = None
    source_pdf: Optional[str] = None
    status: Optional[ReviewStatus] = None


class QuestionOut(QuestionBase):
    id: int
    created_at: datetime
    updated_at: datetime

    class Config:
        orm_mode = True
