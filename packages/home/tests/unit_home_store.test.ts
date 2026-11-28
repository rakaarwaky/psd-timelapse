/**
 * Unit category (AES704): homeStore — transient UI presentation state
 * (queueCount, isMobileMenuOpen) with subscribe/set/toggle lifecycle.
 * Passive surface, no orchestrator, no business logic.
 */

import { describe, expect, it, vi } from "vitest";
import { act } from "@testing-library/react";

import {
  homeStore,
  type HomeStoreState,
} from "../src/surface_home_store";

const initialState: HomeStoreState = {
  queueCount: 0,
  isMobileMenuOpen: false,
  loginOpen: false,
};

function resetStore() {
  homeStore.setQueueCount(0);
  if (homeStore.getState().isMobileMenuOpen) {
    homeStore.toggleMobileMenu();
  }
}

describe("homeStore unit", () => {
  afterEach(() => {
    resetStore();
  });

  it("has initial state queueCount 0 and isMobileMenuOpen false", () => {
    expect(homeStore.getState()).toEqual(initialState);
  });

  it("setQueueCount mutates state and notifies subscribers", () => {
    const listener = vi.fn();
    homeStore.subscribe(listener);

    act(() => {
      homeStore.setQueueCount(3);
    });

    expect(homeStore.getState().queueCount).toBe(3);
    expect(listener).toHaveBeenCalledTimes(1);
  });

  it("toggleMobileMenu flips the boolean", () => {
    const listener = vi.fn();
    homeStore.subscribe(listener);

    expect(homeStore.getState().isMobileMenuOpen).toBe(false);

    act(() => {
      homeStore.toggleMobileMenu();
    });
    expect(homeStore.getState().isMobileMenuOpen).toBe(true);

    act(() => {
      homeStore.toggleMobileMenu();
    });
    expect(homeStore.getState().isMobileMenuOpen).toBe(false);
    expect(listener).toHaveBeenCalledTimes(2);
  });

  it("subscribe/unsubscribe lifecycle stops notifications", () => {
    const listener = vi.fn();
    const unsubscribe = homeStore.subscribe(listener);

    act(() => {
      homeStore.setQueueCount(1);
    });
    expect(listener).toHaveBeenCalledTimes(1);

    unsubscribe();

    act(() => {
      homeStore.setQueueCount(2);
    });
    expect(listener).toHaveBeenCalledTimes(1);
  });

  it("snapshot equals getState()", () => {
    act(() => {
      homeStore.setQueueCount(5);
    });
    expect(homeStore.getState()).toEqual({
      queueCount: 5,
      isMobileMenuOpen: false,
      loginOpen: false,
    });
  });

  it("setQueueCount accepts a negative number", () => {
    act(() => {
      homeStore.setQueueCount(-1);
    });
    expect(homeStore.getState().queueCount).toBe(-1);
  });

  it("setQueueCount returns to 0 after a positive value", () => {
    act(() => {
      homeStore.setQueueCount(2);
    });
    expect(homeStore.getState().queueCount).toBe(2);

    act(() => {
      homeStore.setQueueCount(0);
    });
    expect(homeStore.getState().queueCount).toBe(0);
  });
});
