"use client";

import { usePathname } from "next/navigation";

import { StoryHandoffs } from "@/components/StoryHandoff";
import { storyPreview } from "@/lib/storyLibrary";
import { STORIES } from "@/lib/stories";

/**
 * A section's pointer to the story drawing the same figures, as the shared hand-off card
 * (Milestone 71). The sections also open inside their own story, on a chosen place, where a
 * card back to the page already open would only reload it, so it hides there.
 */
export function StoryLink({ href, line }: { href: string; line?: string }) {
  const here = usePathname();
  const story = STORIES.find((s) => s.href === href);
  if (!story || here === href) return null;
  return <StoryHandoffs items={[{ href: story.href, title: story.title, line: line ?? storyPreview(story) }]} />;
}
