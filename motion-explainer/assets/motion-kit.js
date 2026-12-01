// Motion Explainer Shared Deterministic Motion Kit (inlined via motion-explainer-kit placeholder)
(function initMotionKit(global) {
  'use strict';

  const STAGE_WIDTH = 1280;
  const STAGE_HEIGHT = 720;

  function clamp(value, min = 0, max = 1) {
    if (!Number.isFinite(value)) return min;
    return Math.max(min, Math.min(max, value));
  }

  function mix(a, b, t) {
    return a + (b - a) * t;
  }

  function easeOutCubic(t) {
    const x = clamp(t);
    return 1 - (1 - x) ** 3;
  }

  function easeInOutCubic(t) {
    const x = clamp(t);
    return x < 0.5 ? 4 * x * x * x : 1 - ((-2 * x + 2) ** 3) / 2;
  }

  function element(tag, className, text) {
    const node = document.createElement(tag);
    if (className) node.className = className;
    if (text !== undefined) node.textContent = text;
    return node;
  }

  /**
   * Closed-form harmonic spring (underdamped, critically damped, or overdamped).
   * Pure function of elapsed `age` in seconds; safe for forward and reverse seek().
   */
  function springState(age, options = {}) {
    const {
      stiffness = 220,
      damping = 18,
      mass = 1,
      velocity = 0,
      from = 0,
      to = 1,
      settled = false,
      restDelta = 1e-4,
    } = options;
    const span = to - from;
    if (settled) return { value: to, velocity: 0, done: true };
    if (!Number.isFinite(age) || age <= 0) return { value: from, velocity, done: false };
    if (span === 0) return { value: to, velocity: 0, done: true };

    const k = Math.max(1e-3, stiffness);
    const m = Math.max(1e-3, mass);
    const c = Math.max(0, damping);
    const w0 = Math.sqrt(k / m);
    const zeta = c / (2 * Math.sqrt(k * m));
    const x0 = -1;
    const v0 = velocity / span;

    let x;
    let dx;
    if (zeta < 1 - 1e-6) {
      const wd = w0 * Math.sqrt(1 - zeta * zeta);
      const decay = Math.exp(-zeta * w0 * age);
      if (decay < restDelta) return { value: to, velocity: 0, done: true };
      const cos = Math.cos(wd * age);
      const sin = Math.sin(wd * age);
      const b = (v0 + zeta * w0 * x0) / wd;
      x = decay * (x0 * cos + b * sin);
      dx = decay * ((-zeta * w0 * x0 + wd * b) * cos - (zeta * w0 * b + wd * x0) * sin);
    } else if (zeta <= 1 + 1e-6) {
      const decay = Math.exp(-w0 * age);
      if (decay * (1 + w0 * age) < restDelta) return { value: to, velocity: 0, done: true };
      const b = v0 + w0 * x0;
      x = decay * (x0 + b * age);
      dx = decay * (b - w0 * (x0 + b * age));
    } else {
      const root = Math.sqrt(zeta * zeta - 1);
      const r1 = -w0 * (zeta - root);
      const r2 = -w0 * (zeta + root);
      const c1 = (v0 - r2 * x0) / (r1 - r2);
      const c2 = x0 - c1;
      const e1 = Math.exp(r1 * age);
      const e2 = Math.exp(r2 * age);
      x = c1 * e1 + c2 * e2;
      dx = c1 * r1 * e1 + c2 * r2 * e2;
      if (Math.abs(x) < restDelta && Math.abs(dx) < restDelta) {
        return { value: to, velocity: 0, done: true };
      }
    }

    const progress = 1 + x;
    return { value: from + span * progress, velocity: span * dx, done: false };
  }

  function spring(age, options = {}) {
    return springState(age, options).value;
  }

  /**
   * Volume-preserving impact squash-and-stretch recoil.
   */
  function impact(age, options = {}) {
    const {
      intensity = 0.22,
      frequency = 16,
      damping = 7.5,
      axis = 'y',
      offset = 8,
      settled = false,
    } = options;
    if (settled || !Number.isFinite(age) || age <= 0) {
      return { scaleX: 1, scaleY: 1, offsetX: 0, offsetY: 0, energy: 0, transform: 'scale(1, 1)' };
    }
    const env = Math.exp(-damping * age);
    if (env < 1e-4) {
      return { scaleX: 1, scaleY: 1, offsetX: 0, offsetY: 0, energy: 0, transform: 'scale(1, 1)' };
    }
    const amp = clamp(intensity, 0, 0.48);
    const wave = amp * env * Math.sin(frequency * age);
    let scaleX = 1;
    let scaleY = 1;
    let offsetX = 0;
    let offsetY = 0;
    if (axis === 'x') {
      scaleX = clamp(1 - wave, 0.55, 1.55);
      scaleY = 1 / scaleX;
      offsetX = wave * offset;
    } else {
      scaleY = clamp(1 - wave, 0.55, 1.55);
      scaleX = 1 / scaleY;
      offsetY = wave * offset;
    }
    return {
      scaleX,
      scaleY,
      offsetX,
      offsetY,
      energy: Math.abs(wave),
      transform: `translate(${offsetX.toFixed(2)}px, ${offsetY.toFixed(2)}px) scale(${scaleX.toFixed(4)}, ${scaleY.toFixed(4)})`,
    };
  }

  /**
   * Velocity-aligned directional smear / capsule stretch.
   */
  function smear(vx, vy, options = {}) {
    const {
      strength = 0.00045,
      maxStretch = 0.55,
      settled = false,
    } = options;
    const speed = settled || !Number.isFinite(vx) || !Number.isFinite(vy) ? 0 : Math.hypot(vx, vy);
    if (speed < 1e-3) {
      return { angle: 0, stretch: 1, squash: 1, speed: 0, transform: '', capsuleTransform: '' };
    }
    const amount = Math.min(Math.max(0, maxStretch), speed * Math.max(0, strength));
    const stretch = 1 + amount;
    const squash = 1 / Math.sqrt(stretch);
    const angle = Math.atan2(vy, vx) * (180 / Math.PI);
    const a = angle.toFixed(2);
    const sx = stretch.toFixed(4);
    const sy = squash.toFixed(4);
    return {
      angle,
      stretch,
      squash,
      speed,
      transform: `rotate(${a}deg) scale(${sx}, ${sy}) rotate(${(-angle).toFixed(2)}deg)`,
      capsuleTransform: `rotate(${a}deg) scale(${sx}, ${sy})`,
    };
  }

  /**
   * 2.5D orthographic spherical eye/gaze projection (opt-in vitality for any subject).
   */
  function sphereEyes(yaw = 0, pitch = 0, options = {}) {
    const {
      radius = 40,
      eyeSpacing = 22,
      eyeY = -4,
      maxAngle = 55,
      radians = false,
    } = options;
    const toRad = radians ? 1 : Math.PI / 180;
    const limit = maxAngle * toRad;
    const theta = clamp(yaw * toRad, -limit, limit);
    const phi = clamp(pitch * toRad, -limit * 0.75, limit * 0.75);
    const delta = Math.asin(clamp(eyeSpacing / (2 * Math.max(1, radius)), 0, 0.85));
    const phiBase = Math.asin(clamp(eyeY / Math.max(1, radius), -0.7, 0.7));
    const phiTotal = clamp(phiBase + phi, -Math.PI * 0.45, Math.PI * 0.45);

    function project(angleOffset) {
      const alpha = theta + angleOffset;
      const cosPhi = Math.cos(phiTotal);
      const x = radius * cosPhi * Math.sin(alpha);
      const y = radius * Math.sin(phiTotal);
      const z = cosPhi * Math.cos(alpha);
      return {
        x,
        y,
        z,
        scaleX: Math.max(0.2, Math.cos(alpha)),
        scaleY: Math.max(0.35, Math.cos(phiTotal)),
        visible: z > 0.05,
      };
    }

    return {
      left: project(-delta),
      right: project(delta),
      center: {
        x: radius * Math.cos(phi) * Math.sin(theta),
        y: radius * Math.sin(phi),
        z: Math.cos(phi) * Math.cos(theta),
      },
    };
  }

  /**
   * Living-sentence inline elastic slot expansion that pushes sibling words apart.
   */
  function inlineSlot(age, options = {}) {
    const {
      targetWidth = 120,
      pad = 0,
      duration = 0.45,
      stiffness = 240,
      damping = 19,
      settled = false,
    } = options;
    const raw = settled ? 1 : (age <= 0 ? 0 : spring(age, { stiffness, damping, settled: false }));
    const width = Math.max(0, raw * (targetWidth + pad));
    const opacity = settled ? 1 : clamp(age / Math.max(0.05, duration * 0.45));
    const scale = Math.max(0.01, raw);
    return {
      progress: raw,
      width,
      opacity,
      scale,
      style: {
        width: `${width.toFixed(2)}px`,
        opacity: opacity.toFixed(3),
        transform: `scale(${scale.toFixed(4)})`,
      },
    };
  }

  /**
   * Directional CSS clip-path mask wipe for in-place content swaps.
   */
  function wipeClip(age, options = {}) {
    const {
      duration = 0.42,
      direction = 'left-to-right',
      ease = easeInOutCubic,
      settled = false,
    } = options;
    const p = settled ? 1 : ease(clamp(age / Math.max(1e-3, duration)));
    const rem = ((1 - p) * 100).toFixed(2);
    const done = (p * 100).toFixed(2);
    let incomingClip;
    let outgoingClip;
    if (direction === 'right-to-left') {
      incomingClip = `inset(0 0 0 ${rem}%)`;
      outgoingClip = `inset(0 ${done}% 0 0)`;
    } else if (direction === 'top-to-bottom') {
      incomingClip = `inset(0 0 ${rem}% 0)`;
      outgoingClip = `inset(${done}% 0 0 0)`;
    } else if (direction === 'bottom-to-top') {
      incomingClip = `inset(${rem}% 0 0 0)`;
      outgoingClip = `inset(0 0 ${done}% 0)`;
    } else {
      incomingClip = `inset(0 ${rem}% 0 0)`;
      outgoingClip = `inset(0 0 0 ${done}%)`;
    }
    return { progress: p, clipPath: incomingClip, incomingClip, outgoingClip };
  }

  /**
   * Single-edge anchored pill / bubble morph (e.g. tool call or chat stream expansion).
   */
  function pillMorph(age, options = {}) {
    const {
      fromWidth = 48,
      toWidth = 280,
      fromHeight,
      toHeight,
      anchor = 'left',
      stiffness = 220,
      damping = 20,
      settled = false,
    } = options;
    const p = spring(age, { stiffness, damping, settled });
    const width = Math.max(1, mix(fromWidth, toWidth, p));
    const height = fromHeight !== undefined && toHeight !== undefined
      ? Math.max(1, mix(fromHeight, toHeight, p))
      : undefined;
    const contentOpacity = settled ? 1 : clamp((p - 0.35) / 0.55);
    const transformOrigin = anchor === 'right'
      ? 'right center'
      : anchor === 'center'
        ? 'center center'
        : 'left center';
    return { progress: p, width, height, contentOpacity, transformOrigin };
  }

  /**
   * Virtual 2D camera push/pan/rotate over a 1280x720 stage.
   */
  function camera(keyframes, seconds, options = {}) {
    const {
      stageWidth = STAGE_WIDTH,
      stageHeight = STAGE_HEIGHT,
      settled = false,
    } = options;
    const cx = stageWidth / 2;
    const cy = stageHeight / 2;
    const fallback = { x: cx, y: cy, zoom: 1, rotate: 0 };
    if (!Array.isArray(keyframes) || !keyframes.length) {
      return { ...fallback, transform: 'translate(0px, 0px) scale(1)', transformOrigin: '0 0' };
    }
    const frames = keyframes
      .map(kf => ({
        t: Number(kf.t ?? 0),
        x: kf.x ?? cx,
        y: kf.y ?? cy,
        zoom: kf.zoom ?? 1,
        rotate: kf.rotate ?? 0,
        ease: kf.ease,
        spring: kf.spring,
      }))
      .sort((a, b) => a.t - b.t);

    let state;
    if (seconds <= frames[0].t) {
      state = frames[0];
    } else if (seconds >= frames.at(-1).t) {
      state = frames.at(-1);
    } else {
      let idx = 0;
      for (let i = 0; i < frames.length - 1; i++) {
        if (seconds >= frames[i].t && seconds < frames[i + 1].t) {
          idx = i;
          break;
        }
      }
      const prev = frames[idx];
      const next = frames[idx + 1];
      if (settled) {
        state = prev;
      } else {
        const span = Math.max(1e-6, next.t - prev.t);
        const local = seconds - prev.t;
        const t = next.spring
          ? spring(local, typeof next.spring === 'object' ? { ...next.spring, settled: false } : {})
          : (next.ease || easeInOutCubic)(clamp(local / span));
        state = {
          x: mix(prev.x, next.x, t),
          y: mix(prev.y, next.y, t),
          zoom: Math.max(0.05, mix(prev.zoom, next.zoom, t)),
          rotate: mix(prev.rotate, next.rotate, t),
        };
      }
    }

    const rot = Math.abs(state.rotate) > 1e-4 ? ` rotate(${state.rotate.toFixed(3)}deg)` : '';
    const transform = `translate(${cx.toFixed(2)}px, ${cy.toFixed(2)}px) scale(${state.zoom.toFixed(4)})${rot} translate(${(-state.x).toFixed(2)}px, ${(-state.y).toFixed(2)}px)`;
    return {
      x: state.x,
      y: state.y,
      zoom: state.zoom,
      rotate: state.rotate,
      transform,
      transformOrigin: '0 0',
    };
  }

  /**
   * Deterministic blink & subtle breathing oscillation (zero Math.random()).
   */
  function deterministicBlink(seconds, options = {}) {
    const {
      interval = 3.6,
      blinkDuration = 0.14,
      seed = 0,
      doubleBlinkEvery = 3,
      breathPeriod = 2.8,
      settled = false,
    } = options;
    if (settled || !Number.isFinite(seconds)) {
      return { open: 1, scaleY: 1, closed: false, breath: 0, bobY: 0 };
    }
    const safeInterval = Math.max(0.5, interval);
    const dur = clamp(blinkDuration, 0.04, safeInterval * 0.4);
    const shifted = Math.max(0, seconds + seed);
    const cycle = Math.floor(shifted / safeInterval);
    const phase = shifted - cycle * safeInterval;
    const hash = Math.sin((cycle + 1 + seed * 13.37) * 78.233) * 43758.5453;
    const jitter = hash - Math.floor(hash);
    const firstStart = safeInterval * (0.28 + jitter * 0.44);

    function blinkEnvelope(start) {
      if (phase < start || phase > start + dur) return 1;
      const u = (phase - start) / dur;
      return 1 - 0.92 * Math.sin(u * Math.PI);
    }

    let open = blinkEnvelope(firstStart);
    if (doubleBlinkEvery > 0 && cycle % doubleBlinkEvery === 0) {
      const secondStart = firstStart + dur + 0.09;
      if (secondStart + dur < safeInterval) {
        open = Math.min(open, blinkEnvelope(secondStart));
      }
    }
    const breath = Math.sin((shifted / Math.max(0.2, breathPeriod)) * Math.PI * 2);
    return { open, scaleY: open, closed: open < 0.25, breath, bobY: breath * 2.5 };
  }

  function resolveNode(target, fallbackSelector) {
    if (target instanceof Element) return target;
    if (typeof target === 'string') return document.querySelector(target);
    return fallbackSelector ? document.querySelector(fallbackSelector) : null;
  }

  /**
   * Engineering shell encapsulating 1280x720 scaling, karaoke word-synced caption
   * pagination (sentence/punctuation priority + font-load reflow), progress bar,
   * and multi-page audit() overflow/clipping/caption-overlap guardrails.
   */
  /**
   * Subtle blur-and-scale state bridge (defaults to scale 0.95 -> 1, avoiding scale(0)).
   * Pure function of elapsed `age` in seconds; safe for forward and reverse seek().
   */
  function blurBridge(age, options = {}) {
    const {
      duration = 0.36,
      maxBlur = 4,
      fromScale = 0.95,
      toScale = 1,
      fromOpacity = 0,
      toOpacity = 1,
      offsetY = 6,
      ease = easeOutCubic,
      settled = false,
    } = options;
    const safeDur = Math.max(1e-3, duration);
    const p = settled ? 1 : ease(clamp((Number.isFinite(age) ? age : 0) / safeDur));
    const opacity = mix(fromOpacity, toOpacity, p);
    const scale = mix(fromScale, toScale, p);
    const blur = settled ? 0 : Math.max(0, mix(Math.max(0, maxBlur), 0, p));
    const y = (settled ? 0 : mix(offsetY, 0, p)) || 0;
    const filter = blur > 0.01 ? `blur(${blur.toFixed(2)}px)` : 'none';
    const transform = `translateY(${y.toFixed(2)}px) scale(${scale.toFixed(4)})`;
    return { progress: p, opacity, scale, blur, offsetY: y, filter, transform };
  }

  /**
   * Per-digit rolling odometer state that moves only changed columns in tabular monospace.
   * Pure function of (fromStr, toStr, progress); safe for forward and reverse seek().
   */
  function rollingDigits(fromStr, toStr, progress, options = {}) {
    const {
      settled = false,
      stagger = 0.08,
      direction = 'auto',
      ease = easeOutCubic,
      lineHeight = 1,
      padChar = ' ',
    } = options;
    const rawFrom = String(fromStr ?? '');
    const rawTo = String(toStr ?? '');
    const len = Math.max(rawFrom.length, rawTo.length);
    const fromPadded = rawFrom.padStart(len, padChar);
    const toPadded = rawTo.padStart(len, padChar);
    const p = settled ? 1 : clamp(progress);

    let dirSign = -1;
    if (direction === 'down') {
      dirSign = 1;
    } else if (direction === 'up') {
      dirSign = -1;
    } else {
      const nFrom = Number(rawFrom.replace(/[^0-9.-]/g, ''));
      const nTo = Number(rawTo.replace(/[^0-9.-]/g, ''));
      if (Number.isFinite(nFrom) && Number.isFinite(nTo) && nFrom !== nTo) {
        dirSign = nTo > nFrom ? -1 : 1;
      } else {
        dirSign = rawTo >= rawFrom ? -1 : 1;
      }
    }

    const changedIndices = [];
    for (let i = 0; i < len; i++) {
      if (fromPadded[i] !== toPadded[i]) changedIndices.push(i);
    }
    const changedCount = changedIndices.length;
    const totalStagger = Math.min(0.45, Math.max(0, stagger) * Math.max(0, changedCount - 1));
    const windowDur = Math.max(1e-3, 1 - totalStagger);

    const columns = [];
    for (let i = 0; i < len; i++) {
      const fromChar = fromPadded[i];
      const toChar = toPadded[i];
      const changed = fromChar !== toChar;
      let colProgress = 1;
      let offset = 0;
      if (changed) {
        const order = changedIndices.indexOf(i);
        const delay = changedCount > 1 ? (order * totalStagger) / (changedCount - 1) : 0;
        colProgress = settled ? 1 : ease(clamp((p - delay) / windowDur));
        offset = (colProgress * lineHeight * dirSign) || 0;
      }
      const displayChar = !changed || colProgress >= 0.5 ? toChar : fromChar;
      columns.push({
        index: i,
        fromChar,
        toChar,
        changed,
        progress: colProgress,
        offset,
        stripTransform: `translateY(${offset.toFixed(4)}em)`,
        fromOpacity: changed ? clamp(1 - colProgress * 1.15) : 1,
        toOpacity: changed ? clamp(colProgress * 1.15) : 1,
        displayChar,
      });
    }

    return {
      from: fromPadded,
      to: toPadded,
      progress: p,
      direction: dirSign < 0 ? 'up' : 'down',
      changedCount,
      columns,
      text: columns.map(c => c.displayChar).join(''),
    };
  }

  /**
   * Deterministic SVG <path> pulse state (single-direction or bidirectional animated beam).
   */
  function beamPath(seconds, options = {}) {
    const {
      pathLength = 240,
      pulseLength = 44,
      period = 1.6,
      phase = 0,
      direction = 'forward',
      settled = false,
      settledProgress = 1,
    } = options;
    const L = Math.max(1, Number.isFinite(pathLength) ? pathLength : 240);
    const pulse = clamp(Number.isFinite(pulseLength) ? pulseLength : 44, 1, L);
    const safePeriod = Math.max(0.05, Number.isFinite(period) ? period : 1.6);

    let progress;
    let activeDirection;
    if (settled) {
      progress = clamp(settledProgress, 0, 1);
      activeDirection = direction === 'reverse' ? 'reverse' : 'forward';
    } else {
      const t = (Number.isFinite(seconds) ? seconds : 0) + (Number.isFinite(phase) ? phase : 0);
      if (direction === 'bidirectional') {
        const cycle = safePeriod * 2;
        const local = ((t % cycle) + cycle) % cycle;
        if (local <= safePeriod) {
          progress = local / safePeriod;
          activeDirection = 'forward';
        } else {
          progress = 1 - (local - safePeriod) / safePeriod;
          activeDirection = 'reverse';
        }
      } else {
        const local = ((t % safePeriod) + safePeriod) % safePeriod;
        const u = local / safePeriod;
        if (direction === 'reverse') {
          progress = 1 - u;
          activeDirection = 'reverse';
        } else {
          progress = u;
          activeDirection = 'forward';
        }
      }
    }

    const totalTravel = L + pulse;
    const strokeDashoffset = pulse - progress * totalTravel;
    const strokeDasharray = `${pulse.toFixed(2)} ${totalTravel.toFixed(2)}`;
    const edgeFade = settled ? 1 : clamp(Math.min(progress, 1 - progress) * 8, 0, 1);
    return {
      progress,
      direction: activeDirection,
      pathLength: L,
      pulseLength: pulse,
      headPosition: progress * L,
      strokeDasharray,
      strokeDashoffset,
      opacity: edgeFade,
    };
  }

  /**
   * Sonner-style depth-stacked deck layout (index 0 = frontmost item).
   * Pure function of (index, count, expandedProgress); safe for forward and reverse seek().
   */
  function stackedDeck(index, count, expandedProgress, options = {}) {
    const {
      collapsedGap = 14,
      expandedGap = 86,
      scaleStep = 0.05,
      opacityStep = 0.14,
      maxVisible = 4,
      baseZIndex = 10,
      direction = 'up',
      settled = false,
      settledExpanded = 1,
    } = options;
    const safeCount = Math.max(1, Math.floor(Number.isFinite(count) ? count : 1));
    const idx = clamp(Math.floor(Number.isFinite(index) ? index : 0), 0, safeCount - 1);
    const p = settled ? clamp(settledExpanded, 0, 1) : clamp(expandedProgress, 0, 1);
    const dirSign = direction === 'down' ? 1 : -1;

    const collapsedY = dirSign * idx * collapsedGap;
    const expandedY = dirSign * idx * expandedGap;
    const collapsedScale = Math.max(0.7, 1 - idx * scaleStep);
    const collapsedOpacity = idx < maxVisible ? clamp(1 - idx * opacityStep, 0, 1) : 0;

    const translateY = mix(collapsedY, expandedY, p) || 0;
    const scale = mix(collapsedScale, 1, p);
    const opacity = mix(collapsedOpacity, 1, p);
    const zIndex = baseZIndex + (safeCount - idx);
    const visible = opacity > 0.01;
    const transform = `translateY(${translateY.toFixed(2)}px) scale(${scale.toFixed(4)})`;
    return {
      index: idx,
      count: safeCount,
      progress: p,
      translateY,
      scale,
      opacity,
      zIndex,
      visible,
      transform,
    };
  }

  function cleanZero(value) {
    if (!Number.isFinite(value) || Math.abs(value) < 1e-9) return 0;
    return value;
  }

  function formatCoord(value, precision = 2) {
    const fixed = cleanZero(value).toFixed(precision);
    return Number(fixed) === 0 ? (0).toFixed(precision) : fixed;
  }

  function normalizePoint(point) {
    if (Array.isArray(point)) {
      return [
        Number.isFinite(point[0]) ? point[0] : 0,
        Number.isFinite(point[1]) ? point[1] : 0,
      ];
    }
    if (point && typeof point === 'object') {
      return [
        Number.isFinite(point.x) ? point.x : 0,
        Number.isFinite(point.y) ? point.y : 0,
      ];
    }
    return [0, 0];
  }

  function deterministicHash(seed, index, channel) {
    let h = (
      Math.imul(seed | 0, 374761393)
      + Math.imul((index + 1) | 0, 668265263)
      + Math.imul((channel + 1) | 0, 2147483647)
    ) | 0;
    h = Math.imul(h ^ (h >>> 13), 1274126177);
    h = h ^ (h >>> 16);
    return (h >>> 0) / 4294967296;
  }

  /**
   * Isomorphic SVG path morph between two equal-length 2D point lists [[x, y], ...].
   * Emits smooth midpoint quadratic Bezier curves by default (or linear polylines).
   * Pure function of (pointsA, pointsB, progress); safe for forward/reverse seek() and settled=true.
   */
  function morphPath(pointsA, pointsB, progress, options = {}) {
    const {
      smooth = true,
      closed = false,
      precision = 2,
      ease = null,
      settled = false,
    } = options;
    const safePrecision = clamp(Math.floor(Number.isFinite(precision) ? precision : 2), 0, 6);
    const rawP = settled ? 1 : clamp(progress, 0, 1);
    const p = typeof ease === 'function' ? clamp(ease(rawP), 0, 1) : rawP;
    const isSmooth = Boolean(smooth);
    const isClosed = Boolean(closed);

    if (!Array.isArray(pointsA) || !Array.isArray(pointsB) || pointsA.length === 0 || pointsB.length === 0) {
      return { progress: p, d: '', points: [], count: 0, smooth: isSmooth, closed: isClosed };
    }

    const count = Math.min(pointsA.length, pointsB.length);
    const points = [];
    for (let i = 0; i < count; i++) {
      const a = normalizePoint(pointsA[i]);
      const b = normalizePoint(pointsB[i]);
      points.push([
        cleanZero(mix(a[0], b[0], p)),
        cleanZero(mix(a[1], b[1], p)),
      ]);
    }

    const ptStr = pt => `${formatCoord(pt[0], safePrecision)} ${formatCoord(pt[1], safePrecision)}`;
    let d = '';
    if (count === 1) {
      d = `M ${ptStr(points[0])}${isClosed ? ' Z' : ''}`;
    } else if (!isSmooth || count === 2) {
      const segments = [`M ${ptStr(points[0])}`];
      for (let i = 1; i < count; i++) {
        segments.push(`L ${ptStr(points[i])}`);
      }
      if (isClosed) segments.push('Z');
      d = segments.join(' ');
    } else if (isClosed) {
      const last = points[count - 1];
      const first = points[0];
      const startMid = [cleanZero((last[0] + first[0]) / 2), cleanZero((last[1] + first[1]) / 2)];
      const segments = [`M ${ptStr(startMid)}`];
      for (let i = 0; i < count; i++) {
        const cur = points[i];
        const next = points[(i + 1) % count];
        const mid = [cleanZero((cur[0] + next[0]) / 2), cleanZero((cur[1] + next[1]) / 2)];
        segments.push(`Q ${ptStr(cur)} ${ptStr(mid)}`);
      }
      segments.push('Z');
      d = segments.join(' ');
    } else {
      const segments = [`M ${ptStr(points[0])}`];
      for (let i = 1; i < count - 1; i++) {
        const cur = points[i];
        if (i < count - 2) {
          const next = points[i + 1];
          const mid = [cleanZero((cur[0] + next[0]) / 2), cleanZero((cur[1] + next[1]) / 2)];
          segments.push(`Q ${ptStr(cur)} ${ptStr(mid)}`);
        } else {
          segments.push(`Q ${ptStr(cur)} ${ptStr(points[count - 1])}`);
        }
      }
      d = segments.join(' ');
    }

    return { progress: p, d, points, count, smooth: isSmooth, closed: isClosed };
  }

  /**
   * Restrained deterministic micro-particle burst (6-12 particles) for milestone completion.
   * Uses a seeded integer hash (fully deterministic); zeroes all particles when age <= 0,
   * age >= duration, or settled=true. Safe for forward and reverse seek().
   */
  function microBurst(age, options = {}) {
    const {
      count = 8,
      duration = 0.35,
      radius = 46,
      spread = Math.PI * 2,
      startAngle = -Math.PI / 2,
      gravity = 16,
      minScale = 0.55,
      maxScale = 1.05,
      maxRotation = 160,
      seed = 1,
      originX = 0,
      originY = 0,
      settled = false,
    } = options;
    const safeCount = clamp(Math.round(Number.isFinite(count) ? count : 8), 6, 12);
    const safeDuration = Math.max(0.05, Number.isFinite(duration) ? duration : 0.35);
    const safeRadius = Math.max(0, Number.isFinite(radius) ? radius : 46);
    const safeSpread = Number.isFinite(spread) ? spread : Math.PI * 2;
    const safeStart = Number.isFinite(startAngle) ? startAngle : -Math.PI / 2;
    const safeGravity = Number.isFinite(gravity) ? gravity : 16;
    const safeMinScale = Math.max(0.1, Number.isFinite(minScale) ? minScale : 0.55);
    const safeMaxScale = Math.max(safeMinScale, Number.isFinite(maxScale) ? maxScale : 1.05);
    const safeMaxRot = Math.max(0, Number.isFinite(maxRotation) ? maxRotation : 160);
    const rawSeed = Number.isFinite(seed) ? seed : 1;
    const safeSeed = Math.floor(rawSeed * 1000);
    const ox = cleanZero(Number.isFinite(originX) ? originX : 0);
    const oy = cleanZero(Number.isFinite(originY) ? originY : 0);
    const validAge = Number.isFinite(age) ? age : 0;
    const active = !settled && validAge > 0 && validAge < safeDuration;
    const progress = settled ? 1 : clamp(validAge / safeDuration, 0, 1);

    const particles = [];
    const angleStep = safeSpread / safeCount;
    for (let i = 0; i < safeCount; i++) {
      if (!active) {
        particles.push({
          index: i,
          x: ox,
          y: oy,
          scale: 0,
          rotation: 0,
          opacity: 0,
          transform: `translate(${formatCoord(ox)}px, ${formatCoord(oy)}px) rotate(0.00deg) scale(0.0000)`,
        });
        continue;
      }
      const jitter = (deterministicHash(safeSeed, i, 0) - 0.5) * angleStep * 0.55;
      const angle = safeStart + angleStep * i + jitter;
      const distFactor = 0.62 + deterministicHash(safeSeed, i, 1) * 0.38;
      const baseScale = mix(safeMinScale, safeMaxScale, deterministicHash(safeSeed, i, 2));
      const spinSign = deterministicHash(safeSeed, i, 3) < 0.5 ? -1 : 1;
      const spinMag = (0.45 + deterministicHash(safeSeed, i, 4) * 0.55) * safeMaxRot;
      const lifeScale = 0.82 + deterministicHash(safeSeed, i, 5) * 0.18;
      const localP = clamp(progress / lifeScale, 0, 1);
      const travel = easeOutCubic(localP);
      const dist = safeRadius * distFactor * travel;
      const x = cleanZero(ox + Math.cos(angle) * dist);
      const y = cleanZero(oy + Math.sin(angle) * dist + safeGravity * localP * localP);
      const fadeIn = clamp(localP / 0.14, 0, 1);
      const fadeOut = 1 - easeInOutCubic(clamp((localP - 0.35) / 0.65, 0, 1));
      const opacity = cleanZero(localP >= 1 ? 0 : fadeIn * fadeOut);
      const scale = cleanZero(localP >= 1 ? 0 : baseScale * (0.45 + 0.55 * fadeIn) * (1 - 0.65 * localP));
      const rotation = cleanZero(spinSign * spinMag * travel);
      particles.push({
        index: i,
        x,
        y,
        scale,
        rotation,
        opacity,
        transform: `translate(${formatCoord(x)}px, ${formatCoord(y)}px) rotate(${formatCoord(rotation)}deg) scale(${formatCoord(scale, 4)})`,
      });
    }

    return {
      progress,
      active,
      count: safeCount,
      duration: safeDuration,
      seed: rawSeed,
      particles,
    };
  }

  const cjkGlyph = /[\p{Script=Han}\p{Script=Hiragana}\p{Script=Katakana}\p{Script=Hangul}]/gu;
  const captionOpener = /[“‘（(\[<{〈《「『【\p{S}]/u;

  function captionBreak(nodes, start, end, singleLine) {
    const candidates = nodes.slice(start, end);
    const sentenceEnd = /[。！？!?；;][”’」』）)\]]*\s*$|\.\s+$/;
    let boundary = candidates.findLastIndex((node, index) => {
      if (sentenceEnd.test(node.textContent)) return true;
      if (!singleLine) return false;
      const period = node.textContent.match(/\.[”’」』）)\]]*(\s*)$/);
      const next = nodes[start + index + 1];
      return period && (period[1] || !next || /^\s/.test(next.textContent));
    });
    if (boundary < 0) {
      boundary = candidates.findLastIndex(node => /[，,、：:]\s*$/.test(node.textContent));
    }
    if (singleLine && boundary >= 0) {
      while (boundary + 1 < candidates.length && !candidates[boundary + 1].textContent.trim()) {
        boundary++;
      }
    }
    return boundary < 0 ? end : start + boundary + 1;
  }

  function untimedCaptionWords(narration, duration, language) {
    const tokens = [];
    let pendingPrefix = '';
    const segmenter = new Intl.Segmenter(language || undefined, { granularity: 'word' });
    for (const { segment, isWordLike } of segmenter.segment(narration)) {
      if (isWordLike) {
        tokens.push({ text: pendingPrefix + segment });
        pendingPrefix = '';
      } else if (pendingPrefix || !tokens.length || captionOpener.test(segment)) {
        pendingPrefix += segment;
      } else {
        tokens.at(-1).text += segment;
      }
    }
    if (pendingPrefix) {
      const last = tokens.at(-1);
      if (last) last.text += pendingPrefix;
      else tokens.push({ text: pendingPrefix });
    }
    return tokens.map((token, i) => ({ ...token, start: duration * i / tokens.length }));
  }

  function chapterRanges(storyboard, scenes) {
    const declared = Array.isArray(storyboard.chapters) ? storyboard.chapters : [];
    const starts = [];
    let previousId;
    for (const scene of scenes) {
      const field = storyboard.scenes[scene.index].chapter;
      const id = typeof field === 'string' ? field : field?.id;
      const explicit = declared.find(chapter => chapter?.id && chapter.sceneId === scene.id);
      const chapter = explicit || (id && (
        declared.find(chapter => chapter?.id === id)
        || { id, label: field?.label ?? id }
      ));
      if (chapter && chapter.id !== previousId) {
        starts.push({ ...chapter, sceneIndex: scene.index, start: scene.start });
        previousId = chapter.id;
      }
    }
    return starts.map((chapter, i) => ({
      ...chapter,
      end: starts[i + 1]?.start ?? scenes.at(-1).end,
    }));
  }

  function createPlayerShell(config = {}) {
    const stage = resolveNode(config.stage, '#stage');
    const caption = resolveNode(config.caption, '#caption');
    const progressEl = resolveNode(config.progress, '#progress');
    const chapterBadge = resolveNode(config.chapterBadge);
    const singleLine = config.captionMode === 'single-line';
    const maxLineChars = config.maxLineChars ?? 14;
    const maxLineWords = config.maxLineWords ?? 8;
    if (caption && singleLine) caption.style.whiteSpace = 'nowrap';
    const auditSelector = config.auditSelector ?? 'h1,.support,.node,.code-line,[data-audit]';
    const titleSelector = config.titleSelector ?? 'h1,[data-title]';
    const requireTitle = config.requireTitle !== false;
    const captionClearance = config.captionClearance ?? 16;

    let storyboard = null;
    let timeline = [];
    let scenes = [];
    let chapters = [];
    let visualTracks = [];
    let cueTracks = [];
    let captionBeat = -1;
    let captionWords = [];
    let captionNodes = [];
    let captionPages = [];
    let captionPage = -1;

    function resolveAuditRoot() {
      if (config.auditRoot) return resolveNode(config.auditRoot);
      return document.querySelector('#front') || stage;
    }

    function paginateCaption(beatIndex, beat, words) {
      if (!caption) return;
      caption.replaceChildren();
      captionPages = [];
      captionPage = -1;
      captionWords = words?.length ? words : singleLine
        ? untimedCaptionWords(beat.narration, beat.audio_duration ?? beat.end - beat.start, storyboard.language)
        : [];
      if (captionWords.length) {
        captionNodes = captionWords.map(word => element('span', words?.length ? 'caption-word' : '', word.text));
        const limit = parseFloat(getComputedStyle(caption).maxHeight);
        const hasLimit = Number.isFinite(limit) && limit > 0;
        let start = 0;
        captionNodes.forEach((node, i) => {
          caption.append(node);
          while (i > start && (
            singleLine ? singleLineOverflows() : hasLimit && caption.scrollHeight > limit + 1
          )) {
            const end = captionBreak(captionNodes, start, i, singleLine);
            captionPages.push([start, end]);
            caption.replaceChildren(...captionNodes.slice(end, i + 1));
            start = end;
          }
        });
        captionPages.push([start, captionWords.length]);
      } else {
        captionNodes = [];
        caption.textContent = beat.narration;
      }
      captionBeat = beatIndex;
    }

    function singleLineOverflows() {
      const text = caption.textContent;
      const cjkCount = text.match(cjkGlyph)?.length ?? 0;
      const otherWords = text.replace(cjkGlyph, ' ').match(/[\p{L}\p{N}]+(?:[’'-][\p{L}\p{N}]+)*/gu) ?? [];
      const weightedChars = cjkCount + otherWords.join('').length * 0.55;
      return (cjkCount > 0 && weightedChars > maxLineChars)
        || otherWords.length > maxLineWords
        || caption.scrollWidth > caption.clientWidth + 1;
    }

    function clippedByAncestor(node, rect, root) {
      for (let ancestor = node.parentElement; ancestor && ancestor !== root; ancestor = ancestor.parentElement) {
        const { overflowX, overflowY } = getComputedStyle(ancestor);
        const clipX = overflowX === 'hidden' || overflowX === 'clip';
        const clipY = overflowY === 'hidden' || overflowY === 'clip';
        if (!clipX && !clipY) continue;
        const bounds = ancestor.getBoundingClientRect();
        if ((clipX && (rect.left < bounds.left - 1 || rect.right > bounds.right + 1))
            || (clipY && (rect.top < bounds.top - 1 || rect.bottom > bounds.bottom + 1))) {
          return true;
        }
      }
      return false;
    }

    function updateCaption(beatIndex, beat, words, time, settled) {
      if (!caption) return;
      if (captionBeat !== beatIndex) {
        paginateCaption(beatIndex, beat, words);
      }
      if (captionWords.length) {
        const local = time - beat.start;
        const page = settled
          ? captionPages.length - 1
          : Math.max(0, captionPages.findLastIndex(([start]) => local >= captionWords[start].start));
        const [start, end] = captionPages[page];
        if (captionPage !== page) {
          caption.replaceChildren(...captionNodes.slice(start, end));
          captionPage = page;
        }
        if (!words?.length) return;
        for (let i = start; i < end; i++) {
          captionNodes[i].classList.toggle('said', settled || local >= words[i].end);
          captionNodes[i].classList.toggle('now', !settled && local >= words[i].start && local < words[i].end);
        }
      }
    }

    const controller = {
      load(data) {
        storyboard = data.storyboard;
        timeline = data.timeline;
        visualTracks = timeline.map(beat => {
          const source = storyboard.scenes[beat.scene].beats[beat.beat];
          const track = [{ start: beat.start, focus: beat.focus || [], show: beat.show }];
          for (const cue of source.cues || []) {
            if (cue.focus !== undefined || cue.show !== undefined) {
              track.push({ ...track.at(-1), ...cue, start: beat.start + cue.start });
            }
          }
          return track;
        });
        cueTracks = timeline.map(beat => {
          const source = storyboard.scenes[beat.scene].beats[beat.beat];
          const base = {
            start: beat.start,
            end: beat.start,
            focus: beat.focus || [],
            show: beat.show,
            cue: null,
          };
          const track = [base];
          for (const cue of source.cues || []) {
            const absStart = beat.start + cue.start;
            const absEnd = beat.start + cue.end;
            track.push({
              ...track.at(-1),
              ...cue,
              start: absStart,
              end: absEnd,
              cue: { ...cue, start: absStart, end: absEnd, localStart: cue.start, localEnd: cue.end },
            });
          }
          return track;
        });
        captionBeat = -1;
        scenes = storyboard.scenes.map((scene, i) => {
          const beats = timeline.filter(beat => beat.scene === i);
          return { index: i, id: scene.id, start: beats[0].start, end: beats.at(-1).end, beats };
        });
        chapters = chapterRanges(storyboard, scenes);
        document.title = storyboard.title;
        document.documentElement.lang = storyboard.language || 'zh-CN';
        if (stage) {
          stage.style.transform = `scale(${data.width / STAGE_WIDTH})`;
        }
        if (typeof config.onLoad === 'function') {
          config.onLoad({ storyboard, timeline, scenes, chapters, visualTracks, cueTracks, width: data.width, stage, caption, chapterBadge });
        }
        controller.seek(0, true);
        captionBeat = -1;
      },

      seek(seconds, settled = false) {
        const total = timeline.at(-1).end;
        const time = Math.max(0, Math.min(seconds, total));
        const found = timeline.findIndex(beat => time < beat.end);
        const beatIndex = found < 0 ? timeline.length - 1 : found;
        const beat = timeline[beatIndex];
        const scene = storyboard.scenes[beat.scene];
        const beatSource = scene.beats[beat.beat];
        const sceneMeta = scenes[beat.scene];
        const vTrack = visualTracks[beatIndex];
        const cTrack = cueTracks[beatIndex];
        const cueIndex = settled
          ? cTrack.length - 1
          : Math.max(0, cTrack.findLastIndex(entry => time >= entry.start));
        const activeState = cTrack[cueIndex];
        const triggeredCues = cTrack.slice(1, cueIndex + 1).map(entry => entry.cue);

        const activeChapterIndex = chapters.findLastIndex(chapter => time >= chapter.start);
        const activeChapter = chapters[activeChapterIndex] ?? null;
        if (chapterBadge) {
          chapterBadge.textContent = activeChapter?.label ?? activeChapter?.id ?? '';
          chapterBadge.hidden = !activeChapter;
        }

        if (typeof config.onSeek === 'function') {
          config.onSeek({
            seconds,
            time,
            totalDuration: total,
            settled,
            beatIndex,
            beat,
            beatSource,
            sceneIndex: beat.scene,
            scene,
            sceneMeta,
            sceneAge: Math.max(0, time - sceneMeta.start),
            beatAge: Math.max(0, time - beat.start),
            sceneProgress: clamp((time - sceneMeta.start) / (sceneMeta.end - sceneMeta.start), 0, 1),
            beatProgress: clamp((time - beat.start) / (beat.end - beat.start), 0, 1),
            chapters,
            activeChapter,
            activeChapterIndex,
            chapterBadge,
            visualTrack: vTrack,
            visualTracks,
            cueTrack: cTrack,
            cueTracks,
            cueIndex,
            activeCue: activeState.cue,
            activeState,
            triggeredCues,
            storyboard,
            timeline,
            scenes,
            stage,
            caption,
          });
        }

        updateCaption(beatIndex, beat, beatSource.words, time, settled);
        if (progressEl) {
          progressEl.style.transform = `scaleX(${total > 0 ? time / total : 0})`;
        }
      },

      audit() {
        const errors = [];
        if (!stage) return ['missing #stage'];
        const limits = stage.getBoundingClientRect();
        const scale = limits.width / STAGE_WIDTH;
        const root = resolveAuditRoot();
        const rootStyle = root && root !== stage ? getComputedStyle(root) : null;
        const rootLimits = rootStyle && (rootStyle.overflowX !== 'visible' || rootStyle.overflowY !== 'visible')
          ? root.getBoundingClientRect()
          : null;
        const queried = typeof config.getAuditNodes === 'function'
          ? [...config.getAuditNodes({ root, stage, caption, storyboard, timeline })]
          : (root && auditSelector ? [...root.querySelectorAll(auditSelector)] : []);
        const hud = new Set(config.hudSelector ? stage.querySelectorAll(config.hudSelector) : []);
        if (chapterBadge) hud.add(chapterBadge);
        const nodes = new Set([...queried, ...hud, caption]);
        const current = caption ? [...caption.childNodes] : [];
        const pages = caption
          ? (captionPages.length ? captionPages.map(([start, end]) => captionNodes.slice(start, end)) : [current])
          : [[]];

        for (const contents of pages) {
          if (caption) caption.replaceChildren(...contents);
          const captionRect = caption ? caption.getBoundingClientRect() : null;
          for (const node of nodes) {
            if (!node) continue;
            const style = getComputedStyle(node);
            if (node !== caption && style.display === 'none') continue;
            const isHud = hud.has(node);
            if (isHud && (node.hidden || style.visibility === 'hidden')) continue;
            const rect = node.getBoundingClientRect();
            if (node !== caption && rect.width === 0 && rect.height === 0) continue;
            const label = node.dataset?.auditLabel || node.className || node.id || node.tagName.toLowerCase();
            const bottom = rect.top + Math.max(rect.height, node.scrollHeight * scale);
            if (rect.right > limits.right + 1 || bottom > limits.bottom + 1 || rect.left < limits.left - 1
                || (isHud && rect.top < limits.top - 1)) {
              errors.push(`${label}: stage overflow`);
            }
            const clippedByRoot = rootLimits && (!isHud || root.contains(node)) && (
              rect.right > rootLimits.right + 1
              || rect.bottom > rootLimits.bottom + 1
              || rect.left < rootLimits.left - 1
              || rect.top < rootLimits.top - 1
            );
            if (node !== caption && (clippedByRoot || (root?.contains(node) && node !== root
                && clippedByAncestor(node, rect, root)))) {
              errors.push(`${label}: clipped by viewport`);
            }
            const limited = node.classList.contains('node')
              || style.maxHeight !== 'none'
              || style.overflowY !== 'visible';
            if (node.scrollWidth > node.clientWidth + 1 || (limited && node.scrollHeight > node.clientHeight + 1)) {
              errors.push(`${label}: clipped text`);
            }
            const crossesCaption = !isHud || (
              rect.left < captionRect?.right && rect.right > captionRect?.left
              && rect.top < captionRect?.bottom
            );
            if (caption && node !== caption && crossesCaption && rect.bottom > captionRect.top - captionClearance * scale) {
              errors.push(`${label}: overlaps captions`);
            }
          }
        }
        if (caption) caption.replaceChildren(...current);

        const missingTitle = requireTitle && (!root || !root.querySelector(titleSelector)?.textContent.trim());
        const missingNarration = Boolean(caption) && !caption.textContent.trim();
        if (missingTitle || missingNarration) {
          errors.push('missing title or narration');
        }
        if (typeof config.onAudit === 'function') {
          const extra = config.onAudit({ root, stage, caption, storyboard, timeline, scale, limits });
          if (Array.isArray(extra)) errors.push(...extra);
        }
        return [...new Set(errors)];
      },
    };

    if (document.fonts && typeof document.fonts.addEventListener === 'function') {
      document.fonts.addEventListener('loadingdone', () => {
        captionBeat = -1;
      });
    }

    if (config.register !== false) {
      global.motionExplainer = controller;
      global.animatic = controller;
    }
    return controller;
  }

  global.MotionKit = {
    STAGE_WIDTH,
    STAGE_HEIGHT,
    clamp,
    mix,
    easeOutCubic,
    easeInOutCubic,
    element,
    springState,
    spring,
    impact,
    smear,
    sphereEyes,
    inlineSlot,
    wipeClip,
    pillMorph,
    camera,
    deterministicBlink,
    blurBridge,
    rollingDigits,
    beamPath,
    stackedDeck,
    morphPath,
    microBurst,
    createPlayerShell,
  };
})(typeof window !== 'undefined' ? window : globalThis);
