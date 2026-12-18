#!/usr/bin/env python3
"""
Cross-platform environment & browser readiness preflight for brand-visibility-seeder.
Pure Python 3 standard library — works on Windows, macOS, Linux, and WSL2.

Checks:
  - Python 3.10+ version
  - OS / WSL2 detection (important because 'claude --chrome' requires native OS Chrome)
  - Desktop Google Chrome / Chromium executable presence
  - Whether CDP port 127.0.0.1:9222 is currently listening
  - Availability of git, DNS lookup tools (nslookup / dig), and optional claude CLI
  - Suggested one-line install/fix commands for anything missing

Usage:
  python check_env.py [--cdp-port 9222]
"""

import argparse
import json
import os
import platform
import shutil
import socket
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


def is_port_open(host: str, port: int, timeout: float = 0.5) -> bool:
    try:
        with socket.create_connection((host, port), timeout=timeout):
            return True
    except Exception:
        return False


def main() -> int:
    parser = argparse.ArgumentParser(description="Preflight environment check for brand-visibility-seeder.")
    parser.add_argument("--cdp-port", type=int, default=9222, help="CDP port to probe (default: 9222)")
    args = parser.parse_args()

    sys_name = platform.system()
    wsl = is_wsl()
    py_ok = sys.version_info >= (3, 10)
    chrome_path = find_chrome()
    cdp_listening = is_port_open("127.0.0.1", args.cdp_port)
    dns_tool = shutil.which("nslookup") or shutil.which("dig")
    claude_cli = shutil.which("claude")
    npx_cli = shutil.which("npx")

    recommendations: list[str] = []
    if not py_ok:
        recommendations.append("Upgrade Python to 3.10+ (Windows: 'winget install Python.Python.3.12', macOS: 'brew install python@3.12').")
    if not chrome_path:
        if sys_name == "Windows":
            recommendations.append("Install Google Chrome: 'winget install Google.Chrome'")
        elif sys_name == "Darwin":
            recommendations.append("Install Google Chrome: 'brew install --cask google-chrome'")
        else:
            recommendations.append("Install Google Chrome or Chromium via your system package manager.")
    if wsl:
        recommendations.append(
            "WSL2 detected: native 'claude --chrome' extension bridging is not supported inside WSL2. "
            "Either run Claude Code in native Windows PowerShell with 'claude --chrome', or use Playwright MCP."
        )
    if not npx_cli:
        recommendations.append(
            "Node.js / npx not detected (only needed if you choose Playwright MCP instead of native 'claude --chrome')."
        )

    report = {
        "os": sys_name,
        "is_wsl2": wsl,
        "python_version": platform.python_version(),
        "python_310_ok": py_ok,
        "chrome_found": bool(chrome_path),
        "chrome_path": chrome_path or "",
        "cdp_port_checked": args.cdp_port,
        "cdp_port_listening": cdp_listening,
        "tools": {
            "git": bool(shutil.which("git")),
            "dns_lookup": os.path.basename(dns_tool) if dns_tool else "",
            "claude_cli": bool(claude_cli),
            "npx": bool(npx_cli),
        },
        "browser_options_guidance": {
            "option_1_claude_native_chrome": (
                "If Claude in Chrome browser tools are active in this session (started with 'claude --chrome' "
                "and extension from https://claude.ai/chrome), use them directly — no Playwright MCP or CDP 9222 needed."
            ),
            "option_2_playwright_mcp_cdp": (
                "If native Chrome tools are not active, use Playwright MCP ('claude mcp add playwright -- "
                "npx @playwright/mcp@latest --cdp-endpoint http://127.0.0.1:9222') + scripts/launch_chrome_cdp."
            ),
        },
        "recommendations": recommendations,
    }

    print(json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
