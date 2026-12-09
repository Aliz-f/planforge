"""Explicit operator-only bootstrap of pinned, licensed local documents.

No network use by PlanForge runtime. This utility never executes source content,
reads credentials, follows redirects, or overwrites an installed corpus.
"""
from concurrent.futures import ThreadPoolExecutor
from datetime import date
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re
import tempfile
from time import monotonic
from urllib.error import HTTPError, URLError
from urllib.parse import quote
from urllib.request import (HTTPRedirectHandler, ProxyHandler, Request,
                            build_opener)

from planforge.config import ROOT
from planforge.rag import (KnowledgeRetriever, MAX_FILE, MAX_FILES, MAX_BYTES,
                           _directory, _documents, _parse, _read)

MANIFEST = ROOT / "knowledge_sources" / "manifest.json"
RAW_LIMIT = 24 * 1024 * 1024
MANIFEST_LIMIT = 1024 * 1024
MAX_RAW_FILE = 180000
MAX_NOTICE = 65536
MAX_WORKERS = 8
DOWNLOAD_SECONDS = 900
_HEX = re.compile(r"[a-f0-9]{40}\Z")
_PATH = re.compile(r"[A-Za-z0-9._/-]+\Z")
_ALLOWED = {
    "owasp": ("OWASP/CheatSheetSeries", "CC-BY-SA-4.0"),
    "k8s": ("kubernetes/website", "CC-BY-4.0"),
    "docker": ("docker/docs", "Apache-2.0"),
    "fastapi": ("fastapi/fastapi", "MIT"),
    "flask": ("pallets/flask", "BSD-3-Clause"),
    "sqlalchemy": ("sqlalchemy/sqlalchemy", "MIT"),
    "python": ("python/cpython", "PSF-2.0"),
    "review": ("google/eng-practices", "CC-BY-3.0"),
    "otel": ("open-telemetry/opentelemetry.io", "CC-BY-4.0"),
    "api": ("microsoft/api-guidelines", "CC-BY-4.0"),
}


class ImportFailure(ValueError):
    """Controlled error for invalid source, manifest or unavailable download."""


def source_id(collection, path):
    return collection + "-" + hashlib.sha256(path.encode("utf-8")).hexdigest()[:16]


def pinned_url(collection, path, *, raw=False):
    base = "https://raw.githubusercontent.com/" if raw else "https://github.com/"
    marker = "/" if raw else "/blob/"
    return (base + collection["repo"] + marker + collection["commit"] + "/"
            + quote(path, safe="/"))


def blob_id(data):
    # Git object identity, not a signature or independent trust guarantee.
    return hashlib.sha1(b"blob " + str(len(data)).encode("ascii") + b"\0" + data,
                        usedforsecurity=False).hexdigest()


def validate_manifest(manifest):
    if (not isinstance(manifest, dict) or set(manifest) !=
            {"version", "selection_date", "collections"} or
            type(manifest["version"]) is not int or manifest["version"] != 1
            or not isinstance(manifest["collections"], list)):
        raise ImportFailure("invalid_source_manifest")
    try:
        if date.fromisoformat(manifest["selection_date"]).isoformat() != manifest["selection_date"]:
            raise ValueError
    except (ValueError, TypeError):
        raise ImportFailure("invalid_source_date") from None
    ids, seen, size = set(), set(), 0
    count = 0
    for collection in manifest["collections"]:
        if (not isinstance(collection, dict) or set(collection) !=
                {"id", "repo", "commit", "license", "attribution", "documents", "notices"}):
            raise ImportFailure("invalid_source_collection")
        ident = collection["id"]
        if (not isinstance(ident, str) or ident in ids or ident not in _ALLOWED
                or (collection["repo"], collection["license"]) != _ALLOWED[ident]
                or not isinstance(collection["commit"], str)
                or not _HEX.fullmatch(collection["commit"])
                or not isinstance(collection["attribution"], str)
                or not collection["attribution"].strip()
                or len(collection["attribution"]) > 200
                or any(ord(c) < 32 or ord(c) == 127 for c in collection["attribution"])
                or not isinstance(collection["documents"], list)
                or not collection["documents"]
                or not isinstance(collection["notices"], list)
                or not 1 <= len(collection["notices"]) <= 8):
            raise ImportFailure("invalid_source_collection")
        ids.add(ident)
        for key in ("documents", "notices"):
            for row in collection[key]:
                if not isinstance(row, dict) or set(row) != {"path", "sha", "size"}:
                    raise ImportFailure("invalid_source_entry")
                path, sha, n = row["path"], row["sha"], row["size"]
                if (not isinstance(path, str) or not _PATH.fullmatch(path)
                        or len(path) > 400 or path.startswith("/")
                        or any(p in ("", ".", "..") for p in path.split("/"))
                        or not isinstance(sha, str) or not _HEX.fullmatch(sha)
                        or type(n) is not int or not 1 <= n <=
                        (MAX_RAW_FILE if key == "documents" else MAX_NOTICE)
                        or (ident, path) in seen):
                    raise ImportFailure("invalid_source_entry")
                if key == "documents":
                    if not path.endswith((".md", ".rst")):
                        raise ImportFailure("invalid_source_format")
                    count += 1
                seen.add((ident,path))
                size += n
                if size > RAW_LIMIT or count > MAX_FILES - 32:
                    raise ImportFailure("source_inventory_limit")
    if not count:
        raise ImportFailure("empty_source_inventory")
    return {"selected_documents": count, "selected_bytes_with_notices": size,
            "collections": len(ids)}


def read_manifest(path=MANIFEST):
    with path.open("rb") as stream:
        raw = stream.read(MANIFEST_LIMIT + 1)
    if len(raw) > MANIFEST_LIMIT:
        raise ImportFailure("source_manifest_limit")
    try:
        manifest = json.loads(raw)
    except (ValueError, UnicodeError):
        raise ImportFailure("invalid_source_manifest") from None
    validate_manifest(manifest)
    return manifest


class _NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        raise ImportFailure("source_redirect_refused")


def download(collection, row, deadline):
    """Only invoked after full inventory validation by the explicit importer."""
    url = pinned_url(collection, row["path"], raw=True)
    opener = build_opener(ProxyHandler({}), _NoRedirect())
    for attempt in range(3):
        remaining = deadline - monotonic()
        if remaining <= 0:
            raise ImportFailure("source_download_deadline")
        try:
            request = Request(url, headers={"User-Agent":"PlanForge-corpus-import/1",
                                           "Accept-Encoding":"identity"})
            with opener.open(request, timeout=min(20, remaining)) as response:
                if response.geturl() != url or response.status != 200:
                    raise ImportFailure("invalid_source_response")
                chunks = []
                count = 0
                while count <= row["size"]:
                    if monotonic() >= deadline:
                        raise ImportFailure("source_download_deadline")
                    part = response.read(min(16384,row["size"]+1-count))
                    if not part:
                        break
                    chunks.append(part)
                    count += len(part)
                data = b"".join(chunks)
            return data
        except HTTPError as exc:
            if exc.code not in (408, 429, 500, 502, 503, 504) or attempt == 2:
                raise ImportFailure("source_http_" + str(exc.code)) from None
        except (URLError, OSError, TimeoutError):
            if attempt == 2:
                raise ImportFailure("source_download_failed") from None
    raise ImportFailure("source_download_failed")


def verified(data, row):
    if not isinstance(data, bytes) or len(data) != row["size"] or blob_id(data) != row["sha"]:
        raise ImportFailure("source_blob_mismatch")
    try:
        return data.decode("utf-8")
    except UnicodeError:
        raise ImportFailure("invalid_source_encoding") from None


def _heading(text):
    return " ".join(text.strip().strip("\"'").split())[:150] or "Guidance"


def normalize(collection, row, text, selection_date):
    """Adapt source markup only; do not generate or paraphrase factual prose."""
    path = row["path"]
    title = _heading(PurePosixPath(path).stem.replace("-", " ").replace("_", " "))
    text = text.replace("\r\n", "\n").replace("\r", "\n").lstrip("\ufeff")
    # Keep visible prose, examples and directives as inert text. Normalize
    # nonprinting controls and remove HTML comments and Markdown front matter.
    text = "".join(c for c in text if ord(c) >= 32 and ord(c) != 127 or c in "\n\t")
    text = re.sub(r"<!--.*?-->", "", text, flags=re.DOTALL)
    lines = text.splitlines()
    if path.endswith(".md") and lines and lines[0].strip() == "---":
        end = next((i for i in range(1,len(lines)) if lines[i].strip() in ("---","...")),None)
        if end is None:
            raise ImportFailure("invalid_source_frontmatter")
        for line in lines[1:end]:
            if line.startswith("title:") and line[6:].strip():
                title = _heading(line[6:])
                break
        lines = lines[end+1:]

    sections = []
    heading = "Overview"
    body = []
    fence = None
    def flush():
        content = "\n".join(body).strip()
        if content:
            sections.append((heading,content))
        body.clear()

    i = 0
    found_title = False
    while i < len(lines):
        line = lines[i]
        if path.endswith(".md"):
            marker = re.match(r"^\s*("+chr(96)+r"{3,}|~{3,})",line)
            if marker:
                char = marker.group(1)[0]
                if fence is None:
                    fence = char
                elif fence == char:
                    fence = None
                body.append(line)
                i += 1
                continue
            match = re.match(r"^(#{1,6})\s+(.+?)\s*#*\s*$",line) if fence is None else None
            if match:
                flush()
                heading = _heading(match.group(2))
                if match.group(1) == "#" and not found_title:
                    title = heading
                    found_title = True
                i += 1
                continue
        else:
            if (line.strip() and not line[0].isspace() and not line.startswith(".. ")
                    and i+1 < len(lines)
                    and re.fullmatch(r"([=\-~^\"'+*#])\1{2,}",lines[i+1].strip())
                    and len(lines[i+1].strip()) >= min(6,len(line.strip()))):
                flush()
                heading = _heading(line)
                if not found_title:
                    title = heading
                    found_title = True
                i += 2
                continue
        # Raw heading-like content must never create a second trusted section.
        body.append(" "+line if line.startswith("## ") else line)
        i += 1
    flush()
    if not sections:
        raise ImportFailure("empty_source_document")
    ident = source_id(collection["id"],path)
    out = ["# "+title,"","Source-ID: "+ident,
           "Source-URL: "+pinned_url(collection,path),
           "Reviewed: "+selection_date,""]
    for i,(heading,content) in enumerate(sections,1):
        # Indent any heading-like content again after .strip() in flush.
        content = "\n".join(" "+line if line.startswith("## ") else line
                            for line in content.splitlines())
        out.extend([f"## {heading} {{#s{i:04d}}}","",content,""])
    data = ("\n".join(out)+"\n").encode("utf-8")
    if len(data) > MAX_FILE:
        raise ImportFailure("normalized_source_file_limit")
    return ident,data


def import_corpus(manifest, root, *, fetch=download):
    """All-or-nothing publication. Trusted operator filesystem, not hostile races."""
    inventory = validate_manifest(manifest)
    root = _directory(root)
    destination = root/"imported"
    lock = root.parent/".knowledge-import.lock"
    if os.path.lexists(destination):
        raise ImportFailure("import_already_exists")
    try:
        fd = os.open(lock,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600)
    except FileExistsError:
        raise ImportFailure("import_lock_exists") from None
    os.close(fd)
    started = monotonic()
    try:
        if os.path.lexists(destination):
            raise ImportFailure("import_already_exists")
        with tempfile.TemporaryDirectory(prefix=".knowledge-import-",dir=root.parent) as tmp:
            validation_root = Path(tmp)/"knowledge_base"
            staged = validation_root/"imported"
            staged.mkdir(parents=True)
            curated_paths = _documents(root,include_imported=False)
            curated_bytes = 0
            for path in curated_paths:
                target = validation_root/path.relative_to(root)
                target.parent.mkdir(parents=True,exist_ok=True)
                text,_ = _read(path)
                data = text.encode("utf-8")
                curated_bytes += len(data)
                if curated_bytes > MAX_BYTES:
                    raise ImportFailure("normalized_source_byte_limit")
                target.write_bytes(data)
            jobs = [(c,key,row) for c in manifest["collections"]
                    for key in ("notices","documents") for row in c[key]]
            deadline = started+DOWNLOAD_SECONDS
            def prepare(job):
                c,key,row = job
                try:
                    data = fetch(c,row,deadline)
                    text = verified(data,row)
                    if key == "notices":
                        name = "license-"+hashlib.sha256(row["path"].encode()).hexdigest()[:12]+".txt"
                        return c,key,row,name,data
                    ident,normalized = normalize(c,row,text,manifest["selection_date"])
                    return c,key,row,ident+".md",normalized
                except ImportFailure as exc:
                    raise ImportFailure(f'{c["id"]}/{row["path"]}: {exc}') from None

            records = []
            seen_outputs = set()
            normalized_bytes = 0
            with ThreadPoolExecutor(max_workers=MAX_WORKERS) as pool:
                for c,key,row,name,data in pool.map(prepare,jobs):
                    rel = c["id"]+"/"+name
                    if rel in seen_outputs:
                        raise ImportFailure("duplicate_import_output")
                    seen_outputs.add(rel)
                    target = staged/rel
                    target.parent.mkdir(exist_ok=True)
                    normalized_bytes += len(data) if key == "documents" else 0
                    if curated_bytes + normalized_bytes > MAX_BYTES:
                        raise ImportFailure("normalized_source_byte_limit")
                    target.write_bytes(data)
                    records.append({"kind":key,"collection":c["id"],"path":row["path"],
                        "source":pinned_url(c,row["path"]),"source_blob":row["sha"],
                        "source_bytes":row["size"],"file":rel,
                        "local_sha256":hashlib.sha256(data).hexdigest(),
                        "license":c["license"],"attribution":c["attribution"]})
            (staged/"attribution.json").write_text(json.dumps({
                "manifest_sha256":manifest_digest(manifest),
                "selection_date":manifest["selection_date"],
                "adaptation":"Markup normalization, section identifiers and chunk preparation; no upstream code execution or include expansion. Original authors and upstream licenses retained. CC BY-SA adaptations remain under the same license.",
                "records":records},indent=2,ensure_ascii=False)+"\n",encoding="utf-8")
            (staged/"README.txt").write_text(
                "Generated local documentation snapshot. See attribution.json and collection license notices. "
                "Do not redistribute without satisfying original licenses and reviewing third-party notices. "
                "Source dates are inventory checks, not per-document human approval. "
                "Images, external links, includes and code referenced by upstream markup are not downloaded.\n",
                encoding="utf-8")
            index = KnowledgeRetriever.from_directory(validation_root)
            statistics = index.statistics
            if statistics["documents"] != len(curated_paths) + inventory["selected_documents"]:
                raise ImportFailure("import_document_count_mismatch")
            if os.path.lexists(destination):
                raise ImportFailure("import_already_exists")
            # Temporary directory and destination reside on the same filesystem.
            os.rename(staged,destination)
        return {**inventory,"imported_documents":inventory["selected_documents"],
                "normalized_import_bytes":normalized_bytes,**statistics,
                "import_and_validation_seconds":round(monotonic()-started,3)}
    finally:
        lock.unlink(missing_ok=True)


def manifest_digest(manifest):
    return hashlib.sha256(json.dumps(manifest,sort_keys=True,separators=(",",":"),
                                     ensure_ascii=False).encode("utf-8")).hexdigest()


def verify_import(manifest, root):
    """Offline inventory and content-integrity check of the installed snapshot."""
    inventory = validate_manifest(manifest)
    root = _directory(root)
    imported = _directory(root/"imported")
    # Validate the installed paths/types before reading the sidecar.
    _documents(imported)
    with (imported/"attribution.json").open("rb") as stream:
        raw = stream.read(4*1024*1024+1)
    if len(raw)>4*1024*1024:
        raise ImportFailure("attribution_limit")
    try:
        meta = json.loads(raw)
    except (ValueError,UnicodeError):
        raise ImportFailure("invalid_installed_attribution") from None
    if not isinstance(meta,dict) or not isinstance(meta.get("records"),list):
        raise ImportFailure("invalid_installed_attribution")
    if (meta.get("manifest_sha256") != manifest_digest(manifest)
            or meta.get("selection_date") != manifest["selection_date"]):
        raise ImportFailure("installed_manifest_mismatch")
    expected = {(c["id"],key,row["path"]):(c,row)
                for c in manifest["collections"] for key in ("notices","documents") for row in c[key]}
    seen = set()
    for record in meta["records"]:
        if (not isinstance(record,dict) or set(record) != {"kind","collection","path","source",
                "source_blob","source_bytes","file","local_sha256","license","attribution"}
                or any(not isinstance(record[k],str) for k in ("kind","collection","path","file","local_sha256"))):
            raise ImportFailure("installed_record_mismatch")
        key = (record["collection"],record["kind"],record["path"])
        if key in seen or key not in expected:
            raise ImportFailure("installed_record_mismatch")
        seen.add(key)
        c,row = expected[key]
        name = (source_id(c["id"],row["path"])+".md" if key[1]=="documents" else
                "license-"+hashlib.sha256(row["path"].encode()).hexdigest()[:12]+".txt")
        rel = c["id"]+"/"+name
        if (record["file"] != rel or record["source_blob"] != row["sha"]
                or type(record["source_bytes"]) is not int or record["source_bytes"] != row["size"]
                or record["source"] != pinned_url(c,row["path"])
                or record["license"] != c["license"] or record["attribution"] != c["attribution"]):
            raise ImportFailure("installed_record_mismatch")
        path = imported/rel
        if path.resolve(strict=True) != path or not path.is_file():
            raise ImportFailure("installed_file_unsafe")
        with path.open("rb") as stream:
            data = stream.read(MAX_FILE+1)
        if len(data)>MAX_FILE or hashlib.sha256(data).hexdigest()!=record["local_sha256"]:
            raise ImportFailure("installed_file_mismatch")
        if key[1] == "notices":
            # Notices are unchanged upstream bytes: check against the pinned
            # Git blob, not merely the locally generated sidecar checksum.
            if len(data) != row["size"] or blob_id(data) != row["sha"]:
                raise ImportFailure("installed_notice_blob_mismatch")
        else:
            # Normalized prose is checked against its local sidecar hash;
            # also independently bind its metadata to the pinned inventory.
            try:
                doc_id, chunks = _parse(data.decode("utf-8"))
            except (ValueError, UnicodeError):
                raise ImportFailure("installed_document_metadata_mismatch") from None
            if (doc_id != source_id(c["id"],row["path"])
                    or any(chunk.source != pinned_url(c,row["path"]) for chunk in chunks)):
                raise ImportFailure("installed_document_metadata_mismatch")
    if seen != set(expected):
        raise ImportFailure("installed_inventory_incomplete")
    expected_md = {c["id"]+"/"+source_id(c["id"],row["path"])+".md"
                   for c,row in expected.values() if row["path"].endswith((".md",".rst"))
                   and (c["id"],"documents",row["path"]) in expected}
    # All Markdown files inside imported must be in the pinned inventory.
    actual_md = {path.relative_to(imported).as_posix() for path in _documents(imported)}
    if expected_md != actual_md:
        raise ImportFailure("installed_document_inventory_mismatch")
    return {**inventory,"verified_imported_documents":len(actual_md),
            "manifest_sha256":manifest_digest(manifest)}


def main():
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check",action="store_true",help="verify installed corpus offline")
    args = parser.parse_args()
    try:
        manifest = read_manifest()
        root = ROOT/"knowledge_base"
        result = verify_import(manifest,root) if args.check else import_corpus(manifest,root)
        print(json.dumps(result,indent=2))
    except (ImportFailure,ValueError,OSError) as exc:
        # ImportFailure contains only pinned public paths or fixed diagnostics.
        message = str(exc) if isinstance(exc,ImportFailure) else "corpus_import_or_check_failed"
        parser.exit(1,message+"\n")


if __name__ == "__main__":
    main()
