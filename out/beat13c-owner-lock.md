# Beat 13c — FIX PASS (2026-09-20)

SoT: https://app.notion.com/p/3e19edbe455280f39a27d1db96241075
Prior tip: b4337a3 / 25ed7be. Owner Anki closed for Desktop prove.

## Six fixes (LOCK)
1. Pie legend under chart: restore prior muted font color. Dock labels WITHOUT counts; PDF legend WITH counts only. Do NOT change section header/divider.
2. D/S: `D9.4  S0.1d` — NO space between letter and number (fix 13b 7b regression).
3. After PDF export save: do NOT auto-close/minimize Anki; leave window as user had it.
4. Nav back/forward: larger hit target + visible border + rounded corners.
5. Window refocus/unminimize must NOT auto-refresh Report or reset scroll to top. (`visibilityChanged` → no `refresh()`).
6. Export/This deck/Collection/Lesson: fixed max width, centered in row when dock widens — no stretch-to-fill.

## Locks
No note writes; PATH_CLIPBOARD_BARE; teal #2d5a52; don’t regress 12/13b graphs/MENU_SEPARATOR.
