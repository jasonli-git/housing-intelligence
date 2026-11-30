"use client";

import { useEffect, useState } from "react";
import Link from "next/link";

import home from "../app/_poster/home.module.css";
import { easternDate, featuredOn, type Featurable } from "@/lib/featuredStory";

/**
 * The home page's newest story (Milestone 67, ARCHITECTURE #541). The build renders the
 * story whose day had come when it ran; in the browser the page looks again at today's
 * date in New York and moves to a newer post if one has gone out since, so a Monday post
 * is featured on Monday although the site is rebuilt on Fridays. Its share image prints
 * the title, so the link names the story for a screen reader; phones, which show the
 * image small, also print the title beside it.
 */
export function FeaturedStory({ entries, initial, artifactUrl }: { entries: Featurable[]; initial: Featurable; artifactUrl: string }) {
  const [story, setStory] = useState(initial);
  useEffect(() => {
    const now = featuredOn(entries, easternDate(new Date()));
    if (now && now.slug !== initial.slug) setStory(now);
  }, [entries, initial.slug]);

  return <Link className={home.feature} href={story.href} prefetch={false} aria-label={`New story: ${story.title}`}>
    {/* eslint-disable-next-line @next/next/no-img-element */}
    <img src={`${artifactUrl}/screenshots/share/${story.slug}-4x5.jpg`} alt="" width={1080} height={1350} />
    <span className={home.badge}>New story</span>
    <span className={home.featureTitle} aria-hidden="true">{story.title}</span>
  </Link>;
}
