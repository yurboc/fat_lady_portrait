#!/usr/bin/env python3
"""app/version.json = VERSION + короткий git-хеш + дата сборки."""
import datetime as dt, json, subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

def sha():
    try:
        return subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=ROOT,
                              capture_output=True, text=True, timeout=10).stdout.strip() or "nogit"
    except Exception:
        return "nogit"

version = (ROOT / "VERSION").read_text().strip()
data = {"version": version, "sha": sha(),
        "built_at": dt.datetime.now().astimezone().strftime("%Y-%m-%d %H:%M")}
(ROOT / "app" / "version.json").write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
print("version.json:", data)
