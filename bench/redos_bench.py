import csv
import json
import subprocess
import sys
from pathlib import Path

TIMEOUT = 5.0
BENCH = Path(__file__).parent
CHILD = BENCH / "child.py"
RESULTS = BENCH / "results.csv"

ENGINES = ["re", "naive", "backtrack", "nfa", "dfa"]

PATTERNS = [
    ("nested_plus", "(a+)+b", "a", range(2, 31, 2)),
    ("overlapping_alt", "(a|a)*b", "a", range(2, 31, 2)),
    ("fibonacci_alt", "(a|aa)*b", "a", range(5, 46, 5)),
    ("cloudflare", ".*(.*=.*)", "x", range(250, 3001, 250)),
]


def measure(engine, pattern, text):
    job = json.dumps({"engine": engine, "pattern": pattern, "text": text})
    try:
        done = subprocess.run(
            [sys.executable, str(CHILD)],
            input=job,
            capture_output=True,
            text=True,
            timeout=TIMEOUT,
        )
    except subprocess.TimeoutExpired:
        return {"seconds": None, "steps": None, "matched": None, "status": "timeout"}
    if done.returncode != 0:
        raise RuntimeError(done.stderr)
    return json.loads(done.stdout)


def main():
    rows = []
    for name, pattern, letter, sizes in PATTERNS:
        for engine in ENGINES:
            for n in sizes:
                result = measure(engine, pattern, letter * n)
                rows.append(
                    {
                        "pattern": name,
                        "regex": pattern,
                        "engine": engine,
                        "n": n,
                        **result,
                    }
                )
                print(name, engine, n, result["status"], result["seconds"])
                if result["status"] != "ok":
                    break
    with RESULTS.open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    print(f"Wrote {len(rows)} rows to {RESULTS}")


if __name__ == "__main__":
    main()
