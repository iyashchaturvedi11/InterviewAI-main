import json
import os
import re
from pathlib import Path

from dotenv import load_dotenv
from fastapi import FastAPI, File, Form, UploadFile, WebSocket, WebSocketDisconnect, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from database import Base, SessionLocal, engine
from models import Resume, InterviewSession, Question, Answer
from ai_service import extract_skills, generate_questions, evaluate_answer, generate_final_feedback

load_dotenv()
Base.metadata.create_all(bind=engine)

app = FastAPI(title="InterviewAI API", version="1.0.0")

frontend_url = os.getenv("FRONTEND_URL", "http://localhost:3000")
origins = [x.strip() for x in frontend_url.split(",") if x.strip()]
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins or ["http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

UPLOAD_DIR = Path("uploads")
UPLOAD_DIR.mkdir(exist_ok=True)


def extract_text(filename: str, data: bytes) -> str:
    suffix = Path(filename).suffix.lower()

    if suffix == ".pdf":
        from pypdf import PdfReader
        temp = UPLOAD_DIR / f"temp_{filename.replace('/', '_')}"
        temp.write_bytes(data)
        try:
            reader = PdfReader(str(temp))
            return "\n".join(page.extract_text() or "" for page in reader.pages)
        finally:
            temp.unlink(missing_ok=True)

    if suffix == ".docx":
        from docx import Document
        temp = UPLOAD_DIR / f"temp_{filename.replace('/', '_')}"
        temp.write_bytes(data)
        try:
            doc = Document(str(temp))
            return "\n".join(p.text for p in doc.paragraphs)
        finally:
            temp.unlink(missing_ok=True)

    if suffix in {".txt", ".md"}:
        return data.decode("utf-8", errors="ignore")

    raise HTTPException(400, "Supported files: PDF, DOCX, TXT, MD")


@app.get("/")
def root():
    return {"message": "InterviewAI API is running"}


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/api/resume/upload")
async def upload_resume(file: UploadFile = File(...)):
    data = await file.read()
    if not data:
        raise HTTPException(400, "Empty file")

    text = extract_text(file.filename, data).strip()
    if len(text) < 40:
        raise HTTPException(400, "Could not extract enough text from the resume")

    db = SessionLocal()
    try:
        skills = extract_skills(text)
        resume = Resume(
            filename=file.filename,
            text=text,
            skills=json.dumps(skills),
        )
        db.add(resume)
        db.commit()
        db.refresh(resume)

        return {
            "resume_id": resume.id,
            "filename": resume.filename,
            "skills": skills,
            "message": "Resume uploaded successfully",
        }
    finally:
        db.close()


@app.post("/api/interview/start")
def start_interview(resume_id: int = Form(...), job_role: str = Form(...)):
    db = SessionLocal()
    try:
        resume = db.get(Resume, resume_id)
        if not resume:
            raise HTTPException(404, "Resume not found")

        skills = json.loads(resume.skills or "[]")
        questions = generate_questions(job_role.strip(), skills)

        session = InterviewSession(
            resume_id=resume.id,
            job_role=job_role.strip(),
            status="in_progress",
        )
        db.add(session)
        db.flush()

        for idx, q in enumerate(questions):
            db.add(Question(
                session_id=session.id,
                text=q["text"],
                skill_tag=q.get("skill_tag", "General"),
                difficulty=q.get("difficulty", "Medium"),
                order_index=idx,
            ))

        db.commit()
        db.refresh(session)

        return {
            "session_id": session.id,
            "job_role": session.job_role,
            "question_count": len(questions),
        }
    finally:
        db.close()


@app.get("/api/interview/{session_id}")
def get_session(session_id: int):
    db = SessionLocal()
    try:
        session = db.get(InterviewSession, session_id)
        if not session:
            raise HTTPException(404, "Interview session not found")

        questions = sorted(session.questions, key=lambda x: x.order_index)
        return {
            "session_id": session.id,
            "job_role": session.job_role,
            "status": session.status,
            "questions": [
                {
                    "id": q.id,
                    "text": q.text,
                    "skill_tag": q.skill_tag,
                    "difficulty": q.difficulty,
                }
                for q in questions
            ],
        }
    finally:
        db.close()


@app.websocket("/ws/interview/{session_id}")
async def interview_socket(websocket: WebSocket, session_id: int):
    await websocket.accept()
    db = SessionLocal()

    try:
        session = db.get(InterviewSession, session_id)
        if not session:
            await websocket.send_json({"type": "error", "message": "Session not found"})
            await websocket.close()
            return

        questions = sorted(session.questions, key=lambda x: x.order_index)

        for idx, question in enumerate(questions):
            existing = db.query(Answer).filter(Answer.question_id == question.id).first()

            await websocket.send_json({
                "type": "question",
                "index": idx,
                "total": len(questions),
                "question": {
                    "id": question.id,
                    "text": question.text,
                    "skill_tag": question.skill_tag,
                    "difficulty": question.difficulty,
                },
            })

            if existing:
                await websocket.send_json({
                    "type": "evaluation",
                    "index": idx,
                    "scores": {
                        "relevance_score": existing.relevance_score,
                        "correctness_score": existing.correctness_score,
                        "clarity_score": existing.clarity_score,
                        "overall_score": existing.overall_score,
                        "feedback": existing.feedback,
                    },
                })
                continue

            data = await websocket.receive_json()
            answer_text = str(data.get("answer", "")).strip()

            evaluation = evaluate_answer(question.text, answer_text)

            answer = Answer(
                question_id=question.id,
                transcript=answer_text or "No answer provided.",
                relevance_score=evaluation["relevance_score"],
                correctness_score=evaluation["correctness_score"],
                clarity_score=evaluation["clarity_score"],
                overall_score=evaluation["overall_score"],
                feedback=evaluation["feedback"],
            )
            db.add(answer)
            db.commit()

            await websocket.send_json({
                "type": "evaluation",
                "index": idx,
                "scores": evaluation,
            })

        scores = [
            {
                "overall_score": q.answer.overall_score
            }
            for q in questions
            if q.answer
        ]
        session.status = "completed"
        session.final_feedback = generate_final_feedback(scores)
        db.commit()

        await websocket.send_json({
            "type": "complete",
            "session_id": session.id,
        })

    except WebSocketDisconnect:
        pass
    except Exception as exc:
        await websocket.send_json({"type": "error", "message": str(exc)})
    finally:
        db.close()


@app.get("/api/interview/{session_id}/results")
def results(session_id: int):
    db = SessionLocal()
    try:
        session = db.get(InterviewSession, session_id)
        if not session:
            raise HTTPException(404, "Interview session not found")

        questions = sorted(session.questions, key=lambda x: x.order_index)
        answers = []
        for q in questions:
            if q.answer:
                answers.append({
                    "question": q.text,
                    "skill_tag": q.skill_tag,
                    "difficulty": q.difficulty,
                    "answer": q.answer.transcript,
                    "relevance_score": q.answer.relevance_score,
                    "correctness_score": q.answer.correctness_score,
                    "clarity_score": q.answer.clarity_score,
                    "overall_score": q.answer.overall_score,
                    "feedback": q.answer.feedback,
                })

        avg = round(
            sum(a["overall_score"] for a in answers) / len(answers), 1
        ) if answers else 0

        return {
            "session_id": session.id,
            "job_role": session.job_role,
            "status": session.status,
            "average_score": avg,
            "final_feedback": session.final_feedback or "Complete the interview to see final feedback.",
            "answers": answers,
        }
    finally:
        db.close()