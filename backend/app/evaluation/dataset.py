from pydantic import BaseModel, Field

from app.routing.models import TaskCategory


class BenchmarkItem(BaseModel):
    """Single reproducible benchmark test item."""

    item_id: str
    prompt: str
    expected_category: TaskCategory
    expected_substrings: list[str] = Field(default_factory=list)
    require_json: bool = False


class BenchmarkDataset(BaseModel):
    """Versioned benchmark dataset."""

    name: str
    version: str
    items: list[BenchmarkItem]


def default_benchmark_dataset() -> BenchmarkDataset:
    """Small deterministic baseline dataset for reproducible evaluation."""
    return BenchmarkDataset(
        name="routex-core-eval",
        version="1.0.0",
        items=[
            BenchmarkItem(
                item_id="code-1",
                prompt="Write a Python function to add two numbers.",
                expected_category=TaskCategory.CODING,
                expected_substrings=["def "],
            ),
            BenchmarkItem(
                item_id="math-1",
                prompt="Calculate 12 * 12.",
                expected_category=TaskCategory.MATH,
                expected_substrings=["144"],
            ),
            BenchmarkItem(
                item_id="extract-1",
                prompt="Extract name and role as JSON: Alice is an Engineer.",
                expected_category=TaskCategory.EXTRACTION,
                require_json=True,
            ),
            BenchmarkItem(
                item_id="sum-1",
                prompt="Summarize: RouteX routes LLM requests based on cost and quality.",
                expected_category=TaskCategory.SUMMARIZATION,
                expected_substrings=["RouteX"],
            ),
        ],
    )
