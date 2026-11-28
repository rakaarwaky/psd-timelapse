/**
 * Smart store surface (role: store, AES201 row 12).
 *
 * Holds transient UI presentation state only: queue count, mobile menu
 * open/closed, and whether the login prompt is open on Home. No domain
 * logic, no API calls (AES406 smart discipline). Imports only
 * taxonomy/utility; the root entry reads state via
 * useSyncExternalStore(homeStore.subscribe, homeStore.getState), which
 * keeps the rendered DOM in sync on mutation.
 */

export interface HomeStoreState {
  queueCount: number;
  isMobileMenuOpen: boolean;
  loginOpen: boolean;
}

export interface HomeStore {
  getState: () => HomeStoreState;
  subscribe: (listener: () => void) => () => void;
  setQueueCount: (n: number) => void;
  toggleMobileMenu: () => void;
  setLoginOpen: (open: boolean) => void;
}

function createStore(): HomeStore {
  let state: HomeStoreState = {
    queueCount: 0,
    isMobileMenuOpen: false,
    loginOpen: false,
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
    setLoginOpen: (open: boolean) => {
      state = { ...state, loginOpen: open };
      listeners.forEach((l) => l());
    },
  };
}

export const homeStore: HomeStore = createStore();
