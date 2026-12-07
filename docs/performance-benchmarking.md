# RouteX Performance Benchmarking

## Purpose

This benchmark compares three routing strategies using a repeatable synthetic
provider environment:

1. Static baseline: every request goes to Groq Llama 3.1 8B Instant.
2. Deterministic routing: RouteX's rule-based routing engine selects a model.
3. Adaptive routing: contextual UCB1 selects a model and records observed
   rewards, including zero reward for simulated provider failures.

## Run locally

From the repository root:

\`\`\`bash
cd backend
python -m pip install -r requirements-dev.txt
python -m scripts.run_performance_benchmark --samples 100 --failure-rate 0.05
\`\`\`

Write a machine-readable report:

\`\`\`bash
python -m scripts.run_performance_benchmark \\
  --samples 500 \\
  --failure-rate 0.10 \\
  --output artifacts/performance-report.json
\`\`\`

The dataset is balanced across coding, math, extraction and summarization.
The default is 100 prompts (25 per category). Dataset generation and simulated
failures are deterministic so repeated runs with the same inputs are
reproducible.

## Metrics

Each policy reports:

- Pass rate over all attempted requests (failures count as not passed).
- Average quality and latency over successful requests only.
- Total simulated USD cost using the model registry's pricing snapshots.
- Successful request count and provider failure count.
- Pricing coverage, so missing pricing data is not silently treated as free.

## Failure simulation

The adapter injects repeatable provider-unavailable errors based on a stable
SHA-256 digest of provider and benchmark case. This allows the same request to
fail consistently across policies without relying on Python's randomized
hash() implementation.

## Interpretation limits

**These are simulation results, not live provider benchmarks.** The latency
values come from the model registry's expected-latency metadata. The adapter
does not call OpenAI, Gemini, Anthropic, Groq or NVIDIA APIs, and the simulated
quality output is intentionally deterministic. The benchmark is useful for
checking routing logic, metric accounting and failure handling. It does not
prove that adaptive routing is faster, cheaper or higher quality in production.

For real-provider comparisons, use a separate opt-in experiment with explicit
provider credentials, fixed model versions, repeated trials, concurrency
controls and published confidence intervals. Never mix synthetic and live
measurements in the same report.
