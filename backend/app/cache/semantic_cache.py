from collections import Counter
from dataclasses import dataclass
from decimal import Decimal
import math
import time


def _trigrams(text: str) -> Counter[str]:
    normalized = " ".join(text.lower().split())
    if len(normalized) < 3:
        return Counter({normalized: 1})
    return Counter(normalized[i : i + 3] for i in range(len(normalized) - 2))


def _cosine_similarity(a: Counter[str], b: Counter[str]) -> float:
    common = set(a.keys()) & set(b.keys())
    dot = sum(a[k] * b[k] for k in common)
    norm_a = math.sqrt(sum(v * v for v in a.values()))
    norm_b = math.sqrt(sum(v * v for v in b.values()))
    if norm_a == 0.0 or norm_b == 0.0:
        return 0.0
    return dot / (norm_a * norm_b)


@dataclass
class CacheEntry:
    prompt: str
    vectors: Counter[str]
    response_content: str
    provider: str
    model: str
    saved_cost_usd: Decimal
    expires_at: float


class SemanticCache:
    """In-memory semantic response cache using trigram cosine similarity."""

    def __init__(self, *, similarity_threshold: float = 0.90, ttl_seconds: float = 300.0) -> None:
        self._threshold = similarity_threshold
        self._ttl_seconds = ttl_seconds
        self._entries: list[CacheEntry] = []
        self.hits = 0
        self.misses = 0
        self.total_saved_usd = Decimal(0)

    def get(self, prompt: str) -> CacheEntry | None:
        now = time.monotonic()
        self._entries = [e for e in self._entries if e.expires_at > now]
        query_vec = _trigrams(prompt)

        best_entry: CacheEntry | None = None
        best_sim = 0.0
        for entry in self._entries:
            sim = _cosine_similarity(query_vec, entry.vectors)
            if sim >= self._threshold and sim > best_sim:
                best_sim = sim
                best_entry = entry

        if best_entry is not None:
            self.hits += 1
            self.total_saved_usd += best_entry.saved_cost_usd
            return best_entry

        self.misses += 1
        return None

    def put(
        self,
        *,
        prompt: str,
        response_content: str,
        provider: str,
        model: str,
        cost_usd: Decimal,
    ) -> None:
        self._entries.append(
            CacheEntry(
                prompt=prompt,
                vectors=_trigrams(prompt),
                response_content=response_content,
                provider=provider,
                model=model,
                saved_cost_usd=cost_usd,
                expires_at=time.monotonic() + self._ttl_seconds,
            )
        )
