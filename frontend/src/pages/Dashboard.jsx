// src/pages/Dashboard.jsx
import { useEffect, useMemo, useState } from "react";
import api from "../api/axios";
import "../styles/layout.css";

function ProgressBar({ value }) {
  const v = Math.max(0, Math.min(100, Number(value) || 0));
  return (
    <div style={{ width: "100%", height: 10, borderRadius: 6, background: "#e5e7eb", border: "1px solid #d1d5db", overflow: "hidden" }}>
      <div style={{ width: `${v}%`, height: "100%", background: "#111", borderRadius: 6 }} />
    </div>
  );
}

export default function Dashboard() {
  const [loading, setLoading] = useState(true);
  const [err, setErr] = useState("");
  const [sum, setSum] = useState({
    overall_progress: 0, total_courses: 0, completed_courses: 0,
    in_progress_courses: 0, enrolled_courses: 0, not_started_courses: 0, uoc_completed: 0,
  });
  const [courses, setCourses] = useState([]);
  const [reco, setReco] = useState([]);

  useEffect(() => {
    (async () => {
      setLoading(true);
      setErr("");
      try {
        const [s, c] = await Promise.all([
          api.get("/progress/summary"),
          api.get("/progress/courses"),
        ]);
        setSum(s.data || {});
        setCourses(c.data || []);

        try {
          const r = await api.get("/recommendation/");
          const rec = Array.isArray(r.data) ? r.data : (r.data?.items ?? []);
          setReco(rec);
        } catch {
          setReco([]);
        }
      } catch (e) {
        setErr(String(e?.message || e));
      } finally {
        setLoading(false);
      }
    })();
  }, []);

  const activeList = useMemo(
    () => courses.filter(c => ["In progress", "Enrolled"].includes((c.status || "").trim())),
    [courses]
  );

  const certs = (sum.completed_courses ?? 0) || courses.filter(c => c.status === "Complete" || c.progress === 100).length;
  const totalHours = Math.round(
    courses.reduce((acc, c) => acc + (Number(c.units_of_credit) || 0) * 20 * ((Number(c.progress) || 0) / 100), 0)
  );

  return (
    <div className="grid" style={{ gap: 18 }}>
      <div className="section-title">
        <h2 style={{ margin: 0 }}>Dashboard</h2>
        <span className="badge">{loading ? "Syncing..." : "Up to date"}</span>
      </div>

      {err && (
        <div className="card" style={{ borderColor: "#5b2336", background: "#1a0f14", color: "#fca5a5" }}>
          Error: {err}
        </div>
      )}

      {/* KPI 六块 */}
      <div className="kpis6">
        <div className="kpi"><div className="title">Total</div><div className="value">{sum.total_courses ?? 0}</div></div>
        <div className="kpi"><div className="title">Completed</div><div className="value">{sum.completed_courses ?? 0}</div></div>
        <div className="kpi"><div className="title">Active</div><div className="value">{(sum.in_progress_courses ?? 0) + (sum.enrolled_courses ?? 0)}</div></div>
        <div className="kpi"><div className="title">Enrolled</div><div className="value">{sum.enrolled_courses ?? 0}</div></div>
        <div className="kpi"><div className="title">Not started</div><div className="value">{sum.not_started_courses ?? 0}</div></div>
        <div className="kpi"><div className="title">Avg progress</div><div className="value">{sum.overall_progress ?? 0}<span className="unit">%</span></div></div>
      </div>

      {/* Course Progress */}
      <section className="card">
        <h3 style={{ margin: "0 0 10px 0" }}>Course Progress</h3>
        {activeList.length === 0 ? (
          <div className="empty">No active courses yet.</div>
        ) : (
          <div className="progress-list">
            {activeList.map(c => (
              <div key={c.code + c.term} className="progress-row">
                <div className="progress-name" title={c.name}>{c.name}</div>
                <ProgressBar value={c.progress} />
              </div>
            ))}
          </div>
        )}

        <div className="badge-row">
          <div className="mini-card">
            <div className="mini-val">{certs}</div>
            <div className="mini-cap">Certificates Earned</div>
          </div>
          <div className="mini-card">
            <div className="mini-val">{totalHours}</div>
            <div className="mini-cap">Total Study Time</div>
          </div>
        </div>
      </section>

      {/* Recommended */}
      <section className="card">
        <h3 style={{ margin: "0 0 10px 0" }}>Recommended Courses</h3>
        {reco.length === 0 ? (
          <div className="empty">No recommendations yet.</div>
        ) : (
          <div className="reco-grid">
            {reco.map((r, i) => (
              <div key={i} className="reco-card">
                {r.image && <img src={r.image} alt="" className="reco-img" />}
                <div className="reco-body">
                  <div className="reco-title">{r.title || r.name || "Course"}</div>
                  <div className="reco-sub">{r.subtitle || r.description || ""}</div>
                </div>
              </div>
            ))}
          </div>
        )}
      </section>
    </div>
  );
}
