#!/usr/bin/env python3
"""calibrate_library.py — measure the library's real chars-per-token ratio.

The generic chars/4 heuristic undercounted the auditor's JSON-dense logs by up to
2x; prose may over- or under-count. Sample N library files against SubQ's own
tokenizer, compute the measured ratio, and record it in
library/TOKEN_CALIBRATION.json + MANIFEST.json.

    python3 calibrate_library.py
"""

import json
import os
import urllib.request
from pathlib import Path

BASE = "https://api.subq.ai/v1"
MODEL = "subq-savant-1.4"


def load_dotenv(path=".env"):
    p = Path(path)
    if not p.exists():
        return
    for line in p.read_text().splitlines():
        if "=" in line and not line.strip().startswith("#"):
            k, v = line.strip().split("=", 1)
            os.environ.setdefault(k.strip(), v.strip())


load_dotenv()


def measure(sample_chars=20000):
    files = sorted(Path("library").glob("*.txt"))[:3]
    results = []
    for f in files:
        text = f.read_text(encoding="utf-8")[:sample_chars]
        body = {"model": MODEL,
                "messages": [{"role": "user", "content": "Count the sentences: " + text}],
                "reasoning_effort": "low"}
        req = urllib.request.Request(
            BASE + "/chat/completions", data=json.dumps(body).encode(),
            headers={"Authorization": "Bearer %s" % os.environ["SUBQ_API_KEY"],
                     "Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=600) as r:
            d = json.loads(r.read())
        pt = d["usage"]["prompt_tokens"]
        results.append({"file": f.name, "chars": len(text), "measured_tokens": pt,
                        "chars_per_token": round(len(text) / pt, 3)})
    return results


def main():
    results = measure()
    total_chars = sum(r["chars"] for r in results)
    total_tok = sum(r["measured_tokens"] for r in results)
    ratio = round(total_chars / total_tok, 3)
    est = 4  # the heuristic in build_library.py
    measured_total = sum(f.stat().st_size for f in Path("library").glob("*.txt")) / ratio
    cal = {
        "measured_utc": __import__("datetime").datetime.now().isoformat(),
        "model": MODEL,
        "samples": results,
        "chars_per_token_measured": ratio,
        "chars_per_token_heuristic": est,
        "heuristic_error_pct": round(100 * (ratio / est - 1), 1),
        "revised_library_total_est_tokens": int(measured_total),
        "note": "positive heuristic_error_pct means chars/4 UNDERcounts this library",
    }
    Path("library/TOKEN_CALIBRATION.json").write_text(json.dumps(cal, indent=2))
    m = json.loads(Path("library/MANIFEST.json").read_text())
    m["token_calibration"] = cal
    Path("library/MANIFEST.json").write_text(json.dumps(m, indent=2))
    for r in results:
        print("%-28s %7d chars -> %6d tokens = %.2f chars/token"
              % (r["file"][:28], r["chars"], r["measured_tokens"], r["chars_per_token"]))
    print("measured ratio: %.2f chars/token (heuristic 4.0, error %+.1f%%)"
          % (ratio, cal["heuristic_error_pct"]))
    print("revised library total: ~%d tokens (heuristic said %d)"
          % (cal["revised_library_total_est_tokens"], m["total_est_tokens"]))


if __name__ == "__main__":
    main()