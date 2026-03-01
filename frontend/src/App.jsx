import { Routes, Route, Navigate } from "react-router-dom";

import MainLayout from "./components/MainLayout";
import ProtectedRoute from "./components/ProtectedRoute";

import Login from "./pages/Login";
import Register from "./pages/Register";
import Dashboard from "./pages/Dashboard";
import Profile from "./pages/Profile";
import Course from "./pages/Course";
import Payment from "./pages/Payment";
import Notification from "./pages/Notification";
import Credentials from "./pages/Credentials";

export default function App() {
  return (
    <Routes>
      {/* public pages */}
      <Route path="/login" element={<Login />} />
      <Route path="/register" element={<Register />} />

      {/* protected area with sidebar layout */}
      <Route
        path="/"
        element={
          <ProtectedRoute>
            <MainLayout />
          </ProtectedRoute>
        }
      >
        {/* index => /  重定向到 /dashboard，保证主页就是仪表盘 */}
        <Route index element={<Navigate to="dashboard" replace />} />

        {/* 重要：显式添加 /dashboard 路由 */}
        <Route path="dashboard" element={<Dashboard />} />
        <Route path="profile" element={<Profile />} />
        <Route path="course" element={<Course />} />
        <Route path="payment" element={<Payment />} />
        <Route path="notification" element={<Notification />} />
        <Route path="credentials" element={<Credentials />} />
      </Route>

      {/* 兜底：任何未知路径都回到 /dashboard */}
      <Route path="*" element={<Navigate to="/dashboard" replace />} />
    </Routes>
  );
}





