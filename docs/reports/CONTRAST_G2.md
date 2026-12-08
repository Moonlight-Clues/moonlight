# Ticket G2: contrast report (measure only, no page change)

Nothing in `web/` or `moonlight/` was changed. This file and two screenshots are the whole PR.

## How it was measured
- Page: the live site, https://moonlightclues.com, at 390 px wide. Its HTML matches `web/index.html` except one canonical-link line.
- Screens: home, How-to guide, and the PAH page (MONDO_0015924) on its three tabs (Approved, In trials, New clues), with every folded box opened, "Show more" and "See the trials" opened, and one Report form opened.
- Method: a real Chromium (Playwright) read every visible piece of text (2,161 text runs on the first pass). For each it took the computed text colour and the real background (stacked from its parents, opacity included), then worked out the WCAG contrast ratio. Small text needs 4.5:1. Large text (24 px, or 18.66 px and bold) needs 3:1. No text sits on an image or gradient.
- "Closest darker shade" = same hue and saturation, lightness lowered in 0.1% steps until the ratio first reaches the target.
- Not measured: hover and focus colours, the print view, and text inside images.

## Colours below WCAG AA

Only two colours cause every failure: `--teal` `#429D9A` and the text teal `#327F80` (`.eyebrow`, `.about-more`, `.path-node.protein-node`, `h2` headings, `.guide h2`). Everything else passed.

| # | Colour on background | Size | Ratio | Needs | Where it appears | Closest darker shade that passes |
|---|---|---|---|---|---|---|
| 1 | `#429D9A` on white `#FFFFFF` | 13 px | **3.22** | 4.5 | "Report" button on every card (`.report-link`) | `#37827F` = 4.50 |
| 2 | `#429D9A` on white | 12 px bold | **3.22** | 4.5 | "Source record" and the year link, every card (`.source-link`) | `#37827F` = 4.50 |
| 3 | `#429D9A` on white | 13 px bold | **3.22** | 4.5 | NCT numbers in trial rows (`.nct`, In trials tab and guide) | `#37827F` = 4.50 |
| 4 | `#429D9A` on white | 13 px bold | **3.22** | 4.5 | "All N trials on ClinicalTrials.gov" (`.all-studies`) | `#37827F` = 4.50 |
| 5 | `#429D9A` on cream `#F5F0E8` | 11 to 12 px | **2.84** | 4.5 | "How to use Moonlight.", "How to read a card", footer: hello@ email, Corrections, Paper | `#337876` = 4.53 |
| 6 | `#327F80` on mist `#E7F1EF` | 11 px bold | **4.07** | 4.5 | Protein name in the research pathway, e.g. INHBA, PTGIR (`.path-node.protein-node`) | `#2F7778` = 4.52 |
| 7 | `#327F80` on cream | 11 px bold caps | **4.13** | 4.5 | Section eyebrows ("Disease results", "How to use Moonlight") | `#2F7879` = 4.53 |
| 8 | `#327F80` on cream | 13 px bold | **4.13** | 4.5 | "Show more" / "Show less" (`#about-more`) | `#2F7879` = 4.53 |
| 9 | `#429D9A` on white | 16 px | **3.22** | 3 for a glyph | The "→" arrows in the pathway (`.path-arrow`) | Passes as a graphic (3:1). It only fails the 4.5 text rule. Leave it. |
| 10 | Send button, white text on `#429D9A` (Report form) | 13 px bold | **3.22** when on | 4.5 | Report form "Send" (`.report-send`). It sits disabled at half opacity until the form is filled, and disabled controls are exempt, but once enabled it fails | `#2F7778` button (white on it = 5.21) |

Counts on the live PAH page: row 1 appears about 120 times (every card), row 2 about 100, row 3 about 70, row 6 about 80 across tabs.

## One shade that fixes everything
`#2F7778` passes on all three light backgrounds: white 5.21, cream 4.59, mist 4.52.

## The two screenshots
Both are the PAH page at 390 px, left = live today, right = after. They are made by laying extra CSS over the live page in the browser. The repo is unchanged.

1. `docs/ticket_G2_darker_teal_before_after_390.png`: `--teal` and `#327F80` both become `#2F7778`.
   Re-measured: **0 failures**, except the disabled Send button. The lowest passing ratio is 4.52.
   Look-out: teal also draws card edges, the tab bar and the diamonds, so they darken too. And text teal on the navy guide band gets worse: `#2F7778` on navy is **3.19**. In this test the guide arrow `.chain .arrow` was kept at `#429D9A`. If the real change just swaps `--teal`, that arrow fails. So use a new text-only token and leave `--teal` for decoration and dark backgrounds.
2. `docs/ticket_G2_alternative_before_after_390.png`: links (Report, Source record, years, NCT, footer, "How to use") become navy `#101F31` (14 to 16:1) with a teal underline kept. Eyebrows, protein names and "Show more" use the existing grey `--muted` `#566877` (5.0 to 5.8). Teal stays on borders, arrows and diamonds.
   Re-measured: **0 failures** except the 3:1 arrows. The lowest passing ratio is 4.87.
   Trade-off: the page loses most of its teal on text, so links are told apart by the underline only. Navy links look like body text.

## What I did not verify
- Hover, focus and print states, and the Approved-tab folded boxes on other diseases.
- Only the PAH page and the home and guide screens. Other diseases use the same CSS, so the same pairs should recur, but I did not scan them.
- Contrast of the 3 px teal card borders, focus rings and tab outlines (non-text 3:1). They were not measured.
- Whether `#2F7778` or navy fits Sidha's design. That is a design choice for Kashish and Sidha.

## For Kashish, in five sentences
1. Text needs enough difference from its background, like a pencil line on paper: a pale pencil on cream is hard to read, and a lot of Moonlight's teal writing is that pale.
2. I checked every piece of writing on the page with a computer, and only two teals fail: the bright one for links like Report and Source record, and a slightly darker one for small labels like Show more and the protein names.
3. A teal about 15% darker, `#2F7778`, fixes all of them on every background.
4. I tried it two ways on the PAH page: Picture 1 makes the teal darker, Picture 2 makes links dark navy and keeps teal only for decoration, and I changed nothing in the real page.
5. You and Sidha pick which one looks like Moonlight, and then a later ticket changes the code.
