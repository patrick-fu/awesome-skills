#!/usr/bin/env python3
"""Emit paper-ink-style base.css with WenKai Lite fonts inlined as data URIs, or patch an HTML file."""

from __future__ import annotations

import argparse
import base64
import json
from pathlib import Path
import re
import sys
import tempfile


ASSETS_DIR = Path(__file__).resolve().parent.parent / "assets"
FONT_URL_RE = re.compile(r'url\(\s*(["\']?)(fonts/[A-Za-z0-9._-]+\.woff2)\1\s*\)')


def inline_font_urls(text: str, assets_dir: Path = ASSETS_DIR) -> tuple[str, int]:
    cache: dict[str, str] = {}

    def replace(match: re.Match[str]) -> str:
        rel_path = match.group(2)
        if rel_path not in cache:
            font_path = assets_dir / rel_path
            if not font_path.is_file():
                raise FileNotFoundError(f"Missing bundled font: {font_path}")
            encoded = base64.b64encode(font_path.read_bytes()).decode("ascii")
            cache[rel_path] = f'url("data:font/woff2;base64,{encoded}")'
        return cache[rel_path]

    return FONT_URL_RE.subn(replace, text)


def build_inline_css(assets_dir: Path = ASSETS_DIR) -> str:
    base_css = assets_dir / "base.css"
    css_text = base_css.read_text(encoding="utf-8")
    inlined, count = inline_font_urls(css_text, assets_dir=assets_dir)
    if count == 0:
        raise ValueError(f"No relative fonts/*.woff2 URLs found in {base_css}")
    return inlined


def write_atomic(target: Path, content: str) -> None:
    target.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(
        "w", encoding="utf-8", dir=target.parent, prefix=f".{target.name}.", delete=False
    ) as handle:
        handle.write(content)
        temp_path = Path(handle.name)
    try:
        temp_path.replace(target)
    except Exception:
        temp_path.unlink(missing_ok=True)
        raise


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Output paper-ink-style base.css with bundled WOFF2 fonts inlined as base64 data URIs."
    )
    parser.add_argument("-o", "--output", type=Path, help="Write inlined CSS to this file instead of stdout")
    parser.add_argument(
        "--patch-html",
        type=Path,
        help="Replace relative url('fonts/*.woff2') references in an existing single-file HTML in place",
    )
    args = parser.parse_args(argv)
    if args.output and args.patch_html:
        parser.error("--output cannot be combined with --patch-html")

    if args.patch_html:
        target = args.patch_html.expanduser().resolve()
        html_text = target.read_text(encoding="utf-8")
        patched, count = inline_font_urls(html_text)
        if count > 0:
            write_atomic(target, patched)
        print(json.dumps({"path": str(target), "replaced": count}, ensure_ascii=False))
        return 0

    inlined = build_inline_css()
    if args.output:
        target = args.output.expanduser().resolve()
        write_atomic(target, inlined)
        print(json.dumps({"path": str(target), "bytes": len(inlined.encode("utf-8"))}, ensure_ascii=False))
    else:
        sys.stdout.write(inlined)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
