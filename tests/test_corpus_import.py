"""Offline import, integrity, scale and sparse-ranking regressions."""
from copy import deepcopy
import hashlib
import json
import math
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from planforge.config import ROOT
from planforge.rag import KnowledgeRetriever, KnowledgeCorpusError, _counts, _vector
from scripts.import_knowledge import (ImportFailure, blob_id, import_corpus, normalize,
                                      read_manifest, source_id, validate_manifest, verify_import,
                                      verified, _NoRedirect, pinned_url)
from scripts.evaluate_retrieval import evaluate, run, run_curated, BENCHMARK
from test_rag import document


def fixture():
    sources = {
        "cheatsheets/Auth.md": b"# Authorization\n\n## Ownership\n\nAuthorization checks resource ownership.\n\n~~~python\n## not an actual heading\n~~~\n\n## Policy\nDeny requests without permissions.\n",
        "cheatsheets/Database.rst": b"Database transactions\n=====================\n\nSQLite transactions serialize writes.\n\nConcurrency\n-----------\nKeep transactions short.\n",
        "LICENSE.md": b"Fixture license notice only.\n",
    }
    def row(path):
        data = sources[path]
        return {"path":path,"sha":blob_id(data),"size":len(data)}
    c = {"id":"owasp","repo":"OWASP/CheatSheetSeries","commit":"a"*40,
         "license":"CC-BY-SA-4.0","attribution":"Synthetic fixture",
         "documents":[row("cheatsheets/Auth.md"),row("cheatsheets/Database.rst")],
         "notices":[row("LICENSE.md")]}
    return {"version":1,"selection_date":"2026-12-09","collections":[c]},sources


class CorpusImportTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)/"knowledge_base"
        self.root.mkdir()
        (self.root/"base.md").write_text(document(body="sqlite transaction database"),encoding="utf-8")
        self.manifest,self.sources = fixture()
        self.downloads = []
    def fetch(self,c,row,deadline):
        self.downloads.append(row["path"])
        return self.sources[row["path"]]
    def install(self):
        return import_corpus(self.manifest,self.root,fetch=self.fetch)
    def test_pinned_inventory_and_benchmark_anchors(self):
        manifest = read_manifest()
        counts = validate_manifest(manifest)
        self.assertEqual(counts["selected_documents"],733)
        self.assertEqual(counts["collections"],10)
        self.assertGreater(counts["selected_bytes_with_notices"],10_000_000)
        anchors = {(c["id"],row["path"]) for c in manifest["collections"] for row in c["documents"]}
        dataset = json.loads((ROOT/"knowledge_sources"/"benchmark.json").read_text())
        self.assertEqual(len(dataset["cases"]),40)
        for case in dataset["cases"]:
            self.assertTrue(case["curated"] or case["upstream"])
            self.assertTrue(all((a["collection"],a["path"]) in anchors for a in case["upstream"]))
    def test_verified_import_preserves_prose_and_license(self):
        stats = self.install()
        self.assertEqual(stats["imported_documents"],2)
        self.assertEqual(stats["documents"],3)
        self.assertGreaterEqual(stats["chunks"],4)
        self.assertEqual(len(self.downloads),3)
        meta = json.loads((self.root/"imported"/"attribution.json").read_text())
        self.assertEqual(len(meta["records"]),3)
        notice = next(row for row in meta["records"] if row["kind"]=="notices")
        self.assertEqual((self.root/"imported"/notice["file"]).read_bytes(),self.sources["LICENSE.md"])
        self.assertEqual(verify_import(self.manifest,self.root)["verified_imported_documents"],2)
        index = KnowledgeRetriever.from_directory(self.root)
        results = index.search_knowledge("resource ownership authorization")
        self.assertTrue(results)
        self.assertTrue(results[0]["id"].startswith(source_id("owasp","cheatsheets/Auth.md")+"-"))
        self.assertIn("Authorization checks resource ownership.",results[0]["text"])
        self.assertIn("/blob/"+"a"*40+"/",results[0]["source"])
        self.assertEqual(KnowledgeRetriever.from_directory(self.root,include_imported=False).document_count,1)
        self.assertTrue(any("serialize writes" in row["text"] for row in index.search_knowledge("sqlite serialize writes",10)))
    def test_bad_blob_never_publishes(self):
        self.sources["cheatsheets/Auth.md"]+=b"x"
        with self.assertRaisesRegex(ImportFailure,"source_blob_mismatch"):
            self.install()
        self.assertFalse((self.root/"imported").exists())
        self.assertFalse((self.root.parent/".knowledge-import.lock").exists())
        self.assertEqual(KnowledgeRetriever.from_directory(self.root).document_count,1)
    def test_repeat_refuses_overwrite_before_fetch(self):
        self.install()
        self.downloads.clear()
        with self.assertRaisesRegex(ImportFailure,"import_already_exists"):
            self.install()
        self.assertEqual(self.downloads,[])
    def test_manifest_validation_before_fetch(self):
        for mutation in ("traversal","repo","commit","size","duplicate"):
            manifest=deepcopy(self.manifest)
            c=manifest["collections"][0]
            if mutation=="traversal":
                c["documents"][0]["path"]="../escape.md"
            elif mutation=="repo":
                c["repo"]="other/repo"
            elif mutation=="commit":
                c["commit"]="main"
            elif mutation=="size":
                c["documents"][0]["size"]=True
            else:
                c["documents"].append(c["documents"][0])
            with self.subTest(mutation=mutation),self.assertRaises(ImportFailure):
                import_corpus(manifest,self.root,fetch=self.fetch)
        self.assertEqual(self.downloads,[])
    def test_local_tampering_detected(self):
        self.install()
        path=next((self.root/"imported").glob("*/*.md"))
        path.write_text("changed",encoding="utf-8")
        with self.assertRaisesRegex(ImportFailure,"installed_file_mismatch"):
            verify_import(self.manifest,self.root)
    def test_unlisted_markdown_rejected(self):
        self.install()
        (self.root/"imported"/"extra.md").write_text(document("extra"),encoding="utf-8")
        with self.assertRaisesRegex(ImportFailure,"installed_document_inventory_mismatch"):
            verify_import(self.manifest,self.root)
    def test_heading_and_frontmatter_normalization(self):
        c=self.manifest["collections"][0]
        row=c["documents"][0]
        text='---\ntitle: "Resource ownership"\n---\n\n<!-- comment -->\n## Policy\n\n~~~\n## not a section\n~~~\n\nActual content.'
        ident,data=normalize(c,row,text,self.manifest["selection_date"])
        text=data.decode()
        self.assertTrue(text.startswith("# Resource ownership\n"))
        self.assertNotIn("<!--",text)
        self.assertIn(" ## not a section",text)
        self.assertEqual(ident,source_id("owasp",row["path"]))
        (self.root/"normalized.md").write_bytes(data)
        self.assertEqual(KnowledgeRetriever.from_directory(self.root).document_count,2)
    def test_redirect_refused_and_fixed_host(self):
        c=self.manifest["collections"][0]
        self.assertTrue(pinned_url(c,c["documents"][0]["path"],raw=True).startswith("https://raw.githubusercontent.com/OWASP/CheatSheetSeries/"))
        with self.assertRaisesRegex(ImportFailure,"source_redirect_refused"):
            _NoRedirect().redirect_request(None,None,302,None,None,"https://other.invalid/")
    def test_source_hash_exact_bytes(self):
        row=self.manifest["collections"][0]["documents"][0]
        data=self.sources[row["path"]]
        self.assertEqual(verified(data,row),data.decode())
        with self.assertRaises(ImportFailure):
            verified(b"x"*len(data),row)
    def test_index_scale_over_old_limits(self):
        for i in range(300):
            (self.root/f"doc-{i}.md").write_text(document(f"doc-{i}",body=f"engineer architecture service keyword{i}"),encoding="utf-8")
        index=KnowledgeRetriever.from_directory(self.root)
        self.assertEqual(index.document_count,301)
        self.assertEqual(index.statistics["chunks"],301)
        self.assertEqual(index.search_knowledge("keyword299",1)[0]["id"],"doc-299-usage")
        self.assertEqual(index.search_knowledge("qzzzzq"),[])
    def test_vocabulary_and_posting_limits(self):
        with patch("planforge.rag.MAX_VOCAB",1),self.assertRaisesRegex(KnowledgeCorpusError,"knowledge_vocabulary_limit"):
            KnowledgeRetriever.from_directory(self.root)
        with patch("planforge.rag.MAX_POSTINGS",1),self.assertRaisesRegex(KnowledgeCorpusError,"knowledge_posting_limit"):
            KnowledgeRetriever.from_directory(self.root)
    def test_sparse_scores_match_dense_reference(self):
        for i in range(20):
            (self.root/f"d{i}.md").write_text(document(f"doc-{i}",body=f"sqlite database {'security '*(i%3)} task keyword{i}"),encoding="utf-8")
        index=KnowledgeRetriever.from_directory(self.root)
        query="sqlite security database"
        q=_vector(_counts(query),index._idf)
        dense=[]
        for c in index._rows:
            v=_vector(_counts(c.text),index._idf)
            score=min(1.,max(0.,math.fsum(w*v.get(t,0.) for t,w in q.items())))
            if score>=.15:
                dense.append((c.id,score))
        dense.sort(key=lambda x:(-x[1],x[0]))
        sparse=index.search_knowledge(query,10)
        self.assertEqual([(h["id"],h["score"]) for h in sparse],dense[:10])
    def test_benchmark_reports_anchor_not_exhaustive_recall(self):
        self.install()
        dataset={"cases":[{"id":"q1","query":"resource ownership authorization","curated":[],
                 "upstream":[{"collection":"owasp","path":"cheatsheets/Auth.md"}]},
                 {"id":"q2","query":"qzxvqq","curated":["alpha"],"upstream":[]}],
                 "negative_queries":["qzxvqq"]}
        result=evaluate(KnowledgeRetriever.from_directory(self.root),dataset,5)
        self.assertEqual(result["anchor_hit_rate"],.5)
        self.assertEqual(result["anchor_mrr"],.5)
        self.assertEqual(result["negative_results"][0]["returned_count"],0)

    def test_notice_rechecked_against_pinned_blob_even_if_sidecar_changes(self):
        self.install()
        sidecar = self.root/"imported"/"attribution.json"
        meta = json.loads(sidecar.read_text())
        notice = next(row for row in meta["records"] if row["kind"]=="notices")
        data = b"x"*notice["source_bytes"]
        (self.root/"imported"/notice["file"]).write_bytes(data)
        notice["local_sha256"] = hashlib.sha256(data).hexdigest()
        sidecar.write_text(json.dumps(meta))
        with self.assertRaisesRegex(ImportFailure,"installed_notice_blob_mismatch"):
            verify_import(self.manifest,self.root)

    def test_normalized_document_metadata_bound_to_pinned_source(self):
        self.install()
        sidecar = self.root/"imported"/"attribution.json"
        meta = json.loads(sidecar.read_text())
        record = next(row for row in meta["records"] if row["kind"]=="documents")
        path = self.root/"imported"/record["file"]
        data = path.read_text().replace(record["source"],"https://example.org/incorrect").encode()
        path.write_bytes(data)
        record["local_sha256"] = hashlib.sha256(data).hexdigest()
        sidecar.write_text(json.dumps(meta))
        with self.assertRaisesRegex(ImportFailure,"installed_document_metadata_mismatch"):
            verify_import(self.manifest,self.root)

    def test_normalized_aggregate_limit_before_publication(self):
        with patch("scripts.import_knowledge.MAX_BYTES",256),self.assertRaisesRegex(ImportFailure,"normalized_source_byte_limit"):
            self.install()
        self.assertFalse((self.root/"imported").exists())
        self.assertFalse((self.root.parent/".knowledge-import.lock").exists())

    def test_benchmark_uses_exact_document_identity_and_reports_negative_hits(self):
        (self.root/"prefix.md").write_text(document("prefix",body="unrelated aardvark",title="Animals"))
        (self.root/"other.md").write_text(document("prefix-other",body="quuxxyz protocol",title="Networking"))
        index=KnowledgeRetriever.from_directory(self.root)
        dataset={"cases":[{"id":"q1","query":"quuxxyz","curated":["prefix"],"upstream":[]}],
                 "negative_queries":["quuxxyz"]}
        result=evaluate(index,dataset,5)
        self.assertEqual(result["anchor_hit_rate"],0)
        self.assertEqual(result["anchor_mrr"],0)
        self.assertEqual(index.document_id_for_chunk("prefix-other-usage"),"prefix-other")
        self.assertIsNone(index.document_id_for_chunk("missing"))
        self.assertEqual(result["negative_results"][0]["results"][0]["id"],"prefix-other-usage")

    def test_curated_benchmark_excludes_imported_without_verification(self):
        self.install()
        dataset = {"cases": [
            {"id":"q1","query":"resource ownership authorization","curated":[],
             "upstream":[{"collection":"owasp","path":"cheatsheets/Auth.md"}]},
            {"id":"q2","query":"sqlite transaction database","curated":["alpha"],"upstream":[]}
        ],"negative_queries":["qzxvqq"]}
        report = run_curated(self.root,dataset,5)
        self.assertEqual(report["mode"],"curated_only")
        self.assertEqual(report["baseline"]["statistics"]["documents"],1)
        self.assertEqual(report["baseline"]["anchor_hit_rate"],.5)
        self.assertEqual(report["curated_anchor_subset"]["cases"],1)
        self.assertEqual(report["curated_anchor_subset"]["anchor_hit_rate"],1)
        self.assertNotIn("expanded",report)
        dataset["cases"] = dataset["cases"][:1]
        subset = run_curated(self.root,dataset,5)["curated_anchor_subset"]
        self.assertEqual(subset["cases"],0)
        self.assertIsNone(subset["anchor_hit_rate"])
        self.assertIsNone(subset["anchor_mrr"])

    def test_phase06_tracked_curated_benchmark(self):
        raw = BENCHMARK.read_bytes()
        dataset = json.loads(raw)
        for k in (3,5):
            with self.subTest(top_k=k):
                report = run_curated(ROOT/"knowledge_base",dataset,k)
                baseline = report["baseline"]
                subset = report["curated_anchor_subset"]
                self.assertEqual(baseline["statistics"]["documents"],15)
                self.assertEqual(baseline["cases"],40)
                # Freeze the observed baseline against accidental metric or
                # ranking regressions; intentional dataset changes need review.
                self.assertEqual(sum(row["hit"] for row in baseline["rows"]),15)
                self.assertEqual(baseline["anchor_hit_rate"],.375)
                self.assertAlmostEqual(baseline["anchor_mrr"],.3625)
                self.assertEqual(len(baseline["negative_results"]),4)
                self.assertTrue(all(row["returned_count"]==0 for row in baseline["negative_results"]))
                self.assertEqual(subset["cases"],17)
                self.assertEqual(subset["anchor_hits"],15)
                self.assertAlmostEqual(subset["anchor_hit_rate"],15/17)
                self.assertAlmostEqual(subset["anchor_mrr"],14.5/17)
                self.assertTrue(all(len(row["results"])<=k for row in baseline["rows"]))
                print("PHASE06_CURATED " + json.dumps({
                    "dataset_sha256":hashlib.sha256(raw).hexdigest(),
                    "top_k":k,"statistics":baseline["statistics"],
                    "cases":baseline["cases"],"anchor_hits":sum(row["hit"] for row in baseline["rows"]),
                    "anchor_hit_rate":baseline["anchor_hit_rate"],"anchor_mrr":baseline["anchor_mrr"],
                    "query_p50_ms":baseline["query_p50_ms"],"query_p95_ms":baseline["query_p95_ms"],
                    "index_build_seconds":baseline["index_build_seconds"],
                    "curated_anchor_subset":subset,
                    "missed_ids":[row["id"] for row in baseline["rows"] if not row["hit"]],
                    "negative_results":baseline["negative_results"],
                },sort_keys=True,allow_nan=False),flush=True)

    def test_benchmark_rejects_empty_or_duplicate_case_ids(self):
        index = KnowledgeRetriever.from_directory(self.root)
        case = {"id":"q1","query":"sqlite transaction","curated":["alpha"],"upstream":[]}
        for cases in ([], [case, case]):
            with self.subTest(cases=len(cases)), self.assertRaisesRegex(ValueError,"unique case IDs"):
                evaluate(index,{"cases":cases,"negative_queries":[]},5)

    def test_curated_benchmark_refuses_missing_labelled_document(self):
        dataset = {"cases":[{"id":"q1","query":"sqlite","curated":["missing"],"upstream":[]}],
                   "negative_queries":[]}
        for benchmark in (run_curated, run):
            with self.subTest(mode=benchmark.__name__), self.assertRaisesRegex(ValueError,"curated anchor missing"):
                benchmark(self.root,dataset,5)
