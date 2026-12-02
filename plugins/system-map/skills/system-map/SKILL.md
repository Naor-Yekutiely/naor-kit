---
name: system-map
description: Build an interactive "live map" architecture explainer for a software system and publish it as a Claude artifact (HTML). Use it when the user asks for a system design or architecture overview, an architecture explainer or walkthrough, a "how does X work" page, a component map, or onboarding material on a system's architecture for engineers or non-engineers (CS, SRE, PMs). The page has a clickable map in levels with a High level / Full detail toggle, side panels with what each part does, pop-outs for outside systems, and optional tabs: animated flows, step-by-step releases and rollbacks, a 24-hour job clock, deployments, and a quiz.
---

# System map

You build one self-contained HTML page that explains a real system: what its parts are, how they connect, and how data moves through it. The audience is usually mixed, and many of them are not engineers. They should leave understanding the system, not just having seen a diagram.

The look, feel and interaction model are fixed. They come from `assets/template.html`, a working page for the fictional "Acme Parcel" system. **Build every page from that template:** keep its engine, CSS and behavior, and replace its data. Do not redesign it, and do not start from a blank page.

## Step 1: Ask first (one round, before any research)

Ask with AskUserQuestion in a single call. Skip any question the request already answers.

1. **Tabs** (multiSelect). System map is always included; don't list it as an option. The options are:
   - *Play a flow*: animated end-to-end stories.
   - *A day in <system>*: a 24-hour clock of the scheduled jobs. Offer it only if the system has scheduled or batch work.
   - *Ship a change*: a release stepped through the way production sees it (which copies run which version, where requests go, a dropped-requests counter), plus what happens when it fails and how a rollback works. Offer it whenever the system is deployed as a running service; it is usually worth including.
   - *Where it runs*: regions, clusters, environments and counts.
   - *Quiz*: 5–8 click-the-box questions.
2. **Purpose.** Is it a live walkthrough in a meeting, onboarding material people read alone, or a reference page people come back to? A walkthrough needs strong flows and a short intro. A reference page needs richer panels and fewer flows.
3. **Who will see it.** The team only, the whole company, or people outside the company? This decides whether internal hostnames, customer names, ticket ids, cluster names and real counts can appear on the page. When in doubt, leave them out.
4. **Sources of truth**, if the request doesn't say: repo paths, docs, deployment config, dashboards or live data the user wants used.

## Step 2: Research, then show an inventory (second checkpoint)

- Build the picture from the real sources. Don't guess. In a big codebase, hand the sweep to subagents and keep only their conclusions.
- Gather:
  - The components: what each does and stores, and its inputs and outputs.
  - Which components are shared and which exist once per customer or instance.
  - The outside systems each component talks to.
  - Every scheduled job, with its schedule, if the clock tab is on.
  - The real counts, if the "Where it runs" tab is on.
  - How a release happens, if the "Ship a change" tab is on: what starts it, the pipeline stages, how migrations run, how new copies are health-checked and get traffic, how old ones drain, how a rollback is done, and what a rollback does not undo (usually the database).
- Group everything into **2–4 levels**, which become the horizontal bands. Examples: global / regional / customer, or edge / core / data.
- Show the user a short inventory and wait for a reply. It should contain:
  - The levels and their components, one line each.
  - The outside systems.
  - **3–5 proposed flows**, each a one-line story.
  - The time zone for the clock. Ask if it isn't known, and always show UTC beside it.
  - Every claim with its source (`file:line` or a link), and anything you couldn't confirm labeled **unconfirmed**. Never smooth over a gap. An unconfirmed item goes on the page labeled as unconfirmed, or stays off the page.

## Step 3: Build from the template

All `assets/...` paths are relative to this skill's base directory (shown when the skill loads), not to the working directory.

Copy `assets/template.html` to the scratchpad, rename it after the system, and change the blocks below. Edit the data, not the engine.

| Block in the template | What to put there |
|---|---|
| `<title>`, `<h1>`, intro `<p>`, `.facts` row, `<footer>` | System name, a one-sentence description of what it does, 4–5 headline numbers, and the sources with their date and key hints. Remove the "Fictional example" sentence. |
| `TABS` | Only the tabs the user picked; `'map'` is always first. Tabs that aren't listed are removed and the number keys renumber themselves. |
| `N` (nodes) | One entry per component: `id`, `t` title, `s` subtitle, `l` level (`g`/`r`/`t`/`p`, see **Levels** below), `what`, `why`, `facts[]`, `scope`, an optional `analogy`, and `sched:true` for scheduled components. A `bus:true` node is a full-width bar. |
| `LAYOUT` | `[x, w]` per node. Rows come from `y` in `N`. `N`, `LAYOUT` and `bands` use unscaled coordinates (the engine multiplies them by `KX`/`KY`); `EXT` uses final, scaled coordinates. Keep gaps of at least 60 px wherever boxes connect side by side. |
| `SHORT` | Shorter title or subtitle overrides, used on the map only. |
| `E` (edges) | `[id, from, to, label, dx, via(B), labelPos(B, geo)]`. Name the id `from-to` (flows and the panel refer to edges by id). Labels are 1–3 plain words. Ids starting with `ov-` are overview arrows, shown only in High level. Use `via` for routed lines (at least three points) and `dx` for a pair of up/down arrows. |
| `DEEP` | Nodes hidden in High level. High level should show about 6–10 boxes on the core path, and the `ov-` edges bridge the gaps. |
| `bands` | One per level: name, a one-line subtitle, and the y range. |
| `EXT` | Outside-system pop-outs per node, positioned in empty map space. A `sat` is a single box; a `burst` is a card of chips for a long list. The `OUTSIDE ACME` tag text in `drawExtras` must name the system. |
| `introPanel` | "Start here": one line per level, then three ideas to keep. |
| `FLOWS` | 3–5 stories of 5–10 steps each, each with a `name` and a one-line `blurb`. Each step lights `n` nodes and/or `e` edges and has a 1–2 sentence caption `c`. Use `alarm` to show a failure. |
| `Q` | 5–8 questions; `a` is the list of correct node ids, `why` the one-line explanation shown after answering. |
| `EV`, `TZ_OFFSET`, `TZ_LABEL`, `TZ_NAME`, `EVERY_MIN` | Clock events: `arc` for a time range, `pt` for a moment, `every` for a repeating job, `ring` for continuous work. Times are local, and every description gives UTC in brackets. Also set the zone constants, the slider's start `value`, `aria-label` and `setTime(...)`, the clock legend, the intro text and the “Quiet hours” text. `TZ_OFFSET` may be fractional (5.5); with daylight saving, use the offset for the date the page is presented and say which in the intro. |
| `DEPLOY`, `DEPLOYS` | The *Ship a change* tab. `DEPLOY` names its boxes: `client`, `edge` (each `[title, subtitle]`), `front` (the service that takes requests, up to 4 copies), `back` (an optional second service, up to 2 copies; give `back:[]` in every step to hide it), `db`, and `who` ("Players are on v42"). `DEPLOYS` holds 3–5 stories: a normal release, a failure that stops it before new code runs, a new copy that fails its health check, and a rollback. Each story has its own `stages` list and steps that state the **whole picture**: `at` (a stage key), `front` and `back` as `[version, state]` pairs (`serving`, `starting`, `checking`, `draining`, `stopped`, `failed`, `erroring`, or `''` for an empty slot; keep each copy in the same slot across steps), `db` (one line), `dbs` (`hot` or `bad`), `h` title, `c` caption, `why` (the one-line point), `fail` on a failed stage, and `done` on the last step. |
| `LIVE`, `IDLE`, the `#realms` section and its render code | Deployments that serve users, with counts, and idle ones. Offer this tab only when the system has several deployments worth comparing. |
| Band and tab names | Level names in the filter chips (`Global` / `Region` / `Customer`) and in `LV`. |

A dropped tab's section and code may stay; they are hidden and run harmlessly. If you drop flows or quiz, set `FLOWS` or `Q` to `[]`.

**Levels.** The engine has four level colors: `g`, `r`, `t` and `p` (CSS `--global`, `--regional`, `--tenant`, `--platform`). Use them in that order, top band to bottom, whatever the levels are called. Then:
- Keep one filter chip per level in `#filters` (`data-f` = the letter). Remove the chips for unused letters, and add a `p` chip if you use four levels.
- Set `LV` to the level names.
- Keep the `Scheduled jobs` chip only if some nodes have `sched:true`.

**Canvas size.** To make room, change these together:
- The `bands` y ranges.
- The rows' `y` values.
- The SVG `viewBox` height (`0 0 1320 1200`).
- The band width (`1188 * KX` in the bands loop).

**Leftovers.** The engine also contains example text outside the data blocks. Before Step 4, run `grep -n -i -E "acme|parcel|warehouse|routing book|CET|europe/berlin" <page>` and rewrite every hit. Check these in particular:
- the `OUTSIDE ACME` tag;
- the comments;
- `aria-label`s;
- the `introPanel` hint;
- the “Where it runs” headings, hint and environment tiles;
- the footer key hints, which must match the tabs you kept.

**Writing:**
- Use plain words and active voice, and explain each piece of jargon once, in the panel.
- `what` says what the part does. `why` says why it exists. `facts` are what a non-engineer would care about: when it runs, what breaks without it, and its limits.
- An analogy is welcome where it helps someone picture the part (a front desk, a post office).
- No copy counts on the map (`API ×2`, `3 workers`): they go stale. Say how a part scales instead ("scales out" in the subtitle) and put today's count, if it matters, in the panel or the “Where it runs” tab.
- Keep the map sparse. If a detail doesn't help the audience, it goes in the panel, not on the map.

## Step 4: Check the layout (required)

Run `bash <skill dir>/assets/check.sh <page.html> <shots-dir>`. It walks every state: both detail levels, every filter, every node click with its pop-outs, and every flow step. It prints `CHECK` followed by one line per problem, and saves screenshots. It also steps through every release story, checking that each stage exists, the copy counts fit, and no text is clipped. Besides overlaps and clipping, it reports arrows that touch a label (not only cross it), arrows that land at a box corner or slide in at a shallow angle, and arrows that run through or right next to a band title.

- **Fix the layout until the output is only `CHECK`.** Move boxes, widen gaps, shorten labels or subtitles, or use a `labelPos` or `via`. Never shrink the text. If the map is crowded, make it bigger: raise `KX`/`KY`, the band ranges and the SVG `viewBox` height.
- An arrow between bands has to cross each band's top edge somewhere. Keep that crossing clear of the band title and subtitle: route it along the far left edge (a `via` at x ≈ 12), or anywhere right of the subtitle.
- Two arrows from one box to neighbours that sit side by side read best as one shared line that splits: give both the same `via` start and let each drop straight into its target.
- `NO OUTPUT` means the page threw an error; read the console.
- Look at the screenshots yourself before publishing.

The check needs Chrome or Chromium. If it isn't found, set `CHROME=/path`. If none is available, say so, and review screenshots from another browser by hand.

## Step 5: Publish as an artifact

- Follow the Artifact tool's own rules (quickstart / artifact-design). The template already meets the page contract: color tokens on `:root`, dark mode, a phone-width layout, Google Fonts, and no other external assets. If that guidance and the template disagree, the template wins: keep its design, and don't switch to a design system.
- Publish the HTML file with an icon such as `map`. Give a one-sentence description.
- Republish every revision to the **same file path**, so the URL stays the same.
- In the reply, give the link and a few lines on what is on the page. List anything unconfirmed or left out.

## Iterating

- Expect several rounds of feedback. After every change, rerun the check.
- When the user reports an overlap or clipping that the check missed, extend `assets/check.js` (in the plugin repo) to catch it, so it can't come back.
- Keep accuracy ahead of density. A new fact goes in a panel unless it changes the story the map tells.

## Reference

`assets/example-acme.html` is the full fictional example with every tab on. Open it to see the target feel. Never ship its content.
