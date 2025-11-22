import enum
from datetime import datetime
from sqlalchemy import (
    Column,
    Integer,
    String,
    Text,
    DateTime,
    Enum,
    Index,
    Computed,
    event,
)
from sqlalchemy.dialects.postgresql import TSVECTOR
from .database import Base


class ReviewStatus(str, enum.Enum):
    draft = "draft"
    pending = "pending_review"
    published = "published"


class Question(Base):
    __tablename__ = "questions"

    id = Column(Integer, primary_key=True, index=True)
    year = Column(Integer, nullable=False)
    subject = Column(String(100), nullable=False)
    topic = Column(String(200), nullable=False)
    page = Column(Integer, nullable=False)
    image_path = Column(String(500), nullable=False)
    text = Column(Text, nullable=False)
    ocr_confidence = Column(String(50), nullable=True)
    source_pdf = Column(String(500), nullable=True)
    status = Column(Enum(ReviewStatus), nullable=False, default=ReviewStatus.draft)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(
        DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False
    )

    # Postgres-specific full text search column; computed when available
    search_vector = Column(
        TSVECTOR,
        Computed("to_tsvector('english', coalesce(text,''))", persisted=True),
        nullable=True,
    )

    __table_args__ = (
        Index("ix_questions_year", "year"),
        Index("ix_questions_subject", "subject"),
        Index("ix_questions_topic", "topic"),
        Index(
            "ix_questions_search_vector",
            "search_vector",
            postgresql_using="gin",
        ),
    )


@event.listens_for(Question, "before_insert")
@event.listens_for(Question, "before_update")
def update_search_vector(mapper, connection, target):
    if connection.engine.dialect.name != "postgresql":
        return
    # Computed column is handled by Postgres, but SQLAlchemy still attempts to
    # send explicit values when set locally. Ensure we leave it null so the
    # database recomputes.
    target.search_vector = None
