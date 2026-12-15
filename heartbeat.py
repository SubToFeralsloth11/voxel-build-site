#!/usr/bin/env python3
"""Pushes a tracker update every minute: timestamp, code stats, new game commits,
and the current focus from now.txt (written by the builder)."""
import datetime, json, os, subprocess, time

HERE = os.path.dirname(os.path.abspath(__file__))
PATH = os.path.join(HERE, "progress.json")
NOW = os.path.join(HERE, "now.txt")
GAME = os.path.expanduser("~/Code/create-and-destroy")


def git(*a, cwd=HERE):
    return subprocess.run(["git", *a], cwd=cwd, capture_output=True, text=True).stdout.strip()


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
    commits = git("rev-list", "--count", "HEAD", cwd=GAME) or "0"
    return {"files": files, "lines": lines, "commits": int(commits)}


while True:
    try:
        git("pull", "-q", "--rebase")
        data = json.load(open(PATH))
        now = datetime.datetime.now().astimezone().isoformat(timespec="seconds")
        data["stats"] = code_stats()
        head = git("log", "-1", "--format=%h %s", cwd=GAME)
        if head and data.get("last_commit") != head:
            data["last_commit"] = head
            data["log"].append({"t": now, "msg": "Commit " + head})
            data["log"] = data["log"][-80:]
        if os.path.exists(NOW):
            cur = open(NOW).read().strip()
            if cur:
                data["current"] = cur
        data["updated"] = now
        data["heartbeat"] = now
        with open(PATH, "w") as f:
            json.dump(data, f, indent=1)
        git("add", "progress.json")
        git("commit", "-qm", "Heartbeat " + now[11:16])
        git("push", "-q")
    except Exception as e:  # keep beating through transient git/network errors
        print("heartbeat error:", e, flush=True)
    time.sleep(60)
