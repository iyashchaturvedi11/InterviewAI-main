import json
import os
import re
from typing import Any

from dotenv import load_dotenv

load_dotenv()

try:
    from google import genai
except Exception:
    genai = None

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "").strip()
_client = genai.Client(api_key=GEMINI_API_KEY) if (genai and GEMINI_API_KEY) else None


def _extract_json(text: str) -> Any:
    text = text.strip()
    text = re.sub(r"^```(?:json)?\s*", "", text, flags=re.I)
    text = re.sub(r"\s*```$", "", text)
    try:
        return json.loads(text)
    except Exception:
        match = re.search(r"(\[.*\]|\{.*\})", text, flags=re.S)
        if match:
            return json.loads(match.group(1))
        raise


def _generate(prompt: str) -> str:
    if not _client:
        raise RuntimeError("Gemini is not configured")
    response = _client.models.generate_content(
        model="gemini-2.5-flash",
        contents=prompt,
    )
    return response.text or ""


def extract_skills(resume_text: str) -> list[str]:
    prompt = f"""
Extract the most relevant technical skills from this resume.
Return ONLY valid JSON as an array of strings, maximum 15 items.
Resume:
{resume_text[:12000]}
"""
    try:
        result = _extract_json(_generate(prompt))
        if isinstance(result, list):
            return [str(x) for x in result][:15]
    except Exception:
        pass

    keywords = [
        "Java", "Python", "C++", "SQL", "JavaScript", "React", "Next.js",
        "FastAPI", "Spring Boot", "Machine Learning", "Deep Learning",
        "NLP", "LLM", "RAG", "TensorFlow", "PyTorch", "AWS", "Azure",
        "Docker", "Git", "DSA", "OOP", "DBMS", "Computer Networks", "Linux"
    ]
    low = resume_text.lower()
    found = [k for k in keywords if k.lower() in low]
    return found[:15] or ["Problem Solving", "Communication"]


def generate_questions(job_role: str, skills: list[str]) -> list[dict]:
    prompt = f"""
Create 8 interview questions for a candidate applying for: {job_role}.
Candidate skills: {", ".join(skills)}.
Mix resume/project questions, fundamentals, practical scenarios, and one behavioral question.
Return ONLY valid JSON:
[
  {{"text":"...", "skill_tag":"...", "difficulty":"Easy|Medium|Hard"}}
]
"""
    try:
        result = _extract_json(_generate(prompt))
        if isinstance(result, list) and result:
            clean = []
            for q in result[:8]:
                if isinstance(q, dict) and q.get("text"):
                    clean.append({
                        "text": str(q["text"]),
                        "skill_tag": str(q.get("skill_tag", "General")),
                        "difficulty": str(q.get("difficulty", "Medium"))
                    })
            if clean:
                return clean
    except Exception:
        pass

    return fallback_questions(job_role, skills)


def evaluate_answer(question: str, answer: str) -> dict:
    prompt = f"""
Evaluate this interview answer.
Question: {question}
Candidate answer: {answer}

Return ONLY valid JSON:
{{
  "relevance_score": 0-10,
  "correctness_score": 0-10,
  "clarity_score": 0-10,
  "overall_score": 0-10,
  "feedback": "short actionable feedback"
}}
"""
    try:
        result = _extract_json(_generate(prompt))
        if isinstance(result, dict):
            vals = {
                "relevance_score": float(result.get("relevance_score", 0)),
                "correctness_score": float(result.get("correctness_score", 0)),
                "clarity_score": float(result.get("clarity_score", 0)),
                "overall_score": float(result.get("overall_score", 0)),
                "feedback": str(result.get("feedback", "")),
            }
            return vals
    except Exception:
        pass

    return fallback_evaluation(question, answer)


def generate_final_feedback(scores: list[dict]) -> str:
    if not scores:
        return "No answers were submitted."

    avg = sum(x["overall_score"] for x in scores) / len(scores)
    strengths = sum(1 for x in scores if x["overall_score"] >= 7)
    if avg >= 8:
        level = "Strong interview performance"
    elif avg >= 6:
        level = "Good foundation with room for improvement"
    else:
        level = "Needs more practice before the interview"

    return (
        f"{level}. Average score: {avg:.1f}/10. "
        f"{strengths} of {len(scores)} answers scored 7 or higher. "
        "Focus on giving structured answers, explaining your reasoning, "
        "and connecting concepts to concrete project examples."
    )


def fallback_questions(job_role: str, skills: list[str]) -> list[dict]:
    primary = skills[:4] or ["problem solving"]
    questions = [
        {
            "text": f"Tell me about your most relevant project for a {job_role} role and explain your contribution.",
            "skill_tag": "Project",
            "difficulty": "Easy",
        },
        {
            "text": f"Explain one important concept from {primary[0]} and give a practical example.",
            "skill_tag": primary[0],
            "difficulty": "Medium",
        },
        {
            "text": "Describe a difficult bug you faced and how you systematically found the root cause.",
            "skill_tag": "Debugging",
            "difficulty": "Medium",
        },
        {
            "text": "How would you design a backend API that remains reliable when many users access it simultaneously?",
            "skill_tag": "Backend",
            "difficulty": "Hard",
        },
        {
            "text": "What is one technical decision in your project that you would change today, and why?",
            "skill_tag": "System Design",
            "difficulty": "Medium",
        },
        {
            "text": "Explain how you would test a feature before deploying it to production.",
            "skill_tag": "Testing",
            "difficulty": "Medium",
        },
        {
            "text": "If a user reports that an AI system is hallucinating, how would you investigate the issue?",
            "skill_tag": "AI",
            "difficulty": "Hard",
        },
        {
            "text": "Why should we hire you for this role?",
            "skill_tag": "Behavioral",
            "difficulty": "Easy",
        },
    ]
    return questions


def fallback_evaluation(question: str, answer: str) -> dict:
    words = len(answer.split())
    if words == 0:
        return {
            "relevance_score": 0,
            "correctness_score": 0,
            "clarity_score": 0,
            "overall_score": 0,
            "feedback": "No answer was provided. Try answering with a clear structure and a concrete example.",
        }

    clarity = min(10, 4 + words / 25)
    relevance = min(10, 5 + words / 35)
    correctness = min(10, 5 + words / 45)
    overall = round((clarity + relevance + correctness) / 3, 1)

    return {
        "relevance_score": round(relevance, 1),
        "correctness_score": round(correctness, 1),
        "clarity_score": round(clarity, 1),
        "overall_score": overall,
        "feedback": (
            "Good attempt. Improve by using a clear structure such as "
            "concept → reasoning → example → result."
        ),
    }