# Motion Inspiration & Choreography (Optional Reference)

Use this page as a lightweight natural-language menu of visual motion ideas.
Nothing here is a mandatory API or checklist—author scenes directly in native
HTML, SVG, Canvas, and CSS to serve the story.

## The Only Hard Rule: Stateless Determinism

Compute every transform, opacity, clip path, SVG dash offset, and particle
position purely from `seconds` passed to `seek(seconds, settled)`:

- Never use `Date.now()`, `Math.random()`, `requestAnimationFrame`, or CSS
  autoplay loops (`animation: ... infinite`).
- Forward and reverse `seek()` must reproduce pixel-identical frames.

## 15 Lightweight Motion Ideas (Pick Only What Fits)

1. **Grounded spring arrival**: settle entering pieces in `~300–550 ms` from
   around `scale(0.95)` with a short travel—never pop out of `scale(0)`.
2. **Tactile container impact**: when a card, token, or packet lands inside a
   buffer or box, give the container a brief volume-preserving squash and
   rebound.
3. **Tabular rolling digits**: for changing latency, token counts, or metrics,
   roll only the digit columns that actually change in monospace
   `tabular-nums`.
4. **Path pulse flow**: send an ink dot or dashed pulse along the actual SVG
   connector between nodes so viewers trace data or control flow directly.
5. **Inline living sentence**: push words apart smoothly inside a headline or
   sentence to insert a live chip, constraint, or modifier in place.
6. **Virtual camera focus**: push in on a single detail (a word being split, a
   code line, a queue), then pull back to reveal the surrounding system.
7. **Magic Move (preferred scene transition)**: glide, scale, and re-anchor
   a shared hero object smoothly from its role in the current scene into its
   new position in the next scene while retiring old context slightly faster
   and bringing in new context—like Keynote Magic Move. Prefer this over
   flashing full-screen wipes, dark bars, or blank fade-outs.
8. **Shared-element expansion**: morph a small badge, token, or thumbnail
   directly into its expanded detail card or code slice without a hard cut.
9. **Stacked depth deck**: stack sequential events with newest in front and
   older cards receding in scale/opacity, expanding cleanly when inspected.
10. **X-Ray inspection window**: sweep a clean clip/mask aperture across a
    surface UI to expose the underlying execution stack or raw numbers beneath.
11. **Smooth shape morph**: interpolate a single SVG contour, icon, or waveform
    between states instead of cross-fading two static drawings.
12. **Restrained completion burst**: on a genuine pass or lock-in cue, emit
    6–12 deterministic micro-particles that dissipate cleanly within `~350 ms`.
13. **Split-flap / decode flip**: flip a version, mode, or status badge with a
    crisp card turn or seeded character settle.
14. **Velocity-aligned stretch**: stretch fast diagonal travelers slightly
    along their motion vector while keeping inner labels upright.
15. **Concrete physical props & secondary lag**: stage real metaphors (an open
    dictionary, a printed receipt, a gate frame, a handwritten sticky note, or
    a hand-drawn character) with secondary parts trailing `30–50 ms` behind.

## Practical Rhythm & Staging Hygiene

- **No empty opening stage**: put a visual anchor or opening stroke on screen
  at `t = 0` of every scene so the viewer never stares at a 2-second blank
  canvas waiting for the first cue.
- **Keep connectors behind nodes**: mount SVG connector layers before cards (or
  with lower `z-index`) so lines never slice across card faces.
- **Keep captions readable and free**: place word-synced captions wherever each
  scene reads best (not locked to a fixed bottom box), give the line container
  explicit width/flex alignment so text never collapses vertically, and clear
  exiting beats slightly faster (`~200–280 ms`) than entrances.
- **Avoid decorative gimmicks**: skip fake shimmer skeletons on static reveals
  and keep SVG Gooey off crisp technical diagrams or whiteboards.
