import { STATE_MEASURES } from "@/components/briefingSlides";
import { api, type PacketLevel, type Packet, type RankedRegion, type Ranking } from "@/lib/api";
import type { CoveredState } from "@/lib/states";

/**
 * A covered state's figures among the 50 states (Milestone 72): each measure's value and
 * rank, read from its published 50-state ranking, and the median of the 50. The briefing
 * and the full page's "Among the 50 states" both read them here, so they cannot disagree.
 */
export async function amongTheStates(covered: CoveredState, packet: Packet | null) {
  const ids = [...new Set(Object.values(STATE_MEASURES).flat())];
  const [catalog, registry, fifty] = await Promise.all([
    api.metrics(),
    api.sources(),
    Promise.all(ids.map((id) => api.values(id, "state", 60))),
  ]);
  const medians: Record<string, number> = Object.fromEntries(ids.flatMap((id, n) => {
    const v = (fifty[n]?.items ?? []).map((x) => x.value).filter(Number.isFinite).sort((a, b) => a - b);
    return v.length ? [[id, v.length % 2 ? v[(v.length - 1) / 2] : (v[v.length / 2 - 1] + v[v.length / 2]) / 2]] : [];
  }));
  // Each measure's standing from the same 50-state ranking the medians are read from:
  // days on the market is read only by the stories, so it is not in the state's packet.
  const sourceOf = new Map((catalog ?? []).map((m) => [m.metric_id, m.source_id]));
  const levels = ids.flatMap((id, n) => {
    const fromPacket = packet?.levels.find((l) => l.metric_id === id);
    const ranking = fifty[n];
    const mine = ranking?.items.find((x) => x.region_id === covered.regionId);
    return mine && ranking ? [standingAmong(ranking, mine, fromPacket, sourceOf.get(id) ?? null)] : [];
  });
  // The sources these figures read, not every source in the state's packet: a derived
  // figure names the sources it is worked out from, and the counties' Zillow.
  const read = new Set(levels.flatMap((l) => (l.source_id === "hip_derived" ? ["fema_nfip_claims", "census_acs"] : l.source_id ? [l.source_id] : [])));
  read.add("zillow_zhvi");
  // FRED's terms require crediting the series' owner too: days on market is Realtor.com's.
  const sources = (registry ?? []).filter((x) => read.has(x.source_id))
    .map((x) => (x.source_id === "fred" ? { ...x, publisher: `Realtor.com, via ${x.publisher}` } : x));
  return { levels, medians, sources };
}

/** A state's figure as the deck reads it: its value and rank among the 50 states. */
function standingAmong(ranking: Ranking, mine: RankedRegion, fromPacket: PacketLevel | undefined, source: string | null): PacketLevel {
  return {
    metric_id: ranking.metric_id, label: ranking.label, unit: ranking.unit, direction: ranking.direction,
    value: mine.value, rank: mine.rank, of: mine.of, percentile: mine.percentile,
    period_start: fromPacket?.period_start ?? mine.period_end ?? "", period_end: mine.period_end ?? fromPacket?.period_end ?? "",
    release_id: fromPacket?.release_id ?? null, source_id: fromPacket?.source_id ?? source, match_method: fromPacket?.match_method ?? null,
  };
}
