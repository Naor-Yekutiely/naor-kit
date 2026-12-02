# naor-skills

My personal Claude Code skills and plugins, kept in one private repo so every machine has the same set.

## Install on a machine

```bash
claude plugin marketplace add Naor-Yekutiely/naor-skills   # private: needs `gh auth login` for github.com
claude plugin install system-map@naor-skills
```

Update after pushing changes:

```bash
claude plugin marketplace update naor-skills && claude plugin update system-map@naor-skills
```

## Plugins

Installing `system-map` also installs `conductor` (a dependency), so the two commands above set up both.

| Plugin | What it does |
|---|---|
| `system-map` | Ask for a system architecture explainer. It asks which tabs you want (flows, a 24-hour job clock, where it runs, a quiz), researches the system, builds an interactive live map from the bundled template, checks the layout in headless Chrome, and publishes it as a Claude artifact. |
| `conductor` | Pixel-art stage under the prompt showing what every subagent is doing. Lives in its own public repo, [subagents-conductor](https://github.com/Naor-Yekutiely/subagents-conductor); this marketplace only points to it. |

## Adding a plugin

1. Create `plugins/<name>/.claude-plugin/plugin.json` and `plugins/<name>/skills/<skill>/SKILL.md`.
2. Add the plugin to `.claude-plugin/marketplace.json`.
3. Bump `version` in the plugin's `plugin.json` on every change (`plugin update` skips same-version changes), run `claude plugin validate .`, and push.
