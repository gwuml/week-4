import { useState } from "react";
import type { FormEvent } from "react";
import { Gauge, LogIn, ShieldAlert } from "lucide-react";
import { login, type Principal } from "./api/client";

export function LoginScreen({ onAuthenticated }: { onAuthenticated: (principal: Principal) => void }) {
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  async function handleSubmit(event: FormEvent) {
    event.preventDefault();
    setBusy(true);
    setError(null);
    try {
      const principal = await login(username.trim(), password);
      onAuthenticated(principal);
    } catch {
      setError("Invalid username or password. Use your assigned range credentials.");
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="login-shell" data-testid="login-shell">
      <form className="login-card" onSubmit={handleSubmit}>
        <div className="login-brand">
          <Gauge size={28} />
          <div>
            <strong>APEX Range</strong>
            <span>Attack path and exposure management</span>
          </div>
        </div>
        <h1>Sign in</h1>
        <p className="login-help">
          Authenticate with your team, instructor, or admin account. Access is role and team scoped.
        </p>
        <label>
          Username
          <input
            name="username"
            autoComplete="username"
            value={username}
            onChange={(event) => setUsername(event.target.value)}
            required
          />
        </label>
        <label>
          Password
          <input
            name="password"
            type="password"
            autoComplete="current-password"
            value={password}
            onChange={(event) => setPassword(event.target.value)}
            required
          />
        </label>
        {error && (
          <div className="login-error" role="alert">
            <ShieldAlert size={16} /> {error}
          </div>
        )}
        <button className="primary-action" type="submit" disabled={busy}>
          <LogIn size={18} /> {busy ? "Signing in" : "Sign in"}
        </button>
      </form>
    </div>
  );
}
