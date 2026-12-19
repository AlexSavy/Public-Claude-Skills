#!/usr/bin/env python3
"""
Portable VPS SSH Mailbox Discovery & Direct Maildir OTP/Link Extractor.
Pure Python 3 standard library + system OpenSSH (`ssh`) — works on Windows, macOS, and Linux.

When the user provides SSH access to their VPS (via SSH key, ~/.ssh/config host alias, or .env.ssh),
this helper allows the agent to:
  1) `list`: Check live DNS MX routing for <domain>, discover all existing mailboxes & forwarders/aliases
     for <domain> on the VPS (supports Exim/Dovecot, Postfix/Dovecot, cPanel, Webuzo, HestiaCP/VestaCP,
     Plesk, CyberPanel, and generic /home/*/mail or /var/vmail Maildirs), so the user can pick which
     email address to use (or ask the agent to create one).
  2) `read`: Read the latest incoming verification emails directly from the selected mailbox's Maildir
     (`new/` and `cur/`) over SSH — extracting OTP codes and unescaped activation URLs with ZERO IMAP
     password or port-993 setup required.

Never hardcode server IPs, SSH keys, or credentials in this script.

Usage:
  python vps_mail_ssh.py list --domain example.com [--ssh root@203.0.113.10] [--env .env.ssh]
  python vps_mail_ssh.py read --domain example.com --mailbox info [keyword] [--last 10] [--env .env.ssh]
"""

import argparse
import email
from email.header import decode_header
import html
import json
import os
import re
import shutil
import socket
import subprocess
import sys
import time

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


def lookup_mx(domain: str) -> list[str]:
    mx_hosts: list[str] = []
    nslookup = shutil.which("nslookup")
    dig = shutil.which("dig")
    try:
        if dig:
            out = subprocess.check_output(
                [dig, "+short", "MX", domain],
                stderr=subprocess.DEVNULL,
                timeout=8,
            ).decode("utf-8", "ignore")
            for line in out.splitlines():
                parts = line.strip().split()
                if parts:
                    mx_hosts.append(parts[-1].rstrip(".").lower())
        elif nslookup:
            out = subprocess.check_output(
                [nslookup, "-type=MX", domain],
                stderr=subprocess.DEVNULL,
                timeout=8,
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


def build_ssh_cmd(args: argparse.Namespace, file_env: dict[str, str]) -> tuple[list[str], str]:
    ssh_bin = shutil.which("ssh")
    if not ssh_bin:
        print("ERROR: OpenSSH 'ssh' client not found in PATH.", file=sys.stderr)
        raise SystemExit(2)

    target = args.ssh or os.environ.get("SSH_TARGET") or file_env.get("SSH_TARGET") or ""
    port = str(args.port or os.environ.get("SSH_PORT") or file_env.get("SSH_PORT") or "22")
    key = args.key or os.environ.get("SSH_KEY") or file_env.get("SSH_KEY") or ""

    if not target or "REPLACE_WITH" in target:
        print(
            "ERROR: Missing SSH target. Pass --ssh user@host (or ~/.ssh/config alias) or set SSH_TARGET in .env.ssh.",
            file=sys.stderr,
        )
        raise SystemExit(2)

    cmd = [
        ssh_bin,
        "-o", "BatchMode=yes",
        "-o", "ConnectTimeout=10",
        "-p", port,
    ]
    if key and "REPLACE_WITH" not in key:
        cmd.extend(["-i", os.path.expanduser(key)])
    cmd.append(target)
    return cmd, target


def run_ssh(base_cmd: list[str], remote_py: str, timeout: int = 25) -> bytes:
    # Pipe Python script via stdin (`python3 -`) so quoting works identically from Windows PowerShell & Unix bash.
    proc = subprocess.run(
        base_cmd + ["python3 -"],
        input=remote_py.encode("utf-8"),
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        timeout=timeout,
    )
    if proc.returncode != 0:
        err = proc.stderr.decode("utf-8", "ignore").strip()
        print(f"ERROR: SSH command failed (exit {proc.returncode}): {err}", file=sys.stderr)
        raise SystemExit(1)
    return proc.stdout


def cmd_list(args: argparse.Namespace, base_cmd: list[str], ssh_target: str) -> int:
    domain = args.domain.strip().lower().rstrip("/")
    if not SAFE_DOMAIN_RE.match(domain):
        print(f"ERROR: Invalid domain '{domain}'.", file=sys.stderr)
        return 2

    remote_script = f"""
import glob, json, os, socket, subprocess, urllib.request

domain = {json.dumps(domain)}
mailboxes = {{}}
aliases = []

# Candidate Maildir patterns across cPanel, Webuzo, Hestia/Vesta, Plesk, Postfix/Dovecot, CyberPanel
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

# Also check doveadm if installed
try:
    out = subprocess.check_output(["doveadm", "user", f"*@{{domain}}"], stderr=subprocess.DEVNULL, timeout=5).decode("utf-8", "ignore")
    for line in out.splitlines():
        addr = line.strip().lower()
        if addr.endswith("@" + domain) and addr not in mailboxes:
            local = addr.split("@", 1)[0]
            mailboxes[addr] = {{"email": addr, "local_part": local, "maildir": "(dovecot-managed)", "messages": None}}
except Exception:
    pass

# Check common alias / forwarder files (Exim / Webuzo / cPanel / Postfix)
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

# Detect server public IPv4 (via local interfaces)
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
    raw = run_ssh(base_cmd, remote_script)
    data = json.loads(raw.decode("utf-8", "ignore"))

    mx_hosts = lookup_mx(domain)
    mx_ips: set[str] = set()
    for h in mx_hosts:
        mx_ips |= resolve_ips(h)

    vps_ips = set(data.get("vps_public_ips") or [])
    host_part = ssh_target.split("@")[-1]
    vps_ips |= resolve_ips(host_part)

    external_mx_providers = ("google.com", "googlemail.com", "outlook.com", "protection.outlook.com", "zoho.", "cloudflare.net", "protonmail.ch", "yahoodns.net")
    is_external_provider = any(any(p in h for p in external_mx_providers) for h in mx_hosts)
    mx_matches_vps = bool(mx_ips & vps_ips) if (mx_ips and vps_ips) else (not is_external_provider and bool(mx_hosts))

    data["dns_mx_hosts"] = mx_hosts
    data["mx_points_to_this_vps"] = mx_matches_vps and not is_external_provider
    if is_external_provider:
        data["routing_warning"] = (
            f"DNS MX for {domain} points to external provider ({', '.join(mx_hosts)}), NOT this VPS. "
            "Incoming verification emails will arrive at that external mail provider rather than local VPS Maildirs."
        )
    elif not data["mailboxes"]:
        data["note"] = (
            f"No existing mailboxes found for {domain} on this VPS yet. "
            "Ask the user if they want you to create one (e.g., info@" + domain + ") or use another email."
        )

    print(json.dumps(data, indent=2))
    return 0


def cmd_read(args: argparse.Namespace, base_cmd: list[str]) -> int:
    domain = args.domain.strip().lower().rstrip("/")
    mailbox = args.mailbox.strip().lower()
    if "@" in mailbox:
        mailbox, domain = mailbox.split("@", 1)

    if not SAFE_DOMAIN_RE.match(domain) or not SAFE_LOCAL_RE.match(mailbox):
        print("ERROR: Invalid --domain or --mailbox value.", file=sys.stderr)
        return 2

    last_n = max(1, min(50, args.last))
    remote_script = f"""
import base64, glob, json, os

domain = {json.dumps(domain)}
local = {json.dumps(mailbox)}
last_n = {last_n}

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
    import base64

    filt = (args.keyword or "").lower().strip()
    deadline = time.time() + max(0, args.wait)

    while True:
        raw = run_ssh(base_cmd, remote_script)
        payload = json.loads(raw.decode("utf-8", "ignore"))
        if not payload.get("maildir"):
            print(f"ERROR: Maildir for {mailbox}@{domain} not found on VPS.", file=sys.stderr)
            return 1

        matches = 0
        if not filt:
            print(f"MAILDIR: {payload['maildir']} | TOTAL EMAILS: {payload['total_messages']}")
        for idx, item in enumerate(reversed(payload.get("messages") or []), 1):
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

            if not filt:
                print(f"--- #{idx} | DATE: {dt} | FROM: {frm} | SUBJ: {subj}")
                continue

            if filt in frm.lower() or filt in subj.lower() or filt in body.lower():
                matches += 1
                print(f"=== MATCH #{idx} | DATE: {dt} | FROM: {frm} | SUBJ: {subj}")
                href_urls = re.findall(r'href=["\'](https?://[^"\']+)["\']', body, re.I)
                bare_urls = re.findall(r'https?://[^\s<>"\']+', body)
                cleaned = [
                    html.unescape(u).strip().rstrip(").;,\"'")
                    for u in (href_urls + bare_urls)
                ]
                dedup_urls = list(dict.fromkeys(u for u in cleaned if u and not NOISE_URL_PAT.search(u)))
                action_urls = [u for u in dedup_urls if ACTION_URL_PAT.search(u)]
                other_urls = [u for u in dedup_urls if u not in action_urls]
                plain_body = html.unescape(re.sub(r"<style[^>]*>.*?</style>", " ", body, flags=re.I | re.S))
                plain_body = re.sub(r"<[^>]+>", " ", plain_body)
                codes = re.findall(r"\b[A-Z0-9]{5,8}\b", subj + " " + plain_body)
                num_codes = list(dict.fromkeys(re.findall(r"\b\d{5,8}\b", subj + " " + plain_body)))
                alphanum_codes = list(dict.fromkeys(c for c in codes if any(ch.isdigit() for ch in c)))
                clean_text = re.sub(r"\s+", " ", plain_body).strip()
                if action_urls:
                    print("  PRIMARY_ACTION_OR_MAGIC_URL:", action_urls[0])
                print("  ACTION_URLS:", action_urls[:10])
                print("  OTHER_URLS:", other_urls[:8])
                print("  NUMERIC_CODES:", num_codes[:10])
                print("  ALPHANUM_CODES:", alphanum_codes[:10])
                print("  TEXT:", clean_text[:600])

        if not filt or matches > 0 or time.time() >= deadline:
            if filt and matches == 0:
                print(f"NO_MATCH: No email matching '{filt}' found within wait window.")
            return 0
        time.sleep(max(2, args.poll))
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Discover VPS domain mailboxes over SSH and read OTP/activation emails directly from Maildir.")
    parser.add_argument("--env", default=".env.ssh", help="Optional path to gitignored .env.ssh file (default: ./.env.ssh)")
    parser.add_argument("--ssh", default="", help="SSH target 'user@host' or ~/.ssh/config host alias")
    parser.add_argument("--port", type=int, default=0, help="Optional SSH port (default: 22)")
    parser.add_argument("--key", default="", help="Optional path to SSH private key")

    sub = parser.add_subparsers(dest="cmd", required=True)

    p_list = sub.add_parser("list", help="Check DNS MX and list all existing mailboxes & forwarders for a domain on the VPS")
    p_list.add_argument("--domain", required=True, help="Target domain (e.g. example.com)")

    p_read = sub.add_parser("read", help="Read recent emails & extract OTP codes/links directly from VPS Maildir over SSH")
    p_read.add_argument("--domain", required=True, help="Target domain (e.g. example.com)")
    p_read.add_argument("--mailbox", required=True, help="Local mailbox part or full email (e.g. 'info' or 'info@example.com')")
    p_read.add_argument("keyword", nargs="?", default="", help="Optional sender/subject/body keyword filter (e.g. 'substack')")
    p_read.add_argument("--last", type=int, default=12, help="Number of recent messages to inspect (default: 12)")
    p_read.add_argument("--wait", type=int, default=0, help="Poll Maildir up to N seconds until a matching email arrives (e.g. --wait 45)")
    p_read.add_argument("--poll", type=int, default=5, help="Polling interval in seconds when --wait is used (default: 5)")

    args = parser.parse_args()
    file_env = load_env_file(args.env)
    base_cmd, ssh_target = build_ssh_cmd(args, file_env)

    if args.cmd == "list":
        return cmd_list(args, base_cmd, ssh_target)
    return cmd_read(args, base_cmd)


if __name__ == "__main__":
    raise SystemExit(main())
