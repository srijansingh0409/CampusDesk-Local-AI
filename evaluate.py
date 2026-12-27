"""Run all 25 questions with two prompts, log raw outputs and metrics.
A keyword rubric is only a screening aid; review semantic correctness/hallucination manually.
"""
import argparse,csv,json,platform,statistics,time,threading,re,os
from pathlib import Path
import psutil
from assistant import Index,LocalModel,ask,ROOT,MODEL

def rss_mb(backend):
    proc=psutil.Process()
    if backend=="llamacpp": return proc.memory_info().rss/1024**2
    # Ollama is separate. Collect Python + local Ollama server/runner RSS.
    v=proc.memory_info().rss
    for p in psutil.process_iter(["name","memory_info"]):
        try:
            n=(p.info["name"] or "").lower()
            if "ollama" in n and p.pid!=proc.pid and p.info["memory_info"]:v+=p.info["memory_info"].rss
        except (psutil.NoSuchProcess,psutil.AccessDenied):pass
    return v/1024**2

def rubric(row,ans):
    text=ans["answer"].lower()
    not_found=bool(re.search(r"not found in (?:the )?document|not (?:provided|mentioned|specified|available|stated)|no (?:information|mention)|cannot (?:find|answer|determine)|does not (?:mention|specify|provide|contain)",text))
    if row["difficulty"]=="unanswerable":
        return int(not_found), int(not not_found), None
    matches=[any(re.search(r"(?<![a-z0-9])"+re.escape(t)+("" if t=="advanc" else r"(?![a-z0-9])"),text) for t in group.split("|")) for group in row["rubric_terms"]]
    return int(all(matches) and not not_found),None, int(bool(set(row["gold_pages"])&set(ans["cited_pages"])))

def main():
    p=argparse.ArgumentParser();p.add_argument("--backend",choices=["llamacpp","ollama"],default="ollama");p.add_argument("--model",type=Path,default=MODEL);p.add_argument("--out",type=Path,default=ROOT/"results");p.add_argument("--threads",type=int,default=1);p.add_argument("--start",type=int,default=1,help="1-based first question");p.add_argument("--stop",type=int,default=25,help="1-based last question, inclusive");a=p.parse_args()
    rows=json.loads((ROOT/"data/questions.json").read_text())[a.start-1:a.stop];a.out.mkdir(exist_ok=True,parents=True)
    index=Index();model=LocalModel(a.backend,a.model,a.threads)
    # Warm-up is excluded. Random generation disabled; identical query, retrieval and model in both runs.
    print("Model and index loaded; warm-up",flush=True)
    ask(index,model,"What is the total credit count?","baseline")
    print("Warm-up complete; beginning test",flush=True)
    peak=[rss_mb(a.backend)];done=threading.Event()
    def sample():
        while not done.wait(.05):peak[0]=max(peak[0],rss_mb(a.backend))
    thread=threading.Thread(target=sample,daemon=True);thread.start()
    out=[];started=time.time()
    try:
        for row in rows:
            # Interleave paired variants to reduce systematic warm-up/thermal bias.
            for variant in (["baseline","grounded"] if int(row["id"][1:])%2 else ["grounded","baseline"]):
                peak[0]=rss_mb(a.backend)
                r=ask(index,model,row["question"],variant)
                score,unknown_guess,cite_match=rubric(row,r)
                record={**row,**r,"keyword_score":score,"unanswerable_guess_flag":unknown_guess,"citation_match":cite_match,"peak_rss_mb":round(peak[0],2)}
                out.append(record)
                with (a.out/"raw_runs.jsonl").open("a" if len(out)>1 else "w",encoding="utf-8") as f:f.write(json.dumps(record,ensure_ascii=False)+"\n")
                print(f"{row['id']} {variant}: {r['latency_s']:.2f}s | {r['answer'][:130]}",flush=True)
    finally:done.set();thread.join()
    fields=["id","difficulty","variant","question","gold","gold_pages","answer","cited_pages","retrieved_pages","invalid_citations","keyword_score","unanswerable_guess_flag","citation_match","latency_s","peak_rss_mb"]
    with (a.out/"evaluation.csv").open("w",newline="",encoding="utf-8-sig") as f:
        w=csv.DictWriter(f,fieldnames=fields,extrasaction="ignore");w.writeheader();w.writerows(out)
    stats={}
    for v in ("baseline","grounded"):
        rs=[r for r in out if r["variant"]==v];unknown=[r for r in rs if r["difficulty"]=="unanswerable"];known=[r for r in rs if r["difficulty"]!="unanswerable"]
        stats[v]={"questions":len(rs),"keyword_accuracy":sum(r["keyword_score"] for r in rs)/len(rs),"mean_latency_s":statistics.mean(r["latency_s"] for r in rs),"p95_latency_s":sorted([r["latency_s"] for r in rs])[math_ceil(.95*len(rs))-1],"peak_rss_mb":max(r["peak_rss_mb"] for r in rs),"unanswerable_guess_rate":sum(r["unanswerable_guess_flag"] for r in unknown)/len(unknown) if unknown else None,"gold_page_citation_rate":sum(r["citation_match"] for r in known)/len(known) if known else None}
    meta={"platform":platform.platform(),"processor":platform.processor(),"cpu_logical":os.cpu_count(),"total_ram_mib":round(psutil.virtual_memory().total/1024**2),"backend":a.backend,"model":model.model_name,"threads":a.threads,"pages":index.page_count,"passages":len(index.passages),"wall_s":round(time.time()-started,2),"benchmark_note":"Measured in the execution workspace, not on applicant's laptop. Keyword scores and unanswerable guess flags are screening proxies, not manual semantic scores.","stats":stats}
    (a.out/"metrics.json").write_text(json.dumps(meta,indent=2));print(json.dumps(meta,indent=2))
def math_ceil(x):return int(-(-x//1))
if __name__=="__main__":main()
