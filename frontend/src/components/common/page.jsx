import { useState } from "react";
import { photoSrc } from "@/lib/photos";

/**
 * Section title. With `photo` (a name from lib/photos.js) it becomes a banner like the photo cards of
 * the member app: the photo on the right, fading into the dark panel that carries the title. If the
 * photo is missing the banner keeps its dark gradient.
 */
export function PageHeader({ title, hint, actions, photo, position = "center", flip = false }) {
  const [photoFailed, setPhotoFailed] = useState(false);
  if (photo) {
    return (
      <div className="relative mb-6 overflow-hidden rounded-[20px] bg-[rgb(35_35_38/0.4)] text-white ring-1 ring-white/10 backdrop-blur-md shadow-[0_18px_40px_-24px_rgb(0_0_0/0.8)]">
        {!photoFailed && (
          <img
            src={photoSrc(photo)}
            alt=""
            onError={() => setPhotoFailed(true)}
            className={`absolute inset-y-0 right-0 h-full w-full object-cover ${flip ? "-scale-x-100" : ""}`}
            style={{ objectPosition: position }}
          />
        )}
        <div
          aria-hidden
          className="absolute inset-0 bg-[linear-gradient(90deg,rgb(30_30_33/0.92)_0%,rgb(30_30_33/0.8)_30%,rgb(30_30_33/0.4)_58%,rgb(30_30_33/0.08)_100%)] max-sm:bg-[linear-gradient(180deg,rgb(30_30_33/0.2),rgb(30_30_33/0.85)_92%)]"
        />
        <div
          aria-hidden
          className="absolute inset-0 bg-[radial-gradient(60%_90%_at_0%_100%,rgb(224_138_20/0.35),transparent_70%)]"
        />
        <div className="relative flex min-h-40 flex-wrap items-end justify-between gap-4 px-6 py-6 sm:min-h-44 sm:px-8">
          <div className="max-w-xl">
            <h1 className="text-3xl leading-tight font-bold tracking-tight text-balance sm:text-4xl">{title}</h1>
            {hint && <p className="mt-1.5 text-white/70">{hint}</p>}
          </div>
          {actions && <div className="flex flex-wrap gap-2">{actions}</div>}
        </div>
      </div>
    );
  }
  return (
    <div className="mb-5 flex flex-wrap items-end justify-between gap-3">
      <div>
        <h1 className="text-3xl leading-tight font-bold tracking-tight">{title}</h1>
        {hint && <p className="mt-1.5 text-muted">{hint}</p>}
      </div>
      {actions && <div className="flex flex-wrap gap-2">{actions}</div>}
    </div>
  );
}

export const FilterBar = ({ children }) => (
  <div className="mb-4 grid grid-cols-1 gap-2 sm:flex sm:flex-wrap sm:items-center [&>*]:sm:w-auto">{children}</div>
);

/** Long money values may wrap before the currency, never inside a word ("so'" + "m"). */
const wrapCurrency = (value) => (typeof value === "string" ? value.replace(/\u00a0(so‘m)$/, " $1") : value);

export const Stat = ({ label, value, hint }) => (
  <div className="min-w-0 rounded-lg border border-border bg-surface p-4">
    <p className="text-[13px] text-muted">{label}</p>
    <p className="mt-1 text-[22px] leading-tight font-bold tracking-tight tabular-nums [overflow-wrap:break-word] sm:text-[28px]">
      {wrapCurrency(value)}
    </p>
    {hint && <p className="mt-0.5 text-[13px] text-muted">{hint}</p>}
  </div>
);
