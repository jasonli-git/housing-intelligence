import type { Metadata } from "next";

import { pageMetadata } from "@/lib/meta";
import { HottestCounties } from "../HottestCounties";
import "../../../horizon-theme.css";
import "../../stories.css";

export const metadata: Metadata = pageMetadata({
  title: "The hottest counties in Pennsylvania — Housing",
  description: "How many days a summer each Pennsylvania county now passes 90°F, against the thirty years from 1951, and where the shade is.",
  path: "/stories/the-hottest-counties/pennsylvania",
});

export default function HottestCountiesPennsylvaniaPage() {
  return <HottestCounties state="PA" />;
}
