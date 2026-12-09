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
- **Embedded media**: size embedded raster assets to **~2× their rendered CSS
  slot** for Retina sharpness (for example, a 400px card slot at ~800px, or a
  780px full-width diagram at ~1560px) while downscaling raw 4K photos before
  inlining as `data:` URIs so the single HTML file stays crisp and lean.
- **Adaptive-height preview hosts**: when delivering to an auto-sizing
  embedded preview host (such as `html_preview`), avoid sizing root
  containers or main stages with viewport height units (`vh`, `dvh`, `svh`),
  which trigger resize feedback loops. Use natural content height or an
  explicit pixel height instead.
- **Restyling existing interactive pages**: preserve every existing status
  region, control, and data field binding; verify functional parity alongside
  the visual self-check.
- **Screenshots & static export**:
  - When exporting static PNGs or article figures from HTML, render with
    `device_scale_factor >= 2` (2×–3× recommended for Retina displays) — never
    reuse 1× `html_preview` captures as final deliverable PNGs.
  - Add `data-pvl-static` (or `.pvl-static`) on `<html>` or the export root so
    `.pvl-reveal*` entrance animations settle immediately instead of capturing
    half-transparent mid-fade frames.
  - When recording stepped GIFs, hold each beat and the final settled frame for
    `>= 3–5s` so readers can absorb the state.
  - Measure the real 390px layout via an iframe probe or devtools device mode:
    macOS headless Chrome clamps windows to >= 500px, so a direct 390px window
    screenshot reports the clamped width.
- **Specimens**: `assets/snippets/` and `assets/examples/` are Web specimens:
  look at them for the hand; copy structure and classes, replace content. On
  other carriers reproduce the parameters from `02-components.md` in that
  platform's idiom.
