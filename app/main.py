import os
from pathlib import Path
from typing import List, Optional
from fastapi import Depends, FastAPI, File, UploadFile, Form, HTTPException
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.requests import Request
from sqlalchemy.orm import Session

from .database import Base, engine, get_db
from . import schemas, crud, models
from .ocr import ingest_pdf_file

Base.metadata.create_all(bind=engine)

app = FastAPI(title="Question OCR Service")

static_dir = Path(__file__).parent / "static"
image_dir = Path(os.getenv("IMAGE_DIR", "data/images"))
templates = Jinja2Templates(directory=str(Path(__file__).parent / "templates"))

app.mount("/static", StaticFiles(directory=str(static_dir)), name="static")
app.mount("/images", StaticFiles(directory=str(image_dir)), name="images")


@app.get("/", response_class=HTMLResponse)
async def home(
    request: Request, keyword: Optional[str] = None, db: Session = Depends(get_db)
):
    questions = crud.list_questions(db, keyword=keyword, limit=50)
    return templates.TemplateResponse(
        "home.html", {"request": request, "questions": questions, "keyword": keyword}
    )


@app.get("/questions/{question_id}", response_class=HTMLResponse)
async def view_question(
    request: Request, question_id: int, db: Session = Depends(get_db)
):
    question = crud.get_question(db, question_id)
    if not question:
        raise HTTPException(status_code=404, detail="Question not found")
    return templates.TemplateResponse(
        "question_detail.html", {"request": request, "question": question}
    )


@app.get("/admin/review", response_class=HTMLResponse)
async def review_queue(request: Request, db: Session = Depends(get_db)):
    questions = crud.pending_review(db)
    return templates.TemplateResponse(
        "review.html", {"request": request, "questions": questions}
    )


@app.post("/admin/questions/{question_id}/publish")
async def publish_question(question_id: int, db: Session = Depends(get_db)):
    question = crud.get_question(db, question_id)
    if not question:
        raise HTTPException(status_code=404, detail="Question not found")
    crud.update_question(
        db, question, schemas.QuestionUpdate(status=schemas.ReviewStatus.published)
    )
    return RedirectResponse("/admin/review", status_code=303)


@app.post("/admin/questions/{question_id}/update")
async def update_question(
    question_id: int,
    year: Optional[int] = Form(None),
    subject: Optional[str] = Form(None),
    topic: Optional[str] = Form(None),
    page: Optional[int] = Form(None),
    text: Optional[str] = Form(None),
    status: Optional[str] = Form(None),
    db: Session = Depends(get_db),
):
    question = crud.get_question(db, question_id)
    if not question:
        raise HTTPException(status_code=404, detail="Question not found")
    updates = schemas.QuestionUpdate(
        year=year,
        subject=subject,
        topic=topic,
        page=page,
        text=text,
        status=schemas.ReviewStatus(status) if status else None,
    )
    crud.update_question(db, question, updates)
    return RedirectResponse(f"/questions/{question_id}", status_code=303)


@app.post("/admin/upload")
async def upload_pdf_form(
    year: int = Form(...),
    subject: str = Form(...),
    topic: str = Form(...),
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
):
    uploads_dir = Path(os.getenv("UPLOAD_DIR", "data/uploads"))
    uploads_dir.mkdir(parents=True, exist_ok=True)
    saved_pdf = uploads_dir / file.filename
    saved_pdf.write_bytes(await file.read())

    records = ingest_pdf_file(
        pdf_path=saved_pdf,
        output_dir=Path(os.getenv("IMAGE_DIR", "data/images")),
        year=year,
        subject=subject,
        topic=topic,
    )
    for record in records:
        crud.create_question(
            db,
            schemas.QuestionCreate(
                **record, status=schemas.ReviewStatus.pending
            ),
        )
    return RedirectResponse("/admin/review", status_code=303)


@app.get("/api/questions", response_model=List[schemas.QuestionOut])
def api_list_questions(
    year: Optional[int] = None,
    subject: Optional[str] = None,
    topic: Optional[str] = None,
    keyword: Optional[str] = None,
    limit: int = 50,
    offset: int = 0,
    db: Session = Depends(get_db),
):
    return crud.list_questions(
        db,
        year=year,
        subject=subject,
        topic=topic,
        keyword=keyword,
        limit=limit,
        offset=offset,
    )


@app.get("/api/questions/{question_id}", response_model=schemas.QuestionOut)
def api_get_question(question_id: int, db: Session = Depends(get_db)):
    question = crud.get_question(db, question_id)
    if not question:
        raise HTTPException(status_code=404, detail="Question not found")
    return question


@app.post("/api/admin/upload")
async def api_upload_pdf(
    year: int = Form(...),
    subject: str = Form(...),
    topic: str = Form(...),
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
):
    uploads_dir = Path(os.getenv("UPLOAD_DIR", "data/uploads"))
    uploads_dir.mkdir(parents=True, exist_ok=True)
    saved_pdf = uploads_dir / file.filename
    saved_pdf.write_bytes(await file.read())

    records = ingest_pdf_file(
        pdf_path=saved_pdf,
        output_dir=Path(os.getenv("IMAGE_DIR", "data/images")),
        year=year,
        subject=subject,
        topic=topic,
    )
    created = []
    for record in records:
        created.append(
            crud.create_question(
                db,
                schemas.QuestionCreate(**record, status=schemas.ReviewStatus.pending),
            )
        )
    return {"created": len(created), "ids": [q.id for q in created]}


@app.put("/api/admin/questions/{question_id}", response_model=schemas.QuestionOut)
def api_update_question(
    question_id: int, updates: schemas.QuestionUpdate, db: Session = Depends(get_db)
):
    question = crud.get_question(db, question_id)
    if not question:
        raise HTTPException(status_code=404, detail="Question not found")
    return crud.update_question(db, question, updates)
