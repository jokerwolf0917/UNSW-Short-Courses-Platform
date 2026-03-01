import { useEffect, useState } from "react";
import api from "../api/axios";

export default function Notification() {
  const [alerts, setAlerts] = useState([]);
  const [feedback, setFeedback] = useState("");
  const [msg, setMsg] = useState("");

  useEffect(() => {
    api.get("/notification/").then(res => setAlerts(res.data)).catch(console.error);
  }, []);

  const handleSubmit = async (e) => {
    e.preventDefault();
    try {
      const formData = new FormData();
      formData.append("feedback", feedback);
      const res = await api.post("/notification/feedback", formData);
      setMsg(res.data.message);
      setFeedback("");
    } catch (err) {
      setMsg("Failed to send feedback.");
      console.error(err);
    }
  };

  return (
    <div>
      <h2 className="page-title">Notifications & Support</h2>

      {/* Section 1: Alerts */}
      <section className="card" style={{ marginBottom: 16 }}>
        <div className="dash-sec-head">
          <h3>Recent Alerts</h3>
          <span className="muted">{alerts.length} total</span>
        </div>
        <div className="notif-list">
          {alerts.map((a, i) => (
            <div key={i} className="notif-item">
              <div className="notif-icon">⚠️</div>
              <div className="notif-body">
                <div className="notif-title">{a.title}</div>
                <div className="muted">{a.time}</div>
              </div>
            </div>
          ))}
        </div>
      </section>

      {/* Section 2: Deadlines */}
      <section className="card" style={{ marginBottom: 16 }}>
        <div className="dash-sec-head">
          <h3>Upcoming Deadlines</h3>
          <span className="muted">Academic reminders</span>
        </div>
        <ul className="notif-deadlines">
          <li>Assignment 5 due by April 10</li>
          <li>Project submission deadline on April 15</li>
          <li>Final exams schedule release on April 20</li>
        </ul>
      </section>

      {/* Section 3: Feedback */}
      <section className="card">
        <div className="dash-sec-head">
          <h3>Send Feedback</h3>
          <span className="muted">Tell us how we can improve</span>
        </div>
        <form onSubmit={handleSubmit} className="notif-form">
          <textarea
            placeholder="Share your thoughts..."
            value={feedback}
            onChange={(e) => setFeedback(e.target.value)}
            required
          />
          <button className="btn" type="submit">Submit</button>
        </form>
        {msg && <p style={{ marginTop: 10, color: "#444" }}>{msg}</p>}
      </section>

      {/* Footer links */}
      <div className="notif-footer">
        <a href="#" className="muted">FAQ</a>
        <a href="#" className="muted">Contact Support</a>
      </div>
    </div>
  );
}

