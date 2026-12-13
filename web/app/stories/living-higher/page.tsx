import type { Metadata } from "next";

import { pageMetadata } from "@/lib/meta";
import { LivingHigher } from "./LivingHigher";
import "../../horizon-theme.css";
import "../stories.css";

export const metadata: Metadata = pageMetadata({
  title: "Living higher — Housing",
  description: "How high above the sea New Jersey's homes stand, which towns sit lowest, and whether height costs more.",
  path: "/stories/living-higher",
});

export default function LivingHigherPage() {
  return <LivingHigher state="NJ" />;
}
