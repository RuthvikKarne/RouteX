# RouteX Routing Algorithm

## 1. Deterministic Baseline (`RoutingEngine`)

1. **Task Classification:** Maps prompts to `general`, `coding`, `reasoning`, `math`, `summarization`, `extraction`, or `creative`.
2. **Complexity Estimation:** Combines prompt length, estimated context tokens, constraint markers, and task category into `[0.0, 1.0]`.
3. **Hard Eligibility Filtering (Pre-Scoring):** Rejects models that are disabled, unhealthy, missing required capabilities, exceeding `context_window`, exceeding `max_latency_ms`, exceeding `max_cost_usd` (computed with `Decimal`), or outside `allowed_providers`.
4. **Scoring:** Normalizes `quality_score`, `cost_score`, `latency_score`, and `reliability_score` to `[0.0, 1.0]` using versioned `RoutingWeights` summing to `1.0`.

## 2. Adaptive Routing (`AdaptiveRouter`)

Uses a contextual UCB1 bandit keyed on `(task_category, complexity_bucket)` over **eligible models only**, with a minimum quality threshold (`min_quality_threshold`), exploration parameter (`exploration_c`), and policy version snapshots for rollback.
