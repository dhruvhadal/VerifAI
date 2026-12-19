# VerifAI interface update

Start with Start-VerifAI.cmd as described in README.md. Open http://127.0.0.1:8787/#dashboard and choose English, हिन्दी or मराठी from the header.

## Changed files

| Path | Change |
| --- | --- |
| static/index.html | Startup overlay with the original VerifAI artwork, progress line and status |
| static/main.js | Route checks, completion handling, filter navigation, form validation, startup timeout and reduced motion |
| static/views.js | Header selector, interactive statistics, stable filter values and date markup |
| static/report.js | Preserve filenames, avoid repeating the first finding, show separate track tabs only for video |

## New files

- static/upgrade.css adds CSS perspective, a light sweep, depth, responsive spacing and reduced-motion rules.
- static/i18n.js applies translated text and accessible labels to existing and newly inserted elements. It keeps original text in a WeakMap so switching languages preserves input and player state. English source messages are the keys and the fallback. Dates use the browser's locale formatting. The preference stays in localStorage under verifai.locale.
- static/locales/hi.js and static/locales/mr.js each contain 364 messages. Add matching keys to both for new copy. Register dynamic templates in i18n.js and test both translations.
- UI-UPDATE.md records the release.

No new dependencies. The existing GIF is shared by the header and splash. The entrance uses CSS transforms and lighting. The overlay starts fading after 3 seconds and has a separate CSS fallback after 4.1 seconds. Internal navigation skips it. Reduced motion uses still branding and a brief static intro by default.

## Navigation

Analysis completion previously could pull a user away from another screen. Completion now checks the initiating page and keeps other reports separate from the newly finished job. Sign-out only leaves pages that require the cleared results. Controls handle their own events. Overview buttons filter History by the same finding names used to calculate the counts. Invalid hashes show a recovery page. Use hash routes such as /#history, not /history. Local reports intentionally expire on refresh. Saving a private summary is optional.

## Checks and limits

- Browser checks covered 320, 360, 390, 768 and 1440 pixel widths across representative flows, sidebar pages, mobile drawer, filtered history, invalid routes, refresh, back and forward, language persistence, registration validation, image analysis, file details and print navigation. No browser warnings or errors were recorded.
- Reduced motion was enabled in the test browser. Startup cleanup and still artwork were checked. Normal-motion appearance needs visual review on a device with animations enabled.
- All 11 backend unit tests passed. FastAPI's test client emitted a dependency deprecation warning. Live account writes, every possible server error, new audio/video uploads and physical printing were not re-tested in this pass.
- Machine-readable JSON stays in its existing format. Unknown service messages fall back to source text. UI language does not change spoken-language detection, model weights, cutoffs or accuracy.