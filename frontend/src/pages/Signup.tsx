import { FormEvent, useState } from "react";
import { Link, Navigate, useNavigate } from "react-router-dom";
import { ApiError } from "../api";
import { useAuth } from "../auth";
import AuthIntro from "../components/AuthIntro";
import { useTitle } from "../hooks";

export default function Signup() {
  useTitle("Sign up");
  const { user, signup } = useAuth();
  const navigate = useNavigate();
  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  // `busy` keeps this page mounted while we navigate to the placement quiz.
  if (user && !busy) return <Navigate to="/" replace />;

  const handleSubmit = async (event: FormEvent) => {
    event.preventDefault();
    setError("");
    if (password.length < 8) {
      setError("Use a password with at least 8 characters.");
      return;
    }
    setBusy(true);
    try {
      await signup(name, email, password);
      navigate("/placement", { replace: true }); // new students start with the placement quiz
    } catch (caught) {
      setError(caught instanceof ApiError ? caught.message : "Could not create the account. Try again.");
      setBusy(false);
    }
  };

  return (
    <div className="auth">
      <AuthIntro
        heading="Start with eight questions."
        text="Sign up, take the two-minute placement quiz, and begin at the lesson that fits what you already know."
      />

      <form className="panel auth-card" onSubmit={handleSubmit}>
        <h2>Create your account</h2>
        <label className="field">
          <span>Name</span>
          <input type="text" value={name} onChange={(e) => setName(e.target.value)} autoComplete="name" maxLength={100} required />
        </label>
        <label className="field">
          <span>Email</span>
          <input type="email" value={email} onChange={(e) => setEmail(e.target.value)} autoComplete="email" required />
        </label>
        <label className="field">
          <span>Password</span>
          <input
            type="password"
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            autoComplete="new-password"
            minLength={8}
            maxLength={72}
            required
          />
          <small>At least 8 characters.</small>
        </label>
        {error && <p className="form-error" role="alert">{error}</p>}
        <button type="submit" className="btn btn-primary btn-block" disabled={busy}>
          {busy ? "Creating account…" : "Sign up"}
        </button>
        <p className="auth-switch">
          Already have an account? <Link to="/login">Log in</Link>
        </p>
      </form>
    </div>
  );
}
