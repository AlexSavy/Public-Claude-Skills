#!/usr/bin/env python3
"""
Portable VPS SSH Mailbox Discovery, Local Chrome Webmail Tab (`web`), & Direct Maildir Reader.
Pure Python 3 standard library + system OpenSSH (`ssh`) — works on Windows, macOS, and Linux.
Supports BOTH SSH private keys / ~/.ssh/config aliases AND SSH_PASS (via OpenSSH SSH_ASKPASS).

Modes:
  1) `list`: Check live DNS MX routing for <domain> and list all existing mailboxes & forwarders
     on the VPS (Exim/Dovecot, Postfix/Dovecot, cPanel, Webuzo, HestiaCP/VestaCP, Plesk, CyberPanel).
  2) `web` (Claude-Safe Browser Webmail Tab!): Opens a live, auto-refreshing read-only Webmail tab
     (`http://127.0.0.1:<port>/...`) right inside the user's Chrome browser over SSH — ZERO Webmail
     password required, and ZERO verification tokens/codes printed to CLI stdout (so AI agents with
     strict account-verification guardrails never touch secret sign-in links while the human clicks
     `Open Verification Link` in Chrome in 1 second!). Use `--daemon` to run non-blocking in background.
  3) `read`: CLI Maildir reader with `--wait` polling and `PRIMARY_ACTION_OR_MAGIC_URL` extraction.

Never hardcode server IPs, SSH keys, or credentials in this script.

Usage:
  python vps_mail_ssh.py list --domain example.com --env .env.ssh
  python vps_mail_ssh.py web  --domain example.com --mailbox info --daemon --env .env.ssh
  python vps_mail_ssh.py read --domain example.com --mailbox info substack --wait 45 --env .env.ssh
"""

import argparse
import base64
import email
from email.header import decode_header
import html
from http.server import BaseHTTPRequestHandler, HTTPServer
import json
import os
import re
import secrets
import shutil
import socket
import subprocess
import sys
import tempfile
import threading
import time
import urllib.parse
import webbrowser

SAFE_DOMAIN_RE = re.compile(r"^[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$")
SAFE_LOCAL_RE = re.compile(r"^[a-zA-Z0-9._+-]+$")
NOISE_URL_PAT = re.compile(
    r"(?:w3\.org|schemas\.microsoft\.com|fonts\.googleapis\.com|fonts\.gstatic\.com|"
    r"\.(?:png|jpe?g|gif|webp|svg|ico|css|woff2?|ttf)(?:\?|$)|unsubscribe|preferences|privacy-policy|terms)",
    re.I,
)
ACTION_URL_PAT = re.compile(
    r"(?:verify|confirm|activate|token|sign-?in|login|callback|magic|auth|validate|claim|/c/|email\.|click\.|code=)",
    re.I,
)


def load_env_file(path: str) -> dict[str, str]:
    vals: dict[str, str] = {}
    if not path or not os.path.isfile(path):
        return vals
    with open(path, "r", encoding="utf-8", errors="ignore") as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            k, v = line.split("=", 1)
            vals[k.strip()] = v.strip().strip('"').strip("'")
    return vals


def decode_mime_words(value: str) -> str:
    if not value:
        return ""
    parts = []
    for chunk, enc in decode_header(value):
        if isinstance(chunk, bytes):
            parts.append(chunk.decode(enc or "utf-8", errors="ignore"))
        else:
            parts.append(str(chunk))
    return "".join(parts)


def extract_urls_and_codes(subj: str, body: str) -> tuple[list[str], list[str], list[str], list[str], str]:
    href_urls = re.findall(r'href=["\'](https?://[^"\']+)["\']', body, re.I)
    bare_urls = re.findall(r'https?://[^\s<>"\']+', body)
    cleaned: list[str] = []
    for raw in href_urls + bare_urls:
        u = html.unescape(raw).strip().rstrip(").;,\"'")
        if u and not NOISE_URL_PAT.search(u):
            cleaned.append(u)
    dedup_urls = list(dict.fromkeys(cleaned))
    action_urls = [u for u in dedup_urls if ACTION_URL_PAT.search(u)]
    other_urls = [u for u in dedup_urls if u not in action_urls]

    plain_body = html.unescape(re.sub(r"<style[^>]*>.*?</style>", " ", body, flags=re.I | re.S))
    plain_body = re.sub(r"<[^>]+>", " ", plain_body)
    codes = re.findall(r"\b[A-Z0-9]{5,8}\b", subj + " " + plain_body)
    num_codes = list(dict.fromkeys(re.findall(r"\b\d{5,8}\b", subj + " " + plain_body)))
    alphanum_codes = list(dict.fromkeys(c for c in codes if any(ch.isdigit() for ch in c)))
    clean_text = re.sub(r"\s+", " ", plain_body).strip()
    return action_urls, other_urls, num_codes, alphanum_codes, clean_text


def lookup_mx(domain: str) -> list[str]:
    mx_hosts: list[str] = []
    nslookup = shutil.which("nslookup")
    dig = shutil.which("dig")
    try:
        if dig:
            out = subprocess.check_output(
                [dig, "+short", "MX", domain], stderr=subprocess.DEVNULL, timeout=8
            ).decode("utf-8", "ignore")
            for line in out.splitlines():
                parts = line.strip().split()
                if parts:
                    mx_hosts.append(parts[-1].rstrip(".").lower())
        elif nslookup:
            out = subprocess.check_output(
                [nslookup, "-type=MX", domain], stderr=subprocess.DEVNULL, timeout=8
            ).decode("utf-8", "ignore")
            for m in re.finditer(r"mail exchanger\s*=\s*([^\s]+)", out, re.I):
                mx_hosts.append(m.group(1).rstrip(".").lower())
    except Exception:
        pass
    return list(dict.fromkeys(h for h in mx_hosts if h))


def resolve_ips(hostname: str) -> set[str]:
    ips: set[str] = set()
    try:
        for res in socket.getaddrinfo(hostname, None):
            ip = res[4][0]
            if ip:
                ips.add(ip)
    except Exception:
        pass
    return ips


def build_ssh_config(args: argparse.Namespace, file_env: dict[str, str]) -> tuple[list[str], str, str]:
    ssh_bin = shutil.which("ssh")
    if not ssh_bin:
        print("ERROR: OpenSSH 'ssh' client not found in PATH.", file=sys.stderr)
        raise SystemExit(2)

    target = args.ssh or os.environ.get("SSH_TARGET") or file_env.get("SSH_TARGET") or ""
    port = str(args.port or os.environ.get("SSH_PORT") or file_env.get("SSH_PORT") or "22")
    key = args.key or os.environ.get("SSH_KEY") or file_env.get("SSH_KEY") or ""
    password = os.environ.get("SSH_PASS") or file_env.get("SSH_PASS") or ""
    if "REPLACE_WITH" in password:
        password = ""

    if not target or "REPLACE_WITH" in target:
        print(
            "ERROR: Missing SSH target. Pass --ssh user@host (or ~/.ssh/config alias) or set SSH_TARGET in .env.ssh.",
            file=sys.stderr,
        )
        raise SystemExit(2)

    cmd = [
        ssh_bin,
        "-o", "ConnectTimeout=10",
        "-o", "StrictHostKeyChecking=accept-new",
        "-p", port,
    ]
    if not password:
        cmd.extend(["-o", "BatchMode=yes"])
    if key and "REPLACE_WITH" not in key:
        cmd.extend(["-i", os.path.expanduser(key)])
    cmd.append(target)
    return cmd, target, password


def run_ssh(base_cmd: list[str], remote_py: str, ssh_pass: str = "", timeout: int = 25) -> bytes:
    env = os.environ.copy()
    askpass_file = ""
    try:
        if ssh_pass:
            fd, askpass_file = tempfile.mkstemp(suffix=".bat" if os.name == "nt" else ".sh", prefix="askpass_")
            os.close(fd)
            if os.name == "nt":
                with open(askpass_file, "w", encoding="utf-8") as f:
                    f.write("@echo off\r\necho %_VPS_SSH_SECRET%\r\n")
            else:
                with open(askpass_file, "w", encoding="utf-8") as f:
                    f.write("#!/bin/sh\nprintf '%s\\n' \"$_VPS_SSH_SECRET\"\n")
                os.chmod(askpass_file, 0o700)
            env["_VPS_SSH_SECRET"] = ssh_pass
            env["SSH_ASKPASS"] = askpass_file
            env["SSH_ASKPASS_REQUIRE"] = "force"
            env.setdefault("DISPLAY", "1")

        proc = subprocess.run(
            base_cmd + ["python3 -"],
            input=remote_py.encode("utf-8"),
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            env=env,
            timeout=timeout,
        )
    finally:
        if askpass_file and os.path.exists(askpass_file):
            try:
                os.remove(askpass_file)
            except Exception:
                pass

    if proc.returncode != 0:
        err = proc.stderr.decode("utf-8", "ignore").strip()
        raise RuntimeError(f"SSH command failed (exit {proc.returncode}): {err}")
    return proc.stdout


def fetch_maildir_messages(base_cmd: list[str], ssh_pass: str, domain: str, mailbox: str, last_n: int = 15) -> dict:
    remote_script = f"""
import base64, glob, json, os

domain = {json.dumps(domain)}
local = {json.dumps(mailbox)}
last_n = {int(last_n)}

patterns = [
    f"/home/*/mail/{{domain}}/{{local}}",
    f"/home/*/imap/{{domain}}/{{local}}",
    f"/var/vmail/{{domain}}/{{local}}",
    f"/var/mail/vhosts/{{domain}}/{{local}}",
    f"/var/qmail/mailnames/{{domain}}/{{local}}",
    f"/usr/local/virtual/{{domain}}/{{local}}",
]

msg_files = []
matched_dir = ""
for pat in patterns:
    for root in glob.glob(pat):
        if not os.path.isdir(root):
            continue
        matched_dir = root
        base = os.path.join(root, "Maildir") if os.path.isdir(os.path.join(root, "Maildir")) else root
        for sub in ("new", "cur"):
            d = os.path.join(base, sub)
            if os.path.isdir(d):
                for fn in os.listdir(d):
                    if not fn.startswith("."):
                        fp = os.path.join(d, fn)
                        if os.path.isfile(fp):
                            msg_files.append((os.path.getmtime(fp), fp))

msg_files.sort(key=lambda x: x[0])
selected = msg_files[-last_n:]
raw_b64 = []
for mtime, fp in selected:
    try:
        with open(fp, "rb") as f:
            raw_b64.append({{"file": os.path.basename(fp), "mtime": int(mtime), "b64": base64.b64encode(f.read(250000)).decode("ascii")}})
    except Exception:
        pass

print(json.dumps({{"maildir": matched_dir, "total_messages": len(msg_files), "messages": raw_b64}}))
"""
    raw = run_ssh(base_cmd, remote_script, ssh_pass=ssh_pass)
    payload = json.loads(raw.decode("utf-8", "ignore"))
    parsed_items = []
    now_ts = int(time.time())
    for item in reversed(payload.get("messages") or []):
        raw_bytes = base64.b64decode(item["b64"])
        msg = email.message_from_bytes(raw_bytes)
        frm = decode_mime_words(str(msg.get("From", "")))
        subj = decode_mime_words(str(msg.get("Subject", "")))
        dt = str(msg.get("Date", ""))
        body = ""
        if msg.is_multipart():
            for part in msg.walk():
                if part.get_content_type() in ("text/plain", "text/html"):
                    pl = part.get_payload(decode=True)
                    if pl:
                        body += pl.decode(errors="ignore") + "\n"
        else:
            pl = msg.get_payload(decode=True)
            if pl:
                body = pl.decode(errors="ignore")
        action_urls, other_urls, num_codes, alphanum_codes, clean_text = extract_urls_and_codes(subj, body)
        mtime = int(item.get("mtime") or 0)
        parsed_items.append({
            "id": item.get("file", ""),
            "mtime": mtime,
            "is_fresh": (now_ts - mtime) < 300 if mtime else False,
            "date": dt,
            "from": frm,
            "subject": subj,
            "primary_url": action_urls[0] if action_urls else "",
            "action_urls": action_urls[:6],
            "other_urls": other_urls[:5],
            "codes": list(dict.fromkeys(num_codes + alphanum_codes))[:6],
            "preview": clean_text[:700],
        })
    return {
        "ok": bool(payload.get("maildir")),
        "address": f"{mailbox}@{domain}",
        "maildir": payload.get("maildir") or "",
        "total_messages": payload.get("total_messages") or 0,
        "items": parsed_items,
    }


def cmd_list(args: argparse.Namespace, base_cmd: list[str], ssh_target: str, ssh_pass: str) -> int:
    domain = args.domain.strip().lower().rstrip("/")
    if not SAFE_DOMAIN_RE.match(domain):
        print(f"ERROR: Invalid domain '{domain}'.", file=sys.stderr)
        return 2

    remote_script = f"""
import glob, json, os, subprocess

domain = {json.dumps(domain)}
mailboxes = {{}}
aliases = []

patterns = [
    f"/home/*/mail/{{domain}}/*",
    f"/home/*/imap/{{domain}}/*",
    f"/var/vmail/{{domain}}/*",
    f"/var/mail/vhosts/{{domain}}/*",
    f"/var/qmail/mailnames/{{domain}}/*",
    f"/usr/local/virtual/{{domain}}/*",
]
for pat in patterns:
    for p in sorted(glob.glob(pat)):
        if not os.path.isdir(p):
            continue
        local = os.path.basename(p)
        if local.startswith("."):
            continue
        new_dir = os.path.join(p, "Maildir", "new") if os.path.isdir(os.path.join(p, "Maildir")) else os.path.join(p, "new")
        cur_dir = os.path.join(p, "Maildir", "cur") if os.path.isdir(os.path.join(p, "Maildir")) else os.path.join(p, "cur")
        md_root = os.path.dirname(new_dir) if os.path.isdir(new_dir) else p
        msg_count = 0
        for d in (new_dir, cur_dir):
            if os.path.isdir(d):
                msg_count += len([x for x in os.listdir(d) if not x.startswith(".")])
        addr = f"{{local}}@{{domain}}"
        mailboxes[addr] = {{"email": addr, "local_part": local, "maildir": md_root, "messages": msg_count}}

try:
    out = subprocess.check_output(["doveadm", "user", f"*@{{domain}}"], stderr=subprocess.DEVNULL, timeout=5).decode("utf-8", "ignore")
    for line in out.splitlines():
        addr = line.strip().lower()
        if addr.endswith("@" + domain) and addr not in mailboxes:
            local = addr.split("@", 1)[0]
            mailboxes[addr] = {{"email": addr, "local_part": local, "maildir": "(dovecot-managed)", "messages": None}}
except Exception:
    pass

alias_paths = (
    glob.glob(f"/etc/exim/users/*/{{domain}}/aliases")
    + glob.glob(f"/etc/valiases/{{domain}}")
    + ["/etc/postfix/virtual"]
)
for ap in alias_paths:
    if os.path.isfile(ap):
        try:
            with open(ap, "r", encoding="utf-8", errors="ignore") as f:
                for raw in f:
                    line = raw.strip()
                    if not line or line.startswith("#"):
                        continue
                    if domain in line or not ap.endswith("virtual"):
                        aliases.append({{"source_file": ap, "rule": line[:160]}})
        except Exception:
            pass

public_ips = []
try:
    out = subprocess.check_output(["hostname", "-I"], stderr=subprocess.DEVNULL, timeout=3).decode("utf-8", "ignore")
    for tok in out.split():
        if not tok.startswith(("127.", "10.", "172.16.", "192.168.", "fe80:", "::1")):
            public_ips.append(tok)
except Exception:
    pass

print(json.dumps({{
    "domain": domain,
    "vps_public_ips": public_ips,
    "mailboxes": list(mailboxes.values()),
    "aliases_or_forwarders": aliases[:30],
}}))
"""
    try:
        raw = run_ssh(base_cmd, remote_script, ssh_pass=ssh_pass)
    except RuntimeError as e:
        print(f"ERROR: {e}", file=sys.stderr)
        return 1

    data = json.loads(raw.decode("utf-8", "ignore"))
    mx_hosts = lookup_mx(domain)
    mx_ips: set[str] = set()
    for h in mx_hosts:
        mx_ips |= resolve_ips(h)

    vps_ips = set(data.get("vps_public_ips") or [])
    host_part = ssh_target.split("@")[-1]
    vps_ips |= resolve_ips(host_part)

    external_mx_providers = (
        "google.com", "googlemail.com", "outlook.com", "protection.outlook.com",
        "zoho.", "cloudflare.net", "protonmail.ch", "yahoodns.net",
        "mailspamprotection.com", "siteground.", "titan.email", "registrar-servers.com",
        "secureserver.net", "emailsrvr.com", "fastmail.com", "migadu.com",
    )
    is_siteground_mx = any("mailspamprotection.com" in h or "siteground." in h for h in mx_hosts)
    is_external_provider = any(any(p in h for p in external_mx_providers) for h in mx_hosts)
    mx_matches_vps = bool(mx_ips & vps_ips) if (mx_ips and vps_ips) else (not is_external_provider and bool(mx_hosts))

    data["dns_mx_hosts"] = mx_hosts
    data["mx_points_to_this_vps"] = mx_matches_vps and not is_external_provider
    if is_siteground_mx and not data["mailboxes"]:
        data["routing_warning"] = (
            f"SiteGround split mail hosting detected for {domain} ({', '.join(mx_hosts)}): "
            "SiteGround isolates email storage outside the web SSH container. "
            "Either open Webmail passwordlessly in SiteGround Site Tools -> Email -> Accounts -> 3-dots menu -> Log in to Webmail, "
            "or copy IMAP credentials (Site Tools -> Email -> Accounts -> Mail Configuration -> Manual Settings) "
            "into .env.mail and run 'check_inbox.py --web --daemon'."
        )
    elif is_external_provider and not data["mailboxes"]:
        data["routing_warning"] = (
            f"DNS MX for {domain} points to external mail cluster ({', '.join(mx_hosts)}), NOT local VPS Maildirs. "
            "Use 'check_inbox.py --web --daemon --env .env.mail' via IMAP instead of SSH Maildir."
        )
    elif not data["mailboxes"]:
        data["note"] = (
            f"No existing mailboxes found for {domain} on this VPS yet. "
            f"Ask the user if they want you to create one (e.g., info@{domain}) or use IMAP (.env.mail)."
        )

    print(json.dumps(data, indent=2))
    return 0


def cmd_read(args: argparse.Namespace, base_cmd: list[str], ssh_pass: str) -> int:
    domain = args.domain.strip().lower().rstrip("/")
    mailbox = args.mailbox.strip().lower()
    if "@" in mailbox:
        mailbox, domain = mailbox.split("@", 1)

    if not SAFE_DOMAIN_RE.match(domain) or not SAFE_LOCAL_RE.match(mailbox):
        print("ERROR: Invalid --domain or --mailbox value.", file=sys.stderr)
        return 2

    filt = (args.keyword or "").lower().strip()
    deadline = time.time() + max(0, args.wait)

    while True:
        try:
            res = fetch_maildir_messages(base_cmd, ssh_pass, domain, mailbox, last_n=max(1, min(50, args.last)))
        except RuntimeError as e:
            print(f"ERROR: {e}", file=sys.stderr)
            return 1

        if not res["ok"]:
            print(f"ERROR: Maildir for {mailbox}@{domain} not found on VPS.", file=sys.stderr)
            return 1

        matches = 0
        if not filt:
            print(f"MAILDIR: {res['maildir']} | TOTAL EMAILS: {res['total_messages']}")
        for idx, it in enumerate(res["items"], 1):
            if not filt:
                print(f"--- #{idx} | DATE: {it['date']} | FROM: {it['from']} | SUBJ: {it['subject']}")
                continue
            hay = f"{it['from']} {it['subject']} {it['preview']}".lower()
            if filt in hay:
                matches += 1
                print(f"=== MATCH #{idx} | DATE: {it['date']} | FROM: {it['from']} | SUBJ: {it['subject']}")
                if it["primary_url"]:
                    print("  PRIMARY_ACTION_OR_MAGIC_URL:", it["primary_url"])
                print("  ACTION_URLS:", it["action_urls"])
                print("  OTHER_URLS:", it["other_urls"])
                print("  CODES:", it["codes"])
                print("  TEXT:", it["preview"])

        if not filt or matches > 0 or time.time() >= deadline:
            if filt and matches == 0:
                print(f"NO_MATCH: No email matching '{filt}' found within wait window.")
            return 0
        time.sleep(max(2, args.poll))


def build_webmail_html(address: str, api_path: str) -> str:
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <meta name="referrer" content="no-referrer" />
  <title>Live Inbox &middot; {html.escape(address)}</title>
  <link rel="preconnect" href="https://fonts.googleapis.com" />
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin />
  <link href="https://fonts.googleapis.com/css2?family=Manrope:wght@500;600;700;800&family=Source+Code+Pro:wght@600&display=swap" rel="stylesheet" />
  <style>
    :root {{
      --navy: #00296b;
      --navy-dark: #001a45;
      --gold: #f3d464;
      --gold-hover: #ffe074;
      --bg: #f3f6fb;
      --card: #ffffff;
      --ink: #0b1324;
      --muted: #56657f;
      --border: #dfe5f0;
    }}
    * {{ box-sizing: border-box; }}
    body {{
      margin: 0;
      font-family: 'Manrope', -apple-system, BlinkMacSystemFont, sans-serif;
      background: var(--bg);
      color: var(--ink);
    }}
    header {{
      background: linear-gradient(135deg, var(--navy) 0%, var(--navy-dark) 100%);
      color: #fff;
      padding: 16px 24px;
      border-bottom: 3px solid var(--gold);
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      justify-content: space-between;
      gap: 12px;
      position: sticky;
      top: 0;
      z-index: 10;
    }}
    .brand {{ display: flex; align-items: center; gap: 12px; }}
    .dot {{
      width: 10px; height: 10px; border-radius: 50%;
      background: #22c55e;
      box-shadow: 0 0 0 4px rgba(34, 197, 94, 0.24);
    }}
    .brand h1 {{ margin: 0; font-size: 17px; font-weight: 800; }}
    .brand span {{ font-size: 12.5px; color: rgba(255,255,255,0.78); }}
    .controls {{ display: flex; align-items: center; gap: 10px; }}
    .btn {{
      appearance: none; border: none; cursor: pointer;
      font-family: inherit; font-weight: 800; font-size: 13px;
      padding: 9px 15px; border-radius: 9px; text-decoration: none;
      display: inline-flex; align-items: center; gap: 6px;
    }}
    .btn-gold {{ background: var(--gold); color: #000; }}
    .btn-gold:hover {{ background: var(--gold-hover); }}
    .btn-outline {{
      background: rgba(255,255,255,0.12); color: #fff;
      border: 1px solid rgba(255,255,255,0.25);
    }}
    .btn-outline:hover {{ background: rgba(255,255,255,0.2); }}
    main {{ max-width: 920px; margin: 22px auto; padding: 0 16px 40px; }}
    .status-bar {{
      font-size: 12.5px; color: var(--muted);
      margin-bottom: 14px; display: flex; justify-content: space-between;
    }}
    .msg {{
      background: var(--card);
      border: 1px solid var(--border);
      border-radius: 14px;
      padding: 16px 20px;
      margin-bottom: 12px;
      box-shadow: 0 4px 14px rgba(11, 19, 36, 0.04);
    }}
    .msg.fresh {{ border-left: 4px solid #16a34a; }}
    .msg-top {{
      display: flex; justify-content: space-between; align-items: flex-start;
      gap: 12px; margin-bottom: 6px;
    }}
    .subj {{ font-size: 15.5px; font-weight: 800; margin: 0; }}
    .badge-new {{
      background: #dcfce7; color: #166534; font-size: 11px; font-weight: 800;
      padding: 2px 8px; border-radius: 999px; margin-right: 7px; vertical-align: middle;
    }}
    .meta {{ font-size: 12.5px; color: var(--muted); margin-bottom: 12px; }}
    .action-bar {{ display: flex; flex-wrap: wrap; gap: 8px; align-items: center; margin-bottom: 8px; }}
    .code-chip {{
      font-family: 'Source Code Pro', monospace;
      font-size: 13.5px; font-weight: 600;
      background: #eef3fc; color: var(--navy);
      border: 1px solid #cbd8f1;
      padding: 7px 12px; border-radius: 8px; cursor: pointer;
    }}
    .code-chip:hover {{ background: #dfe9fb; }}
    .sec-link {{
      font-size: 12px; font-weight: 700; color: var(--navy);
      background: #f3f6fb; border: 1px solid var(--border);
      padding: 6px 10px; border-radius: 8px; text-decoration: none;
    }}
    .sec-link:hover {{ background: #e8eef9; }}
    details {{ margin-top: 8px; font-size: 13px; color: var(--muted); }}
    summary {{ cursor: pointer; font-weight: 700; color: var(--ink); }}
    pre {{
      white-space: pre-wrap; word-break: break-word;
      background: #f8fafd; border: 1px solid var(--border);
      border-radius: 8px; padding: 10px; margin-top: 8px;
      font-family: inherit; font-size: 13px; color: var(--ink);
    }}
    .empty {{
      text-align: center; padding: 48px 20px; background: var(--card);
      border-radius: 14px; border: 1px dashed var(--border); color: var(--muted);
    }}
  </style>
</head>
<body>
  <header>
    <div class="brand">
      <div class="dot"></div>
      <div>
        <h1>Live VPS Inbox &middot; {html.escape(address)}</h1>
        <span>Read-only SSH Maildir viewer &middot; Auto-refreshes every 6s &middot; Click any verification link directly in Chrome</span>
      </div>
    </div>
    <div class="controls">
      <button class="btn btn-outline" id="refreshBtn" type="button">Refresh Now</button>
    </div>
  </header>
  <main>
    <div class="status-bar">
      <span id="metaInfo">Connecting to VPS Maildir over SSH...</span>
      <span id="lastSync"></span>
    </div>
    <div id="list"><div class="empty">Loading recent emails...</div></div>
  </main>
  <script>
    const API = {json.dumps(api_path)};
    function isSafeHttpUrl(raw) {{
      if (!raw) return false;
      try {{
        const u = new URL(raw);
        return u.protocol === 'https:' || u.protocol === 'http:';
      }} catch (_) {{
        return false;
      }}
    }}
    async function copyCode(btn, code) {{
      try {{
        await navigator.clipboard.writeText(code);
        const old = btn.textContent;
        btn.textContent = 'Copied: ' + code;
        setTimeout(() => {{ btn.textContent = old; }}, 1600);
      }} catch (_) {{}}
    }}
    function renderEmpty(box, text) {{
      box.replaceChildren();
      const div = document.createElement('div');
      div.className = 'empty';
      div.textContent = text;
      box.appendChild(div);
    }}
    async function loadMessages() {{
      const btn = document.getElementById('refreshBtn');
      btn.textContent = 'Syncing...';
      try {{
        const res = await fetch(API + '?t=' + Date.now());
        const data = await res.json();
        document.getElementById('lastSync').textContent = 'Updated ' + new Date().toLocaleTimeString();
        if (!data.ok) {{
          document.getElementById('metaInfo').textContent = 'Error: ' + (data.error || 'Maildir unavailable');
          return;
        }}
        document.getElementById('metaInfo').textContent =
          'Total messages in Maildir: ' + data.total_messages + ' (showing latest ' + data.items.length + ')';
        const box = document.getElementById('list');
        if (!data.items.length) {{
          renderEmpty(box, 'Inbox is currently empty — waiting for incoming verification emails...');
          return;
        }}
        const frag = document.createDocumentFragment();
        data.items.forEach((it) => {{
          const card = document.createElement('div');
          card.className = 'msg' + (it.is_fresh ? ' fresh' : '');

          const top = document.createElement('div');
          top.className = 'msg-top';
          const h2 = document.createElement('h2');
          h2.className = 'subj';
          if (it.is_fresh) {{
            const badge = document.createElement('span');
            badge.className = 'badge-new';
            badge.textContent = 'NEW';
            h2.appendChild(badge);
          }}
          h2.appendChild(document.createTextNode(it.subject || '(no subject)'));
          top.appendChild(h2);
          card.appendChild(top);

          const meta = document.createElement('div');
          meta.className = 'meta';
          const strong = document.createElement('strong');
          strong.textContent = 'From: ';
          meta.appendChild(strong);
          meta.appendChild(document.createTextNode((it.from || '') + ' · ' + (it.date || '')));
          card.appendChild(meta);

          const bar = document.createElement('div');
          bar.className = 'action-bar';
          if (isSafeHttpUrl(it.primary_url)) {{
            const a = document.createElement('a');
            a.className = 'btn btn-gold';
            a.href = it.primary_url;
            a.target = '_blank';
            a.rel = 'noopener noreferrer';
            a.textContent = 'Open Verification / Sign-In Link ↗';
            bar.appendChild(a);
          }}
          (it.action_urls || []).slice(1, 4).forEach((u, idx) => {{
            if (!isSafeHttpUrl(u)) return;
            const a = document.createElement('a');
            a.className = 'sec-link';
            a.href = u;
            a.target = '_blank';
            a.rel = 'noopener noreferrer';
            a.textContent = 'Alt Link #' + (idx + 2) + ' ↗';
            bar.appendChild(a);
          }});
          (it.codes || []).forEach((c) => {{
            const cb = document.createElement('button');
            cb.type = 'button';
            cb.className = 'code-chip';
            cb.textContent = 'Copy Code: ' + c;
            cb.addEventListener('click', () => copyCode(cb, c));
            bar.appendChild(cb);
          }});
          if (bar.childNodes.length > 0) {{
            card.appendChild(bar);
          }}

          const det = document.createElement('details');
          const sum = document.createElement('summary');
          sum.textContent = 'Preview message text';
          const pre = document.createElement('pre');
          pre.textContent = it.preview || '';
          det.appendChild(sum);
          det.appendChild(pre);
          card.appendChild(det);

          frag.appendChild(card);
        }});
        box.replaceChildren(frag);
      }} catch (err) {{
        document.getElementById('metaInfo').textContent = 'Connection paused (local server stopped or offline).';
      }} finally {{
        btn.textContent = 'Refresh Now';
      }}
    }}
    document.getElementById('refreshBtn').addEventListener('click', loadMessages);
    loadMessages();
    setInterval(loadMessages, 6000);
  </script>
</body>
</html>
"""


def cmd_web(args: argparse.Namespace, base_cmd: list[str], ssh_pass: str) -> int:
    domain = args.domain.strip().lower().rstrip("/")
    mailbox = args.mailbox.strip().lower()
    if "@" in mailbox:
        mailbox, domain = mailbox.split("@", 1)

    if not SAFE_DOMAIN_RE.match(domain) or not SAFE_LOCAL_RE.match(mailbox):
        print("ERROR: Invalid --domain or --mailbox value.", file=sys.stderr)
        return 2

    # Smoke-check SSH + Maildir once before daemonizing so errors surface immediately
    try:
        probe = fetch_maildir_messages(base_cmd, ssh_pass, domain, mailbox, last_n=3)
    except RuntimeError as e:
        print(f"ERROR: {e}", file=sys.stderr)
        return 1
    if not probe["ok"]:
        print(f"ERROR: Maildir for {mailbox}@{domain} not found on VPS.", file=sys.stderr)
        return 1

    if args.daemon and not getattr(args, "_internal_child", False):
        child_cmd = [
            sys.executable,
            os.path.abspath(__file__),
            "--env", args.env,
        ]
        if args.ssh:
            child_cmd.extend(["--ssh", args.ssh])
        if args.port:
            child_cmd.extend(["--port", str(args.port)])
        if args.key:
            child_cmd.extend(["--key", args.key])
        child_cmd.extend([
            "web",
            "--domain", domain,
            "--mailbox", mailbox,
            "--http-port", str(args.http_port),
            "--ttl", str(args.ttl),
            "--_internal-child",
        ])
        kwargs: dict = {
            "stdin": subprocess.DEVNULL,
            "stdout": subprocess.DEVNULL,
            "stderr": subprocess.DEVNULL,
        }
        if os.name == "nt":
            kwargs["creationflags"] = subprocess.CREATE_NEW_PROCESS_GROUP | subprocess.DETACHED_PROCESS
        else:
            kwargs["start_new_session"] = True
        subprocess.Popen(child_cmd, **kwargs)
        print(
            f"[vps_mail_ssh] Launched live Browser Webmail tab in Chrome for {mailbox}@{domain} "
            "(auto-refreshing every 6s over SSH; verification links & codes stay strictly in the browser, hidden from CLI stdout)."
        )
        return 0

    token = secrets.token_urlsafe(12)
    ui_path = f"/inbox/{token}"
    api_path = f"/api/{token}/messages"
    address = f"{mailbox}@{domain}"
    html_bytes = build_webmail_html(address, api_path).encode("utf-8")

    class WebHandler(BaseHTTPRequestHandler):
        def log_message(self, fmt: str, *log_args) -> None:
            return

        def do_GET(self) -> None:
            host_hdr = (self.headers.get("Host") or "").split(":", 1)[0].lower()
            if host_hdr not in ("127.0.0.1", "localhost"):
                self.send_response(403)
                self.end_headers()
                return
            parsed = urllib.parse.urlparse(self.path)
            if parsed.path == ui_path:
                self.send_response(200)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Referrer-Policy", "no-referrer")
                self.send_header("X-Frame-Options", "DENY")
                self.send_header("Content-Length", str(len(html_bytes)))
                self.end_headers()
                self.wfile.write(html_bytes)
                return
            if parsed.path == api_path:
                try:
                    data = fetch_maildir_messages(base_cmd, ssh_pass, domain, mailbox, last_n=15)
                except Exception as e:
                    data = {"ok": False, "error": str(e), "items": []}
                raw = json.dumps(data, ensure_ascii=False).encode("utf-8")
                self.send_response(200)
                self.send_header("Content-Type", "application/json; charset=utf-8")
                self.send_header("Cache-Control", "no-store")
                self.send_header("Referrer-Policy", "no-referrer")
                self.send_header("Content-Length", str(len(raw)))
                self.end_headers()
                self.wfile.write(raw)
                return
            self.send_response(404)
            self.end_headers()

    bind_port = args.http_port
    try:
        server = HTTPServer(("127.0.0.1", bind_port), WebHandler)
    except OSError:
        server = HTTPServer(("127.0.0.1", 0), WebHandler)
    actual_port = server.server_address[1]
    url = f"http://127.0.0.1:{actual_port}{ui_path}"

    srv_thread = threading.Thread(target=server.serve_forever, daemon=True)
    srv_thread.start()

    try:
        webbrowser.open(url, new=2)
    except Exception:
        pass

    if not getattr(args, "_internal_child", False):
        print(
            f"[vps_mail_ssh] Live Browser Webmail open in Chrome for {address} "
            "(tokens hidden from CLI stdout; press Ctrl+C to stop)."
        )

    try:
        time.sleep(max(30, args.ttl))
    except KeyboardInterrupt:
        pass
    finally:
        server.shutdown()
        server.server_close()
    return 0


def main() -> int:
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--env", default=argparse.SUPPRESS, help="Optional path to gitignored .env.ssh file (default: ./.env.ssh)")
    common.add_argument("--ssh", default=argparse.SUPPRESS, help="SSH target 'user@host' or ~/.ssh/config host alias")
    common.add_argument("--port", type=int, default=argparse.SUPPRESS, help="Optional SSH port (default: 22)")
    common.add_argument("--key", default=argparse.SUPPRESS, help="Optional path to SSH private key")

    parser = argparse.ArgumentParser(
        description="Discover VPS mailboxes over SSH, open a live Chrome Webmail tab, or read Maildir.",
        parents=[common],
    )
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_list = sub.add_parser("list", parents=[common], help="Check DNS MX and list all existing mailboxes & forwarders for a domain on the VPS")
    p_list.add_argument("--domain", required=True, help="Target domain (e.g. example.com)")

    p_web = sub.add_parser("web", parents=[common], help="Open a passwordless, live auto-refreshing Browser Webmail tab in Chrome over SSH")
    p_web.add_argument("--domain", required=True, help="Target domain (e.g. example.com)")
    p_web.add_argument("--mailbox", required=True, help="Local mailbox part or full email (e.g. 'info' or 'info@example.com')")
    p_web.add_argument("--http-port", type=int, default=8787, help="Localhost port for the browser tab (default: 8787)")
    p_web.add_argument("--ttl", type=int, default=7200, help="Auto-shutdown timeout in seconds (default: 7200 = 2h)")
    p_web.add_argument("--daemon", action="store_true", help="Run detached in background and return immediately")
    p_web.add_argument("--_internal-child", dest="_internal_child", action="store_true", help=argparse.SUPPRESS)

    p_read = sub.add_parser("read", parents=[common], help="Read recent emails & extract OTP codes/links directly from VPS Maildir over SSH")
    p_read.add_argument("--domain", required=True, help="Target domain (e.g. example.com)")
    p_read.add_argument("--mailbox", required=True, help="Local mailbox part or full email (e.g. 'info' or 'info@example.com')")
    p_read.add_argument("keyword", nargs="?", default="", help="Optional sender/subject/body keyword filter (e.g. 'substack')")
    p_read.add_argument("--last", type=int, default=12, help="Number of recent messages to inspect (default: 12)")
    p_read.add_argument("--wait", type=int, default=0, help="Poll Maildir up to N seconds until a matching email arrives")
    p_read.add_argument("--poll", type=int, default=5, help="Polling interval in seconds when --wait is used (default: 5)")

    args = parser.parse_args()
    if not hasattr(args, "env"):
        args.env = ".env.ssh"
    if not hasattr(args, "ssh"):
        args.ssh = ""
    if not hasattr(args, "port"):
        args.port = 0
    if not hasattr(args, "key"):
        args.key = ""
    file_env = load_env_file(args.env)
    base_cmd, ssh_target, ssh_pass = build_ssh_config(args, file_env)

    if args.cmd == "list":
        return cmd_list(args, base_cmd, ssh_target, ssh_pass)
    if args.cmd == "web":
        return cmd_web(args, base_cmd, ssh_pass)
    return cmd_read(args, base_cmd, ssh_pass)


if __name__ == "__main__":
    raise SystemExit(main())
