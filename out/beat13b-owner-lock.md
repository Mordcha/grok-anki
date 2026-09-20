# Beat 13b — FIX PASS (2026-09-20)

SoT: https://app.notion.com/p/3e19edbe455280569987d579b0c5669d
Lineage: 8d39e88 / ceb3356. Owner liked Beat 13; no Ship freeze.

## Nine fixes
1. Menubar: checkmark toggles on top, divider, then alpha Collection/Export/Lesson/This deck (+ other non-toggles).
2. Subdeck blue jump: update Report AND navigate Anki to that deck overview (`decks.select` + overview).
3. PDF pie legend: include counts e.g. Mature (1,250).
4. Graph section headers H3→H2 (Card counts / stability / etc.).
5. Deck/subdeck breakdown: add missing header.
6. D/S key muted under header + spacing `D 9.4  S 0.1d`.
7. Apply 4–6 to Collection view too.
8. Teal Collection button → Anki decks list screen.
9. Tags: distinct-color jump → Browser search for that tag only.

## Locks
No note/field writes; Lesson PATH_CLIPBOARD_BARE; no ?q= fronts; don’t regress Beat 12/13 graphs/PDF/sign-in/teal #2d5a52.
