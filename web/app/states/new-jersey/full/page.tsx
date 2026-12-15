import { StatePoster, stateMetadata } from "../../../_poster/StatePoster";
import { coveredState } from "@/lib/states";

const covered = coveredState("NJ")!;
export const metadata = stateMetadata(covered);

/** New Jersey's full page (`StatePoster`), one switch from its briefing since Milestone 72. */
export default function NewJerseyFullPage() {
  return <StatePoster covered={covered} />;
}
