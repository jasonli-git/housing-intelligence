import Link from "next/link";
import type { ReactNode } from "react";

import { Crumbs, Kind } from "@/components/Crumbs";
import { GardenStateArtwork } from "@/components/GardenStateArtwork";
import { Masthead } from "@/components/Masthead";
import { StoryShare } from "@/components/StoryShare";
import { FollowLine } from "@/components/SocialIcons";
import { StoryShortcuts } from "@/components/StoryShortcuts";
import { ThemedShot } from "@/components/ThemedShot";
import { COLLECTIONS, storySlug } from "@/lib/storyLibrary";
import { otherVersion, storyState, STORIES } from "@/lib/stories";
import { STORY_TOOLS } from "@/lib/storyTools";

const JERSEY = new Set<string>(COLLECTIONS.find((c) => c.id === "jersey")!.stories);

/** The story itself and the one after it in `STORIES`, wrapping round to the first. */
export function storyAndNext(title: string) {
  const index = STORIES.findIndex((story) => story.title === title);
  return index < 0 ? { story: null, next: null } : { story: STORIES[index], next: STORIES[(index + 1) % STORIES.length] };
}

/** A visual story's page: the bar, the trail back to the index, the title and lede, the
 *  shortcuts, the figure, its sources as a footnote, its share image, then the next story. The "Only in New
 *  Jersey" stories carry the place pages' NJ artwork beside their title. */
export function StoryShell({ title, lede, takeaway, note, children, focus }: { title: string; lede: ReactNode;
  /** The story's answer in one sentence, built from the same figures as the chart. */
  takeaway?: ReactNode; note: ReactNode; children: ReactNode; focus?: ReactNode }) {
  const { story, next } = storyAndNext(title);
  // The state the story is told for, and the same story told for the other (Milestone 70).
  const state = story ? storyState(story.href) : "NJ";
  const other = story ? otherVersion(story.href) : null;
  return (
    <>
      <Masthead />
      <main id="main-content" tabIndex={-1} className="shell horizon-page stories-page" data-region-level="stories" data-story={story ? storySlug(story) : undefined} data-story-state={state}>
        <header className="page-head">
          {story && JERSEY.has(storySlug(story)) && <GardenStateArtwork header />}
          <div>
            <Crumbs trail={[{ href: "/", label: "Home" }, { href: "/stories", label: "Visual stories" }]} here={title} />
            <Kind kind="story" />
            <h1 className="page-title">{title}</h1>
            {other && <p className="story-other print-hide"><Link href={other.href}>{other.state === "PA" ? "Also told for Pennsylvania" : "The New Jersey version"} →</Link></p>}
            {/* With a takeaway, the intro and the takeaway share a row; without one, the intro stands alone. */}
            {takeaway ? <div className="story-open">
              {!focus && <p className="story-lede">{lede}</p>}
              <p className="story-takeaway"><span>The takeaway</span>{takeaway}</p>
            </div> : !focus && <p className="story-lede">{lede}</p>}
          </div>
        </header>
        <StoryShortcuts />
        {focus}
        {focus && <><h2 className="story-h" id="story-statewide">Across {state === "PA" ? "Pennsylvania" : "New Jersey"}</h2><p className="story-lede">{lede}</p></>}
        <div data-story-shot>{children}</div>
        {/* From every town at once to the reader's own: the tool behind the chart (#492). */}
        {story && STORY_TOOLS[storySlug(story)] && <p className="story-link story-tool print-hide"><Link href={STORY_TOOLS[storySlug(story)].href}><span>Tool</span> {STORY_TOOLS[storySlug(story)].label} →</Link></p>}
        <p className="story-sources" id="story-sources"><b>Sources</b> {note}</p>
        {/* The story's end: share it, or go on to the next one, side by side; then the way
            back to every story. */}
        <div className="story-end">
          {story && <StoryShare slug={storySlug(story)} title={title} />}
          <nav className="story-next" aria-label="More visual stories">
            {next && <Link className="story-next-card" href={next.href} prefetch={false}>
              <ThemedShot name={`stories/${storySlug(next)}`} width={1440} height={900} className="story-next-cover" />
              <span className="story-next-copy"><span>Up next</span><b>{next.title}</b></span>
            </Link>}
            <Link className="story-next-all" href="/stories" prefetch={false}>All visual stories →</Link>
          </nav>
        </div>
        <FollowLine />
      </main>
    </>
  );
}
