import type { Metadata } from "next";
import { BriefingSearch } from "@/components/BriefingSearch";
import { Masthead } from "@/components/Masthead";
import { pageMetadata } from "@/lib/meta";
import "../tool-pages.css";
import "../horizon-theme.css";
import "./briefing.css";

export const metadata: Metadata = pageMetadata({ title: "Briefing — Housing", description: "A short briefing on any New Jersey town, or any county in New Jersey or Pennsylvania: where it stands out first, then prices, taxes, flood risk and its homes, with sources.", path: "/guide" });

/**
 * The briefing's own entry (#498, #511): a search. Every New Jersey town's address is its
 * briefing since Milestone 62 (ARCHITECTURE #520), and every county's in either state since
 * Milestone 65, so picking one opens that address.
 */
export default function GuidePage() {
  return <>
    <Masthead />
    <main id="main-content" tabIndex={-1} className="shell horizon-page bf-page" data-kind="guide">
      <header className="tool-head"><h1>Briefing</h1></header>
      <section className="bf-start">
        <h2>Get briefed on a town or county</h2>
        <p>The same slides for every New Jersey town and every county in New Jersey and Pennsylvania: where it stands out first, then prices, taxes, flood risk and its homes. A county’s adds the spread between its towns.</p>
        <BriefingSearch />
      </section>
    </main>
  </>;
}
