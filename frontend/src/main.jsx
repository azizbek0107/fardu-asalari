import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import { z } from "zod";
import { App } from "@/app/App";
import "@/styles/index.css";

// The Content-Security-Policy forbids eval, which zod would otherwise try to use for speed.
z.config({ jitless: true });

const root = document.getElementById("root");
if (!root) throw new Error("#root not found");
createRoot(root).render(
  <StrictMode>
    <App />
  </StrictMode>,
);
