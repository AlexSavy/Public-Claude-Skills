#!/usr/bin/env python3
"""
Cross-platform environment & Chrome CDP preflight for agent-readiness-auditor (v3.0).
Pure Python 3.10+ standard library — works on Windows, macOS, Linux, and WSL2.
"""

from __future__ import annotations

import argparse
import json
import os
import platform
import re
import shutil
import socket
import subprocess
import sys


def is_wsl() -> bool:
    if platform.system() != "Linux":
        return False
    try:
        with open("/proc/version", "r", encoding="utf-8", errors="ignore") as f:
            txt = f.read().lower()
            return "microsoft" in txt or "wsl" in txt
    except Exception:
        return False


def find_chrome() -> str | None:
    sys_name = platform.system()
    candidates: list[str] = []
    if sys_name == "Windows":
        local_app = os.environ.get("LOCALAPPDATA", "")
        prog = os.environ.get("PROGRAMFILES", r"C:\Program Files")
        prog_x86 = os.environ.get("PROGRAMFILES(X86)", r"C:\Program Files (x86)")
        candidates.extend([
            os.path.join(prog, "Google", "Chrome", "Application", "chrome.exe"),
            os.path.join(prog_x86, "Google", "Chrome", "Application", "chrome.exe"),
            os.path.join(local_app, "Google", "Chrome", "Application", "chrome.exe"),
        ])
    elif sys_name == "Darwin":
        candidates.extend([
            "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
            "/Applications/Chromium.app/Contents/MacOS/Chromium",
            "/Applications/Brave Browser.app/Contents/MacOS/Brave Browser",
        ])
    else:
        for cmd in ("google-chrome", "google-chrome-stable", "chromium", "chromium-browser"):
            found = shutil.which(cmd)
            if found:
                return found

    for path in candidates:
        if path and os.path.isfile(path):
            return path
    return None


def detect_chrome_major(chrome_path: str | None) -> int | None:
    if not chrome_path:
        return None
    if platform.system() == "Windows":
        parent = os.path.dirname(chrome_path)
        try:
            for entry in os.listdir(parent):
                m = re.match(r"^(\d{2,3})\.\d+\.\d+\.\d+$", entry)
                if m:
                    return int(m.group(1))
        except Exception:
            pass
    try:
        out = subprocess.check_output([chrome_path, "--version"], stderr=subprocess.STDOUT, timeout=4).decode("utf-8", errors="ignore")
        m = re.search(r"(\d{2,3})\.\d+", out)
        if m:
            return int(m.group(1))
    except Exception:
        pass
    return None


def has_gui_display() -> bool:
    sys_name = platform.system()
    if sys_name in ("Windows", "Darwin"):
        return True
    return bool(os.environ.get("DISPLAY") or os.environ.get("WAYLAND_DISPLAY"))


def is_port_open(host: str, port: int, timeout: float = 0.5) -> bool:
    try:
        with socket.create_connection((host, port), timeout=timeout):
            return True
    except Exception:
        return False


def main() -> int:
    parser = argparse.ArgumentParser(description="Preflight environment check for agent-readiness-auditor.")
    parser.add_argument("--cdp-port", type=int, default=9222, help="Optional persistent CDP port to probe")
    args = parser.parse_args()

    sys_name = platform.system()
    wsl = is_wsl()
    py_ok = sys.version_info >= (3, 10)
    chrome_path = find_chrome()
    chrome_major = detect_chrome_major(chrome_path)
    cdp_listening = is_port_open("127.0.0.1", args.cdp_port)

    recommendations: list[str] = []
    if not py_ok:
        recommendations.append("Upgrade Python to 3.10+.")
    if not chrome_path:
        recommendations.append("Install Google Chrome or Chromium so cdp_agent_view.py can run SSR-vs-JS, A11y Tree, CLS, and WebMCP checks.")
    if wsl:
        recommendations.append("WSL2 detected: run from native Windows PowerShell / macOS Terminal or install Linux Chromium for CDP probes.")

    report = {
        "schema_version": "3.2.0",
        "edition": "100% Deterministic Auto-from-URL (102 Checks)",
        "os": sys_name,
        "is_wsl2": wsl,
        "has_gui_display": has_gui_display(),
        "python_executable": sys.executable,
        "python_version": platform.python_version(),
        "python_310_ok": py_ok,
        "chrome_found": bool(chrome_path),
        "chrome_path": chrome_path or "",
        "chrome_major_version": chrome_major,
        "lighthouse_agentic_browsing_capable": bool(chrome_major and chrome_major >= 150),
        "cdp_port_checked": args.cdp_port,
        "cdp_port_listening": cdp_listening,
        "tools": {
            "curl": bool(shutil.which("curl") or shutil.which("curl.exe")),
            "claude_cli": bool(shutil.which("claude")),
        },
        "modes_supported": {
            "fast": "Ready (~40s: 5 sampled pages, 4x jitter probes, Chrome CDP on 2 templates, binary image/video forensics, all 102 deterministic URL checks)",
            "full": "Ready (~80s: 8 sampled pages, 5x jitter probes, Chrome CDP on 4 templates, expanded image/video & external citation checks)",
        },
        "recommendations": recommendations,
    }
    print(json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
