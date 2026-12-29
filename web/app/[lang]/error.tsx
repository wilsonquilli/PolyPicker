"use client";

import { useEffect } from "react";
import { useT } from "@/components/i18n";

const RETRY_SECONDS = 10;

/**
 * Shown when a page's data request fails: usually a blip (the API redeploying, or a phone app resuming from the
 * background before its network is back), so it never waits for a tap. It re-fetches the page every few seconds
 * while visible, and at once when the app comes back to the foreground or the device reconnects. `retry` re-fetches
 * and re-renders the segment (`reset` would only re-render the failed result).
 */
export default function ErrorPage({ error, retry }: { error: Error & { digest?: string }; retry: () => void }) {
  const t = useT();
  useEffect(() => {
    const again = () => { if (document.visibilityState === "visible" && navigator.onLine !== false) retry(); };
    const id = setInterval(again, RETRY_SECONDS * 1000);
    document.addEventListener("visibilitychange", again);
    window.addEventListener("online", again);
    return () => { clearInterval(id); document.removeEventListener("visibilitychange", again); window.removeEventListener("online", again); };
  }, [retry]);
  return (
    <div className="mx-auto max-w-md py-24 text-center">
      <p className="text-sm font-semibold text-loss">{t("Something went wrong")}</p>
      <h1 className="mt-1 text-2xl font-bold">{t("Data is temporarily unavailable")}</h1>
      {/* Never the raw message: in production Next.js swaps server messages for a technical notice, and client
          errors can expose internals. The digest matches the server log entry for this failure. */}
      <p className="mt-2 text-sm text-muted">{t("The forecast service didn’t respond. Retrying automatically…")}</p>
      {error.digest && <p className="mt-1 text-xs text-faint">{t("Reference: {code}", { code: error.digest })}</p>}
      <button onClick={retry} className="mt-6 rounded-xl bg-accent-solid px-4 py-2 text-sm font-semibold text-accent-fg hover:bg-accent-hover">{t("Try again")}</button>
    </div>
  );
}
