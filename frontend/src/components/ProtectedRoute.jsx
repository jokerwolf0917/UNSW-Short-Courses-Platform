import { useContext } from "react";
import { Navigate, useLocation } from "react-router-dom";
import { AuthContext } from "../context/AuthProvider";

export default function ProtectedRoute({ children }) {
  const { status, user } = useContext(AuthContext);
  const location = useLocation();
  if (status !== "authed" || !(user && (user.id || user.username))) {
    return <Navigate to="/login" replace state={{ from: location }} />;
  }
  return children;
}
