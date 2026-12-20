"""Install a per-user macOS timer for local commits of verified TV changes."""
import argparse
import os
from pathlib import Path
import plistlib
import subprocess
import sys

label = "local.jarvis.tv-sync"
domain = f"gui/{os.getuid()}"
plist = Path.home() / "Library/LaunchAgents" / (label + ".plist")
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("host", nargs="?")
parser.add_argument("--remove", action="store_true")
args = parser.parse_args()
if not args.remove and not args.host:
    parser.error("Provide the SSH host")
if plist.exists():
    if subprocess.run(["launchctl", "print", domain + "/" + label],
                      stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL).returncode == 0:
        subprocess.run(["launchctl", "bootout", domain + "/" + label], check=True)
    plist.unlink()
if args.remove:
    sys.exit()
root = Path(__file__).resolve().parents[1]
log = Path.home() / "Library/Logs" / (label + ".log")
job = dict(Label=label, RunAtLoad=True, StartInterval=300, ProcessType="Background",
           ProgramArguments=[sys.executable, str(root / "tools/commit-tv.py"), args.host],
           EnvironmentVariables={"GIT_TERMINAL_PROMPT": "0"},
           StandardOutPath=str(log), StandardErrorPath=str(log))
plist.parent.mkdir(parents=True, exist_ok=True)
with plist.open("xb") as f:
    plistlib.dump(job, f)
subprocess.run(["launchctl", "bootstrap", domain, str(plist)], check=True)
