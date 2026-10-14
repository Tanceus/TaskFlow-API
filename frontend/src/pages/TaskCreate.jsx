import { useState } from "react";
import { useNavigate } from "react-router-dom";
import TaskForm from "../components/TaskForm";
import { api, ApiError } from "../api";
import { useAuth } from "../auth";
import { fromDateTimeLocal } from "../format";

export default function TaskCreate() {
  const { token } = useAuth();
  const navigate = useNavigate();
  const [error, setError] = useState("");
  const [pending, setPending] = useState(false);

  async function onSubmit(values) {
    setError("");
    setPending(true);
    try {
      await api("/api/v1/tasks", {
        method: "POST",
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
      setError(err instanceof ApiError ? err.message : "Could not create the task");
    } finally {
      setPending(false);
    }
  }

  return (
    <section className="narrow">
      <p className="eyebrow">Create</p>
      <h1>New task</h1>
      <TaskForm submitLabel="Create task" pending={pending} error={error} onSubmit={onSubmit} />
    </section>
  );
}
