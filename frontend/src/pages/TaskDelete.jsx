import { useEffect, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { api, ApiError } from "../api";
import { useAuth } from "../auth";

export default function TaskDelete() {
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
      await api(`/api/v1/tasks/${taskId}`, { method: "DELETE", token });
      navigate("/tasks");
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not delete the task");
      setPending(false);
    }
  }

  return (
    <section className="narrow">
      <p className="eyebrow">Delete</p>
      <h1>Delete this task?</h1>
      {loading ? <p className="page-status">Loading task…</p> : null}
      {error ? <p className="banner error" role="alert">{error}</p> : null}
      {task ? (
        <div className="card confirm-card">
          <h2>{task.title}</h2>
          <p>This removes the task from your list. It cannot be undone.</p>
          <div className="form-actions">
            <button className="button danger" type="button" onClick={confirm} disabled={pending}>
              {pending ? "Deleting…" : "Delete task"}
            </button>
            <Link className="button ghost" to="/tasks">Cancel</Link>
          </div>
        </div>
      ) : null}
    </section>
  );
}
