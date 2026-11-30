import { LIBRARY_STORIES, storySlug } from "./storyLibrary";
import { POSTING_ORDER, type Posting } from "./storyRegister";

/** A story the home page can feature: when it is posted, and what to show for it. */
export type Featurable = { date: string; slug: string; title: string; href: string };

/** Today's date in New York, "2026-11-30": the stories are posted at 9 AM Eastern, so a
 *  build or a browser in UTC must not move to tomorrow at 7 PM. */
export function easternDate(now: Date): string {
  return new Intl.DateTimeFormat("en-CA", { timeZone: "America/New_York", year: "numeric", month: "2-digit", day: "2-digit" }).format(now);
}

/**
 * Every story the posting order will post (posted or scheduled, never planned), in
 * posting order, with what the home page shows for it (Milestone 67). The page is built
 * weekly, so it carries the whole list and the browser picks the newest whose day has
 * come: a Monday post appears on Monday, not with the next Friday build.
 */
export function featurable(order: readonly Posting[] = POSTING_ORDER, stories = LIBRARY_STORIES): Featurable[] {
  return order.filter((p) => p.state !== "planned").flatMap((p) => {
    const story = stories.find((s) => storySlug(s) === p.slug);
    return story ? [{ date: p.date, slug: p.slug, title: story.title, href: story.href }] : [];
  });
}

/** The newest entry whose posting day has come by `today`; before any, the first. */
export function featuredOn(entries: readonly Featurable[], today: string): Featurable | undefined {
  return entries.filter((e) => e.date <= today).at(-1) ?? entries[0];
}
