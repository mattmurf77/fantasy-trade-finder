# Feature Scope — Home tiles tidy: one value line on the playoff card, the move alone on Next move

**Date:** 2026-11-28
**Entry point:** direct ask (the owner, from a screenshot of Home at phone width, through the main session)
**Builder:** builder subagent on `fix/home-tiles-tidy` (cut from `origin/main` `a8c32618`)
**Operator sign-off on waivers:** none needed (no waivers)
**Decision:** [D-289](../../../living-memory/DECISIONS.md)

The owner's words:

> "The first row is clunky. The two values: projected playoff chance and projected draft pick should be aligned/centered on the same row. 'Likely 1.01-1.02' label can be dropped."

> "The next move tile should just list the suggested move with an 'i' icon that tells the user why we're suggesting the move (increases chances of landing pick 1.01)"

## What changes

**Playoff card** (`mobile/src/components/home/HomePlayoffBanner.tsx`, block branch, flag `league.direction_card`):

- The "likely 1.01–1.02" note under the projected pick (`home.playoff.pick.range`), its ", likely …" in the pick's VoiceOver label, and the info sentence "Likely range: …" (`home.playoff.pick.range.explanation`) are gone. `utils/homePlayoffBanner` no longer passes the pick odds through (`pickRange`). `utils/pickRange` stays: the Standings open team still uses it.
- **Cause of the ragged row, found by rendering the real component** (react-native-web, below): each value line is a 40pt `flexWrap: 'wrap'` row with `alignItems: 'center'`. In a wrapping row, Yoga (and react-native-web) packs the line at the top (`alignContent` defaults to `flex-start`), so `alignItems` only centres within the line, not within the 40pt box. The percentage's line holds the 40pt info button, so it fills the box and the percentage is centred; the pick's line holds a 20pt value alone, so it sat at the top, 10pt above the percentage. The likely note did not cause it (it sits under the value line) and dropping it did not fix it; the 2026-11-22 alignment fix (`docs/plans/playoff-card-alignment/`) checked the style values, not a layout. The fix is one style: `figureLine` adds `alignContent: 'center'`. Both values are 14/20 Plex Mono Semi centred in the same 40pt box under labels of the same style, so they share one baseline; "View ›" and the info button are centred on the same box. Before / after renders: `data/review/home-tiles-tidy-2026-11-28/shots/before-fix-no-aligncontent-sell-short-375.png` and `sell-short-375.png`.

**Next move** (`mobile/src/components/home/HomeNextMove.tsx`, `utils/homeNextMove.ts`, `utils/homeNextMoveCopy.ts`, flag `league.next_move`):

- The line is the move only: "Sell D. Kincaid (TE)" / "Buy A. St. Brown (WR) from <team>".
- An info button beside it, the playoff card's toggle (info icon 16 chalk, 32 × 40, the same hit slop for a 44pt target, `accessibilityRole="button"`, `aria-expanded`, label "About next move"), opens one label / value row inside the card: the existing `StatRow` (label left in muted body-sm, value right in Plex Mono). The label is what the move changes, the value the change: "Projected pick · 1.02 → 1.01", else "Top-3 pick chance · 90% → 97%", else "Playoff chance · 55% → 63%" (the rule the line used before). "Projected pick" and "Playoff chance" are the playoff card's own labels (`utils/directionPagesCopy` `SUM.pick` / `SUM.playoff`).
- The info button is a `Pressable` nested inside the card's `Pressable`; React Native gives a touch to the innermost responder, so tapping it never runs "Find trades". The rest of the card still runs it.
- "Find trades ›" sits level with the move line, as "View ›" does on the card (top-aligned row, label-height spacer, a column as tall as the move line).
- VoiceOver reads the card as one button: "Next move. Sell D. Kincaid (TE). Projected pick, 1.02 → 1.01. Find trades for D. Kincaid." The reason is in the label whether or not the row is open.
- The no-move row (`NEXT_MOVE_NONE_COPY`, D-279) is unchanged: one line, no info button.

## Every new or changed string

| Id | String | Was |
|---|---|---|
| `NM-SELL` | Sell {short_name} ({position}) | `NM-SELL.pick` / `.top3` / `.playoff` sentences with ": projected pick {now} → {after}" etc. |
| `NM-BUY` | Buy {short_name} ({position}) | "… from {team}: playoff chance {now} → {after}" |
| `NM-WHY.top3` | Top-3 pick chance | new |
| `NM-WHY.change` | {now} → {after} | new |
| `NM-INFO` | About next move | new (mirrors "About playoff chance") |
| `NM-A11Y` | Next move. {line}. {why_label}, {why_value}. Find trades for {short_name}. | "Next move. {line}. Find trades for {short_name}." |
| (reused) | Projected pick, Playoff chance | `DIRECTION_COPY['SUM.pick']`, `['SUM.playoff']` |
| (removed) | likely {range}; "Likely range: where your pick lands in 8 of 10 simulated seasons where you miss the playoffs." | D-285 |

The D-278 scope's §7 table is updated to this (`docs/plans/home-next-move/scope.md`); `check-home-next-move.js` G1 compares the copy table with it both ways.

## 1. Analytics scope

- [x] **(b) Existing events cover it.** `home_tile_tapped {tile: 'next_move'}`, the hand-off's `finder_target_pinned` and `direction_card_shown` are unchanged. The info toggle on either tile records nothing, as the playoff card's toggle already did.

## 2. Schema & flag scope

- None. No table, flag, env var, route or server change. Mobile only; needs the next build.

## 3. Evidence scope

- [x] **Structural guards:**
  - `check-home-next-move.js` (92 checks, 76 at base): the move-only lines and the reason row for sell (pick, top-3, playoff) and buy; the spoken label; the copy table against the D-278 scope; the rendered card: the info button beside the move, its icon / size / slop / role / `aria-expanded` equal to the playoff card's, closed by default, its handler never calling the host, nested in the card's Pressable, one `StatRow` when open, a second tap closes; the move wraps and the info button and "Find trades ›" never shrink; "Find trades ›" level with the move line; the no-move row has no info button. K10 (the D-279 flag off equals build 199) now compares build 199 only where there is no move row, because D-289 changed the move row on purpose.
  - `check-home-playoff-banner.js` § J: no likely note or sentence for any run (owned / not, current / stale, info open), the util reads no pick odds, the pick's VoiceOver label, each figure is its label, its 40pt value line, then only its own notes.
  - `check-direction-card.js` M3: a wrapping value line must centre its content (`alignContent: 'center'`). Sabotage: removing it fails M3 in all four states (red, then restored).
- [x] **Render (react-native-web, not a device):** `data/review/home-tiles-tidy-2026-11-28/` (gitignored). `tools/` bundles the real `HomePlayoffBanner` and `HomeNextMove` with Metro (the app's own Expo config, platform web) and stubs only the session, the flags, the network and the unused half sheet; `tools/shoot.sh` renders five states at 375, 390 and 393 CSS px, info closed and open, in headless Chrome with the app's TTFs. A DOM check on the open page records the info tap ran no "Find trades" and a tap on the move did.
- [x] **Manual TestFlight checklist:** §6.
- `testID`s removed: `home.playoff.pick.range`, `home.playoff.pick.range.explanation`. Added: `home.next-move.line.row`, `home.next-move.explain`, `home.next-move.explanation`, `home.next-move.why`, `home.next-move.action.column`, `home.next-move.action.spacer`. `testid-lint.sh` OK (no flow references any of them).

## 4. Docs scope

| Doc | Updated? | Section / reason n/a |
|---|---|---|
| `docs/api-reference.md` | n/a | no route change |
| `living-memory/LLD.md` | n/a | no convention shift |
| `docs/architecture.md` / `living-memory/HLD.md` | n/a | no wiring change |
| `docs/cross-client-invariants.md` | n/a | no shared constant |
| `docs/glossary.md` | updated | "Likely pick (range)": no longer on Home |
| `DECISIONS.md` | updated | D-289 |
| `docs/plans/home-next-move/scope.md` | updated | what the user sees, §4, §5 testIDs, §7 strings, §9 checklist |
| `CLAUDE.md` index files | updated | `mobile/src/components/CLAUDE.md` (HomeNextMove), `mobile/src/utils/CLAUDE.md` (`homeNextMove`, `pickRange`), `mobile/tests/README.md` |

## 5. Ship gate declaration

- CI green on the pushed sha (`tsc --noEmit`, testid-lint, backend tests).
- Evidence in `living-memory/TEST_LEDGER.md` (2026-11-28).
- TestFlight verification: §6, by the operator. Express lane: no.

## 6. Manual TestFlight checklist (375, 390 and 393 pt; default text size, then the largest)

1. Home with a Sleeper league whose card shows "Playoff chance" and "Projected pick". **Expect:** the two labels on one line; the percentage, its info icon, the pick and "View ›" on one line at the same height. No "likely" note under the pick.
2. Tap the card's info icon. **Expect:** the playoff chance and projected pick sentences; no "Likely range" sentence.
3. A forecast that is not current. **Expect:** values still level; "last saved" under each value; "owned by …" under the pick when another team owns it.
4. A team with no projected pick. **Expect:** the percentage and "View ›" level, no empty pick column.
5. Next move with a sell. **Expect:** "Sell <name> (<pos>)" with an info icon beside it and "Find trades ›" level with it; no figure on the line. Tap the info icon: Find a Trade does NOT open; one row "Projected pick" left, "A → B" right in the number font. Tap again: it closes. Tap the name: Find a Trade opens with that player on the give side.
6. Next move with a buy from a team with a long name. **Expect:** the line wraps beside the info icon and never runs under "Find trades ›"; the info row reads "Playoff chance · X% → Y%".
7. VoiceOver on the Next move card. **Expect:** one element: "Next move. <move>. <label>, <value>. Find trades for <name>." On the playoff card: no "likely" in the pick's label.
8. A no-move line ("No move to suggest right now"). **Expect:** no info icon, not tappable.
9. Largest text size. **Expect:** the pick may wrap under the playoff figure (allowed, H-10); nothing overlaps "Find trades ›".
