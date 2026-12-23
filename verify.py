#!/usr/bin/env python3
"""Check this forecast record from its Git history. Standard library and git only.

    git clone https://github.com/cezecta-create/episode-watch-vic-forecasts
    cd episode-watch-vic-forecasts
    python3 verify.py                          # Git history only
    python3 verify.py --activity pushes.json   # also use the push times that GitHub recorded

It fails if any published line was ever changed or removed, if a commit rewrites a file, or if
forecasts are out of order. It reports how long after issue each forecast was committed (or pushed),
and how many daily forecasts were recorded before the day they are for. It computes no skill scores.

pushes.json: gh api --paginate --slurp "repos/cezecta-create/episode-watch-vic-forecasts/activity?per_page=100" > pushes.json
"""
import argparse
import datetime as dt
import json
import statistics
import subprocess
import sys

AEST = dt.timezone(dt.timedelta(hours=10))
ON_TIME_MIN = 60


def git(*args):
    return subprocess.run(["git", *args], check=True, capture_output=True).stdout


def when(text):
    return dt.datetime.fromisoformat(text.replace("Z", "+00:00"))


def push_times(path, commits):
    """Time of the first push whose history contains each commit (pushes listed by GitHub)."""
    data = json.load(open(path, encoding="utf-8"))
    flat = [x for page in data for x in (page if isinstance(page, list) else [page])]
    pushes = sorted((when(x["timestamp"]), x["after"]) for x in flat if x["ref"] == "refs/heads/main")
    forced = [x["timestamp"] for x in flat if x["ref"] == "refs/heads/main"
              and x["activity_type"] in ("force_push", "branch_deletion")]
    pos = {sha: i for i, (sha, _) in enumerate(commits)}
    out = {}
    for i, (sha, _) in enumerate(commits):
        out[sha] = next((t for t, after in pushes if pos.get(after, -1) >= i), None)
    return out, forced


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--activity", help="JSON saved from GitHub's repository activity API")
    a = ap.parse_args()
    problems = []

    if git("rev-parse", "--is-shallow-repository").strip() == b"true":
        sys.exit("This is a shallow clone. Run: git fetch --unshallow")
    if git("status", "--porcelain", "--", "forecasts").strip():
        problems.append("the working copy under forecasts/ differs from the last commit")

    commits = [ln.split(" ", 1) for ln in
               git("log", "--reverse", "--first-parent", "--format=%H %cI", "HEAD").decode().splitlines()]
    times = {sha: when(t) for sha, t in commits}
    basis = "commit"
    if a.activity:
        pushed, forced = push_times(a.activity, commits)
        problems += [f"GitHub recorded a forced push or deletion at {t}" for t in forced]
        problems += [f"no push recorded for commit {s[:10]}" for s, t in pushed.items() if t is None]
        times = {s: t for s, t in pushed.items() if t}
        basis = "push"

    seen, rows = {}, []
    for sha, _ in commits:
        now = {}
        for ln in git("ls-tree", "-r", sha, "--", "forecasts").decode().splitlines():
            meta, path = ln.split("\t", 1)
            now[path] = meta.split()[2]
        for path in set(seen) - set(now):
            problems.append(f"{sha[:10]} removes {path}")
        for path in sorted(now):
            old_blob, old = seen.get(path, (None, b""))
            if now[path] == old_blob:
                continue
            new = git("cat-file", "blob", now[path])
            if not new.startswith(old):
                problems.append(f"{sha[:10]} changes lines already published in {path}")
            else:
                rows += [(json.loads(x), times.get(sha)) for x in new[len(old):].splitlines()]
            seen[path] = (now[path], new)

    issued = [when(r["issued_utc"]) for r, _ in rows]
    if any(b <= x for x, b in zip(issued, issued[1:])):
        problems.append("forecast runs are not in strictly increasing order of issue time")
    if any(r.get("show_skill_scores") is not False for r, _ in rows):
        problems.append("a row carries skill scores")

    print(f"commits: {len(commits)}   forecast runs: {len(rows)}")
    if rows:
        delay = [(t - i).total_seconds() / 60 for i, (_, t) in zip(issued, rows) if t]
        print(f"first run issued {issued[0].isoformat()}, last {issued[-1].isoformat()}")
        if delay:
            print(f"{basis} time minus issue time: median {statistics.median(delay):.1f} min, "
                  f"max {max(delay):.1f} min; within {ON_TIME_MIN} min: "
                  f"{sum(0 <= d <= ON_TIME_MIN for d in delay)} of {len(delay)}")
            if min(delay) < 0:
                problems.append(f"a {basis} time is earlier than the issue time it contains")
        first = {}
        for r, t in rows:
            for pid, st in r["stations"].items():
                if "daily" in st and t:
                    first.setdefault((pid, st["daily"]["for_day_aest"]), t)
        ahead = sum(t < dt.datetime.fromisoformat(day).replace(tzinfo=AEST) for (_, day), t in first.items())
        print(f"daily forecasts recorded before the day began (AEST): {ahead} of {len(first)}")

    for p in problems:
        print("PROBLEM:", p)
    print("FAILED" if problems else "OK: nothing published was ever changed or removed")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
