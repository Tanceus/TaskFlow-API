import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { ApiError } from "../api";
import { useAuth } from "../auth";

export default function Register() {
  const { register } = useAuth();
  const navigate = useNavigate();
  const [fullName, setFullName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [pending, setPending] = useState(false);

  async function onSubmit(event) {
    event.preventDefault();
    setError("");
    setPending(true);
    try {
      await register(fullName, email, password);
      navigate("/");
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Registration failed");
    } finally {
      setPending(false);
    }
  }

  return (
    <section className="auth-screen">
      <form className="card auth-card" onSubmit={onSubmit}>
        <p className="eyebrow">TaskFlow</p>
        <h1>Create an account</h1>
        <p className="lede">Use 8–72 characters with a letter and a number.</p>
        {error ? <p className="banner error" role="alert">{error}</p> : null}
        <label>
          Full name
          <input value={fullName} onChange={(event) => setFullName(event.target.value)} required autoComplete="name" />
        </label>
        <label>
          Email
          <input type="email" value={email} onChange={(event) => setEmail(event.target.value)} required autoComplete="email" />
        </label>
        <label>
          Password
          <input type="password" value={password} onChange={(event) => setPassword(event.target.value)} required minLength={8} autoComplete="new-password" />
        </label>
        <button className="button" type="submit" disabled={pending}>{pending ? "Creating account…" : "Create account"}</button>
        <p className="form-note">Already registered? <Link to="/login">Sign in</Link></p>
      </form>
    </section>
  );
}
