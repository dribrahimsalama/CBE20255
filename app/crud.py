from typing import List, Optional
from sqlalchemy.orm import Session
from sqlalchemy import select
from sqlalchemy.sql import func
from . import models, schemas


def create_question(db: Session, question: schemas.QuestionCreate) -> models.Question:
    db_question = models.Question(**question.dict())
    db.add(db_question)
    db.commit()
    db.refresh(db_question)
    return db_question


def update_question(
    db: Session, db_question: models.Question, updates: schemas.QuestionUpdate
) -> models.Question:
    for field, value in updates.dict(exclude_unset=True).items():
        setattr(db_question, field, value)
    db.commit()
    db.refresh(db_question)
    return db_question


def get_question(db: Session, question_id: int) -> Optional[models.Question]:
    return db.query(models.Question).filter(models.Question.id == question_id).first()


def list_questions(
    db: Session,
    *,
    year: Optional[int] = None,
    subject: Optional[str] = None,
    topic: Optional[str] = None,
    keyword: Optional[str] = None,
    limit: int = 50,
    offset: int = 0,
) -> List[models.Question]:
    query = db.query(models.Question)
    if year is not None:
        query = query.filter(models.Question.year == year)
    if subject is not None:
        query = query.filter(models.Question.subject.ilike(f"%{subject}%"))
    if topic is not None:
        query = query.filter(models.Question.topic.ilike(f"%{topic}%"))
    if keyword:
        if db.bind and db.bind.dialect.name == "postgresql":
            query = query.filter(
                models.Question.search_vector.match(keyword, postgresql_regconfig="english")
            )
        else:
            query = query.filter(models.Question.text.ilike(f"%{keyword}%"))
    return query.order_by(models.Question.year.desc(), models.Question.id.desc()).offset(offset).limit(limit).all()


def pending_review(db: Session, limit: int = 100):
    return (
        db.query(models.Question)
        .filter(models.Question.status != models.ReviewStatus.published)
        .order_by(models.Question.created_at.asc())
        .limit(limit)
        .all()
    )
