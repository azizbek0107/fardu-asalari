import { useEffect, useRef, useState } from "react";
import { prefersReducedMotion } from "@/lib/utils";

/** Live numbers for the welcome side; the public endpoint needs no login and hides nothing private. */
function useFarmFacts() {
  const [facts, setFacts] = useState(null);
  useEffect(() => {
    const controller = new AbortController();
    fetch(`${import.meta.env.VITE_API_BASE_URL ?? ""}/api/v1/public/info`, { signal: controller.signal })
      .then((r) => (r.ok ? r.json() : null))
      .then((data) => data && setFacts(data))
      .catch(() => undefined);
    return () => controller.abort();
  }, []);
  return facts;
}

/**
 * A warm glow follows the mouse. Only the glow element is moved, with a transform, so the browser
 * does not repaint the page or the blurred card on every mouse move.
 */
function useSpotlight() {
  const ref = useRef(null);
  const frame = useRef(0);
  const onPointerMove = (event) => {
    if (event.pointerType !== "mouse" || frame.current || prefersReducedMotion()) return;
    const { clientX, clientY } = event;
    frame.current = requestAnimationFrame(() => {
      frame.current = 0;
      if (ref.current) ref.current.style.transform = `translate3d(${clientX - 260}px, ${clientY - 260}px, 0)`;
    });
  };
  return { ref, onPointerMove };
}

/**
 * First visit: the long intro flow. Switching forms: the quick flow. The intro class is never put back,
 * otherwise the intro would replay each time a switch finishes.
 */
function useFlowClass(spinning) {
  const [switched, setSwitched] = useState(false);
  useEffect(() => {
    if (spinning) setSwitched(true);
  }, [spinning]);
  if (spinning) return "auth-card auth-card-pour";
  return switched ? "auth-card" : "auth-card auth-card-intro";
}

function Bee({ className }) {
  return (
    <svg viewBox="0 0 40 32" className={className} aria-hidden>
      <ellipse className="bee-wing" cx="15" cy="9" rx="8" ry="5" fill="rgb(255 255 255 / 0.75)" />
      <ellipse className="bee-wing bee-wing-2" cx="24" cy="9" rx="8" ry="5" fill="rgb(255 255 255 / 0.6)" />
      <ellipse cx="20" cy="19" rx="12" ry="8" fill="#f0a020" />
      <path d="M16 11.5v15M22 11.2v15.6" stroke="#1c1408" strokeWidth="3" />
      <circle cx="33" cy="18" r="5" fill="#1c1408" />
      <path d="M7 19l-5 1" stroke="#1c1408" strokeWidth="2" strokeLinecap="round" />
    </svg>
  );
}

const DRIP =
  "M0 0h440v14c-18 0-22 6-24 14s-4 18-12 18-10-10-11-18-5-14-20-14-22 4-24 10-3 30-14 30-12-22-13-28-8-12-24-12-30 2-34 8-4 12-12 12-10-6-12-12-8-8-22-8-26 6-30 14-5 34-16 34-12-26-14-34-8-14-26-14-28 4-32 10-4 16-12 16-10-8-12-14S30 14 0 14z";

const TAIL = "M0 40V22c30-18 50-18 70-6s40 18 70 4 50-22 80-8 40 20 70 8 50-20 80-6 40 16 70 6V40z";

const COMB_HEX = "M15 0l13 7.5v15L15 30 2 22.5v-15z";

export function AuthShell({ title, text, children, spinning = false }) {
  const facts = useFarmFacts();
  const spot = useSpotlight();
  const flowClass = useFlowClass(spinning);
  return (
    <div onPointerMove={spot.onPointerMove} className="auth-scene relative min-h-dvh overflow-hidden text-white">
      <div className="auth-photo" aria-hidden />
      <svg className="auth-comb" aria-hidden>
        <defs>
          <pattern id="comb" width="54" height="31.2" patternUnits="userSpaceOnUse" patternTransform="scale(1.4)">
            <path d={COMB_HEX} transform="translate(0 0)" />
            <path d={COMB_HEX} transform="translate(27 15.6)" />
            <path d={COMB_HEX} transform="translate(-27 15.6)" />
          </pattern>
        </defs>
        <rect width="100%" height="100%" fill="url(#comb)" />
      </svg>
      <div ref={spot.ref} className="auth-glow" aria-hidden />
      <Bee className="auth-bee auth-bee-1" />
      <Bee className="auth-bee auth-bee-2" />
      <Bee className="auth-bee auth-bee-3" />

      <div className="relative z-10 mx-auto grid min-h-dvh w-full max-w-6xl items-center gap-10 px-5 py-8 lg:grid-cols-[1fr_440px] lg:px-10">
        <section className="hidden lg:block">
          <div className="flex items-center gap-3">
            <img src="/favicon.svg" alt="" className="size-12 rounded-xl ring-1 ring-white/20" />
            <span className="text-2xl font-bold">{facts?.farm_name ?? "AsalAri Pro"}</span>
          </div>
          <p className="mt-16 max-w-xl text-6xl leading-[1.02] font-extrabold tracking-tight text-balance">
            Har bir oila, har bir <span className="auth-honey-text">tomchi asal</span> — nazoratda.
          </p>
          <p className="mt-5 max-w-md text-lg text-white/75">
            Ko‘rik, davolash, hosil, ombor va savdo bitta tizimda. Davolangan uyadan asal olishni tizimning o‘zi to‘xtatadi.
          </p>
        </section>

        <main className="auth-glass mx-auto w-full max-w-[440px]">
          <div className="mb-5 flex items-center justify-center gap-3 lg:hidden">
            <img src="/favicon.svg" alt="" className="size-10 rounded-lg ring-1 ring-white/20" />
            <span className="text-xl font-bold text-white">{facts?.farm_name ?? "AsalAri Pro"}</span>
          </div>
          <div className={flowClass} aria-busy={spinning || undefined}>
            {/* One unbroken flow: honey runs from the top to the bottom, then its tail runs down and window 2 opens. */}
            <div className="auth-curtain" aria-hidden>
              {/* The tail of the flow: a soft wavy end, so the honey finishes from the top, not with a flat cut. */}
              <svg viewBox="0 0 440 40" preserveAspectRatio="none" className="auth-curtain-tail">
                <path fill="#ffc24a" d={TAIL} />
              </svg>
              <div className="auth-curtain-body" />
              <svg viewBox="0 0 440 60" preserveAspectRatio="none" className="auth-curtain-drip">
                <path fill="#e08a14" d={DRIP} />
              </svg>
            </div>
            <svg className="auth-drip" viewBox="0 0 440 60" preserveAspectRatio="none" aria-hidden>
              <defs>
                <linearGradient id="honey" x1="0" x2="0" y1="0" y2="1">
                  <stop offset="0" stopColor="#ffc24a" />
                  <stop offset="1" stopColor="#e08a14" />
                </linearGradient>
              </defs>
              <path fill="url(#honey)" d={DRIP} />
            </svg>
            <div className="auth-card-body">
              <div className="mb-6 flex items-center gap-3">
                <svg viewBox="0 0 30 30" className="size-11 shrink-0" aria-hidden>
                  <path d={COMB_HEX} fill="rgb(240 160 32 / 0.18)" stroke="#f0a020" strokeWidth="1.6" />
                  <path d="M15 9l5 3v6l-5 3-5-3v-6z" fill="#f0a020" />
                </svg>
                <div>
                  <h1 className="text-[28px] leading-tight font-extrabold">{title}</h1>
                  {text && <p className="mt-1 text-[14px] text-muted">{text}</p>}
                </div>
              </div>
              {children}
            </div>
          </div>
          <p className="mt-5 text-center text-[13px] text-white/60">© {new Date().getFullYear()} AsalAri Pro · asalarichilik fermasi tizimi</p>
        </main>
      </div>
    </div>
  );
}
