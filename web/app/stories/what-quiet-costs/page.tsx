import type { Metadata } from "next";

import { pageMetadata } from "@/lib/meta";
import { WhatQuietCosts } from "./WhatQuietCosts";
import "../../horizon-theme.css";
import "../stories.css";

export const metadata: Metadata = pageMetadata({
  title: "What quiet costs — Housing",
  description: "How many New Jersey homes sit in the noise of highways, trains and planes, and whether quiet towns cost more.",
  path: "/stories/what-quiet-costs",
});

export default function WhatQuietCostsPage() {
  return <WhatQuietCosts state="NJ" />;
}
