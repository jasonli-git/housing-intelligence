import { stateBriefingMetadata } from "../../_poster/StatePoster";
import { StateBriefing } from "@/components/StateBriefing";
import { coveredState } from "@/lib/states";

const covered = coveredState("NJ")!;
export const metadata = stateBriefingMetadata(covered);

/** New Jersey's address: its briefing, among the 50 states (Milestone 72). */
export default function NewJerseyPage() {
  return <StateBriefing covered={covered} />;
}
