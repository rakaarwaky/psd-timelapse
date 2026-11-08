/**
 * Smart store surface (role: store, AES201 row 12).
 *
 * Holds transient UI presentation state only: queue count and mobile menu
 * open/closed. No domain logic, no API calls (AES406 smart discipline).
 * Imports only taxonomy/utility; the root entry reads and writes this state.
 */
import { useSyncExternalStore } from "react";

export interface HomepageStoreState {
  queueCount: number;
  isMobileMenuOpen: boolean;
}

export interface HomepageStoreActions {
  setQueueCount: (n: number) => void;
  toggleMobileMenu: () => void;
}

function createStore() {
  let state: HomepageStoreState = {
    queueCount: 0,
    isMobileMenuOpen: false,
  };
  const listeners = new Set<() => void>();

  return {
    getState: () => state,
    subscribe: (listener: () => void) => {
      listeners.add(listener);
      return () => {
        listeners.delete(listener);
      };
    },
    setQueueCount: (n: number) => {
      state = { ...state, queueCount: n };
      listeners.forEach((l) => l());
    },
    toggleMobileMenu: () => {
      state = { ...state, isMobileMenuOpen: !state.isMobileMenuOpen };
      listeners.forEach((l) => l());
    },
  };
}

export const homepageStore = createStore();

/** React hook wrapping the external store; returns current state snapshot. */
export function useHomepageStore(): HomepageStoreState {
  return useSyncExternalStore(
    homepageStore.subscribe,
    homepageStore.getState,
    homepageStore.getState,
  );
}

export function createHomepageStoreActions(): HomepageStoreActions {
  return {
    setQueueCount: homepageStore.setQueueCount,
    toggleMobileMenu: homepageStore.toggleMobileMenu,
  };
}
