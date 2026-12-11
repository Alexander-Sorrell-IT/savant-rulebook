#!/usr/bin/env python3
"""run_arms.py — Saturday's orchestrator: pose every problem to both arms.

Arm A: the whole library, one request.
Arm C: BM25 top-k passages (~100K tokens), same model, same task.
Optional scale variable: one problem re-posed at a quarter library.

Design notes that matter:
- CHECKPOINTED: progress is written to results/resolutions.json after every
  single run, so a crash resumes instead of re-spending an hour of compute.
- PACED: the 5M input-tokens/min cap means two full-context requests can't share
  a minute. Full-library requests are spaced 65s apart; retrieval runs need no
  spacing. Client owns the timing (SubQ returns no Retry-After).
- BACKOFF: 429s retried with exponential backoff + jitter.

    python3 run_arms.py --dry-run          # show the plan, call nothing
    python3 run_arms.py                    # full sequence
    python3 run_arms.py --problems P7      # one problem
    python3 run_arms.py --arm A            # one arm
    python3 run_arms.py --scale-variable P7  # the quarter-library re-pose
"""

import argparse
import json
import math
import random
import re
import sys
import time
import urllib.request
import urllib.error
from collections import Counter
from pathlib import Path

from pose import SYSTEM_PROMPT, SCHEMA, MODEL, BASE_URL, load_problem, load_library
import os

RETRIEVAL_TOKEN_BUDGET = 100_000
FULL_CONTEXT_SPACING = 65  # seconds between full-library requests
CHUNK_CHARS = 3000
TOP_PASSAGES = 40


def load_env():
    p = Path(".env")
    if p.exists():
        for line in p.read_text().splitlines():
            if "=" in line and not line.strip().startswith("#"):
                k, v = line.strip().split("=", 1)
                os.environ.setdefault(k.strip(), v.strip())


load_env()


def call_with_backoff(system, user, effort, max_attempts=6):
    body = {"model": MODEL,
            "messages": [{"role": "system", "content": system},
                         {"role": "user", "content": user}],
            "reasoning_effort": effort,
            "response_format": {"type": "json_schema", "json_schema": {
                "name": "resolution", "schema": SCHEMA, "strict": True}}}
    for attempt in range(max_attempts):
        req = urllib.request.Request(
            BASE_URL + "/chat/completions", data=json.dumps(body).encode(),
            headers={"Authorization": "Bearer %s" % os.environ["SUBQ_API_KEY"],
                     "Content-Type": "application/json"}, method="POST")
        try:
            with urllib.request.urlopen(req, timeout=7200) as resp:
                return json.loads(resp.read().decode())
        except urllib.error.HTTPError as e:
            retryable = e.code == 429 or 500 <= e.code < 600
            if retryable and attempt < max_attempts - 1:
                wait = min(300, (2 ** attempt) * 10 + random.uniform(0, 5))
                print("  %s (attempt %d) — backing off %.0fs" % (e.code, attempt + 1, wait))
                time.sleep(wait)
                continue
            raise SystemExit("FATAL: %s %s" % (e.code, e.read().decode()[:1200]))
        except (urllib.error.URLError, TimeoutError, ConnectionError, OSError) as e:
            if attempt < max_attempts - 1:
                wait = min(300, (2 ** attempt) * 10 + random.uniform(0, 5))
                print("  network error (attempt %d) — backing off %.0fs: %s"
                      % (attempt + 1, wait, str(e)[:80]))
                time.sleep(wait)
                continue
            raise SystemExit("FATAL: network error after %d attempts: %s"
                             % (max_attempts, str(e)[:200]))


def bm25_retrieve(library_dir, query_terms, budget_tokens):
    """Okapi BM25 over 3000-char library passages. Deterministic order."""
    passages = []
    for f in sorted(Path(library_dir).glob("*.txt")):
        text = f.read_text(encoding="utf-8")
        for i in range(0, len(text), CHUNK_CHARS):
            chunk = text[i:i + CHUNK_CHARS]
            if len(chunk) >= 200:
                passages.append((f.stem, i // CHUNK_CHARS, chunk))
    docs = [Counter(re.findall(r"[a-z]{3,}", p[2].lower())) for p in passages]
    lengths = [sum(d.values()) for d in docs]
    avgdl = sum(lengths) / max(1, len(lengths))
    n = len(passages)
    df = Counter()
    for d in docs:
        for t in d:
            df[t] += 1
    idf = {t: math.log((n - c + 0.5) / (c + 0.5) + 1) for t, c in df.items()}
    k1, b = 1.5, 0.75

    def score(i):
        d, dl = docs[i], lengths[i]
        return sum(idf.get(t, 0) * d.get(t, 0) * (k1 + 1)
                   / (d.get(t, 0) + k1 * (1 - b + b * dl / max(1e-9, avgdl)))
                   for t in query_terms)

    ranked = sorted(range(n), key=score, reverse=True)
    picks, spent = [], 0
    for i in ranked:
        approx = len(passages[i][2]) // 4
        if spent + approx > budget_tokens:
            break
        picks.append(passages[i])
        spent += approx
        if len(picks) >= TOP_PASSAGES * 3:
            break
    return picks, spent


def build_user(problem, library_text):
    constraints = "\n".join("- %s" % c for c in problem["constraints"])
    return ("LIBRARY (public-domain sources, read all of it before answering):\n%s\n\n"
            "END LIBRARY.\n\nPROBLEM %s (%s):\n%s\n\nSTATED CONSTRAINTS:\n%s\n\n"
            "Answer with strict JSON matching the schema."
            % (library_text, problem["id"], problem["kind"], problem["prompt"], constraints))


def parse_resolution(resp):
    try:
        return json.loads(resp["choices"][0]["message"]["content"]), None
    except Exception:
        return None, resp["choices"][0]["message"]["content"][:4000]


def result(run, resp):
    out = {"problem": run["problem"], "arm": run["arm"], "effort": run["effort"],
           "library_chars": run["library_chars"], "usage": resp.get("usage", {}),
           "retrieval_passages": run.get("retrieval_passages")}
    r, raw = parse_resolution(resp)
    out["resolution"] = r
    if raw:
        out["raw"] = raw
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--library", default="library")
    ap.add_argument("--results", default="results")
    ap.add_argument("--problems", default=None, help="comma list; default all")
    ap.add_argument("--arm", default=None, choices=["A", "C"])
    ap.add_argument("--skip-held-out", action="store_true")
    ap.add_argument("--effort", default="high", choices=["low", "high", "max"])
    ap.add_argument("--scale-variable", default=None,
                    help="problem id to re-pose at quarter library")
    ap.add_argument("--quarter-chars", type=int, default=None,
                    help="library chars for the scale-variable arm (default: 1/4 of full)")
    ap.add_argument("--suffix", default="", help="append to arm names/keys (repeats)")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    data = json.loads(Path("dataset/problems.json").read_text())
    problems = data["problems"]
    if args.problems:
        wanted = set(args.problems.split(","))
        problems = [p for p in problems if p["id"] in wanted]
    if args.skip_held_out:
        problems = [p for p in problems if not p.get("held_out")]

    runs = []
    full_chars = sum(f.stat().st_size for f in Path(args.library).glob("*.txt"))
    quarter = args.quarter_chars or full_chars // 4
    for p in problems:
        arms = [args.arm] if args.arm else ["A", "C"]
        for arm in arms:
            if arm == "A":
                runs.append({"problem": p["id"], "arm": "A", "effort": args.effort,
                             "library_chars": full_chars, "key": "%s|A" % p["id"]})
            else:
                runs.append({"problem": p["id"], "arm": "C", "effort": args.effort,
                             "library_chars": RETRIEVAL_TOKEN_BUDGET,
                             "key": "%s|C" % p["id"],
                             "query_terms": retrieve_query(p)})
    if args.scale_variable:
        runs.append({"problem": args.scale_variable, "arm": "A-quarter", "effort": args.effort,
                     "library_chars": quarter, "key": "%s|A-quarter" % args.scale_variable})
    if args.quarter_chars:
        # an explicit library truncation renames the arm (and its checkpoint key),
        # otherwise it collides with the full-library run of the same problem
        for r in runs:
            if r["arm"] == "A":
                r["arm"] = "A-half%d" % args.quarter_chars
                r["key"] = "%s|A-half%d" % (r["problem"], args.quarter_chars)
                r["library_chars"] = args.quarter_chars

    outdir = Path(args.results)
    outdir.mkdir(parents=True, exist_ok=True)
    done_path = outdir / "resolutions.json"
    done = json.loads(done_path.read_text()) if done_path.exists() else {}

    if args.suffix:
        for r in runs:
            r["arm"] += args.suffix
            r["key"] += args.suffix
    todo = [r for r in runs if r["key"] not in done]
    print("runs planned: %d   already done: %d   remaining: %d" % (len(runs), len(done), len(todo)))
    if args.dry_run:
        for r in runs:
            print("  %-12s %-10s effort=%s library_chars=%d" % (r["problem"], r["arm"],
                                                                 r["effort"], r["library_chars"]))
        return

    last_full = 0.0
    for i, run in enumerate(todo):
        p = load_problem(run["problem"])
        if run["arm"].startswith("A"):
            cap = run["library_chars"] if run["arm"] != "A" else None
            library_text, chars, _ = load_library(args.library, cap)
            run["library_chars"] = chars
            wait = FULL_CONTEXT_SPACING - (time.time() - last_full)
            if wait > 0 and last_full:
                print("  pacing: %.0fs before the next full-context request" % wait)
                time.sleep(wait)
        else:
            picks, spent = bm25_retrieve(args.library, run["query_terms"],
                                         RETRIEVAL_TOKEN_BUDGET)
            library_text = "\n\n".join("### %s#%d\n%s" % (s, o, t) for s, o, t in picks)
            run["retrieval_passages"] = len(picks)
            print("  retrieval: %d passages (~%s tokens)" % (len(picks), format(spent, ",")))
        print("[%d/%d] %s arm %s (%d chars)..." % (i + 1, len(todo), run["problem"],
                                                   run["arm"], len(library_text)))
        resp = call_with_backoff(SYSTEM_PROMPT, build_user(p, library_text), run["effort"])
        if run["arm"].startswith("A"):
            last_full = time.time()
        rec = result(run, resp)
        done[run["key"]] = rec
        done_path.write_text(json.dumps(done, indent=2))
        u = rec["usage"]
        print("  usage: prompt=%s completion=%s" % (format(u.get("prompt_tokens", 0), ","),
                                                    format(u.get("completion_tokens", 0), ",")))
        r = rec.get("resolution") or {}
        print("  -> %s | refusal=%s | constraints %d/%d" % (
            r.get("classification", "PARSE-FAIL"), r.get("honest_refusal"),
            sum(1 for c in r.get("constraints_addressed", []) if c.get("addressed")),
            len(r.get("constraints_addressed", []))))
    print("all planned runs complete (%d total)" % len(done))


def retrieve_query(problem):
    """Query terms for the retrieval arm: the problem's distinctive nouns plus
    its constraint keywords. Disclosed so the baseline's view is auditable."""
    text = (problem["title"] + " " + problem["prompt"] + " "
            + " ".join(problem["constraints"])).lower()
    stop = set("the a an of to in and or is it that this what when which how can could "
               "must does do be been if any no not not_yet exists exist state its "
               "their they there then than so such but by on for with as at from into "
               "each every all both two one same other".split())
    terms = [t for t in re.findall(r"[a-z]{4,}", text) if t not in stop]
    return sorted(set(terms))[:24]


if __name__ == "__main__":
    main()