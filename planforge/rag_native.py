"""Application-only retrieval adapter and immutable evidence records."""
from collections.abc import Mapping
from dataclasses import dataclass
import re

from planforge.rag import (KnowledgeRetriever, KnowledgeUnavailableError,
                           KnowledgeCorpusError, MAX_QUERY, MAX_TOP_K, MAX_CHUNK, _source)
from planforge.safety import contains_configured_secret

SEARCH_TOOL = "search_knowledge"
SEARCH_LIMIT = 3
_ID = re.compile(r"[a-z0-9-]{1,64}\Z")
_ERROR_CODES = frozenset(("invalid_knowledge_arguments", "unsafe_knowledge_arguments",
                          "unsafe_knowledge_result", "knowledge_unavailable",
                          "invalid_knowledge_corpus", "invalid_knowledge_result"))


def argument_error(arguments, secret):
    if not isinstance(arguments, Mapping):
        return "invalid_knowledge_arguments"
    args = dict(arguments)
    try:
        if contains_configured_secret(args, secret):
            return "unsafe_knowledge_arguments"
    except (ValueError, TypeError, RecursionError, OverflowError):
        return "invalid_knowledge_arguments"
    if (set(args) not in ({"query"}, {"query", "top_k"}) or
            not isinstance(args["query"], str) or len(args["query"]) > MAX_QUERY):
        return "invalid_knowledge_arguments"
    if "top_k" in args and (type(args["top_k"]) is not int or
                            not 1 <= args["top_k"] <= MAX_TOP_K):
        return "invalid_knowledge_arguments"
    return None


def error_result(code):
    return {"ok":False, "chunks":[], "error_code":code}


@dataclass(frozen=True)
class KnowledgeEvidence:
    id: str
    text: str
    source: str
    score: float

    def record(self):
        return {"id":self.id, "text":self.text, "source":self.source, "score":self.score}


def checked_rows(result, top_k, secret):
    """Validate the actual returned envelope before any evidence admission."""
    try:
        unsafe = contains_configured_secret(result, secret)
    except (ValueError, TypeError, RecursionError, OverflowError):
        raise ValueError("invalid_knowledge_result") from None
    if unsafe:
        raise ValueError("unsafe_knowledge_result")
    if (not isinstance(result, dict) or set(result) != {"ok","chunks","error_code"} or
            type(result["ok"]) is not bool or not isinstance(result["chunks"], list)):
        raise ValueError("invalid_knowledge_result")
    if not result["ok"]:
        if (result["chunks"] or not isinstance(result["error_code"], str)
                or result["error_code"] not in _ERROR_CODES):
            raise ValueError("invalid_knowledge_result")
        return ()
    if result["error_code"] is not None or len(result["chunks"]) > top_k:
        raise ValueError("invalid_knowledge_result")
    rows = []
    ids = set()
    for row in result["chunks"]:
        if (not isinstance(row, dict) or set(row) != {"id","text","source","score"}
                or not isinstance(row["id"], str) or not _ID.fullmatch(row["id"])
                or row["id"] in ids or not isinstance(row["text"], str)
                or not row["text"].strip() or len(row["text"]) > MAX_CHUNK
                or not isinstance(row["source"], str) or not _source(row["source"])
                or type(row["score"]) not in (int,float)
                or not 0 < row["score"] <= 1):
            raise ValueError("invalid_knowledge_result")
        ids.add(row["id"])
        rows.append(KnowledgeEvidence(row["id"],row["text"],row["source"],row["score"]))
    return tuple(rows)


class NativeKnowledge:
    """One lazy immutable index (or fixed initialization failure) per bundle."""
    def __init__(self, settings):
        self.settings = settings
        self.index = None
        self.failure = None

    def search(self, query, top_k):
        code = argument_error({"query":query,"top_k":top_k},self.settings.api_key)
        if code:
            return error_result(code)
        if self.failure:
            return error_result(self.failure)
        if self.index is None:
            try:
                self.index = KnowledgeRetriever.from_settings(self.settings)
            except KnowledgeUnavailableError:
                self.failure = "knowledge_unavailable"
            except KnowledgeCorpusError:
                self.failure = "invalid_knowledge_corpus"
            if self.failure:
                return error_result(self.failure)
        try:
            rows = self.index.search_knowledge(query,top_k)
            result = {"ok":True,"chunks":rows,"error_code":None}
            checked_rows(result,top_k,self.settings.api_key)
            return result
        except ValueError as exc:
            code = str(exc)
            return error_result(code if code in _ERROR_CODES else "invalid_knowledge_result")
