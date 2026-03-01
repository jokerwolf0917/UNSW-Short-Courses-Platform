import { useState, useContext } from "react";
import { useNavigate, Link } from "react-router-dom";
import { AuthContext } from "../context/AuthProvider";
import { login } from "../api/user";
import unswLogo from "../assets/unsw.png";
import "../styles/unsw-brand.css";

export default function Login() {
  const [username, setUsername] = useState(""); // 建议填写 zID 或注册用的 username
  const [password, setPassword] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState("");
  const { setToken } = useContext(AuthContext);
  const navigate = useNavigate();

  const onSubmit = async (e) => {
    e.preventDefault();
    setError("");
    if (!username || !password) {
      setError("Please enter username and password.");
      return;
    }
    setSubmitting(true);
    try {
      const { access_token } = await login(username.trim(), password);
      setToken(access_token);
      navigate("/dashboard");
    } catch (err) {
      setError(err.message || "Invalid username or password.");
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
            <h1 className="brand-title">Login</h1>
            <div className="small-muted">UNSW Short Courses student portal</div>
          </div>
        </div>

        <label htmlFor="username">Username</label>
        <input
          id="username"
          placeholder="zID or username"
          autoComplete="username"
          value={username}
          onChange={(e) => setUsername(e.target.value)}
          required
        />

        <label htmlFor="password">Password</label>
        <input
          id="password"
          type="password"
          placeholder="Your password"
          autoComplete="current-password"
          value={password}
          onChange={(e) => setPassword(e.target.value)}
          required
        />

        {error && <div className="form-error" role="alert">{error}</div>}

        <button type="submit" className="btn-black" disabled={submitting}>
          {submitting ? "Signing in..." : "Login"}
        </button>

        <div className="form-footer">
          <span>Don’t have an account?</span>
          <Link to="/register">Create one</Link>
        </div>
      </form>
    </div>
  );
}
