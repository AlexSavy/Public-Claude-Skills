#!/usr/bin/env python3
"""
Portable IMAP inbox reader for extracting verification OTP codes AND magic sign-in / activation links.
Reads credentials from --env <path> or .env.mail in the current directory (or env vars).
Never hardcode credentials in this script.

Features:
  - Built-in --wait polling (waits up to N seconds for newly sent confirmation/magic-link emails)
  - Automatic HTML unescaping (&amp; -> &) so magic sign-in URLs never fail with invalid token
  - Filters out static email assets (.png, .css, fonts, w3.org) and ranks ACTION_URLS first

Usage:
  python check_inbox.py                                     # List latest 10 emails
  python check_inbox.py substack --wait 45 --env .env.mail  # Poll up to 45s for Substack magic link / OTP
  python check_inbox.py medium --wait 30                    # Extract Medium magic sign-in URL
"""

import argparse
import email
from email.header import decode_header
import html
import imaplib
import os
import re
import ssl
import sys
import time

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
    # Extract href="..." attributes first (most reliable for magic-link buttons), then bare URLs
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


def scan_once(host: str, port: int, user: str, password: str, filt: str, last_n: int) -> int:
    ctx = ssl.create_default_context()
    matches = 0
    with imaplib.IMAP4_SSL(host, port, ssl_context=ctx) as m:
        m.login(user, password)
        m.select("INBOX")
        _, data = m.search(None, "ALL")
        ids = data[0].split()
        if not filt:
            print("TOTAL EMAILS:", len(ids))
        for msg_id in reversed(ids[-last_n:]):
            _, raw = m.fetch(msg_id, "(RFC822)")
            msg = email.message_from_bytes(raw[0][1])
            frm = decode_mime_words(str(msg.get("From", "")))
            subj = decode_mime_words(str(msg.get("Subject", "")))
            dt = str(msg.get("Date", ""))

            body = ""
            if msg.is_multipart():
                for part in msg.walk():
                    if part.get_content_type() in ("text/plain", "text/html"):
                        payload = part.get_payload(decode=True)
                        if payload:
                            body += payload.decode(errors="ignore") + "\n"
            else:
                payload = msg.get_payload(decode=True)
                if payload:
                    body = payload.decode(errors="ignore")

            if not filt:
                print(f"--- #{msg_id.decode()} | DATE: {dt} | FROM: {frm} | SUBJ: {subj}")
                continue

            if filt in frm.lower() or filt in subj.lower() or filt in body.lower():
                matches += 1
                print(f"=== MATCH #{msg_id.decode()} | DATE: {dt} | FROM: {frm} | SUBJ: {subj}")
                action_urls, other_urls, num_codes, alphanum_codes, clean_text = extract_urls_and_codes(subj, body)
                if action_urls:
                    print("  PRIMARY_ACTION_OR_MAGIC_URL:", action_urls[0])
                print("  ACTION_URLS:", action_urls[:10])
                print("  OTHER_URLS:", other_urls[:8])
                print("  NUMERIC_CODES:", num_codes[:10])
                print("  ALPHANUM_CODES:", alphanum_codes[:10])
                print("  TEXT:", clean_text[:600])
    return matches


def main() -> int:
    parser = argparse.ArgumentParser(description="Read verification codes and magic sign-in links from IMAP inbox.")
    parser.add_argument("keyword", nargs="?", default="", help="Optional case-insensitive sender/subject/body filter (e.g. 'substack')")
    parser.add_argument("--env", default=".env.mail", help="Path to .env.mail file (default: ./.env.mail)")
    parser.add_argument("--last", type=int, default=12, help="Number of recent emails to inspect (default: 12)")
    parser.add_argument("--wait", type=int, default=0, help="Poll inbox up to N seconds until a matching email arrives (e.g. --wait 45)")
    parser.add_argument("--poll", type=int, default=5, help="Polling interval in seconds when --wait is used (default: 5)")
    args = parser.parse_args()

    file_env = load_env_file(args.env)
    host = os.environ.get("IMAP_HOST") or file_env.get("IMAP_HOST")
    port = int(os.environ.get("IMAP_PORT") or file_env.get("IMAP_PORT") or "993")
    user = os.environ.get("IMAP_USER") or file_env.get("IMAP_USER") or os.environ.get("MAIL_USER") or file_env.get("MAIL_USER")
    password = os.environ.get("IMAP_PASS") or file_env.get("IMAP_PASS") or os.environ.get("MAIL_PASS") or file_env.get("MAIL_PASS")

    if not host or not user or not password:
        print(
            "ERROR: Missing IMAP credentials. Set IMAP_HOST, IMAP_USER, IMAP_PASS in .env.mail "
            "(copy from templates/env.mail.example) or environment variables.",
            file=sys.stderr,
        )
        return 2

    filt = args.keyword.lower().strip()
    deadline = time.time() + max(0, args.wait)
    while True:
        matches = scan_once(host, port, user, password, filt, args.last)
        if not filt or matches > 0 or time.time() >= deadline:
            if filt and matches == 0:
                print(f"NO_MATCH: No email matching '{filt}' found within wait window.")
            return 0
        time.sleep(max(2, args.poll))


if __name__ == "__main__":
    raise SystemExit(main())
