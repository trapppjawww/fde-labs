"""Write and read a small mbox of fictional messages (stdlib mailbox + email)."""

from __future__ import annotations

from email.message import EmailMessage
from email.utils import formatdate, make_msgid
from mailbox import mbox
from pathlib import Path



def _plain_body(msg) -> str:
    if msg.is_multipart():
        for part in msg.walk():
            if part.get_content_type() == "text/plain" and not part.is_multipart():
                return _decode_payload(part)
        return ""
    return _decode_payload(msg)


def _decode_payload(part) -> str:
    payload = part.get_payload(decode=True)
    charset = part.get_content_charset() or "utf-8"
    if isinstance(payload, bytes):
        return payload.decode(charset, "replace")
    if isinstance(payload, str):
        return payload
    return ""


def write_mbox(path: Path, messages: list[dict]) -> Path:
    """Each message is {from, to, subject, date, body} with optional cc."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists():
        path.unlink()
    box = mbox(str(path))
    box.lock()
    try:
        for item in messages:
            msg = EmailMessage()
            msg["From"] = item["from"]
            msg["To"] = item["to"]
            if item.get("cc"):
                msg["Cc"] = item["cc"]
            msg["Subject"] = item["subject"]
            msg["Date"] = item.get("date") or formatdate()
            msg["Message-ID"] = item.get("message_id") or make_msgid(domain="inkwell.example")
            msg.set_content(item["body"])
            box.add(msg)
        box.flush()
    finally:
        box.unlock()
        box.close()
    return path


def read_mbox(path: Path) -> list[dict]:
    path = Path(path)
    box = mbox(str(path))
    out = []
    try:
        for msg in box:
            text = _plain_body(msg)
            out.append(
                {
                    "from": str(msg.get("From") or ""),
                    "to": str(msg.get("To") or ""),
                    "cc": str(msg.get("Cc") or ""),
                    "subject": str(msg.get("Subject") or ""),
                    "date": str(msg.get("Date") or ""),
                    "body": text,
                }
            )
    finally:
        box.close()
    return out
