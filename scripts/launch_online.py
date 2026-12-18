from __future__ import annotations

import os
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "backend" / "data"
DATA.mkdir(parents=True, exist_ok=True)
URL_FILE = DATA / "public-url.txt"
LAUNCH_LOG = DATA / "online-launch.log"


def main() -> int:
    if URL_FILE.exists():
        URL_FILE.unlink()
    log_file = LAUNCH_LOG.open("w", encoding="utf-8")
    flags = 0
    if os.name == "nt":
        flags = 0x00000200 | 0x08000000  # CREATE_NEW_PROCESS_GROUP | CREATE_NO_WINDOW
    process = subprocess.Popen(
        [sys.executable, str(ROOT / "scripts" / "online.py")],
        cwd=str(ROOT),
        stdin=subprocess.DEVNULL,
        stdout=log_file,
        stderr=subprocess.STDOUT,
        creationflags=flags,
        close_fds=True,
    )
    print(f"守护进程已提交，PID={process.pid}，正在等待公网地址…", flush=True)
    deadline = time.time() + 75
    while time.time() < deadline:
        if URL_FILE.exists():
            url = URL_FILE.read_text(encoding="utf-8").strip()
            if url:
                print(f"PUBLIC_URL={url}")
                return 0
        if process.poll() is not None:
            break
        time.sleep(0.8)
    print("公网地址生成失败，最后日志：", file=sys.stderr)
    if LAUNCH_LOG.exists():
        print(LAUNCH_LOG.read_text(encoding="utf-8", errors="replace")[-3000:], file=sys.stderr)
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
