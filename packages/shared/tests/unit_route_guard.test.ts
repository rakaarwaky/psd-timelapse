/**
 * Unit tests for the root resolveRootComponent route guard.
 *
 * Asserts that Queue/Studio/Gallery redirect to Home when no session token
 * is stored, while Home stays open to all. Also asserts the login helper
 * POSTs credentials and stores the returned bearer token in sessionStorage.
 */

import { afterEach, describe, expect, it, vi } from "vitest";
import { createElement } from "react";
import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";

import {
  clearSessionToken,
  getSessionToken,
  hasSessionToken,
  setSessionToken,
} from "../src/common/utility_auth_session";
import { resolveRootComponent } from "../../root_web_main_entry";

// Route guard requires a real window.location.hash. jsdom gives us both.
function setHash(hash: string): void {
  // resolveRootComponent strips the leading "#" and prepends "/", so set the
  // fragment without a leading slash (e.g. "#queue" -> rawHash "queue" -> "/queue").
  window.location.hash = `#${hash.replace(/^\//, "")}`;
}

describe("route guard in resolveRootComponent", () => {
  const clearToken = () => {
    clearSessionToken();
  };

  afterEach(() => {
    clearToken();
  });

  it("renders HomeRoot for /queue when no session token", () => {
    clearSessionToken();
    setHash("queue");
    const Component = resolveRootComponent();
    expect(Component.name).toBe("HomeRoot");
  });

  it("renders HomeRoot for /gallery when no session token", () => {
    clearToken();
    setHash("gallery");
    const Component = resolveRootComponent();
    expect(Component.name).toBe("HomeRoot");
  });

  it("renders HomeRoot for /studio when no session token", () => {
    clearSessionToken();
    setHash("studio");
    const Component = resolveRootComponent();
    expect(Component.name).toBe("HomeRoot");
  });

  it("renders HomeRoot for the home path regardless of token", () => {
    clearSessionToken();
    setHash("");
    expect(resolveRootComponent().name).toBe("HomeRoot");

    // Home stays open even when a token exists.
    setSessionToken("tok");
    expect(resolveRootComponent().name).toBe("HomeRoot");
  });

  it("renders QueueRoot for /queue when a session token exists", () => {
    setSessionToken("tok");
    setHash("queue");
    expect(resolveRootComponent().name).toBe("QueueRoot");
  });

  it("renders GalleryRoot for /gallery when a session token exists", () => {
    setSessionToken("tok");
    setHash("gallery");
    expect(resolveRootComponent().name).toBe("GalleryRoot");
  });

  it("renders StudioRoot for /studio when a session token exists", () => {
    setSessionToken("tok");
    setHash("studio");
    expect(resolveRootComponent().name).toBe("StudioRoot");
  });
});

describe("session token utility", () => {
  afterEach(() => {
    clearSessionToken();
  });

  it("starts empty and reports hasSessionToken=false", () => {
    expect(getSessionToken()).toBeNull();
    expect(hasSessionToken()).toBe(false);
  });

  it("stores and reports hasSessionToken=true", () => {
    setSessionToken("abc");
    expect(getSessionToken()).toBe("abc");
    expect(hasSessionToken()).toBe(true);
  });
});

describe("login helper", () => {
  afterEach(() => {
    clearSessionToken();
    vi.restoreAllMocks();
  });

  it("POSTs credentials and stores the returned token", async () => {
    const fetchMock = vi.fn().mockResolvedValue({
      ok: true,
      json: async () => ({ token: "new-token", token_type: "bearer" }),
    });
    globalThis.fetch = fetchMock as unknown as typeof fetch;

    const { login } = await import("../../root_web_container_entry");
    await login("admin", "s3cret");

    expect(fetchMock).toHaveBeenCalledWith(
      "/api/auth/login",
      expect.objectContaining({
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ username: "admin", password: "s3cret" }),
      }),
    );
    expect(getSessionToken()).toBe("new-token");
  });

  it("throws on non-2xx and leaves the token unset", async () => {
    const fetchMock = vi.fn().mockResolvedValue({
      ok: false,
      json: async () => ({
        error: {
          code: "REQUEST_INVALID",
          message: "Invalid username or password",
        },
      }),
    });
    globalThis.fetch = fetchMock as unknown as typeof fetch;

    const { login } = await import("../../root_web_container_entry");
    await expect(login("admin", "wrong")).rejects.toThrow(
      /invalid username or password/i,
    );
    expect(getSessionToken()).toBeNull();
  });
});

describe("route guard login prompt (redirect to Home opens LoginSurface)", () => {
  afterEach(() => {
    clearSessionToken();
    window.location.hash = "";
  });

  it("opens the login prompt and resets the hash when a gated route is requested logged out", async () => {
    clearSessionToken();
    setHash("studio");

    const Component = resolveRootComponent();
    expect(Component.name).toBe("HomeRoot");
    expect(window.location.hash).toBe("");

    render(createElement(Component));
    expect(await screen.findByTestId("login-form")).toBeInTheDocument();
  });

  it("returns the user to the originally requested route after a successful login", async () => {
    const fetchMock = vi.fn().mockResolvedValue({
      ok: true,
      json: async () => ({ token: "new-token", token_type: "bearer" }),
    });
    globalThis.fetch = fetchMock as unknown as typeof fetch;
    clearSessionToken();
    setHash("queue");

    render(createElement(resolveRootComponent()));
    expect(window.location.hash).toBe("");

    await userEvent.type(screen.getByTestId("login-username"), "admin");
    await userEvent.type(screen.getByTestId("login-password"), "s3cret");
    await userEvent.click(screen.getByTestId("login-submit"));

    await waitFor(() => {
      expect(getSessionToken()).toBe("new-token");
      expect(window.location.hash).toBe("#queue");
    });
  });

  it("does not hijack the hash for the home path", () => {
    clearSessionToken();
    setHash("");
    expect(resolveRootComponent().name).toBe("HomeRoot");
    expect(window.location.hash).toBe("");
  });

  it("renders the login prompt as a modal dialog over the normal home page", () => {
    clearSessionToken();
    setHash("studio");

    render(createElement(resolveRootComponent()));

    const dialog = screen.getByRole("dialog", { name: "Log in to continue" });
    expect(dialog).toHaveAttribute("aria-modal", "true");
    // The home page content stays visible behind the modal.
    expect(screen.getByText("Layered PSD")).toBeInTheDocument();
    expect(screen.getByTestId("login-form")).toBeInTheDocument();
  });

  it("shows the server error and keeps the prompt open on wrong credentials", async () => {
    const fetchMock = vi.fn().mockResolvedValue({
      ok: false,
      json: async () => ({
        error: {
          code: "AUTH_INVALID",
          message: "Invalid username or password",
        },
      }),
    });
    globalThis.fetch = fetchMock as unknown as typeof fetch;
    clearSessionToken();
    setHash("studio");

    render(createElement(resolveRootComponent()));

    await userEvent.type(screen.getByTestId("login-username"), "admin");
    await userEvent.type(screen.getByTestId("login-password"), "wrong");
    await userEvent.click(screen.getByTestId("login-submit"));

    const alert = await screen.findByRole("alert");
    expect(alert).toHaveTextContent(/invalid username or password/i);
    // The prompt stays open so the user can retry.
    expect(screen.getByTestId("login-modal")).toBeInTheDocument();
    expect(screen.getByTestId("login-form")).toBeInTheDocument();
    expect(getSessionToken()).toBeNull();

    // Dismissing the error clears the alert; the prompt remains usable.
    await userEvent.click(
      screen.getByRole("button", { name: "Dismiss error" }),
    );
    expect(screen.queryByRole("alert")).not.toBeInTheDocument();
    expect(screen.getByTestId("login-form")).toBeInTheDocument();
  });

  it("closes the login modal on Escape and on backdrop click", async () => {
    clearSessionToken();
    setHash("gallery");

    render(createElement(resolveRootComponent()));
    expect(screen.getByTestId("login-modal")).toBeInTheDocument();

    fireEvent.keyDown(window, { key: "Escape" });
    expect(screen.queryByTestId("login-modal")).not.toBeInTheDocument();

    // Reopen via the header login button, then close via backdrop click.
    await userEvent.click(
      screen.getAllByRole("button", { name: /log in/i })[0]!,
    );
    expect(screen.getByTestId("login-modal")).toBeInTheDocument();
    fireEvent.click(document.querySelector(".pt-login-overlay")!);
    expect(screen.queryByTestId("login-modal")).not.toBeInTheDocument();
  });

  it("closes the login modal via the header close button", async () => {
    clearSessionToken();
    setHash("studio");

    render(createElement(resolveRootComponent()));
    expect(screen.getByTestId("login-modal")).toBeInTheDocument();

    await userEvent.click(screen.getByTestId("login-close"));
    expect(screen.queryByTestId("login-modal")).not.toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Log in" })).toBeInTheDocument();
  });

  it("autofocuses the username field when the modal opens", async () => {
    clearSessionToken();
    setHash("studio");

    render(createElement(resolveRootComponent()));

    await waitFor(() => {
      expect(document.activeElement).toBe(screen.getByTestId("login-username"));
    });
  });

  it("traps Tab focus inside the login modal", () => {
    clearSessionToken();
    setHash("queue");

    render(createElement(resolveRootComponent()));

    const modal = screen.getByTestId("login-modal");
    const focusable = Array.from(
      modal.querySelectorAll<HTMLElement>(
        "button:not([disabled]), input:not([disabled])",
      ),
    );
    expect(focusable.length).toBeGreaterThanOrEqual(2);

    // Tab from the last focusable wraps to the first.
    focusable[focusable.length - 1]!.focus();
    fireEvent.keyDown(window, { key: "Tab" });
    expect(document.activeElement).toBe(focusable[0]);

    // Shift+Tab from the first wraps to the last.
    fireEvent.keyDown(window, { key: "Tab", shiftKey: true });
    expect(document.activeElement).toBe(focusable[focusable.length - 1]);
  });

  it("shows the error alert with a warning icon", async () => {
    const fetchMock = vi.fn().mockResolvedValue({
      ok: false,
      json: async () => ({
        error: {
          code: "AUTH_INVALID",
          message: "Invalid username or password",
        },
      }),
    });
    globalThis.fetch = fetchMock as unknown as typeof fetch;
    clearSessionToken();
    setHash("gallery");

    render(createElement(resolveRootComponent()));

    await userEvent.type(screen.getByTestId("login-username"), "admin");
    await userEvent.type(screen.getByTestId("login-password"), "wrong");
    await userEvent.click(screen.getByTestId("login-submit"));

    const alert = await screen.findByRole("alert");
    expect(alert.querySelector(".pt-login-error-icon")).toBeInTheDocument();
  });
});
