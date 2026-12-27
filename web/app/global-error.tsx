"use client";

// Last-resort boundary: replaces the root layout when the layout itself crashes, so it renders its own <html>, can't
// use the i18n provider and doesn't rely on the app stylesheet (inline styles still render if CSS is what failed).
// Shows both languages and never the error's message or stack.

const ink = "#11151c", muted = "#5f6878", blue = "#1a63e6";

export default function GlobalError({ reset }: { error: Error & { digest?: string }; reset: () => void }) {
  const btn = { borderRadius: 12, padding: "8px 16px", fontSize: 14, fontWeight: 600, cursor: "pointer" } as const;
  return (
    <html lang="en">
      <body style={{ margin: 0, background: "#fff", color: ink, fontFamily: "system-ui, -apple-system, sans-serif" }}>
        <main style={{ maxWidth: 420, margin: "0 auto", padding: "96px 24px", textAlign: "center" }}>
          <p style={{ margin: 0, fontSize: 14, fontWeight: 600, color: "#cc2d2d" }}>Something went wrong · Algo salió mal</p>
          <h1 style={{ margin: "4px 0 0", fontSize: 24 }}>PolyPicker couldn’t load</h1>
          <p style={{ margin: "8px 0 0", fontSize: 14, color: muted }}>Please try again in a moment. · Inténtalo de nuevo en un momento.</p>
          <div style={{ marginTop: 24, display: "flex", justifyContent: "center", gap: 12 }}>
            <button onClick={reset} style={{ ...btn, border: 0, background: blue, color: "#fff" }}>Try again · Reintentar</button>
            {/* A full reload on purpose: client navigation can't be trusted once the root layout has crashed. */}
            {/* eslint-disable-next-line @next/next/no-html-link-for-pages */}
            <a href="/" style={{ ...btn, border: "1px solid #e4e7ee", color: ink, textDecoration: "none" }}>Home · Inicio</a>
          </div>
        </main>
      </body>
    </html>
  );
}
