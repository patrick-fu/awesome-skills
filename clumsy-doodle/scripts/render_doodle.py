#!/usr/bin/env python3
"""Zero-dependency procedural MS Paint, crayon & pencil-sketch doodle renderer.

Uses only the Python 3 standard library and macOS system fonts to
render a declarative JSON doodle spec into a crisp PNG (RGB8 or RGBA8
transparent sticker), a standalone interactive HTML5 Canvas page, a chromeless
embeddable HTML snippet, or a reusable browser JS runtime.

Orthogonal dials:
  - fidelity: toddler | clumsy | sketch
  - medium:   mspaint | pencil | crayon
  - color:    full    | accent | mono
Shortcut presets (backward-compatible):
  - clumsy, messy, crayon, cursed, neat-rough, pencil-sketch
"""

from __future__ import annotations

import argparse
import ctypes as ct
import html as html_mod
import json
import math
import os
import struct
import sys
import weakref
import zlib
from contextlib import ExitStack
from functools import lru_cache
from pathlib import Path
from typing import Callable, Dict, List, Optional, Sequence, Tuple

RGB = Tuple[int, int, int]
DEFAULT_DIM = 500

FIDELITIES: Dict[str, Dict[str, object]] = {
    "toddler": {
        "jitter": 2.5,
        "slop": 4.5,
        "spacing": 5.2,
        "wobble": 0.19,
        "overshoot": 3.4,
        "step": 6.0,
        "pixelated": True,
    },
    "clumsy": {
        "jitter": 1.8,
        "slop": 3.0,
        "spacing": 4.6,
        "wobble": 0.12,
        "overshoot": 2.2,
        "step": 6.0,
        "pixelated": True,
    },
    "sketch": {
        "jitter": 0.65,
        "slop": 1.4,
        "spacing": 5.5,
        "wobble": 0.035,
        "overshoot": 1.3,
        "step": 8.0,
        "pixelated": False,
    },
}

MEDIUMS: Dict[str, Dict[str, object]] = {
    "mspaint": {
        "bg": "#ffffff",
        "paper_grain": 0,
        "ink": "#111111",
        "texture": "pixel",
    },
    "pencil": {
        "bg": "#f8f6ef",
        "paper_grain": 7,
        "ink": "#2c2f33",
        "texture": "pencil",
    },
    "crayon": {
        "bg": "#fbf9f2",
        "paper_grain": 6,
        "ink": "#181818",
        "texture": "crayon",
    },
}

# Shortcut presets map onto (fidelity, medium, color, overrides)
PRESETS: Dict[str, Dict[str, object]] = {
    "clumsy":        {"fidelity": "clumsy",  "medium": "mspaint", "color": "full",   "auto_double": False},
    "messy":         {"fidelity": "toddler", "medium": "mspaint", "color": "full",   "auto_double": False},
    "crayon":        {"fidelity": "clumsy",  "medium": "crayon",  "color": "full",   "jitter": 2.3, "slop": 4.2, "spacing": 4.0, "wobble": 0.17, "overshoot": 3.0, "auto_double": False},
    "cursed":        {"fidelity": "toddler", "medium": "mspaint", "color": "full",   "jitter": 2.4, "slop": 4.2, "spacing": 4.8, "wobble": 0.24, "overshoot": 3.8, "auto_double": True},
    "neat-rough":    {"fidelity": "clumsy",  "medium": "mspaint", "color": "full",   "jitter": 1.1, "slop": 1.8, "spacing": 4.0, "wobble": 0.07, "overshoot": 1.2, "auto_double": False},
    "pencil-sketch": {"fidelity": "sketch",  "medium": "pencil",  "color": "accent", "auto_double": False},
}

NAMED_COLORS: Dict[str, str] = {
    "black": "#111111",
    "white": "#ffffff",
    "red": "#ff2a2a",
    "blue": "#1e90ff",
    "green": "#2ecc71",
    "yellow": "#ffe066",
    "orange": "#ff922b",
    "purple": "#9b59b6",
    "pink": "#ff85c0",
    "gray": "#8f9396",
    "grey": "#8f9396",
    "brown": "#8b4513",
    "cyan": "#2eb5ff",
}

TRANSPARENT_BG_VALUES = {"transparent", "none", "clear"}

# Crisp 5x7 ASCII pixel font (rows of 5 bits, MSB on left)
FONT_5X7: Dict[str, Tuple[int, ...]] = {
    "A": (0b01110, 0b10001, 0b10001, 0b11111, 0b10001, 0b10001, 0b10001),
    "B": (0b11110, 0b10001, 0b10001, 0b11110, 0b10001, 0b10001, 0b11110),
    "C": (0b01110, 0b10001, 0b10000, 0b10000, 0b10000, 0b10001, 0b01110),
    "D": (0b11100, 0b10010, 0b10001, 0b10001, 0b10001, 0b10010, 0b11100),
    "E": (0b11111, 0b10000, 0b10000, 0b11110, 0b10000, 0b10000, 0b11111),
    "F": (0b11111, 0b10000, 0b10000, 0b11110, 0b10000, 0b10000, 0b10000),
    "G": (0b01110, 0b10001, 0b10000, 0b10111, 0b10001, 0b10001, 0b01110),
    "H": (0b10001, 0b10001, 0b10001, 0b11111, 0b10001, 0b10001, 0b10001),
    "I": (0b01110, 0b00100, 0b00100, 0b00100, 0b00100, 0b00100, 0b01110),
    "J": (0b00111, 0b00010, 0b00010, 0b00010, 0b10010, 0b10010, 0b01100),
    "K": (0b10001, 0b10010, 0b10100, 0b11000, 0b10100, 0b10010, 0b10001),
    "L": (0b10000, 0b10000, 0b10000, 0b10000, 0b10000, 0b10000, 0b11111),
    "M": (0b10001, 0b11011, 0b10101, 0b10101, 0b10001, 0b10001, 0b10001),
    "N": (0b10001, 0b11001, 0b10101, 0b10011, 0b10001, 0b10001, 0b10001),
    "O": (0b01110, 0b10001, 0b10001, 0b10001, 0b10001, 0b10001, 0b01110),
    "P": (0b11110, 0b10001, 0b10001, 0b11110, 0b10000, 0b10000, 0b10000),
    "Q": (0b01110, 0b10001, 0b10001, 0b10001, 0b10101, 0b10010, 0b01101),
    "R": (0b11110, 0b10001, 0b10001, 0b11110, 0b10100, 0b10010, 0b10001),
    "S": (0b01111, 0b10000, 0b10000, 0b01110, 0b00001, 0b00001, 0b11110),
    "T": (0b11111, 0b00100, 0b00100, 0b00100, 0b00100, 0b00100, 0b00100),
    "U": (0b10001, 0b10001, 0b10001, 0b10001, 0b10001, 0b10001, 0b01110),
    "V": (0b10001, 0b10001, 0b10001, 0b10001, 0b10001, 0b01010, 0b00100),
    "W": (0b10001, 0b10001, 0b10001, 0b10101, 0b10101, 0b11011, 0b10001),
    "X": (0b10001, 0b10001, 0b01010, 0b00100, 0b01010, 0b10001, 0b10001),
    "Y": (0b10001, 0b10001, 0b01010, 0b00100, 0b00100, 0b00100, 0b00100),
    "Z": (0b11111, 0b00001, 0b00010, 0b00100, 0b01000, 0b10000, 0b11111),
    "0": (0b01110, 0b10011, 0b10101, 0b10101, 0b11001, 0b10001, 0b01110),
    "1": (0b00100, 0b01100, 0b00100, 0b00100, 0b00100, 0b00100, 0b01110),
    "2": (0b01110, 0b10001, 0b00001, 0b00110, 0b01000, 0b10000, 0b11111),
    "3": (0b11110, 0b00001, 0b00001, 0b01110, 0b00001, 0b00001, 0b11110),
    "4": (0b00010, 0b00110, 0b01010, 0b10010, 0b11111, 0b00010, 0b00010),
    "5": (0b11111, 0b10000, 0b11110, 0b00001, 0b00001, 0b10001, 0b01110),
    "6": (0b00110, 0b01000, 0b10000, 0b11110, 0b10001, 0b10001, 0b01110),
    "7": (0b11111, 0b00001, 0b00010, 0b00100, 0b01000, 0b01000, 0b01000),
    "8": (0b01110, 0b10001, 0b10001, 0b01110, 0b10001, 0b10001, 0b01110),
    "9": (0b01110, 0b10001, 0b10001, 0b01111, 0b00001, 0b00010, 0b01100),
    " ": (0, 0, 0, 0, 0, 0, 0),
    "!": (0b00100, 0b00100, 0b00100, 0b00100, 0b00100, 0b00000, 0b00100),
    "?": (0b01110, 0b10001, 0b00001, 0b00110, 0b00100, 0b00000, 0b00100),
    ".": (0b00000, 0b00000, 0b00000, 0b00000, 0b00000, 0b01100, 0b01100),
    ",": (0b00000, 0b00000, 0b00000, 0b00000, 0b00100, 0b00100, 0b01000),
    ":": (0b00000, 0b00100, 0b00100, 0b00000, 0b00100, 0b00100, 0b00000),
    ";": (0b00000, 0b00100, 0b00100, 0b00000, 0b00100, 0b00100, 0b01000),
    "-": (0b00000, 0b00000, 0b00000, 0b11111, 0b00000, 0b00000, 0b00000),
    "+": (0b00000, 0b00100, 0b00100, 0b11111, 0b00100, 0b00100, 0b00000),
    "=": (0b00000, 0b00000, 0b11111, 0b00000, 0b11111, 0b00000, 0b00000),
    "/": (0b00001, 0b00010, 0b00010, 0b00100, 0b01000, 0b01000, 0b10000),
    "'": (0b00100, 0b00100, 0b01000, 0b00000, 0b00000, 0b00000, 0b00000),
    '"': (0b01010, 0b01010, 0b00000, 0b00000, 0b00000, 0b00000, 0b00000),
    "(": (0b00010, 0b00100, 0b01000, 0b01000, 0b01000, 0b00100, 0b00010),
    ")": (0b01000, 0b00100, 0b00010, 0b00010, 0b00010, 0b00100, 0b01000),
    "<": (0b00010, 0b00100, 0b01000, 0b10000, 0b01000, 0b00100, 0b00010),
    ">": (0b01000, 0b00100, 0b00010, 0b00001, 0b00010, 0b00100, 0b01000),
    "_": (0b00000, 0b00000, 0b00000, 0b00000, 0b00000, 0b00000, 0b11111),
    "#": (0b01010, 0b11111, 0b01010, 0b01010, 0b11111, 0b01010, 0b00000),
    "$": (0b00100, 0b01111, 0b10100, 0b01110, 0b00101, 0b11110, 0b00100),
    "%": (0b11001, 0b11010, 0b00010, 0b00100, 0b01000, 0b01011, 0b10011),
    "@": (0b01110, 0b10001, 0b10111, 0b10101, 0b10110, 0b10000, 0b01110),
    "&": (0b01100, 0b10010, 0b10100, 0b01000, 0b10101, 0b10010, 0b01101),
    "*": (0b00000, 0b10101, 0b01110, 0b11111, 0b01110, 0b10101, 0b00000),
    "~": (0b00000, 0b00000, 0b01001, 0b10110, 0b00000, 0b00000, 0b00000),
}


def clamp_byte(v: float) -> int:
    return 0 if v < 0 else (255 if v > 255 else int(v))


def parse_color(val: Optional[str], default: str = "#111111") -> RGB:
    s = (val or default).strip().lower()
    s = NAMED_COLORS.get(s, s)
    if s.startswith("#"):
        s = s[1:]
    if len(s) == 3:
        s = "".join(c * 2 for c in s)
    if len(s) != 6:
        raise ValueError(f"Unsupported color: {val!r}")
    return (int(s[0:2], 16), int(s[2:4], 16), int(s[4:6], 16))


def to_mono_rgb(col: RGB) -> RGB:
    y = clamp_byte(0.299 * col[0] + 0.587 * col[1] + 0.114 * col[2])
    return (y, y, y)


def is_transparent_bg(spec: Dict[str, object]) -> bool:
    if bool(spec.get("transparent", False)):
        return True
    bg = spec.get("bg")
    if bg is None:
        return False
    return str(bg).strip().lower() in TRANSPARENT_BG_VALUES


def resolve_style(spec: Dict[str, object]) -> Dict[str, object]:
    preset_name = str(spec.get("preset", "clumsy"))
    p = PRESETS.get(preset_name, PRESETS["clumsy"])
    fidelity_name = str(spec.get("fidelity") or p["fidelity"])
    medium_name = str(spec.get("medium") or p["medium"])
    color_mode = str(spec.get("color") or p["color"])
    fid = FIDELITIES.get(fidelity_name, FIDELITIES["clumsy"])
    med = MEDIUMS.get(medium_name, MEDIUMS["mspaint"])
    style: Dict[str, object] = {
        "fidelity": fidelity_name,
        "medium": medium_name,
        "color": color_mode,
        "bg": med["bg"],
        "transparent": is_transparent_bg(spec),
        "paper_grain": med["paper_grain"],
        "ink": med["ink"],
        "texture": med["texture"],
        "jitter": float(fid["jitter"]),
        "slop": float(fid["slop"]),
        "spacing": float(fid["spacing"]),
        "wobble": float(fid["wobble"]),
        "overshoot": float(fid["overshoot"]),
        "step": float(fid["step"]),
        "pixelated": bool(fid["pixelated"]),
        "auto_double": bool(p.get("auto_double", False)),
        "small_canvas_scale": 1.0,
    }
    # Apply preset-specific fine tuning only when fidelity/medium weren't explicitly overridden
    if not spec.get("fidelity") and not spec.get("medium"):
        for k in ("jitter", "slop", "spacing", "wobble", "overshoot"):
            if k in p:
                style[k] = float(p[k])

    # Small-canvas guardrail: absolute pixel jitter/slop is tuned for >=200px grids.
    # Auto-temper on tiny canvases (<160px) unless caller passes rawScale: true or explicit overrides.
    w = int(spec.get("width", DEFAULT_DIM))
    h = int(spec.get("height", DEFAULT_DIM))
    min_dim = min(w, h)
    if fidelity_name in ("clumsy", "toddler") and min_dim < 160 and not spec.get("rawScale"):
        factor = max(0.55, min_dim / 200.0)
        style["small_canvas_scale"] = factor
        style["jitter"] = round(float(style["jitter"]) * factor, 3)
        style["slop"] = round(float(style["slop"]) * factor, 3)
        style["overshoot"] = round(float(style["overshoot"]) * factor, 3)
        style["wobble"] = round(float(style["wobble"]) * max(0.65, factor), 4)

    # Allow explicit top-level numeric overrides
    for k in ("jitter", "slop", "spacing", "wobble", "overshoot", "step"):
        if spec.get(k) is not None:
            style[k] = float(spec[k])

    return style


class LcgRng:
    def __init__(self, seed: int) -> None:
        self.state = (int(seed) & 0xFFFFFFFF) or 1

    def next(self) -> float:
        self.state = (self.state * 1664525 + 1013904223) & 0xFFFFFFFF
        return self.state / 4294967296.0

    def rand(self, a: float, b: float) -> float:
        return a + self.next() * (b - a)


def point_in_poly(px: float, py: float, pts: Sequence[Sequence[float]]) -> bool:
    inside = False
    n = len(pts)
    j = n - 1
    for i in range(n):
        xi, yi = pts[i][0], pts[i][1]
        xj, yj = pts[j][0], pts[j][1]
        if ((yi > py) != (yj > py)) and (px < ((xj - xi) * (py - yi)) / (yj - yi + 1e-9) + xi):
            inside = not inside
        j = i
    return inside


def round_rect_points(x: float, y: float, w: float, h: float, r: float) -> List[Tuple[float, float]]:
    r = min(max(0.0, r), w / 2.0, h / 2.0)
    if r <= 1.0:
        return [(x, y), (x + w, y), (x + w, y + h), (x, y + h), (x, y)]
    pts: List[Tuple[float, float]] = []
    corners = (
        (x + w - r, y + r, -math.pi / 2.0, 0.0),
        (x + w - r, y + h - r, 0.0, math.pi / 2.0),
        (x + r, y + h - r, math.pi / 2.0, math.pi),
        (x + r, y + r, math.pi, math.pi * 1.5),
    )
    for cx, cy, a0, a1 in corners:
        for k in range(5):
            a = a0 + (a1 - a0) * (k / 4.0)
            pts.append((cx + math.cos(a) * r, cy + math.sin(a) * r))
    pts.append(pts[0])
    return pts


def bezier_points(pts: Sequence[Sequence[float]], steps: int = 18) -> List[Tuple[float, float]]:
    out: List[Tuple[float, float]] = []
    if len(pts) == 3:
        (x0, y0), (x1, y1), (x2, y2) = pts[0], pts[1], pts[2]
        for i in range(steps + 1):
            t = i / steps
            mt = 1.0 - t
            out.append((mt * mt * x0 + 2 * mt * t * x1 + t * t * x2, mt * mt * y0 + 2 * mt * t * y1 + t * t * y2))
    elif len(pts) >= 4:
        (x0, y0), (x1, y1), (x2, y2), (x3, y3) = pts[0], pts[1], pts[2], pts[3]
        for i in range(steps + 1):
            t = i / steps
            mt = 1.0 - t
            out.append(
                (
                    mt**3 * x0 + 3 * mt * mt * t * x1 + 3 * mt * t * t * x2 + t**3 * x3,
                    mt**3 * y0 + 3 * mt * mt * t * y1 + 3 * mt * t * t * y2 + t**3 * y3,
                )
            )
    else:
        out = [(float(p[0]), float(p[1])) for p in pts]
    return out


HANDWRITING_FONTS = (
    "HanziPenSC-W5", "HannotateSC-W7", "HannotateSC-W5",
    "STKaitiSC-Bold", "PingFangSC-Semibold",
)
FONT_ALIASES = {
    "hand": HANDWRITING_FONTS[0],
    "hanzipen": HANDWRITING_FONTS[0],
    "hannotate": "HannotateSC-W7",
    "wawati": "DFWaWaSC-W5",
    "lingwai": "MLingWaiMedium-SC",
    "kaiti": "STKaitiSC-Bold",
}


class CGRect(ct.Structure):
    _fields_ = [(name, ct.c_double) for name in ("x", "y", "width", "height")]


class CoreText:
    def __init__(self) -> None:
        def load(name, signatures):
            lib = ct.CDLL(f"/System/Library/Frameworks/{name}.framework/{name}")
            for symbol, result, *args in signatures:
                fn = getattr(lib, symbol)
                fn.restype = result
                fn.argtypes = args
            return lib

        ptr, index, uint, scalar = ct.c_void_p, ct.c_long, ct.c_uint32, ct.c_double
        self.cf = load("CoreFoundation", [
            ("CFRelease", None, ptr),
            ("CFEqual", ct.c_bool, ptr, ptr),
            ("CFStringCreateWithBytes", ptr, ptr, ct.c_char_p, index, uint, ct.c_bool),
            ("CFURLCreateFromFileSystemRepresentation", ptr, ptr, ct.c_char_p, index, ct.c_bool),
            ("CFArrayGetCount", index, ptr),
            ("CFArrayGetValueAtIndex", ptr, ptr, index),
            ("CFDictionaryCreate", ptr, ptr, ct.POINTER(ptr), ct.POINTER(ptr), index, ptr, ptr),
            ("CFAttributedStringCreate", ptr, ptr, ptr, ptr),
        ])
        self.cg = load("CoreGraphics", [
            ("CGBitmapContextCreate", ptr, ptr, ct.c_size_t, ct.c_size_t, ct.c_size_t,
             ct.c_size_t, ptr, uint),
            ("CGContextRelease", None, ptr),
            ("CGContextSetTextPosition", None, ptr, scalar, scalar),
            ("CGContextSetGrayFillColor", None, ptr, scalar, scalar),
            ("CGContextSetShouldSmoothFonts", None, ptr, ct.c_bool),
            ("CGContextSetShouldSubpixelPositionFonts", None, ptr, ct.c_bool),
        ])
        self.ct = load("CoreText", [
            ("CTFontCreateWithName", ptr, ptr, scalar, ptr),
            ("CTFontCopyPostScriptName", ptr, ptr),
            ("CTFontManagerCreateFontDescriptorsFromURL", ptr, ptr),
            ("CTFontCreateWithFontDescriptor", ptr, ptr, scalar, ptr),
            ("CTLineCreateWithAttributedString", ptr, ptr),
            ("CTLineGetImageBounds", CGRect, ptr, ptr),
            ("CTLineDraw", None, ptr, ptr),
        ])
        self.font_key = ptr.in_dll(self.ct, "kCTFontAttributeName")

    def string(self, value: str) -> int:
        data = value.encode("utf-8")
        kCFStringEncodingUTF8 = 0x08000100
        return self.cf.CFStringCreateWithBytes(None, data, len(data), kCFStringEncodingUTF8, False)

    @lru_cache(maxsize=64)
    def font(self, name: str, size: float) -> Optional[ct.c_void_p]:
        if Path(name).suffix.lower() in (".ttf", ".otf"):
            path = os.fsencode(Path(name).expanduser().absolute())
            url = self.cf.CFURLCreateFromFileSystemRepresentation(None, path, len(path), False)
            if not url:
                return None
            try:
                descriptors = self.ct.CTFontManagerCreateFontDescriptorsFromURL(url)
            finally:
                self.cf.CFRelease(url)
            if not descriptors:
                return None
            try:
                ref = None
                if self.cf.CFArrayGetCount(descriptors):
                    descriptor = self.cf.CFArrayGetValueAtIndex(descriptors, 0)
                    ref = self.ct.CTFontCreateWithFontDescriptor(descriptor, size, None)
            finally:
                self.cf.CFRelease(descriptors)
        else:
            requested = self.string(name)
            if not requested:
                return None
            try:
                ref = self.ct.CTFontCreateWithName(requested, size, None)
                if ref:
                    actual = self.ct.CTFontCopyPostScriptName(ref)
                    # CoreText silently substitutes a system font for an unknown name.
                    matches = actual and self.cf.CFEqual(requested, actual)
                    if actual:
                        self.cf.CFRelease(actual)
                    if not matches:
                        self.cf.CFRelease(ref)
                        ref = None
            finally:
                self.cf.CFRelease(requested)
        if not ref:
            return None
        font = ct.c_void_p(ref)
        weakref.finalize(font, self.cf.CFRelease, ref)
        return font

    def rasterize(
        self, text: str, font: ct.c_void_p, x: float, y: float,
        align: float, centered: bool, canvas_w: int, canvas_h: int,
    ) -> Optional[Tuple[int, int, int, int, int, bytearray]]:
        with ExitStack() as resources:
            string = self.string(text)
            if not string:
                return None
            resources.callback(self.cf.CFRelease, string)
            attrs = self.cf.CFDictionaryCreate(
                None, ct.byref(self.font_key), ct.byref(font), 1, None, None,
            )
            if not attrs:
                return None
            resources.callback(self.cf.CFRelease, attrs)
            attributed = self.cf.CFAttributedStringCreate(None, string, attrs)
            if not attributed:
                return None
            resources.callback(self.cf.CFRelease, attributed)
            line = self.ct.CTLineCreateWithAttributedString(attributed)
            if not line:
                return None
            resources.callback(self.cf.CFRelease, line)

            bounds = self.ct.CTLineGetImageBounds(line, None)
            if bounds.width <= 0 or bounds.height <= 0:
                return None
            left = round(x - bounds.width * align)
            top = round(y - bounds.height / 2 if centered else y)
            # Leave a pixel for antialiasing and clip the mask to the canvas.
            x0, y0 = max(0, left - 1), max(0, top - 1)
            x1 = min(canvas_w, left + math.ceil(bounds.width) + 1)
            y1 = min(canvas_h, top + math.ceil(bounds.height) + 1)
            width, height = x1 - x0, y1 - y0
            if width <= 0 or height <= 0:
                return None
            # An alpha-only context gives coverage without premultiplying the ink color.
            stride = (width + 15) & ~15
            mask = bytearray(stride * height)
            data = (ct.c_ubyte * len(mask)).from_buffer(mask)
            kCGImageAlphaOnly = 7
            ctx = self.cg.CGBitmapContextCreate(data, width, height, 8, stride, None, kCGImageAlphaOnly)
            if not ctx:
                return None
            resources.callback(self.cg.CGContextRelease, ctx)
            self.cg.CGContextSetGrayFillColor(ctx, 1, 1)
            self.cg.CGContextSetShouldSmoothFonts(ctx, False)
            self.cg.CGContextSetShouldSubpixelPositionFonts(ctx, True)
            self.cg.CGContextSetTextPosition(
                ctx, left - x0 - bounds.x, y1 - top - bounds.y - bounds.height,
            )
            self.ct.CTLineDraw(line, ctx)
            return x0, y0, width, height, stride, mask


@lru_cache(maxsize=1)
def core_text() -> Optional[CoreText]:
    if sys.platform == "darwin":
        try:
            return CoreText()
        except (OSError, AttributeError, ValueError):
            pass
    return None


class DoodleRenderer:
    def __init__(self, spec: Dict[str, object]) -> None:
        self.spec = spec
        self.style = resolve_style(spec)
        self.w = int(spec.get("width", DEFAULT_DIM))
        self.h = int(spec.get("height", DEFAULT_DIM))
        self.color_mode = str(self.style["color"])
        self.transparent = bool(self.style["transparent"])
        self.rng = LcgRng(int(spec.get("seed", 42)))

        # Store RGBA (4 bytes/pixel) internally so transparent stickers and opaque canvases share one path.
        self.buf = bytearray(self.w * self.h * 4)
        if not self.transparent:
            bg = parse_color(str(spec.get("bg") or self.style["bg"]), "#ffffff")
            grain = int(self.style["paper_grain"])
            if grain > 0:
                idx = 0
                for _ in range(self.w * self.h):
                    g = int(self.rng.rand(-grain, grain + 0.99))
                    self.buf[idx] = clamp_byte(bg[0] + g)
                    self.buf[idx + 1] = clamp_byte(bg[1] + g)
                    self.buf[idx + 2] = clamp_byte(bg[2] + g)
                    self.buf[idx + 3] = 255
                    idx += 4
            else:
                row = bytes((bg[0], bg[1], bg[2], 255)) * self.w
                stride = self.w * 4
                for y in range(self.h):
                    self.buf[y * stride : (y + 1) * stride] = row

    def resolve_rgb(self, val: Optional[str], is_accent: bool = False) -> RGB:
        col = parse_color(val, str(self.style["ink"]))
        if self.color_mode == "mono":
            return to_mono_rgb(col)
        if self.color_mode == "accent" and not is_accent:
            return to_mono_rgb(col)
        return col

    def set_px(self, x: int, y: int, col: RGB, alpha: float = 1.0) -> None:
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 4
            if alpha >= 0.999:
                self.buf[i] = col[0]
                self.buf[i + 1] = col[1]
                self.buf[i + 2] = col[2]
                self.buf[i + 3] = 255
            elif alpha > 0.0:
                dst_a = self.buf[i + 3] / 255.0
                inv = 1.0 - alpha
                out_a = alpha + dst_a * inv
                if out_a > 0.0:
                    if dst_a == 0.0:
                        self.buf[i : i + 4] = bytes((*col, round(alpha * 255)))
                    elif dst_a >= 0.999:
                        self.buf[i] = clamp_byte(col[0] * alpha + self.buf[i] * inv)
                        self.buf[i + 1] = clamp_byte(col[1] * alpha + self.buf[i + 1] * inv)
                        self.buf[i + 2] = clamp_byte(col[2] * alpha + self.buf[i + 2] * inv)
                        self.buf[i + 3] = 255
                    else:
                        w_dst = dst_a * inv
                        self.buf[i] = clamp_byte((col[0] * alpha + self.buf[i] * w_dst) / out_a)
                        self.buf[i + 1] = clamp_byte((col[1] * alpha + self.buf[i + 1] * w_dst) / out_a)
                        self.buf[i + 2] = clamp_byte((col[2] * alpha + self.buf[i + 2] * w_dst) / out_a)
                        self.buf[i + 3] = clamp_byte(out_a * 255.0)

    def dot(self, x: float, y: float, size: float, col: RGB, texture: str, alpha: float = 1.0) -> None:
        ix = int(round(x))
        iy = int(round(y))
        if texture == "pencil":
            r = max(0.55, size * 0.55)
            ir = int(math.ceil(r))
            for dy in range(-ir, ir + 1):
                for dx in range(-ir, ir + 1):
                    d = math.hypot(dx, dy)
                    if d <= r + 0.4:
                        falloff = max(0.0, 1.0 - d / (r + 0.55))
                        grain = 0.65 + 0.35 * self.rng.next()
                        a = alpha * falloff * grain
                        if a > 0.05:
                            self.set_px(ix + dx, iy + dy, col, min(1.0, a))
            return

        if texture == "crayon":
            r = max(1, int(round(size * 0.72)))
            r2 = r * r + 0.5
            for dy in range(-r, r + 1):
                for dx in range(-r, r + 1):
                    d2 = dx * dx + dy * dy
                    if d2 <= r2:
                        keep = 0.82 if d2 <= r2 * 0.45 else 0.56
                        if self.rng.next() < keep:
                            v = int(self.rng.rand(-14, 15))
                            self.set_px(
                                ix + dx,
                                iy + dy,
                                (clamp_byte(col[0] + v), clamp_byte(col[1] + v), clamp_byte(col[2] + v)),
                                alpha,
                            )
            return

        isz = max(1, int(round(size)))
        if isz <= 1:
            self.set_px(ix, iy, col, alpha)
            return
        if isz == 2:
            self.set_px(ix, iy, col, alpha)
            self.set_px(ix + 1, iy, col, alpha)
            self.set_px(ix, iy + 1, col, alpha)
            self.set_px(ix + 1, iy + 1, col, alpha)
            return
        r = isz // 2
        r2 = r * r + 0.5
        for dy in range(-r, r + 1):
            for dx in range(-r, r + 1):
                if dx * dx + dy * dy <= r2:
                    self.set_px(ix + dx, iy + dy, col, alpha)

    def raw_line(self, x0: float, y0: float, x1: float, y1: float, size: float, col: RGB, texture: str, alpha: float = 1.0) -> None:
        ix0, iy0 = int(round(x0)), int(round(y0))
        ix1, iy1 = int(round(x1)), int(round(y1))
        dx = abs(ix1 - ix0)
        dy = abs(iy1 - iy0)
        sx = 1 if ix0 < ix1 else -1
        sy = 1 if iy0 < iy1 else -1
        err = dx - dy
        while True:
            self.dot(ix0, iy0, size, col, texture, alpha)
            if ix0 == ix1 and iy0 == iy1:
                break
            e2 = 2 * err
            if e2 > -dy:
                err -= dy
                ix0 += sx
            if e2 < dx:
                err += dx
                iy0 += sy

    def shaky_line(self, pts: Sequence[Sequence[float]], op: Dict[str, object]) -> None:
        if not pts or len(pts) < 2:
            return
        col = self.resolve_rgb(op.get("color"), bool(op.get("accent", False)))  # type: ignore[arg-type]
        texture = str(op.get("texture", self.style["texture"]))
        default_sz = 1.8 if texture == "pencil" else 2.0
        size = float(op.get("size", default_sz))
        jscale = float(op.get("jitterScale", 1.0))
        jitter = float(op.get("jitter", float(self.style["jitter"]) * jscale))
        step = float(op.get("step", self.style["step"]))
        overshoot = float(op.get("overshoot", float(self.style["overshoot"]) * jscale))
        alpha = float(op.get("alpha", 1.0))

        out: List[Tuple[float, float]] = []
        drift_x = 0.0
        drift_y = 0.0
        last_seg = len(pts) - 2
        for i in range(len(pts) - 1):
            x0, y0 = float(pts[i][0]), float(pts[i][1])
            x1, y1 = float(pts[i + 1][0]), float(pts[i + 1][1])
            seg_len = math.hypot(x1 - x0, y1 - y0) or 1.0
            if i == 0 and overshoot:
                ov = self.rng.rand(-0.5, overshoot)
                x0 -= ((x1 - x0) / seg_len) * ov
                y0 -= ((y1 - y0) / seg_len) * ov
            if i == last_seg and overshoot:
                ov = self.rng.rand(-0.5, overshoot)
                x1 += ((x1 - x0) / seg_len) * ov
                y1 += ((y1 - y0) / seg_len) * ov
            n = max(2, int(math.ceil(math.hypot(x1 - x0, y1 - y0) / step)))
            for k in range(n + 1):
                if i > 0 and k == 0:
                    continue
                t = k / n
                drift_x = drift_x * 0.62 + self.rng.rand(-jitter, jitter) * 0.55
                drift_y = drift_y * 0.62 + self.rng.rand(-jitter, jitter) * 0.55
                out.append(
                    (
                        x0 + (x1 - x0) * t + drift_x + self.rng.rand(-jitter * 0.45, jitter * 0.45),
                        y0 + (y1 - y0) * t + drift_y + self.rng.rand(-jitter * 0.45, jitter * 0.45),
                    )
                )
        total = max(1, len(out) - 1)
        for i in range(total):
            taper = (0.62 + 0.38 * math.sin((i / total) * math.pi)) if texture == "pencil" else 1.0
            self.raw_line(out[i][0], out[i][1], out[i + 1][0], out[i + 1][1], size, col, texture, alpha * taper)

    def shaky_ellipse(self, op: Dict[str, object]) -> None:
        steps = int(op.get("steps", 22))
        start = float(op.get("start", 0.0))
        end_val = op.get("end")
        jscale = float(op.get("jitterScale", 1.0))
        end = float(end_val) if end_val is not None else (math.pi * 2.0 + self.rng.rand(-0.18, 0.28))
        wobble = float(op.get("wobble", float(self.style["wobble"]) * jscale))
        cx, cy = float(op["cx"]), float(op["cy"])
        rx, ry = float(op["rx"]), float(op["ry"])
        p1 = self.rng.rand(0.0, 6.28)
        p2 = self.rng.rand(0.0, 6.28)
        pts = []
        for i in range(steps + 1):
            a = start + (end - start) * (i / steps)
            mod = 1.0 + wobble * math.sin(a * 2.0 + p1) + wobble * 0.55 * math.cos(a * 3.0 + p2)
            pts.append((cx + math.cos(a) * rx * mod, cy + math.sin(a) * ry * mod))
        self.shaky_line(pts, op)

    def scribble_fill(
        self,
        bx: float,
        by: float,
        bw: float,
        bh: float,
        inside_fn: Callable[[float, float], bool],
        op: Dict[str, object],
        separate: bool = False,
    ) -> None:
        texture = str(op.get("texture", self.style["texture"]))
        is_pencil = texture == "pencil"
        color = str(op.get("color", "#666666" if (separate or is_pencil) else "#ffe066"))
        size = float(op.get("size", 1.2 if (separate or is_pencil) else 3.0))
        spacing = float(op.get("spacing", self.style["spacing"]))
        angle = float(op.get("angle", -0.68 if separate else -0.45))
        slop = float(op.get("slop", float(self.style["slop"]) * (0.55 if (separate or is_pencil) else 1.0)))
        alpha = float(op.get("alpha", 0.52 if (separate or is_pencil) else 1.0))
        is_accent = bool(op.get("accent", False))
        passes = [angle, angle + 1.35] if op.get("cross") else [angle]

        for ang in passes:
            cos_a, sin_a = math.cos(ang), math.sin(ang)
            cx, cy = bx + bw / 2.0, by + bh / 2.0
            diag = math.hypot(bw, bh)
            direction = 1
            prev: Optional[Tuple[float, float]] = None
            u = -diag / 2.0
            while u <= diag / 2.0:
                hits: List[Tuple[float, float]] = []
                v = -diag / 2.0
                while v <= diag / 2.0:
                    px = cx + u * cos_a - v * sin_a
                    py = cy + u * sin_a + v * cos_a
                    if inside_fn(px, py):
                        hits.append((px, py))
                    v += 2.2
                if len(hits) < 2:
                    prev = None
                else:
                    pa = hits[0] if direction > 0 else hits[-1]
                    pb = hits[-1] if direction > 0 else hits[0]
                    a = (pa[0] + self.rng.rand(-slop, slop), pa[1] + self.rng.rand(-slop, slop))
                    b = (pb[0] + self.rng.rand(-slop, slop), pb[1] + self.rng.rand(-slop, slop))
                    if not separate and prev is not None and math.hypot(prev[0] - a[0], prev[1] - a[1]) < 24.0 and self.rng.next() < 0.72:
                        self.shaky_line(
                            [prev, a],
                            {"color": color, "accent": is_accent, "size": size, "jitter": 0.7, "step": 7, "overshoot": 0, "texture": texture, "alpha": alpha},
                        )
                    self.shaky_line(
                        [a, b],
                        {"color": color, "accent": is_accent, "size": size, "jitter": 0.5 if (separate or is_pencil) else 1.2, "step": 8, "overshoot": 0.8 if separate else 1.4, "texture": texture, "alpha": alpha},
                    )
                    prev = b
                    direction *= -1
                u += max(1.6, spacing + self.rng.rand(-0.7, 0.9))

    def solid_round_rect(self, op: Dict[str, object]) -> None:
        x, y, w, h = float(op["x"]), float(op["y"]), float(op["w"]), float(op["h"])
        r = min(float(op.get("r", 8.0)), w / 2.0, h / 2.0)
        col = self.resolve_rgb(op.get("color", "#ffffff"), bool(op.get("accent", False)))  # type: ignore[arg-type]
        alpha = float(op.get("alpha", 1.0))
        x0 = max(0, int(math.floor(x)))
        x1 = min(self.w - 1, int(math.ceil(x + w)))
        y0 = max(0, int(math.floor(y)))
        y1 = min(self.h - 1, int(math.ceil(y + h)))
        r2 = r * r
        for py in range(y0, y1 + 1):
            for px in range(x0, x1 + 1):
                if px < x + r and py < y + r:
                    if (px - (x + r)) ** 2 + (py - (y + r)) ** 2 > r2:
                        continue
                elif px > x + w - r and py < y + r:
                    if (px - (x + w - r)) ** 2 + (py - (y + r)) ** 2 > r2:
                        continue
                elif px < x + r and py > y + h - r:
                    if (px - (x + r)) ** 2 + (py - (y + h - r)) ** 2 > r2:
                        continue
                elif px > x + w - r and py > y + h - r:
                    if (px - (x + w - r)) ** 2 + (py - (y + h - r)) ** 2 > r2:
                        continue
                self.set_px(px, py, col, alpha)

    def solid_ellipse(self, op: Dict[str, object]) -> None:
        cx, cy = float(op["cx"]), float(op["cy"])
        rx, ry = max(0.5, float(op["rx"])), max(0.5, float(op["ry"]))
        col = self.resolve_rgb(op.get("color", "#ffffff"), bool(op.get("accent", False)))  # type: ignore[arg-type]
        alpha = float(op.get("alpha", 1.0))
        x0 = max(0, int(math.floor(cx - rx)))
        x1 = min(self.w - 1, int(math.ceil(cx + rx)))
        y0 = max(0, int(math.floor(cy - ry)))
        y1 = min(self.h - 1, int(math.ceil(cy + ry)))
        for py in range(y0, y1 + 1):
            ny = (py - cy) / ry
            ny2 = ny * ny
            if ny2 > 1.0:
                continue
            for px in range(x0, x1 + 1):
                nx = (px - cx) / rx
                if nx * nx + ny2 <= 1.0:
                    self.set_px(px, py, col, alpha)

    def solid_poly(self, op: Dict[str, object]) -> None:
        pts = op["points"]
        if not pts or len(pts) < 3:
            return
        col = self.resolve_rgb(op.get("color", "#ffffff"), bool(op.get("accent", False)))  # type: ignore[arg-type]
        alpha = float(op.get("alpha", 1.0))
        xs = [float(p[0]) for p in pts]
        ys = [float(p[1]) for p in pts]
        x0 = max(0, int(math.floor(min(xs))))
        x1 = min(self.w - 1, int(math.ceil(max(xs))))
        y0 = max(0, int(math.floor(min(ys))))
        y1 = min(self.h - 1, int(math.ceil(max(ys))))
        for py in range(y0, y1 + 1):
            for px in range(x0, x1 + 1):
                if point_in_poly(px + 0.5, py + 0.5, pts):
                    self.set_px(px, py, col, alpha)

    def draw_label(self, op: Dict[str, object], *, centered: bool = False) -> None:
        text = str(op.get("text", ""))
        if not text:
            return
        x, y = float(op.get("x", 0)), float(op.get("y", 0))
        align = {"center": 0.5, "right": 1.0}.get(op.get("align"), 0.0)
        col = self.resolve_rgb(op.get("color"), bool(op.get("accent", False)))  # type: ignore[arg-type]
        texture = str(op.get("texture", self.style["texture"]))
        alpha = float(op.get("alpha", 1.0))
        requested = str(op.get("font") or "hand")
        scale = op.get("scale")
        font_size = op.get("fontSize")
        size = float(font_size if font_size is not None else (2 if scale is None else float(scale)) * 11)

        native = core_text() if requested.lower() != "pixel" else None
        if native is not None:
            name = FONT_ALIASES.get(requested.lower(), requested)
            names = HANDWRITING_FONTS if name == HANDWRITING_FONTS[0] else (name, *HANDWRITING_FONTS)
            for candidate in names:
                font = native.font(candidate, max(1.0, size))
                if font is None:
                    continue
                raster = native.rasterize(text, font, x, y, align, centered, self.w, self.h)
                if raster is not None:
                    x0, y0, width, height, stride, mask = raster
                    for row in range(height):
                        for col_idx in range(width):
                            coverage = mask[row * stride + col_idx]
                            if coverage and (texture != "crayon" or self.rng.next() >= 0.1):
                                self.set_px(x0 + col_idx, y0 + row, col, alpha * coverage / 255)
                return

        text = text.upper()
        if requested.lower() == "pixel" and font_size is not None:
            pixel_scale = max(1, round(size / 7))
        elif requested.lower() == "pixel":
            pixel_scale = max(1, int(scale if scale is not None else (1 if centered else 2)))
        else:
            pixel_scale = max(1, round(size / 11))
        width = (len(text) * 6 - 1) * pixel_scale
        x0 = round(x - width * align)
        y0 = round(y - 7 * pixel_scale / 2 if centered else y)
        default_jitter = 0.6 if centered else (0.4 if self.style["fidelity"] == "sketch" else 1.0)
        jitter = float(op.get("jitter", default_jitter))
        cursor_x = x0
        for ch in text:
            glyph = FONT_5X7.get(ch, FONT_5X7["?"])
            dy_j = int(round(self.rng.rand(-jitter, jitter))) if jitter > 0 else 0
            for row_idx, bits in enumerate(glyph):
                for col_idx in range(5):
                    if bits & (1 << (4 - col_idx)):
                        for sy in range(pixel_scale):
                            for sx in range(pixel_scale):
                                px = cursor_x + col_idx * pixel_scale + sx
                                py = y0 + row_idx * pixel_scale + sy + dy_j
                                if texture == "crayon" and self.rng.next() < 0.14:
                                    continue
                                self.set_px(px, py, col, alpha)
            cursor_x += 6 * pixel_scale

    def render(self) -> None:
        auto_double = bool(self.style["auto_double"])
        for op in self.spec.get("ops", []):  # type: ignore[attr-defined]
            kind = op.get("op")
            passes = 2 if (op.get("double") or (auto_double and kind in ("rect", "roundRect", "ellipse", "line", "curve"))) else 1
            if kind == "solidRoundRect":
                self.solid_round_rect(op)
            elif kind == "solidEllipse":
                self.solid_ellipse(op)
            elif kind == "solidPoly":
                self.solid_poly(op)
            elif kind in ("fillRect", "hatchRect"):
                x, y, w, h = float(op["x"]), float(op["y"]), float(op["w"]), float(op["h"])
                self.scribble_fill(x, y, w, h, lambda px, py, x=x, y=y, w=w, h=h: x <= px <= x + w and y <= py <= y + h, op, separate=(kind == "hatchRect"))
            elif kind in ("fillEllipse", "hatchEllipse"):
                cx, cy = float(op["cx"]), float(op["cy"])
                rx, ry = float(op["rx"]) or 1.0, float(op["ry"]) or 1.0
                self.scribble_fill(
                    cx - rx, cy - ry, rx * 2.0, ry * 2.0,
                    lambda px, py, cx=cx, cy=cy, rx=rx, ry=ry: ((px - cx) / rx) ** 2 + ((py - cy) / ry) ** 2 <= 1.0,
                    op, separate=(kind == "hatchEllipse"),
                )
            elif kind in ("fillPoly", "hatchPoly"):
                pts = op["points"]
                xs = [float(p[0]) for p in pts]
                ys = [float(p[1]) for p in pts]
                min_x, min_y = min(xs), min(ys)
                self.scribble_fill(
                    min_x, min_y, max(xs) - min_x, max(ys) - min_y,
                    lambda px, py, pts=pts: point_in_poly(px, py, pts),
                    op, separate=(kind == "hatchPoly"),
                )
            elif kind == "line":
                for _ in range(passes):
                    self.shaky_line(op["points"], op)
            elif kind == "curve":
                pts = bezier_points(op["points"], int(op.get("steps", 18)))
                for _ in range(passes):
                    self.shaky_line(pts, op)
            elif kind == "rect":
                x, y, w, h = float(op["x"]), float(op["y"]), float(op["w"]), float(op["h"])
                pts = [(x, y), (x + w, y), (x + w, y + h), (x, y + h), (x, y)]
                for _ in range(passes):
                    self.shaky_line(pts, op)
            elif kind == "roundRect":
                pts = round_rect_points(float(op["x"]), float(op["y"]), float(op["w"]), float(op["h"]), float(op.get("r", 10.0)))
                for _ in range(passes):
                    self.shaky_line(pts, op)
            elif kind == "ellipse":
                for _ in range(passes):
                    self.shaky_ellipse(op)
            elif kind == "arrow":
                pts = op["points"]
                self.shaky_line(pts, op)
                if len(pts) >= 2:
                    x0, y0 = float(pts[-2][0]), float(pts[-2][1])
                    x1, y1 = float(pts[-1][0]), float(pts[-1][1])
                    ang = math.atan2(y1 - y0, x1 - x0)
                    hl = float(op.get("head", 10.0))
                    head_pts = [
                        (x1 - math.cos(ang - 0.55) * hl, y1 - math.sin(ang - 0.55) * hl),
                        (x1, y1),
                        (x1 - math.cos(ang + 0.55) * hl, y1 - math.sin(ang + 0.55) * hl),
                    ]
                    self.shaky_line(head_pts, {**op, "overshoot": 0.6})
            elif kind == "dot":
                col = self.resolve_rgb(op.get("color"), bool(op.get("accent", False)))
                self.dot(
                    float(op["x"]), float(op["y"]), float(op.get("size", 3)), col,
                    str(op.get("texture", self.style["texture"])), float(op.get("alpha", 1.0)),
                )
            elif kind == "label":
                self.draw_label(op)
            elif kind == "bubble":
                x, y, w, h = float(op["x"]), float(op["y"]), float(op["w"]), float(op["h"])
                fill_col = str(op.get("fill", "#ffffff"))
                stroke_col = str(op.get("color", self.style["ink"]))
                r = float(op.get("r", 8.0 if self.style["fidelity"] == "sketch" else 0.0))
                if self.transparent:
                    self.solid_round_rect({"x": x, "y": y, "w": w, "h": h, "r": r, "color": fill_col, "accent": bool(op.get("accent", False))})
                self.scribble_fill(
                    x, y, w, h,
                    lambda px, py, x=x, y=y, w=w, h=h: x <= px <= x + w and y <= py <= y + h,
                    {**op, "color": fill_col, "angle": 0.08, "spacing": float(op.get("spacing", 3.6)), "slop": 1.8},
                )
                box_pts = round_rect_points(x, y, w, h, r)
                self.shaky_line(box_pts, {**op, "color": stroke_col, "size": float(op.get("size", 2))})
                tail = op.get("tail")
                if tail and len(tail) == 2:
                    tx, ty = float(tail[0]), float(tail[1])
                    anchor_x = max(x + 8.0, min(x + w - 8.0, tx))
                    anchor_y = y + h if ty >= y + h / 2.0 else y
                    self.shaky_line(
                        [(anchor_x - 5.0, anchor_y), (tx, ty), (anchor_x + 5.0, anchor_y)],
                        {**op, "color": stroke_col, "size": float(op.get("size", 2)), "overshoot": 0.6},
                    )
                self.draw_label(
                    {**op, "x": x + w / 2, "y": y + h / 2, "align": "center",
                     "color": op.get("textColor", stroke_col)},
                    centered=True,
                )

    def to_png_bytes(self, scale: int = 4) -> bytes:
        scale = max(1, int(scale))
        out_w = self.w * scale
        out_h = self.h * scale
        bpp = 4 if self.transparent else 3
        color_type = 6 if self.transparent else 2
        raw = bytearray()
        for y in range(self.h):
            row_start = y * self.w * 4
            if scale == 1 and self.transparent:
                scaled_row = bytes(self.buf[row_start : row_start + self.w * 4])
            else:
                line = bytearray(out_w * bpp)
                dst = 0
                if self.transparent:
                    for x in range(self.w):
                        src = row_start + x * 4
                        r, g, b, a = self.buf[src], self.buf[src + 1], self.buf[src + 2], self.buf[src + 3]
                        for _ in range(scale):
                            line[dst] = r
                            line[dst + 1] = g
                            line[dst + 2] = b
                            line[dst + 3] = a
                            dst += 4
                else:
                    for x in range(self.w):
                        src = row_start + x * 4
                        r, g, b = self.buf[src], self.buf[src + 1], self.buf[src + 2]
                        for _ in range(scale):
                            line[dst] = r
                            line[dst + 1] = g
                            line[dst + 2] = b
                            dst += 3
                scaled_row = bytes(line)
            for _ in range(scale):
                raw.append(0)
                raw.extend(scaled_row)

        def chunk(tag: bytes, data: bytes) -> bytes:
            return (
                struct.pack("!I", len(data))
                + tag
                + data
                + struct.pack("!I", zlib.crc32(tag + data) & 0xFFFFFFFF)
            )

        ihdr = struct.pack("!IIBBBBB", out_w, out_h, 8, color_type, 0, 0, 0)
        idat = zlib.compress(bytes(raw), level=6)
        return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) + chunk(b"IDAT", idat) + chunk(b"IEND", b"")


JS_RUNTIME_SOURCE = r"""(() => {
  if (window.ClumsyDoodle) return;
  const FIDELITIES = {
    toddler: { jitter:2.5, slop:4.5, spacing:5.2, wobble:0.19, overshoot:3.4, step:6, pixelated:true },
    clumsy:  { jitter:1.8, slop:3.0, spacing:4.6, wobble:0.12, overshoot:2.2, step:6, pixelated:true },
    sketch:  { jitter:0.65, slop:1.4, spacing:5.5, wobble:0.035, overshoot:1.3, step:8, pixelated:false },
  };
  const MEDIUMS = {
    mspaint: { bg:'#ffffff', paper_grain:0, ink:'#111111', texture:'pixel' },
    pencil:  { bg:'#f8f6ef', paper_grain:7, ink:'#2c2f33', texture:'pencil' },
    crayon:  { bg:'#fbf9f2', paper_grain:6, ink:'#181818', texture:'crayon' },
  };
  const PRESETS = {
    clumsy:          { fidelity:'clumsy',  medium:'mspaint', color:'full',   auto_double:false },
    messy:           { fidelity:'toddler', medium:'mspaint', color:'full',   auto_double:false },
    crayon:          { fidelity:'clumsy',  medium:'crayon',  color:'full',   jitter:2.3, slop:4.2, spacing:4.0, wobble:0.17, overshoot:3.0, auto_double:false },
    cursed:          { fidelity:'toddler', medium:'mspaint', color:'full',   jitter:2.4, slop:4.2, spacing:4.8, wobble:0.24, overshoot:3.8, auto_double:true },
    'neat-rough':    { fidelity:'clumsy',  medium:'mspaint', color:'full',   jitter:1.1, slop:1.8, spacing:4.0, wobble:0.07, overshoot:1.2, auto_double:false },
    'pencil-sketch': { fidelity:'sketch',  medium:'pencil',  color:'accent', auto_double:false },
  };
  const NAMED = {
    black:'#111111', white:'#ffffff', red:'#ff2a2a', blue:'#1e90ff', green:'#2ecc71',
    yellow:'#ffe066', orange:'#ff922b', purple:'#9b59b6', pink:'#ff85c0',
    gray:'#8f9396', grey:'#8f9396', brown:'#8b4513', cyan:'#2eb5ff',
  };
  const makeRng = (seed) => { let s = (seed >>> 0) || 1; return () => ((s = (s * 1664525 + 1013904223) >>> 0) / 4294967296); };
  const clamp = (v) => v < 0 ? 0 : (v > 255 ? 255 : Math.round(v));
  function normalizeColor(c, fallback = '#111111') {
    const raw = String(c || fallback).trim().toLowerCase();
    return NAMED[raw] || raw;
  }
  function parseHex(h) {
    h = normalizeColor(h).replace('#', '');
    if (h.length === 3) h = h[0]+h[0]+h[1]+h[1]+h[2]+h[2];
    return [parseInt(h.slice(0,2),16), parseInt(h.slice(2,4),16), parseInt(h.slice(4,6),16)];
  }
  function toMono(hex) {
    const [r, g, b] = parseHex(hex), y = clamp(0.299*r + 0.587*g + 0.114*b);
    return '#' + y.toString(16).padStart(2,'0').repeat(3);
  }
  function isTransparentBg(spec) {
    if (spec.transparent) return true;
    const bg = String(spec.bg || '').trim().toLowerCase();
    return bg === 'transparent' || bg === 'none' || bg === 'clear';
  }
  const inPoly = (px, py, pts) => {
    let inside = false;
    for (let i = 0, j = pts.length - 1; i < pts.length; j = i++) {
      const [xi, yi] = pts[i], [xj, yj] = pts[j];
      if (((yi > py) !== (yj > py)) && (px < ((xj - xi) * (py - yi)) / (yj - yi + 1e-9) + xi)) inside = !inside;
    }
    return inside;
  };
  function roundRectPts(x, y, w, h, r) {
    r = Math.min(Math.max(0, r || 0), w / 2, h / 2);
    if (r <= 1) return [[x,y],[x+w,y],[x+w,y+h],[x,y+h],[x,y]];
    const pts = [], corners = [[x+w-r,y+r,-Math.PI/2,0],[x+w-r,y+h-r,0,Math.PI/2],[x+r,y+h-r,Math.PI/2,Math.PI],[x+r,y+r,Math.PI,Math.PI*1.5]];
    for (const [cx, cy, a0, a1] of corners) for (let k = 0; k <= 4; k++) { const a = a0 + (a1-a0)*(k/4); pts.push([cx+Math.cos(a)*r, cy+Math.sin(a)*r]); }
    pts.push(pts[0]); return pts;
  }
  function bezierPts(pts, steps = 18) {
    const out = [];
    if (pts.length === 3) {
      const [[x0,y0],[x1,y1],[x2,y2]] = pts;
      for (let i = 0; i <= steps; i++) { const t = i/steps, m = 1-t; out.push([m*m*x0+2*m*t*x1+t*t*x2, m*m*y0+2*m*t*y1+t*t*y2]); }
    } else if (pts.length >= 4) {
      const [[x0,y0],[x1,y1],[x2,y2],[x3,y3]] = pts;
      for (let i = 0; i <= steps; i++) { const t = i/steps, m = 1-t; out.push([m**3*x0+3*m*m*t*x1+3*m*t*t*x2+t**3*x3, m**3*y0+3*m*m*t*y1+3*m*t*t*y2+t**3*y3]); }
    }
    return out.length ? out : pts;
  }
  const defDim = 500;
  const pixelFont = __PIXEL_FONT__;
  const handFonts = '"HanziPen SC","Hannotate SC","Kaiti SC","PingFang SC","Comic Sans MS",sans-serif';
  const fontAliases = {
    hand: 'HanziPen SC', hanzipen: 'HanziPen SC', hannotate: 'Hannotate SC',
    wawati: 'Wawati SC', lingwai: 'LingWai SC', kaiti: 'Kaiti SC',
  };
  function resolveStyle(spec) {
    const p = PRESETS[spec.preset || 'clumsy'] || PRESETS.clumsy;
    const fName = spec.fidelity || p.fidelity, mName = spec.medium || p.medium;
    const fid = FIDELITIES[fName] || FIDELITIES.clumsy, med = MEDIUMS[mName] || MEDIUMS.mspaint;
    const st = { ...fid, ...med, fidelity: fName, medium: mName, color: spec.color || p.color, auto_double: !!p.auto_double, transparent: isTransparentBg(spec) };
    if (!spec.fidelity && !spec.medium) for (const k of ['jitter','slop','spacing','wobble','overshoot']) if (p[k] !== undefined) st[k] = p[k];
    const minDim = Math.min(spec.width ?? defDim, spec.height ?? defDim);
    if ((fName === 'clumsy' || fName === 'toddler') && minDim < 160 && !spec.rawScale) {
      const f = Math.max(0.55, minDim / 200);
      st.jitter = +(st.jitter * f).toFixed(3);
      st.slop = +(st.slop * f).toFixed(3);
      st.overshoot = +(st.overshoot * f).toFixed(3);
      st.wobble = +(st.wobble * Math.max(0.65, f)).toFixed(4);
    }
    for (const k of ['jitter','slop','spacing','wobble','overshoot','step']) if (spec[k] !== undefined) st[k] = Number(spec[k]);
    return st;
  }
  function render(canvas, spec) {
    const st = resolveStyle(spec);
    const width = spec.width ?? defDim, height = spec.height ?? defDim;
    if (canvas.width !== width) canvas.width = width;
    if (canvas.height !== height) canvas.height = height;
    const ctx = canvas.getContext('2d');
    const w = canvas.width, h = canvas.height;
    canvas.classList.toggle('pixelated', !!st.pixelated);
    if (st.pixelated) canvas.style.imageRendering = 'pixelated';
    const rng = makeRng(spec.seed ?? 42), rand = (a, b) => a + rng() * (b - a);
    const resolveColor = (c, isAcc) => { const b = normalizeColor(c, st.ink); return (st.color === 'mono' || (st.color === 'accent' && !isAcc)) ? toMono(b) : b; };
    if (st.transparent) {
      ctx.clearRect(0, 0, w, h);
    } else if (st.paper_grain > 0) {
      const img = ctx.createImageData(w, h), [r, g, b] = parseHex(spec.bg || st.bg), gr = st.paper_grain;
      for (let i = 0; i < img.data.length; i += 4) { const n = rand(-gr, gr); img.data[i]=clamp(r+n); img.data[i+1]=clamp(g+n); img.data[i+2]=clamp(b+n); img.data[i+3]=255; }
      ctx.putImageData(img, 0, 0);
    } else {
      ctx.fillStyle = normalizeColor(spec.bg || st.bg);
      ctx.fillRect(0, 0, w, h);
    }
    function drawText(op, x, y, align, color, centered = false) {
      const text = String(op.text ?? '');
      if (!text) return;
      const requested = op.font || '';
      const name = requested.toLowerCase();
      const fs = op.fontSize ?? ((op.scale ?? 2) * 11);
      ctx.save();
      ctx.fillStyle = resolveColor(color, op.accent);
      ctx.globalAlpha = op.alpha ?? 1;
      if (name === 'pixel') {
        const characters = Array.from(text.toUpperCase());
        const scale = Math.max(1, op.fontSize == null ? Math.trunc(op.scale ?? (centered ? 1 : 2)) : Math.round(fs / 7));
        const left = Math.round(x - align * (characters.length * 6 - 1) * scale);
        const top = Math.round(y - (centered ? 7 * scale / 2 : 0));
        for (const [i, ch] of characters.entries()) {
          const glyph = pixelFont[ch] ?? pixelFont['?'];
          glyph.forEach((row, dy) => {
            for (let dx = 0; dx < 5; dx++) {
              if (row & (1 << (4 - dx))) ctx.fillRect(left + (i * 6 + dx) * scale, top + dy * scale, scale, scale);
            }
          });
        }
      } else {
        const family = fontAliases[name] || (/\.(ttf|otf)$/i.test(requested) ? '' : requested);
        const stack = !requested && op.mono
          ? 'ui-monospace,Menlo,monospace'
          : family && family !== 'HanziPen SC' ? `${JSON.stringify(family)},${handFonts}` : handFonts;
        ctx.font = `${!requested && op.mono ? 700 : 500} ${Math.max(1, fs)}px ${stack}`;
        ctx.textAlign = 'left';
        ctx.textBaseline = 'alphabetic';
        const bounds = ctx.measureText(text);
        const textWidth = bounds.actualBoundingBoxLeft + bounds.actualBoundingBoxRight;
        const textHeight = bounds.actualBoundingBoxAscent + bounds.actualBoundingBoxDescent;
        ctx.fillText(text, Math.round(x - textWidth * align) + bounds.actualBoundingBoxLeft,
          Math.round(y - (centered ? textHeight / 2 : 0)) + bounds.actualBoundingBoxAscent);
      }
      ctx.restore();
    }
    function dot(x, y, size, color, texture, alpha = 1) {
      const ix = Math.round(x), iy = Math.round(y);
      if (texture === 'pencil') {
        const [r0, g0, b0] = parseHex(color), r = Math.max(0.55, size * 0.55), ir = Math.ceil(r);
        for (let dy = -ir; dy <= ir; dy++) for (let dx = -ir; dx <= ir; dx++) {
          const d = Math.hypot(dx, dy);
          if (d <= r + 0.4) {
            const a = Math.min(1, alpha * Math.max(0, 1 - d / (r + 0.55)) * (0.65 + 0.35 * rng()));
            if (a > 0.05) { ctx.fillStyle = `rgba(${r0},${g0},${b0},${a.toFixed(3)})`; ctx.fillRect(ix+dx, iy+dy, 1, 1); }
          }
        }
        return;
      }
      if (texture === 'crayon') {
        const [r0, g0, b0] = parseHex(color), r = Math.max(1, Math.round(size * 0.72)), r2 = r * r + 0.5;
        for (let dy = -r; dy <= r; dy++) for (let dx = -r; dx <= r; dx++) {
          const d2 = dx*dx + dy*dy;
          if (d2 <= r2 && rng() < (d2 <= r2 * 0.45 ? 0.82 : 0.56)) {
            const v = Math.round(rand(-14, 15));
            ctx.fillStyle = `rgba(${clamp(r0+v)},${clamp(g0+v)},${clamp(b0+v)},${alpha})`;
            ctx.fillRect(ix+dx, iy+dy, 1, 1);
          }
        }
        return;
      }
      ctx.save(); ctx.fillStyle = color; ctx.globalAlpha = alpha;
      const isz = Math.max(1, Math.round(size));
      if (isz <= 1) ctx.fillRect(ix, iy, 1, 1);
      else if (isz === 2) ctx.fillRect(ix, iy, 2, 2);
      else {
        const r = Math.floor(isz / 2);
        for (let dy = -r; dy <= r; dy++) for (let dx = -r; dx <= r; dx++)
          if (dx*dx + dy*dy <= r*r + 0.5) ctx.fillRect(ix+dx, iy+dy, 1, 1);
      }
      ctx.restore();
    }
    function rawLine(x0, y0, x1, y1, size, color, texture, alpha = 1) {
      x0 = Math.round(x0); y0 = Math.round(y0); x1 = Math.round(x1); y1 = Math.round(y1);
      const dx = Math.abs(x1 - x0), dy = Math.abs(y1 - y0), sx = x0 < x1 ? 1 : -1, sy = y0 < y1 ? 1 : -1;
      let err = dx - dy;
      while (true) {
        dot(x0, y0, size, color, texture, alpha);
        if (x0 === x1 && y0 === y1) break;
        const e2 = 2 * err;
        if (e2 > -dy) { err -= dy; x0 += sx; }
        if (e2 < dx) { err += dx; y0 += sy; }
      }
    }
    function shakyLine(pts, op = {}) {
      if (!pts || pts.length < 2) return;
      const texture = op.texture || st.texture, color = resolveColor(op.color, op.accent);
      const size = op.size ?? (texture === 'pencil' ? 1.8 : 2), js = op.jitterScale ?? 1;
      const jitter = op.jitter ?? st.jitter * js, step = op.step ?? st.step, overshoot = op.overshoot ?? st.overshoot * js;
      const alpha = op.alpha ?? 1;
      const out = []; let dx = 0, dy = 0;
      for (let i = 0; i < pts.length - 1; i++) {
        let [x0, y0] = pts[i], [x1, y1] = pts[i + 1];
        const segLen = Math.hypot(x1 - x0, y1 - y0) || 1;
        if (i === 0 && overshoot) { const ov = rand(-0.5, overshoot); x0 -= ((x1-x0)/segLen)*ov; y0 -= ((y1-y0)/segLen)*ov; }
        if (i === pts.length - 2 && overshoot) { const ov = rand(-0.5, overshoot); x1 += ((x1-x0)/segLen)*ov; y1 += ((y1-y0)/segLen)*ov; }
        const n = Math.max(2, Math.ceil(Math.hypot(x1 - x0, y1 - y0) / step));
        for (let k = 0; k <= n; k++) {
          if (i > 0 && k === 0) continue;
          const t = k / n;
          dx = dx * 0.62 + rand(-jitter, jitter) * 0.55;
          dy = dy * 0.62 + rand(-jitter, jitter) * 0.55;
          out.push([x0 + (x1 - x0)*t + dx + rand(-jitter*0.45, jitter*0.45), y0 + (y1 - y0)*t + dy + rand(-jitter*0.45, jitter*0.45)]);
        }
      }
      const tot = Math.max(1, out.length - 1);
      for (let i = 0; i < tot; i++) {
        const taper = texture === 'pencil' ? (0.62 + 0.38 * Math.sin((i / tot) * Math.PI)) : 1;
        rawLine(out[i][0], out[i][1], out[i+1][0], out[i+1][1], size, color, texture, alpha * taper);
      }
    }
    function scribbleFill(box, inside, op = {}, separate = false) {
      const texture = op.texture || st.texture, isPencil = texture === 'pencil';
      const color = op.color || ((separate || isPencil) ? '#666666' : '#ffe066');
      const size = op.size ?? ((separate || isPencil) ? 1.2 : 3);
      const spacing = op.spacing ?? st.spacing;
      const angle = op.angle ?? (separate ? -0.68 : -0.45);
      const slop = op.slop ?? st.slop * ((separate || isPencil) ? 0.55 : 1);
      const alpha = op.alpha ?? ((separate || isPencil) ? 0.52 : 1);
      const passes = op.cross ? [angle, angle + 1.35] : [angle];
      for (const ang of passes) {
        const cosA = Math.cos(ang), sinA = Math.sin(ang);
        const cx = box.x + box.w / 2, cy = box.y + box.h / 2, diag = Math.hypot(box.w, box.h);
        let dir = 1, prev = null;
        for (let u = -diag / 2; u <= diag / 2; u += Math.max(1.6, spacing + rand(-0.7, 0.9))) {
          const hits = [];
          for (let v = -diag / 2; v <= diag / 2; v += 2.2) {
            const px = cx + u*cosA - v*sinA, py = cy + u*sinA + v*cosA;
            if (inside(px, py)) hits.push([px, py]);
          }
          if (hits.length < 2) { prev = null; continue; }
          const pa = dir > 0 ? hits[0] : hits[hits.length - 1], pb = dir > 0 ? hits[hits.length - 1] : hits[0];
          const a = [pa[0] + rand(-slop, slop), pa[1] + rand(-slop, slop)], bb = [pb[0] + rand(-slop, slop), pb[1] + rand(-slop, slop)];
          if (!separate && prev && Math.hypot(prev[0]-a[0], prev[1]-a[1]) < 24 && rng() < 0.72) shakyLine([prev, a], { color, accent:op.accent, size, jitter:0.7, step:7, overshoot:0, texture, alpha });
          shakyLine([a, bb], { color, accent:op.accent, size, jitter:(separate||isPencil)?0.5:1.2, step:8, overshoot:separate?0.8:1.4, texture, alpha });
          prev = bb; dir *= -1;
        }
      }
    }
    for (const op of spec.ops || []) {
      const passes = (op.double || (st.auto_double && ['rect','roundRect','ellipse','line','curve'].includes(op.op))) ? 2 : 1;
      if (op.op === 'solidRoundRect') {
        ctx.save(); ctx.fillStyle = resolveColor(op.color || '#ffffff', op.accent); ctx.globalAlpha = op.alpha ?? 1;
        const pts = roundRectPts(op.x, op.y, op.w, op.h, op.r ?? 8);
        ctx.beginPath(); ctx.moveTo(pts[0][0], pts[0][1]); for (let i = 1; i < pts.length; i++) ctx.lineTo(pts[i][0], pts[i][1]); ctx.closePath(); ctx.fill(); ctx.restore();
      }
      else if (op.op === 'solidEllipse') {
        ctx.save(); ctx.fillStyle = resolveColor(op.color || '#ffffff', op.accent); ctx.globalAlpha = op.alpha ?? 1;
        ctx.beginPath(); ctx.ellipse(op.cx, op.cy, Math.max(0.5, op.rx), Math.max(0.5, op.ry), 0, 0, Math.PI * 2); ctx.fill(); ctx.restore();
      }
      else if (op.op === 'solidPoly') {
        if (op.points && op.points.length >= 3) {
          ctx.save(); ctx.fillStyle = resolveColor(op.color || '#ffffff', op.accent); ctx.globalAlpha = op.alpha ?? 1;
          ctx.beginPath(); ctx.moveTo(op.points[0][0], op.points[0][1]); for (let i = 1; i < op.points.length; i++) ctx.lineTo(op.points[i][0], op.points[i][1]); ctx.closePath(); ctx.fill(); ctx.restore();
        }
      }
      else if (op.op === 'fillRect' || op.op === 'hatchRect') scribbleFill(op, (px, py) => px >= op.x && px <= op.x + op.w && py >= op.y && py <= op.y + op.h, op, op.op === 'hatchRect');
      else if (op.op === 'fillEllipse' || op.op === 'hatchEllipse') scribbleFill({ x:op.cx-op.rx, y:op.cy-op.ry, w:op.rx*2, h:op.ry*2 }, (px, py) => ((px-op.cx)/(op.rx||1))**2 + ((py-op.cy)/(op.ry||1))**2 <= 1, op, op.op === 'hatchEllipse');
      else if (op.op === 'fillPoly' || op.op === 'hatchPoly') {
        const xs = op.points.map(p=>p[0]), ys = op.points.map(p=>p[1]), mx = Math.min(...xs), my = Math.min(...ys);
        scribbleFill({ x:mx, y:my, w:Math.max(...xs)-mx, h:Math.max(...ys)-my }, (px, py) => inPoly(px, py, op.points), op, op.op === 'hatchPoly');
      }
      else if (op.op === 'line') { for (let k = 0; k < passes; k++) shakyLine(op.points, op); }
      else if (op.op === 'curve') { const pts = bezierPts(op.points, op.steps ?? 18); for (let k = 0; k < passes; k++) shakyLine(pts, op); }
      else if (op.op === 'rect') { const pts = [[op.x,op.y],[op.x+op.w,op.y],[op.x+op.w,op.y+op.h],[op.x,op.y+op.h],[op.x,op.y]]; for (let k = 0; k < passes; k++) shakyLine(pts, op); }
      else if (op.op === 'roundRect') { const pts = roundRectPts(op.x, op.y, op.w, op.h, op.r ?? 10); for (let k = 0; k < passes; k++) shakyLine(pts, op); }
      else if (op.op === 'ellipse') {
        const steps = op.steps ?? 22, start = op.start ?? 0, end = op.end ?? (Math.PI*2 + rand(-0.18,0.28)), wb = op.wobble ?? st.wobble * (op.jitterScale ?? 1), p1 = rand(0,6.28), p2 = rand(0,6.28), pts = [];
        for (let i = 0; i <= steps; i++) { const a = start + (end-start)*(i/steps), mod = 1 + wb*Math.sin(a*2+p1) + wb*0.55*Math.cos(a*3+p2); pts.push([op.cx+Math.cos(a)*op.rx*mod, op.cy+Math.sin(a)*op.ry*mod]); }
        for (let k = 0; k < passes; k++) shakyLine(pts, op);
      }
      else if (op.op === 'arrow') {
        shakyLine(op.points, op);
        if (op.points.length >= 2) {
          const [x0, y0] = op.points[op.points.length - 2], [x1, y1] = op.points[op.points.length - 1];
          const a = Math.atan2(y1 - y0, x1 - x0), hl = op.head ?? 10;
          shakyLine([[x1-Math.cos(a-0.55)*hl,y1-Math.sin(a-0.55)*hl],[x1,y1],[x1-Math.cos(a+0.55)*hl,y1-Math.sin(a+0.55)*hl]], { ...op, overshoot:0.6 });
        }
      }
      else if (op.op === 'dot') dot(op.x, op.y, op.size ?? 3, resolveColor(op.color, op.accent), op.texture || st.texture, op.alpha ?? 1);
      else if (op.op === 'label') {
        const align = op.align === 'center' ? 0.5 : op.align === 'right' ? 1 : 0;
        drawText(op, op.x ?? 0, op.y ?? 0, align, op.color);
      }
      else if (op.op === 'bubble') {
        const fill = op.fill || '#ffffff', stroke = op.color || st.ink;
        const r = op.r ?? (st.fidelity === 'sketch' ? 8 : 0);
        if (st.transparent) {
          ctx.save(); ctx.fillStyle = resolveColor(fill, op.accent);
          const bpts = roundRectPts(op.x, op.y, op.w, op.h, r);
          ctx.beginPath(); ctx.moveTo(bpts[0][0], bpts[0][1]); for (let i = 1; i < bpts.length; i++) ctx.lineTo(bpts[i][0], bpts[i][1]); ctx.closePath(); ctx.fill(); ctx.restore();
        }
        scribbleFill(op, (px, py) => px >= op.x && px <= op.x + op.w && py >= op.y && py <= op.y + op.h, { ...op, color:fill, angle:0.08, spacing:3.6, slop:1.8 });
        const pts = roundRectPts(op.x, op.y, op.w, op.h, r);
        shakyLine(pts, { ...op, color:stroke, size:op.size ?? 2 });
        if (op.tail && op.tail.length === 2) {
          const [tx, ty] = op.tail, ax = Math.max(op.x+8, Math.min(op.x+op.w-8, tx)), ay = ty >= op.y+op.h/2 ? op.y+op.h : op.y;
          shakyLine([[ax-5, ay], [tx, ty], [ax+5, ay]], { ...op, color:stroke, size:op.size ?? 2, overshoot:0.6 });
        }
        drawText(op, op.x + op.w / 2, op.y + op.h / 2, 0.5, op.textColor || stroke, true);
      }
    }
  }
  function mountAll(root = document) {
    for (const el of root.querySelectorAll('canvas[data-doodle-spec]')) {
      try {
        const raw = el.getAttribute('data-doodle-spec');
        const spec = raw.startsWith('#') ? JSON.parse(document.querySelector(raw).textContent) : JSON.parse(raw);
        render(el, spec);
      } catch (e) { console.error('ClumsyDoodle mount error:', e); }
    }
  }
  window.ClumsyDoodle = { render, mountAll, resolveStyle };
})();""".replace("__PIXEL_FONT__", json.dumps(FONT_5X7, separators=(",", ":")))


def build_standalone_html(spec: Dict[str, object], title: str = "Clumsy Doodle") -> str:
    style = resolve_style(spec)
    w = int(spec.get("width", DEFAULT_DIM))
    h = int(spec.get("height", DEFAULT_DIM))
    pixel_cls = "pixelated" if style["pixelated"] else ""
    frame_cls = "frame checker" if style["transparent"] else "frame"
    spec_json = json.dumps(spec, ensure_ascii=False, indent=2).replace("</", "<\\/")
    safe_title = html_mod.escape(title)
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width,initial-scale=1" />
<title>{safe_title}</title>
<style>
  * {{ box-sizing: border-box; }}
  body {{
    margin: 0; padding: 20px; background: #f6f4ef; color: #222;
    font-family: ui-monospace, SFMono-Regular, Menlo, monospace;
    display: flex; flex-direction: column; align-items: center; gap: 12px;
  }}
  .frame {{
    width: min(100%, 520px); background: #fff; border: 2px solid #222;
    border-radius: 10px; overflow: hidden; box-shadow: 4px 5px 0 rgba(0,0,0,.14);
  }}
  .frame.checker {{
    background: repeating-conic-gradient(#e7e3d8 0% 25%, #ffffff 0% 50%) 0 0 / 16px 16px;
  }}
  canvas {{ display: block; width: 100%; height: auto; }}
  canvas.pixelated {{ image-rendering: pixelated; image-rendering: crisp-edges; }}
  .bar {{ display: flex; gap: 8px; flex-wrap: wrap; justify-content: center; }}
  button {{
    font: 700 12px/1 ui-monospace, Menlo, monospace; padding: 8px 14px;
    border: 2px solid #222; border-radius: 999px; background: #fff; cursor: pointer;
    box-shadow: 2px 2px 0 rgba(0,0,0,.12);
  }}
  button:active {{ transform: translate(1px, 1px); }}
</style>
</head>
<body>
  <div class="{frame_cls}"><canvas id="doodle" class="{pixel_cls}" width="{w}" height="{h}"></canvas></div>
  <div class="bar">
    <button id="reroll">Reroll Seed</button>
    <button id="save">Download PNG</button>
  </div>
<script id="doodle-spec" type="application/json">
{spec_json}
</script>
<script>
{JS_RUNTIME_SOURCE}
(() => {{
  const baseSpec = JSON.parse(document.getElementById('doodle-spec').textContent);
  const canvas = document.getElementById('doodle');
  let seed = baseSpec.seed ?? 42;
  const draw = () => window.ClumsyDoodle.render(canvas, {{ ...baseSpec, seed }});
  draw();
  document.getElementById('reroll').onclick = () => {{ seed = (seed * 31 + 17) % 99991; draw(); }};
  document.getElementById('save').onclick = () => {{
    const out = document.createElement('canvas');
    const sc = baseSpec.scale ?? (canvas.width >= 400 ? 2 : 4);
    out.width = canvas.width * sc; out.height = canvas.height * sc;
    const octx = out.getContext('2d');
    octx.imageSmoothingEnabled = !canvas.classList.contains('pixelated');
    octx.drawImage(canvas, 0, 0, out.width, out.height);
    const a = document.createElement('a'); a.download = 'clumsy-doodle.png'; a.href = out.toDataURL('image/png'); a.click();
  }};
}})();
</script>
</body>
</html>
"""


def build_embed_snippet(
    spec: Dict[str, object],
    canvas_id: str = "clumsy-doodle",
    include_runtime: bool = True,
    declarative: bool = False,
) -> str:
    style = resolve_style(spec)
    w = int(spec.get("width", DEFAULT_DIM))
    h = int(spec.get("height", DEFAULT_DIM))
    pixel_style = "image-rendering:pixelated;image-rendering:crisp-edges;" if style["pixelated"] else ""
    safe_id = html_mod.escape(canvas_id, quote=True)
    spec_json = json.dumps(spec, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    runtime_tag = f"<script>\n{JS_RUNTIME_SOURCE}\n</script>\n" if include_runtime else ""
    if declarative:
        spec_id = f"{canvas_id}-spec"
        safe_spec_id = html_mod.escape(spec_id, quote=True)
        mount_tag = "<script>window.ClumsyDoodle.mountAll();</script>\n" if include_runtime else ""
        return (
            f'<script id="{safe_spec_id}" type="application/json">{spec_json}</script>\n'
            f'<canvas id="{safe_id}" data-doodle-spec="#{safe_spec_id}" width="{w}" height="{h}" '
            f'style="display:block;max-width:100%;height:auto;{pixel_style}"></canvas>\n'
            f'{runtime_tag}'
            f'{mount_tag}'
        )
    return (
        f'<canvas id="{safe_id}" width="{w}" height="{h}" '
        f'style="display:block;max-width:100%;height:auto;{pixel_style}"></canvas>\n'
        f'{runtime_tag}'
        f'<script>window.ClumsyDoodle.render(document.getElementById({json.dumps(canvas_id)}), {spec_json});</script>\n'
    )


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        description="Render a clumsy MS Paint, crayon, or pencil-sketch doodle JSON spec to PNG / HTML / embeddable JS (zero dependencies)."
    )
    parser.add_argument("spec", nargs="?", help="Path to JSON spec file, or '-' to read from stdin (optional when using --runtime-js alone).")
    parser.add_argument("--spec", "--in", dest="spec_opt", help="Alias for the positional spec path (accepts file path or '-').")
    parser.add_argument("-o", "--output", "--out", dest="output", help="Output PNG file path.")
    parser.add_argument("--html", help="Optional standalone interactive HTML output path.")
    parser.add_argument("--embed", help="Optional chromeless embeddable HTML snippet path (ideal for cards/articles).")
    parser.add_argument("--declarative", action="store_true", help="With --embed, emit a <script type=application/json> + <canvas data-doodle-spec=...> pair for ClumsyDoodle.mountAll().")
    parser.add_argument("--runtime-js", help="Optional path to write the reusable browser JS runtime (window.ClumsyDoodle).")
    parser.add_argument("--canvas-id", default="clumsy-doodle", help="Canvas DOM id used by --embed.")
    parser.add_argument("--no-runtime", action="store_true", help="Omit inline runtime in --embed (use when sharing one --runtime-js across multiple canvases).")
    parser.add_argument("--preset", choices=sorted(PRESETS.keys()), help="Shortcut style preset.")
    parser.add_argument("--fidelity", choices=sorted(FIDELITIES.keys()), help="Override abstraction/detail dial.")
    parser.add_argument("--medium", choices=sorted(MEDIUMS.keys()), help="Override drawing medium & paper.")
    parser.add_argument("--color", choices=["full", "accent", "mono"], help="Override color mode.")
    parser.add_argument("--transparent", action="store_true", help="Render with a transparent outer background (RGBA8 PNG / transparent Canvas, preserving interior white).")
    parser.add_argument("--seed", type=int, help="Override random seed.")
    parser.add_argument("--scale", type=int, help="Override integer PNG upscale factor.")
    args = parser.parse_args(argv)

    if not args.output and not args.html and not args.embed and not args.runtime_js:
        parser.error("Provide at least one of -o/--output, --html, --embed, or --runtime-js.")

    if args.runtime_js:
        rt_path = Path(args.runtime_js)
        rt_path.parent.mkdir(parents=True, exist_ok=True)
        rt_path.write_text(JS_RUNTIME_SOURCE + "\n", encoding="utf-8")
        print(f"Wrote JS runtime: {rt_path} ({len(JS_RUNTIME_SOURCE.encode('utf-8'))} bytes)")

    if not (args.output or args.html or args.embed):
        return 0

    if args.spec and args.spec_opt and args.spec != args.spec_opt:
        parser.error("Provide spec either as a positional argument or via --spec/--in, not both with different paths.")
    spec_source = args.spec or args.spec_opt
    if not spec_source:
        parser.error("A spec path (or '-') is required for -o/--output, --html, or --embed (positional or --spec/--in).")

    raw_text = sys.stdin.read() if spec_source == "-" else Path(spec_source).read_text(encoding="utf-8")
    spec = json.loads(raw_text)
    if args.preset is not None:
        spec["preset"] = args.preset
    if args.fidelity is not None:
        spec["fidelity"] = args.fidelity
    if args.medium is not None:
        spec["medium"] = args.medium
    if args.color is not None:
        spec["color"] = args.color
    if args.transparent:
        spec["bg"] = "transparent"
    if args.seed is not None:
        spec["seed"] = args.seed
    if args.scale is not None:
        spec["scale"] = args.scale

    st = resolve_style(spec)
    w = int(spec.get("width", DEFAULT_DIM))
    h = int(spec.get("height", DEFAULT_DIM))
    if float(st["small_canvas_scale"]) < 1.0:
        print(
            f"Warning: canvas {w}x{h} is small for {st['fidelity']}; auto-scaled jitter/slop by "
            f"{st['small_canvas_scale']:.2f}x. For recognizable character stickers, prefer >=400-500px "
            f"internal grid and shrink via CSS.",
            file=sys.stderr,
        )

    if args.output:
        renderer = DoodleRenderer(spec)
        renderer.render()
        out_path = Path(args.output)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        default_scale = 2 if renderer.w >= 400 else 4
        scale = int(spec.get("scale", default_scale))
        out_path.write_bytes(renderer.to_png_bytes(scale=scale))
        mode_tag = "RGBA" if renderer.transparent else "RGB"
        print(
            f"Wrote PNG: {out_path} ({renderer.w * scale}x{renderer.h * scale} {mode_tag}, "
            f"fidelity={st['fidelity']}, medium={st['medium']}, color={st['color']}, seed={spec.get('seed', 42)})"
        )

    if args.html:
        html_path = Path(args.html)
        html_path.parent.mkdir(parents=True, exist_ok=True)
        html_path.write_text(build_standalone_html(spec, title=html_path.stem), encoding="utf-8")
        print(f"Wrote HTML: {html_path}")

    if args.embed:
        embed_path = Path(args.embed)
        embed_path.parent.mkdir(parents=True, exist_ok=True)
        embed_path.write_text(
            build_embed_snippet(
                spec,
                canvas_id=args.canvas_id,
                include_runtime=not args.no_runtime,
                declarative=args.declarative,
            ),
            encoding="utf-8",
        )
        print(f"Wrote embed snippet: {embed_path}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
