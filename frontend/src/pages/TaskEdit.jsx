import { useEffect, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import TaskForm from "../components/TaskForm";
import { api, ApiError } from "../api";
import { useAuth } from "../auth";
import { fromDateTimeLocal, toDateTimeLocal } from "../format";

export default function TaskEdit() {
  const { taskId } = useParams();
  const { token } = useAuth();
  const navigate = useNavigate();
  const [task, setTask] = useState(null);
  const [error, setError] = useState("");
  const [loadError, setLoadError] = useState("");
  const [loading, setLoading] = useState(true);
  const [pending, setPending] = useState(false);

  useEffect(() => {
    let cancelled = false;
    async function load() {
      setLoading(true);
      setLoadError("");
      try {
        const result = await api(`/api/v1/tasks/${taskId}`, { token });
        if (!cancelled) {
          setTask(result);
        }
      } catch (err) {
        if (!cancelled) {
          setLoadError(err instanceof ApiError ? err.message : "Could not load this task");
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

  async function onSubmit(values) {
    setError("");
    setPending(true);
    try {
      await api(`/api/v1/tasks/${taskId}`, {
        method: "PATCH",
        token,
        body: {
          title: values.title,
          description: values.description || null,
          status: values.status,
          priority: values.priority,
          due_date: fromDateTimeLocal(values.dueDate),
        },
      });
      navigate("/tasks");
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not update the task");
    } finally {
      setPending(false);
    }
  }

  if (loading) {
    return <p className="page-status">Loading task…</p>;
  }
  if (loadError) {
    return <p className="banner error" role="alert">{loadError}</p>;
  }

  return (
    <section className="narrow">
      <p className="eyebrow">Edit</p>
      <h1>Update task</h1>
      <TaskForm
        initial={task}
        submitLabel="Save changes"
        pending={pending}
        error={error}
        onSubmit={onSubmit}
      />
      <div className="form-links">
        {task.status !== "completed" ? <Link to={`/tasks/${task.id}/complete`}>Mark complete</Link> : null}
        <Link className="danger-link" to={`/tasks/${task.id}/delete`}>Delete task</Link>
      </div>
    </section>
  );
}
