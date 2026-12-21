"use client";

import { useEffect, useRef, useState } from "react";
import { useParams, useRouter } from "next/navigation";

const API = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";
const WS = process.env.NEXT_PUBLIC_WS_URL || "ws://localhost:8000";

export default function InterviewPage() {
  const { sessionId } = useParams();
  const router = useRouter();
  const socketRef = useRef(null);

  const [question, setQuestion] = useState(null);
  const [answer, setAnswer] = useState("");
  const [evaluation, setEvaluation] = useState(null);
  const [progress, setProgress] = useState({ index: 0, total: 0 });
  const [status, setStatus] = useState("Connecting...");
  const [error, setError] = useState("");

  useEffect(() => {
    if (!sessionId) return;

    const socket = new WebSocket(`${WS}/ws/interview/${sessionId}`);
    socketRef.current = socket;

    socket.onopen = () => setStatus("Interview in progress");

    socket.onmessage = (event) => {
      const data = JSON.parse(event.data);

      if (data.type === "question") {
        setQuestion(data.question);
        setProgress({ index: data.index, total: data.total });
        setEvaluation(null);
        setAnswer("");
        setStatus("Your turn");
      }

      if (data.type === "evaluation") {
        setEvaluation(data.scores);
        setStatus("Answer evaluated");
      }

      if (data.type === "complete") {
        setStatus("Interview completed");
        setTimeout(() => router.push(`/dashboard/${sessionId}`), 700);
      }

      if (data.type === "error") {
        setError(data.message);
        setStatus("Error");
      }
    };

    socket.onerror = () => {
      setError("Could not connect to the interview server. Check that FastAPI is running.");
      setStatus("Connection error");
    };

    socket.onclose = () => {
      if (status !== "Interview completed") setStatus("Connection closed");
    };

    return () => socket.close();
  }, [sessionId, router]);

  function submitAnswer() {
    if (!socketRef.current || socketRef.current.readyState !== WebSocket.OPEN) {
      setError("Connection is not ready.");
      return;
    }

    if (!answer.trim()) {
      setError("Please write an answer before submitting.");
      return;
    }

    setError("");
    setStatus("Evaluating...");
    socketRef.current.send(JSON.stringify({ answer }));
  }

  return (
    <main className="page">
      <section className="card interview-card">
        <div className="top-row">
          <span className="badge">LIVE INTERVIEW</span>
          <span>{status}</span>
        </div>

        <div className="progress">
          Question {progress.total ? progress.index + 1 : 0} / {progress.total || 0}
        </div>

        {error && <div className="error">{error}</div>}

        {question ? (
          <>
            <div className="question-meta">
              <span>{question.skill_tag}</span>
              <span>{question.difficulty}</span>
            </div>

            <h1 className="question">{question.text}</h1>

            <textarea
              value={answer}
              onChange={(e) => setAnswer(e.target.value)}
              placeholder="Type your interview answer here..."
              rows={9}
              disabled={!!evaluation}
            />

            {!evaluation && (
              <button onClick={submitAnswer}>Submit Answer</button>
            )}

            {evaluation && (
              <div className="evaluation">
                <h2>AI Feedback</h2>
                <div className="score-grid">
                  <Score label="Overall" value={evaluation.overall_score} />
                  <Score label="Relevance" value={evaluation.relevance_score} />
                  <Score label="Correctness" value={evaluation.correctness_score} />
                  <Score label="Clarity" value={evaluation.clarity_score} />
                </div>
                <p>{evaluation.feedback}</p>
                <small>The next question will appear automatically.</small>
              </div>
            )}
          </>
        ) : (
          <div className="loading">Preparing your personalized questions...</div>
        )}
      </section>
    </main>
  );
}

function Score({ label, value }) {
  return (
    <div className="score">
      <strong>{Number(value).toFixed(1)}</strong>
      <span>{label}</span>
    </div>
  );
}