import Link from "next/link";
import { StoryCard } from "./StoryCard";
import { EDITOR_PICKS, LIBRARY_STORIES, storyBySlug } from "@/lib/storyLibrary";

/**
 * Three real stories, each its own way in, and a link to the rest (critique 2026-12-03: the
 * collage of cropped chart fragments named no story and could not be picked from). The
 * editor's picks, less the story the first screen features, so none shows twice.
 */
export function HomeStories({ exclude }: { exclude?: string }) {
  const picks = EDITOR_PICKS.filter((slug) => slug !== exclude).slice(0, 3).map(storyBySlug);
  return <section className="home-stories" aria-labelledby="home-stories-heading">
    <div className="home-stories-head">
      <h2 id="home-stories-heading">Visual stories</h2>
      <Link href="/stories" prefetch={false}>All {LIBRARY_STORIES.length} stories →</Link>
    </div>
    <ul className="home-stories-picks">
      {picks.map((story) => <li key={story.href}><StoryCard story={story} /></li>)}
    </ul>
  </section>;
}
