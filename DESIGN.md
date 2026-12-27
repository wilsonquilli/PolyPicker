---
name: PolyPicker
description: Model-based sports forecasts, posted like a public scoreboard and graded in the open.
colors:
  logo-blue: "#1a63e6"
  logo-blue-deep: "#1552c4"
  logo-blue-night: "#5b97ff"
  logo-blue-night-hover: "#2b74f5"
  logo-blue-wash: "#e8f0ff"
  logo-blue-wash-night: "#132544"
  paper: "#ffffff"
  mist: "#f4f5f8"
  mist-deep: "#eceef3"
  hairline: "#e4e7ee"
  ink: "#11151c"
  slate: "#5f6878"
  slate-faint: "#666f82"
  night: "#0e1117"
  night-surface: "#151a22"
  night-raised: "#1c222c"
  night-raised-deep: "#252c38"
  night-hairline: "#262d3a"
  night-ink: "#e7eaf0"
  night-slate: "#9aa3b5"
  night-slate-faint: "#8c94a4"
  win-green: "#0b7d57"
  win-green-night: "#2fbf8a"
  loss-red: "#cc2d2d"
  loss-red-night: "#f06a6a"
  caution-amber: "#98641a"
  caution-amber-night: "#e0a640"
typography:
  display:
    fontFamily: "Geist, system-ui, sans-serif"
    fontSize: "1.875rem"
    fontWeight: 700
    lineHeight: 1.2
    letterSpacing: "-0.025em"
  headline:
    fontFamily: "Geist, system-ui, sans-serif"
    fontSize: "1.5rem"
    fontWeight: 700
    lineHeight: 1.333
    letterSpacing: "-0.025em"
  title:
    fontFamily: "Geist, system-ui, sans-serif"
    fontSize: "1.125rem"
    fontWeight: 600
    lineHeight: 1.556
  body:
    fontFamily: "Geist, system-ui, sans-serif"
    fontSize: "0.875rem"
    fontWeight: 400
    lineHeight: 1.429
  label:
    fontFamily: "Geist, system-ui, sans-serif"
    fontSize: "0.75rem"
    fontWeight: 600
    lineHeight: 1.333
  micro:
    fontFamily: "Geist, system-ui, sans-serif"
    fontSize: "0.6875rem"
    fontWeight: 500
    lineHeight: 1.4
    letterSpacing: "0.025em"
  numeral:
    fontFamily: "Geist, system-ui, sans-serif"
    fontSize: "0.875rem"
    fontWeight: 700
    lineHeight: 1.429
    fontFeature: "\"tnum\" 1"
rounded:
  sm: "4px"
  md: "8px"
  lg: "12px"
  xl: "16px"
  full: "9999px"
spacing:
  hair: "4px"
  tight: "6px"
  sm: "8px"
  md: "12px"
  lg: "16px"
  xl: "20px"
  2xl: "24px"
components:
  card:
    backgroundColor: "{colors.paper}"
    rounded: "{rounded.xl}"
    padding: "20px"
  button-primary:
    backgroundColor: "{colors.logo-blue}"
    textColor: "{colors.paper}"
    typography: "{typography.label}"
    rounded: "{rounded.lg}"
    padding: "8px 16px"
  button-primary-hover:
    backgroundColor: "{colors.logo-blue-deep}"
  nav-pill:
    textColor: "{colors.slate}"
    rounded: "{rounded.md}"
    padding: "6px 12px"
  nav-pill-active:
    backgroundColor: "{colors.mist}"
    textColor: "{colors.ink}"
  chip:
    backgroundColor: "{colors.paper}"
    textColor: "{colors.slate}"
    typography: "{typography.label}"
    rounded: "{rounded.full}"
    padding: "6px 12px"
  segmented-track:
    backgroundColor: "{colors.mist}"
    rounded: "{rounded.lg}"
    padding: "4px"
  segmented-active:
    backgroundColor: "{colors.paper}"
    textColor: "{colors.ink}"
    rounded: "{rounded.md}"
    padding: "6px 14px"
  probability-badge:
    backgroundColor: "{colors.mist}"
    textColor: "{colors.ink}"
    typography: "{typography.numeral}"
    rounded: "{rounded.md}"
    padding: "4px 8px"
  probability-badge-favorite:
    backgroundColor: "{colors.logo-blue}"
    textColor: "{colors.paper}"
---

# Design System: PolyPicker

## Overview

**Creative North Star: "The Public Scoreboard"**

PolyPicker posts its forecasts the way a stadium posts the score: big, clear numbers that anyone can read at a glance, with every result left on the board, wins and misses alike. The number is the hero. Each surface exists to put a probability, a projected score or a graded result in front of the visitor fast, and then to let the curious drill into the method behind it. Chrome stays quiet so the figures can be loud.

The board is honest, not flashy. Color is spent on meaning: Logo Blue marks the pick, green and red mark what actually happened, amber marks caution. Everything else is ink on paper (or on night, in the dark theme), built from neutral layers and hairline borders. Familiar product patterns (tabs, pills, cards, tables) are kept on purpose, because a visitor checking picks before tip-off should never stop to learn the interface.

This system rejects two looks outright. **Generic AI SaaS:** violet gradients, glass cards, emoji standing in for icons, and uppercase eyebrows over every heading. **The cluttered stats site:** ad-choked pages, table dumps and tiny gray text. A scoreboard is dense but legible; it never shouts and never clutters.

**Key Characteristics:**
- Numbers first: probabilities and scores set in bold tabular numerals, the largest element in their block.
- One accent, used for meaning: Logo Blue for the pick, the primary action and the current selection.
- Quiet neutral layers and hairline borders instead of decoration.
- Familiar, consistent controls: the same pill, chip, segmented control and card everywhere.
- Light and dark themes of equal standing, both meeting WCAG AA.

## Colors

One blue from the logo, a ladder of cool neutrals, and three outcome colors that only ever mean "won", "lost" and "careful".

### Primary
- **Logo Blue** (#1a63e6): The brand mark's blue. Marks the favored side, fills primary buttons and favorite probability badges, draws chart lines and probability bars, and shows the current selection. In the dark theme, text, bars and chart strokes use **Logo Blue, Night** (#5b97ff) for contrast, while filled buttons keep Logo Blue with white text.
- **Logo Blue, Deep** (#1552c4): Hover state for filled buttons in light mode. In the dark theme, buttons lighten on hover to **Logo Blue, Night Hover** (#2b74f5).
- **Logo Blue Wash** (#e8f0ff light / #132544 dark): Tinted panels behind a highlighted pick (line explorer result, "Closest matchup" tag, icon tiles).

### Neutral
- **Paper** (#ffffff) and **Night** (#0e1117): Page backgrounds. Cards sit on **Paper** in light mode and on **Night Surface** (#151a22) in dark mode.
- **Mist** (#f4f5f8 / **Night Raised** #1c222c) and **Mist Deep** (#eceef3 / #252c38): Recessed layers: segmented-control tracks, active nav pills, neutral probability badges, empty bars.
- **Hairline** (#e4e7ee / #262d3a): Every border and divider.
- **Ink** (#11151c / #e7eaf0): Headings, team names, numbers.
- **Slate** (#5f6878 / #9aa3b5): Secondary text, inactive nav, descriptions.
- **Slate Faint** (#666f82 / #8c94a4): Meta text (times, "Updated 1h ago", footnotes). Still at least 4.5:1, never lighter.

### Outcome colors
- **Win Green** (#0b7d57 / #2fbf8a): "Pick right", positive EV, "Edge holds", a decided champion.
- **Loss Red** (#cc2d2d / #f06a6a): "Pick wrong", live indicators, errors.
- **Caution Amber** (#98641a / #e0a640): Responsible-gambling notices, "Not proven", riskier combos.

Each outcome color has a soft tint (about 10–15% of the color on the surface) for badges and notice panels.

### Named Rules
**The One Blue Rule.** Logo Blue is the only accent. It means "the pick", "the action" or "you are here", and never decoration. A second accent hue, a gradient or a violet tint fails the system.

**The Scoreboard Truth Rule.** Green and red are reserved for real outcomes and real money signals (graded picks, EV, live). Never use them to make a forecast look exciting before the game is played.

## Typography

**Font:** Geist (via `next/font`), falling back to system-ui. One family carries everything: headings, labels, body and data. Geist Mono is loaded but reserved for code and raw data; it is never a "technical" costume.

### Hierarchy
- **Display** (700, 30px, 1.2, tight tracking −0.025em): Page-level matchup titles and big section heroes on wide screens.
- **Headline** (700, 24px, 1.33, tight tracking): Page h1s ("Today · Sunday, December 27"), section h2s ("Grade your combo").
- **Title** (600, 18px, 1.56): Card and panel titles ("Most confident forecasts", "Line explorer").
- **Body** (400, 14px, 1.43): The workhorse for descriptions, rows and team names. Explanatory paragraphs cap at about 65–75 characters per line (`max-w-2xl`/`max-w-3xl`).
- **Label** (600, 12px, 1.33): Chips, buttons, tags, badges.
- **Micro** (500, 11px, wide tracking +0.025em, uppercase): Table column headers and dense card meta only.
- **Numeral** (700, tabular figures): Every probability, score, odds price and stat, so columns align and numbers don't jitter on refresh. Hero probabilities scale up (e.g. "91%" at 30px) and stay the boldest thing in their block.

### Named Rules
**The Number Is the Headline Rule.** In any forecast block, the probability or score is the heaviest typographic element. Labels describe it in Slate; they never compete with it.

## Layout

- **Container:** centered, max 1400px, side padding 16px on phones and 24px from the `sm` breakpoint up.
- **Rhythm:** a 4px base. Inside cards, content groups sit 8–12px apart; cards in a grid sit 16px apart; page sections stand 32px apart.
- **Grids:** game cards run 1 column on phones, 2 at `sm`, 3–4 on desktop. The sport home pairs a two-thirds featured-matchup card with a one-third "Most confident" list.
- **Phone-first:** horizontal snap carousels replace grids on phones (with matching scroll padding so the first card lines up with its heading). A fixed bottom tab bar (five items) respects the safe-area inset; the header compresses to logo, search icon, language and theme.
- **Navigation:** a sticky header with search, then a sport row (Trending, Basketball, Football, Soccer) and that sport's sub-navigation (Today, Tomorrow, Upcoming, Results, Standings, Teams, Value, Accuracy).
- **Breakpoints:** Tailwind defaults (sm 640px, md 768px, lg 1024px, xl 1280px). The bottom tab bar hides at `md`.

## Elevation & Depth

Mostly flat, with tonal layering. Depth comes from neutral steps (Paper → Mist → Mist Deep) and hairline borders, plus one barely-there card shadow that keeps cards from dissolving into the page.

**Shadow Vocabulary:**
- **card** (`0 1px 2px rgb(16 24 40 / 0.04), 0 1px 3px rgb(16 24 40 / 0.06)` light; `0 1px 2px rgb(0 0 0 / 0.3)` dark): Every card and the active segment of a segmented control.
- **floating** (Tailwind `shadow-lg`/`shadow-md`): Only on things that float above content: the back-to-top button, carousel arrows and the floating combo button.

The sticky header and bottom tab bar use a near-opaque background (95%) with a light backdrop blur so content passing underneath stays legible. That's a functional effect, not glass decoration.

### Named Rules
**The Hairline Rule.** Separate with a 1px Hairline border or a neutral step, never a heavy shadow, a colored side stripe or a glow. A card's border may turn Logo Blue at 40% on hover; that's its only color change.

## Shapes

Soft, consistent rounding that steps up with the size of the element:
- **Gently rounded** (4px): Tiny tags and inline badges.
- **Rounded** (8px): Nav pills, probability badges, segmented options, small buttons.
- **Softly rounded** (12px): Primary buttons, inputs, segmented-control tracks, inner panels.
- **Card-rounded** (16px): All cards and large panels.
- **Fully round** (9999px): Chips, status pills, avatars and logo frames, and progress or probability bars.

Team and club logos sit in white rounded frames with a hairline border, so every crest reads the same on both themes.

## Components

### Buttons
Solid and direct, like a scoreboard key.
- **Primary:** Logo Blue fill, white Label text, 12px radius, 8px × 16px padding. Hover darkens to Logo Blue, Deep (lightens in dark mode). Never fade on hover. Focus: a 2px Logo Blue outline at a 2px offset.
- **Secondary:** Paper background, Hairline border, Ink text; hover fills Mist.
- **Stepper** (line explorer −/+): square Paper buttons with Hairline borders flanking a Mist value field.

### Chips
Quick jump-links and filters ("24 games today", "Combo grader", league filters): fully round, Hairline border, Paper fill, Slate Label text with a 14px line icon. Hover turns the text Ink and lifts the chip 1px. The live chip uses the Loss Red tint with a pulsing dot.

### Navigation pills
Sport and section tabs in the header: 8px radius, 6px × 12px padding, Slate text; active is Mist with Ink text. Sport pills lead with a line icon (basketball, football, soccer).

### Segmented control
For switching views in place (Final margin / Total points, Spread / Total / Player, competition tabs): a Mist track with 4px padding and 12px radius; the active segment is Paper with the card shadow and Ink text.

### Cards
The universal container: Paper (Night Surface in dark), Hairline border, 16px radius, card shadow, 16–24px padding. Game cards stack a meta row (league · stage · time), two team rows with probability badges, a probability bar, a one-line reason and a footer (projection · freshness).

### Probability badge (signature)
The scoreboard digit: tabular bold numeral in a 52px-minimum pill. The favorite gets Logo Blue with white text; the other side gets Mist with Ink. It's paired with a two-tone probability bar (Logo Blue against Mist Deep).

### Status tags
Small Label-weight text with a glyph: "✓ Pick right" in Win Green, "✕ Pick wrong" in Loss Red, "Edge holds" / "Not proven" as tinted pills. Outcome color only.

### Icons
PolyPicker's own line icon set (`web/components/icons.tsx`): 24-unit grid, 2px round stroke, `currentColor`, usually 13–16px. Emoji are never used as icons; country flags on competitions are content and stay.

### Notices
Responsible-gambling and disclaimer panels: Caution Amber tint background, Caution Amber text, 12px radius, full width above the content they qualify. They're never dismissible on value pages.

## Do's and Don'ts

### Do:
- **Do** make the probability or score the boldest element in its block, set in tabular numerals.
- **Do** use Logo Blue (#1a63e6; #5b97ff for dark-mode text) only for the pick, the primary action and the current selection.
- **Do** reserve Win Green, Loss Red and Caution Amber for real outcomes, live states and caution.
- **Do** separate surfaces with Hairline borders (#e4e7ee / #262d3a) and neutral steps, plus the single card shadow.
- **Do** use the line icon set for every icon, at the text's color.
- **Do** keep secondary text at Slate or Slate Faint and verify 4.5:1 contrast in both themes.
- **Do** put context like "league · season" in a muted line under the heading.

### Don't:
- **Don't** add violet or purple, gradients, gradient text or glass cards (generic AI SaaS).
- **Don't** use emoji as icons, or uppercase accent "eyebrow" labels above headings.
- **Don't** fade buttons or rows on hover (`opacity`); change color or background instead.
- **Don't** dump unformatted tables, shrink text below 11px or stack ads and filler around the numbers (cluttered stats site).
- **Don't** add a colored stripe down one side of a card, or a glow behind anything.
- **Don't** introduce a second font family for display or "data" flavor.
- **Don't** animate for decoration: motion is limited to the 120–180ms page fade, hover color changes and live-state pulses, and all of it respects reduced motion.
