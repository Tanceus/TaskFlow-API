import { useEffect, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { api, ApiError } from "../api";
import { useAuth } from "../auth";

export default function TaskComplete() {
  const { taskId } = useParams();
  const { token } = useAuth();
  const navigate = useNavigate();
  const [task, setTask] = useState(null);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);
  const [pending, setPending] = useState(false);

  useEffect(() => {
    let cancelled = false;
    async function load() {
      try {
        const result = await api(`/api/v1/tasks/${taskId}`, { token });
        if (!cancelled) {
          setTask(result);
        }
      } catch (err) {
        if (!cancelled) {
          setError(err instanceof ApiError ? err.message : "Could not load this task");
        }
      } finally {
        if (!cancelled) {
          setLoading(false);
        }
      }
    }
    load();
    return () => {
      cancelled = true;
    };
  }, [taskId, token]);

  async function confirm() {
    setPending(true);
    setError("");
    try {
      await api(`/api/v1/tasks/${taskId}/complete`, { method: "POST", token });
      navigate("/tasks");
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not complete the task");
      setPending(false);
    }
  }

  return (
    <section className="narrow">
      <p className="eyebrow">Complete</p>
      <h1>Mark this task complete?</h1>
      {loading ? <p className="page-status">Loading task…</p> : null}
      {error ? <p className="banner error" role="alert">{error}</p> : null}
      {task ? (
        <div className="card confirm-card">
          <h2>{task.title}</h2>
          <p>{task.description || "No description."}</p>
          {task.status === "completed" ? <p className="meta">This task is already completed.</p> : null}
          <div className="form-actions">
            <button className="button" type="button" onClick={confirm} disabled={pending}>
              {pending ? "Completing…" : "Complete task"}
            </button>
            <Link className="button ghost" to="/tasks">Keep it open</Link>
          </div>
        </div>
      ) : null}
    </section>
  );
}
