import type { Metadata } from "next";

import { pageMetadata } from "@/lib/meta";
import { SeeTheStars } from "./SeeTheStars";
import "../../horizon-theme.css";
import "../stories.css";

export const metadata: Metadata = pageMetadata({
  title: "Where you can see the stars — Housing",
  description: "The darkest night skies over New Jersey's homes, from satellite night lights, and whether dark skies cost more.",
  path: "/stories/where-you-can-see-the-stars",
});

export default function SeeTheStarsPage() {
  return <SeeTheStars state="NJ" />;
}
