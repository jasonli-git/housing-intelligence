import type { Metadata } from "next";

import { Masthead } from "@/components/Masthead";
import {
  Out,
  PolicyBody,
  PolicyHead,
  PolicySection,
} from "@/components/PolicyShell";
import { CohortPage } from "@/components/SourcesCohort";
import {
  CONTACT_EMAIL,
  OPERATOR,
  PRIVACY_EMAIL,
  PRIVACY_UPDATED,
} from "@/lib/site";
import { pageMetadata } from "@/lib/meta";

export const metadata: Metadata = pageMetadata({
  title: "Privacy policy — Housing",
  description:
    "No accounts, cookies, analytics, ads or trackers. What stays in your browser, what the " +
    "host sees, and what happens to an email or a Daniel's Law removal request.",
  path: "/privacy",
});

/**
 * The privacy policy (ARCHITECTURE #357). Every claim here is a fact about the code: the
 * two things kept in browser storage (the theme, and what a reader types into the
 * affordability tools: `lib/household.ts`, `lib/costScenario.ts`); a section's open state
 * is not kept (`MoreExpander`), the tax lookup's requests (`TaxLookup.tsx`: a street
 * index file by its first two letters, then a town's file, never the typed address), and
 * the removal list kept off the site and out of the repository (#295, #296). A change to
 * any of those changes this page.
 */
export default function PrivacyPage() {
  return (
    <>
      <Masthead />
      <main id="main-content" tabIndex={-1} className="shell">
        <CohortPage>
          <PolicyHead current="privacy" updated={PRIVACY_UPDATED} />
          <PolicyBody>
            <PolicySection id="privacy-short" title="In short">
              <p>
                This site, run by {OPERATOR}, covers housing in New Jersey and
                Pennsylvania. It has no accounts, cookies, analytics,
                advertising or third-party trackers, and collects nothing while
                you browse. What is held is only what you send: an email, and
                for a removal, the address on the removal list.
              </p>
            </PolicySection>

            <PolicySection
              id="privacy-browser"
              title="What stays in your browser"
            >
              <p>
                These are saved in your own browser&rsquo;s storage so they
                carry from page to page, and only once you choose them. They are
                never sent to this site or anyone else. Nothing else about how
                you browse is kept:
              </p>
              <ul>
                <li>the light or dark theme you picked, if you picked one;</li>
                <li>
                  your household&rsquo;s size, income, rent and savings, and the
                  mortgage assumptions you set, if you type them into the
                  affordability tools;
                </li>
                <li>
                  which of the housing map&rsquo;s panels you put away, if you
                  put one away or bring one back.
                </li>
              </ul>
              <p>
                Clearing this site&rsquo;s data in your browser&rsquo;s settings
                removes them. A private window keeps nothing after it closes.
              </p>
            </PolicySection>

            <PolicySection id="privacy-host" title="What the host sees">
              <p>
                The site and its data files are served by Cloudflare. Like any
                web host, Cloudflare handles each visit&rsquo;s IP address,
                browser and the pages requested, in order to deliver and protect
                the site, under{" "}
                <Out href="https://www.cloudflare.com/privacypolicy/">
                  its own privacy policy
                </Out>
                . {OPERATOR} sees only Cloudflare&rsquo;s aggregate totals, such
                as the number of requests, never a record of who visited. Fonts
                and scripts come from this site itself, not from third parties.
              </p>
              <p>
                The property tax lookup matches the address you type inside your
                browser. To do it, the page downloads a street index file named
                for the street&rsquo;s first two letters and the file of the
                town it finds. The host sees those two letters and the town; the
                rest of the address you type never leaves your browser.
              </p>
            </PolicySection>

            <PolicySection id="privacy-report" title="Reporting a problem">
              <p>
                A figure&rsquo;s <em>Report a problem</em> link opens a
                pre-filled issue on GitHub. It needs a GitHub account, and what
                you submit is public under your username, under{" "}
                <Out href="https://docs.github.com/site-policy/privacy-policies/github-general-privacy-statement">
                  GitHub&rsquo;s privacy statement
                </Out>
                . If you would rather not post publicly, email{" "}
                <a href={`mailto:${CONTACT_EMAIL}`}>{CONTACT_EMAIL}</a> instead.
              </p>
            </PolicySection>

            <PolicySection id="privacy-email" title="If you email">
              <p>
                An email to{" "}
                <a href={`mailto:${CONTACT_EMAIL}`}>{CONTACT_EMAIL}</a> or{" "}
                <a href={`mailto:${PRIVACY_EMAIL}`}>{PRIVACY_EMAIL}</a> is read
                by {OPERATOR} and kept only to answer it. It is not shared or
                used for anything else.
              </p>
              <p>
                <strong>Daniel&rsquo;s Law removals.</strong> A request to
                remove a home address from the tax lookup goes to{" "}
                <a href={`mailto:${PRIVACY_EMAIL}`}>{PRIVACY_EMAIL}</a>. The
                address and town are added to a private removal list, kept
                outside the site and its public code, and used only to keep that
                property off the lookup for as long as the removal stands.
              </p>
            </PolicySection>

            <PolicySection
              id="privacy-rest"
              title="Children, changes and contact"
            >
              <p>
                The site is not directed at children and collects nothing while
                anyone browses. This policy may change; the date at the top says
                when it last did. To ask what is held about you, which can only
                be an email you sent or an address on the removal list, or to
                have it deleted, write to{" "}
                <a href={`mailto:${PRIVACY_EMAIL}`}>{PRIVACY_EMAIL}</a>.
              </p>
            </PolicySection>
          </PolicyBody>
        </CohortPage>
      </main>
    </>
  );
}
