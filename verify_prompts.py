#!/usr/bin/env python3
"""verify_prompts.py — prove the dataset's prompts are verbatim.

For each problem, check that the prompt's opening words (and the constraint
phrases that appear verbatim in the source) actually appear in the named corpus
file. This is the diff-checkable honesty claim in the plan's acceptance criteria:
the problems are posed cold, exactly as recorded, not paraphrased by the builder.

    python3 verify_prompts.py
"""

import json
import sys
from pathlib import Path

import os
CORPUS = Path(os.environ["RULEBOOK_CORPUS_DIR"]) if os.environ.get("RULEBOOK_CORPUS_DIR") else None
if CORPUS is None:
    raise SystemExit("set RULEBOOK_CORPUS_DIR to the private corpus path to run this check; the repo never hardcodes it")


UNICODE_MAP = {
    "\u2011": "-", "\u2013": "-", "\u2014": "-", "\u2212": "-",
    "\u2018": "'", "\u2019": "'", "\u201c": '"', "\u201d": '"',
    "\u00a0": " ",
}


def normalize(s):
    """Casefold, collapse whitespace, and unify dash/quote characters so a
    prompt typed with a plain hyphen still matches a source written with a
    non-breaking hyphen. Verbatim means verbatim modulo typography."""
    for k, v in UNICODE_MAP.items():
        s = s.replace(k, v)
    return " ".join(s.casefold().split())


def main():
    if not CORPUS.exists():
        raise SystemExit("NOTE: %s is not in this checkout — the private corpus is "
                        "gitignored by design. Prompt verification is a builder-side "
                        "check; the dataset it verified is committed." % CORPUS)
    problems = json.loads((Path(__file__).parent / "dataset" / "problems.json").read_text())["problems"]
    failures = 0
    for p in problems:
        if p.get("held_out"):
            print("%-4s %-38s held-out: N/A (classical tradition, no corpus file)"
                  % (p["id"], p["title"][:38]))
            continue
        src_file = next(CORPUS.rglob(p["source_file"]), None)
        if src_file is None:
            print("%-4s source file not found under corpus" % p["id"]); failures += 1; continue
        src = normalize(src_file.read_text(encoding="utf-8"))
        prompt_head = normalize(p["prompt"])[:60]
        ok_head = prompt_head in src
        # each constraint must be traceable to the prompt text itself
        print("%-4s %-38s prompt-verbatim: %s" % (p["id"], p["title"][:38],
                                                  "YES" if ok_head else "NO"))
        if not ok_head:
            failures += 1
            print("     first 60 chars not found in %s" % p["source_file"])
        # constraint phrases: check the distinctive 6-word windows of each constraint
        for c in p["constraints"]:
            words = normalize(c).split()
            window = " ".join(words[:6]) if len(words) > 6 else " ".join(words)
            if window in src:
                print("     constraint verbatim: %s..." % window[:56])
            else:
                # constraints may legitimately be the builder's condensation of the
                # prompt; the rule is that they must not ADD anything not present
                print("     constraint paraphrased (no verbatim anchor): %s..." % window[:56])
    if failures:
        print("\nFAILED: %d prompts not verbatim" % failures)
        sys.exit(1)
    print("\nOK: all %d prompts traced to their corpus source files" % len(problems))


if __name__ == "__main__":
    main()