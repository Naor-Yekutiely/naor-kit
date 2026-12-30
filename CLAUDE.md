# naor-kit

A public Claude Code plugin marketplace. `.claude-plugin/marketplace.json` lists the plugins; each lives in
`plugins/<name>/`. Skills (`skills/<skill>/SKILL.md`) and mods (`hooks/`, with tests) sit side by side.

## Rules

- **Plugins are independent.** No `dependencies` between plugins in this repo. Each must install and work alone.
- **This repo is public.** No secrets, tokens, personal paths (`/Users/...`), employer names, customer names or private
  project names, in files, commit messages or PR descriptions. Examples stay fictional (like Acme Parcel).
- **Keep the README in step, in the same change.** Whenever you add, rename, change what a plugin does, change its
  requirements, or remove a plugin, update `README.md`:
  - its row in the **Plugins** table (name, one line on what it does, install command);
  - its own section (what it does, install command, how to use it, what it needs);
  - the install/update/uninstall examples if they name it.

  If the plugin has its own `plugins/<name>/README.md`, update that too. A plugin change without the matching README
  change is not done.
- **Media stays out of plugins.** Screenshots and demo GIFs go in `docs/<name>/`, not inside `plugins/<name>/`:
  everything in a plugin folder is downloaded on every install. PNGs elsewhere are gitignored. The plugin's own
  `.claude-plugin/icon.png` is the one exception. Rebuild media with its script when the plugin's look changes:
  `scripts/system-map-gif.sh` (system-map's README GIF), `plugins/subagents-conductor/scripts/demo/make-demo.py`
  (conductor's demo GIF; a live session that costs tokens).

## Adding a plugin

1. Create `plugins/<name>/.claude-plugin/plugin.json` (name, version `0.1.0`, description, author, homepage,
   repository, license `MIT`, keywords) and its skills, hooks or commands. Don't start the name with `claude-`.
2. Add it to `.claude-plugin/marketplace.json` with a one-line description.
3. Add it to `README.md` as above.
4. Validate: `claude plugin validate .` and `claude plugin validate plugins/<name>`. For a mod, also
   `claude plugin test plugins/<name>`.

## Changing a plugin

- Bump `version` in its `plugin.json` on every change (semver). `claude plugin update` skips a same-version change.
- Update the README if what it does or needs changed.

## Releasing

After the change is merged to `main`, tag and release each plugin whose version changed:

```bash
claude plugin tag plugins/<name> --push          # creates and pushes <name>--v<version>
gh release create <name>--v<version> --title "<name> v<version>" --notes "<what changed, for users>"
```
