import { useState } from "react";
import { Link } from "react-router-dom";
import { toDateTimeLocal } from "../format";

const EMPTY = {
  title: "",
  description: "",
  status: "pending",
  priority: "medium",
  dueDate: "",
};

export default function TaskForm({ initial, submitLabel, pending, error, onSubmit }) {
  const [values, setValues] = useState(() =>
    initial
      ? {
          title: initial.title,
          description: initial.description || "",
          status: initial.status,
          priority: initial.priority,
          dueDate: toDateTimeLocal(initial.due_date),
        }
      : EMPTY,
  );

  function update(field, value) {
    setValues((current) => ({ ...current, [field]: value }));
  }

  return (
    <form
      className="card form-card"
      onSubmit={(event) => {
        event.preventDefault();
        onSubmit(values);
      }}
    >
      {error ? <p className="banner error" role="alert">{error}</p> : null}
      <label>
        Title
        <input value={values.title} onChange={(event) => update("title", event.target.value)} required maxLength={200} />
      </label>
      <label>
        Description
        <textarea value={values.description} onChange={(event) => update("description", event.target.value)} maxLength={2000} rows={4} />
      </label>
      <div className="split">
        <label>
          Status
          <select value={values.status} onChange={(event) => update("status", event.target.value)}>
            <option value="pending">Pending</option>
            <option value="in_progress">In progress</option>
            <option value="completed">Completed</option>
          </select>
        </label>
        <label>
          Priority
          <select value={values.priority} onChange={(event) => update("priority", event.target.value)}>
            <option value="low">Low</option>
            <option value="medium">Medium</option>
            <option value="high">High</option>
          </select>
        </label>
      </div>
      <label>
        Due date
        <input type="datetime-local" value={values.dueDate} onChange={(event) => update("dueDate", event.target.value)} />
      </label>
      <div className="form-actions">
        <button className="button" type="submit" disabled={pending}>{pending ? "Saving…" : submitLabel}</button>
        <Link className="button ghost" to="/tasks">Cancel</Link>
      </div>
    </form>
  );
}
