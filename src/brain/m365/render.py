"""Graph-Objekte → lesbarer Text/Markdown. HTML raus, Safelinks auflösen, Tracking entfernen."""

from __future__ import annotations

import re
import urllib.parse
from html import unescape
from html.parser import HTMLParser

BLOCK_TAGS = {"p", "div", "br", "li", "tr", "h1", "h2", "h3", "h4", "table", "ul", "ol"}
SKIP_TAGS = {"style", "script", "head", "title"}
TRACKING_PARAMS = re.compile(r"^(utm_\w+|mc_cid|mc_eid|fbclid|gclid|data|sdata|reserved)$", re.I)
URL_RE = re.compile(r"https?://[^\s<>\"')\]]+")
EMAIL_RE = re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+")


class _Text(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.out: list[str] = []
        self.skip = 0
        self._href: str | None = None

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag in SKIP_TAGS:
            self.skip += 1
        elif tag in BLOCK_TAGS:
            self.out.append("\n- " if tag == "li" else "\n")
        elif tag == "a":
            href = dict(attrs).get("href") or ""
            if href.startswith("http"):
                self._href = href  # Link-Text folgt, URL in handle_endtag

    def handle_endtag(self, tag: str) -> None:
        if tag in SKIP_TAGS:
            self.skip = max(0, self.skip - 1)
        elif tag == "a" and self._href:
            self.out.append(f" ({self._href})")
            self._href = None
        elif tag in BLOCK_TAGS:
            self.out.append("\n")

    def handle_data(self, data: str) -> None:
        if not self.skip:
            self.out.append(data)


def html_to_text(html: str) -> str:
    parser = _Text()
    parser.feed(html or "")
    text = unescape("".join(parser.out)).replace("\xa0", " ")
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r" *\n *", "\n", text)
    return clean_links(re.sub(r"\n{3,}", "\n\n", text).strip())


def unsafelink(url: str) -> str:
    """Outlook-Safelinks auf die Ziel-URL reduzieren, Tracking-Parameter entfernen."""
    parsed = urllib.parse.urlsplit(url)
    if parsed.netloc.endswith("safelinks.protection.outlook.com"):
        target = urllib.parse.parse_qs(parsed.query).get("url", [""])[0]
        if target:
            parsed = urllib.parse.urlsplit(target)
    query = [
        (k, v)
        for k, v in urllib.parse.parse_qsl(parsed.query, keep_blank_values=True)
        if not TRACKING_PARAMS.match(k)
    ]
    return urllib.parse.urlunsplit(parsed._replace(query=urllib.parse.urlencode(query)))


def clean_links(text: str) -> str:
    return URL_RE.sub(lambda m: unsafelink(m.group(0)), text)


def strip_emails(text: str) -> str:
    return EMAIL_RE.sub("[E-Mail entfernt]", text)


def body_text(body: dict | None) -> str:
    body = body or {}
    content = body.get("content") or ""
    text = html_to_text(content) if body.get("contentType", "").lower() == "html" else content
    return strip_emails(clean_links(text.strip()))


def person(entry: dict | None) -> str:
    """'from'/'sender' aus Mail oder Chat → Anzeigename (ohne E-Mail-Adresse)."""
    entry = entry or {}
    inner = entry.get("emailAddress") or entry.get("user") or entry.get("application") or {}
    return inner.get("name") or inner.get("displayName") or "unbekannt"


def mail_summary(m: dict) -> dict:
    return {
        "id": m.get("id", ""),
        "datum": (m.get("receivedDateTime") or "")[:16].replace("T", " "),
        "von": person(m.get("from")),
        "betreff": m.get("subject") or "(ohne Betreff)",
        "vorschau": strip_emails(clean_links((m.get("bodyPreview") or "").strip()))[:200],
    }


def mail_markdown(m: dict) -> str:
    s = mail_summary(m)
    an = ", ".join(person(r) for r in m.get("toRecipients", []))
    lines = [
        f"# {s['betreff']}",
        "",
        "- Quelle: Outlook-Mail",
        f"- Von: {s['von']}",
        *([f"- An: {an}"] if an else []),
        f"- Datum: {s['datum']}",
        *([f"- Link: {m['webLink']}"] if m.get("webLink") else []),
        f"<!-- m365:{s['id']} -->",
        "",
        body_text(m.get("body")) or s["vorschau"],
    ]
    return "\n".join(lines)


def chat_title(chat: dict) -> str:
    if chat.get("topic"):
        return chat["topic"]
    names = [m.get("displayName") for m in chat.get("members", []) if m.get("displayName")]
    return ", ".join(names[:4]) or chat.get("chatType", "Chat")


def message_line(msg: dict) -> str:
    when = (msg.get("createdDateTime") or "")[:16].replace("T", " ")
    text = body_text(msg.get("body")).replace("\n", " ")
    return f"- **{person(msg.get('from'))}** ({when}): {text}"


def chat_markdown(title: str, messages: list[dict], source: str, ref: str) -> str:
    lines = [f"# {title}", "", f"- Quelle: {source}", f"<!-- m365:{ref} -->", ""]
    lines += [message_line(m) for m in messages if m.get("messageType", "message") == "message"]
    return "\n".join(lines)
