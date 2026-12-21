"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";

const API = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

export default function Home() {
  const router = useRouter();
  const [file, setFile] = useState(null);
  const [role, setRole] = useState("Backend Developer");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  async function startInterview(e) {
    e.preventDefault();
    setError("");

    if (!file) {
      setError("Please upload your resume first.");
      return;
    }

    setLoading(true);

    try {
      const form = new FormData();
      form.append("file", file);

      const uploadRes = await fetch(`${API}/api/resume/upload`, {
        method: "POST",
        body: form,
      });

      const uploadText = await uploadRes.text();
      let uploadData = {};
      try { uploadData = JSON.parse(uploadText); } catch {}

      if (!uploadRes.ok) {
        throw new Error(uploadData.detail || uploadText || "Resume upload failed");
      }

      const startForm = new FormData();
      startForm.append("resume_id", String(uploadData.resume_id));
      startForm.append("job_role", role);

      const startRes = await fetch(`${API}/api/interview/start`, {
        method: "POST",
        body: startForm,
      });

      const startText = await startRes.text();
      let startData = {};
      try { startData = JSON.parse(startText); } catch {}

      if (!startRes.ok) {
        throw new Error(startData.detail || startText || "Could not create interview");
      }

      router.push(`/interview/${startData.session_id}`);
    } catch (err) {
      console.error(err);
      setError(err.message || "Something went wrong.");
    } finally {
      setLoading(false);
    }
  }

  return (
    <main className="page">
      <section className="card hero-card">
        <div className="badge">AI MOCK INTERVIEW</div>
        <h1>InterviewAI</h1>
        <p className="subtitle">
          Upload your resume and practice a personalized interview based on your
          skills, projects, and target role.
        </p>

        <form onSubmit={startInterview} className="form">
          <label>Resume</label>
          <input
            type="file"
            accept=".pdf,.docx,.txt,.md"
            onChange={(e) => setFile(e.target.files?.[0] || null)}
          />
          {file && <div className="file-name">✓ {file.name}</div>}

          <label>Target role</label>
          <input
            value={role}
            onChange={(e) => setRole(e.target.value)}
            placeholder="e.g. Backend Developer"
          />

          {error && <div className="error">{error}</div>}

          <button disabled={loading}>
            {loading ? "Generating your interview..." : "Start Mock Interview"}
          </button>
        </form>

        <div className="features">
          <div><b>01</b><span>Resume-based questions</span></div>
          <div><b>02</b><span>Real-time answer evaluation</span></div>
          <div><b>03</b><span>Performance dashboard</span></div>
        </div>
      </section>
    </main>
  );
}