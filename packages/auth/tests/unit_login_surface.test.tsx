/**
 * Unit tests for LoginSurface — a passive surface that renders a username +
 * password form and invokes the onLogin callback on submit.
 */

import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

import { LoginSurface } from "../src/surface_login_component";

function renderLogin(
  props: {
    onLogin?: () => Promise<void>;
    error?: string | null;
    loading?: boolean;
    onDismissError?: () => void;
  } = {},
) {
  const onLogin = props.onLogin ?? vi.fn();
  return {
    ...render(
      <LoginSurface
        onLogin={onLogin}
        error={props.error ?? null}
        loading={props.loading ?? false}
        onDismissError={props.onDismissError}
      />,
    ),
    onLogin,
  };
}

describe("LoginSurface", () => {
  it("renders username and password fields plus a submit button", () => {
    renderLogin();

    expect(
      screen.getByRole("heading", { name: /log in/i }),
    ).toBeInTheDocument();
    expect(screen.getByLabelText(/username/i)).toBeInTheDocument();
    expect(screen.getByLabelText(/password/i)).toBeInTheDocument();
    expect(screen.getByRole("button", { name: /log in/i })).toBeInTheDocument();
  });

  it("disables submit until both fields are non-empty", () => {
    const { onLogin } = renderLogin();

    const submit = screen.getByRole("button", { name: /log in/i });
    expect(submit).toBeDisabled();
    expect(onLogin).not.toHaveBeenCalled();

    fireEvent.change(screen.getByLabelText(/username/i), {
      target: { value: "admin" },
    });
    expect(submit).toBeDisabled();

    fireEvent.change(screen.getByLabelText(/password/i), {
      target: { value: "s3cret" },
    });
    expect(submit).not.toBeDisabled();
  });

  it("calls onLogin with trimmed username and password on submit", async () => {
    const { onLogin } = renderLogin();

    fireEvent.change(screen.getByLabelText(/username/i), {
      target: { value: "  admin  " },
    });
    fireEvent.change(screen.getByLabelText(/password/i), {
      target: { value: "s3cret" },
    });
    fireEvent.submit(screen.getByTestId("login-form"));

    await waitFor(() => expect(onLogin).toHaveBeenCalledOnce());
    expect(onLogin).toHaveBeenCalledWith({
      username: "admin",
      password: "s3cret",
    });
  });

  it("shows the error banner and lets the user dismiss it", () => {
    const onDismissError = vi.fn();
    renderLogin({ error: "Invalid username or password", onDismissError });

    expect(screen.getByRole("alert")).toHaveTextContent(
      /invalid username or password/i,
    );
    fireEvent.click(screen.getByRole("button", { name: /dismiss error/i }));
    expect(onDismissError).toHaveBeenCalledOnce();
  });

  it("disables fields while loading", () => {
    renderLogin({ loading: true });

    expect(screen.getByLabelText(/username/i)).toBeDisabled();
    expect(screen.getByLabelText(/password/i)).toBeDisabled();
    expect(screen.getByRole("button", { name: /signing in/i })).toBeDisabled();
  });
});
