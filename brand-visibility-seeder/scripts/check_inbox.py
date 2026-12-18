#!/usr/bin/env python3
"""
Portable IMAP inbox reader for extracting verification codes & activation links.
Reads credentials from --env <path> or .env.mail in the current directory (or env vars).
Never hardcode credentials in this script.

Usage:
  python check_inbox.py                          # List latest 10 emails
  python check_inbox.py substack                 # Extract OTP codes & URLs matching 'substack'
  python check_inbox.py beehiiv --env .env.mail  # Explicit .env.mail path
  python check_inbox.py notion --last 15         # Scan last 15 messages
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


def main() -> int:
    parser = argparse.ArgumentParser(description="Read verification codes and links from IMAP inbox.")
    parser.add_argument("keyword", nargs="?", default="", help="Optional case-insensitive sender/subject filter")
    parser.add_argument("--env", default=".env.mail", help="Path to .env.mail file (default: ./.env.mail)")
    parser.add_argument("--last", type=int, default=10, help="Number of recent emails to inspect (default: 10)")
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
    ctx = ssl.create_default_context()
    with imaplib.IMAP4_SSL(host, port, ssl_context=ctx) as m:
        m.login(user, password)
        m.select("INBOX")
        _, data = m.search(None, "ALL")
        ids = data[0].split()
        print("TOTAL EMAILS:", len(ids))
        for msg_id in ids[-args.last :]:
            _, raw = m.fetch(msg_id, "(RFC822)")
            msg = email.message_from_bytes(raw[0][1])
            frm = decode_mime_words(str(msg.get("From", "")))
            subj = decode_mime_words(str(msg.get("Subject", "")))
            print(f"--- #{msg_id.decode()} | FROM: {frm} | SUBJ: {subj}")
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
            if filt and (filt in frm.lower() or filt in subj.lower() or filt in body.lower()):
                raw_urls = re.findall(r'https?://[^\s<>"\']+', body)
                urls = list(dict.fromkeys(html.unescape(u).rstrip(").;,") for u in raw_urls))
                plain_body = html.unescape(re.sub(r"<[^>]+>", " ", body))
                codes = re.findall(r"\b[A-Z0-9]{5,8}\b", subj + " " + plain_body)
                num_codes = re.findall(r"\b\d{5,8}\b", subj + " " + plain_body)
                print("  URLS:", urls[:12])
                print("  NUMERIC_CODES:", num_codes[:10])
                print("  ALPHANUM_CODES:", [c for c in codes if any(ch.isdigit() for ch in c)][:10])
                clean_text = re.sub(r"\s+", " ", plain_body).strip()
                print("  TEXT:", clean_text[:600])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
