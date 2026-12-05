import Link from "next/link";

import { artifactUrl } from "@/lib/api";

/**
 * The one data download button (Milestone 64): the same label, look and place on every
 * state and place page, so it is found the same way everywhere. It sits at the right end
 * of the section bar (`PosterNav`), which stays pinned while the page scrolls, and on a
 * town's briefing in the top bar beside the view switch: the owner's pick of three
 * placements, 2026-12-04. Compact in both, its description as the link's title. The full
 * form, with its description and the column guide beside it, is for `/data`.
 *
 * A link styled as a button, not a `<button>`: it fetches a file. The file is on the
 * artifacts origin, where a browser ignores the `download` attribute's name, so each
 * file's path carries its own name (ARCHITECTURE #270).
 */
export function DownloadData({ href, detail, compact = false, guide = true }: {
  href: string;
  /** Link the column guide beside it; not on `/data`, where the guide is just below. */
  guide?: boolean;
  /** What the file holds, said plainly: "Every figure for Princeton, with its source". */
  detail: string;
  /** The briefing's top bar: the button alone, its detail as the link's title. */
  compact?: boolean;
}) {
  const button = (
    <a className="download-data-button" href={href} download title={compact ? detail : undefined}>
      <svg viewBox="0 0 16 16" aria-hidden="true"><path d="M8 2.5v8M4.5 7.5 8 11l3.5-3.5M3 13.5h10" /></svg>
      <span className="download-data-words">Download the data</span> <span className="download-data-format">(CSV)</span>
    </a>
  );
  if (compact) return button;
  return (
    <div className="download-data">
      {button}
      <p className="download-data-detail">
        {detail}{guide && <> · <Link href="/data#columns">What each column means</Link></>}
      </p>
    </div>
  );
}

/**
 * Whether a place's CSV would have any rows. A page whose every figure its owner allows
 * only to be shown (the United States page, with Freddie Mac's mortgage rate) would link
 * to an empty file, so it links to none.
 */
export function hasDownloadableFigures(figures: readonly { licence_class?: string | null }[]): boolean {
  return figures.some((figure) => figure.licence_class !== "display_only");
}

/**
 * A place's own file, as `hip publish` writes it since Milestone 31: the window is in the
 * name because a static file cannot vary on a query. In development `artifactUrl` is the
 * local API, which serves `/regions/{id}/download` with a query instead.
 */
export function placeFileHref(regionId: number, geoid: string): string {
  return `${artifactUrl}/regions/${regionId}/download/${geoid}-5y.csv`;
}

/** A place's own file, behind the one download button. */
export function PlaceDownload({ regionId, geoid, name, figures, compact }: {
  regionId: number;
  geoid: string;
  name: string;
  figures: readonly { licence_class?: string | null }[];
  compact?: boolean;
}) {
  if (!hasDownloadableFigures(figures)) return null;
  return (
    <DownloadData
      href={placeFileHref(regionId, geoid)}
      detail={`Every figure for ${name}, with its source`}
      compact={compact}
    />
  );
}

/** A state's file, every place in it, as `hip publish` writes it (`state_file_path`). */
export function StateDownload({ code, name, compact, guide }: { code: string; name: string; compact?: boolean; guide?: boolean }) {
  return (
    <DownloadData
      href={`${artifactUrl}/downloads/housing-${code.toLowerCase()}.csv`}
      detail={`Every place in ${name}, with sources`}
      compact={compact}
      guide={guide}
    />
  );
}

