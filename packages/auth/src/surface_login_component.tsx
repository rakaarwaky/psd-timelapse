/**
 * Login package for the PSD Timelapse web UI.
 *
 * Surface: LoginSurface — username + password form that POSTs to
 * ``/api/auth/login`` and stores the bearer token in sessionStorage.
 * Passive surface: no network, no storage — the callback prop performs
 * the POST and token storage (AES406).
 */

import type { FormEvent } from "react";
import { useState } from "react";

export interface LoginCredentials {
  readonly username: string;
  readonly password: string;
}

export interface LoginSurfaceProps {
  /** Fires when the user submits valid (non-empty) credentials. */
  onLogin: (credentials: LoginCredentials) => Promise<void>;
  /** Currently displayed error message, if any. */
  error?: string | null;
  /** Whether a login request is in flight. */
  loading?: boolean;
  /** Fires when the user wants to dismiss the shown error. */
  onDismissError?: () => void;
  /** Focus the username field on mount (used when the form is a modal). */
  autoFocusUsername?: boolean;
}

/**
 * Passive login surface (role: component). Owns only local form state
 * (username/password fields). No network, no storage — the callback prop
 * performs the POST and token storage.
 */
export function LoginSurface({
  onLogin,
  error = null,
  loading = false,
  onDismissError,
  autoFocusUsername = false,
}: LoginSurfaceProps) {
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");

  const handleSubmit = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    if (!username.trim() || !password.trim()) return;
    await onLogin({ username: username.trim(), password });
  };

  const handleDismiss = () => {
    onDismissError?.();
  };

  return (
    <form
      className="pt-login-form"
      onSubmit={handleSubmit}
      aria-label="Log in"
      data-testid="login-form"
    >
      <div className="pt-login-card">
        <h2 className="pt-login-heading" data-testid="login-heading">
          Log in
        </h2>

        {error ? (
          <div
            className="pt-login-error"
            role="alert"
            data-testid="login-error"
          >
            <span
              className="material-symbols-outlined pt-login-error-icon"
              aria-hidden="true"
            >
              error
            </span>
            <span className="pt-login-error-text">{error}</span>
            <button
              type="button"
              className="pt-login-error-dismiss"
              onClick={handleDismiss}
              aria-label="Dismiss error"
            >
              ×
            </button>
          </div>
        ) : null}

        <div className="pt-login-field">
          <label htmlFor="pt-login-username">
            Username
          </label>
          <input
            id="pt-login-username"
            data-testid="login-username"
            type="text"
            autoCapitalize="none"
            autoComplete="username"
            required
            autoFocus={autoFocusUsername}
            value={username}
            onChange={(e) => setUsername(e.target.value)}
            disabled={loading}
          />
        </div>

        <div className="pt-login-field">
          <label htmlFor="pt-login-password">
            Password
          </label>
          <input
            id="pt-login-password"
            data-testid="login-password"
            type="password"
            autoComplete="current-password"
            required
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            disabled={loading}
          />
        </div>

        <button
          type="submit"
          className="pt-login-submit"
          data-testid="login-submit"
          disabled={loading || !username.trim() || !password.trim()}
        >
          {loading ? "Signing in…" : "Log in"}
        </button>
      </div>
    </form>
  );
}
