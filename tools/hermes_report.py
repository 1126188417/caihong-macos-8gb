"""Read-only GitHub Actions report for caihong. Python 3.10+; no auth, disk or device access."""
import argparse
import json
import re
import sys
import time
import urllib.error
import urllib.request

REPO = "1126188417/caihong-macos-8gb"
WORKFLOW = ".github/workflows/caihong-8gb-handoff.yml"
RUN = 50577727179
SHA = "3c1ddf4772708a704b14665aab2a5d68e9d38385"
RESULT = re.compile(r"H1 success HOST-ONLY seg=(\d+) head=(\d+) stress=(\d+) ram=(\d+) fit=10 reject=5 late=2")
STATES = {"queued", "in_progress", "waiting", "pending", "requested", "completed"}


def get(path):
    req = urllib.request.Request("https://api.github.com/repos/" + REPO + "/actions/runs/" + path,
                                 headers={"User-Agent": "caihong-public-receipt/1", "Accept": "application/vnd.github+json"})
    with urllib.request.urlopen(req, timeout=20) as f:
        return json.loads(f.read(1024 * 1024))


def report(run, sha, fetch=get):
    data = fetch(str(run))
    if (data.get("id"), data.get("head_sha"), data.get("head_branch"), data.get("path"),
        data.get("repository", {}).get("full_name")) != (run, sha, "main", WORKFLOW, REPO):
        return "CHECK run-mismatch", 2
    if data.get("status") not in STATES:
        return "CHECK unknown-status", 2
    if data["status"] != "completed":
        return "PENDING " + data["status"], 3
    attempt = data["run_attempt"]
    if not isinstance(attempt, int) or attempt < 1:
        return "CHECK attempt", 2
    jobs = fetch(f"{run}/attempts/{attempt}/jobs")["jobs"]
    if not jobs or any(j.get("run_id") != run or j.get("head_sha") != sha for j in jobs):
        return "CHECK job-mismatch", 2
    receipts = [j for j in jobs if j["name"].startswith("H1 ")]
    build = [j for j in jobs if j["name"] == "xnu"]
    if data["conclusion"] != "success":
        stage = "unknown"
        if len(receipts) == 1:
            m = re.fullmatch(r"H1 (?:failure|cancelled) STOP-([A-Za-z0-9-]{1,70})", receipts[0]["name"])
            if m:
                stage = m.group(1)
        if stage == "unknown" and len(build) == 1:
            nums = [str(x["number"]) for x in build[0].get("steps", [])
                    if x.get("conclusion") == "failure" and isinstance(x.get("number"), int)]
            if nums:
                stage = "step-" + nums[0]
        return f"STOP stage={stage} attempt={attempt}", 1
    if len(build) != 1 or len(receipts) != 1 or len(jobs) != 2 or any(j["conclusion"] != "success" for j in jobs):
        return "CHECK missing-job", 2
    m = RESULT.fullmatch(receipts[0]["name"])
    if not m:
        return "CHECK receipt", 2
    seg, head, stress, ram = map(int, m.groups())
    if not (0 < seg <= 64 and 0 < head < stress <= 759 << 20 and stress-head == 208 << 20
            and head % 16384 == 0 and ram == 5974 << 20):
        return "CHECK geometry", 2
    return f"PASS {m[0]} attempt={attempt}", 0


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--wait", action="store_true", help="one process, at most 21 status reads over about 30 minutes")
    p.add_argument("--run", type=int)
    p.add_argument("--sha")
    args = p.parse_args()
    if (args.run is None) != (args.sha is None) or (args.run is not None and
            (args.run < 1 or not re.fullmatch("[a-f0-9]{40}", args.sha))):
        p.error("use --run and --sha together")
    run, sha = args.run or RUN, args.sha or SHA
    print(f"H1 {sha[:12]} https://github.com/{REPO}/actions/runs/{run}", flush=True)
    for i in range(21):
        try:
            text, code = report(run, sha)
        except urllib.error.HTTPError as e:
            text, code = f"CHECK public-API HTTP-{e.code}", 2
        except (OSError, ValueError, TypeError, KeyError, AttributeError):
            text, code = "CHECK network-or-response", 2
        if code != 3 or not args.wait or i == 20:
            print(text)
            print("hardware=untested flash=NO")
            return code
        time.sleep(90)


if __name__ == "__main__":
    sys.exit(main())
