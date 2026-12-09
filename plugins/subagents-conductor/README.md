# subagents-conductor

![conductor demo: three subagents working with their model, effort and tokens; clicking one opens its transcript, back to main, stopping another, then the rest reply to main and the stage clears](https://raw.githubusercontent.com/Naor-Yekutiely/naor-kit/main/docs/subagents-conductor/demo.gif)

A Claude Code mod that turns the subagent list under the prompt into a live pixel-art stage: a Claude-logo
conductor yelling at its subagents, one coloured figure per agent, and wires that light up while they work.

At a glance, for every subagent:
- **what it's doing right now**: 💻 command, 🔍 search, 📄 read, 📝 edit, 💭 thinking
- **how long** it has been running, its step count, model, effort and tokens
- **health**: 🚨 stuck (no progress for 60 s, or one tool call running over 5 min), 🧟 zombie (nothing for 10 min), 💤 waiting
- **the final reply** flying back to main as a 📨 envelope

You can also click a subagent's name to open its transcript, and use `✖ stop` / `✖ stop all` to kill runaway agents in one click.

It spends **no tokens**: it only reads the agent list and the subagents' own steps.

Part of [naor-kit](https://github.com/Naor-Yekutiely/naor-kit). It used to live in its own repo,
`Naor-Yekutiely/subagents-conductor`; installs from there keep receiving updates from here.

## Install

```
claude plugin install subagents-conductor --marketplace Naor-Yekutiely/naor-kit
```

This adds the `naor-kit` marketplace if you don't have it yet. Add `--scope project` to install it for one project only.

## Update

```
claude plugin marketplace update naor-kit
claude plugin update subagents-conductor@naor-kit
```

## Use

Ask Claude to start a few subagents. The stage appears under the prompt while they run.

- `/conductor big` shows 4 rows per agent (the default)
- `/conductor small` shows 2 rows per agent

The size you pick is remembered across sessions.

## Develop

From this folder:

```
claude --plugin-dir .          # run it from this folder
claude plugin validate .
claude plugin test .
uv run scripts/demo/make-demo.py   # re-record the demo GIF (a live session: costs tokens)
```

The design notes are in [DESIGN.md](DESIGN.md).

## License

MIT
