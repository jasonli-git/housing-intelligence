import { LIBRARY_STORIES, storySlug } from "./storyLibrary";
import { POSTING_ORDER, type Posting } from "./storyRegister";

/**
 * The story the home page features (Milestone 67): the newest one already posted to
 * social media, as of `today`. A scheduled post counts once its day arrives, so the page
 * follows the posts without the register being marked by hand first; a planned one never
 * counts. The page is built weekly, so the feature changes with the Friday build after a
 * post, or with any deploy. With nothing posted yet, the newest story on the site.
 */
export function featuredStory(today: string, order: readonly Posting[] = POSTING_ORDER, stories = LIBRARY_STORIES) {
  const slug = order.filter((p) => p.state !== "planned" && p.date <= today).at(-1)?.slug;
  return stories.find((s) => storySlug(s) === slug) ?? stories.at(-1)!;
}
