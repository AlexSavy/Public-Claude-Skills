#!/usr/bin/env python3
"""Read-Only Real Desktop Google Chrome Multi-Viewport (320–1440px), Safari UX, Visual Anti-AI & Console Probe.

Zero third-party dependencies required! Drives the user's installed Google Chrome / Chromium directly over
a local Chrome DevTools Protocol (CDP) WebSocket (`127.0.0.1`) in a real visible browser window using an
isolated temporary profile (cleaned up automatically when the check completes).

Fallback order:
  1. Direct Real Google Chrome CDP (`chrome.exe` / `Google Chrome.app` / `google-chrome`) — visible window by default!
  2. Python `playwright` (`channel="chrome"`, visible window by default) if Chrome binary isn't in standard paths.
  3. Exits with code 2 only if neither Chrome nor Playwright is available on the machine.
"""
from __future__ import annotations

import argparse
import base64
import json
import os
import pathlib
import platform
import shutil
import socket
import struct
import subprocess
import sys
import tempfile
import time
import urllib.request

VIEWPORTS = [
    (320, 568, True, "mobile-320"),
    (375, 812, True, "mobile-375"),
    (768, 1024, True, "tablet-768"),
    (1024, 768, False, "laptop-1024"),
    (1440, 900, False, "desktop-1440"),
]

JS_VIEWPORT_EVAL = r"""(() => {
  const vw = window.innerWidth, vh = window.innerHeight;
  const overflowX = Math.max(0, document.documentElement.scrollWidth - vw);
  const fonts = document.fonts ? document.fonts.size : 0;
  const brokenImgs = [...document.images]
    .filter(i => i.complete && i.naturalWidth === 0 && (i.getAttribute('src') || '').trim())
    .map(i => i.getAttribute('src')).slice(0, 5);
  const distortedImgs = [...document.images].filter(i => {
    if (!i.complete || i.naturalWidth < 120 || i.naturalHeight < 120) return false;
    const r = i.getBoundingClientRect();
    if (r.width < 60 || r.height < 60) return false;
    const fit = getComputedStyle(i).objectFit;
    if (fit === 'cover' || fit === 'contain' || fit === 'scale-down') return false;
    return Math.abs((i.naturalWidth / i.naturalHeight) - (r.width / r.height)) > 0.28;
  }).map(i => i.getAttribute('src')).slice(0, 5);
  const tinyText = [...document.querySelectorAll('body *')].filter(e =>
    e.children.length === 0 && e.textContent.trim() && e.offsetParent !== null &&
    parseFloat(getComputedStyle(e).fontSize) < 12
  ).length;
  const smallInputs = [...document.querySelectorAll(
    'input:not([type=hidden]):not([type=checkbox]):not([type=radio]), select, textarea'
  )].filter(e => e.offsetParent !== null && parseFloat(getComputedStyle(e).fontSize) < 16).length;
  const unlabeledInputs = [...document.querySelectorAll(
    'input:not([type=hidden]):not([type=submit]):not([type=button]), select, textarea'
  )].filter(e => {
    if (e.offsetParent === null) return false;
    if (e.getAttribute('aria-label') || e.getAttribute('aria-labelledby') || e.closest('label')) return false;
    if (e.id && document.querySelector('label[for="' + CSS.escape(e.id) + '"]')) return false;
    return true;
  }).length;
  const unnamedLinks = [...document.querySelectorAll('a[href]')].filter(a => {
    if (a.offsetParent === null || a.getAttribute('aria-hidden') === 'true') return false;
    if ((a.innerText || '').trim() || a.getAttribute('aria-label') || a.getAttribute('aria-labelledby') || a.getAttribute('title')) return false;
    if (a.querySelector('img[alt]:not([alt=""])') || a.querySelector('svg title')) return false;
    return true;
  }).length;
  const hasMainLandmark = Boolean(document.querySelector('main, [role="main"]'));
  const FOCUS_SEL = 'a[href], button, input, select, textarea, summary, label, [tabindex]:not([tabindex="-1"])';
  const nonFocusablePointers = [];
  for (const el of document.querySelectorAll('body *')) {
    if (nonFocusablePointers.length >= 15) break;
    if (el.getAttribute('aria-hidden') === 'true') continue;
    const cs = getComputedStyle(el);
    if (cs.cursor !== 'pointer' || cs.display === 'none' || cs.visibility === 'hidden' || parseFloat(cs.opacity) === 0) continue;
    const r = el.getBoundingClientRect();
    if (r.width <= 0 || r.height <= 0) continue;
    if (el.matches(FOCUS_SEL) || el.closest(FOCUS_SEL) || el.querySelector(FOCUS_SEL)) continue;
    let inheritedPointer = false;
    let p = el.parentElement;
    while (p && p !== document.documentElement) {
      if (getComputedStyle(p).cursor === 'pointer') {
        inheritedPointer = true;
        break;
      }
      p = p.parentElement;
    }
    if (inheritedPointer) continue;
    const tag = el.tagName.toLowerCase();
    const cls = (typeof el.className === 'string' && el.className.trim()) ? '.' + el.className.trim().split(/\s+/)[0] : '';
    const txt = ((el.innerText || el.getAttribute('aria-label') || '').trim().replace(/\s+/g, ' ')).slice(0, 32);
    nonFocusablePointers.push(`${tag}${cls}${txt ? ' ("' + txt + '")' : ''}`);
  }
  const h1 = document.querySelector('h1');
  const h1Bottom = h1 ? Math.round(h1.getBoundingClientRect().bottom) : -1;
  const ctas = [...document.querySelectorAll(
    'a[href*="/go/"], a[href*="/out/"], a.btn, button.btn, [class*="cta"], main a, header a, main button'
  )].filter(e => {
    const r = e.getBoundingClientRect();
    return r.width >= 80 && r.height >= 34 && r.top >= 0;
  });
  const firstCtaBottom = ctas.length ? Math.round(Math.min(...ctas.map(e => e.getBoundingClientRect().bottom))) : -1;
  const mobileBars = [...document.querySelectorAll('[class*="mobile-bar"], [class*="sticky-bar"], [class*="bottom-bar"]')]
    .filter(e => e.offsetParent !== null && getComputedStyle(e).display !== 'none').length;
  const gradientHeadings = [...document.querySelectorAll('h1, h2, h3, h1 span, h2 span')]
    .filter(e => {
      const cs = getComputedStyle(e);
      return (cs.backgroundClip === 'text' || cs.webkitBackgroundClip === 'text') &&
             cs.backgroundImage && cs.backgroundImage.includes('gradient');
    }).length;
  const pillBadges = [...document.querySelectorAll('span, div, a, button')]
    .filter(e => {
      if (e.offsetParent === null) return false;
      const r = e.getBoundingClientRect();
      if (r.height < 16 || r.height > 44 || r.width > 260) return false;
      return parseFloat(getComputedStyle(e).borderTopLeftRadius) >= 999;
    }).length;
  return {
    vw, vh, overflowX, fonts, brokenImgs, distortedImgs, tinyText, smallInputs,
    unlabeledInputs, unnamedLinks, hasMainLandmark, nonFocusablePointers, h1Bottom, firstCtaBottom,
    mobileBars, gradientHeadings, pillBadges, pageHeight: document.documentElement.scrollHeight
  };
})()"""


def find_chrome_binary() -> str | None:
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


def has_gui_display() -> bool:
    if platform.system() in ("Windows", "Darwin"):
        return True
    return bool(os.environ.get("DISPLAY") or os.environ.get("WAYLAND_DISPLAY"))


def pick_free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return int(s.getsockname()[1])


class MinimalCDPClient:
    """Pure Python stdlib WebSocket client for local 127.0.0.1 Chrome DevTools Protocol."""

    def __init__(self, ws_url: str, timeout: float = 25.0):
        parsed_path = "/" + ws_url.split("/", 3)[-1]
        host_port = ws_url.split("/")[2]
        host, port_s = host_port.split(":")
        self.sock = socket.create_connection((host, int(port_s)), timeout=timeout)
        key = base64.b64encode(os.urandom(16)).decode("ascii")
        handshake = (
            f"GET {parsed_path} HTTP/1.1\r\n"
            f"Host: {host_port}\r\n"
            "Upgrade: websocket\r\n"
            "Connection: Upgrade\r\n"
            f"Sec-WebSocket-Key: {key}\r\n"
            "Sec-WebSocket-Version: 13\r\n\r\n"
        )
        self.sock.sendall(handshake.encode("ascii"))
        buf = b""
        while b"\r\n\r\n" not in buf:
            chunk = self.sock.recv(4096)
            if not chunk:
                raise RuntimeError("CDP WebSocket handshake closed unexpectedly")
            buf += chunk
        self._leftover = buf.split(b"\r\n\r\n", 1)[1]
        self._next_id = 1
        self.console_errors: list[str] = []
        self.net_errors: list[str] = []

    def _recv_exact(self, n: int) -> bytes:
        out = bytearray()
        if self._leftover:
            take = min(n, len(self._leftover))
            out.extend(self._leftover[:take])
            self._leftover = self._leftover[take:]
        while len(out) < n:
            chunk = self.sock.recv(min(65536, n - len(out)))
            if not chunk:
                raise EOFError("CDP WebSocket closed")
            out.extend(chunk)
        return bytes(out)

    def _read_frame(self) -> str | None:
        hdr = self._recv_exact(2)
        opcode = hdr[0] & 0x0F
        masked = (hdr[1] & 0x80) != 0
        length = hdr[1] & 0x7F
        if length == 126:
            length = struct.unpack(">H", self._recv_exact(2))[0]
        elif length == 127:
            length = struct.unpack(">Q", self._recv_exact(8))[0]
        mask_key = self._recv_exact(4) if masked else b""
        payload = bytearray(self._recv_exact(length))
        if masked:
            for i in range(length):
                payload[i] ^= mask_key[i & 3]
        if opcode == 0x8:  # close
            return None
        if opcode == 0x9:  # ping -> pong
            self._send_raw(0xA, bytes(payload))
            return ""
        return payload.decode("utf-8", errors="replace")

    def _send_raw(self, opcode: int, payload: bytes) -> None:
        mask = os.urandom(4)
        header = bytearray([0x80 | opcode])
        n = len(payload)
        if n < 126:
            header.append(0x80 | n)
        elif n < 65536:
            header.append(0x80 | 126)
            header.extend(struct.pack(">H", n))
        else:
            header.append(0x80 | 127)
            header.extend(struct.pack(">Q", n))
        header.extend(mask)
        masked = bytearray(payload)
        for i in range(n):
            masked[i] ^= mask[i & 3]
        self.sock.sendall(header + masked)

    def call(self, method: str, params: dict | None = None) -> dict:
        msg_id = self._next_id
        self._next_id += 1
        pkt = json.dumps({"id": msg_id, "method": method, "params": params or {}}).encode("utf-8")
        self._send_raw(0x1, pkt)
        while True:
            raw = self._read_frame()
            if raw is None:
                raise EOFError("CDP socket closed while waiting for response")
            if not raw:
                continue
            msg = json.loads(raw)
            self._handle_event(msg)
            if msg.get("id") == msg_id:
                if "error" in msg:
                    raise RuntimeError(f"CDP {method} error: {msg['error']}")
                return msg.get("result", {})

    def drain_events(self, duration_s: float) -> None:
        end_t = time.time() + duration_s
        self.sock.settimeout(max(0.15, duration_s))
        try:
            while time.time() < end_t:
                rem = end_t - time.time()
                if rem <= 0:
                    break
                self.sock.settimeout(rem)
                raw = self._read_frame()
                if not raw:
                    continue
                self._handle_event(json.loads(raw))
        except (socket.timeout, TimeoutError):
            pass
        finally:
            self.sock.settimeout(25.0)

    def _handle_event(self, msg: dict) -> None:
        m = msg.get("method", "")
        p = msg.get("params", {})
        if m == "Runtime.consoleAPICalled" and p.get("type") == "error":
            args_txt = " ".join(str(a.get("value") or a.get("description") or "") for a in p.get("args", [])).strip()
            if args_txt:
                self.console_errors.append(args_txt[:220])
        elif m == "Runtime.exceptionThrown":
            exc = p.get("exceptionDetails", {})
            txt = exc.get("text") or exc.get("exception", {}).get("description") or "Uncaught JS exception"
            self.console_errors.append(str(txt)[:220])
        elif m == "Log.entryAdded":
            entry = p.get("entry", {})
            if entry.get("level") == "error" and entry.get("source") != "network":
                self.console_errors.append(str(entry.get("text", ""))[:220])
        elif m == "Network.responseReceived":
            resp = p.get("response", {})
            st = int(resp.get("status") or 0)
            u = str(resp.get("url") or "")
            if st >= 400 and "__nonexistent" not in u and "favicon" not in u:
                self.net_errors.append(f"{st} {u[:140]}")

    def close(self) -> None:
        try:
            self.sock.close()
        except Exception:
            pass


def evaluate_findings(
    url: str,
    driver_label: str,
    metrics_by_vp: dict[str, dict],
    console_errors: list[str],
    net_errors: list[str],
    fonts_loaded: int,
) -> dict:
    fails: list[str] = []
    a11y_issues: list[str] = []
    anti_ai_visual: list[str] = []
    non_focusable_pointer_controls: list[str] = []

    for w, _, _, label in VIEWPORTS:
        res = metrics_by_vp.get(label)
        if not res:
            continue
        if res["overflowX"] > 1:
            fails.append(f"{w}px: horizontal overflow +{res['overflowX']}px")
        if label in ("mobile-375", "desktop-1440"):
            for item in res.get("nonFocusablePointers", []) or []:
                if item not in non_focusable_pointer_controls:
                    non_focusable_pointer_controls.append(item)
        if label == "mobile-375":
            if res["h1Bottom"] > 812:
                fails.append(f"375x812: H1 extends below first screen fold ({res['h1Bottom']}px)")
            if res["firstCtaBottom"] > 812:
                fails.append(f"375x812: primary CTA button below first screen fold ({res['firstCtaBottom']}px)")
            if res["smallInputs"] > 0:
                fails.append(f"375px: {res['smallInputs']} form controls have font-size < 16px (triggers iOS Safari auto-zoom)")
            if res["tinyText"] > 0:
                fails.append(f"375px: {res['tinyText']} visible text elements have font-size < 12px")
            if res["pageHeight"] > 18000:
                fails.append(f"375px: excessive mobile page height {res['pageHeight']}px (>18000px)")
            if res["brokenImgs"]:
                fails.append(f"Broken images (naturalWidth=0): {res['brokenImgs']}")
            if res.get("unlabeledInputs", 0) > 0:
                a11y_issues.append(f"{res['unlabeledInputs']} visible form control(s) missing associated <label> or aria-label")
            if res.get("unnamedLinks", 0) > 0:
                a11y_issues.append(f"{res['unnamedLinks']} icon/logo link(s) missing accessible name (aria-label or image alt)")
            if not res.get("hasMainLandmark", True):
                a11y_issues.append("missing <main> or role='main' landmark")
        if label == "desktop-1440":
            if res["mobileBars"] > 0:
                fails.append("1440px: mobile sticky bottom bar is still visible on desktop")
            if res["gradientHeadings"] > 0:
                anti_ai_visual.append(f"CSS gradient text headings (background-clip: text) x{res['gradientHeadings']}")
            if res["pillBadges"] > 12:
                anti_ai_visual.append(f"excessive rounded pill badges (border-radius: 9999px) x{res['pillBadges']}")
            if res["distortedImgs"]:
                anti_ai_visual.append(f"stretched image aspect ratios without object-fit: {res['distortedImgs']}")

    if non_focusable_pointer_controls:
        a11y_issues.append(
            f"{len(non_focusable_pointer_controls)} clickable cursor:pointer control(s) are not keyboard-focusable "
            f"(not <button>/<a href>/input and no tabindex): {', '.join(non_focusable_pointer_controls[:6])}"
        )

    return {
        "url": url,
        "driver": driver_label,
        "fonts_loaded": fonts_loaded,
        "console_errors": list(dict.fromkeys(console_errors))[:15],
        "network_errors": list(dict.fromkeys(net_errors))[:15],
        "a11y_issues": a11y_issues,
        "viewports": metrics_by_vp,
        "fails": fails,
        "anti_ai_visual": anti_ai_visual,
    }


def run_direct_chrome_cdp(url: str, chrome_bin: str, headless: bool) -> dict:
    port = pick_free_port()
    tmp_profile = tempfile.mkdtemp(prefix="prelaunch_chrome_")
    use_headless = headless or not has_gui_display()
    cmd = [
        chrome_bin,
        f"--remote-debugging-port={port}",
        f"--user-data-dir={tmp_profile}",
        "--no-first-run",
        "--no-default-browser-check",
        "--disable-popup-blocking",
        "--window-size=1280,900",
        "about:blank",
    ]
    if use_headless:
        cmd.insert(1, "--headless=new")

    proc = subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    cdp: MinimalCDPClient | None = None
    try:
        ws_url = ""
        deadline = time.time() + 12.0
        while time.time() < deadline:
            try:
                with urllib.request.urlopen(f"http://127.0.0.1:{port}/json/list", timeout=1.5) as r:
                    tabs = json.loads(r.read().decode("utf-8"))
                page_tabs = [t for t in tabs if t.get("type") == "page" and t.get("webSocketDebuggerUrl")]
                if page_tabs:
                    ws_url = page_tabs[0]["webSocketDebuggerUrl"]
                    break
            except Exception:
                time.sleep(0.25)
        if not ws_url:
            raise RuntimeError("Timed out waiting for Google Chrome CDP endpoint")

        cdp = MinimalCDPClient(ws_url)
        cdp.call("Page.enable")
        cdp.call("Runtime.enable")
        cdp.call("Network.enable")
        cdp.call("Log.enable")

        metrics_by_vp: dict[str, dict] = {}
        fonts_loaded = 0

        for idx, (w, h, is_mob, label) in enumerate(VIEWPORTS):
            cdp.call(
                "Emulation.setDeviceMetricsOverride",
                {"width": w, "height": h, "deviceScaleFactor": 2 if is_mob else 1, "mobile": is_mob},
            )
            if idx == 0:
                cdp.call("Page.navigate", {"url": url})
                # Wait for document.readyState === 'complete' + brief network/font settle
                nav_deadline = time.time() + 25.0
                while time.time() < nav_deadline:
                    cdp.drain_events(0.35)
                    st = cdp.call("Runtime.evaluate", {"expression": "document.readyState", "returnByValue": True})
                    if st.get("result", {}).get("value") == "complete":
                        break
                cdp.drain_events(0.9)
            else:
                cdp.drain_events(0.35)

            ev = cdp.call("Runtime.evaluate", {"expression": JS_VIEWPORT_EVAL, "returnByValue": True})
            res = ev.get("result", {}).get("value") or {}
            if res:
                metrics_by_vp[label] = res
                fonts_loaded = max(fonts_loaded, int(res.get("fonts") or 0))

        mode_str = "Google Chrome (headless CDP)" if use_headless else "Google Chrome (visible desktop window via CDP)"
        return evaluate_findings(url, mode_str, metrics_by_vp, cdp.console_errors, cdp.net_errors, fonts_loaded)
    finally:
        if cdp is not None:
            try:
                cdp.call("Browser.close")
            except Exception:
                pass
            cdp.close()
        try:
            proc.terminate()
            proc.wait(timeout=4)
        except Exception:
            try:
                proc.kill()
            except Exception:
                pass
        shutil.rmtree(tmp_profile, ignore_errors=True)


def run_playwright_fallback(url: str, headless: bool) -> dict:
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        sys.exit(2)

    use_headless = headless or not has_gui_display()
    console_errors: list[str] = []
    net_errors: list[str] = []
    metrics_by_vp: dict[str, dict] = {}
    fonts_loaded = 0

    with sync_playwright() as p:
        try:
            browser = p.chromium.launch(channel="chrome", headless=use_headless)
            drv = "Google Chrome (Playwright)"
        except Exception:
            browser = p.chromium.launch(headless=use_headless)
            drv = "Chromium (Playwright)"
        page = browser.new_context().new_page()
        page.on("console", lambda msg: console_errors.append(msg.text) if msg.type == "error" else None)
        page.on("pageerror", lambda err: console_errors.append(str(err)))
        page.on(
            "response",
            lambda resp: net_errors.append(f"{resp.status} {resp.url}")
            if resp.status >= 400 and "__nonexistent" not in resp.url and "favicon" not in resp.url
            else None,
        )

        for idx, (w, h, _, label) in enumerate(VIEWPORTS):
            page.set_viewport_size({"width": w, "height": h})
            if idx == 0:
                page.goto(url, wait_until="networkidle", timeout=35000)
            else:
                page.wait_for_timeout(300)
            res = page.evaluate(JS_VIEWPORT_EVAL)
            metrics_by_vp[label] = res
            fonts_loaded = max(fonts_loaded, int(res.get("fonts") or 0))

        browser.close()

    return evaluate_findings(url, drv, metrics_by_vp, console_errors, net_errors, fonts_loaded)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--url", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--headless", action="store_true", help="Run Chrome headless (default opens real visible Chrome)")
    args = ap.parse_args()

    chrome_bin = find_chrome_binary()
    if chrome_bin:
        data = run_direct_chrome_cdp(args.url, chrome_bin, args.headless)
    else:
        data = run_playwright_fallback(args.url, args.headless)

    pathlib.Path(args.out).write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
