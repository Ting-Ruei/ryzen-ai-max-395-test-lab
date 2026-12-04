#!/usr/bin/env python3
"""重建公開授權的檢索測試集。只用標準函式庫。

用法：python3 -I build.py --raw <原始下載資料夾> --out <輸出資料夾> [--snapshot <快照資料夾>]

- 下載的原始檔放 --raw，一個來源一個資料夾；每個檔都核對 sha256，不符就停。
- 食藥署與國健署兩份是會變動的線上資料，--snapshot 裡有當時的快照時用快照。
- 同樣的輸入與種子，輸出逐位元相同。
"""
import argparse
import collections
import gzip
import hashlib
import html
import importlib.util
import json
import math
import os
import random
import re
import shutil
import sys
import urllib.request
import zipfile
from urllib.parse import urlparse
from xml.etree import ElementTree as ET

SEED = 20261203
CANDIDATES_PER_QUERY = 30
ZH_TW_QUERIES_PER_SOURCE = 60

MIRACL_REV = "5be20db9509754dadad47689368639fcec739c00"
MIRACL_CORPUS_REV = "d921ec7e349ce0d28daf30b2da9da5ee698bef0d"
MEDIQA_REV = "32311a139b583a9ccec133b3f8a21873d4ff3561"

HF = "https://huggingface.co/datasets"
MEDIQA_BASE = f"https://raw.githubusercontent.com/abachaa/MEDIQA2019/{MEDIQA_REV}/MEDIQA_Task3_QA"
MEDIQA_FILES = [
    "MEDIQA2019-Task3-QA-TestSet-wLabels.xml",
    "MEDIQA2019-Task3-QA-TrainingSet1-LiveQAMed.xml",
    "MEDIQA2019-Task3-QA-TrainingSet2-Alexa.xml",
    "MEDIQA2019-Task3-QA-ValidationSet.xml",
]


def sources():
    out = [
        ("miracl_zh", "topics.miracl-v1.0-zh-dev.tsv",
         f"{HF}/miracl/miracl/resolve/{MIRACL_REV}/miracl-v1.0-zh/topics/topics.miracl-v1.0-zh-dev.tsv"),
        ("miracl_zh", "qrels.miracl-v1.0-zh-dev.tsv",
         f"{HF}/miracl/miracl/resolve/{MIRACL_REV}/miracl-v1.0-zh/qrels/qrels.miracl-v1.0-zh-dev.tsv"),
    ]
    out += [("miracl_zh", f"docs-{i}.jsonl.gz",
             f"{HF}/miracl/miracl-corpus/resolve/{MIRACL_CORPUS_REV}/miracl-corpus-v1.0-zh/docs-{i}.jsonl.gz")
            for i in range(10)]
    out += [("mediqa", f, f"{MEDIQA_BASE}/{f}") for f in MEDIQA_FILES]
    out += [
        ("tfda", "tfda_17148.json", "https://data.fda.gov.tw/data/opendata/export/159/json"),
        ("hpa", "hpa_43338.ods",
         "https://www.hpa.gov.tw/Pages/ashx/GetFile.ashx?lang=c&type=1&sid=a9efbc58677d4d92800cd5766a2d10c8"),
    ]
    return out


LIVE = {"tfda_17148.json", "hpa_43338.ods"}

# 只收美國聯邦政府網站的答案（公共領域）。mayoclinic.org 有版權；
# medlineplus.gov 與 nlm.nih.gov/medlineplus 混有 A.D.A.M. 百科與藥品專論等有版權內容，整個不收。
US_GOV_DOMAINS = {
    "rarediseases.info.nih.gov", "ghr.nlm.nih.gov", "www.nhlbi.nih.gov", "www.niddk.nih.gov",
    "www.ninds.nih.gov", "nihseniorhealth.gov", "www.womenshealth.gov", "www.nichd.nih.gov",
    "www.niams.nih.gov", "www.cancer.gov", "www.niaid.nih.gov", "www.nia.nih.gov", "nei.nih.gov",
    "www.nidcd.nih.gov", "www.nimh.nih.gov",
}

# MIRACL 中文開發集裡人工挑出的健康與生物題。
MIRACL_TAGS = {
    "health": ["72463#0", "5476266#0", "6331150#0", "6056078#0", "2929703#0", "5317888#0"],
    "biology": ["138180#0", "509765#0", "1488244#0", "872847#0", "7074783#0", "1099470#0", "1077527#0"],
}


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def fetch(raw, snapshot, pins):
    got = {}
    for folder, name, url in sources():
        d = os.path.join(raw, folder)
        os.makedirs(d, exist_ok=True)
        path = os.path.join(d, name)
        if not os.path.exists(path):
            snap = os.path.join(snapshot, name) if snapshot and name in LIVE else None
            if snap and os.path.exists(snap):
                shutil.copyfile(snap, path)
            else:
                print("下載", name, flush=True)
                with urllib.request.urlopen(url, timeout=300) as resp, open(path + ".part", "wb") as fh:
                    shutil.copyfileobj(resp, fh, 1 << 20)
                os.replace(path + ".part", path)
        digest = sha256_file(path)
        if name in pins and pins[name] != digest:
            sys.exit(f"{name} 的 sha256 跟釘住的值不符（上游變了或下載壞了）：{digest}")
        got[name] = {"folder": folder, "url": url, "sha256": digest, "bytes": os.path.getsize(path), "path": path}
    return got


def norm(s):
    return re.sub(r"[\W_]+", "", s).lower()


def bigrams(s):
    s = norm(s)
    return {s[i:i + 2] for i in range(len(s) - 1)}


def jaccard(a, b):
    return len(a & b) / len(a | b) if a and b else 0.0


def strip_html(s):
    s = re.sub(r"(?is)<(script|style)[^>]*>.*?</\1>", " ", s or "")
    s = re.sub(r"(?i)<br\s*/?>|</(p|div|li|tr|h\d)>", "\n", s)
    s = re.sub(r"<[^>]+>", "", s)
    s = html.unescape(s).replace("\xa0", " ")
    s = re.sub(r"[ \t\r\f\v　]+", " ", s)
    return re.sub(r"\s*\n\s*", "\n", s).strip()


def tokens(text):
    """中日韓字用相鄰兩字，英數用單字。BM25 挑難反例與基準線用。"""
    out = []
    for run in re.findall(r"[a-z0-9]+|[㐀-鿿]+", text.lower()):
        if run[0] < "㐀":
            out.append(run)
        elif len(run) == 1:
            out.append(run)
        else:
            out.extend(run[i:i + 2] for i in range(len(run) - 1))
    return out


class BM25:
    def __init__(self, docs, k1=0.9, b=0.4):
        self.ids = sorted(docs)
        self.post = collections.defaultdict(list)
        self.length = {}
        for did in self.ids:
            tf = collections.Counter(tokens(docs[did]))
            self.length[did] = sum(tf.values())
            for term, n in tf.items():
                self.post[term].append((did, n))
        self.avg = sum(self.length.values()) / len(self.ids)
        self.k1, self.b = k1, b

    def scores(self, query):
        n = len(self.ids)
        acc = collections.defaultdict(float)
        for term in sorted(set(tokens(query))):
            post = self.post.get(term)
            if not post:
                continue
            idf = math.log(1 + (n - len(post) + 0.5) / (len(post) + 0.5))
            for did, tf in post:
                denom = tf + self.k1 * (1 - self.b + self.b * self.length[did] / self.avg)
                acc[did] += idf * tf * (self.k1 + 1) / denom
        return acc


def doc_input(doc):
    return f"{doc['title']}\n{doc['text']}" if doc["title"] else doc["text"]


def build_candidates(subset, rng, positive_source, exclude=None):
    docs = {d["_id"]: d for d in subset["corpus"]}
    index = BM25({i: doc_input(d) for i, d in docs.items()})
    subset["index"] = index
    rows = []
    for q in subset["queries"]:
        qid = q["_id"]
        judged = subset["qrels"][qid]
        cands = [{"doc_id": d, "label": judged[d],
                  "source": positive_source if judged[d] > 0 else "human_judged_negative"}
                 for d in sorted(judged)]
        skip = set(judged) | set(exclude(qid) if exclude else ())
        scored = index.scores(q["text"])
        for did in sorted(scored, key=lambda d: (-scored[d], d)):
            if len(cands) >= CANDIDATES_PER_QUERY:
                break
            if did not in skip:
                cands.append({"doc_id": did, "label": 0, "source": "mined_unjudged"})
                skip.add(did)
        rest = [d for d in index.ids if d not in skip]
        while len(cands) < CANDIDATES_PER_QUERY and rest:
            did = rest.pop(rng.randrange(len(rest)))
            cands.append({"doc_id": did, "label": 0, "source": "random_unjudged"})
        rng.shuffle(cands)
        rows.append({"query_id": qid, "candidates": cands})
    subset["candidates"] = rows


# ---- 繁體中文：食藥署＋國健署闢謠 ----

# 提到商業媒體或轉載的文章整篇不收：政府開放授權涵蓋不到別人的著作。
THIRD_PARTY = re.compile(r"康健|親子天下|元氣網|聯合報|聯合新聞|自由時報|自由健康|蘋果日報|蘋果新聞|中時|中國時報|ETtoday|ettoday|"
                         r"東森|華人健康網|早安健康|常春月刊|良醫|Heho|天下雜誌|商業周刊|今周刊|TVBS|三立|大紀元|轉載|kknews")

def load_tfda(path):
    with open(path, encoding="utf-8-sig") as fh:
        rows = json.load(fh)
    return [(strip_html(r["標題"]), strip_html(r["內容"])) for r in rows]


def load_hpa(path):
    ns = "urn:oasis:names:tc:opendocument:xmlns:table:1.0"
    tx = "urn:oasis:names:tc:opendocument:xmlns:text:1.0"
    with zipfile.ZipFile(path) as z:
        root = ET.fromstring(z.read("content.xml"))
    rows = []
    for row in root.iter(f"{{{ns}}}table-row"):
        cells = []
        for cell in row:
            if cell.tag not in (f"{{{ns}}}table-cell", f"{{{ns}}}covered-table-cell"):
                continue
            text = "\n".join("".join(p.itertext()) for p in cell.findall(f"{{{tx}}}p"))
            cells += [text] * min(int(cell.get(f"{{{ns}}}number-columns-repeated", "1")), 5)
        if any(cells):
            rows.append(cells)
    if rows[0][:2] != ["題目", "答案"]:
        sys.exit("國健署檔案欄位跟預期不同")
    return [(strip_html(r[0]), strip_html(r[1])) for r in rows[1:] if len(r) > 1]


def remove_echo(title, body):
    """拿掉內文開頭照抄問題的句子，免得檢索變成比對原句。"""
    body = re.sub(r"^\s*解答\s*[:：]?\s*", "", body)
    lines = body.split("\n")
    tg = bigrams(title)
    for i in range(min(3, len(lines))):
        short = len(lines[i]) <= len(title) * 2.5
        if short and (jaccard(bigrams(lines[i]), tg) >= 0.5 or (norm(title) and norm(title) in norm(lines[i]))):
            lines[i] = ""
    body = "\n".join(x for x in lines if x.strip())
    core = title.rstrip("?？ 。")
    if len(core) >= 6:
        body = body.replace(title, "").replace(core, "")
    return re.sub(r"\n{2,}", "\n", body).strip()


def zh_tw_health(files, rng):
    items, stats = {}, {}
    for prefix, loader, name in (("tfda", load_tfda, "tfda_17148.json"), ("hpa", load_hpa, "hpa_43338.ods")):
        raw = loader(files[name]["path"])
        seen_title, seen_body, kept = set(), set(), []
        third_party = 0
        for title, body in raw:
            if THIRD_PARTY.search(title + body):
                third_party += 1
                continue
            text = remove_echo(title, body)
            if len(norm(title)) < 6 or len(text) < 50 or norm(title) in seen_title or norm(text) in seen_body:
                continue
            seen_title.add(norm(title))
            seen_body.add(norm(text))
            did = f"{prefix}_{hashlib.sha1((title + chr(0) + text).encode()).hexdigest()[:12]}"
            kept.append((did, title, text))
        items[prefix] = sorted(kept)
        stats[prefix] = {"rows": len(raw), "kept": len(kept), "dropped_mentions_media": third_party}

    picked = []
    for prefix in ("tfda", "hpa"):
        picked += rng.sample(items[prefix], ZH_TW_QUERIES_PER_SOURCE)
    everything = items["tfda"] + items["hpa"]
    title_grams = {did: bigrams(title) for did, title, _ in everything}
    picked_ids = {did for did, _, _ in picked}

    # 標題幾乎一樣的其他文章很可能也是正解，但沒有人標過：從語料拿掉。
    dup = set()
    for did, _, _ in picked:
        for other, _, _ in everything:
            if other not in picked_ids and jaccard(title_grams[did], title_grams[other]) >= 0.5:
                dup.add(other)
    # 抽到的兩題如果彼此幾乎同題，只留一題。
    queries_kept = []
    for did, title, text in picked:
        if any(jaccard(title_grams[did], title_grams[k]) >= 0.5 for k, _, _ in queries_kept):
            dup.add(did)
            continue
        queries_kept.append((did, title, text))
    stats["removed_near_duplicate_titles"] = len(dup)
    corpus = [{"_id": d, "title": "", "text": text, "source": d.split("_")[0]}
              for d, _, text in sorted(everything) if d not in dup]
    queries, qrels, related = [], {}, {}
    for did, title, _ in sorted(queries_kept):
        qid = "q_" + did
        queries.append({"_id": qid, "text": title, "tags": ["health", did.split("_")[0]]})
        qrels[qid] = {did: 1}
        # 同主題的標題不拿來當難反例（可能其實相關）。
        related[qid] = [o for o, _, _ in everything if jaccard(title_grams[did], title_grams[o]) >= 0.3]
    subset = {"corpus": corpus, "queries": queries, "qrels": qrels, "stats": stats}
    build_candidates(subset, rng, "official_question_answer_pair", exclude=related.__getitem__)
    return subset


# ---- 中文：MIRACL ----

def zh_miracl(files, rng):
    with open(files["topics.miracl-v1.0-zh-dev.tsv"]["path"], encoding="utf-8") as fh:
        topics = dict(line.rstrip("\n").split("\t", 1) for line in fh if line.strip())
    qrels = {}
    with open(files["qrels.miracl-v1.0-zh-dev.tsv"]["path"], encoding="utf-8") as fh:
        for line in fh:
            qid, _, did, label = line.split()
            qrels.setdefault(qid, {})[did] = int(label)
    need = {d for rels in qrels.values() for d in rels}
    docs = {}
    for i in range(10):
        with gzip.open(files[f"docs-{i}.jsonl.gz"]["path"], "rt", encoding="utf-8") as fh:
            for line in fh:
                row = json.loads(line)
                if row["docid"] in need:
                    docs[row["docid"]] = {"_id": row["docid"], "title": row["title"], "text": row["text"]}
    if need - set(docs):
        sys.exit(f"MIRACL 語料缺 {len(need - set(docs))} 篇")
    tags = {q: [t for t, ids in MIRACL_TAGS.items() if q in ids] for q in topics}
    wanted = {q for ids in MIRACL_TAGS.values() for q in ids}
    if wanted - set(topics):
        sys.exit(f"標籤清單裡有不存在的查詢：{sorted(wanted - set(topics))}")
    subset = {
        "corpus": [docs[d] for d in sorted(docs)],
        "queries": [{"_id": q, "text": topics[q], "tags": tags[q]} for q in sorted(qrels)],
        "qrels": qrels,
        "stats": {"queries": len(qrels), "judged_docs": len(docs)},
    }
    build_candidates(subset, rng, "human_judged_positive")
    return subset


# ---- 英文：MEDIQA 2019 ----

def en_mediqa(files, rng):
    docs, by_query, stats = {}, {}, collections.Counter()
    for name in MEDIQA_FILES:
        root = ET.parse(files[name]["path"]).getroot()
        for q in root.iter("Question"):
            qtext = " ".join((q.findtext("QuestionText") or "").split())
            if not qtext:
                continue
            key = norm(qtext)
            entry = by_query.setdefault(key, {"text": qtext, "rels": {}})
            for a in q.iter("Answer"):
                stats["answers_total"] += 1
                url = (a.findtext("AnswerURL") or "").strip()
                if urlparse(url).netloc not in US_GOV_DOMAINS:
                    stats["answers_dropped_not_us_gov"] += 1
                    continue
                text = " ".join((a.findtext("AnswerText") or "").split())
                if len(text) < 30:
                    stats["answers_dropped_too_short"] += 1
                    continue
                did = "a_" + hashlib.sha1(norm(text).encode()).hexdigest()[:12]
                docs.setdefault(did, {"_id": did, "title": "", "text": text, "url": url})
                label = {4: 2, 3: 1}.get(int(a.get("ReferenceScore")), 0)
                entry["rels"][did] = max(label, entry["rels"].get(did, 0))
    queries, qrels = [], {}
    for key in sorted(by_query):
        entry = by_query[key]
        if not any(v > 0 for v in entry["rels"].values()):
            continue
        qid = "q_" + hashlib.sha1(key.encode()).hexdigest()[:12]
        queries.append({"_id": qid, "text": entry["text"], "tags": ["health"]})
        qrels[qid] = entry["rels"]
    stats["queries_all"] = len(by_query)
    stats["queries_with_positive"] = len(queries)
    subset = {"corpus": [docs[d] for d in sorted(docs)], "queries": queries, "qrels": qrels, "stats": dict(stats)}
    build_candidates(subset, rng, "human_judged_positive")
    return subset


# ---- 邊界案例（本專案自編） ----

def edge_cases():
    zh_base = "高血壓患者應定期量測血壓，並依醫師指示服用降血壓藥物，不可自行停藥。"
    en_base = "Patients with type 2 diabetes should monitor HbA1c regularly and review metformin dosing. "
    long_zh = "".join(f"第{i}段：{zh_base}" for i in range(1, 501))
    long_en = "".join(f"Section {i}. {en_base}" for i in range(1, 401))
    cases = [
        ("empty", "empty", ""),
        ("spaces", "whitespace_only", "   "),
        ("newlines", "whitespace_only", "\n\n\t\n"),
        ("one_zh", "single_char", "痛"),
        ("one_en", "single_char", "a"),
        ("punct", "punctuation_only", "？！。，……——"),
        ("emoji", "emoji", "💊🩺🫀"),
        ("mixed", "mixed_script", "eGFR<30 mL/min/1.73m² 時 metformin 禁用；HbA1c 目標 <7.0%。"),
        ("fullwidth", "width_pair_a", "ＡＣＥ抑制劑會引起乾咳嗎？"),
        ("halfwidth", "width_pair_b", "ACE抑制劑會引起乾咳嗎?"),
        ("trad", "script_pair_a", "心肌梗塞的典型症狀有哪些？"),
        ("simp", "script_pair_b", "心肌梗塞的典型症状有哪些？"),
        ("dup_1", "duplicate_a", zh_base),
        ("dup_2", "duplicate_b", zh_base),
        ("dup_space", "near_duplicate_whitespace", "  " + zh_base + "\n"),
        ("control", "control_chars", "劑量\t500 mg\r\n每日兩次​飯後"),
        ("rare", "rare_chars", "癥瘕、齲齒、膻中穴、䐃肉"),
        ("long_zh", "very_long", long_zh),
        ("long_en", "very_long", long_en),
        ("long_tail_a", "same_prefix_different_tail_a", long_zh + "結論：建議停藥。"),
        ("long_tail_b", "same_prefix_different_tail_b", long_zh + "結論：不可停藥。"),
    ]
    return [{"_id": i, "kind": k, "chars": len(t), "text": t} for i, k, t in cases]


NOTICES = {
    "zh_tw_health": """# 顯名聲明與授權

衛生福利部食品藥物管理署 2026 食藥闢謠專區資料集（政府資料開放平臺資料集 17148，2026-12-03 取得）
衛生福利部國民健康署 2026 保健闢謠（政府資料開放平臺資料集 43338，2026-12-03 取得）
此開放資料依政府資料開放授權條款 (Open Government Data License) 進行公眾釋出，使用者於遵守本條款各項規定之前提下，得利用之。
政府資料開放授權條款：https://data.gov.tw/license

本子集的改作：去除 HTML、不收提到商業媒體或轉載的文章、拿掉內文開頭照抄問題的句子、去重、抽樣、以官方問答配對當正例。
內容僅供檢索系統測試，不是醫療建議。
""",
    "zh_miracl": """# 授權與出處

查詢與相關性標註：MIRACL v1.0（zh, dev），Apache-2.0。Zhang et al., TACL 2023。
https://huggingface.co/datasets/miracl/miracl
段落文字：中文維基百科（經 miracl/miracl-corpus 切段），CC BY-SA 3.0，作者為各條目的維基百科貢獻者。
https://creativecommons.org/licenses/by-sa/3.0/
再散布時段落文字維持 CC BY-SA。本子集的改作：只取開發集標註過的段落，另加程式挑選的未標註候選。
""",
    "en_mediqa": """# Attribution

MEDIQA 2019 Task 3 (Ben Abacha, Shivade, Demner-Fushman, BioNLP 2019), CC BY 4.0.
https://github.com/abachaa/MEDIQA2019
Changes: kept only answers whose source URL is a US federal government site (see `url` per document),
removed duplicates, mapped ratings 4->2, 3->1, 2/1->0, added unjudged mined candidates.
Not medical advice.
""",
}


def write_jsonl(path, rows):
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        for row in rows:
            fh.write(json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n")


def main():
    ap = argparse.ArgumentParser(description="重建公開檢索測試集")
    ap.add_argument("--raw", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--snapshot")
    ap.add_argument("--no-pins", action="store_true", help="第一次建立時用：不核對 sha256")
    args = ap.parse_args()
    here = os.path.dirname(os.path.abspath(__file__))

    spec = importlib.util.spec_from_file_location("score", os.path.join(here, "score.py"))
    score = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(score)

    pins = {}
    if not args.no_pins:
        with open(os.path.join(here, "source_pins.json"), encoding="utf-8") as fh:
            pins = json.load(fh)
        missing = [n for _, n, _ in sources() if n not in pins]
        if missing:
            sys.exit(f"source_pins.json 缺：{missing}")
    files = fetch(args.raw, args.snapshot, pins)

    makers = {"zh_tw_health": zh_tw_health, "zh_miracl": zh_miracl, "en_mediqa": en_mediqa}
    summary, baseline = {}, {}
    for name, maker in makers.items():
        subset = maker(files, random.Random(f"{SEED}:{name}"))
        d = os.path.join(args.out, name)
        os.makedirs(d, exist_ok=True)
        write_jsonl(os.path.join(d, "corpus.jsonl"), subset["corpus"])
        write_jsonl(os.path.join(d, "queries.jsonl"), subset["queries"])
        write_jsonl(os.path.join(d, "candidates.jsonl"), subset["candidates"])
        with open(os.path.join(d, "qrels.tsv"), "w", encoding="utf-8", newline="\n") as fh:
            fh.write("query-id\tcorpus-id\tscore\n")
            for qid in sorted(subset["qrels"]):
                for did in sorted(subset["qrels"][qid]):
                    fh.write(f"{qid}\t{did}\t{subset['qrels'][qid][did]}\n")
        with open(os.path.join(d, "NOTICE.md"), "w", encoding="utf-8", newline="\n") as fh:
            fh.write(NOTICES[name])

        sources_count = collections.Counter(c["source"] for r in subset["candidates"] for c in r["candidates"])
        sizes = sorted(len(doc_input(x)) for x in subset["corpus"])
        summary[name] = {
            "publishable": True,
            "queries": len(subset["queries"]),
            "corpus": len(subset["corpus"]),
            "candidates_by_source": dict(sorted(sources_count.items())),
            "doc_chars_p50": sizes[len(sizes) // 2],
            "doc_chars_p90": sizes[len(sizes) * 9 // 10],
            "doc_chars_max": sizes[-1],
            "build_stats": subset["stats"],
        }

        # BM25 基準線：只用來確認這份集子沒壞、不是太簡單。
        full = {q["_id"]: {} for q in subset["queries"]}
        rer = {}
        cand = {r["query_id"]: [c["doc_id"] for c in r["candidates"]] for r in subset["candidates"]}
        for q in subset["queries"]:
            s = subset["index"].scores(q["text"])
            full[q["_id"]] = {d_: s.get(d_, 0.0) for d_ in subset["index"].ids}
            rer[q["_id"]] = {d_: s.get(d_, 0.0) for d_ in cand[q["_id"]]}
        baseline[name] = {"retrieval": score.evaluate(subset["qrels"], full),
                          "rerank": score.evaluate(subset["qrels"], rer)}
        for tag in ("health", "biology"):
            ids = {q["_id"] for q in subset["queries"] if tag in q["tags"]}
            if ids and len(ids) < len(subset["queries"]):
                baseline[name][f"retrieval_{tag}"] = score.evaluate(subset["qrels"], full, ids)

    os.makedirs(os.path.join(args.out, "edge_cases"), exist_ok=True)
    cases = edge_cases()
    write_jsonl(os.path.join(args.out, "edge_cases", "edge_cases.jsonl"), cases)
    summary["edge_cases"] = {"publishable": True, "cases": len(cases), "license": "本專案自編，CC0-1.0"}

    outputs = {}
    for name in sorted(summary):
        for f in sorted(os.listdir(os.path.join(args.out, name))):
            p = os.path.join(args.out, name, f)
            outputs[f"{name}/{f}"] = {"sha256": sha256_file(p), "bytes": os.path.getsize(p)}
    manifest = {
        "name": "amd395-public-retrieval-fixtures",
        "version": 1,
        "seed": SEED,
        "candidates_per_query": CANDIDATES_PER_QUERY,
        "sampling": {
            "zh_tw_health": f"食藥署、國健署各隨機抽 {ZH_TW_QUERIES_PER_SOURCE} 題；標題 bigram Jaccard>=0.5 視為同題，從語料移除",
            "zh_miracl": "MIRACL zh dev 全部查詢；語料 = 開發集標註過的全部段落",
            "en_mediqa": "四個檔全部問題中，濾成美國聯邦政府來源後仍有正例者全收；語料 = 全部濾後答案",
            "hard_negatives": "人工標的反例全收；再用 BM25 挑未標註文件補到每題 30 個",
        },
        "sources": {
            "miracl": {"url": f"{HF}/miracl/miracl", "revision": MIRACL_REV, "license": "Apache-2.0（標註）",
                       "redistribute": True, "commercial": True},
            "miracl-corpus": {"url": f"{HF}/miracl/miracl-corpus", "revision": MIRACL_CORPUS_REV,
                              "license": "段落為維基百科 CC BY-SA 3.0", "redistribute": True, "commercial": True},
            "mediqa2019": {"url": "https://github.com/abachaa/MEDIQA2019", "revision": MEDIQA_REV,
                           "license": "CC BY 4.0；只收美國聯邦政府來源的答案", "redistribute": True, "commercial": True},
            "tfda-17148": {"url": "https://data.gov.tw/dataset/17148", "revision": "2026-12-03 快照",
                           "license": "政府資料開放授權條款第1版", "redistribute": True, "commercial": True},
            "hpa-43338": {"url": "https://data.gov.tw/dataset/43338", "revision": "2026-12-03 快照",
                          "license": "政府資料開放授權條款第1版", "redistribute": True, "commercial": True},
        },
        "source_files": {n: {k: v[k] for k in ("url", "sha256", "bytes")} for n, v in sorted(files.items())},
        "scripts": {f: sha256_file(os.path.join(here, f)) for f in ("build.py", "score.py", "source_pins.json") if os.path.exists(os.path.join(here, f))},
        "subsets": summary,
        "not_publishable": {
            "sources_snapshot": {
                "label": "不可公開",
                "files": sorted(LIVE),
                "reason": "原始快照裡含有提到商業媒體或轉載、沒有收進測試集的篇目；只留本機供重建，不在這個資料夾裡",
            }
        },
        "bm25_baseline": baseline,
        "outputs": outputs,
    }
    with open(os.path.join(args.out, "manifest.json"), "w", encoding="utf-8", newline="\n") as fh:
        json.dump(manifest, fh, ensure_ascii=False, indent=2, sort_keys=True)
        fh.write("\n")
    print(json.dumps({"subsets": summary, "bm25_baseline": baseline}, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
