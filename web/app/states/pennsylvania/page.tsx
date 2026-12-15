import { stateBriefingMetadata } from "../../_poster/StatePoster";
import { StateBriefing } from "@/components/StateBriefing";
import { coveredState } from "@/lib/states";

const covered = coveredState("PA")!;
export const metadata = stateBriefingMetadata(covered);

/** Pennsylvania's address: its briefing, among the 50 states (Milestone 72). */
export default function PennsylvaniaPage() {
  return <StateBriefing covered={covered} />;
}
