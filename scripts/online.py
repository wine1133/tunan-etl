from __future__ import annotations

import os
import re
import shutil
import signal
import subprocess
import sys
import time
import urllib.request
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BACKEND = ROOT / "backend"
DATA = BACKEND / "data"
DATA.mkdir(parents=True, exist_ok=True)
PORT = int(os.getenv("PORT", "9090"))
URL_PATTERNS = [
    re.compile(r"https://[a-zA-Z0-9-]+\.trycloudflare\.com"),
    re.compile(r"https://[a-zA-Z0-9.-]+\.serveousercontent\.com"),
]
STOP = False


def now() -> str:
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def log(message: str) -> None:
    line = f"[{now()}] {message}"
    print(line, flush=True)
    with (DATA / "online-supervisor.log").open("a", encoding="utf-8") as file:
        file.write(line + "\n")


def handle_stop(*_args) -> None:
    global STOP
    STOP = True


signal.signal(signal.SIGINT, handle_stop)
signal.signal(signal.SIGTERM, handle_stop)


def python_executable() -> str:
    for candidate in (ROOT / ".venv" / "Scripts" / "python.exe", ROOT / ".venv" / "bin" / "python"):
        if candidate.exists():
            return str(candidate)
    return sys.executable


def wait_for_health(timeout: float = 30.0) -> bool:
    deadline = time.time() + timeout
    while time.time() < deadline and not STOP:
        try:
            with urllib.request.urlopen(f"http://127.0.0.1:{PORT}/api/health", timeout=2) as response:
                if response.status == 200:
                    return True
        except Exception:
            time.sleep(0.6)
    return False


def terminate_process(process: subprocess.Popen | None, name: str) -> None:
    if not process or process.poll() is not None:
        return
    try:
        process.terminate()
        process.wait(timeout=6)
    except Exception:
        try:
            process.kill()
        except Exception:
            pass
    log(f"{name} 已停止")


def start_backend():
    log_file = (DATA / "backend.log").open("a", encoding="utf-8")
    env = os.environ.copy()
    env["PYTHONPATH"] = str(BACKEND)
    env["PORT"] = str(PORT)
    creationflags = 0x08000000 if os.name == "nt" else 0
    process = subprocess.Popen(
        [python_executable(), "-m", "uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", str(PORT)],
        cwd=str(BACKEND),
        env=env,
        stdout=log_file,
        stderr=subprocess.STDOUT,
        creationflags=creationflags,
    )
    (DATA / "backend.pid").write_text(str(process.pid), encoding="utf-8")
    log(f"后端启动，PID={process.pid}，端口={PORT}")
    if not wait_for_health():
        log("后端健康检查超时，请查看 backend/data/backend.log")
    return process, log_file


def find_binary(name: str, candidates: list[Path]) -> str:
    found = shutil.which(name)
    if found:
        return found
    for candidate in candidates:
        if candidate.exists():
            return str(candidate)
    raise RuntimeError(f"未找到 {name}，请先安装")


def parse_url(log_path: Path, process: subprocess.Popen, timeout: float) -> str:
    deadline = time.time() + timeout
    while time.time() < deadline and not STOP:
        content = log_path.read_text(encoding="utf-8", errors="replace") if log_path.exists() else ""
        for pattern in URL_PATTERNS:
            match = pattern.search(content)
            if match:
                return match.group(0)
        if process.poll() is not None:
            return ""
        time.sleep(0.65)
    return ""


def start_cloudflared():
    binary = find_binary(
        "cloudflared",
        [Path(r"C:\Program Files (x86)\cloudflared\cloudflared.exe"), Path(r"C:\Program Files\cloudflared\cloudflared.exe"), Path("/usr/local/bin/cloudflared")],
    )
    log_path = DATA / "cloudflared.log"
    log_file = log_path.open("w", encoding="utf-8")
    creationflags = 0x08000000 if os.name == "nt" else 0
    process = subprocess.Popen(
        [binary, "tunnel", "--url", f"http://127.0.0.1:{PORT}", "--no-autoupdate"],
        cwd=str(ROOT),
        stdout=log_file,
        stderr=subprocess.STDOUT,
        creationflags=creationflags,
    )
    log(f"尝试 Cloudflare Quick Tunnel，PID={process.pid}")
    url = parse_url(log_path, process, 14)
    if not url:
        reason = "配额限制/429" if "429" in log_path.read_text(encoding="utf-8", errors="replace") else "未返回地址"
        log(f"Cloudflare 通道暂不可用（{reason}），切换备用隧道")
        terminate_process(process, "Cloudflare 临时隧道")
        log_file.close()
        return None
    (DATA / "tunnel.pid").write_text(str(process.pid), encoding="utf-8")
    return process, log_file, "cloudflared", url


def start_serveo():
    binary = find_binary("ssh", [Path(r"C:\Windows\System32\OpenSSH\ssh.exe"), Path("/usr/bin/ssh")])
    log_path = DATA / "serveo.log"
    log_file = log_path.open("w", encoding="utf-8")
    creationflags = 0x08000000 if os.name == "nt" else 0
    known_hosts = "NUL" if os.name == "nt" else "/dev/null"
    process = subprocess.Popen(
        [
            binary,
            "-o", "StrictHostKeyChecking=no",
            "-o", f"UserKnownHostsFile={known_hosts}",
            "-o", "ServerAliveInterval=30",
            "-o", "ServerAliveCountMax=3",
            "-o", "ExitOnForwardFailure=yes",
            "-R", f"80:127.0.0.1:{PORT}",
            "serveo.net",
        ],
        cwd=str(ROOT),
        stdin=subprocess.DEVNULL,
        stdout=log_file,
        stderr=subprocess.STDOUT,
        creationflags=creationflags,
    )
    (DATA / "tunnel.pid").write_text(str(process.pid), encoding="utf-8")
    log(f"启动 Serveo SSH 公网隧道，PID={process.pid}")
    url = parse_url(log_path, process, 28)
    if not url:
        log("Serveo 隧道未返回公网地址，请查看 backend/data/serveo.log")
        terminate_process(process, "Serveo 隧道")
        log_file.close()
        return None
    return process, log_file, "serveo", url


def start_tunnel(preferred: str = "auto"):
    public_file = DATA / "public-url.txt"
    public_file.unlink(missing_ok=True)
    mode = preferred.lower().strip()
    result = None
    if mode in ("auto", "cloudflared"):
        result = start_cloudflared()
    if result is None and mode in ("auto", "serveo"):
        result = start_serveo()
    if result is None:
        return None, None, mode, ""
    process, log_file, provider, url = result
    public_file.write_text(url, encoding="utf-8")
    (DATA / "tunnel-provider.txt").write_text(provider, encoding="utf-8")
    log(f"公网地址就绪（{provider}）：{url}")
    return process, log_file, provider, url


def main() -> None:
    (DATA / "online.pid").write_text(str(os.getpid()), encoding="utf-8")
    backend = None
    tunnel = None
    backend_log = None
    tunnel_log = None
    provider = os.getenv("TUNNEL_PROVIDER", "auto")
    try:
        backend, backend_log = start_backend()
        tunnel, tunnel_log, provider, url = start_tunnel(provider)
        if tunnel is None:
            log("两种公网隧道均不可用，稍后自动重试；本地服务仍保持在 9090 端口运行")
        log("守护进程运行中：后端每 4 秒检查，隧道异常后按退避策略自动恢复")
        while not STOP:
            if backend.poll() is not None:
                log("检测到后端退出，正在重启")
                backend, backend_log = start_backend()
            if tunnel is None or tunnel.poll() is not None:
                log("隧道未运行，20 秒后尝试恢复")
                time.sleep(20)
                if STOP:
                    break
                tunnel, tunnel_log, provider, url = start_tunnel("serveo" if provider == "serveo" else "auto")
            time.sleep(4)
    except Exception as exc:
        log(f"守护进程异常：{exc}")
        raise
    finally:
        terminate_process(tunnel, "公网隧道")
        terminate_process(backend, "后端")
        for item in ("backend.pid", "tunnel.pid", "online.pid"):
            (DATA / item).unlink(missing_ok=True)
        for handle in (backend_log, tunnel_log):
            try:
                if handle:
                    handle.close()
            except Exception:
                pass


if __name__ == "__main__":
    main()
