from __future__ import annotations

import os
import signal
import subprocess
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "backend" / "data"


def stop_pid(pid: int, label: str) -> None:
    if pid <= 0:
        return
    if os.name == "nt":
        subprocess.run(["taskkill", "/PID", str(pid), "/T", "/F"], capture_output=True, text=True)
    else:
        try:
            os.kill(pid, signal.SIGTERM)
        except ProcessLookupError:
            return
    print(f"{label}已停止 (PID {pid})")


def main() -> None:
    order = [("online.pid", "守护进程"), ("tunnel.pid", "公网隧道"), ("backend.pid", "后端服务"), ("server.pid", "本地后端")]
    seen: set[int] = set()
    for filename, label in order:
        path = DATA / filename
        if not path.exists():
            continue
        try:
            pid = int(path.read_text(encoding="utf-8").strip())
        except Exception:
            path.unlink(missing_ok=True)
            continue
        if pid not in seen:
            stop_pid(pid, label)
            seen.add(pid)
        path.unlink(missing_ok=True)
        time.sleep(0.25)
    (DATA / "public-url.txt").unlink(missing_ok=True)
    print("本地服务与公网隧道已停止")


if __name__ == "__main__":
    main()
