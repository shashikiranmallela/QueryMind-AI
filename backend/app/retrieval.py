"""TF-IDF table retrieval: rare terms weigh more than common ones."""
import logging, math, re
from collections import Counter
from functools import lru_cache

@lru_cache(maxsize=1)
def _model():
    from fastembed import TextEmbedding
    return TextEmbedding("BAAI/bge-small-en-v1.5")

@lru_cache(maxsize=4096)
def _vector(text):
    v = [float(x) for x in next(iter(_model().embed([text])))]
    n = math.sqrt(sum(x * x for x in v)) or 1
    return tuple(x / n for x in v)

def retrieve(schema, question, foreign_keys=(), top_k=6, embed=_vector):
    """Semantic table search, then add tables linked by foreign keys."""
    tables = {}
    for c in schema:
        tables.setdefault(c["table"], []).append(c)
    method = "all tables"
    chosen = list(tables)
    if len(tables) > top_k:
        try:
            q = embed(question)
            def score(t):
                doc = f"table {t}: " + ", ".join(c["column"] for c in tables[t])
                return sum(a * b for a, b in zip(q, embed(doc.replace("_", " "))))
            chosen = sorted(tables, key=score, reverse=True)[:top_k]
            method = "vector search"
        except Exception as exc:
            logging.warning("Embeddings unavailable, using TF-IDF: %s", exc)
            text = rank_tables(schema, question, top_k)
            chosen = [line.split(":")[0][6:] for line in text.splitlines()]
            method = "TF-IDF fallback"
    hits = set(chosen)
    for a, b in foreign_keys:
        for x, y in ((a, b), (b, a)):
            if x in hits and y in tables and y not in chosen:
                chosen.append(y)
    lines = [f"TABLE {t}: " + ", ".join(f'{c["column"]} ({c["type"]})' for c in tables[t]) for t in chosen]
    lines += [f"RELATION: {a} references {b}" for a, b in foreign_keys if a in chosen and b in chosen]
    return "\n".join(lines), method

def tokens(text):
    text = re.sub(r"([a-z])([A-Z])", r"\1 \2", text)
    return [w[:-1] if len(w) > 3 and w.endswith("s") else w
            for w in re.findall(r"[a-z0-9]+", text.lower())]

def rank_tables(schema, question, max_tables=12):
    tables = {}
    for c in schema:
        tables.setdefault(c["table"], []).append(c)
    docs = {t: Counter(tokens(t) * 3 + [w for c in cols for w in tokens(c["column"])])
            for t, cols in tables.items()}
    df = Counter(w for d in docs.values() for w in d)
    q = set(tokens(question))
    def score(t):
        d = docs[t]
        dot = sum((1 + math.log(d[w])) * math.log(1 + len(docs) / df[w]) for w in q if d[w])
        return dot / math.sqrt(sum(d.values()) or 1)
    chosen = sorted(tables, key=score, reverse=True)[:max_tables]
    return "\n".join(f"TABLE {t}: " + ", ".join(f'{c["column"]} ({c["type"]})' for c in tables[t])
                     for t in chosen)

def retrieve_rules(question, path, top_k=3, embed=_vector):
    """RAG over business definitions: one rule per line, starting with '- '."""
    try:
        with open(path, encoding="utf-8") as f:
            rules = [line[2:].strip() for line in f if line.startswith("- ")]
    except OSError:
        return []
    if len(rules) <= top_k:
        return rules
    try:
        q = embed(question)
        score = lambda r: sum(a * b for a, b in zip(q, embed(r)))
        return sorted(rules, key=score, reverse=True)[:top_k]
    except Exception as exc:
        logging.warning("Embeddings unavailable, matching words: %s", exc)
        words = set(tokens(question))
        return sorted(rules, key=lambda r: len(words & set(tokens(r))), reverse=True)[:top_k]
