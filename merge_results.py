"""Combine disjoint runs of evaluate.py after all 25 pairs complete."""
import csv, json, statistics, math, argparse
from pathlib import Path

def merge(shards, out):
    records=[]; metadata=[]
    for directory in sorted(shards.glob("s*")):
        if not directory.is_dir(): continue
        records += [json.loads(line) for line in (directory/"raw_runs.jsonl").read_text().splitlines() if line.strip()]
        metadata.append(json.loads((directory/"metrics.json").read_text()))
    expected={f"{a}{n:02d}" for a,num in (("E",10),("H",10),("N",5)) for n in range(1,num+1)}
    keys=[(r["id"],r["variant"]) for r in records]
    assert len(keys)==len(set(keys))==50 and set(keys)=={(q,v) for q in expected for v in ("baseline","grounded")}, "Missing or duplicated benchmark record"
    records.sort(key=lambda r:(r["id"],r["variant"]))
    out.mkdir(exist_ok=True,parents=True)
    (out/"raw_runs.jsonl").write_text("".join(json.dumps(r,ensure_ascii=False)+"\n" for r in records))
    fields=["id","difficulty","variant","question","gold","gold_pages","answer","cited_pages","retrieved_pages","invalid_citations","keyword_score","unanswerable_guess_flag","citation_match","latency_s","peak_rss_mb"]
    with (out/"evaluation.csv").open("w",newline="",encoding="utf-8-sig") as f:
        writer=csv.DictWriter(f,fieldnames=fields,extrasaction="ignore");writer.writeheader();writer.writerows(records)
    stats={}
    for v in ("baseline","grounded"):
        rs=[r for r in records if r["variant"]==v];unknown=[r for r in rs if r["difficulty"]=="unanswerable"];known=[r for r in rs if r["difficulty"]!="unanswerable"]
        stats[v]={"questions":len(rs),"keyword_accuracy":statistics.mean(r["keyword_score"] for r in rs),
            "mean_latency_s":statistics.mean(r["latency_s"] for r in rs),
            "p95_latency_s":sorted(r["latency_s"] for r in rs)[math.ceil(.95*len(rs))-1],
            "peak_rss_mb":max(r["peak_rss_mb"] for r in rs),
            "unanswerable_guess_rate":statistics.mean(r["unanswerable_guess_flag"] for r in unknown),
            "gold_page_citation_rate":statistics.mean(r["citation_match"] for r in known)}
    meta={**metadata[0],"wall_s":max(m["wall_s"] for m in metadata),"workers":len(metadata),
          "benchmark_note":"Five concurrent CPU-only processes, each pinned to a distinct logical CPU and using one inference thread; warmed paired queries; longest worker test time, excluding warm-up. Shared-resource contention and prefix reuse affect latency. RSS per process, not aggregate. Executed in workspace, not applicant laptop. Keyword scores are screening proxies.","stats":stats}
    (out/"metrics.json").write_text(json.dumps(meta,indent=2))
    (out/"shard_metadata.json").write_text(json.dumps(metadata,indent=2))
    print(json.dumps(meta,indent=2))
if __name__=="__main__":
    parser=argparse.ArgumentParser();parser.add_argument("--shards",type=Path,default=Path(__file__).parent/"results/shards");parser.add_argument("--out",type=Path,default=Path(__file__).parent/"results");args=parser.parse_args();merge(args.shards,args.out)
