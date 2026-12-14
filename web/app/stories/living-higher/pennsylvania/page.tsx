import type { Metadata } from "next";

import { pageMetadata } from "@/lib/meta";
import { LivingHigher } from "../LivingHigher";
import "../../../horizon-theme.css";
import "../../stories.css";

export const metadata: Metadata = pageMetadata({
  title: "Living higher in Pennsylvania — Housing",
  description: "How high above the sea Pennsylvania's homes stand, from the Delaware's tidal edge to the Alleghenies, and whether height costs more.",
  path: "/stories/living-higher/pennsylvania",
});

export default function LivingHigherPennsylvaniaPage() {
  return <LivingHigher state="PA" />;
}
