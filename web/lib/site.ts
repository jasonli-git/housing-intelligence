/**
 * Who runs the site and how to reach them (ARCHITECTURE #357). One place, because the
 * terms, the privacy page, the footer and the tax lookup's removal note all print them,
 * and a contact that differs between pages is worse than none.
 */

/** The person responsible for the site, as the terms and privacy pages name them. */
export const OPERATOR = "Jason Li";

/** Questions, corrections and licence correspondence. */
export const CONTACT_EMAIL = "housing@jasonli.app";

/**
 * Privacy questions and Daniel's Law removal requests only, kept apart so a request with
 * a legal deadline is never buried under general mail (#295).
 */
export const PRIVACY_EMAIL = "privacy@jasonli.app";

/**
 * When each policy page's text last changed, which the page prints, and a fingerprint of
 * that text (`policyFingerprint` in `policies.test.ts`). The test fails when a page's words
 * change and this does not, so the date cannot go stale again (critique 2026-12-14: both
 * pages said 2026-10-10 after each had changed). Re-taken, dates kept, when Milestone 71
 * restyled both pages with their words unchanged.
 */
export const POLICY_TEXT = {
  terms: { updated: "2026-12-14", fingerprint: "f93adf7b4a4b5e07" },
  privacy: { updated: "2026-12-14", fingerprint: "5361073b34839fd5" },
} as const;
export const TERMS_UPDATED = POLICY_TEXT.terms.updated;
export const PRIVACY_UPDATED = POLICY_TEXT.privacy.updated;

/**
 * The site's social accounts (Director Notes, *Social media lineup*). Plain links only:
 * an embedded follow button or timeline would load the platform's scripts, and the
 * privacy page promises no third-party trackers.
 */
export const X_URL = "https://x.com/HousingIntelHQ";
export const BLUESKY_URL = "https://bsky.app/profile/housing.jasonli.app";

export const REPO_URL = "https://github.com/jasonli-git/housing-intelligence";
export const FRED_TERMS_URL = "https://fred.stlouisfed.org/docs/api/terms_of_use.html";

/** The deployed origin, which every canonical address, sitemap entry and preview names. */
export const SITE_URL = "https://housingintelligence.app";
export const SITE_NAME = "Housing Intelligence";
