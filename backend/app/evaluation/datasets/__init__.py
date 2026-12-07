"""Versioned evaluation datasets for RouteX benchmarks."""

from __future__ import annotations

from dataclasses import dataclass

from app.routing.models import TaskCategory


@dataclass(frozen=True)
class DatasetItem:
    item_id: str
    category: TaskCategory
    prompt: str
    expected_keywords: tuple[str, ...]


def _build_dataset_v1_100() -> list[DatasetItem]:
    coding_topics = [
        ("binary search", ("def", "mid", "return")),
        ("merge sort", ("def", "merge", "left")),
        ("quicksort", ("def", "pivot", "return")),
        ("LRU cache", ("class", "get", "put")),
        ("debounce function", ("function", "timeout", "return")),
        ("linked list reversal", ("next", "prev", "head")),
        ("BFS traversal", ("queue", "visited", "append")),
        ("DFS traversal", ("visited", "stack", "return")),
        ("two sum", ("dict", "target", "return")),
        ("valid parentheses", ("stack", "return", "False")),
        ("rate limiter", ("tokens", "time", "allow")),
        ("SQL pagination", ("SELECT", "LIMIT", "OFFSET")),
        ("async retry decorator", ("async", "await", "retry")),
        ("JSON schema validator", ("type", "required", "properties")),
        ("trie insert and search", ("children", "insert", "search")),
        ("fibonacci memoized", ("memo", "return", "n")),
        ("matrix transpose", ("zip", "return", "matrix")),
        ("topological sort", ("indegree", "queue", "order")),
        ("sliding window max", ("deque", "window", "max")),
        ("min heap", ("heapq", "heappush", "heappop")),
        ("URL slugifier", ("lower", "replace", "strip")),
        ("CSV parser", ("split", "row", "return")),
        ("JWT expiry check", ("exp", "time", "decode")),
        ("idempotency key middleware", ("header", "cache", "response")),
        ("circuit breaker", ("state", "open", "failure")),
    ]
    reasoning_topics = [
        ("CAP theorem", ("consistency", "availability", "partition")),
        ("eventual consistency", ("replica", "converge", "latency")),
        ("two-phase commit", ("coordinator", "prepare", "commit")),
        ("deadlock conditions", ("mutual", "hold", "circular")),
        ("ACID vs BASE", ("atomicity", "isolation", "availability")),
        ("consistent hashing", ("ring", "node", "key")),
        ("backpressure in streams", ("producer", "consumer", "buffer")),
        ("optimistic vs pessimistic locking", ("conflict", "lock", "version")),
        ("vector clocks", ("causal", "order", "timestamp")),
        ("write-ahead logging", ("durability", "log", "crash")),
        ("bloom filter false positives", ("hash", "bit", "false")),
        ("tail latency amplification", ("p99", "fanout", "latency")),
        ("Amdahl's law", ("parallel", "serial", "speedup")),
        ("Little's law", ("concurrency", "throughput", "latency")),
        ("zero-trust networking", ("verify", "identity", "least")),
        ("blue-green deployment", ("traffic", "rollback", "environment")),
        ("canary release", ("percentage", "monitor", "rollback")),
        ("idempotent retries", ("duplicate", "safe", "key")),
        ("cache stampede", ("ttl", "lock", "miss")),
        ("read-through vs write-behind", ("cache", "database", "async")),
        ("gossip protocol", ("peer", "state", "cluster")),
        ("raft leader election", ("term", "vote", "heartbeat")),
        ("horizontal vs vertical scaling", ("nodes", "cpu", "scale")),
        ("cold start mitigation", ("warm", "container", "latency")),
        ("token bucket vs leaky bucket", ("burst", "rate", "capacity")),
    ]
    summarization_topics = [
        "microservices migration",
        "PostgreSQL indexing",
        "Kubernetes autoscaling",
        "TLS handshake",
        "GraphQL vs REST",
        "OAuth2 authorization code flow",
        "CDN edge caching",
        "WebSocket vs SSE",
        "gRPC protobuf benefits",
        "Docker multi-stage builds",
        "CI/CD pipeline stages",
        "observability pillars",
        "structured logging",
        "feature flags",
        "database sharding",
        "connection pooling",
        "API gateway responsibilities",
        "semantic versioning",
        "chaos engineering",
        "SRE error budgets",
        "distributed tracing",
        "red-green-refactor",
        "dependency injection",
        "immutability in state",
        "graceful shutdown",
    ]
    general_topics = [
        "HTTP 429 status code",
        "RESTful idempotency",
        "environment variables",
        "CORS preflight",
        "DNS resolution",
        "load balancer health checks",
        "JSON vs YAML",
        "UTF-8 encoding",
        "cron expression syntax",
        "git rebase vs merge",
        "SSH key authentication",
        "reverse proxy",
        "systemd service unit",
        "regex greedy vs lazy",
        "SQL INNER vs LEFT JOIN",
        "unit vs integration tests",
        "semantic HTML",
        "ARIA labels",
        "browser localStorage",
        "HTTP/2 multiplexing",
        "gzip vs brotli",
        "rate limit headers",
        "webhook signatures",
        "API key rotation",
        "open-source licenses",
    ]

    items: list[DatasetItem] = []
    for i, (topic, kw) in enumerate(coding_topics, start=1):
        items.append(
            DatasetItem(
                item_id=f"code-{i:03d}",
                category=TaskCategory.CODING,
                prompt=f"Write a clean implementation of {topic} in Python.",
                expected_keywords=kw,
            )
        )
    for i, (topic, kw) in enumerate(reasoning_topics, start=1):
        items.append(
            DatasetItem(
                item_id=f"reason-{i:03d}",
                category=TaskCategory.REASONING,
                prompt=f"Explain {topic} and its trade-offs in distributed systems.",
                expected_keywords=kw,
            )
        )
    for i, topic in enumerate(summarization_topics, start=1):
        items.append(
            DatasetItem(
                item_id=f"sum-{i:03d}",
                category=TaskCategory.SUMMARIZATION,
                prompt=f"Summarize the key concepts of {topic} in 3 bullet points.",
                expected_keywords=("key", "summary", "bullet"),
            )
        )
    for i, topic in enumerate(general_topics, start=1):
        items.append(
            DatasetItem(
                item_id=f"gen-{i:03d}",
                category=TaskCategory.GENERAL,
                prompt=f"Briefly explain what {topic} is and when to use it.",
                expected_keywords=("use", "when"),
            )
        )
    return items


DATASET_V1_100: list[DatasetItem] = _build_dataset_v1_100()


def _build_dataset_v2_300() -> list[DatasetItem]:
    base = _build_dataset_v1_100()
    items = list(base)
    difficulties = ("beginner", "intermediate", "production-grade")
    for round_idx, diff in enumerate(difficulties[1:], start=2):
        for item in base:
            items.append(
                DatasetItem(
                    item_id=f"{item.item_id}-r{round_idx}",
                    category=item.category,
                    prompt=f"[{diff}] {item.prompt}",
                    expected_keywords=item.expected_keywords,
                )
            )
    return items


DATASET_V2_300: list[DatasetItem] = _build_dataset_v2_300()
