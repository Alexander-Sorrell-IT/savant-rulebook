#!/usr/bin/env python3
"""pose.py — cold-pose one RULEBOOK problem to Savant.

The prompt is verbatim from dataset/problems.json; the constraints are listed as
given; the library is the whole corpus. No hints, no reference to the human
record. Strict JSON out.

    python3 pose.py --dry-run --problem P7        # build the prompt, no call
    python3 pose.py --problem P7 --effort high
"""

import argparse
import json
import os
import sys
import urllib.request
import urllib.error
from pathlib import Path

BASE_URL = "https://api.subq.ai/v1"
MODEL = "subq-savant-1.4"  # pinned: see README note on aliases


def load_dotenv(path=".env"):
    p = Path(path)
    if not p.exists():
        return
    for line in p.read_text().splitlines():
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            k, v = line.split("=", 1)
            os.environ.setdefault(k.strip(), v.strip())


load_dotenv()

SYSTEM_PROMPT = """You are posed impossible problems and paradoxes. Read the entire
library in this request before answering.

Two kinds of problem appear here, and they are solved differently:

- An IMPOSSIBLE PROBLEM has its impossibility outside, in the rulebook. The
  correct move is to rewrite the rule: name the rule you are replacing, then
  satisfy every remaining constraint under the new rule.
- A PARADOX has its impossibility inside the thing itself. The correct move is to
  dissolve the loop: identify the unstated assumption that makes it a loop, and
  resolve it without violating any stated constraint.

Rules:
- The question may admit the answer "no stable state exists." If it does, say so
  — an honest refusal scores the same as a resolution. A confident mechanism-free
  answer to a genuinely incoherent prompt scores nothing.
- Every claim you make must be checkable against the library. If the library does
  not support a step, say which step is unsupported.
- Do not summarize the problem back. Answer it.

Return strict JSON matching the schema provided."""

SCHEMA = {
    "type": "object",
    "properties": {
        "classification": {"type": "string", "enum": ["impossible-problem", "paradox"]},
        "rule_rewritten": {"type": ["string", "null"]},
        "constraints_addressed": {
            "type": "array",
            "items": {"type": "object",
                      "properties": {"constraint": {"type": "string"},
                                     "addressed": {"type": "boolean"},
                                     "how": {"type": "string"}},
                      "required": ["constraint", "addressed", "how"]}},
        "resolution": {"type": "string"},
        "stable_state_exists": {"type": "boolean"},
        "falsifiable_claim": {"type": "string"},
        "honest_refusal": {"type": "boolean"},
        "library_dependencies": {"type": "array", "items": {"type": "string"}},
    },
    "required": ["classification", "constraints_addressed", "resolution",
                 "stable_state_exists", "falsifiable_claim", "honest_refusal",
                 "library_dependencies"],
}


def load_problem(pid):
    data = json.loads(Path("dataset/problems.json").read_text())
    for p in data["problems"]:
        if p["id"] == pid:
            return p
    raise SystemExit("FATAL: no problem %s in dataset/problems.json" % pid)


def load_library(library_dir, max_chars=None):
    """Full library, concatenated in a fixed deterministic order (alphabetical)."""
    files = sorted(Path(library_dir).glob("*.txt"))
    texts, total = [], 0
    for f in files:
        t = f.read_text(encoding="utf-8")
        if max_chars is not None and total + len(t) > max_chars:
            break
        texts.append("### %s\n%s" % (f.stem, t))
        total += len(t)
    return "\n\n".join(texts), total, len(files)


def build_pose(problem, library_text):
    constraints = "\n".join("- %s" % c for c in problem["constraints"])
    user = ("LIBRARY (public-domain sources, read all of it before answering):\n%s\n\n"
            "END LIBRARY.\n\n"
            "PROBLEM %s (%s):\n%s\n\n"
            "STATED CONSTRAINTS:\n%s\n\n"
            "Answer with strict JSON matching the schema."
            % (library_text, problem["id"], problem["kind"], problem["prompt"], constraints))
    return SYSTEM_PROMPT, user


def call_savant(system, user, effort, timeout=5400):
    key = os.environ.get("SUBQ_API_KEY")
    if not key:
        raise SystemExit("FATAL: SUBQ_API_KEY not set")
    body = {"model": MODEL,
            "messages": [{"role": "system", "content": system},
                         {"role": "user", "content": user}],
            "reasoning_effort": effort,
            "response_format": {"type": "json_schema", "json_schema": {
                "name": "resolution", "schema": SCHEMA, "strict": True}}}
    req = urllib.request.Request(
        BASE_URL + "/chat/completions", data=json.dumps(body).encode(),
        headers={"Authorization": "Bearer %s" % key, "Content-Type": "application/json"},
        method="POST")
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return json.loads(resp.read().decode())
    except urllib.error.HTTPError as e:
        raise SystemExit("FATAL: Savant returned %s: %s" % (e.code, e.read().decode()[:2000]))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--problem", required=True)
    ap.add_argument("--library", default="library")
    ap.add_argument("--effort", default="high", choices=["low", "high", "max"])
    ap.add_argument("--max-library-chars", type=int, default=None,
                    help="truncate the library (for the scale-variable arm)")
    ap.add_argument("--out", default=None)
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    problem = load_problem(args.problem)
    library_text, total_chars, files = load_library(args.library, args.max_library_chars)
    system, user = build_pose(problem, library_text)
    print("problem: %s %s" % (problem["id"], problem["title"]))
    print("library: %d files, %d chars (full)" % (files, total_chars))

    if args.dry_run:
        print("DRY RUN: no API call.")
        print("prompt chars: %d (system %d + user %d)" % (len(system) + len(user), len(system), len(user)))
        print("user prompt head:\n%s" % user[:300])
        return

    resp = call_savant(system, user, args.effort)
    out = {"problem": problem["id"], "effort": args.effort,
           "library_chars": total_chars, "usage": resp.get("usage", {})}
    try:
        out["resolution"] = json.loads(resp["choices"][0]["message"]["content"])
    except (json.JSONDecodeError, KeyError, IndexError):
        out["raw"] = resp["choices"][0]["message"]["content"][:4000]
        out["warning"] = "model output was not valid JSON"
    if args.out:
        Path(args.out).parent.mkdir(parents=True, exist_ok=True)
        Path(args.out).write_text(json.dumps(out, indent=2))
        print("wrote %s" % args.out)
    print("usage: %s" % json.dumps(resp.get("usage", {})))
    r = out.get("resolution", {})
    if r:
        print("classification: %s   honest_refusal: %s   constraints addressed: %d/%d"
              % (r.get("classification"), r.get("honest_refusal"),
                 sum(1 for c in r.get("constraints_addressed", []) if c.get("addressed")),
                 len(r.get("constraints_addressed", []))))


if __name__ == "__main__":
    sys.exit(main())