"""Passage search: BM25 keywords always, plus OpenAI embeddings when a client is available."""
from __future__ import annotations
import collections
import hashlib
import json
import math
import re
from .config import ROOT

CACHE = ROOT / ".cache"
STOP = set("a an and are as at be by can do does for from how i if in is it its of on or that "
           "the this to was what when which who why will with".split())


def tokens(text: str) -> list:
    out = []
    for t in re.findall(r"[a-z0-9]+(?:\.[0-9]+)?", text.lower()):
        if t not in STOP:
            out.append(t[:-1] if len(t) > 3 and t.endswith("s") else t)
    return out


class Retriever:
    def __init__(self, passages, client=None, embed_model: str | None = None, cache_dir=CACHE):
        self.passages = list(passages)
        self.client, self.embed_model, self.cache_dir = client, embed_model, cache_dir
        self.docs = [collections.Counter(tokens(f"{p.title} {p.title} {p.text}"))
                     for p in self.passages]
        self.avg = sum(sum(d.values()) for d in self.docs) / max(1, len(self.docs))
        self.df = collections.Counter(t for d in self.docs for t in d)
        self.vectors = None
        self.warning = None

    def _bm25(self, query):
        n, scores = len(self.docs), []
        for d in self.docs:
            length, score = sum(d.values()), 0.0
            for t in set(tokens(query)):
                if t in d:
                    idf = math.log(1 + (n - self.df[t] + 0.5) / (self.df[t] + 0.5))
                    score += idf * d[t] * 2.2 / (d[t] + 1.2 * (0.25 + 0.75 * length / self.avg))
            scores.append(score)
        return scores

    def _embed(self, texts):
        """Embeddings with a disk cache keyed by model and text, so each text is paid once."""
        path = self.cache_dir / "embeddings.json"
        try:
            cache = json.loads(path.read_text())
        except (OSError, ValueError):
            cache = {}
        keys = [hashlib.sha256(f"{self.embed_model}\n{t}".encode()).hexdigest() for t in texts]
        todo = {k: t for k, t in zip(keys, texts) if k not in cache}
        if todo:
            reply = self.client.embeddings.create(model=self.embed_model,
                                                  input=list(todo.values()))
            for k, item in zip(todo, sorted(reply.data, key=lambda d: d.index)):
                cache[k] = item.embedding
        found = [cache[k] for k in keys]
        if todo:
            # Only passages are cached; questions are not kept on disk.
            if len(texts) > 1:
                try:
                    self.cache_dir.mkdir(parents=True, exist_ok=True)
                    path.write_text(json.dumps(cache))
                except OSError:
                    pass
        return found

    def _semantic(self, query):
        if self.client is None or self.warning:
            return None
        try:
            if self.vectors is None:
                self.vectors = self._embed([f"{p.title}\n{p.text}" for p in self.passages])
            q = self._embed([query])[0]
        except Exception as exc:     # any API failure: keyword search still works
            self.warning = f"Embedding search unavailable ({type(exc).__name__}); used keywords."
            return None
        norm = lambda v: math.sqrt(sum(x * x for x in v)) or 1.0
        qn = norm(q)
        return [sum(a * b for a, b in zip(q, v)) / (qn * norm(v)) for v in self.vectors]

    def search(self, query: str, k: int = 5) -> list:
        """Top passages. Keyword and meaning ranks are merged by reciprocal rank fusion."""
        keyword = self._bm25(query)
        semantic = self._semantic(query)
        fused = collections.defaultdict(float)
        for scores, needs_hit in ((keyword, True), (semantic, False)):
            if scores is None:
                continue
            order = sorted(range(len(scores)), key=lambda i: -scores[i])
            for rank, i in enumerate(order):
                if not needs_hit or scores[i] > 0:
                    fused[i] += 1 / (60 + rank)
        return [self.passages[i] for i in sorted(fused, key=lambda i: -fused[i])[:k]]
