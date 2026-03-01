import { Link } from "react-router-dom";

export default function Navbar() {
  const links = [
    { path: "/", label: "Dashboard" },
    { path: "/notification", label: "Notification" },
    { path: "/profile", label: "Profile" },
    { path: "/recommendation", label: "Recommendation" },
    { path: "/certification", label: "Certification" },
    { path: "/payment", label: "Payment" },
  ];

  const style = {
    display: "flex",
    gap: "20px",
    padding: "10px",
    background: "#f0f0f0",
    borderBottom: "1px solid #ccc",
  };

  return (
    <nav style={style}>
      {links.map((l) => (
        <Link key={l.path} to={l.path} style={{ textDecoration: "none", color: "black" }}>
          {l.label}
        </Link>
      ))}
    </nav>
  );
}
