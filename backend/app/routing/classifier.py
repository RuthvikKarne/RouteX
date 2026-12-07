from app.routing.models import TaskCategory

_CATEGORY_KEYWORDS: list[tuple[TaskCategory, tuple[str, ...]]] = [
    (
        TaskCategory.CODING,
        ("code", "python", "typescript", "javascript", "sql", "bug", "refactor", "function", "api", "debug"),
    ),
    (
        TaskCategory.MATH,
        ("calculate", "equation", "integral", "derivative", "probability", "matrix", "solve for", "math"),
    ),
    (
        TaskCategory.REASONING,
        ("why", "analyze", "compare", "tradeoff", "architecture", "prove", "evaluate", "deduce"),
    ),
    (
        TaskCategory.SUMMARIZATION,
        ("summarize", "summary", "tl;dr", "tldr", "condense", "key points"),
    ),
    (
        TaskCategory.EXTRACTION,
        ("extract", "parse", "json", "schema", "entities", "table", "structured"),
    ),
    (
        TaskCategory.CREATIVE,
        ("story", "poem", "write a", "creative", "brainstorm", "slogan", "tagline"),
    ),
]


def classify_task(prompt: str) -> TaskCategory:
    """Deterministically classify a prompt into a TaskCategory."""
    lowered = prompt.lower()
    for category, keywords in _CATEGORY_KEYWORDS:
        if any(kw in lowered for kw in keywords):
            return category
    return TaskCategory.GENERAL


def estimate_complexity(
    prompt: str,
    *,
    estimated_input_tokens: int = 0,
    task_category: TaskCategory = TaskCategory.GENERAL,
) -> float:
    """Estimate prompt complexity in [0.0, 1.0] using deterministic heuristics."""
    length_score = min(len(prompt) / 2000.0, 1.0) * 0.35
    context_score = min(estimated_input_tokens / 16000.0, 1.0) * 0.25

    lowered = prompt.lower()
    constraint_markers = ("must", "exactly", "only", "format", "constraint", "step by step", "json")
    constraint_hits = sum(1 for m in constraint_markers if m in lowered)
    constraint_score = min(constraint_hits / 4.0, 1.0) * 0.20

    category_weight = {
        TaskCategory.REASONING: 0.20,
        TaskCategory.CODING: 0.18,
        TaskCategory.MATH: 0.18,
        TaskCategory.EXTRACTION: 0.12,
        TaskCategory.SUMMARIZATION: 0.10,
        TaskCategory.CREATIVE: 0.10,
        TaskCategory.GENERAL: 0.05,
    }[task_category]

    return round(min(length_score + context_score + constraint_score + category_weight, 1.0), 4)
