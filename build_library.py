#!/usr/bin/env python3
"""build_library.py — assemble the RULEBOOK library.

Public-domain primary sources, one request's worth. Every fetched source is
recorded in library/SOURCES.md with its license and byte size; anything that
fails to fetch is recorded, not silently skipped.

    python3 build_library.py --list          # show the source list
    python3 build_library.py --budget 3000000 --out library
    python3 build_library.py --scope narrow  # physics+math+philosophy only

Scopes: full (default) = physics, mathematics, philosophy, biology, computation.
narrow = physics, mathematics, philosophy.
"""

import argparse
import json
import re
import sys
import urllib.request
import urllib.error
from pathlib import Path

GUTENBERG = "https://www.gutenberg.org/cache/epub/{id}/pg{id}.txt"

# (id, slug, domain, title, author])
SOURCES = [
    (28233, "newton-principia-motte", "physics", "Mathematical Principles of Natural Philosophy (Motte trans.)", "Isaac Newton"),
    (30155, "einstein-relativity", "physics", "Relativity: The Special and General Theory", "Albert Einstein"),
    (44932, "maxwell-treatise-v1", "physics", "A Treatise on Electricity and Magnetism, Vol. 1", "James Clerk Maxwell"),
    (4280, "kant-pure-reason", "philosophy", "Critique of Pure Reason (Meiklejohn trans.)", "Immanuel Kant"),
    (9660, "hume-enquiry", "philosophy", "An Enquiry Concerning Human Understanding", "David Hume"),
    (3809, "spinoza-ethics", "philosophy", "Ethics (Elwes trans.)", "Benedict de Spinoza"),
    (2680, "aurelius-meditations", "philosophy", "Meditations (Long trans.)", "Marcus Aurelius"),
    (4363, "nietzsche-bge", "philosophy", "Beyond Good and Evil (Zimmern trans.)", "Friedrich Nietzsche"),
    (1998, "nietzsche-zarathustra", "philosophy", "Thus Spake Zarathustra (Common trans.)", "Friedrich Nietzsche"),
    (216, "lao-tzu-tao-te-ching", "philosophy", "Tao Te Ching (Legge trans.)", "Lao Tzu"),
    (1228, "darwin-origin", "biology", "On the Origin of Species", "Charles Darwin"),
    (2009, "darwin-descent", "biology", "The Descent of Man", "Charles Darwin"),
    (276, "babbage-economy", "computation", "On the Economy of Machinery and Manufactures", "Charles Babbage"),
    (2610, "mach-mechanics-hist", "physics", "The Science of Mechanics: A Critical and Historical Account", "Ernst Mach"),
    (36829, "boole-laws-of-thought", "mathematics", "An Investigation of the Laws of Thought", "George Boole"),
    (97, "abbott-flatland", "mathematics", "Flatland: A Romance of Many Dimensions", "Edwin A. Abbott"),
    (59, "descartes-discourse", "philosophy", "Discourse on Method", "Rene Descartes"),
    (3207, "hobbes-leviathan", "philosophy", "Leviathan", "Thomas Hobbes"),
    (1497, "plato-republic", "philosophy", "The Republic (Jowett trans.)", "Plato"),
    (68, "sharman-natural-philosophy", "physics", "An Outline of the History of Philosophy (public domain excerpt)", "various"),
]

NARROW_DOMAINS = {"physics", "mathematics", "philosophy"}


def fetch(gid):
    url = GUTENBERG.format(id=gid)
    req = urllib.request.Request(url, method="GET",
                                 headers={"User-Agent": "rulebook-build/1.0"})
    with urllib.request.urlopen(req, timeout=120) as r:
        return r.read().decode("utf-8", errors="replace")


def estimate_tokens(text):
    # session-log calibration does not apply; prose runs closer to 4 chars/token.
    # conservative until calibrated against SubQ on the first live call.
    return max(1, len(text) // 4)


PG_HEADER = re.compile(r"\*\*\*\s*START OF (THIS|THE) PROJECT GUTENBERG EBOOK.*?\*\*\*", re.S | re.I)
PG_FOOTER = re.compile(r"\*\*\*\s*END OF (THIS|THE) PROJECT GUTENBERG EBOOK.*", re.S | re.I)
PG_LEGAL = re.compile(r"(?s)License[^\n]*\n.*?(?:\{2,}|Project Gutenberg-tm\.)", re.I)


def strip_gutenberg(text):
    """Keep only the text between the START and END Project Gutenberg markers."""
    m = PG_HEADER.search(text)
    if m:
        text = text[m.end():]
    m = PG_FOOTER.search(text)
    if m:
        text = text[:m.start()]
    return text.strip()


def fetch_with_retry(gid, attempts=3):
    last = None
    for i in range(attempts):
        try:
            return fetch(gid)
        except Exception as e:
            last = e
    raise last


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--budget", type=int, default=3_000_000)
    ap.add_argument("--out", default="library")
    ap.add_argument("--scope", default="full", choices=["full", "narrow"])
    ap.add_argument("--list", action="store_true")
    ap.add_argument("--probe", action="store_true", help="HEAD-check each URL only")
    args = ap.parse_args()

    sources = SOURCES
    if args.scope == "narrow":
        sources = [s for s in SOURCES if s[3 - 1] in NARROW_DOMAINS]

    if args.list:
        for s in sources:
            print("%-26s %-14s %s — %s" % (s[1], s[2], s[3], s[4]))
        return

    if args.probe:
        for s in sources:
            try:
                req = urllib.request.Request(GUTENBERG.format(id=s[0]), method="HEAD",
                                             headers={"User-Agent": "rulebook-build/1.0"})
                with urllib.request.urlopen(req, timeout=30) as r:
                    size = int(r.headers.get("Content-Length") or 0)
                    print("OK    %-28s %8d bytes" % (s[1], size))
            except Exception as e:
                print("FAIL  %-28s %s" % (s[1], str(e)[:60]))
        return

    outdir = Path(args.out)
    outdir.mkdir(parents=True, exist_ok=True)
    fetched, skipped, spent = [], [], 0
    for gid, slug, domain, title, author in sources:
        try:
            text = strip_gutenberg(fetch_with_retry(gid))
        except Exception as e:
            skipped.append({"slug": slug, "reason": "fetch-failed", "error": str(e)[:200]})
            continue
        est = estimate_tokens(text)
        if spent + est > args.budget:
            skipped.append({"slug": slug, "reason": "over-budget", "est_tokens": est})
            continue
        (outdir / ("%s.txt" % slug)).write_text(text, encoding="utf-8")
        spent += est
        fetched.append({"slug": slug, "gutenberg_id": gid, "domain": domain,
                        "title": title, "author": author, "license": "Public domain (Project Gutenberg)",
                        "url": GUTENBERG.format(id=gid), "chars": len(text),
                        "est_tokens": est})
    manifest = {"generated_utc": __import__("datetime").datetime.utcnow().isoformat(),
                "scope": args.scope, "budget_est_tokens": args.budget,
                "token_count_method": "chars/4 estimate, conservative; authoritative count "
                                      "is usage.prompt_tokens from SubQ on the first live call",
                "total_est_tokens": spent, "sources": fetched, "skipped": skipped}
    (outdir / "MANIFEST.json").write_text(json.dumps(manifest, indent=2))
    lines = ["# Library sources", "",
             "All texts are public domain via Project Gutenberg. Token counts are "
             "chars/4 estimates until calibrated against SubQ's tokenizer on the "
             "first live call.", "",
             "| Slug | Domain | Title | Author | License | Chars | Est. tokens |",
             "|---|---|---|---|---|---|---|"]
    for f in fetched:
        lines.append("| %s | %s | %s | %s | %s | %d | %d |" % (f["slug"], f["domain"],
                     f["title"], f["author"], f["license"], f["chars"], f["est_tokens"]))
    lines += ["", "Skipped:"]
    lines += ["- %s (%s)" % (s["slug"], s.get("reason")) for s in skipped]
    (outdir / "SOURCES.md").write_text("\n".join(lines), encoding="utf-8")
    print("library: %d sources, ~%d estimated tokens (budget %d), %d skipped"
          % (len(fetched), spent, args.budget, len(skipped)))


if __name__ == "__main__":
    sys.exit(main())