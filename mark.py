#!/usr/bin/env python3
"""Post a tracker update (only when something new happens) and push it.

  mark.py <status> [<id> ...] -m "what happened" [-n "current focus"] [-w "why it takes long"] [-i picture.png] [-d detail]
  status: done | active | pending | note   (note = message only, no step change)

Each -m becomes a popup on the site. -i copies a picture into img/ and shows it
with the update. -w adds a "why is this taking a while" explanation.
"""
import argparse, datetime, json, os, shutil, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
PATH = os.path.join(HERE, "progress.json")
GAME = os.path.expanduser("~/Code/create-and-destroy")

ap = argparse.ArgumentParser()
ap.add_argument("status", choices=["done", "active", "pending", "note"])
ap.add_argument("ids", nargs="*")
ap.add_argument("-m", "--message")
ap.add_argument("-n", "--now")
ap.add_argument("-d", "--detail")
ap.add_argument("-w", "--why")
ap.add_argument("-i", "--image")
a = ap.parse_args()


def git(*args, cwd=HERE):
    return subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True).stdout.strip()


def code_stats():
    files = lines = 0
    for root, _, names in os.walk(GAME):
        if "/." in root:
            continue
        for n in names:
            if n.endswith((".gd", ".gdshader", ".tscn")):
                files += 1
                with open(os.path.join(root, n), errors="ignore") as f:
                    lines += sum(1 for _ in f)
    return {"files": files, "lines": lines, "commits": int(git("rev-list", "--count", "HEAD", cwd=GAME) or 0)}


git("pull", "-q", "--rebase")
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
if a.why is not None:
    data["why"] = a.why
entry = {"t": now, "msg": a.message or f"{', '.join(a.ids)} → {a.status}"}
if a.why:
    entry["why"] = a.why
if a.image:
    os.makedirs(os.path.join(HERE, "img"), exist_ok=True)
    name = now[:19].replace(":", "-") + os.path.splitext(a.image)[1]
    shutil.copy(a.image, os.path.join(HERE, "img", name))
    entry["img"] = "img/" + name
data["log"].append(entry)
data["log"] = data["log"][-100:]
data["stats"] = code_stats()
data["updated"] = now
with open(PATH, "w") as f:
    json.dump(data, f, indent=1)

git("add", "-A")
git("commit", "-qm", entry["msg"][:72])
r = subprocess.run(["git", "push", "-q"], cwd=HERE)
if r.returncode:
    git("pull", "-q", "--rebase")
    subprocess.run(["git", "push", "-q"], cwd=HERE, check=True)
w = sum(s.get("weight", 1) for s in steps.values())
d = sum(s.get("weight", 1) for s in steps.values() if s["status"] == "done")
print(f"{d}/{w} weight done ({100 * d / w:.0f}%)")
