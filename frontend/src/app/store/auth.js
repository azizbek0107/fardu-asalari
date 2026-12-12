import { create } from "zustand";

const FLAG = "sz_session";
// The PIN unlocks the app once per window: closing the app (or the tab) forgets it.
const PIN_FLAG = "aa_pin_ok";

function readPinOk() {
  try {
    return sessionStorage.getItem(PIN_FLAG) === "1";
  } catch {
    return false;
  }
}

function writePinOk(value) {
  try {
    if (value) sessionStorage.setItem(PIN_FLAG, "1");
    else sessionStorage.removeItem(PIN_FLAG);
  } catch {
    /* private mode: the PIN is simply asked again */
  }
}

/** Remembers only *that* someone signed in here, to avoid a pointless refresh request. */
export const mayHaveSession = () => localStorage.getItem(FLAG) === "1";

export const useAuthStore = create((set) => ({
  token: null,
  status: "loading",
  pinOk: readPinOk(),
  setPinOk: (value) => {
    writePinOk(value);
    set({ pinOk: value });
  },
  setToken: (token) => {
    localStorage.setItem(FLAG, "1");
    set({ token, status: "authenticated" });
  },
  clear: () => {
    localStorage.removeItem(FLAG);
    writePinOk(false);
    set({ token: null, status: "anonymous", pinOk: false });
  },
}));
