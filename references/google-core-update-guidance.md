# Google's core update guidance (summary) — used by the skill built by @nithinwebwrapper

Source: https://developers.google.com/search/docs/appearance/core-updates (paraphrased; read 2026-11-28).

## What core updates are
- Broad, significant changes to Google's ranking systems, several times a year, announced on the Search Status Dashboard.
- They do not target specific sites or pages. Most sites don't need to do anything.
- A drop doesn't mean a page is "bad" — other pages may simply be judged more helpful now (Google's "top 20 restaurants list" analogy).

## How to check impact
1. Confirm the update finished rolling out (start/end dates on the Search Status Dashboard).
2. Wait **at least one full week** after it finished.
3. Compare the period after the update with the period **before the rollout started** (Search Console compare mode).
4. Review top pages and queries: what ranked before vs after, and is the drop small or large?
5. Look at search types separately (Web, Images, Video, News).

## Small vs large drops
- **Small** — example 2 → 4. No drastic action; don't change content that is performing well.
- **Large** — example 4 → 29. Deeper assessment.
- Google gives no numeric cutoff beyond these examples.
- The deep, site-wide assessment is for a **sustained, large drop across the site**.

## Deep assessment
- Use the helpful-content self-assessment over the whole site, not just single pages. Be objective; ask trusted unaffiliated people to apply it too.
- Evaluate the most-affected pages: do other pages now serve the searcher better?
- Make meaningful improvements (rewrite, restructure, make content easier to read and navigate).
- Avoid "quick fixes" (e.g. removing an element because someone said it hurts SEO).
- Deleting content is a **last resort** for content that can't be salvaged. If whole sections are deletion candidates, they were probably made for search engines, not people. Removing unhelpful content can help the rest of the site.

## Recovery
- Some changes show in days; others take several months while systems confirm the site consistently produces helpful content.
- If months pass with no change, the next core update may be when it shows. Smaller unannounced updates also happen in between.
- No guarantee: rankings are dynamic and can move for reasons unrelated to the site.

## Helpful-content self-assessment (from Google's "Creating helpful, reliable, people-first content" guide)
Use these questions when advising on "SEO NEEDED" pages.

**Content and quality**
- Does it provide original information, reporting, research or analysis?
- Is it a substantial, complete, comprehensive treatment of the topic?
- Does it add insight beyond the obvious, rather than rewriting other sources?
- Are the title and headings descriptive and accurate, not exaggerated or shocking?
- Is it something you'd bookmark, share or recommend?
- Does it offer substantial value compared with the other pages in the results?
- Is it free of spelling and style problems, and produced with care rather than in bulk?

**Expertise (E-E-A-T)**
- Is it clear who wrote it and why they're trustworthy (author info, about page)?
- Does it show first-hand experience or demonstrable expertise?
- Would you trust it on a topic about money or health?
- Are there easily verified factual errors?

**People-first vs search-engine-first warning signs**
- Made mainly to attract search visits rather than for an existing audience.
- Lots of content on many topics hoping some ranks; heavy automation.
- Summarising others without adding value; writing to a target word count.
- Entering a niche only for traffic; promising answers to questions that have none.
- Updating dates or content just to look fresh when nothing substantive changed.
- Readers leave needing to search again for better information.

## Related Google docs
- Debugging search traffic drops: https://developers.google.com/search/docs/monitor-debug/debugging-search-traffic-drops
- Creating helpful content: https://developers.google.com/search/docs/fundamentals/creating-helpful-content
- Search Status Dashboard: https://status.search.google.com/
- Comparing data in Search Console: https://support.google.com/webmasters/answer/7576553
