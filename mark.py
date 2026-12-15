#!/usr/bin/env python3
"""Update progress.json and push it to GitHub Pages.

  mark.py <status> <id> [<id> ...] [-m "log message"] [-n "current focus"] [-d "detail"]
  mark.py note -m "log message" [-n "current focus"]
  status: done | active | pending | note
"""
import argparse, datetime, json, os, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
PATH = os.path.join(HERE, "progress.json")

ap = argparse.ArgumentParser()
ap.add_argument("status", choices=["done", "active", "pending", "note"])
ap.add_argument("ids", nargs="*")
ap.add_argument("-m", "--message")
ap.add_argument("-n", "--now")
ap.add_argument("-d", "--detail")
a = ap.parse_args()

subprocess.run(["git", "pull", "-q", "--rebase"], cwd=HERE)
data = json.load(open(PATH))
now = datetime.datetime.now().astimezone().isoformat(timespec="seconds")
steps = {s["id"]: s for p in data["phases"] for s in p["steps"]}
unknown = [i for i in a.ids if i not in steps]
if unknown:
    sys.exit(f"unknown step ids: {unknown}")
if a.status != "note":
    for i in a.ids:
        s = steps[i]
        s["status"] = a.status
        s["updated"] = now
        if a.status == "active" and "started" not in s:
            s["started"] = now
        if a.status == "done":
            s["finished"] = now
        if a.detail is not None:
            s["detail"] = a.detail
if a.now:
    data["current"] = a.now
if a.message:
    data["log"].append({"t": now, "msg": a.message})
    data["log"] = data["log"][-80:]
data["updated"] = now
with open(PATH, "w") as f:
    json.dump(data, f, indent=1)

msg = a.message or f"Mark {', '.join(a.ids)} {a.status}"
subprocess.run(["git", "add", "progress.json"], cwd=HERE, check=True)
subprocess.run(["git", "commit", "-qm", msg], cwd=HERE, check=True)
subprocess.run(["git", "push", "-q"], cwd=HERE, check=True)
w = sum(s.get("weight", 1) for s in steps.values())
d = sum(s.get("weight", 1) for s in steps.values() if s["status"] == "done")
print(f"{d}/{w} weight done ({100 * d / w:.0f}%)")
