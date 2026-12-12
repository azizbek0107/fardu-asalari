// `npm run sayt`: the farm's public website (site/) on http://127.0.0.1:5191.
// Apiary photos and the logo come from the CRM's frontend/public; /api/v1/public/* is passed to the
// CRM API on port 8020, so the page shows the real products and prices. Stop with Ctrl+C.
import { exec } from "node:child_process";
import { readFile } from "node:fs/promises";
import http from "node:http";
import path from "node:path";

const PORT = 5191;
const API = { host: "127.0.0.1", port: 8020 };
const root = path.resolve(import.meta.dirname, "..");
const siteDir = path.join(root, "site");
const publicDir = path.join(root, "frontend", "public");
const TYPES = {
  ".html": "text/html; charset=utf-8",
  ".css": "text/css; charset=utf-8",
  ".js": "text/javascript; charset=utf-8",
  ".svg": "image/svg+xml",
  ".png": "image/png",
  ".jpg": "image/jpeg",
  ".jpeg": "image/jpeg",
  ".webp": "image/webp",
};

function proxy(req, res) {
  const upstream = http.request(
    { ...API, path: req.url, method: req.method, headers: { ...req.headers, host: `${API.host}:${API.port}` } },
    (answer) => {
      res.writeHead(answer.statusCode ?? 502, answer.headers);
      answer.pipe(res);
    },
  );
  upstream.on("error", () => {
    res.writeHead(502, { "Content-Type": "application/json; charset=utf-8" });
    res.end(JSON.stringify({ error: { code: "api_down", message: "Server vaqtincha ishlamayapti. Qo'ng'iroq qiling." } }));
  });
  req.pipe(upstream);
}

const server = http.createServer(async (req, res) => {
  const url = new URL(req.url, "http://localhost");
  if (url.pathname.startsWith("/api/v1/public/")) return proxy(req, res);
  if (req.method !== "GET" && req.method !== "HEAD") return res.writeHead(405).end();

  // Only plain names: no way out of the two folders.
  let file;
  if (url.pathname === "/") file = path.join(siteDir, "index.html");
  else if (/^\/[\w.-]+\.(css|js|html)$/.test(url.pathname)) file = path.join(siteDir, url.pathname.slice(1));
  else if (url.pathname === "/favicon.svg") file = path.join(publicDir, "favicon.svg");
  else if (/^\/photos\/[\w-]+\.(jpg|jpeg|png|webp)$/i.test(url.pathname)) file = path.join(publicDir, url.pathname.slice(1));
  if (!file) return res.writeHead(404).end("Topilmadi");
  try {
    const data = await readFile(file);
    res.writeHead(200, { "Content-Type": TYPES[path.extname(file).toLowerCase()] ?? "application/octet-stream", "Cache-Control": "no-cache" });
    res.end(data);
  } catch {
    res.writeHead(404).end("Topilmadi");
  }
});

server.on("error", (error) => {
  if (error.code === "EADDRINUSE") {
    console.log(`Port ${PORT} band: sayt allaqachon ishlayapti -> http://127.0.0.1:${PORT}/`);
    process.exit(0);
  }
  throw error;
});

server.listen(PORT, "127.0.0.1", () => {
  const url = `http://127.0.0.1:${PORT}/`;
  console.log(`Ferma sayti: ${url}  (to'xtatish: Ctrl+C)`);
  if (!process.argv.includes("--no-open")) {
    exec(process.platform === "win32" ? `start "" "${url}"` : process.platform === "darwin" ? `open ${url}` : `xdg-open ${url}`);
  }
});
