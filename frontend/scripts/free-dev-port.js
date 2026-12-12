// Runs before `npm run dev`. A dev server of THIS project left over from an earlier terminal keeps
// port 5190 busy, and Vite then refuses to start. Such a leftover is stopped; any other program
// on the port is left alone and reported.
import { execFileSync } from "node:child_process";
import net from "node:net";
import path from "node:path";

const PORT = 5190;
const projectDir = path.resolve(import.meta.dirname, "..").toLowerCase();

const busy = await new Promise((resolve) => {
  const socket = net.connect({ port: PORT, host: "127.0.0.1" });
  socket.once("connect", () => {
    socket.destroy();
    resolve(true);
  });
  socket.once("error", () => resolve(false));
});

if (!busy) process.exit(0);

if (process.platform !== "win32") {
  console.error(`Port ${PORT} band. Uni egallagan dasturni to'xtating va qayta urinib ko'ring.`);
  process.exit(1);
}

const run = (script) => execFileSync("powershell", ["-NoProfile", "-Command", script], { encoding: "utf8" }).trim();
const pid = run(`(Get-NetTCPConnection -LocalPort ${PORT} -State Listen -ErrorAction SilentlyContinue | Select-Object -First 1).OwningProcess`);
const commandLine = pid ? run(`(Get-CimInstance Win32_Process -Filter "ProcessId=${pid}").CommandLine`) : "";

if (commandLine.toLowerCase().includes(projectDir) && commandLine.includes("vite")) {
  run(`Stop-Process -Id ${pid} -Force`);
  console.log(`Eski sayt serveri (PID ${pid}) to'xtatildi, yangisi ishga tushmoqda.`);
  await new Promise((resolve) => setTimeout(resolve, 500));
} else {
  console.error(`Port ${PORT} boshqa dastur tomonidan band (PID ${pid || "?"}): ${commandLine || "noma'lum"}`);
  console.error("Uni to'xtating yoki frontend/vite.config.js dagi portni o'zgartiring.");
  process.exit(1);
}
