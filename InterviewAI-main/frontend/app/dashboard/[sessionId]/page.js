"use client";

import { useEffect, useState } from "react";
import { useParams, useRouter } from "next/navigation";

const API = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

export default function Dashboard() {
  const { sessionId } = useParams();
  const router = useRouter();
  const [data, setData] = useState(null);
  const [error, setError] = useState("");

  useEffect(() => {
    if (!sessionId) return;

    fetch(`${API}/api/interview/${sessionId}/results`)
      .then(async (res) => {
        const body = await res.json();
        if (!res.ok) throw new Error(body.detail || "Could not load results");
        return body;
      })
      .then(setData)
      .catch((err) => setError(err.message));
  }, [sessionId]);

  if (error) {
    return <main className="page"><section className="card"><div className="error">{error}</div></section></main>;
  }

  if (!data) {
    return <main className="page"><section className="card loading">Loading dashboard...</section></main>;
  }

  return (
    <main className="page">
      <section className="card dashboard">
        <div className="top-row">
          <span className="badge">INTERVIEW REPORT</span>
          <button className="secondary" onClick={() => router.push("/")}>New Interview</button>
        </div>

        <h1>{data.job_role}</h1>
        <p className="subtitle">Your personalized mock interview results</p>

        <div className="big-score">
          <strong>{data.average_score.toFixed(1)}</strong>
          <span>/ 10 average score</span>
        </div>

        <div className="final-feedback">
          <h2>Overall Feedback</h2>
          <p>{data.final_feedback}</p>
        </div>

        <h2>Question-by-question feedback</h2>

        <div className="results">
          {data.answers.map((item, index) => (
            <article className="result" key={index}>
              <div className="result-header">
                <span>Q{index + 1}</span>
                <strong>{item.overall_score.toFixed(1)}/10</strong>
              </div>
              <h3>{item.question}</h3>
              <p className="answer-preview">{item.answer}</p>
              <p><b>Feedback:</b> {item.feedback}</p>
              <div className="mini-scores">
                Relevance {item.relevance_score.toFixed(1)} ·
                Correctness {item.correctness_score.toFixed(1)} ·
                Clarity {item.clarity_score.toFixed(1)}
              </div>
            </article>
          ))}
        </div>
      </section>
    </main>
  );
}