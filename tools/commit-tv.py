"""Commit only tested TV routes matching the running Home Assistant installation."""
import argparse
import hashlib
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
FILES = ("jarvis_code/tv.py", "jarvis_code/night.sh", "station-intents.yaml")
REMOTE = ["/config/" + ("custom_components/" if "/" in p else "") + p for p in FILES]


def run(*args, **kwargs):
    return subprocess.check_output(args, **kwargs).decode().strip()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("host", help="SSH alias or user@host")
    parser.add_argument("--container", default="alice-tv-ha")
    parser.add_argument("--source", type=Path, default=ROOT.parent)
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--push", action="store_true")
    args = parser.parse_args()
    source = args.source.resolve()
    os.chdir(ROOT)
    if not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9_.-]*", args.container):
        sys.exit("Invalid container name")
    if run("git", "status", "--porcelain", "--untracked-files=no"):
        sys.exit("Commit or stash tracked changes first")
    branch = run("git", "symbolic-ref", "--short", "HEAD")
    if branch != "main":
        sys.exit("Run from main")
    hashes = run("ssh", "-T", "-o", "ServerAliveInterval=10", "-o", "ServerAliveCountMax=2", "-o", "BatchMode=yes", "-o", "StrictHostKeyChecking=yes",
                 "-o", "ConnectTimeout=8", "--", args.host, "docker", "exec",
                 args.container, "sha256sum", *REMOTE)
    deployed = {path: digest for digest, path in (line.split() for line in hashes.splitlines())}
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp)
        run("git", "checkout-index", "--all", "--prefix=" + tmp + "/")
        for name, remote in zip(FILES, REMOTE):
            data = (source / name).read_bytes()
            if hashlib.sha256(data).hexdigest() != deployed.get(remote):
                sys.exit("Deployment mismatch: " + name)
            public = re.sub(rb"media_player\.android_tv(?:_\d{1,3}){4}\b",
                            b"media_player.android_tv", data)
            (folder / name).write_bytes(public)
        changed = [p for p in FILES if (folder / p).read_bytes() != Path(p).read_bytes()]
        if not changed:
            print("Docker and repository match")
            return
        # Scan the new lines before writing to the public working tree.
        for path in changed:
            diff = subprocess.run(["git", "diff", "--no-index", "--", path, str(folder / path)],
                                  capture_output=True, text=True)
            if diff.returncode != 1 or "Binary files" in diff.stdout:
                sys.exit("Cannot inspect " + path)
            for line in diff.stdout.splitlines()[4:]:
                if line.startswith("+") and re.search(
                    r"(?i)password|secret|token|api[_-]?key|bearer|private key|/Users/|"
                    r"(?:\d{1,3}[._]){3}\d{1,3}|[A-Za-z0-9_+/=-]{36,}", line):
                    sys.exit("Review sensitive data in " + path)
        for test in sorted(folder.glob("test-*.py")):
            subprocess.run([sys.executable, test.name], cwd=folder, check=True)
        if args.check:
            sys.exit("Pending commit: " + ", ".join(changed))
        if run("git", "status", "--porcelain", "--untracked-files=no"):
            sys.exit("Working tree changed during tests")
        for path in changed:
            Path(path).write_bytes((folder / path).read_bytes())
        subprocess.run(["git", "diff", "--check", "--", *changed], check=True)
        subprocess.run(["git", "commit", "--only", "-m",
                        "Синхронизировать проверенные команды ТВ из Docker", "--", *changed], check=True)
        if args.push:
            subprocess.run(["git", "push", "origin", "main"], check=True)


if __name__ == "__main__":
    main()
