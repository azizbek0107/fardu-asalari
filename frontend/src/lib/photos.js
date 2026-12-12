import { useEffect, useState } from "react";

/**
 * Section photos are not shipped with the app: they are sample pictures from the internet, loaded from
 * their original addresses. The first visit downloads them; after that the service worker (public/sw.js)
 * and the cache below serve them from the device, so they show at once and also without internet.
 * To use your own photos, replace the addresses (and add their host to the CSP in
 * infrastructure/nginx/security.inc and backend/app/core/spa.py).
 */
const G = "https://encrypted-tbn0.gstatic.com/images?q=tbn:";
export const PHOTO_URLS = {
  "login.jpg": `${G}ANd9GcRpRLObAWPpHlmz6tN3x5ghEfvJrUHjonEoZ-J3NNyM7Q&s=10`,
  "dashboard.jpg": `${G}ANd9GcTA51rON2aY5sxnuqxLjifKIFycEKa49Q3cBKFcoiO30Q&s=10`,
  "hives.jpg": `${G}ANd9GcTowXk1MjM_ZgyF_IxEtcv4tLk7bT0RtZwWyw1EFxeteg&s=10`,
  "inspections.jpg": `${G}ANd9GcRaSQ-yM3CUhFMp4tFXYvPTD2Q7cQauGkzK83IfryjhOoa-yTwhlQbtECE&s=10`,
  "treatments.jpg": `${G}ANd9GcSqYPr785xYwBjPwDkUCXeSmm_69TSV73IpzVDGYDBdWA&s=10`,
  "harvests.jpg": "https://www.spot.uz/media/img/2023/06/eh5cqx16866419918686_b.jpg",
  "products.jpg": `${G}ANd9GcROs20An6EUG6SwR6pvPfWK34zDXeBGUPtmAqOog7Y6rQ&s=10`,
  "employees.jpg": `${G}ANd9GcS2FNRU-Tj8BUgRc-ZvF9lXW0vRXfM2QKIBXx4-jhrzhQ&s=10`,
  "branches.jpg": `${G}ANd9GcTsghlV33Gc08J4G5LOOEOviiJvANadp7omjovzlrwYrg&s=10`,
};

export const photoSrc = (name) => PHOTO_URLS[name] ?? `/photos/${name}`;

const CACHE = "asalari-photos-v1";
// Hosts that allow reading the picture (CORS), which blurring on a canvas needs. Others: CSS blur.
const CORS_HOSTS = ["encrypted-tbn0.gstatic.com"];
const BG_WIDTH = 960;
const memory = new Map(); // name -> object URL of the blurred copy (this session)

async function blurredCopy(name) {
  const key = `/__photo-bg/${name}`;
  const cache = "caches" in window ? await caches.open(CACHE) : null;
  let blob = await (await cache?.match(key))?.blob();
  if (!blob) {
    if (!CORS_HOSTS.includes(new URL(photoSrc(name), location.href).hostname)) throw new Error("no CORS");
    // Blurred once on the device and kept: the browser then just draws it (no blur on every frame).
    const res = await fetch(photoSrc(name), { mode: "cors" });
    if (!res.ok) throw new Error(`photo ${res.status}`);
    const bitmap = await createImageBitmap(await res.blob());
    const height = Math.round((bitmap.height * BG_WIDTH) / bitmap.width);
    const canvas = document.createElement("canvas");
    canvas.width = BG_WIDTH;
    canvas.height = height;
    const ctx = canvas.getContext("2d");
    if (!("filter" in ctx)) throw new Error("canvas filter unsupported");
    ctx.filter = "blur(18px) saturate(1.15)";
    // Drawn a little larger so the blur has no soft transparent edge.
    ctx.drawImage(bitmap, -40, -40, BG_WIDTH + 80, height + 80);
    blob = await new Promise((resolve) => canvas.toBlob(resolve, "image/jpeg", 0.8));
    if (!blob) throw new Error("toBlob failed");
    await cache?.put(key, new Response(blob, { headers: { "Content-Type": "image/jpeg" } }));
  }
  return URL.createObjectURL(blob);
}

/** Background photo: `{ src, raw }`. `raw` means the original, to be blurred by CSS (fallback). */
export function useBlurredPhoto(name) {
  const [state, setState] = useState(() => ({ name, src: memory.get(name) ?? null, raw: false }));
  useEffect(() => {
    let alive = true;
    if (memory.has(name)) {
      setState({ name, src: memory.get(name), raw: false });
      return undefined;
    }
    blurredCopy(name)
      .then((url) => {
        memory.set(name, url);
        if (alive) setState({ name, src: url, raw: false });
      })
      // No CORS on the photo's host, no canvas filter, offline...: the original with a CSS blur.
      .catch(() => alive && setState({ name, src: photoSrc(name), raw: true }));
    return () => {
      alive = false;
    };
  }, [name]);
  return state.name === name ? state : { name, src: null, raw: false };
}
