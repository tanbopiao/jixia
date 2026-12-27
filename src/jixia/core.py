"""jixia core: content records, quality gate, append-only ledger.

Pipeline: draft -> gate (quality adjudication) -> append-only ledger.
Zero third-party dependencies; standard library only.
"""
from __future__ import annotations

import hashlib
import json
import time
import uuid
from dataclasses import dataclass, field
from typing import List, Optional

DRAFT = "draft"
PUBLISHED = "published"
REJECTED = "rejected"


@dataclass
class ContentRecord:
    """A single piece of content moving through the publish pipeline."""

    title: str
    body: str
    author: str
    tags: List[str] = field(default_factory=list)
    content_id: str = ""
    created_at: float = 0.0
    status: str = DRAFT
    verdict: str = ""

    def __post_init__(self):
        if not self.content_id:
            self.content_id = uuid.uuid4().hex[:16]
        if not self.created_at:
            self.created_at = time.time()

    def digest(self) -> str:
        payload = json.dumps(
            {
                "content_id": self.content_id,
                "title": self.title,
                "body": self.body,
                "author": self.author,
                "tags": self.tags,
            },
            ensure_ascii=False,
            sort_keys=True,
        )
        return hashlib.sha256(payload.encode("utf-8")).hexdigest()


@dataclass
class Verdict:
    approved: bool
    reason: str


class Gate:
    """Quality gate interface. Subclass and override :meth:`adjudicate`."""

    def adjudicate(self, record: ContentRecord) -> Verdict:  # pragma: no cover
        raise NotImplementedError


class RuleGate(Gate):
    """Deterministic rule-based gate: length bounds, banned words, required tags."""

    def __init__(
        self,
        min_body_len: int = 1,
        max_body_len: int = 100000,
        banned_words: Optional[List[str]] = None,
        required_tags: Optional[List[str]] = None,
    ):
        self.min_body_len = min_body_len
        self.max_body_len = max_body_len
        self.banned_words = list(banned_words or [])
        self.required_tags = list(required_tags or [])

    def adjudicate(self, record: ContentRecord) -> Verdict:
        if not record.title.strip():
            return Verdict(False, "title is empty")
        if len(record.body) < self.min_body_len:
            return Verdict(False, "body shorter than minimum length")
        if len(record.body) > self.max_body_len:
            return Verdict(False, "body longer than maximum length")
        for word in self.banned_words:
            if word and word in record.body:
                return Verdict(False, "body contains banned word")
        missing = [t for t in self.required_tags if t not in record.tags]
        if missing:
            return Verdict(False, "missing required tags: " + ",".join(missing))
        return Verdict(True, "all rules passed")


class Ledger:
    """Append-only publish ledger with a sha256 hash chain.

    Each entry records the previous entry's hash, so any tampering with
    history is detected by :meth:`verify`.
    """

    def __init__(self, path: Optional[str] = None):
        self.path = path
        self.entries: List[dict] = []
        if path:
            self._load()

    def _load(self):
        try:
            with open(self.path, "r", encoding="utf-8") as fh:
                for line in fh:
                    line = line.strip()
                    if line:
                        self.entries.append(json.loads(line))
        except FileNotFoundError:
            self.entries = []

    def append(self, record: ContentRecord) -> dict:
        prev_hash = self.entries[-1]["entry_hash"] if self.entries else "GENESIS"
        entry = {
            "content_id": record.content_id,
            "title": record.title,
            "author": record.author,
            "digest": record.digest(),
            "published_at": time.time(),
            "prev_hash": prev_hash,
        }
        entry["entry_hash"] = hashlib.sha256(
            json.dumps(entry, ensure_ascii=False, sort_keys=True).encode("utf-8")
        ).hexdigest()
        self.entries.append(entry)
        if self.path:
            with open(self.path, "a", encoding="utf-8") as fh:
                fh.write(json.dumps(entry, ensure_ascii=False, sort_keys=True) + "\n")
        return entry

    def verify(self) -> bool:
        prev = "GENESIS"
        for entry in self.entries:
            expected = hashlib.sha256(
                json.dumps(
                    {k: v for k, v in entry.items() if k != "entry_hash"},
                    ensure_ascii=False,
                    sort_keys=True,
                ).encode("utf-8")
            ).hexdigest()
            if entry.get("prev_hash") != prev or entry.get("entry_hash") != expected:
                return False
            prev = entry["entry_hash"]
        return True


def publish(record: ContentRecord, gate: Gate, ledger: Ledger) -> Verdict:
    """Adjudicate a record; on approval, append it to the ledger."""
    verdict = gate.adjudicate(record)
    record.verdict = verdict.reason
    if verdict.approved:
        record.status = PUBLISHED
        ledger.append(record)
    else:
        record.status = REJECTED
    return verdict
