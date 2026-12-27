"use client";

import { useT } from "@/components/i18n";

export default function ErrorPage({ error, reset }: { error: Error & { digest?: string }; reset: () => void }) {
  const t = useT();
  return (
    <div className="mx-auto max-w-md py-24 text-center">
      <p className="text-sm font-semibold text-loss">{t("Something went wrong")}</p>
      <h1 className="mt-1 text-2xl font-bold">{t("Data is temporarily unavailable")}</h1>
      {/* Never the raw message: in production Next.js swaps server messages for a technical notice, and client
          errors can expose internals. The digest matches the server log entry for this failure. */}
      <p className="mt-2 text-sm text-muted">{t("The forecast service didn’t respond.")}</p>
      {error.digest && <p className="mt-1 text-xs text-faint">{t("Reference: {code}", { code: error.digest })}</p>}
      <button onClick={reset} className="mt-6 rounded-xl bg-accent-solid px-4 py-2 text-sm font-semibold text-accent-fg hover:bg-accent-hover">{t("Try again")}</button>
    </div>
  );
}