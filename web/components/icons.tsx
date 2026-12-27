// PolyPicker's own line icons: one 24-unit grid, 2px round stroke, currentColor. They replace the emoji that used to
// stand in for sports and page sections, so every icon shares one weight and follows the text color in both themes.

export type IconName =
  | "basketball" | "football" | "soccer" | "calendar" | "calendar-next" | "grader" | "combos" | "trophy"
  | "check-circle" | "insight" | "value" | "target" | "trending" | "shield" | "flame";

const PATHS: Record<IconName, React.ReactNode> = {
  basketball: <><circle cx="12" cy="12" r="9" /><path d="M3 12h18M12 3v18" /><path d="M5.6 5.6a9 9 0 0 1 0 12.8M18.4 5.6a9 9 0 0 0 0 12.8" /></>,
  football: <><path d="M4.5 19.5c-1.6-5.2.4-11.4 5-13.6 3.4-1.6 7.4-1.6 10 .1 1.6 5.2-.4 11.4-5 13.6-3.4 1.6-7.4 1.6-10-.1Z" /><path d="m9.5 14.5 5-5M10.5 11l2.5 2.5M12.5 9.5 14.5 11.5" /></>,
  soccer: <><circle cx="12" cy="12" r="9" /><path d="m12 7.5 4 2.9-1.5 4.7h-5L8 10.4Z" /><path d="M12 7.5V3.2M16 10.4l4-1.4M14.5 15.1l2.6 3.5M9.5 15.1l-2.6 3.5M8 10.4 4 9" /></>,
  calendar: <><rect x="3.5" y="5" width="17" height="15.5" rx="2.5" /><path d="M3.5 10h17M8 3v4M16 3v4" /></>,
  "calendar-next": <><rect x="3.5" y="5" width="17" height="15.5" rx="2.5" /><path d="M3.5 10h17M8 3v4M16 3v4M10.5 13.5l2.5 2-2.5 2" /></>,
  grader: <><rect x="5" y="3" width="14" height="18" rx="2.5" /><path d="M8.5 7.5h7M8.5 12h1M12 12h1M15.5 12h0M8.5 16h1M12 16h1M15.5 16h0" /></>,
  combos: <><path d="m12 3 8.5 4.5L12 12 3.5 7.5Z" /><path d="m3.5 12 8.5 4.5 8.5-4.5M3.5 16.5 12 21l8.5-4.5" /></>,
  trophy: <><path d="M8 4h8v5a4 4 0 0 1-8 0Z" /><path d="M8 6H5a3 3 0 0 0 3 4M16 6h3a3 3 0 0 1-3 4M12 13v3.5M8.5 20h7M9.5 20l.5-3.5h4l.5 3.5" /></>,
  "check-circle": <><circle cx="12" cy="12" r="9" /><path d="m8 12.5 2.8 2.8L16.5 9.5" /></>,
  insight: <><path d="M9 17.5h6M10 21h4" /><path d="M12 3a6 6 0 0 0-3.6 10.8c.4.3.6.8.6 1.3v.4h6v-.4c0-.5.2-1 .6-1.3A6 6 0 0 0 12 3Z" /></>,
  value: <><path d="M3.5 12.6V4.5a1 1 0 0 1 1-1h8.1l8 8a1.4 1.4 0 0 1 0 2l-7.1 7.1a1.4 1.4 0 0 1-2 0Z" /><circle cx="8.5" cy="8.5" r="1.4" /></>,
  target: <><circle cx="12" cy="12" r="9" /><circle cx="12" cy="12" r="5" /><circle cx="12" cy="12" r="1" /></>,
  trending: <path d="m3.5 17 6-6 4 4 7-7.5M15 7.5h5.5V13" />,
  shield: <><path d="M12 3 4.5 6v5.5c0 4.6 3.1 8.2 7.5 9.5 4.4-1.3 7.5-4.9 7.5-9.5V6Z" /><path d="m9 12 2.2 2.2L15.5 10" /></>,
  flame: <path d="M12 21a6.5 6.5 0 0 0 6.5-6.5c0-3.3-2.2-5.4-3.6-7.6-.6 1.8-1.6 2.9-2.9 3.4.3-2.9-.8-5.6-3.3-7.3.2 3-1.6 5.1-3 7A6.7 6.7 0 0 0 5.5 14.5 6.5 6.5 0 0 0 12 21Z" />,
};

export function Icon({ name, size = 16, className = "", strokeWidth = 2 }: {
  name: IconName; size?: number; className?: string; strokeWidth?: number;
}) {
  return (
    <svg width={size} height={size} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth={strokeWidth}
      strokeLinecap="round" strokeLinejoin="round" aria-hidden className={`shrink-0 ${className}`}>
      {PATHS[name]}
    </svg>
  );
}

/** Sport icon by league or sport key: "nba"/"basketball", "nfl"/"football", anything else is soccer. */
export function SportIcon({ sport, size = 15, className = "" }: { sport: string; size?: number; className?: string }) {
  const name: IconName = sport === "nba" || sport === "basketball" ? "basketball" : sport === "nfl" || sport === "football" ? "football" : "soccer";
  return <Icon name={name} size={size} className={className} />;
}
