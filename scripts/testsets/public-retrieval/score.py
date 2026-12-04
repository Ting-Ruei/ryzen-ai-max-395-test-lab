#!/usr/bin/env python3
"""檢索指標：Recall@10、nDCG@10、MRR@10。只用標準函式庫。

定義（比較 GPU／NPU／CPU 時三方要用同一支）：
- 同分時依 doc_id 字串由小到大排。
- Recall@10 = 前 10 名裡的相關文件數 / 該查詢全部相關文件數（label > 0）。
- nDCG@10：gain = label（線性，同 trec_eval 預設），折扣 log2(名次 + 1)。
- MRR@10：前 10 名第一個相關文件名次的倒數，沒有就是 0。
- 分母 = qrels 裡至少有一個相關文件的查詢數；run 裡缺的查詢算 0，並列出缺幾個。

run 檔格式（JSONL）：{"query_id": "...", "scores": {"doc_id": 分數, ...}}
用法：
  python3 -I score.py --subset-dir <資料夾> --run run.jsonl [--mode retrieval|rerank] [--tag health]
rerank 模式只看 candidates.jsonl 裡的候選；缺候選分數會直接報錯。
"""
import argparse
import json
import math
import os
import sys

K = 10


def read_jsonl(path):
    with open(path, encoding="utf-8") as fh:
        return [json.loads(line) for line in fh if line.strip()]


def read_qrels(path):
    qrels = {}
    with open(path, encoding="utf-8") as fh:
        next(fh)
        for line in fh:
            qid, did, label = line.rstrip("\n").split("\t")
            qrels.setdefault(qid, {})[did] = int(label)
    return qrels


def rank(scores):
    return [d for d, _ in sorted(scores.items(), key=lambda kv: (-kv[1], kv[0]))]


def evaluate(qrels, run, query_ids=None):
    ids = sorted(q for q, rels in qrels.items() if any(v > 0 for v in rels.values()))
    if query_ids is not None:
        ids = [q for q in ids if q in query_ids]
    recall = ndcg = mrr = 0.0
    missing = 0
    for qid in ids:
        if qid not in run:
            missing += 1
            continue
        rels = qrels[qid]
        top = rank(run[qid])[:K]
        total = sum(1 for v in rels.values() if v > 0)
        recall += sum(1 for d in top if rels.get(d, 0) > 0) / total
        dcg = sum(rels.get(d, 0) / math.log2(i + 2) for i, d in enumerate(top))
        ideal = sorted((v for v in rels.values() if v > 0), reverse=True)[:K]
        idcg = sum(v / math.log2(i + 2) for i, v in enumerate(ideal))
        ndcg += dcg / idcg
        mrr += next((1 / (i + 1) for i, d in enumerate(top) if rels.get(d, 0) > 0), 0.0)
    n = len(ids)
    return {
        "queries": n,
        "missing": missing,
        "recall@10": round(recall / n, 4) if n else None,
        "ndcg@10": round(ndcg / n, 4) if n else None,
        "mrr@10": round(mrr / n, 4) if n else None,
    }


def main():
    ap = argparse.ArgumentParser(description="Recall@10 / nDCG@10 / MRR@10")
    ap.add_argument("--subset-dir", required=True)
    ap.add_argument("--run", required=True)
    ap.add_argument("--mode", choices=["retrieval", "rerank"], default="retrieval")
    ap.add_argument("--tag", help="只算帶這個標籤的查詢（例如 health、biology）")
    args = ap.parse_args()

    qrels = read_qrels(os.path.join(args.subset_dir, "qrels.tsv"))
    run = {r["query_id"]: r["scores"] for r in read_jsonl(args.run)}
    if args.mode == "rerank":
        for row in read_jsonl(os.path.join(args.subset_dir, "candidates.jsonl")):
            qid = row["query_id"]
            if qid not in run:
                continue
            want = [c["doc_id"] for c in row["candidates"]]
            lack = [d for d in want if d not in run[qid]]
            if lack:
                sys.exit(f"查詢 {qid} 缺 {len(lack)} 個候選的分數")
            run[qid] = {d: run[qid][d] for d in want}
    ids = None
    if args.tag:
        queries = read_jsonl(os.path.join(args.subset_dir, "queries.jsonl"))
        ids = {q["_id"] for q in queries if args.tag in q.get("tags", [])}
    print(json.dumps(evaluate(qrels, run, ids), ensure_ascii=False))


if __name__ == "__main__":
    main()
