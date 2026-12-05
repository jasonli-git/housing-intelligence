import { StateDownload } from "@/components/DownloadData";
import styles from "@/components/DataStory.module.css";
import { DOWNLOAD_COLUMNS } from "@/lib/downloadColumns";
import { COVERED_STATES } from "@/lib/states";

/**
 * `/data`'s downloads (Milestone 64): each state's whole file, and what every column
 * means. A place's own file is on the place's page, under the same button.
 */
export function DataDownloads() {
  return <section className={styles.section} aria-labelledby="ds-downloads" id="downloads">
    <h2 id="ds-downloads">Download the data</h2>
    <p className={styles.sub}>
      One CSV per state: every figure for every county, town and ZIP code with a page here, the newest value and its
      change over five years, with each figure&rsquo;s source and licence. It is rebuilt with each weekly update, and its
      first line gives the release date. Zillow&rsquo;s figures are not in these files: each place&rsquo;s own download
      has them, for non-commercial use.
    </p>
    <ul className={styles.downloads}>
      {COVERED_STATES.map((state) => <li key={state.code}>
        <StateDownload code={state.code} name={state.name} guide={false} />
      </li>)}
    </ul>
    <h3 id="columns">What each column means</h3>
    <table className={styles.columns}>
      <thead><tr><th scope="col">Column</th><th scope="col">What it holds</th></tr></thead>
      <tbody>{DOWNLOAD_COLUMNS.map((c) => <tr key={c.name}>
        <th scope="row"><code>{c.name}</code>{c.stateOnly && <small> state files</small>}</th>
        <td>{c.meaning}</td>
      </tr>)}</tbody>
    </table>
  </section>;
}
