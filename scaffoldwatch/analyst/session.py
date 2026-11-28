"""One analyst session: screened samples, conversation, and answers with tables and charts."""
from __future__ import annotations
import re
from dataclasses import dataclass, field
from .. import engine
from ..spectrum import parse_peak_text
from . import config, grounding, guard, knowledge, llm, offline, tables
from .retrieval import Retriever

ANALYSIS_REQUEST = (
    "Give a further analysis of the latest sample's screening result. Read the findings, "
    "ion_check and library_matches tables, chart the sample peaks and the library matches, "
    "compare with the benchmark where it matters, and state what to do next.")


@dataclass
class Answer:
    text: str
    tables: list = field(default_factory=list)
    charts: list = field(default_factory=list)
    passages: list = field(default_factory=list)
    mode: str = "offline"             # "ai", "offline" or "refused"
    warnings: list = field(default_factory=list)


def read_precursor(text: str) -> float | None:
    """A '# ... precursor 395.2329' comment in a peak file, if present."""
    found = re.search(r"(?m)^\s*#.*?precursor\D{0,10}?(\d+\.\d+)", text, re.IGNORECASE)
    return float(found.group(1)) if found else None


def _api_problem(exc: Exception) -> str:
    """A helpful message that never repeats the server text (it can echo part of a key)."""
    hints = {"AuthenticationError": "the API key was rejected",
             "PermissionDeniedError": "the key may not use this model",
             "NotFoundError": "the model name was not found; check OPENAI_MODEL",
             "RateLimitError": "rate limit or no remaining credit on the account",
             "APIConnectionError": "could not reach OpenAI",
             "APITimeoutError": "OpenAI took too long to reply",
             "BadRequestError": "OpenAI rejected the request; check OPENAI_MODEL supports tools"}
    name = type(exc).__name__
    reason = hints.get(name) or (str(exc) if isinstance(exc, RuntimeError) else "request failed")
    return f"AI answer unavailable: {reason} ({name}). Showing the offline analysis instead."


class Analyst:
    def __init__(self, settings: config.Settings | None = None, client=None):
        self.settings = settings or config.load()
        self.client = client if client is not None else config.make_client(self.settings)
        self.retriever = Retriever(knowledge.load(), self.client, self.settings.embed_model)
        self.samples: list = []
        self.history: list = []
        self.read: list = []          # every tool result the model has been shown

    @property
    def ai_enabled(self) -> bool:
        return self.client is not None

    def screen(self, name: str, precursor_mz: float | None, peak_text: str,
               hold_out: str | None = None, audience: str = "public"):
        precursor_mz = precursor_mz or read_precursor(peak_text)
        if not precursor_mz:
            raise ValueError("give the precursor [M+H]+ m/z")
        clean = " ".join(re.sub(r"[^\w .,()+-]", " ", name).split()).lstrip("+-")[:60] or "sample"
        sample = tables.screen(clean, precursor_mz, parse_peak_text(peak_text), hold_out,
                               audience)
        self.samples.append(sample)
        return sample

    def analyze(self) -> Answer:
        """Further analysis of the latest screening result."""
        if not self.samples:
            raise ValueError("screen a sample first")
        return self._respond(ANALYSIS_REQUEST, offline.sample_analysis)

    def clear(self) -> None:
        self.samples.clear()
        self.history.clear()
        self.read.clear()

    def ask(self, question: str) -> Answer:
        question = question.strip()[:2000]
        if not question:
            raise ValueError("type a question")
        refused = guard.refusal(question)
        if refused:
            return Answer(refused, mode="refused")
        return self._respond(question, lambda box: offline.answer(question, box))

    def _respond(self, question, fallback) -> Answer:
        warnings = []
        if self.client is not None:
            box = llm.Toolbox(self.samples, self.retriever)
            context = "No sample has been screened yet."
            if self.samples:
                s = self.samples[-1]
                flagged = ", ".join(f"{f['class']} ({f['support']})"
                                    for f in s.result["findings"]) or "none"
                context = (f"Latest sample: {s.name!r}. Engine verdict: {s.result['verdict']}. "
                           f"Families flagged: {flagged}. Compound hidden from library: "
                           f"{s.hold_out or 'none'}. Samples screened: {len(self.samples)}.")
            messages = self.history[-8:] + [
                {"role": "user", "content": f"[Session context: {context}]\n\n{question}"}]
            try:
                text = llm.run(self.client, self.settings.model, messages, box)
            except Exception as exc:     # network, key, quota, model: degrade, do not crash
                warnings.append(_api_problem(exc))
            else:
                text = re.sub(r"!\[[^\]]*\]\([^)]*\)", "", text)     # no remote images
                self.read += box.seen
                sources = self.read + [m["content"] for m in messages if m["role"] == "user"]
                unknown = grounding.unverified(text, sources)
                if unknown:
                    warnings.append("Check these numbers; they were not found in the data the "
                                    "model read: " + ", ".join(unknown))
                if self.samples:
                    text += f"\n\n*{engine.DISCLAIMER}*"
                if self.retriever.warning:
                    warnings.append(self.retriever.warning)
                self.history += [{"role": "user", "content": question},
                                 {"role": "assistant", "content": text}]
                return self._answer(text, box, "ai", warnings)
        # Offline: keyword search only, so nothing leaves the computer.
        local = Retriever(self.retriever.passages)
        box = llm.Toolbox(self.samples, local)
        text = fallback(box)
        if self.samples:
            text += f"\n\n*{engine.DISCLAIMER}*"
        return self._answer(text, box, "offline", warnings)

    @staticmethod
    def _answer(text, box, mode, warnings):
        return Answer(text, list(box.tables.values()), box.charts, list(box.passages.values()),
                      mode, warnings)
