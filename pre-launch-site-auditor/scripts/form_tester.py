#!/usr/bin/env python3
"""Universal Live Form Discovery, Deduplication, Coded Test Ledger & Verdict Finalizer (`Phase 2.5`).

Pure Python 3.10+ standard library only (zero `pip` or `npm` dependencies). Cross-platform across
Windows, macOS, and Linux for Claude Code and Antigravity.

Commands:
  1. `discover --audit-json <file> --out forms.json [--headless]`
     Opens every crawled URL in Google Chrome via `MinimalCDPClient` (`viewport_probe.py`),
     discovers `<form>` tags, form-like JS blocks without `<form>`, popup/modal/tab forms,
     multi-step forms, and embedded form iframes (HubSpot, Typeform, Tally, Google Forms, Calendly),
     separates honeypot traps, deduplicates shared header/footer forms across pages, classifies each
     form (`TEST`, `CHECK MANUALLY`, `NOT APPLICABLE`), and assigns unique `PLSA-<MMDD>-<HHMM>-Fxx`
     codes. Sends ZERO network submissions during `discover`.

  2. `record --forms forms.json --id F01 --submit success --delivery inbox ...`
     Records real browser submission responses (catching fake UI "Thank you" messages with no network
     request and HTTP 200 payloads carrying `mail_failed` / `validation_failed` / `spam`) and records
     the site owner's confirmation for every form (`inbox`, `spam`, `crm`, `not_received`, `awaiting`,
     or `--all-no-permission`).

  3. `finalize --forms forms.json --audit-dir <dir>`
     Updates `audit_data_*.json`, recalculates `counts` and `Release Verdict` (`GO / CONDITIONAL GO / NO-GO`),
     and writes the `Live Form Delivery Verification (Phase 2.5)` table + updated findings into both
     `AUDIT_REPORT_*.md` and `FIX_SPEC_*.md`.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.parse
import urllib.request
from html.parser import HTMLParser

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8")

SCRIPT_DIR = pathlib.Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from audit_site import compute_counts_and_verdict, http_fetch, render_markdown_deliverables  # noqa: E402
from viewport_probe import MinimalCDPClient, find_chrome_binary, has_gui_display, pick_free_port  # noqa: E402


FORM_FINDING_TITLES = {
    "Live form delivery not confirmed yet",
    "Live form delivery confirmed by the owner",
    "Form submission or live delivery failure (Phase 2.5)",
    "Form delivery quality issue: Spam placement, missing fields, Reply-To, or autoreply (Phase 2.5)",
    "Authentication, checkout, or payment forms listed for manual owner verification",
    "Site search / filter controls excluded from lead-delivery test",
}

BODY_ERROR_TOKENS = {
    "mail_failed",
    "validation_failed",
    "spam",
    "aborted",
    "acceptance_missing",
    "error",
    "failed",
    "false",
}


JS_DISCOVER_FORMS = r"""(async () => {
  const EMBED_RE = /(?:hsforms\.net|hubspot\.com|typeform\.com|tally\.so|docs\.google\.com\/forms|forms\.gle|calendly\.com|jotform\.com|airtable\.com\/embed|paperform\.co|fillout\.com)/i;
  const HONEYPOT_RE = /(?:honeypot|_gotcha|^hp[_-]|[_-]hp$|wpcf7_ak_hp|wpforms\[hp\]|gform_validation_container|b_[0-9a-f]{15,}|website_url_hp|confirm_email_hp)/i;

  // Safely trigger closed modal/popup/tab openers in-page while blocking ALL navigation and network mutations (POST/PUT/submit)
  const origOpen = window.open;
  const origFetch = window.fetch;
  const origXhrOpen = XMLHttpRequest.prototype.open;
  const origXhrSend = XMLHttpRequest.prototype.send;
  const origBeacon = navigator.sendBeacon ? navigator.sendBeacon.bind(navigator) : null;
  const origSubmit = HTMLFormElement.prototype.submit;
  const origReqSubmit = HTMLFormElement.prototype.requestSubmit;

  window.open = () => null;
  window.fetch = function(input, init) {
    const method = ((init && init.method) || (input && input.method) || 'GET').toUpperCase();
    if (method !== 'GET' && method !== 'HEAD') {
      return Promise.resolve(new Response('{}', {status: 204}));
    }
    return origFetch.apply(this, arguments);
  };
  XMLHttpRequest.prototype.open = function(method) {
    this.__plsaBlocked = String(method || 'GET').toUpperCase() !== 'GET';
    return origXhrOpen.apply(this, arguments);
  };
  XMLHttpRequest.prototype.send = function() {
    if (this.__plsaBlocked) return;
    return origXhrSend.apply(this, arguments);
  };
  if (origBeacon) navigator.sendBeacon = () => false;
  HTMLFormElement.prototype.submit = function() {};
  if (origReqSubmit) HTMLFormElement.prototype.requestSubmit = function() {};

  const submitBlocker = (ev) => { ev.preventDefault(); ev.stopImmediatePropagation(); };
  const clickHandler = (ev) => {
    const a = ev.target && ev.target.closest ? ev.target.closest('a[href]') : null;
    if (a) {
      const hr = (a.getAttribute('href') || '').trim();
      if (hr && !hr.startsWith('#')) ev.preventDefault();
    }
  };
  document.addEventListener('submit', submitBlocker, true);
  document.addEventListener('click', clickHandler, true);
  try {
    const triggers = [...document.querySelectorAll(
      '[data-modal], [data-popup], [data-open-modal], [data-bs-toggle="modal"], [data-toggle="modal"], [aria-haspopup="dialog"], [role="tab"]'
    )].filter(btn => !btn.closest('form')).slice(0, 8);
    for (const tr of triggers) {
      try { tr.click(); } catch (_) {}
    }
    if (triggers.length) {
      await new Promise(r => setTimeout(r, 220));
    }
  } finally {
    document.removeEventListener('submit', submitBlocker, true);
    document.removeEventListener('click', clickHandler, true);
    window.open = origOpen;
    window.fetch = origFetch;
    XMLHttpRequest.prototype.open = origXhrOpen;
    XMLHttpRequest.prototype.send = origXhrSend;
    if (origBeacon) navigator.sendBeacon = origBeacon;
    HTMLFormElement.prototype.submit = origSubmit;
    if (origReqSubmit) HTMLFormElement.prototype.requestSubmit = origReqSubmit;
  }

  function isHoneypotControl(ctrl, root) {
    const nm = (ctrl.getAttribute('name') || '').trim();
    const id = (ctrl.getAttribute('id') || '').trim();
    const cls = (typeof ctrl.className === 'string' ? ctrl.className : '') || '';
    const combined = `${nm} ${id} ${cls}`;
    if (HONEYPOT_RE.test(combined)) return true;
    if (ctrl.getAttribute('aria-hidden') === 'true') return true;
    if (ctrl.getAttribute('tabindex') === '-1' && (ctrl.getAttribute('autocomplete') === 'off' || !ctrl.labels || ctrl.labels.length === 0)) {
      // Check if also visually hidden or offscreen inside root
      const csSelf = getComputedStyle(ctrl);
      if (csSelf.display === 'none' || csSelf.visibility === 'hidden' || csSelf.opacity === '0') return true;
    }
    let cur = ctrl;
    while (cur && cur !== root && cur !== document.body) {
      const cs = getComputedStyle(cur);
      if (cs.display === 'none' || cs.visibility === 'hidden' || parseFloat(cs.opacity) === 0) {
        // Ignore hidden step panels in multi-step forms so real step-2 fields are not mislabeled as honeypots
        const stepAttr = ((cur.className || '') + ' ' + (cur.id || '') + ' ' + (cur.getAttribute('data-step') || '')).toLowerCase();
        if (!/(?:step|wizard|slide|tab-pane|tabpanel)/.test(stepAttr)) {
          return true;
        }
      }
      if ((cs.position === 'absolute' || cs.position === 'fixed')) {
        const left = parseFloat(cs.left);
        const top = parseFloat(cs.top);
        if ((!Number.isNaN(left) && left < -800) || (!Number.isNaN(top) && top < -800)) return true;
      }
      if (parseFloat(cs.maxHeight) === 0 || (parseFloat(cs.height) <= 1 && cs.overflow === 'hidden')) {
        return true;
      }
      cur = cur.parentElement;
    }
    return false;
  }

  function detectCaptcha(root) {
    if (root.querySelector(
      '.g-recaptcha, .cf-turnstile, .h-captcha, altcha-widget, .frc-captcha, [data-sitekey], ' +
      'iframe[src*="recaptcha"], iframe[src*="challenges.cloudflare.com"], iframe[src*="hcaptcha.com"]'
    )) return true;
    const capInputs = [...root.querySelectorAll('input:not([type="hidden"])')];
    return capInputs.some(i => /captcha/i.test(`${i.name || ''} ${i.id || ''} ${i.placeholder || ''}`));
  }

  function detectBuilderPrefix(root) {
    const wpcf7 = root.querySelector('input[name="_wpcf7"]');
    if (wpcf7 && wpcf7.value) return `cf7:${wpcf7.value}`;
    if (root.getAttribute('data-wpcf7-id')) return `cf7:${root.getAttribute('data-wpcf7-id')}`;
    const wpf = root.getAttribute('data-formid') || (root.querySelector('input[name="_wpforms[id]"]') || {}).value;
    if (wpf) return `wpforms:${wpf}`;
    const idAttr = (root.getAttribute('id') || '').trim();
    if (/^gform_\d+$/.test(idAttr)) return `gform:${idAttr.split('_')[1]}`;
    const elemId = (root.querySelector('input[name="form_id"]') || {}).value;
    if (elemId && root.classList && root.classList.contains('elementor-form')) return `elementor:${elemId}`;
    const hsId = root.getAttribute('data-form-id');
    if (hsId) return `hubspot:${hsId}`;
    const wfName = root.getAttribute('data-name');
    if (wfName) return `webflow:${wfName}`;
    return '';
  }

  function normalizeRawAction(rawAct) {
    const trimmed = (rawAct || '').trim();
    if (!trimmed || trimmed === '#' || trimmed.toLowerCase().startsWith('javascript:')) return '';
    try {
      const u = new URL(trimmed, location.origin);
      if (u.origin === location.origin) return u.pathname + (u.search || '');
      return `${u.origin}${u.pathname}`;
    } catch (_) {
      return trimmed;
    }
  }

  function inspectContainer(root, isFormTag) {
    const controls = [...root.querySelectorAll('input, textarea, select')];
    const fillable = [];
    const requiredFields = [];
    const honeypots = [];
    let hasPassword = 0;
    let hasEmail = false;
    let hasTel = false;
    let hasTextarea = false;
    let hasSearchInput = false;
    let hasCardField = false;

    for (const c of controls) {
      const tag = c.tagName.toLowerCase();
      const type = (c.getAttribute('type') || (tag === 'textarea' ? 'textarea' : tag)).toLowerCase();
      if (['hidden', 'submit', 'button', 'image', 'reset'].includes(type)) continue;

      const key = (c.getAttribute('name') || c.getAttribute('id') || c.getAttribute('placeholder') || type).trim();
      if (isHoneypotControl(c, root)) {
        honeypots.push(key || type);
        continue;
      }

      if (type === 'password') hasPassword++;
      if (type === 'email' || /mail/i.test(key)) hasEmail = true;
      if (type === 'tel' || /phone|tel|mobile|whatsapp/i.test(key)) hasTel = true;
      if (tag === 'textarea' || /message|comment|inquiry|details|notes/i.test(key)) hasTextarea = true;
      if (type === 'search' || /^(?:s|q|query|search|keyword|keywords)$/i.test(key)) hasSearchInput = true;
      if (/(?:card[_-]?number|cc[_-]?num|cvv|cvc|expir|iban)/i.test(`${key} ${c.getAttribute('autocomplete') || ''}`)) hasCardField = true;

      fillable.push({
        key,
        tag,
        type,
        required: c.required || c.getAttribute('aria-required') === 'true',
      });
      if (c.required || c.getAttribute('aria-required') === 'true') {
        requiredFields.push(key);
      }
    }

    if (fillable.length === 0) return null;

    const inPopup = Boolean(root.closest('dialog, [role="dialog"], [aria-modal="true"], .modal, .popup, [class*="modal"], [class*="popup"]'));
    const multiStep = root.querySelectorAll('[data-step], .step, .form-step, .wizard-step').length >= 2;
    const captcha = detectCaptcha(root);
    const hasPaymentIframe = Boolean(root.querySelector('iframe[src*="stripe.com"], iframe[src*="paypal.com"], iframe[src*="braintree"], iframe[src*="adyen"]'));

    const btnTexts = [...root.querySelectorAll('button, input[type="submit"], input[type="button"], [role="button"]')]
      .map(b => (b.innerText || b.value || b.getAttribute('aria-label') || '').trim())
      .filter(Boolean)
      .join(' ');
    const headingNear = (() => {
      const h = root.querySelector('h1, h2, h3, h4, legend') ||
                (root.closest('section, dialog, [role="dialog"], div') || root).querySelector('h1, h2, h3, h4');
      return h ? (h.innerText || '').trim().slice(0, 80) : '';
    })();
    const rawAction = isFormTag ? (root.getAttribute('action') || '') : (root.getAttribute('data-action') || '');
    const normAction = normalizeRawAction(rawAction);
    const roleAttr = (root.getAttribute('role') || '').toLowerCase();
    const idCls = `${root.id || ''} ${typeof root.className === 'string' ? root.className : ''} ${normAction} ${btnTexts} ${headingNear}`.toLowerCase();

    let kind = 'contact';
    let action = 'TEST';
    let manualReason = '';

    // 1. Site search & filters -> NOT APPLICABLE
    const onlySelectsOrChecks = fillable.every(f => f.tag === 'select' || f.type === 'checkbox' || f.type === 'radio');
    if (
      roleAttr === 'search' ||
      /(?:^|\W)(?:searchform|search-form|site-search)(?:\W|$)/.test(idCls) ||
      (hasSearchInput && !hasEmail && !hasTel && !hasTextarea && fillable.length <= 2)
    ) {
      kind = 'search';
      action = 'NOT APPLICABLE';
    } else if (
      (!hasEmail && !hasTel && !hasTextarea && !hasPassword && onlySelectsOrChecks && /filter|sort|facet/i.test(idCls))
    ) {
      kind = 'filter';
      action = 'NOT APPLICABLE';
    }
    // 2. Payment / Checkout / Auth / Unsubscribe / Account Deletion -> CHECK MANUALLY (never submit!)
    else if (hasCardField || hasPaymentIframe || /(?:checkout|payment|billing|pay\s+now|place\s+order|donate|cart\/add|add-to-cart)/i.test(idCls)) {
      kind = 'payment_checkout';
      action = 'CHECK MANUALLY';
      manualReason = 'Payment / checkout form — never submitted automatically';
    } else if (/(?:delete[_-\s]?account|close[_-\s]?account|erase[_-\s]?account)/i.test(idCls)) {
      kind = 'account_deletion';
      action = 'CHECK MANUALLY';
      manualReason = 'Account-deletion form — never submitted automatically';
    } else if (/(?:unsubscribe|opt[_-\s]?out|manage[_-\s]?preferences)/i.test(idCls)) {
      kind = 'unsubscribe';
      action = 'CHECK MANUALLY';
      manualReason = 'Unsubscribe form — never submitted automatically';
    } else if (/(?:forgot[_-\s]?password|reset[_-\s]?password|lostpassword|recover[_-\s]?password)/i.test(idCls) && !hasTextarea) {
      kind = 'password_reset';
      action = 'CHECK MANUALLY';
      manualReason = 'Password-reset form — never submitted automatically';
    } else if (hasPassword >= 2 || (hasPassword >= 1 && /(?:register|sign\s*up|create\s+account)/i.test(idCls))) {
      kind = 'registration';
      action = 'CHECK MANUALLY';
      manualReason = 'Account registration form — never submitted automatically';
    } else if (hasPassword === 1 || /(?:wp-login|sign\s*in|log\s*in|member\s+login)/i.test(idCls)) {
      kind = 'login';
      action = 'CHECK MANUALLY';
      manualReason = 'Login form — never submitted automatically';
    }
    // 3. Lead / Inquiry / Subscription / Comment forms
    else {
      if (/(?:newsletter|subscribe|mailing\s+list|digest|updates)/i.test(idCls) || (hasEmail && fillable.length === 1 && !hasTextarea)) {
        kind = 'newsletter';
      } else if (/(?:quote|estimate|pricing|proposal)/i.test(idCls)) {
        kind = 'quote';
      } else if (/(?:demo|book\s+a\s+call|schedule)/i.test(idCls)) {
        kind = 'demo';
      } else if (/(?:callback|call\s+me)/i.test(idCls) || (hasTel && !hasEmail && !hasTextarea)) {
        kind = 'callback';
      } else if (/(?:ebook|whitepaper|download|lead\s*magnet|checklist|guide)/i.test(idCls)) {
        kind = 'lead_magnet';
      } else if (/(?:comment|leave\s+a\s+reply)/i.test(idCls)) {
        kind = 'comment';
      } else {
        kind = 'contact';
      }

      if (captcha) {
        action = 'CHECK MANUALLY';
        manualReason = 'CAPTCHA / bot challenge detected — never bypass; provide code for manual owner submission';
      } else {
        action = 'TEST';
      }
    }

    // Choose best field for unique PLSA code: message -> name -> company -> subject -> null
    const pickCodeField = () => {
      const textFields = fillable.filter(f => f.tag === 'textarea' || ['text', 'textarea'].includes(f.type));
      const byRx = (rx) => textFields.find(f => rx.test(f.key));
      const fMsg = fillable.find(f => f.tag === 'textarea') || byRx(/message|comment|inquiry|notes|details|body/i);
      if (fMsg) return fMsg.key;
      const fName = byRx(/name|full[_-]?name|first[_-]?name|author/i);
      if (fName) return fName.key;
      const fComp = byRx(/company|org|business/i);
      if (fComp) return fComp.key;
      const fSubj = byRx(/subject|topic|title/i);
      if (fSubj) return fSubj.key;
      return textFields.length ? textFields[0].key : null;
    };

    const builder = detectBuilderPrefix(root);
    const cleanId = (root.id || '').trim() && !/\d{5,}/.test(root.id) ? `#${root.id.trim()}` : '';
    const prefix = builder || normAction || cleanId || (isFormTag ? 'form' : 'js-form-block');
    const sortedFieldNames = [...new Set(fillable.map(f => f.key.toLowerCase()))].sort();
    const signature = `${prefix}|${sortedFieldNames.join(',')}`;

    return {
      signature,
      kind,
      action,
      manual_reason: manualReason,
      in_popup: inPopup,
      multi_step: multiStep,
      is_form_tag: isFormTag,
      label: headingNear || btnTexts.slice(0, 50) || kind,
      required_fields: requiredFields,
      fillable_fields: fillable.map(f => f.key),
      honeypot_fields: honeypots,
      code_field: pickCodeField(),
      captcha,
    };
  }

  const found = [];
  for (const f of document.querySelectorAll('form')) {
    const item = inspectContainer(f, true);
    if (item) found.push(item);
  }

  // Form-like JS blocks without a <form> ancestor
  const orphanInputs = [...document.querySelectorAll('input:not([type="hidden"]), textarea')].filter(i => !i.closest('form'));
  const visitedBlocks = new Set();
  for (const inp of orphanInputs) {
    let anc = inp.parentElement;
    let chosen = null;
    for (let depth = 0; anc && anc !== document.body && depth < 5; depth++, anc = anc.parentElement) {
      if (anc.querySelector('button, input[type="button"], input[type="submit"], [role="button"]')) {
        chosen = anc;
        break;
      }
    }
    if (chosen && !visitedBlocks.has(chosen)) {
      visitedBlocks.add(chosen);
      const item = inspectContainer(chosen, false);
      if (item) found.push(item);
    }
  }

  // Embedded third-party form iframes (HubSpot, Typeform, Tally, Google Forms, Calendly, Jotform)
  for (const ifr of document.querySelectorAll('iframe[src]')) {
    const src = (ifr.getAttribute('src') || '').trim();
    if (!EMBED_RE.test(src)) continue;
    let cleanSrc = src;
    try {
      const u = new URL(src, location.origin);
      cleanSrc = `${u.hostname}${u.pathname}`;
    } catch (_) {}
    const kind = /calendly/i.test(src) ? 'demo' : 'embedded_form';
    found.push({
      signature: `iframe:${cleanSrc}`,
      kind,
      action: 'TEST',
      manual_reason: '',
      in_popup: Boolean(ifr.closest('dialog, [role="dialog"], .modal, .popup')),
      multi_step: false,
      is_form_tag: false,
      label: ifr.getAttribute('title') || `Embedded ${cleanSrc}`,
      required_fields: [],
      fillable_fields: ['iframe_embedded_fields'],
      honeypot_fields: [],
      code_field: 'message_or_name',
      captcha: false,
    });
  }

  return found;
})()"""


class StaticFormFallbackParser(HTMLParser):
    """Fallback HTML parser used only when no Chrome binary is available on a headless box."""

    def __init__(self) -> None:
        super().__init__()
        self._in_form = False
        self._cur: dict | None = None
        self.forms: list[dict] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        ad = {k.lower(): (v or "") for k, v in attrs}
        t = tag.lower()
        if t == "form":
            self._in_form = True
            self._cur = {
                "action_attr": ad.get("action", ""),
                "id": ad.get("id", ""),
                "class": ad.get("class", ""),
                "role": ad.get("role", ""),
                "fields": [],
                "required": [],
                "honeypots": [],
                "captcha": False,
                "passwords": 0,
            }
        elif self._in_form and self._cur is not None:
            cls_id = f"{ad.get('name', '')} {ad.get('id', '')} {ad.get('class', '')}"
            if any(k in cls_id.lower() for k in ("g-recaptcha", "cf-turnstile", "h-captcha", "captcha")):
                self._cur["captcha"] = True
            if t in ("input", "textarea", "select"):
                tp = ad.get("type", "textarea" if t == "textarea" else t).lower()
                if tp in ("hidden", "submit", "button", "reset", "image"):
                    return
                key = (ad.get("name") or ad.get("id") or ad.get("placeholder") or tp).strip()
                style = ad.get("style", "").lower()
                if (
                    re.search(r"honeypot|_gotcha|^hp[_-]|[_-]hp$", cls_id, re.I)
                    or "display:none" in style.replace(" ", "")
                    or ad.get("aria-hidden") == "true"
                ):
                    self._cur["honeypots"].append(key)
                    return
                if tp == "password":
                    self._cur["passwords"] += 1
                self._cur["fields"].append(key)
                if "required" in ad or ad.get("aria-required") == "true":
                    self._cur["required"].append(key)

    def handle_endtag(self, tag: str) -> None:
        if tag.lower() == "form" and self._in_form and self._cur is not None:
            if self._cur["fields"]:
                self.forms.append(self._cur)
            self._in_form = False
            self._cur = None


def evaluate_form_status(fm: dict) -> str:
    """Compute exact TZ Phase 2.5 status for a single form record."""
    action = str(fm.get("action") or "TEST").upper()
    captcha = bool(fm.get("captcha"))
    is_non_test_manual = (action == "CHECK MANUALLY") and not captcha

    if action == "NOT APPLICABLE":
        return "INFO"
    if is_non_test_manual:
        return "P1 MANUAL"

    sr_raw = str(fm.get("site_response") or "").strip().lower()
    delivery = str(fm.get("delivery") or "awaiting").strip().lower()
    fields_st = str(fm.get("all_fields_received") or "").strip().lower()
    reply_st = str(fm.get("reply_to_correct") or "").strip().lower()
    auto_st = str(fm.get("autoreply") or "").strip().lower()

    # 1. Explicit submission failure, fake UI success with no network request, or HTTP 200 with error payload
    fail_response_markers = (
        "error",
        "fail",
        "fake_success",
        "no_request",
        "200_body_error",
        "mail_failed",
        "validation_failed",
        "spam_rejected",
        "http_4",
        "http_5",
    )
    if sr_raw and not sr_raw.startswith("not_sent") and any(tok in sr_raw for tok in fail_response_markers):
        return "P0 FAIL"

    # 2. Site reported success, but owner confirmed it never arrived
    if delivery == "not_received":
        return "P0 FAIL"

    # 3. Landed in Spam, or missing fields / wrong Reply-To / missing promised autoreply
    if delivery == "spam":
        return "P1 FAIL"
    if delivery in ("inbox", "crm"):
        if fields_st == "missing" or reply_st == "wrong" or auto_st == "missing":
            return "P1 FAIL"
        return "OK"

    # 4. Still awaiting answer, no permission given, or CAPTCHA form not yet submitted by hand
    return "P0 MANUAL"


def load_forms_file(path: pathlib.Path) -> list[dict]:
    raw = json.loads(path.read_text(encoding="utf-8"))
    if isinstance(raw, list):
        return raw
    if isinstance(raw, dict) and isinstance(raw.get("forms"), list):
        return raw["forms"]
    raise ValueError(f"Unsupported forms JSON structure in {path}")


def save_forms_file(path: pathlib.Path, forms: list[dict]) -> None:
    for fm in forms:
        fm["evaluated_status"] = evaluate_form_status(fm)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(forms, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def _discover_via_chrome_cdp(urls: list[str], chrome_bin: str, headless: bool) -> list[tuple[str, list[dict]]]:
    port = pick_free_port()
    tmp_profile = tempfile.mkdtemp(prefix="plsa_forms_chrome_")
    use_headless = headless or not has_gui_display()
    cmd = [
        chrome_bin,
        f"--remote-debugging-port={port}",
        f"--user-data-dir={tmp_profile}",
        "--no-first-run",
        "--no-default-browser-check",
        "--disable-popup-blocking",
        "--window-size=1366,900",
        "about:blank",
    ]
    if use_headless:
        cmd.insert(1, "--headless=new")

    proc = subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    cdp: MinimalCDPClient | None = None
    per_page: list[tuple[str, list[dict]]] = []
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
            raise RuntimeError("Timed out waiting for Chrome CDP endpoint during form discovery")

        cdp = MinimalCDPClient(ws_url)
        cdp.call("Page.enable")
        cdp.call("Runtime.enable")

        for u in urls:
            p_path = urllib.parse.urlparse(u).path or "/"
            cdp.call("Page.navigate", {"url": u})
            nav_deadline = time.time() + 20.0
            while time.time() < nav_deadline:
                cdp.drain_events(0.25)
                st = cdp.call("Runtime.evaluate", {"expression": "document.readyState", "returnByValue": True})
                if st.get("result", {}).get("value") == "complete":
                    break
            cdp.drain_events(0.55)
            ev = cdp.call(
                "Runtime.evaluate",
                {"expression": JS_DISCOVER_FORMS, "awaitPromise": True, "returnByValue": True},
            )
            items = ev.get("result", {}).get("value") or []
            per_page.append((p_path, items))
        return per_page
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


def _discover_static_fallback(urls: list[str]) -> list[tuple[str, list[dict]]]:
    per_page: list[tuple[str, list[dict]]] = []
    for u in urls:
        p_path = urllib.parse.urlparse(u).path or "/"
        res = http_fetch(u)
        if res["status"] != 200:
            continue
        parser = StaticFormFallbackParser()
        parser.feed(res["body"].decode("utf-8", errors="replace"))
        items = []
        for f in parser.forms:
            sig_fields = ",".join(sorted({x.lower() for x in f["fields"]}))
            raw_act = f["action_attr"].strip()
            prefix = raw_act if (raw_act and raw_act != "#") else (f"#{f['id']}" if f["id"] else "form")
            role_cls = f"{f['role']} {f['id']} {f['class']} {raw_act}".lower()
            if f["role"] == "search" or "search" in role_cls:
                kind, action = "search", "NOT APPLICABLE"
            elif f["passwords"] >= 1 or "checkout" in role_cls or "payment" in role_cls:
                kind, action = ("login" if f["passwords"] == 1 else "payment_checkout"), "CHECK MANUALLY"
            elif f["captcha"]:
                kind, action = "contact", "CHECK MANUALLY"
            else:
                kind, action = "contact", "TEST"
            items.append({
                "signature": f"{prefix}|{sig_fields}",
                "kind": kind,
                "action": action,
                "manual_reason": "CAPTCHA detected" if f["captcha"] else "",
                "in_popup": False,
                "multi_step": False,
                "is_form_tag": True,
                "label": f["id"] or kind,
                "required_fields": f["required"],
                "fillable_fields": f["fields"],
                "honeypot_fields": f["honeypots"],
                "code_field": f["fields"][0] if f["fields"] else None,
                "captcha": f["captcha"],
            })
        per_page.append((p_path, items))
    return per_page


def cmd_discover(args: argparse.Namespace) -> int:
    audit_json_path = pathlib.Path(args.audit_json).resolve()
    data = json.loads(audit_json_path.read_text(encoding="utf-8"))
    origin = str(data.get("target") or "").rstrip("/")
    urls = list(data.get("crawled_urls") or [])
    if not urls and origin:
        urls = [f"{origin}/"]

    chrome_bin = None if args.no_chrome else find_chrome_binary()
    if chrome_bin:
        per_page = _discover_via_chrome_cdp(urls, chrome_bin, args.headless)
        engine = "chrome-cdp"
    else:
        per_page = _discover_static_fallback(urls)
        engine = "static-html-fallback"

    batch_stamp = args.code_prefix or dt.datetime.now().strftime("PLSA-%m%d-%H%M")
    dedup: dict[str, dict] = {}
    ordered_sigs: list[str] = []

    for p_path, items in per_page:
        for it in items:
            sig = it["signature"]
            if sig not in dedup:
                ordered_sigs.append(sig)
                dedup[sig] = {
                    "pages": [p_path],
                    "raw": it,
                }
            else:
                if p_path not in dedup[sig]["pages"]:
                    dedup[sig]["pages"].append(p_path)

    forms_out: list[dict] = []
    for idx, sig in enumerate(ordered_sigs, start=1):
        entry = dedup[sig]
        it = entry["raw"]
        fid = f"F{idx:02d}"
        act = it["action"]
        needs_code = (act == "TEST") or (act == "CHECK MANUALLY" and bool(it.get("captcha")))
        code = f"{batch_stamp}-{fid}" if needs_code else None
        if act == "NOT APPLICABLE":
            init_delivery = "not_applicable"
        elif act == "CHECK MANUALLY" and not it.get("captcha"):
            init_delivery = "manual_only"
        else:
            init_delivery = "awaiting"

        rec = {
            "id": fid,
            "code": code,
            "pages": entry["pages"],
            "signature": sig,
            "kind": it["kind"],
            "action": act,
            "label": it.get("label") or it["kind"],
            "in_popup": bool(it.get("in_popup")),
            "multi_step": bool(it.get("multi_step")),
            "required_fields": it.get("required_fields") or [],
            "fillable_fields": it.get("fillable_fields") or [],
            "honeypot_fields": it.get("honeypot_fields") or [],
            "code_field": it.get("code_field"),
            "captcha": bool(it.get("captcha")),
            "manual_reason": it.get("manual_reason") or "",
            "submitted_at": None,
            "site_response": None,
            "delivery": init_delivery,
            "all_fields_received": None,
            "reply_to_correct": None,
            "autoreply": None,
            "consent_ticked": False,
            "notes": "",
        }
        rec["evaluated_status"] = evaluate_form_status(rec)
        forms_out.append(rec)

    out_path = pathlib.Path(args.out).resolve()
    save_forms_file(out_path, forms_out)

    test_cnt = sum(1 for f in forms_out if f["action"] == "TEST")
    man_cnt = sum(1 for f in forms_out if f["action"] == "CHECK MANUALLY")
    na_cnt = sum(1 for f in forms_out if f["action"] == "NOT APPLICABLE")
    print(f"[forms] Discovered {len(forms_out)} unique form(s) across {len(urls)} page(s) via {engine}:")
    print(f"        TEST={test_cnt} | CHECK MANUALLY={man_cnt} | NOT APPLICABLE={na_cnt}")
    for f in forms_out:
        hp_note = f" | honeypot={f['honeypot_fields']}" if f["honeypot_fields"] else ""
        cap_note = " | CAPTCHA=true" if f["captcha"] else ""
        popup_note = " | popup=true" if f["in_popup"] else ""
        print(
            f"  - {f['id']} [{f['action']}] kind={f['kind']} code={f['code'] or '-'} "
            f"pages={f['pages']}{cap_note}{popup_note}{hp_note}"
        )
    print(f"[forms] Saved -> {out_path}")
    return 0


def cmd_record(args: argparse.Namespace) -> int:
    forms_path = pathlib.Path(args.forms).resolve()
    forms = load_forms_file(forms_path)

    if args.all_no_permission:
        updated = 0
        for fm in forms:
            if fm["action"] == "TEST" or (fm["action"] == "CHECK MANUALLY" and fm.get("captcha")):
                fm["site_response"] = "not_sent (owner declined test submissions)"
                fm["delivery"] = "no_permission"
                updated += 1
        save_forms_file(forms_path, forms)
        print(f"[forms] Marked {updated} testable form(s) as NOT TESTED (`no_permission` -> P0 MANUAL). Zero submissions sent.")
        return 0

    if not args.id:
        raise SystemExit("ERROR: --id <F01> is required unless --all-no-permission is passed.")

    target = next((f for f in forms if str(f.get("id", "")).upper() == args.id.upper()), None)
    if target is None:
        raise SystemExit(f"ERROR: Form ID '{args.id}' not found in {forms_path}")

    if args.submit is not None:
        sub_val = args.submit.strip()
        body_st = (args.body_status or "").strip().lower()
        req_sent = (args.request_sent or "").strip().lower()
        http_st = args.http_status

        # Guard against fake UI "Thank you" with no network request or HTTP 200 carrying mail_failed/error JSON
        if req_sent in ("no", "false", "0"):
            sub_val = "fake_success_no_request"
        elif http_st is not None and http_st >= 400:
            sub_val = f"http_{http_st}_error"
        elif body_st and (body_st in BODY_ERROR_TOKENS or any(k in body_st for k in ("mail_failed", "validation_failed", "error", "spam"))):
            sub_val = f"200_body_error:{body_st}"
        elif http_st is not None and sub_val.lower() == "success":
            sub_val = f"success (HTTP {http_st}{', ' + body_st if body_st else ''})"

        target["site_response"] = sub_val
        if args.submitted_at:
            target["submitted_at"] = args.submitted_at
        elif not sub_val.lower().startswith("not_sent") and not target.get("submitted_at"):
            target["submitted_at"] = dt.datetime.now().strftime("%H:%M")

    if args.submitted_at:
        target["submitted_at"] = args.submitted_at
    if args.delivery is not None:
        target["delivery"] = args.delivery.strip().lower()
    if args.fields is not None:
        target["fields"] = args.fields.strip().lower()
        target["all_fields_received"] = args.fields.strip().lower()
    if args.reply_to is not None:
        target["reply_to_correct"] = args.reply_to.strip().lower()
    if args.autoreply is not None:
        target["autoreply"] = args.autoreply.strip().lower()
    if args.consent_ticked:
        target["consent_ticked"] = True
    if args.notes is not None:
        target["notes"] = args.notes.strip()

    save_forms_file(forms_path, forms)
    print(
        f"[forms] Updated {target['id']} (code={target.get('code') or '-'}): "
        f"site_response='{target.get('site_response')}', delivery='{target.get('delivery')}' "
        f"-> status={target['evaluated_status']}"
    )
    return 0


def cmd_finalize(args: argparse.Namespace) -> int:
    forms_path = pathlib.Path(args.forms).resolve()
    audit_dir = pathlib.Path(args.audit_dir).resolve()
    forms = load_forms_file(forms_path)
    for fm in forms:
        fm["evaluated_status"] = evaluate_form_status(fm)
    save_forms_file(forms_path, forms)

    if args.audit_json:
        json_path = pathlib.Path(args.audit_json).resolve()
    else:
        candidates = sorted(audit_dir.glob("audit_data_*.json"), key=lambda p: p.stat().st_mtime, reverse=True)
        if not candidates:
            raise SystemExit(f"ERROR: No audit_data_*.json file found in {audit_dir}")
        json_path = candidates[0]

    data = json.loads(json_path.read_text(encoding="utf-8"))

    # Remove prior static / previous-pass form delivery findings so finalize is strictly idempotent
    findings = [f for f in (data.get("findings") or []) if f.get("title") not in FORM_FINDING_TITLES]

    sec2 = "2. Forms, Modals & Data Security"
    sec11 = "11. Domain Email DNS & Contact Address Health"

    p0_fails = [f for f in forms if f["evaluated_status"] == "P0 FAIL"]
    p1_fails = [f for f in forms if f["evaluated_status"] == "P1 FAIL"]
    p0_manuals = [f for f in forms if f["evaluated_status"] == "P0 MANUAL"]
    p1_manuals = [f for f in forms if f["evaluated_status"] == "P1 MANUAL"]
    oks = [f for f in forms if f["evaluated_status"] == "OK"]
    infos = [f for f in forms if f["evaluated_status"] == "INFO"]

    if p0_fails:
        ev = "; ".join(
            f"{f['id']} ({f['kind']} on {f['pages']}, code={f.get('code') or '-'}): "
            f"site_response='{f.get('site_response') or '-'}', delivery='{f.get('delivery') or '-'}'"
            for f in p0_fails
        )
        findings.append({
            "section": sec2 if any("not_received" != str(f.get("delivery")) for f in p0_fails) else sec11,
            "prio": "P0",
            "status": "FAIL",
            "title": "Form submission or live delivery failure (Phase 2.5)",
            "evidence": ev,
            "why": "Broken form endpoints, fake 'Thank you' UI messages with failed/missing backend requests (e.g., HTTP 200 with `mail_failed`), or submissions that never reach the owner's inbox/CRM cause 100% silent lead loss.",
            "fix": "Inspect the form handler and transactional SMTP/ESP integration (WP Mail SMTP / Postmark / SES / Resend / webhook), verify server-side response status codes, and re-test until coded submissions arrive reliably in Inbox/CRM.",
            "dod": "Every unique `TEST` form submits cleanly and the site owner confirms receipt of each coded test in Inbox or CRM.",
            "urls": [],
        })

    if p1_fails:
        ev = "; ".join(
            f"{f['id']} ({f['kind']} on {f['pages']}, code={f.get('code') or '-'}): "
            f"delivery='{f.get('delivery')}', fields='{f.get('all_fields_received') or '-'}', "
            f"reply-to='{f.get('reply_to_correct') or '-'}', autoreply='{f.get('autoreply') or '-'}'"
            for f in p1_fails
        )
        findings.append({
            "section": sec11,
            "prio": "P1",
            "status": "FAIL",
            "title": "Form delivery quality issue: Spam placement, missing fields, Reply-To, or autoreply (Phase 2.5)",
            "evidence": ev,
            "why": "Form notifications landing in Spam, dropping submitted field values, setting `Reply-To` to `noreply@` instead of the customer's email, or failing to send a promised autoreply delay responses and cost conversions.",
            "fix": "Align the `From:` address with your authenticated SPF/DKIM/DMARC domain, map all form field tokens into the notification template, set `Reply-To` to the visitor's email field, and verify the customer autoreply trigger.",
            "dod": "Coded form tests land in Inbox (not Spam) with all fields intact, working customer `Reply-To`, and any promised autoreply delivered.",
            "urls": [],
        })

    if p0_manuals:
        ev = "; ".join(
            f"{f['id']} ({f['kind']} on {f['pages']}, code={f.get('code') or '-'}, "
            f"state={'CAPTCHA manual test' if f.get('captcha') else f.get('delivery')})"
            for f in p0_manuals
        )
        findings.append({
            "section": sec11,
            "prio": "P0",
            "status": "MANUAL",
            "title": "Live form delivery not confirmed yet",
            "evidence": ev,
            "why": "A form can display a success banner while emails silently fail or drop in transit; until the site owner confirms receipt of every coded test, lead capture remains unverified.",
            "fix": "Complete Phase 2.5: obtain owner permission (or submit CAPTCHA forms manually with their assigned `PLSA-*` codes) and record where each test arrived (`inbox`, `spam`, `crm`, or `not_received`).",
            "dod": "The owner confirms receipt of every coded test.",
            "urls": [],
        })

    if p1_manuals:
        ev = "; ".join(
            f"{f['id']} ({f['kind']} on {f['pages']}: {f.get('manual_reason') or 'manual check'})"
            for f in p1_manuals
        )
        findings.append({
            "section": sec2,
            "prio": "P1",
            "status": "MANUAL",
            "title": "Authentication, checkout, or payment forms listed for manual owner verification",
            "evidence": ev,
            "why": "Payment, checkout, login, registration, password-reset, account-deletion, and unsubscribe flows mutate accounts or trigger real charges and must never be submitted automatically by an auditor.",
            "fix": "Verify these transactional/auth flows manually using your own sandbox or test account before launch.",
            "dod": "Owner manually verifies login/registration/checkout test flow.",
            "urls": [],
        })

    if oks and not p0_fails and not p1_fails and not p0_manuals:
        ev = "; ".join(
            f"{f['id']} ({f['kind']} on {f['pages']}, code={f.get('code')}) -> {f.get('delivery')}"
            for f in oks
        )
        findings.append({
            "section": sec11,
            "prio": "P0",
            "status": "OK",
            "title": "Live form delivery confirmed by the owner",
            "evidence": ev,
            "why": "",
            "fix": "",
            "dod": "",
            "urls": [],
        })

    if infos and not (p0_fails or p1_fails or p0_manuals or p1_manuals or oks):
        ev = "; ".join(f"{f['id']} ({f['kind']} on {f['pages']})" for f in infos)
        findings.append({
            "section": sec2,
            "prio": "P2",
            "status": "INFO",
            "title": "Site search / filter controls excluded from lead-delivery test",
            "evidence": ev,
            "why": "",
            "fix": "",
            "dod": "",
            "urls": [],
        })

    data["findings"] = findings
    data["forms"] = forms
    pages_crawled = int((data.get("counts") or {}).get("pages_crawled") or len(data.get("crawled_urls") or []))
    images_inspected = len(data.get("exif_records") or [])
    counts, verdict = compute_counts_and_verdict(findings, pages_crawled, images_inspected)
    data["counts"] = counts
    data["verdict"] = verdict

    json_path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    written = render_markdown_deliverables(data, audit_dir, mode="both")

    print(f"[forms] Finalized {len(forms)} form record(s) into {audit_dir}:")
    print(
        f"        Verdict -> {verdict}\n"
        f"        Counts  -> P0_FAIL={counts['p0_fail']} | P1_FAIL={counts['p1_fail']} | "
        f"WARN={counts['warn']} | OK={counts['ok']} | MANUAL={counts['manual']}"
    )
    print(f"  [JSON]   -> {json_path}")
    for k, p in written.items():
        print(f"  [{k.upper():6s}] -> {p}")
    return 0


def build_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(description="Phase 2.5 Universal Live Form Discovery, Ledger & Finalizer")
    sub = ap.add_subparsers(dest="cmd", required=True)

    p_disc = sub.add_parser("discover", help="Discover, deduplicate, and classify forms across crawled pages via Chrome CDP")
    p_disc.add_argument("--audit-json", required=True, help="Path to audit_data_<domain>_<date>.json")
    p_disc.add_argument("--out", required=True, help="Output path for forms.json")
    p_disc.add_argument("--headless", action="store_true", help="Run Chrome CDP headlessly (default: visible desktop Chrome)")
    p_disc.add_argument("--no-chrome", action="store_true", help="Force static HTML parser fallback (for testing Mode 3 / no-Chrome)")
    p_disc.add_argument("--code-prefix", default="", help="Optional custom code prefix (default: PLSA-<MMDD>-<HHMM>)")
    p_disc.set_defaults(func=cmd_discover)

    p_rec = sub.add_parser("record", help="Record submission response and owner delivery confirmation for a form")
    p_rec.add_argument("--forms", required=True, help="Path to forms.json")
    p_rec.add_argument("--id", default="", help="Form ID (e.g. F01)")
    p_rec.add_argument("--all-no-permission", action="store_true", help="Mark all testable forms as NOT TESTED when owner declines permission")
    p_rec.add_argument("--submit", default=None, help="Site submission result (success, error, fake_success, mail_failed, not_sent)")
    p_rec.add_argument("--http-status", type=int, default=None, help="HTTP status code of form submission request (e.g. 200, 500)")
    p_rec.add_argument("--body-status", default=None, help="Parsed status token in HTTP response body (e.g. mail_sent, mail_failed, validation_failed, spam)")
    p_rec.add_argument("--request-sent", choices=["yes", "no"], default=None, help="Set 'no' if UI showed 'Thank you' without firing any network request")
    p_rec.add_argument("--submitted-at", default=None, help="Submission timestamp HH:MM")
    p_rec.add_argument("--delivery", choices=["inbox", "spam", "crm", "not_received", "awaiting", "no_permission", "manual_only", "not_applicable"], default=None)
    p_rec.add_argument("--fields", choices=["ok", "missing", "na"], default=None, help="Did all submitted fields arrive?")
    p_rec.add_argument("--reply-to", choices=["ok", "wrong", "na"], default=None, help="Does Reply go to the customer's address?")
    p_rec.add_argument("--autoreply", choices=["received", "missing", "not_promised", "na"], default=None, help="Customer autoreply status")
    p_rec.add_argument("--consent-ticked", action="store_true", help="Note that a required consent checkbox was ticked with owner permission")
    p_rec.add_argument("--notes", default=None, help="Optional extra note for the report table")
    p_rec.set_defaults(func=cmd_record)

    p_fin = sub.add_parser("finalize", help="Write form table into both .md deliverables and recalculate counts & Release Verdict")
    p_fin.add_argument("--forms", required=True, help="Path to forms.json")
    p_fin.add_argument("--audit-dir", required=True, help="Audit output directory containing audit_data_*.json and .md deliverables")
    p_fin.add_argument("--audit-json", default="", help="Optional explicit path to audit_data_*.json")
    p_fin.set_defaults(func=cmd_finalize)

    return ap


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()
    return int(args.func(args))


if __name__ == "__main__":
    raise SystemExit(main())
