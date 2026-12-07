# Web instance & single-file HTML

A standalone single-file `.html` page is the default deliverable.
`assets/base.css` is the worked Web instance of the vocabulary in
`02-components.md`, providing every token and component as CSS custom
properties and classes.

- **Self-contained by default**: inline `assets/base.css` in a `<style>`
  block, keep scripts and inline SVGs in the same file, and compose page rules
  with the existing `--pvl-*` tokens. Split into separate files or integrate
  into an existing stylesheet only when the reader asks or the host codebase
  needs it. A new reusable component joins `base.css` with a version bump.
- **Offline fonts**: For every single-file HTML output, replace both relative
  `@font-face` URLs with `data:font/woff2;base64,...` URIs from
  `assets/fonts/lxgw-wenkai-lite-*.woff2` (SIL OFL, ~1.1 MB encoded). macOS
  ships HanziPen SC for display. Body text uses LXGW WenKai, which macOS
  does not ship. The inline subsets preserve the reading face offline and
  avoid an unintended fallback to system Kaiti SC.
- **Embedded media**: downscale and compress images or other binary assets to
  fit their rendered viewport slot (for example, sizing a card or partial-width
  image around ~600–800 px rather than embedding raw 4K sources) before
  inlining as `data:` URIs, keeping the single HTML file lean.
- **Adaptive-height preview hosts**: when delivering to an auto-sizing
  embedded preview host (such as `html_preview`), avoid sizing root
  containers or main stages with viewport height units (`vh`, `dvh`, `svh`),
  which trigger resize feedback loops. Use natural content height or an
  explicit pixel height instead.
- **Restyling existing interactive pages**: preserve every existing status
  region, control, and data field binding; verify functional parity alongside
  the visual self-check.
- **Screenshots**: any headless browser works. Measure the real 390px layout
  (an iframe probe or devtools device mode): macOS headless Chrome clamps
  windows to >= 500px, so a direct 390px screenshot reports the clamped width.
- **Specimens**: `assets/snippets/` and `assets/examples/` are Web specimens:
  look at them for the hand; copy structure and classes, replace content. On
  other carriers reproduce the parameters from `02-components.md` in that
  platform's idiom.
