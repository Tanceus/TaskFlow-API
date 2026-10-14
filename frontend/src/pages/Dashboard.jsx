import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { api, ApiError } from "../api";
import { useAuth } from "../auth";
import { formatWhen, statusLabel } from "../format";

export default function Dashboard() {
  const { token } = useAuth();
  const [stats, setStats] = useState(null);
  const [recent, setRecent] = useState([]);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    let cancelled = false;
    async function load() {
      setLoading(true);
      setError("");
      try {
        const [all, pending, completed, latest] = await Promise.all([
          api("/api/v1/tasks?page=1&page_size=1", { token }),
          api("/api/v1/tasks?status=pending&page=1&page_size=1", { token }),
          api("/api/v1/tasks?status=completed&page=1&page_size=1", { token }),
          api("/api/v1/tasks?page=1&page_size=5&sort_by=created_at&order=desc", { token }),
        ]);
        if (!cancelled) {
          setStats({ total: all.total, pending: pending.total, completed: completed.total });
          setRecent(latest.items);
        }
      } catch (err) {
        if (!cancelled) {
          setError(err instanceof ApiError ? err.message : "Could not load the dashboard");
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
  }, [token]);

  return (
    <section>
      <header className="page-head">
        <div>
          <p className="eyebrow">Overview</p>
          <h1>Dashboard</h1>
        </div>
        <Link className="button" to="/tasks/new">New task</Link>
      </header>
      {loading ? <p className="page-status">Loading tasks…</p> : null}
      {error ? <p className="banner error" role="alert">{error}</p> : null}
      {stats ? (
        <div className="stats">
          <article className="stat"><span>Total</span><strong>{stats.total}</strong></article>
          <article className="stat"><span>Pending</span><strong>{stats.pending}</strong></article>
          <article className="stat"><span>Completed</span><strong>{stats.completed}</strong></article>
        </div>
      ) : null}
      <h2>Recent tasks</h2>
      {!loading && !error && recent.length === 0 ? (
        <div className="empty">
          <p>No tasks yet.</p>
          <Link to="/tasks/new">Create your first task</Link>
        </div>
      ) : null}
      <ul className="task-list">
        {recent.map((task) => (
          <li key={task.id} className="task-row">
            <div>
              <Link className="task-title" to={`/tasks/${task.id}/edit`}>{task.title}</Link>
              <p className="meta">{statusLabel(task.status)} · {task.priority} · {formatWhen(task.created_at)}</p>
            </div>
            <Link className="text-link" to={`/tasks/${task.id}/edit`}>Open</Link>
          </li>
        ))}
      </ul>
    </section>
  );
}
