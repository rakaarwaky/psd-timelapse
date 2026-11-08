/**
 * Unit category (AES704): homepageStore — transient UI presentation state
 * (queueCount, isMobileMenuOpen) with subscribe/set/toggle/reset lifecycle.
 * Passive surface, no orchestrator, no business logic.
 */

import { describe, expect, it, vi } from "vitest";
import { act } from "@testing-library/react";

import {
  homepageStore,
  createHomepageStoreActions,
  type HomepageStoreState,
} from "../src/surface_homepage_store";

const initialState: HomepageStoreState = {
  queueCount: 0,
  isMobileMenuOpen: false,
};

describe("homepageStore unit", () => {
  afterEach(() => {
    homepageStore.reset();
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

  it("reset() returns state to initial values", () => {
    act(() => {
      homepageStore.setQueueCount(7);
      homepageStore.toggleMobileMenu();
    });
    expect(homepageStore.getState()).not.toEqual(initialState);

    act(() => {
      homepageStore.reset();
    });
    expect(homepageStore.getState()).toEqual(initialState);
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

  it("useHomepageStore-equivalent snapshot equals getState()", () => {
    act(() => {
      homepageStore.setQueueCount(5);
    });
    expect(homepageStore.getState()).toEqual({
      queueCount: 5,
      isMobileMenuOpen: false,
    });
  });

  it("createHomepageStoreActions returns bound actions that mutate store state", () => {
    const actions = createHomepageStoreActions();

    act(() => {
      actions.setQueueCount(9);
    });
    expect(homepageStore.getState().queueCount).toBe(9);

    act(() => {
      actions.toggleMobileMenu();
    });
    expect(homepageStore.getState().isMobileMenuOpen).toBe(true);
  });
});
