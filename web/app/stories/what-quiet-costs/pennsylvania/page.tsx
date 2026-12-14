import type { Metadata } from "next";

import { pageMetadata } from "@/lib/meta";
import { WhatQuietCosts } from "../WhatQuietCosts";
import "../../../horizon-theme.css";
import "../../stories.css";

export const metadata: Metadata = pageMetadata({
  title: "What quiet costs in Pennsylvania — Housing",
  description: "How many Pennsylvania homes sit in the noise of highways, trains and planes, and whether quiet towns cost more.",
  path: "/stories/what-quiet-costs/pennsylvania",
});

export default function WhatQuietCostsPennsylvaniaPage() {
  return <WhatQuietCosts state="PA" />;
}
