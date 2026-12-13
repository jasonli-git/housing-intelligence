import type { Metadata } from "next";

import { pageMetadata } from "@/lib/meta";
import { SeeTheStars } from "../SeeTheStars";
import "../../../horizon-theme.css";
import "../../stories.css";

export const metadata: Metadata = pageMetadata({
  title: "Where you can see the stars in Pennsylvania — Housing",
  description: "The darkest night skies over Pennsylvania's homes, from satellite night lights, and whether darker towns cost less.",
  path: "/stories/where-you-can-see-the-stars/pennsylvania",
});

export default function SeeTheStarsPennsylvaniaPage() {
  return <SeeTheStars state="PA" />;
}
