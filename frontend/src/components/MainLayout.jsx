import { NavLink, Outlet, useNavigate } from "react-router-dom";
import { useContext } from "react";
import { AuthContext } from "../context/AuthProvider";
import unswLogo from "../assets/unsw.png";

export default function MainLayout() {
  const navigate = useNavigate();
  const { logout } = useContext(AuthContext);

  const navs = [
    { to: "/dashboard",  label: "Dashboard" },
    { to: "/profile",    label: "Profile" },
    { to: "/course",     label: "Courses" },
    { to: "/payment",    label: "Payments" },
    { to: "/notification",label: "Notifications" },
    { to: "/credentials",label: "Credentials" },
  ];

  const handleLogout = () => {
    logout();
    navigate("/login", { replace: true });
  };

  return (
    <div className="layout">
      <aside className="sidebar">
        <button className="sb-logo" onClick={() => navigate("/dashboard")} aria-label="Go to dashboard">
          <img src={unswLogo} alt="UNSW" />
        </button>

        <nav className="nav">
          {navs.map((n) => (
            <NavLink key={n.to} to={n.to} className={({ isActive }) => (isActive ? "active" : "")}>
              {n.label}
            </NavLink>
          ))}
        </nav>

        <button className="sb-logout" onClick={handleLogout}>Logout</button>
        <div className="sb-bottom">
          <span>© 2025 UNSW</span>
          <span style={{ opacity: 0.7 }}>Student Portal</span>
        </div>
      </aside>

      <main className="content">
        <Outlet />
      </main>
    </div>
  );
}
