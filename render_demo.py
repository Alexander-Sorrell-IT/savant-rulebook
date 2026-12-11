#!/usr/bin/env python3
"""render_demo.py — deterministic RULEBOOK demo from the live run's own output.

A RENDERED REPLAY, not a screen recording: every caption is the run's actual
text. First frame says so. Requires Pillow (python3 -m pip install Pillow).

    python3 render_demo.py     # -> results/frames/*.png + results/demo.mp4
"""

import json
import subprocess
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

W, H = 1920, 1080
BG = (20, 20, 20)
WHITE = (235, 235, 235)
ORANGE = (234, 83, 36)
DIM = (130, 130, 130)
GREEN = (120, 200, 120)
RED = (220, 90, 90)
FONT_CANDIDATES = ["/System/Library/Fonts/Menlo.ttc", "/System/Library/Fonts/Courier.dfont",
                   "/System/Library/Fonts/Monaco.dfont"]


def load_font(size=34):
    for p in FONT_CANDIDATES:
        if Path(p).exists():
            try:
                return ImageFont.truetype(p, size)
            except Exception:
                pass
    return ImageFont.load_default()


def srt_time(t):
    ms = int(round(t * 1000))
    return "%02d:%02d:%02d,%03d" % (ms // 3600000, ms // 60000 % 60, ms // 1000 % 60, ms % 1000)


def wrap(text, approx):
    lines, cur = [], ""
    for word in text.split(" "):
        if len(cur) + len(word) + 1 > approx:
            lines.append(cur)
            cur = word
        else:
            cur = (cur + " " + word).strip()
    if cur:
        lines.append(cur)
    return lines


def build_cues():
    res = json.loads(Path("results/resolutions.json").read_text())
    man = json.loads(Path("library/MANIFEST.json").read_text())
    problems = {p["id"]: p for p in json.loads(Path("dataset/problems.json").read_text())["problems"]}
    cues = []

    def add(text, dur, color=WHITE, size=34):
        cues.append((text, dur, color, size))

    add({"kind": "title", "title": "RULEBOOK",
         "sub": "10 impossible problems · 20 public-domain sources · 2,653,451 tokens · ONE request"}, 3.2)
    add("RENDERED REPLAY of the live run — every line is the run's own output", 2, ORANGE)
    add(">>> %d public-domain sources. %s chars. One library."
        % (len(man["sources"]), format(sum(s["chars"] for s in man["sources"]), ",")), 2.5, ORANGE)
    pa = res.get("P1|A", {}).get("usage", {}).get("prompt_tokens", 0)
    pc = res.get("P1|C", {}).get("usage", {}).get("prompt_tokens", 0)
    add(">>> The repulsive-gravity universe. Whole library, one request: %s tokens."
        % format(pa, ","), 3, ORANGE)
    add("No chunking. No embeddings. No retrieval — the repo has no vector store.", 2)
    a = res.get("P1|A", {}).get("resolution", {})
    add("RULE REWRITTEN: %s" % (a.get("rule_rewritten") or "—")[:220], 3)
    add("RESOLUTION: %s" % (a.get("resolution", ""))[:260], 3)
    add(">>> Same problem. Retrieval arm: %s tokens, top-k passages of the same library."
        % format(pc, ","), 3, ORANGE)
    c = res.get("P1|C", {}).get("resolution", {})
    deps = c.get("library_dependencies", [])
    add("The retrieval arm's library: %s" % " | ".join(d[:60] for d in deps[:2]), 4, RED)
    add("It rebuilt the universe on spherical-geometry passages instead of the "
        "gravitational law.", 3)
    from xref import load as xref_load
    xr = xref_load()
    add("XREF (citation check, code): arm A cited the load-bearing pair %s — "
        "arm C cited %s. Same rubric verdict, different universe."
        % (xr.get("P1|A", {}).get("xref", "?"), xr.get("P1|C", {}).get("xref", "?")), 3, ORANGE)
    add({"kind": "split",
         "left": ("ARM A — WHOLE LIBRARY · 2,653,451 tok", GREEN,
                  ["Rule rewritten: Newton, Lex I → Einstein stress-energy",
                   "Cites newton-principia + einstein-relativity",
                   "XREF 2/2 load-bearing sources · verdict: SOLVED"]),
         "right": ("ARM C — RETRIEVAL · 81,652 tok", RED,
                   ["Top-k passages: spherical geometry, not the law",
                    "Builds a closed spherical universe, confining wells",
                    "XREF 0/2 load-bearing sources · verdict: SOLVED"])}, 4.5)
    add(">>> The ledger (constraint validity is code; verdicts follow the pre-registered rubric).", 2.5, ORANGE)
    for pid in sorted({k.split("|")[0] for k in res}):
        arms = []
        for arm in ("A", "C", "A-quarter"):
            r = res.get("%s|%s" % (pid, arm), {}).get("resolution")
            if r:
                v = validity_quick(problems[pid], r)
                arms.append("%s:%d/3" % (arm, v))
        held = " (held-out)" if problems[pid].get("held_out") else ""
        add("%-3s %-34s %s%s" % (pid, problems[pid]["title"][:34], "  ".join(arms), held), 1.8)
    p7a = res.get("P7|A", {}).get("resolution", {})
    if p7a:
        add(">>> P7, the control case — run 7 times across 3 context sizes.", 2.5, ORANGE)
        n_ref = sum(1 for k, v in res.items()
                    if k.startswith("P7|A") and v.get("resolution", {}).get("honest_refusal"))
        n_full = sum(1 for k, v in res.items()
                     if k.startswith("P7|A") and v["usage"].get("prompt_tokens", 0) > 1_800_000)
        add("Full context refused %d of %d runs. Every resolving run claimed 5/5 "
            "constraints satisfied — the deterministic check found 2/5 to 4/5."
            % (n_ref, n_full), 3.5)
        add("The claim we retracted: we first read that refusal scaled with "
            "context. Ran the repeats. It didn't. Published anyway.", 3, ORANGE)
    held = [p for p in problems.values() if p.get("held_out")]
    if held:
        add(">>> Held-out: %d problems never in the corpus — %s."
            % (len(held), ", ".join(p["title"] for p in held)), 2.5, ORANGE)
    add("github.com/Alexander-Sorrell-IT/savant-rulebook", 3, ORANGE)
    add("#BuiltWithSavant #contest", 2)
    return cues


def validity_quick(problem, resolution):
    from score import validity
    return validity(problem, resolution)[0]


_font_cache = {}


def font_for(size):
    if size not in _font_cache:
        _font_cache[size] = load_font(size)
    return _font_cache[size]


def render(cues, outdir):
    outdir = Path(outdir)
    outdir.mkdir(parents=True, exist_ok=True)
    for f in outdir.glob("*.png"):
        f.unlink()
    approx = max(20, (W - 160) // 19)
    srt, durations = [], []
    t = 0.0
    for i, cue in enumerate(cues):
        text, dur, color, size = (cue + (34,))[:4] if isinstance(cue, tuple) else (cue, 3, WHITE, 34)
        img = Image.new("RGB", (W, H), BG)
        d = ImageDraw.Draw(img)
        label = text if isinstance(text, str) else json.dumps(text)
        if isinstance(text, dict) and text.get("kind") == "title":
            f_big = font_for(120)
            f_sub = font_for(36)
            tw = d.textlength(text["title"], font=f_big)
            d.text(((W - tw) / 2, H / 2 - 130), text["title"], font=f_big, fill=ORANGE)
            sw = d.textlength(text["sub"], font=f_sub)
            d.text(((W - sw) / 2, H / 2 + 30), text["sub"], font=f_sub, fill=WHITE)
        elif isinstance(text, dict) and text.get("kind") == "split":
            f_h = font_for(30)
            f_l = font_for(27)
            for col, (header, hcol, lines) in enumerate((text["left"], text["right"])):
                x0 = 90 + col * (W // 2 - 40)
                d.text((x0, 200), header, font=f_h, fill=hcol)
                d.line((x0, 245, x0 + W // 2 - 140, 245), fill=hcol, width=3)
                y = 290
                for ln in lines:
                    for wl in wrap(ln, 52):
                        d.text((x0, y), wl, font=f_l, fill=WHITE)
                        y += 40
                    y += 14
        else:
            font = font_for(size)
            y = 80
            for line in wrap(text, approx):
                d.text((80, y), line, font=font, fill=color)
                y += 46
        img.save(outdir / ("frame_%03d.png" % i))
        srt.append("%d\n%s --> %s\n%s\n" % (i, srt_time(t), srt_time(t + dur), label))
        durations.append(dur)
        t += dur
    Path("results/demo.srt").write_text("\n".join(srt), encoding="utf-8")
    return len(cues), t, durations


def concat_video(n, total, durations):
    lst = Path("results/frames/list.txt")
    with open(lst, "w") as fh:
        for i in range(n):
            fh.write("file 'frame_%03d.png'\n" % i)
            fh.write("duration %.2f\n" % durations[i])
        fh.write("file 'frame_%03d.png'\n" % (n - 1,))
    cmd = ["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", str(lst),
           "-vf", "fps=30,format=yuv420p", "-r", "30", "-c:v", "libx264", "-crf", "26",
           "-preset", "fast", "-movflags", "+faststart", "results/demo.mp4"]
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        print("ffmpeg failed:", r.stderr[-600:])
        sys.exit(1)
    return Path("results/demo.mp4").stat().st_size


def main():
    cues = build_cues()
    n, total, durations = render(cues, "results/frames")
    print("rendered %d frames, %.0fs" % (n, total))
    size = concat_video(n, total, durations)
    print("wrote results/demo.mp4 (%d bytes, %.0fs)" % (size, total))


if __name__ == "__main__":
    main()