import { useState } from "react";
import { useNavigate, Link } from "react-router-dom";
import { register as apiRegister } from "../api/user";
import unswLogo from "../assets/unsw.png";
import "../styles/unsw-brand.css";

export default function Register() {
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [email, setEmail] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState("");
  const navigate = useNavigate();

  const validate = () => {
    if (!username || username.trim().length < 3) return "Username must be at least 3 characters.";
    if (!password || password.length < 6) return "Password must be at least 6 characters.";
    if (email && !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email.trim())) return "Invalid email format.";
    return "";
  };

  const onSubmit = async (e) => {
    e.preventDefault();
    setError("");
    const v = validate();
    if (v) { setError(v); return; }
    setSubmitting(true);
    try {
      await apiRegister(username.trim(), password, email.trim());
      navigate("/login");
    } catch (err) {
      setError(err.message || "Registration failed.");
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="auth-shell">
      <form className="auth-card" onSubmit={onSubmit}>
        <div className="brand-head">
          <img src={unswLogo} alt="UNSW" />
          <div>
            <h1 className="brand-title">Create account</h1>
            <div className="small-muted">UNSW Short Courses student portal</div>
          </div>
        </div>

        <label htmlFor="username">Username</label>
        <input id="username" placeholder="3+ characters" value={username} onChange={(e)=>setUsername(e.target.value)} autoComplete="username" required />

        <label htmlFor="password">Password</label>
        <input id="password" type="password" placeholder="6+ characters" value={password} onChange={(e)=>setPassword(e.target.value)} autoComplete="new-password" required />

        <label htmlFor="email">Email (optional)</label>
        <input id="email" type="email" placeholder="name@example.com" value={email} onChange={(e)=>setEmail(e.target.value)} autoComplete="email" />

        {error && <div className="form-error" role="alert">{error}</div>}

        <button type="submit" className="btn-black" disabled={submitting}>
          {submitting ? "Creating..." : "Create account"}
        </button>

        <div className="form-footer">
          <span>Already have an account?</span>
          <Link to="/login">Sign in</Link>
        </div>
      </form>
    </div>
  );
}
