// Routes. Everything except /login and /signup needs a logged-in student.

import { Navigate, Outlet, Route, Routes, useLocation } from "react-router-dom";
import { useAuth } from "./auth";
import Layout from "./components/Layout";
import AdminTutorLog from "./pages/AdminTutorLog";
import Dashboard from "./pages/Dashboard";
import Expenses from "./pages/Expenses";
import Learn from "./pages/Learn";
import LessonPage from "./pages/LessonPage";
import LevelQuiz from "./pages/LevelQuiz";
import Login from "./pages/Login";
import NotFound from "./pages/NotFound";
import Placement from "./pages/Placement";
import Signup from "./pages/Signup";
import TutorPage from "./pages/TutorPage";

/** Sends visitors who are not logged in to /login, remembering where they wanted to go. */
function RequireAuth() {
  const { user, loading } = useAuth();
  const location = useLocation();
  if (loading) return <p className="page-loading">Loading…</p>;
  if (!user) return <Navigate to="/login" replace state={{ from: location.pathname }} />;
  return <Outlet />;
}

/** The browser only hides the admin page. The API is what actually refuses non-admins. */
function RequireAdmin() {
  const { user } = useAuth();
  return user?.is_admin ? <Outlet /> : <Navigate to="/" replace />;
}

export default function App() {
  return (
    <Routes>
      <Route element={<Layout />}>
        <Route path="/login" element={<Login />} />
        <Route path="/signup" element={<Signup />} />

        <Route element={<RequireAuth />}>
          <Route path="/" element={<Dashboard />} />
          <Route path="/placement" element={<Placement />} />
          <Route path="/learn" element={<Learn />} />
          <Route path="/lessons/:slug" element={<LessonPage />} />
          <Route path="/quiz/level/:level" element={<LevelQuiz />} />
          <Route path="/tutor" element={<TutorPage />} />
          <Route path="/expenses" element={<Expenses />} />
          <Route element={<RequireAdmin />}>
            <Route path="/admin/tutor-log" element={<AdminTutorLog />} />
          </Route>
          <Route path="*" element={<NotFound />} />
        </Route>
      </Route>
    </Routes>
  );
}
