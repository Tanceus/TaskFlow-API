import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { api, ApiError } from "../api";
import { useAuth } from "../auth";
import { formatWhen, statusLabel } from "../format";

export default function TaskList() {
  const { token } = useAuth();
  const [status, setStatus] = useState("");
  const [sortBy, setSortBy] = useState("created_at");
  const [order, setOrder] = useState("desc");
  const [page, setPage] = useState(1);
  const [data, setData] = useState(null);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    let cancelled = false;
    async function load() {
      setLoading(true);
      setError("");
      const params = new URLSearchParams({
        page: String(page),
        page_size: "8",
        sort_by: sortBy,
        order,
      });
      if (status) {
        params.set("status", status);
      }
      try {
        const result = await api(`/api/v1/tasks?${params.toString()}`, { token });
        if (!cancelled) {
          setData(result);
        }
      } catch (err) {
        if (!cancelled) {
          setError(err instanceof ApiError ? err.message : "Could not load tasks");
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
  }, [token, status, sortBy, order, page]);

  return (
    <section>
      <header className="page-head">
        <div>
          <p className="eyebrow">Work</p>
          <h1>Tasks</h1>
        </div>
        <Link className="button" to="/tasks/new">New task</Link>
      </header>
      <div className="filters">
        <label>
          Status
          <select value={status} onChange={(event) => { setPage(1); setStatus(event.target.value); }}>
            <option value="">All</option>
            <option value="pending">Pending</option>
            <option value="in_progress">In progress</option>
            <option value="completed">Completed</option>
          </select>
        </label>
        <label>
          Sort
          <select value={sortBy} onChange={(event) => setSortBy(event.target.value)}>
            <option value="created_at">Created</option>
            <option value="updated_at">Updated</option>
            <option value="title">Title</option>
            <option value="due_date">Due date</option>
            <option value="priority">Priority</option>
          </select>
        </label>
        <label>
          Order
          <select value={order} onChange={(event) => setOrder(event.target.value)}>
            <option value="desc">Descending</option>
            <option value="asc">Ascending</option>
          </select>
        </label>
      </div>
      {loading ? <p className="page-status">Loading tasks…</p> : null}
      {error ? <p className="banner error" role="alert">{error}</p> : null}
      {!loading && !error && data?.items.length === 0 ? (
        <div className="empty">
          <p>Nothing matches this view.</p>
          <Link to="/tasks/new">Create a task</Link>
        </div>
      ) : null}
      <ul className="task-list">
        {(data?.items || []).map((task) => (
          <li key={task.id} className="task-row">
            <div>
              <p className="task-title">{task.title}</p>
              <p className="meta">
                {statusLabel(task.status)} · {task.priority}
                {task.due_date ? ` · Due ${formatWhen(task.due_date)}` : ""}
              </p>
            </div>
            <div className="row-actions">
              {task.status !== "completed" ? <Link to={`/tasks/${task.id}/complete`}>Complete</Link> : null}
              <Link to={`/tasks/${task.id}/edit`}>Edit</Link>
              <Link className="danger-link" to={`/tasks/${task.id}/delete`}>Delete</Link>
            </div>
          </li>
        ))}
      </ul>
      {data && data.pages > 1 ? (
        <div className="pager">
          <button type="button" className="button ghost" disabled={page <= 1} onClick={() => setPage((current) => current - 1)}>Previous</button>
          <span>Page {data.page} of {data.pages}</span>
          <button type="button" className="button ghost" disabled={page >= data.pages} onClick={() => setPage((current) => current + 1)}>Next</button>
        </div>
      ) : null}
    </section>
  );
}
