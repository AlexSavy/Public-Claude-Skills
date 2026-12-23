"""
Zero-Dependency Real Google Chrome CDP Agent View Inspector:
- Drives installed Google Chrome / Chromium directly over local 127.0.0.1 WebSocket CDP (0 pip packages).
- Opens a real visible Chrome window on desktop OS by default (--headless supported for CI / Web Service mode).
- Measures:
  1. SSR vs Hydrated JS Parity (D1 word overlap >=80%, F9 nav link overlap >=80%, D2 JS-only price/table traps)
  2. Browser-Agent Accessibility Tree (A1 accessible names, A2 duplicate "Visit"x12 ambiguity, weak names,
     A3 fake div onclick controls, A4 ARIA dialog/tabindex/nested-control integrity, A6 form labels & autocomplete)
  3. Layout Stability & Multi-Viewport Geometry (A5 CLS observer, 375x812 & 1440x900 overflow, Console/Network errors)
  4. WebMCP Tool Discovery (O-9 / Peec page.webmcp: imperative navigator.modelContext hook + declarative form toolname/tooldescription)
  5. Human-Gate & Overlay Barriers (R12 / A9: CAPTCHA widgets, login walls, cookie/age modals & dismiss button names)
  6. Optional (--mode full) Read-Only Calculator Boundary Probe (A7: checks numeric inputs against 0 / -1 / empty for NaN/Infinity)
"""

from __future__ import annotations

import base64
import json
import os
import platform
import re
import shutil
import socket
import struct
import subprocess
import tempfile
import time
import urllib.request
from typing import Any


WEBMCP_PRELOAD_HOOK_JS = r"""
(() => {
  window.__ar_webmcp_tools = [];
  window.__ar_cls_score = 0;
  try {
    if (typeof PerformanceObserver !== 'undefined') {
      const po = new PerformanceObserver((list) => {
        for (const entry of list.getEntries()) {
          if (!entry.hadRecentInput && typeof entry.value === 'number') {
            window.__ar_cls_score += entry.value;
          }
        }
      });
      po.observe({ type: 'layout-shift', buffered: true });
    }
  } catch (e) {}

  try {
    const mc = navigator.modelContext;
    if (mc) {
      for (const fnName of ['registerTool', 'provideContext']) {
        if (typeof mc[fnName] === 'function') {
          const orig = mc[fnName].bind(mc);
          mc[fnName] = function(...args) {
            try { window.__ar_webmcp_tools.push({ method: fnName, payload: JSON.parse(JSON.stringify(args[0] || {})) }); } catch (e) {}
            return orig(...args);
          };
        }
      }
    }
  } catch (e) {}
})();
"""

AGENT_DOM_INSPECT_JS = r"""
(() => {
  const vw = window.innerWidth, vh = window.innerHeight;
  const overflowX = Math.max(0, document.documentElement.scrollWidth - vw);
  const bodyText = (document.body ? document.body.innerText : '') || '';
  const mainEl = document.querySelector('main, [role="main"], article');
  const mainText = (mainEl ? mainEl.innerText : bodyText) || '';

  const navLinks = [...document.querySelectorAll('nav a[href], header a[href]')].map(a => {
    const raw = (a.getAttribute('href') || '').trim();
    if (!raw || raw.startsWith('#') || raw.toLowerCase().startsWith('javascript:')) return '';
    try { const u = new URL(raw, location.href); u.hash = ''; return u.href; } catch (e) { return ''; }
  }).filter(Boolean);

  const allTablesCount = document.querySelectorAll('table').length;
  const priceMatches = (mainText.match(/(?:[$€£]|CA\$|NZ\$|AU\$|USD|EUR|GBP|CAD)\s?\d[\d,.]*/g) || []).slice(0, 30);

  function computeName(el) {
    const labelledBy = el.getAttribute('aria-labelledby');
    if (labelledBy) {
      const txt = labelledBy.split(/\s+/).map(id => document.getElementById(id)?.innerText || '').join(' ').trim();
      if (txt) return { name: txt, source: 'aria-labelledby', weak: false };
    }
    const ariaLabel = (el.getAttribute('aria-label') || '').trim();
    if (ariaLabel) return { name: ariaLabel, source: 'aria-label', weak: ariaLabel.length <= 1 && /^[^\w\u0400-\u04FF]$/.test(ariaLabel) };

    const tag = el.tagName.toLowerCase();
    if (['input', 'select', 'textarea'].includes(tag)) {
      if (el.id) {
        const lbl = document.querySelector('label[for="' + CSS.escape(el.id) + '"]');
        if (lbl && lbl.innerText.trim()) return { name: lbl.innerText.trim(), source: 'label[for]', weak: false };
      }
      const wrapLbl = el.closest('label');
      if (wrapLbl && wrapLbl.innerText.trim()) return { name: wrapLbl.innerText.trim(), source: 'label-wrap', weak: false };
      if (tag === 'input' && ['submit', 'button', 'reset'].includes((el.type || '').toLowerCase()) && el.value) {
        return { name: el.value.trim(), source: 'value', weak: false };
      }
    }

    const inner = (el.innerText || el.textContent || '').replace(/\s+/g, ' ').trim();
    if (inner) {
      const isSingleSym = inner.length <= 2 && /^[×✕✖☰⋮⋯→←↑↓+−-]+$/.test(inner);
      return { name: inner, source: 'text', weak: isSingleSym };
    }

    const imgAlt = el.querySelector('img[alt]')?.getAttribute('alt')?.trim() || '';
    if (imgAlt) return { name: imgAlt, source: 'img-alt', weak: false };
    const svgTitle = el.querySelector('svg title')?.textContent?.trim() || '';
    if (svgTitle) return { name: svgTitle, source: 'svg-title', weak: false };

    const titleAttr = (el.getAttribute('title') || '').trim();
    if (titleAttr) return { name: titleAttr, source: 'title', weak: true };
    const placeholder = (el.getAttribute('placeholder') || '').trim();
    if (placeholder) return { name: placeholder, source: 'placeholder', weak: true };

    return { name: '', source: 'none', weak: false };
  }

  const isVisible = (el) => {
    if (!el || el.closest('[hidden], [aria-hidden="true"]')) return false;
    const cs = getComputedStyle(el);
    if (cs.display === 'none' || cs.visibility === 'hidden' || parseFloat(cs.opacity) === 0) return false;
    const r = el.getBoundingClientRect();
    return r.width > 0 && r.height > 0;
  };

  const controls = [...document.querySelectorAll('a[href], button, input:not([type="hidden"]), select, textarea, [role="button"], [role="link"]')].filter(isVisible);
  let unnamedCount = 0;
  let weakNameCount = 0;
  let labelMismatchCount = 0;
  const unnamedSnippets = [];
  const linkTargetsByName = {};
  const buttonCountsByName = {};
  const outline = [];

  for (const el of controls) {
    const tag = el.tagName.toLowerCase();
    const role = el.getAttribute('role') || (tag === 'a' ? 'link' : tag === 'button' ? 'button' : tag);
    const info = computeName(el);
    if (!info.name) {
      unnamedCount++;
      if (unnamedSnippets.length < 8) unnamedSnippets.push(el.outerHTML.slice(0, 120));
    } else if (info.weak) {
      weakNameCount++;
    }

    // WCAG 2.5.3 visible text inside aria-label
    const visTxt = (el.innerText || '').replace(/\s+/g, ' ').trim().toLowerCase();
    const al = (el.getAttribute('aria-label') || '').replace(/\s+/g, ' ').trim().toLowerCase();
    if (visTxt && visTxt.length >= 3 && al && !al.includes(visTxt)) {
      labelMismatchCount++;
    }

    const descBy = el.getAttribute('aria-describedby') || '';
    if (info.name && !descBy) {
      const key = info.name.toLowerCase().slice(0, 60);
      if (role === 'link' && el.href) {
        const cleanHref = el.href.split('#')[0];
        if (!linkTargetsByName[key]) linkTargetsByName[key] = new Set();
        linkTargetsByName[key].add(cleanHref);
      } else if (role === 'button') {
        buttonCountsByName[key] = (buttonCountsByName[key] || 0) + 1;
      }
    }

    if (outline.length < 45) {
      outline.push({ role, name: (info.name || '').slice(0, 70) || null, weak: info.weak });
    }
  }

  const duplicateAmbiguousControls = [];
  for (const [nm, setUrls] of Object.entries(linkTargetsByName)) {
    if (setUrls.size >= 3) duplicateAmbiguousControls.push({ role: 'link', name: nm, distinctTargets: setUrls.size });
  }
  for (const [nm, cnt] of Object.entries(buttonCountsByName)) {
    if (cnt >= 4) duplicateAmbiguousControls.push({ role: 'button', name: nm, count: cnt });
  }

  // Fake div/span click targets
  const FOCUS_SEL = 'a[href], button, input, select, textarea, summary, label, [role="button"], [role="link"], [tabindex]:not([tabindex="-1"])';
  const fakeClickTargets = [];
  for (const el of document.querySelectorAll('div, span')) {
    if (fakeClickTargets.length >= 10) break;
    if (!isVisible(el)) continue;
    const hasOnclick = el.hasAttribute('onclick');
    const cs = getComputedStyle(el);
    if (!hasOnclick && cs.cursor !== 'pointer') continue;
    if (el.matches(FOCUS_SEL) || el.closest(FOCUS_SEL) || el.querySelector(FOCUS_SEL)) continue;
    if (el.parentElement && getComputedStyle(el.parentElement).cursor === 'pointer') continue;
    fakeClickTargets.push((el.tagName.toLowerCase() + (el.className ? '.' + String(el.className).trim().split(/\s+/)[0] : '')).slice(0, 60));
  }

  // A11y tree integrity checks (ignore controls inside closed display:none / visibility:hidden / inert containers)
  const isActuallyFocusable = (el) => {
    if (!el || el.disabled || el.tabIndex < 0 || el.closest('[hidden], [inert]')) return false;
    let cur = el;
    while (cur && cur.nodeType === 1) {
      const cs = getComputedStyle(cur);
      if (cs.display === 'none' || cs.visibility === 'hidden') return false;
      cur = cur.parentElement;
    }
    const r = el.getBoundingClientRect();
    return r.width > 0 && r.height > 0;
  };
  const positiveTabindex = [...document.querySelectorAll('[tabindex]:not([tabindex="0"]):not([tabindex="-1"])')].filter(isActuallyFocusable).length;
  const nestedInteractive = [...document.querySelectorAll('a button, button a, button button, a a[href]')].filter(isVisible).length;
  const focusableInsideAriaHidden = [...document.querySelectorAll('[aria-hidden="true"] a[href], [aria-hidden="true"] button, [aria-hidden="true"] input:not([type="hidden"]), [aria-hidden="true"] select, [aria-hidden="true"] textarea')]
    .filter(isActuallyFocusable).length;
  const asideDialogs = [...document.querySelectorAll('aside[role="dialog"]')].filter(isVisible).length;

  // Forms quality
  const fields = [...document.querySelectorAll('input:not([type="hidden"]):not([type="submit"]):not([type="button"]):not([type="reset"]), select, textarea')].filter(isVisible);
  let unlabelledFields = 0;
  let missingAutocomplete = 0;
  let smallMobileInputs = 0;
  for (const f of fields) {
    const info = computeName(f);
    if (!info.name || info.source === 'placeholder' || info.source === 'title') unlabelledFields++;
    const nm = ((f.name || '') + ' ' + (f.id || '') + ' ' + (f.type || '')).toLowerCase();
    if (/(email|tel|phone|name|postal|zip)/.test(nm) && !f.getAttribute('autocomplete')) missingAutocomplete++;
    if (vw <= 480 && !['checkbox', 'radio', 'range'].includes((f.type || '').toLowerCase())) {
      if (parseFloat(getComputedStyle(f).fontSize) < 16) smallMobileInputs++;
    }
  }

  // WebMCP declarative + imperative
  const declForms = [...document.querySelectorAll('form[toolname], form[tooldescription]')].map(f => ({
    toolname: f.getAttribute('toolname') || '',
    tooldescription: f.getAttribute('tooldescription') || '',
    complete: Boolean(f.getAttribute('toolname') && f.getAttribute('tooldescription')),
  }));
  const hasImperativeApi = Boolean(navigator.modelContext);
  const registeredTools = Array.isArray(window.__ar_webmcp_tools) ? window.__ar_webmcp_tools : [];

  // Barrier / Overlay check
  const captchaMarkers = [];
  if (document.querySelector('.cf-turnstile, iframe[src*="challenges.cloudflare.com"]')) captchaMarkers.push('Cloudflare Turnstile');
  if (document.querySelector('.g-recaptcha, iframe[src*="google.com/recaptcha"]')) captchaMarkers.push('reCAPTCHA');
  if (document.querySelector('.h-captcha, iframe[src*="hcaptcha.com"]')) captchaMarkers.push('hCaptcha');

  const blockingModals = [...document.querySelectorAll('[role="dialog"], [aria-modal="true"], [class*="cookie"], [class*="consent"], [class*="modal"], [class*="age-gate"]')]
    .filter(el => {
      if (!isVisible(el)) return false;
      const cs = getComputedStyle(el);
      if (cs.position !== 'fixed' && cs.position !== 'sticky') return false;
      const r = el.getBoundingClientRect();
      return (r.width * r.height) > (vw * vh * 0.22);
    }).map(el => {
      const btns = [...el.querySelectorAll('button, [role="button"], a[href]')].map(b => computeName(b).name).filter(Boolean);
      return { tag: el.tagName.toLowerCase(), id: el.id || '', hasNamedDismissButton: btns.length > 0, buttons: btns.slice(0, 4) };
    });

  return {
    vw, vh, overflowX,
    cls: Math.round((window.__ar_cls_score || 0) * 1000) / 1000,
    renderedWordCount: mainText.trim().split(/\s+/).filter(Boolean).length,
    renderedNavLinks: [...new Set(navLinks)],
    renderedTablesCount: allTablesCount,
    renderedPriceTokens: [...new Set(priceMatches)],
    controls: {
      total: controls.length,
      unnamed: unnamedCount,
      weakNames: weakNameCount,
      labelMismatches: labelMismatchCount,
      unnamedSnippets,
      duplicateAmbiguous: duplicateAmbiguousControls.slice(0, 10),
      fakeClickTargets,
      positiveTabindex,
      nestedInteractive,
      focusableInsideAriaHidden,
      asideDialogs,
    },
    forms: {
      visibleFields: fields.length,
      unlabelledFields,
      missingAutocomplete,
      smallMobileInputs,
    },
    webmcp: {
      navigatorModelContextPresent: hasImperativeApi,
      imperativeToolsRegistered: registeredTools,
      declarativeForms: declForms,
    },
    barriers: {
      captchaWidgets: captchaMarkers,
      largeFixedModals: blockingModals,
    },
    agentOutlineSample: outline,
  };
})()
"""

CALCULATOR_BOUNDARY_PROBE_JS = r"""
(() => {
  const numInputs = [...document.querySelectorAll('input[type="number"], input[inputmode="decimal"], input[inputmode="numeric"], input[type="range"]')]
    .filter(el => el.offsetParent !== null && !el.closest('form[action*="checkout"], form[action*="pay"]'));
  if (!numInputs.length) return { tested: 0, nanOrInfinityLeaks: [] };

  const leaks = [];
  for (const inp of numInputs.slice(0, 4)) {
    const orig = inp.value;
    for (const testVal of ['0', '-50', '']) {
      try {
        inp.value = testVal;
        inp.dispatchEvent(new Event('input', { bubbles: true }));
        inp.dispatchEvent(new Event('change', { bubbles: true }));
        const bodyTxt = document.body.innerText || '';
        if (/\bNaN\b|\bInfinity\b|\bundefined\b/.test(bodyTxt)) {
          leaks.push({ input: inp.name || inp.id || inp.type, value: testVal });
        }
      } catch (e) {}
    }
    inp.value = orig;
    inp.dispatchEvent(new Event('input', { bubbles: true }));
    inp.dispatchEvent(new Event('change', { bubbles: true }));
  }
  return { tested: Math.min(4, numInputs.length), nanOrInfinityLeaks: leaks };
})()
"""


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


def _pick_free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return int(s.getsockname()[1])


class _CDPWebSocket:
    """Minimal stdlib RFC 6455 WebSocket client for local Chrome DevTools Protocol."""

    def __init__(self, ws_url: str, timeout: float = 25.0):
        parsed_path = "/" + ws_url.split("/", 3)[-1]
        host_port = ws_url.split("/")[2]
        host, port_s = host_port.split(":")
        self.sock = socket.create_connection((host, int(port_s)), timeout=timeout)
        key = base64.b64encode(os.urandom(16)).decode("ascii")
        req = (
            f"GET {parsed_path} HTTP/1.1\r\n"
            f"Host: {host_port}\r\n"
            "Upgrade: websocket\r\n"
            "Connection: Upgrade\r\n"
            f"Sec-WebSocket-Key: {key}\r\n"
            "Sec-WebSocket-Version: 13\r\n\r\n"
        )
        self.sock.sendall(req.encode("ascii"))
        buf = b""
        while b"\r\n\r\n" not in buf:
            chunk = self.sock.recv(4096)
            if not chunk:
                raise RuntimeError("CDP WebSocket handshake closed")
            buf += chunk
        self._leftover = buf.split(b"\r\n\r\n", 1)[1]
        self._next_id = 1
        self.console_errors: list[str] = []
        self.network_errors: list[str] = []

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
        if opcode == 0x8:
            return None
        if opcode == 0x9:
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
        self._send_raw(0x1, json.dumps({"id": msg_id, "method": method, "params": params or {}}).encode("utf-8"))
        while True:
            raw = self._read_frame()
            if raw is None:
                raise EOFError("CDP socket closed")
            if not raw:
                continue
            msg = json.loads(raw)
            self._on_event(msg)
            if msg.get("id") == msg_id:
                if "error" in msg:
                    raise RuntimeError(f"CDP {method}: {msg['error']}")
                return msg.get("result", {})

    def drain(self, duration_s: float) -> None:
        end_t = time.time() + duration_s
        try:
            while time.time() < end_t:
                rem = end_t - time.time()
                if rem <= 0:
                    break
                self.sock.settimeout(rem)
                raw = self._read_frame()
                if raw:
                    self._on_event(json.loads(raw))
        except (socket.timeout, TimeoutError):
            pass
        finally:
            self.sock.settimeout(25.0)

    def _on_event(self, msg: dict) -> None:
        m = msg.get("method", "")
        p = msg.get("params", {})
        if m == "Runtime.exceptionThrown":
            exc = p.get("exceptionDetails", {})
            txt = exc.get("text") or exc.get("exception", {}).get("description") or "Uncaught JS exception"
            self.console_errors.append(str(txt)[:200])
        elif m == "Runtime.consoleAPICalled" and p.get("type") == "error":
            txt = " ".join(str(a.get("value") or a.get("description") or "") for a in p.get("args", [])).strip()
            if txt:
                self.console_errors.append(txt[:200])
        elif m == "Network.responseReceived":
            resp = p.get("response", {})
            st = int(resp.get("status") or 0)
            u = str(resp.get("url") or "")
            if st >= 400 and "favicon" not in u:
                self.network_errors.append(f"{st} {u[:140]}")

    def close(self) -> None:
        try:
            self.sock.close()
        except Exception:
            pass


def _extract_raw_nav_and_prices(raw_html: str, base_url: str) -> tuple[int, set[str], int, set[str]]:
    import urllib.parse
    # Words in raw HTML outside scripts/styles
    stripped = re.sub(r"<(script|style|svg|noscript)\b[^>]*>.*?</\1>", " ", raw_html, flags=re.I | re.S)
    text_only = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", stripped)).strip()
    raw_words = len(text_only.split()) if text_only else 0

    # Raw <nav> / <header> links (supports both quoted and hugo --minify unquoted href=/path)
    nav_blocks = re.findall(r"<nav\b[^>]*>(.*?)</nav>", raw_html, flags=re.I | re.S) + re.findall(r"<header\b[^>]*>(.*?)</header>", raw_html, flags=re.I | re.S)
    nav_html = " ".join(nav_blocks) if nav_blocks else raw_html[:25000]
    raw_hrefs = set()
    for m in re.finditer(r'<a\b[^>]*?\bhref\s*=\s*(?:"([^"]*)"|\'([^\']*)\'|([^\s>"\']+))', nav_html, flags=re.I):
        hs = (m.group(1) or m.group(2) or m.group(3) or "").strip()
        if not hs or hs.startswith("#") or hs.lower().startswith("javascript:"):
            continue
        raw_hrefs.add(urllib.parse.urljoin(base_url, hs).split("#", 1)[0])

    raw_tables = len(re.findall(r"<table\b", stripped, flags=re.I))
    raw_prices = set(re.findall(r"(?:[$€£]|CA\$|NZ\$|AU\$|USD|EUR|GBP|CAD)\s?\d[\d,.]*", stripped))
    return raw_words, raw_hrefs, raw_tables, raw_prices


def run_cdp_agent_inspection(
    pages_with_raw_html: list[tuple[str, str]],
    *,
    headless: bool = False,
    run_calculator_probe: bool = False,
) -> dict[str, Any]:
    """Launch Chrome over pure-stdlib CDP and inspect up to 3 representative pages at 1440x900 & 375x812."""
    chrome_bin = find_chrome_binary()
    if not chrome_bin:
        return {"available": False, "reason": "Google Chrome / Chromium executable not found on this machine."}

    port = _pick_free_port()
    tmp_profile = tempfile.mkdtemp(prefix="agent_readiness_cdp_")
    use_headless = headless or not has_gui_display()

    cmd = [
        chrome_bin,
        f"--remote-debugging-port={port}",
        f"--user-data-dir={tmp_profile}",
        "--no-first-run",
        "--no-default-browser-check",
        "--disable-popup-blocking",
        "--disable-extensions",
        "--disable-sync",
        "--window-size=1440,900",
        "about:blank",
    ]
    if use_headless:
        cmd.insert(1, "--headless=new")

    proc = subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    cdp: _CDPWebSocket | None = None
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
            return {"available": False, "reason": "Timed out connecting to Chrome CDP port."}

        cdp = _CDPWebSocket(ws_url)
        cdp.call("Page.enable")
        cdp.call("Runtime.enable")
        cdp.call("Network.enable")
        cdp.call("Page.addScriptToEvaluateOnNewDocument", {"source": WEBMCP_PRELOAD_HOOK_JS})

        inspected_pages: list[dict[str, Any]] = []

        for idx, (url, raw_html) in enumerate(pages_with_raw_html[:3]):
            cdp.console_errors.clear()
            cdp.network_errors.clear()

            # Desktop 1440x900 pass + 2.0s settle for WebMCP & hydration
            cdp.call("Emulation.setDeviceMetricsOverride", {"width": 1440, "height": 900, "deviceScaleFactor": 1, "mobile": False})
            cdp.call("Page.navigate", {"url": url})
            cdp.drain(2.4)

            eval_desk = cdp.call("Runtime.evaluate", {"expression": AGENT_DOM_INSPECT_JS, "returnByValue": True})
            desk_data = eval_desk.get("result", {}).get("value") or {}

            calc_probe = {"tested": 0, "nanOrInfinityLeaks": []}
            if run_calculator_probe:
                cp_res = cdp.call("Runtime.evaluate", {"expression": CALCULATOR_BOUNDARY_PROBE_JS, "returnByValue": True})
                calc_probe = cp_res.get("result", {}).get("value") or calc_probe

            # Mobile 375x812 check on homepage (idx == 0)
            mob_data = {}
            if idx == 0:
                cdp.call("Emulation.setDeviceMetricsOverride", {"width": 375, "height": 812, "deviceScaleFactor": 2, "mobile": True})
                cdp.drain(0.6)
                eval_mob = cdp.call("Runtime.evaluate", {"expression": AGENT_DOM_INSPECT_JS, "returnByValue": True})
                mob_data = eval_mob.get("result", {}).get("value") or {}

            # Compute SSR vs Hydrated JS overlap (Peec 80% threshold + D2 fact/table trap)
            raw_words, raw_nav, raw_tables, raw_prices = _extract_raw_nav_and_prices(raw_html, url)
            rend_words = max(1, int(desk_data.get("renderedWordCount") or 0))
            word_ratio = round(min(1.2, raw_words / rend_words), 3) if rend_words > 0 else 1.0

            rend_nav = set(desk_data.get("renderedNavLinks") or [])
            nav_overlap = round(len(raw_nav & rend_nav) / len(rend_nav), 3) if rend_nav else 1.0

            rend_tables = int(desk_data.get("renderedTablesCount") or 0)
            rend_prices = set(desk_data.get("renderedPriceTokens") or [])
            js_only_prices = sorted(rend_prices - raw_prices)
            js_only_tables = max(0, rend_tables - raw_tables)

            inspected_pages.append({
                "url": url,
                "ssr_vs_js": {
                    "raw_words": raw_words,
                    "rendered_words": rend_words,
                    "ssr_word_ratio": word_ratio,
                    "passes_80pct_words": word_ratio >= 0.80,
                    "rendered_nav_links": len(rend_nav),
                    "nav_ssr_overlap_ratio": nav_overlap,
                    "passes_80pct_nav": nav_overlap >= 0.80,
                    "js_only_tables_injected": js_only_tables,
                    "js_only_price_tokens_injected": js_only_prices[:10],
                    "key_facts_hidden_in_js": (js_only_tables > 0) or (len(js_only_prices) >= 3 and len(raw_prices) == 0),
                },
                "desktop_1440": desk_data,
                "mobile_375": mob_data,
                "calculator_boundary_probe": calc_probe,
                "console_errors": list(dict.fromkeys(cdp.console_errors))[:10],
                "network_errors": list(dict.fromkeys(cdp.network_errors))[:10],
            })

        return {
            "available": True,
            "mode": "headless" if use_headless else "visible_desktop_chrome",
            "chrome_binary": chrome_bin,
            "pages": inspected_pages,
        }
    except Exception as exc:
        return {"available": False, "reason": f"CDP inspection error: {exc}"}
    finally:
        if cdp is not None:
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
