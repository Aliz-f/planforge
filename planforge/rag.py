"""Bounded local Markdown retrieval; no model, writes, or network access."""
from bisect import bisect_left
from collections import Counter, defaultdict
from dataclasses import dataclass
from datetime import date
from functools import lru_cache
import hashlib
import math
import os
from pathlib import Path
import re
import stat
from types import MappingProxyType
from typing import Mapping
from urllib.parse import urlsplit

from planforge.config import ROOT, Settings

MAX_QUERY = 1000
MAX_TOP_K = 10
MAX_CHUNK = 2000
MAX_FILE = 256 * 1024
MAX_BYTES = 32 * 1024 * 1024
MAX_FILES = 1024
MAX_CHUNKS = 32768
MAX_ENTRIES = 2048
MAX_VOCAB = 250000
MAX_POSTINGS = 4000000
MAX_DEPTH = 4
MIN_SCORE = 0.15
_STOP = frozenset("a an and are as at be been but by can could do for from had has have how i in is it its may of on or our should so that the their them then there these they this to use was we were what when where which who will with would you your".split())
_TOKEN = re.compile(r"[a-z0-9]+")
_ID = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")
_SECTION = re.compile(r"## (.{1,160}) \{#([a-z0-9-]+)\}")
_DATE = re.compile(r"\d{4}-\d{2}-\d{2}")


class KnowledgeCorpusError(ValueError):
    """Fixed diagnostic codes; never includes document contents or paths."""


class KnowledgeUnavailableError(KnowledgeCorpusError):
    """Configured knowledge directory does not exist."""


@dataclass(frozen=True)
class _Chunk:
    id: str
    document_id: str
    text: str
    source: str
    digest: str


def _arguments(query, top_k):
    if not isinstance(query, str) or len(query) > MAX_QUERY:
        raise ValueError("invalid_knowledge_query")
    if type(top_k) is not int or not 1 <= top_k <= MAX_TOP_K:
        raise ValueError("invalid_knowledge_top_k")


def _counts(text):
    return Counter(t for t in _TOKEN.findall(text.casefold()) if t not in _STOP)


def _identifier(value, bound):
    return len(value) <= bound and _ID.fullmatch(value) is not None


def _source(value):
    try:
        parts = urlsplit(value)
        return bool(
            len(value) <= 1024 and parts.scheme == "https"
            and parts.hostname and re.fullmatch(r"[a-zA-Z0-9.-]+", parts.hostname)
            and parts.username is None and parts.password is None
            and not parts.query and not parts.fragment and parts.port in (None, 443)
            and "?" not in value and "#" not in value
            and not any(c.isspace() or ord(c) < 32 or ord(c) == 127 for c in value)
            and "\\" not in value
        )
    except ValueError:
        return False


def _directory(path):
    # Reject redirected ancestors as well as symlinked root. This is a local,
    # operator-owned corpus, not a sandbox against concurrent filesystem mutation.
    path = Path(path).absolute()
    try:
        if path.resolve(strict=False) != path:
            raise KnowledgeCorpusError("unsafe_knowledge_directory")
        mode = path.lstat().st_mode
    except FileNotFoundError:
        raise KnowledgeUnavailableError("knowledge_directory_missing") from None
    except (OSError, RuntimeError):
        raise KnowledgeCorpusError("knowledge_directory_unreadable") from None
    if not stat.S_ISDIR(mode):
        raise KnowledgeCorpusError("unsafe_knowledge_directory")
    return path


def _documents(root, *, include_imported=True):
    paths = []
    entries = 0

    def visit(directory, depth):
        nonlocal entries
        with os.scandir(directory) as scan:
            for entry in scan:
                entries += 1
                if entries > MAX_ENTRIES:
                    raise KnowledgeCorpusError("knowledge_entry_limit")
                mode = entry.stat(follow_symlinks=False).st_mode
                if stat.S_ISDIR(mode):
                    if depth == 0 and entry.name == "imported" and not include_imported:
                        continue
                    if depth >= MAX_DEPTH:
                        raise KnowledgeCorpusError("knowledge_depth_limit")
                    visit(Path(entry.path), depth + 1)
                elif not stat.S_ISREG(mode):
                    raise KnowledgeCorpusError("unsafe_knowledge_entry")
                elif not (depth == 0 and entry.name in ("README.md", ".gitkeep")) and entry.name.endswith(".md"):
                    paths.append(Path(entry.path))
                    if len(paths) > MAX_FILES:
                        raise KnowledgeCorpusError("knowledge_document_limit")

    try:
        visit(root, 0)
    except OSError:
        raise KnowledgeCorpusError("knowledge_directory_unreadable") from None
    return sorted(paths, key=lambda p: p.relative_to(root).as_posix())


def _read(path):
    try:
        # Nonblocking and no-follow flags guard the final file on POSIX.
        flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0)
        fd = os.open(path, flags)
        with os.fdopen(fd, "rb") as stream:
            info = os.fstat(stream.fileno())
            if not stat.S_ISREG(info.st_mode):
                raise KnowledgeCorpusError("unsafe_knowledge_entry")
            if info.st_size > MAX_FILE:
                raise KnowledgeCorpusError("knowledge_file_limit")
            raw = stream.read(MAX_FILE + 1)
        if len(raw) > MAX_FILE:
            raise KnowledgeCorpusError("knowledge_file_limit")
        return raw.decode("utf-8").replace("\r\n", "\n").replace("\r", "\n"), len(raw)
    except UnicodeError:
        raise KnowledgeCorpusError("invalid_knowledge_encoding") from None
    except OSError:
        raise KnowledgeCorpusError("knowledge_file_unreadable") from None


def _split(body, limit):
    """Preserve paragraph boundaries where possible; bounded hard split otherwise."""
    parts = []
    current = ""
    for paragraph in re.split(r"\n[ \t]*\n+", body.strip()):
        remaining = paragraph.strip()
        while len(remaining) > limit:
            cut = remaining.rfind(" ", 0, limit + 1)
            if cut <= 0:
                cut = limit
            piece = remaining[:cut].strip()
            if current:
                parts.append(current)
                current = ""
            if piece:
                parts.append(piece)
            remaining = remaining[cut:].lstrip()
        if remaining:
            candidate = current + "\n\n" + remaining if current else remaining
            if len(candidate) > limit:
                parts.append(current)
                current = remaining
            else:
                current = candidate
    if current:
        parts.append(current)
    return parts


def _parse(text):
    if any(ord(c) < 32 and c not in "\n\t" for c in text) or "\x7f" in text:
        raise KnowledgeCorpusError("invalid_knowledge_text")
    lines = text.splitlines()
    if not lines or not lines[0].startswith("# "):
        raise KnowledgeCorpusError("invalid_knowledge_metadata")
    title = lines[0][2:].strip()
    if not title or len(title) > 160:
        raise KnowledgeCorpusError("invalid_knowledge_metadata")
    first = next((i for i in range(1, len(lines)) if lines[i].startswith("## ")), len(lines))
    meta = {}
    for line in lines[1:first]:
        if not line.strip():
            continue
        key, sep, value = line.partition(": ")
        if not sep or key not in ("Source-ID", "Source-URL", "Reviewed") or key in meta:
            raise KnowledgeCorpusError("invalid_knowledge_metadata")
        meta[key] = value.strip()
    if set(meta) != {"Source-ID", "Source-URL", "Reviewed"}:
        raise KnowledgeCorpusError("invalid_knowledge_metadata")
    doc_id, source, reviewed = meta["Source-ID"], meta["Source-URL"], meta["Reviewed"]
    if not _identifier(doc_id, 28) or not _source(source) or not _DATE.fullmatch(reviewed):
        raise KnowledgeCorpusError("invalid_knowledge_metadata")
    try:
        date.fromisoformat(reviewed)
    except ValueError:
        raise KnowledgeCorpusError("invalid_knowledge_metadata") from None
    sections = []
    seen = set()
    for line in lines[first:]:
        if line.startswith("## "):
            match = _SECTION.fullmatch(line)
            if not match:
                raise KnowledgeCorpusError("invalid_knowledge_section")
            heading, section = match.groups()
            if not heading.strip() or not _identifier(section, 24) or section in seen:
                raise KnowledgeCorpusError("invalid_knowledge_section")
            seen.add(section)
            sections.append((heading.strip(), section, []))
        elif sections:
            sections[-1][2].append(line)
    if not sections:
        raise KnowledgeCorpusError("invalid_knowledge_section")
    chunks = []
    for heading, section, body_lines in sections:
        prefix = title + "\n" + heading + "\n\n"
        parts = _split("\n".join(body_lines), MAX_CHUNK - len(prefix))
        if not parts:
            raise KnowledgeCorpusError("empty_knowledge_section")
        for i, part in enumerate(parts, 1):
            ident = f"{doc_id}-{section}" + (f"-p{i:02d}" if len(parts) > 1 else "")
            body = prefix + part
            digest = hashlib.sha256((source + "\n" + body).encode("utf-8")).hexdigest()
            chunks.append(_Chunk(ident, doc_id, body, source, digest))
            if len(chunks) > MAX_CHUNKS:
                raise KnowledgeCorpusError("knowledge_chunk_limit")
    return doc_id, chunks


def _load(root, *, include_imported=True):
    chunks = []
    docs = set()
    ids = set()
    size = 0
    for path in _documents(root, include_imported=include_imported):
        text, count = _read(path)
        size += count
        if size > MAX_BYTES:
            raise KnowledgeCorpusError("knowledge_byte_limit")
        doc, parsed = _parse(text)
        if doc in docs:
            raise KnowledgeCorpusError("duplicate_knowledge_document")
        docs.add(doc)
        for chunk in parsed:
            if chunk.id in ids or len(chunk.id) > 64:
                raise KnowledgeCorpusError("duplicate_or_invalid_chunk_id")
            ids.add(chunk.id)
            chunks.append(chunk)
            if len(chunks) > MAX_CHUNKS:
                raise KnowledgeCorpusError("knowledge_chunk_limit")
    return sorted(chunks, key=lambda chunk: chunk.id), len(docs), size


def _vector(counts, idf):
    weights = {t: counts[t] * idf[t] for t in sorted(counts) if t in idf}
    norm = math.sqrt(math.fsum(w*w for w in weights.values()))
    return {t: w/norm for t, w in weights.items()} if norm else {}


@dataclass(frozen=True)
class KnowledgeRetriever:
    """Immutable indexed snapshot; filesystem I/O occurs only at construction."""
    _idf: Mapping[str, float]
    _rows: tuple[_Chunk, ...]
    _postings: Mapping[str, tuple[tuple[int, float], ...]]
    document_count: int
    indexed_bytes: int

    def document_id_for_chunk(self, chunk_id: str) -> str | None:
        """Trusted offline evaluation: exact source document, not a prefix guess."""
        i = bisect_left(self._rows, chunk_id, key=lambda row: row.id)
        if i < len(self._rows) and self._rows[i].id == chunk_id:
            return self._rows[i].document_id
        return None

    @property
    def document_ids(self) -> frozenset[str]:
        """Exact indexed document IDs for trusted offline evaluation."""
        return frozenset(row.document_id for row in self._rows)

    @property
    def statistics(self):
        return {"documents": self.document_count, "chunks": len(self._rows),
                "indexed_bytes": self.indexed_bytes, "vocabulary": len(self._idf),
                "postings": sum(len(rows) for rows in self._postings.values())}

    @classmethod
    def from_directory(cls, directory: Path, *, include_imported=True):
        """For trusted callers and isolated offline fixtures, never model input."""
        chunks, document_count, size = _load(_directory(directory), include_imported=include_imported)
        counts = []
        frequency = Counter()
        posting_count = 0
        for chunk in chunks:
            count = _counts(chunk.text)
            posting_count += len(count)
            if posting_count > MAX_POSTINGS:
                raise KnowledgeCorpusError("knowledge_posting_limit")
            frequency.update(count.keys())
            if len(frequency) > MAX_VOCAB:
                raise KnowledgeCorpusError("knowledge_vocabulary_limit")
            counts.append(count)
        idf = {t: math.log((len(chunks)+1)/(frequency[t]+1))+1
               for t in sorted(frequency)}
        postings = defaultdict(list)
        for i, count in enumerate(counts):
            for term, weight in _vector(count, idf).items():
                postings[term].append((i, weight))
        return cls(MappingProxyType(idf), tuple(chunks),
                   MappingProxyType({term: tuple(rows) for term, rows in postings.items()}),
                   document_count, size)

    @classmethod
    def from_settings(cls, settings: Settings):
        root = _directory(ROOT / "knowledge_base")
        directory = Path(settings.knowledge_dir).absolute()
        if not directory.is_relative_to(root):
            raise KnowledgeCorpusError("unsafe_knowledge_directory")
        return cls.from_directory(directory)

    def search_knowledge(self, query: str, top_k: int = 3) -> list[dict]:
        _arguments(query, top_k)
        vector = _vector(_counts(query), self._idf)
        if not vector:
            return []
        # Only visit postings sharing a term with the query; retain exact
        # normalized TF-IDF weights, summation order, floor and ID tie break.
        contributions = defaultdict(list)
        for term, weight in vector.items():
            for i, row_weight in self._postings[term]:
                contributions[i].append(weight * row_weight)
        hits = []
        for i, values in contributions.items():
            score = min(1.0, max(0.0, math.fsum(values)))
            if score >= MIN_SCORE:
                c = self._rows[i]
                hits.append({"id": c.id, "text": c.text, "source": c.source, "score": score})
        hits.sort(key=lambda hit: (-hit["score"], hit["id"]))
        return hits[:top_k]


@lru_cache(maxsize=1)
def _default_index():
    return KnowledgeRetriever.from_directory(ROOT / "knowledge_base")


def search_knowledge(query: str, top_k: int = 3) -> list[dict]:
    """Standalone lazy snapshot of the default local corpus, including installed imports."""
    _arguments(query, top_k)
    return _default_index().search_knowledge(query, top_k)
