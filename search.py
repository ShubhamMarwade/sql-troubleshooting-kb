"""Search the KB in plain English. Add --ai for an answer grounded ONLY in the top articles."""
import argparse, json, math, os, re, urllib.error, urllib.request
from collections import Counter

STOP = set("a an the is are of to in on for and or with my i it this that when but not do does how why what after even".split())

def tok(text):
    out = []
    for w in re.findall(r"[a-z0-9]+", text.lower()):
        if w in STOP: continue
        for suf in ("ing", "es", "s", "ed"):
            if w.endswith(suf) and len(w) - len(suf) >= 3:
                w = w[: -len(suf)]; break
        out.append(w)
    return out

class Index:
    def __init__(self, path="kb/index.json"):
        self.docs = json.load(open(path))
        self.vecs = [Counter(tok(d["title"] * 2 + " " + d["symptom"] + " " + d["keywords"] + " " + d["cause"])) for d in self.docs]
        df = Counter(t for v in self.vecs for t in v)
        n = len(self.docs)
        self.idf = {t: math.log((1 + n) / (1 + c)) + 1 for t, c in df.items()}

    def _w(self, v): return {t: c * self.idf.get(t, 1) for t, c in v.items()}

    def search(self, q, k=3):
        qv = self._w(Counter(tok(q))); qn = math.sqrt(sum(x * x for x in qv.values())) or 1
        scored = []
        for d, v in zip(self.docs, self.vecs):
            dv = self._w(v); dn = math.sqrt(sum(x * x for x in dv.values())) or 1
            scored.append((sum(qv[t] * dv.get(t, 0) for t in qv) / (qn * dn), d))
        return sorted(scored, key=lambda x: -x[0])[:k]

def load_env(path=".env"):
    """Tiny .env reader so the project needs no extra packages."""
    if not os.path.exists(path): return
    for line in open(path):
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            k, v = line.split("=", 1)
            os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))

def ai_answer(q, hits):
    load_env()
    key = os.environ.get("GROQ_API_KEY")
    if not key: return "No GROQ_API_KEY found. Copy .env.example to .env and add your key."
    ctx = "\n\n".join(f"[{d['id']}] {d['title']}\nSymptom: {d['symptom']}\nCause: {d['cause']}\nFix: {d['fix']}" for _, d in hits)
    prompt = (f"Answer the SQL problem using ONLY the KB articles below. Cite article IDs like [KB-003]. "
              f"If none of them fit, say so and recommend escalating.\n\nKB:\n{ctx}\n\nProblem: {q}")
    body = json.dumps({"model": os.environ.get("GROQ_MODEL", "openai/gpt-oss-120b"),
                       "messages": [{"role": "user", "content": prompt}],
                       "temperature": 0.2, "max_tokens": 1500}).encode()
    req = urllib.request.Request("https://api.groq.com/openai/v1/chat/completions", body,
        {"Authorization": f"Bearer {key}", "Content-Type": "application/json", "User-Agent": "sql-kb/1.0"})
    try:
        return json.load(urllib.request.urlopen(req, timeout=30))["choices"][0]["message"]["content"]
    except urllib.error.HTTPError as e:
        detail = e.read().decode(errors="ignore")[:300]
        hint = ("\nHint: the model may be retired. Run `python search.py --models` to list current ones "
                "and set GROQ_MODEL in .env.") if e.code in (400, 404) else ""
        return f"AI request failed ({e.code}): {detail}{hint}"
    except Exception as e:
        return f"AI request failed: {e}"

def list_models():
    load_env()
    req = urllib.request.Request("https://api.groq.com/openai/v1/models",
        headers={"Authorization": f"Bearer {os.environ.get('GROQ_API_KEY','')}", "User-Agent": "sql-kb/1.0"})
    for m in sorted(x["id"] for x in json.load(urllib.request.urlopen(req, timeout=30))["data"]): print(m)

if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("query", nargs="?"); ap.add_argument("--models", action="store_true"); ap.add_argument("--ai", action="store_true")
    a = ap.parse_args()
    if a.models: list_models(); raise SystemExit
    if not a.query: ap.error("give a query or use --models")
    hits = Index().search(a.query)
    for s, d in hits: print(f"{s:.2f}  {d['id']}  {d['title']}")
    if a.ai: print("\nAI answer (grounded in KB):\n" + ai_answer(a.query, hits))
