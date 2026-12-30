# naor-kit

[Claude Code](https://claude.com/claude-code) plugins, skills and mods that I build and use every day,
in one marketplace. Each plugin stands alone: install only the ones you want.

## Plugins

| Plugin | What it does | Install |
|---|---|---|
| [system-map](#system-map) | Builds an interactive architecture explainer for a software system and publishes it as a Claude artifact. | `claude plugin install system-map --marketplace Naor-Yekutiely/naor-kit` |
| [subagents-conductor](#subagents-conductor) | A live pixel-art stage under the prompt: what every subagent is doing, for how long, and whether it's stuck, with one-click stop. | `claude plugin install subagents-conductor --marketplace Naor-Yekutiely/naor-kit` |

## Install

Run a plugin's install command, from the table or its own section, in a shell. The first one also adds the `naor-kit` marketplace.
Add `--scope project` to install a plugin for one project only; the default, user scope, loads it in every session.

Prefer to work inside a Claude Code session? Add the marketplace once, then pick plugins from `/plugin`:

```
/plugin marketplace add Naor-Yekutiely/naor-kit
```

**Update** to the latest versions:

```bash
claude plugin marketplace update naor-kit
claude plugin update <plugin>@naor-kit
```

**Uninstall:** `claude plugin uninstall <plugin>@naor-kit`

---

## system-map

![The map of the fictional Acme Parcel example in Full detail with Everything live on: three bands of components, every arrow lit with requests flowing along it, and a Start here panel](docs/system-map/map.gif)

Builds a "live map" of a software system: one self-contained HTML page that explains what the parts are,
how they connect and how data moves through them, for engineers and non-engineers alike. Claude publishes it as a
Claude artifact, so you get a link to share.

**What the page has**
- A clickable map in 2 to 4 levels (for example global, region, customer), with a *High level* / *Full detail* toggle.
- A side panel for every part: what it does, why it exists, what breaks without it.
- Pop-outs for the outside systems each part talks to.
- Optional tabs, picked when you start:
  - **Play a flow:** animated end-to-end stories.
  - **Ship a change:** a release stepped through the way production sees it, plus a failed release and a rollback.
  - **A day in &lt;system&gt;:** a 24-hour clock of the scheduled jobs.
  - **Where it runs:** regions, clusters and environments.
  - **Quiz:** click-the-box questions.

![The Ship a change tab: a release stepped through stage by stage, showing which copies run which version and where requests go](docs/system-map/ship-a-change.png)

**Install**

```bash
claude plugin install system-map --marketplace Naor-Yekutiely/naor-kit
```

**Use it.** Ask Claude Code for an architecture overview of a system, for example:

```
Make a system map of this repo for new engineers
How does our payments service work? Make an architecture explainer for the CS team.
```

Claude asks which tabs you want and who will see the page, researches the sources (code, docs, deploy config),
shows you an inventory to confirm, builds the page, checks its layout, and publishes it.

**Needs**
- Claude Code with Claude artifact publishing available, to get a shareable link.
- Chrome or Chromium, and `python3`, for the layout check. If Chrome isn't in a standard place, set `CHROME=/path/to/chrome`.

The screenshots show *Acme Parcel*, the fictional example bundled with the skill
([`example-acme.html`](plugins/system-map/skills/system-map/assets/example-acme.html)).

---

## subagents-conductor

![conductor demo: three subagents working with their model, effort and tokens; clicking one opens its transcript, back to main, stopping another, then the rest reply to main and the stage clears](docs/subagents-conductor/demo.gif)

A mod that turns the subagent list under the prompt into a live pixel-art stage: a Claude-logo conductor yelling
at its subagents, one coloured figure per agent, and wires that light up while they work. For every subagent:

- **what it's doing right now**: 💻 command, 🔍 search, 📄 read, 📝 edit, 💭 thinking
- **how long** it has been running, its step count, model, effort and tokens
- **health**: 🚨 stuck (no progress for 60 s, or one tool call running over 5 min), 🧟 zombie (nothing for 10 min), 💤 waiting
- **the final reply** flying back to main as a 📨 envelope

Click a subagent's name to open its transcript, and use `✖ stop` / `✖ stop all` to kill runaway agents in one click.
It spends **no tokens**: it only reads the agent list and the subagents' own steps.

**Install**

```bash
claude plugin install subagents-conductor --marketplace Naor-Yekutiely/naor-kit
```

**Use it.** Ask Claude to start a few subagents; the stage appears under the prompt while they run.
`/conductor big` shows 4 rows per agent (the default), `/conductor small` shows 2. The choice is remembered.

**Needs** a Claude Code terminal session; other surfaces keep the standard agent list.

**Moved here** from `Naor-Yekutiely/subagents-conductor`. Installs from that marketplace keep receiving updates
from this repo; to switch, run `claude plugin uninstall subagents-conductor@subagents-conductor` and install it with
the command above. More in its [README](plugins/subagents-conductor/README.md) and
[design notes](plugins/subagents-conductor/DESIGN.md).

---

## Contributing

Issues and pull requests are welcome. To add or change a plugin, see [CLAUDE.md](CLAUDE.md): it lists the steps,
and coding agents working in this repo follow it too.

To try a plugin from a clone without installing it:

```bash
claude --plugin-dir plugins/<plugin>
claude plugin validate .
claude plugin test plugins/subagents-conductor   # mods with hooks have tests
```

## License

[MIT](LICENSE)
