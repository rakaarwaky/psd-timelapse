/**
 * Unit category (AES704): homepageStore — transient UI presentation state
 * (queueCount, isMobileMenuOpen) with subscribe/set/toggle lifecycle.
 * Passive surface, no orchestrator, no business logic.
 */

import { describe, expect, it, vi } from "vitest";
import { act } from "@testing-library/react";

import {
  homepageStore,
  type HomepageStoreState,
} from "../src/surface_homepage_store";

const initialState: HomepageStoreState = {
  queueCount: 0,
  isMobileMenuOpen: false,
};

function resetStore() {
  homepageStore.setQueueCount(0);
  if (homepageStore.getState().isMobileMenuOpen) {
    homepageStore.toggleMobileMenu();
  }
}

describe("homepageStore unit", () => {
  afterEach(() => {
    resetStore();
  });

  it("has initial state queueCount 0 and isMobileMenuOpen false", () => {
    expect(homepageStore.getState()).toEqual(initialState);
  });

  it("setQueueCount mutates state and notifies subscribers", () => {
    const listener = vi.fn();
    homepageStore.subscribe(listener);

    act(() => {
      homepageStore.setQueueCount(3);
    });

    expect(homepageStore.getState().queueCount).toBe(3);
    expect(listener).toHaveBeenCalledTimes(1);
  });

  it("toggleMobileMenu flips the boolean", () => {
    const listener = vi.fn();
    homepageStore.subscribe(listener);

    expect(homepageStore.getState().isMobileMenuOpen).toBe(false);

    act(() => {
      homepageStore.toggleMobileMenu();
    });
    expect(homepageStore.getState().isMobileMenuOpen).toBe(true);

    act(() => {
      homepageStore.toggleMobileMenu();
    });
    expect(homepageStore.getState().isMobileMenuOpen).toBe(false);
    expect(listener).toHaveBeenCalledTimes(2);
  });

  it("subscribe/unsubscribe lifecycle stops notifications", () => {
    const listener = vi.fn();
    const unsubscribe = homepageStore.subscribe(listener);

    act(() => {
      homepageStore.setQueueCount(1);
    });
    expect(listener).toHaveBeenCalledTimes(1);

    unsubscribe();

    act(() => {
      homepageStore.setQueueCount(2);
    });
    expect(listener).toHaveBeenCalledTimes(1);
  });

  it("snapshot equals getState()", () => {
    act(() => {
      homepageStore.setQueueCount(5);
    });
    expect(homepageStore.getState()).toEqual({
      queueCount: 5,
      isMobileMenuOpen: false,
    });
  });

  it("setQueueCount accepts a negative number", () => {
    act(() => {
      homepageStore.setQueueCount(-1);
    });
    expect(homepageStore.getState().queueCount).toBe(-1);
  });

  it("setQueueCount returns to 0 after a positive value", () => {
    act(() => {
      homepageStore.setQueueCount(2);
    });
    expect(homepageStore.getState().queueCount).toBe(2);

    act(() => {
      homepageStore.setQueueCount(0);
    });
    expect(homepageStore.getState().queueCount).toBe(0);
  });
});
