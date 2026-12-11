"""Offline local corpus benchmark; no model, credentials or provider calls."""
import argparse
import hashlib
import json
import math
from statistics import median
from time import perf_counter

from planforge.config import ROOT
from planforge.rag import KnowledgeRetriever
from scripts.import_knowledge import read_manifest, source_id, verify_import

BENCHMARK = ROOT/"knowledge_sources"/"benchmark.json"


def evaluate(index, dataset, top_k=5):
    case_ids = [case["id"] for case in dataset["cases"]]
    if not case_ids or len(set(case_ids)) != len(case_ids):
        raise ValueError("Benchmark requires nonempty, unique case IDs")
    rows = []
    latencies = []
    for case in dataset["cases"]:
        expected = set(case["curated"])
        expected.update(source_id(row["collection"],row["path"]) for row in case["upstream"])
        t = perf_counter()
        hits = index.search_knowledge(case["query"],top_k)
        latency = (perf_counter()-t)*1000
        latencies.append(latency)
        rank = next((i for i,hit in enumerate(hits,1)
                     if index.document_id_for_chunk(hit["id"]) in expected),None)
        rows.append({"id":case["id"],"query":case["query"],
                     "expected_document_ids":sorted(expected),"first_anchor_rank":rank,
                     "hit":rank is not None,"latency_ms":round(latency,3),
                     "results":[{k:hit[k] for k in ("id","score","source")} for hit in hits]})
    negatives = []
    for query in dataset["negative_queries"]:
        hits = index.search_knowledge(query,top_k)
        negatives.append({"query":query,"returned_count":len(hits),
                          "results":[{k:hit[k] for k in ("id","score","source")} for hit in hits]})
    n = len(rows)
    ordered = sorted(latencies)
    return {"top_k":top_k,"cases":n,
            "anchor_hit_rate":sum(row["hit"] for row in rows)/n,
            "anchor_mrr":sum(1/row["first_anchor_rank"] if row["hit"] else 0 for row in rows)/n,
            "query_p50_ms":round(median(latencies),3),
            "query_p95_ms":round(ordered[max(0,math.ceil(.95*n)-1)],3),
            "negative_results":negatives,"rows":rows}


def run(root, dataset, top_k):
    t = perf_counter()
    curated = KnowledgeRetriever.from_directory(root,include_imported=False)
    base_build = perf_counter()-t
    baseline = {"statistics":curated.statistics,"index_build_seconds":round(base_build,3),
                **evaluate(curated,dataset,top_k)}
    del curated
    t = perf_counter()
    expanded = KnowledgeRetriever.from_directory(root)
    full_build = perf_counter()-t
    full = {"statistics":expanded.statistics,"index_build_seconds":round(full_build,3),
            **evaluate(expanded,dataset,top_k)}
    return {"measurement":"Local deterministic TF-IDF; document-anchor hit rate/MRR, not exhaustive recall or semantic accuracy.",
            "baseline":baseline,"expanded":full}


def run_curated(root, dataset, top_k):
    """Measure only bundled documents, even if an imported corpus is installed."""
    t = perf_counter()
    curated = KnowledgeRetriever.from_directory(root, include_imported=False)
    build = perf_counter()-t
    # The eligible denominator is defined by the frozen curated labels.
    # Refuse a missing labelled document instead of silently reporting a
    # misleading ranking score for a different corpus.
    labelled = {doc for case in dataset["cases"] for doc in case["curated"]}
    if labelled - curated.document_ids:
        raise ValueError("Benchmark curated anchor missing from indexed corpus")
    baseline = {"statistics":curated.statistics,"index_build_seconds":round(build,3),
                **evaluate(curated,dataset,top_k)}
    eligible_ids = {case["id"] for case in dataset["cases"] if case["curated"]}
    eligible = [row for row in baseline["rows"] if row["id"] in eligible_ids]
    n = len(eligible)
    return {
        "measurement": "Local deterministic TF-IDF; document-anchor hit rate/MRR, not exhaustive recall or semantic accuracy.",
        "mode": "curated_only",
        "baseline": baseline,
        "curated_anchor_subset": {
            "cases": n,
            "anchor_hits": sum(row["hit"] for row in eligible),
            "anchor_hit_rate": sum(row["hit"] for row in eligible)/n if n else None,
            "anchor_mrr": sum(1/row["first_anchor_rank"] if row["hit"] else 0
                              for row in eligible)/n if n else None,
        },
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--top-k",type=int,choices=range(1,11),default=5)
    parser.add_argument("--curated-only", action="store_true",
                        help="Measure the tracked curated corpus; no import verification or import required.")
    args = parser.parse_args()
    root = ROOT/"knowledge_base"
    raw = BENCHMARK.read_bytes()
    dataset = json.loads(raw)
    if args.curated_only:
        report = run_curated(root,dataset,args.top_k)
    else:
        manifest = read_manifest()
        inventory = verify_import(manifest,root)
        report = run(root,dataset,args.top_k)
        report["inventory"] = inventory
    report["dataset_sha256"] = hashlib.sha256(raw).hexdigest()
    report["dataset_version"] = dataset["version"]
    report["dataset_description"] = dataset["description"]
    print(json.dumps(report,indent=2,ensure_ascii=False,allow_nan=False))


if __name__ == "__main__":
    main()
