# PLAN gate — Group 13 "Error capture" (T-229..T-238), maker plan gate

**Asked:** 2026-11-25 · **Owner:** Umesh · Artifacts: `docs/intent.md` (O28-O31), `docs/spec.md` (R106-R118), `docs/plan.md` ("Group 13 build units"). Built on D-155 (priority 3). Survey: `.work/plan-d155/error-capture-inventory.md` (private scratch). Contract `qa/contracts/error-capture.md` is written by `/checker` after this gate.

## What Group 13 will build (plain language)
Every error a person or the browser can see is tracked, on crawls and on case runs alike. Frontend: console errors, uncaught exceptions, failed requests, CSP and mixed content, WebSocket errors, crashes and timeouts. Backend as the browser sees it: every API call with method, URL, status and time; 4xx and 5xx; a 200 whose body carries an error; leaked stack traces; 401 and 403; slow responses. On screen: error text, toasts, alerts, blank pages, spinners that never clear, dead controls, broken links and images. All of it lands in one list per crawl and per run, per screen, with screenshot, console text and request URL and status, and feeds the Group 12 report rows. A signal a path cannot observe reads "not observed", never zero. Each signal has a fixture page and a test.

## Not built here
Accessibility checks (not in the approved list), the Cloud Run setting change and any mailbox read (each needs its own dry run and yes, D-155). D-155 authorizes no code file: a unit that needs a new file waits for a decision entry naming it.

## User types
`dev` (crawl or run error list to the failing screen with its evidence, 3 steps), `tester` (report to the error list to the screenshot), `lead` (counts per signal class and what was not observed, 2 steps).

## Assumptions the docs builder made (the owner's words do not state them)
- Task ids T-229..T-238, the ten-unit split and the three-lane ownership order are the builder's, derived from the ranked gaps of the survey.
- Thresholds (spinner wait, slow-response limit, link budget per screen) are proposals for the contract; Umesh may set other values.
- "Maximum possible" is read as the signals of the approved plan's table; accessibility and non-first-party response capture are held, not refused.

## Answer
Approved -- Umesh, 2026-11-25 (chat), recorded as D-155.

Answered: 2026-11-25 — intent APPROVED (O28-O31: frontend, backend, DOM and visible errors, one list) — Umesh, chat; D-155 What 3 (`Approved-by: Umesh (chat 2026-11-25, plan approved; verbatim quotes above)`): "BFS अभी end-to-end नहीं रन हो रहा, तो ये सब रन होना चाहिए। प्रॉपर रिपोर्टिंग होनी चाहिए और डॉम और उससे तेरे को जो भी मतलब के सारे एरर्स ट्रैक होने चाहिए। बैकएंड फ्रंट एंड सारे जितने मैक्सिमम पॉसिबल है।"
Answered: 2026-11-25 — spec APPROVED (R106-R118, the signals of the plan's Lane 3 table) — Umesh, chat; D-155: "build plan keeping all these along with the priority", then approval of the plan text
Answered: 2026-11-25 — plan APPROVED (units T-229..T-238, priority 3, waves 2 and 3 of the D-155 plan) — Umesh, chat; D-155 (`Approved-by: Umesh (chat 2026-11-25, plan approved; verbatim quotes above)`)
