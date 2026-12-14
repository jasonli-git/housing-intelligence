/** The platform's own computed figures: listed with the sources so a figure can cite it,
 *  but not a public source, so never counted or credited as one. */
export const PLATFORM_SOURCE_ID = "hip_derived";

/** The public sources only: what the home page counts and /sources and the footer credit. */
export function publicSources<T extends { source_id: string }>(sources: readonly T[]): T[] {
  return sources.filter((source) => source.source_id !== PLATFORM_SOURCE_ID);
}
