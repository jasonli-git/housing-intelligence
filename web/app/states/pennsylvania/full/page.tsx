import { StatePoster, stateMetadata } from "../../../_poster/StatePoster";
import { coveredState } from "@/lib/states";

const covered = coveredState("PA")!;
export const metadata = stateMetadata(covered);

/** Pennsylvania's full page (`StatePoster`), one switch from its briefing since Milestone 72. */
export default function PennsylvaniaFullPage() {
  return <StatePoster covered={covered} />;
}
