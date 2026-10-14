import { Navigate, Route, Routes } from "react-router-dom";
import { useAuth } from "./auth";
import Layout from "./components/Layout";
import Login from "./pages/Login";
import Register from "./pages/Register";
import Dashboard from "./pages/Dashboard";
import TaskList from "./pages/TaskList";
import TaskCreate from "./pages/TaskCreate";
import TaskEdit from "./pages/TaskEdit";
import TaskComplete from "./pages/TaskComplete";
import TaskDelete from "./pages/TaskDelete";

function Protected({ children }) {
  const { token, ready } = useAuth();
  if (!ready) {
    return <p className="page-status">Loading your session…</p>;
  }
  if (!token) {
    return <Navigate to="/login" replace />;
  }
  return children;
}

function Guest({ children }) {
  const { token, ready } = useAuth();
  if (!ready) {
    return <p className="page-status">Loading…</p>;
  }
  if (token) {
    return <Navigate to="/" replace />;
  }
  return children;
}

export default function App() {
  return (
    <Routes>
      <Route path="/login" element={<Guest><Login /></Guest>} />
      <Route path="/register" element={<Guest><Register /></Guest>} />
      <Route
        element={
          <Protected>
            <Layout />
          </Protected>
        }
      >
        <Route index element={<Dashboard />} />
        <Route path="tasks" element={<TaskList />} />
        <Route path="tasks/new" element={<TaskCreate />} />
        <Route path="tasks/:taskId/edit" element={<TaskEdit />} />
        <Route path="tasks/:taskId/complete" element={<TaskComplete />} />
        <Route path="tasks/:taskId/delete" element={<TaskDelete />} />
      </Route>
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  );
}
