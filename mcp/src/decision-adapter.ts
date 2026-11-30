import { z } from "zod";

/**
 * Optional Laya/Jev-shaped decision adapter.
 *
 * The adapter only reads already-computed soft signals. It never sees or
 * changes hard gates, required profile fields, or the route from
 * assess_environment. A remote model may abstain; a failure always abstains.
 */

export const AdapterDecisionSchema = z
  .object({
    choice: z.string().min(1),
    score: z.number().min(0).max(1),
    noul: z.number().min(0).max(1).optional(),
    probability: z.number().min(0).max(1).optional(),
    abstain: z.boolean(),
    route: z.enum(["use", "review", "abstain"]),
    source: z.string().min(1),
    reason: z.string().optional(),
    remoteAbstain: z.boolean().optional(),
  })
  .passthrough();

export type AdapterDecision = z.infer<typeof AdapterDecisionSchema>;
export type Signals = Record<string, number | undefined>;

const LOCAL_SOURCE = "local-heuristic-v1";

function numericSignals(signals: Signals): number[] {
  return Object.values(signals).filter(
    (value): value is number => typeof value === "number" && Number.isFinite(value),
  );
}

export function localDecision(signals: Signals): AdapterDecision {
  const values = numericSignals(signals);
  if (values.length === 0) {
    return {
      choice: "abstain",
      score: 0,
      noul: 1,
      probability: 0,
      abstain: true,
      route: "abstain",
      source: LOCAL_SOURCE,
      reason: "No soft signals were available.",
    };
  }
  const score = values.reduce((sum, value) => sum + value, 0) / values.length;
  const choice = score >= 0.7 ? "strong_fit" : score >= 0.4 ? "possible_fit" : "weak_fit";
  return {
    choice,
    score: Number(score.toFixed(3)),
    noul: Number((1 - score).toFixed(3)),
    probability: Number(score.toFixed(3)),
    abstain: false,
    route: score >= 0.4 ? "use" : "review",
    source: LOCAL_SOURCE,
    reason: `Typed judgment from ${values.length} local soft signals; hard gates unchanged.`,
  };
}

export async function remoteDecision(
  signals: Signals,
  endpoint: string,
  timeoutMs = 3000,
): Promise<AdapterDecision> {
  try {
    const response = await fetch(endpoint, {
      method: "POST",
      headers: {
        "content-type": "application/json",
        accept: "application/json",
      },
      body: JSON.stringify({
        contract: "awesome-virtualbox-mcp/soft-signals-v1",
        signals,
        note: "Soft signals only. Hard gates and routes are enforced locally.",
      }),
      signal: AbortSignal.timeout(timeoutMs),
    });
    if (!response.ok) throw new Error(`HTTP ${response.status}`);
    const parsed = AdapterDecisionSchema.safeParse(await response.json());
    if (!parsed.success) throw new Error(`invalid decision shape: ${parsed.error.message.slice(0, 160)}`);
    return { ...parsed.data, source: `remote:${endpoint}` };
  } catch (error) {
    return {
      choice: "abstain",
      score: 0,
      noul: 1,
      probability: 0,
      abstain: true,
      route: "abstain",
      source: "remote-unavailable",
      reason: String(error),
      remoteAbstain: true,
    };
  }
}

/** Attach an optional remote judgment to an already-gated recommendation output. */
export async function decorateWithRemoteDecision<T extends { structured: object }>(
  output: T,
  endpoint?: string,
): Promise<T> {
  if (!endpoint) return output;
  const structured = output.structured as Record<string, unknown>;
  const recommendations = structured["recommendations"] as
    | Array<{ signal?: Signals }>
    | undefined;
  const signals = recommendations?.[0]?.signal ?? {};
  const local = localDecision(signals);
  const remote = await remoteDecision(signals, endpoint);
  structured["decisionAdapter"] = remote.abstain
    ? { ...local, remoteAbstain: true, remoteReason: remote.reason, source: `${local.source}+remote-abstain` }
    : remote;
  return output;
}
