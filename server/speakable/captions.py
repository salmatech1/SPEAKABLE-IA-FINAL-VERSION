"""Keeps only the new words of the Meet captions.

The page sends what it currently shows; a sentence is complete when its text
stops changing. Meet completes and corrects sentences and drops their beginning
when they get long.
"""
import re
import time

SELF = re.compile(r"^(you|vous|vos|tú|tu|du|sie|tu stesso|você|jij|أنت)$", re.IGNORECASE)
SETTLE_SECONDS = 1.3


def _plain(word):
    return "".join(c for c in word.lower() if c.isalnum() or c == "'")


def new_words(sent, text):
    """The words of `text` that follow what was already sent."""
    words = text.split()
    if not sent:
        return " ".join(words)
    before = [_plain(w) for w in sent.split()]
    now = [_plain(w) for w in words]
    for size in range(min(5, len(before)), 0, -1):
        tail = before[-size:]
        for start in range(len(now) - size, -1, -1):
            if now[start:start + size] == tail:
                return " ".join(words[start + size:])
    return " ".join(words)


class CaptionTracker:
    def __init__(self, clock=time.monotonic):
        self.clock = clock
        self.items = {}

    def update(self, items):
        """items: [{id, speaker, text}] -> (finished sentences, sentence in progress)."""
        now = self.clock()
        finals, partial = [], ""
        for item in items:
            speaker, text = str(item.get("speaker", "")), str(item.get("text", ""))
            if not text or SELF.match(speaker):
                continue
            entry = self.items.setdefault(item["id"], {"text": "", "changed": now, "sent": ""})
            if text != entry["text"]:
                entry["text"], entry["changed"] = text, now
            fresh = new_words(entry["sent"], text)
            if not fresh:
                continue
            if now - entry["changed"] >= SETTLE_SECONDS:
                entry["sent"] = text
                finals.append({"speaker": speaker, "text": fresh})
            else:
                partial = fresh
        return finals, partial
