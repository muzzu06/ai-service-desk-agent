#!/usr/bin/env python3
"""Generate demo screenshots/GIF from *real* agent runs on the sample tickets.

Runs the agent on three fictional sample tickets (phishing, office outage, VPN),
renders the actual terminal output as polished PNGs, and builds an animated GIF
that cycles through the three scenarios. Requires Pillow (demo tooling only;
the agent itself is stdlib-only).

Usage:  python3 docs/generate_demo_assets.py
"""
from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import textwrap
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
DOCS = ROOT / "docs"
NOW = "2026-12-28T11:30:00+05:30"

SCENARIOS = [
    ("INC-1007", "phishing", "Phishing — P2 → Security"),
    ("INC-1006", "outage", "Office outage — P1 → Network L2"),
    ("INC-1001", "vpn", "VPN — P3, handle at L1"),
]

# --- palette (dark terminal, GitHub-friendly) ---
BG = (13, 17, 23)          # #0d1117
PANEL = (22, 27, 34)       # #161b22
BORDER = (48, 54, 61)
TEXT = (230, 237, 243)
MUTED = (139, 148, 158)
CYAN = (88, 196, 255)
GREEN = (63, 185, 80)
YELLOW = (210, 153, 34)
ORANGE = (219, 109, 40)
RED = (248, 81, 73)
PURPLE = (188, 140, 255)

FONT_CANDIDATES = [
    "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationMono-Regular.ttf",
]
FONT_BOLD_CANDIDATES = [
    "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationMono-Bold.ttf",
]
SANS_CANDIDATES = [
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
]


def font(candidates, size):
    for path in candidates:
        if Path(path).exists():
            return ImageFont.truetype(path, size)
    return ImageFont.load_default()


def run_agent(ticket: dict) -> str:
    with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as fh:
        json.dump(ticket, fh)
        tmp = fh.name
    out = subprocess.run(
        [sys.executable, "-m", "agent", "triage", "--ticket", tmp, "--now", NOW],
        cwd=ROOT, capture_output=True, text=True, check=True,
    )
    return out.stdout.rstrip("\n")


def colour_for(line: str):
    s = line.strip()
    if line.startswith("$"):
        return GREEN
    if s.startswith("Ticket "):
        return CYAN
    if "Priority: P1" in line or "Escalation: YES" in line:
        return RED
    if "Priority: P2" in line:
        return ORANGE
    if "Priority: P3" in line or "Priority: P4" in line:
        return YELLOW
    if "Escalation: no" in line:
        return GREEN
    if s.endswith(":") and not s.startswith(("-", "[")):
        return PURPLE
    if s.startswith("- ["):
        return CYAN
    if s.startswith("[ ]"):
        return TEXT
    if s.startswith("Mode:"):
        return MUTED
    return TEXT


def wrap_lines(lines, width_chars):
    wrapped = []
    for line in lines:
        if len(line) <= width_chars:
            wrapped.append(line)
        else:
            indent = line[: len(line) - len(line.lstrip())]
            wrapped.extend(textwrap.wrap(
                line, width=width_chars, subsequent_indent=indent + "  ",
                break_long_words=False, break_on_hyphens=False))
    return wrapped


def render(lines, title, width=1680, font_size=27, max_lines=None):
    """Render terminal lines to a polished PNG image."""
    mono = font(FONT_CANDIDATES, font_size)
    mono_b = font(FONT_BOLD_CANDIDATES, font_size)
    title_f = font(SANS_CANDIDATES, 28)
    char_w = mono.getlength("M")
    width_chars = int((width - 110) / char_w)
    lines = wrap_lines(lines, width_chars)
    if max_lines:
        lines = lines[:max_lines]
    line_h = int(font_size * 1.42)
    header_h = 78
    height = header_h + 44 + line_h * len(lines) + 36
    img = Image.new("RGB", (width, height), BG)
    d = ImageDraw.Draw(img)
    # panel + border
    d.rounded_rectangle([18, 18, width - 18, height - 18], radius=22,
                        fill=PANEL, outline=BORDER, width=2)
    # header bar
    d.rounded_rectangle([18, 18, width - 18, 18 + header_h], radius=22, fill=(28, 34, 44))
    d.rectangle([18, 18 + header_h - 22, width - 18, 18 + header_h], fill=(28, 34, 44))
    d.line([18, 18 + header_h, width - 18, 18 + header_h], fill=BORDER, width=2)
    for i, c in enumerate([(255, 95, 86), (255, 189, 46), (39, 201, 63)]):
        cx = 58 + i * 42
        d.ellipse([cx - 13, 18 + header_h // 2 - 13, cx + 13, 18 + header_h // 2 + 13], fill=c)
    d.text((205, 18 + header_h // 2), title, font=title_f, fill=TEXT, anchor="lm")
    y = 18 + header_h + 30
    for line in lines:
        bold = line.startswith("$") or line.strip().startswith("Ticket ")
        d.text((56, y), line, font=mono_b if bold else mono, fill=colour_for(line))
        y += line_h
    return img


def main():
    DOCS.mkdir(exist_ok=True)
    tickets = {t["ticket_id"]: t for t in
               json.loads((ROOT / "examples/sample_tickets.json").read_text())["tickets"]}
    frames = []
    for ticket_id, slug, title in SCENARIOS:
        output = run_agent(tickets[ticket_id])
        cmd = f"$ python3 -m agent triage --ticket {ticket_id}.json   # fictional sample ticket"
        lines = [cmd, ""] + output.splitlines()
        img = render(lines, f"AI Service Desk Agent — {title}")
        path = DOCS / f"demo-{slug}.png"
        img.save(path, optimize=True)
        print(path.name, img.size, f"{path.stat().st_size // 1024} KB")
        # GIF frame: same render, scaled down
        frame = img.copy()
        frame.thumbnail((1200, 1200))
        frames.append(frame)
    # pad frames to common size for GIF
    w = max(f.width for f in frames)
    h = max(f.height for f in frames)
    padded = []
    for f in frames:
        canvas = Image.new("RGB", (w, h), BG)
        canvas.paste(f, ((w - f.width) // 2, 0))
        padded.append(canvas.convert("P", palette=Image.ADAPTIVE, colors=128))
    gif = DOCS / "demo.gif"
    padded[0].save(gif, save_all=True, append_images=padded[1:],
                   duration=[2600, 2600, 2600], loop=0, optimize=True)
    print(gif.name, (w, h), f"{gif.stat().st_size // 1024} KB")


if __name__ == "__main__":
    main()
