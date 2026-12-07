export const API_BASE =
  process.env.NEXT_PUBLIC_API_URL ??
  "https://routex-backend-anlr.onrender.com/api/v1";

export interface AnalyticsOverview {
  total_requests: number;
  total_cost_usd: string;
  avg_latency_ms: number;
  success_rate: number;
  fallback_rate: number;
}

export interface CandidateScore {
  provider: string;
  model_id: string;
  quality_score: number;
  cost_score: number;
  latency_score: number;
  reliability_score: number;
  final_score: number;
}

export interface RoutingDecision {
  selected_provider: string;
  selected_model: string;
  task_category: string;
  complexity_score: number;
  policy_id: string;
  policy_version: string;
  candidate_scores: CandidateScore[];
  explanation: string;
}

export interface ChatCompletionResponse {
  request_id: string;
  provider: string;
  model: string;
  content: string;
  usage: {
    input_tokens: number;
    output_tokens: number;
    total_tokens: number;
    is_estimated: boolean;
  };
  estimated_cost_usd: string;
  latency_ms: number;
  fallback_used: boolean;
  routing_decision: RoutingDecision;
}

export interface ModelSpec {
  provider: string;
  model_id: string;
  display_name: string;
  capabilities: string[];
  context_window: number;
  input_cost_per_1m: string;
  output_cost_per_1m: string;
  expected_latency_ms: number;
  quality_score: number;
  reliability_score: number;
  enabled: boolean;
  healthy: boolean;
}

export interface ProviderSummary {
  name: string;
  models_count: number;
  healthy_models_count: number;
}

export interface RequestRecord {
  request_id: string;
  user_id: string;
  provider: string;
  model: string;
  status: string;
  input_tokens: number;
  output_tokens: number;
  estimated_cost_usd: string;
  latency_ms: number;
  fallback_used: boolean;
  created_at: string;
}

async function fetchJson<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${API_BASE}${path}`, {
    ...init,
    headers: {
      "Content-Type": "application/json",
      ...(init?.headers ?? {}),
    },
  });
  if (!res.ok) {
    const text = await res.text();
    throw new Error(`API ${res.status}: ${text}`);
  }
  return res.json() as Promise<T>;
}

export interface EvaluationResult {
  item_id: string;
  quality_score: number;
  passed: boolean;
  checks: Record<string, boolean>;
}

export interface RoutingPolicyInfo {
  policy_id: string;
  version: string;
  mode: string;
}

export interface PolicyBenchmarkSummary {
  run_id: string;
  policy_name: string;
  dataset_name: string;
  dataset_version: string;
  sample_size: number;
  failures: number;
  pass_rate: number;
  avg_quality_score: number;
  avg_latency_ms: number;
  total_cost_usd: string;
  successful_requests?: number;
  priced_requests?: number;
  pricing_coverage?: number;
}

export interface BenchmarkRunResponse {
  benchmark_run_id: string;
  baseline: PolicyBenchmarkSummary;
  routed: PolicyBenchmarkSummary;
  adaptive?: PolicyBenchmarkSummary | null;
}

export const api = {
  overview: () => fetchJson<AnalyticsOverview>("/analytics/overview"),
  models: () => fetchJson<{ models: ModelSpec[] }>("/models"),
  providers: () => fetchJson<ProviderSummary[]>("/providers"),
  requests: () => fetchJson<RequestRecord[]>("/requests"),
  evaluations: () => fetchJson<EvaluationResult[]>("/evaluations"),
  policies: () => fetchJson<RoutingPolicyInfo[]>("/routing/policies"),
  runEvaluation: (item_id: string, response_content: string) =>
    fetchJson<EvaluationResult>("/evaluations/run", {
      method: "POST",
      body: JSON.stringify({ item_id, response_content }),
    }),
  runBenchmark: (baselineProvider?: string, baselineModel?: string) =>
    fetchJson<BenchmarkRunResponse>("/benchmarks/run", {
      method: "POST",
      body: JSON.stringify(
        baselineProvider && baselineModel
          ? { baseline_provider: baselineProvider, baseline_model: baselineModel }
          : {}
      ),
    }),
  previewRoute: (prompt: string, allowedProviders?: string[]) =>
    fetchJson<RoutingDecision>("/route/preview", {
      method: "POST",
      body: JSON.stringify({
        prompt,
        constraints: allowedProviders?.length
          ? { allowed_providers: allowedProviders }
          : undefined,
      }),
    }),
  completeChat: (
    prompt: string,
    allowedProviders?: string[],
    policyId: "deterministic-default" | "adaptive-ucb1" = "deterministic-default"
  ) =>
    fetchJson<ChatCompletionResponse>("/chat/completions", {
      method: "POST",
      body: JSON.stringify({
        messages: [{ role: "user", content: prompt }],
        policy_id: policyId,
        constraints: allowedProviders?.length
          ? { allowed_providers: allowedProviders }
          : undefined,
      }),
    }),
};
