import importlib.util
import numpy as np, re, json, unicodedata, time, hashlib, sys, tracemalloc
from pathlib import Path
from rank_bm25 import BM25Okapi


def words(s):
    return re.findall(
        "[a-z0-9]+",
        unicodedata.normalize("NFD", s.lower().replace("đ", "d"))
        .encode("ascii", "ignore")
        .decode(),
    )


def policies(day="2025-06-01"):
    d = {}
    for f in sorted(Path("data/policies").glob("*.md")):
        k, date = f.stem.split("-", 1)
        if date <= day:
            d[k] = dict(
                id=k,
                date=date,
                text=f.read_text(encoding="utf8").strip()[2:].replace("\n", " · "),
            )
    return list(d.values())


def accepted(s, allowed):
    return set(re.findall(r"P\d+", s)) == {allowed} and not re.search(
        r"P\d+", s.replace(allowed, "")
    )


class Search:
    def __init__(self):
        self.docs = policies()
        self.bm = BM25Okapi([words(d["text"]) for d in self.docs])
        self.methods = ["BM25"]
        try:
            import onnxruntime as ort
            from tokenizers import Tokenizer

            opt = ort.SessionOptions()
            opt.intra_op_num_threads = 2
            self.net = ort.InferenceSession("data/model_qint8_avx512_vnni.onnx", opt)
            self.token = Tokenizer.from_file("data/tokenizer.json")
            # Limit input IDs in embed() for short local policies.
            self.vec = np.array(
                [self.embed("passage: " + d["text"]) for d in self.docs]
            )
            self.methods += ["E5", "RRF"]
        except Exception as e:
            print("BM25 only", e)

    def embed(self, t):
        ids = np.array([self.token.encode(t).ids[:192]], np.int64)
        vec = self.net.run(
            None,
            dict(
                input_ids=ids,
                attention_mask=np.ones_like(ids),
                token_type_ids=np.zeros_like(ids),
            ),
        )[0].mean(1)[0]
        return vec / np.linalg.norm(vec)

    def query(self, q):
        s = {"BM25": self.bm.get_scores(words(q))}
        if "E5" in self.methods:
            s["E5"] = self.vec @ self.embed("query: " + q)
            s["RRF"] = sum(1 / (61 + np.argsort(np.argsort(-v))) for v in s.values())
        out = {}
        for k, v in s.items():
            ix = np.argsort(-v)[:10]
            out[k] = dict(top=[self.docs[i]["id"] for i in ix], score=float(v[ix[0]]))
        return out


def stats(rows, k, threshold):
    def safe(a, b):
        return round(a / max(1, b), 4)

    pos = [r for r in rows if r["gold"]]
    refused = [r for r in rows if r[k]["score"] < threshold]
    correct = sum(not r["gold"] for r in refused)
    top = sum(r[k]["top"][0] == r["gold"] and r[k]["score"] >= threshold for r in pos)
    return dict(
        threshold=threshold,
        recall5=safe(sum(r["gold"] in r[k]["top"][:5] for r in pos), len(pos)),
        mrr10=safe(
            sum(
                1 / (r[k]["top"].index(r["gold"]) + 1)
                for r in pos
                if r["gold"] in r[k]["top"]
            ),
            len(pos),
        ),
        refusal_precision=safe(correct, len(refused)),
        refusal_recall=safe(correct, len(rows) - len(pos)),
        citation_accuracy=safe(top, len(pos)),
        utility=safe(top + correct, len(rows)),
    )


def run():
    s = Path("data/eval.json").read_text(encoding="utf8")
    assert (
        hashlib.sha256(s.encode()).hexdigest()
        == Path("data/eval.sha256").read_text().strip()
    )
    engine = Search()
    engine.query("thử")
    timings = []
    rows = []
    for r in json.loads(s):
        start = time.perf_counter()
        r.update(engine.query(r["question"]))
        timings.append(1000 * (time.perf_counter() - start))
        rows.append(r)
    dev, test = ([r for r in rows if r["split"] == k] for k in ["dev", "test"])
    scores = {}
    for k in engine.methods:
        choices = [stats(dev, k, t) for t in sorted({r[k]["score"] for r in dev} | {0})]
        winner = max(choices, key=lambda r: (r["utility"], r["refusal_recall"]))
        scores[k] = stats(test, k, winner["threshold"])
    best = engine.methods[-1]
    docs = {d["id"]: d for d in engine.docs}
    for r in rows:
        for k in engine.methods:
            row = r[k]
            row["cite"] = (
                row["top"][0] if row["score"] >= scores[k]["threshold"] else None
            )
    metrics = dict(
        methods=scores,
        latency_ms=np.percentile(timings, [50, 95]).tolist(),
        test=len(test),
        cases=len(rows),
    )
    try:
        import resource

        metrics["peak_retrieval_rss_linux_kib"] = resource.getrusage(
            resource.RUSAGE_SELF
        ).ru_maxrss
    except ImportError:
        pass
    if Path("data/qwen.gguf").exists() and importlib.util.find_spec("llama_cpp"):
        from llama_cpp import Llama

        llm = Llama(
            model_path="data/qwen.gguf", n_ctx=1024, n_threads=3, verbose=False, seed=42
        )
        for r in [i for i in test if i[best]["cite"]][:12]:
            k = r[best]["cite"]
            prompt = (
                "Answer in Vietnamese using ONLY the following context. Give a complete sentence followed by the citation ["
                + k
                + "]. Context: "
                + docs[k]["text"]
                + "\nQuestion: "
                + r["question"]
                + "\nAnswer in Vietnamese:"
            )
            answer = llm.create_chat_completion(
                messages=[dict(role="user", content=prompt)],
                max_tokens=75,
                temperature=0,
            )["choices"][0]["message"]["content"]
            r["draft"] = answer
            r["valid_code"] = accepted(answer, k) and len(words(answer)) > 4
        metrics["drafts"] = sum("draft" in r for r in test)
        metrics["valid_codes"] = sum(r.get("valid_code", False) for r in test)
    import csv

    with open("reports/review.csv", "w", encoding="utf8", newline="") as f:
        w = csv.writer(f)
        w.writerow(
            [
                "query",
                "expected",
                "retrieved",
                "draft",
                "code_ok",
                "human_faithful",
                "notes",
            ]
        )
        for r in test:
            w.writerow(
                [
                    r["question"],
                    r["answer"],
                    r[best]["cite"],
                    r.get("draft"),
                    r.get("valid_code"),
                    "",
                    "",
                ]
            )
    return metrics, dict(rows=rows, docs=docs)


if __name__ == "__main__":
    e = Search()
    m = json.loads(Path("reports/metrics.json").read_text())
    for q in sys.stdin:
        k = e.methods[-1]
        r = e.query(q)[k]
        key = r["top"][0]
        print(
            next(d for d in e.docs if d["id"] == key)
            if r["score"] >= m["methods"][k]["threshold"]
            else "Thiếu bằng chứng"
        )
