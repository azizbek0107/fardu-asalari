import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import { z } from "zod";
import { App } from "@/app/App";
import "@/styles/index.css";

// The Content-Security-Policy forbids eval, which zod would otherwise try to use for speed.
z.config({ jitless: true });

const root = document.getElementById("root");
if (!root) throw new Error("#root not found");
// Photo cache (public/sw.js). Not in development: there Vite serves everything fresh.
if (import.meta.env.PROD && "serviceWorker" in navigator) {
  navigator.serviceWorker.register("/sw.js").catch(() => {});
}

createRoot(root).render(
  <StrictMode>
    <App />
  </StrictMode>,
);
