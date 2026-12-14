import Link from "next/link";

import { ThemedShot } from "@/components/ThemedShot";
import { slugOf } from "@/lib/storyLibrary";
import styles from "./StoryHandoff.module.css";

export type Handoff = {
  /** Where the card goes: a story, or a story opened on a place (`?place=`). */
  href: string;
  title: string;
  /** One line: the place's own figure ("In Montclair: …") or the story's preview. */
  line: string;
};

/**
 * The one way a page outside the visual stories hands a reader on to one (Milestone 71,
 * owner's decision 2026-12-14): a cropped screenshot of the story's chart, its title, and a
 * line saying what it shows. It began as the place pages' end-of-section cards. The home
 * page's gallery and the library's cards are browsing, not a hand-off, and keep their own.
 */
export function StoryHandoffs({ items }: { items: Handoff[] }) {
  if (items.length === 0) return null;
  return (
    <ul className={`${styles.handoffs} print-hide`}>
      {items.map((item) => (
        <li key={item.href}>
          <Link href={item.href} prefetch={false}>
            <ThemedShot name={`stories/${slugOf(item.href.split("?")[0])}`} width={1440} height={900} className={styles.thumb} />
            <span>
              <strong>{item.title}</strong>
              <small>{item.line}</small>
            </span>
          </Link>
        </li>
      ))}
    </ul>
  );
}
