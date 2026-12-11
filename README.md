# Codex Room Setup

Reproducible configuration for a three-role room running through an official Paseo stable release. Lead runs on Claude Code. Supervisor and Peer each have a Codex seat and a Claude Code seat with the same role contract, so work can continue on Claude when Codex hits a usage limit (see [Provider fallback](#provider-fallback)):

```text
Paseo provider codex-supervisor / codex-peer
  -> codex-room <supervisor|peer>
  -> codex-room-sync
  -> isolated ~/.codex-runtime/<role>
  -> Codex app-server

Paseo provider claude-supervisor / claude-lead / claude-peer
  -> claude-room <supervisor|lead|peer>
  -> claude-room-sync
  -> isolated ~/.claude-runtime/<role>   (CLAUDE_CONFIG_DIR)
  -> Claude Code (Agent SDK)
```

This repository deliberately does **not** own `~/.codex` or `~/.claude`. Each operator installs and authenticates Codex and Claude Code independently. `codex-room-sync` reads the operator's existing `~/.codex/config.toml` as its base and shares their auth, skills, plugins, and global `AGENTS.md` by symlink. Hooks are shared only when `hooks.json` exists. `claude-room-sync` merges the operator's `~/.claude/settings.json` with the role's `<role>.claude.json` overlay, writes the role instructions as the runtime `CLAUDE.md` (the Lead from `lead.claude.md`; Supervisor and Peer from the `developer_instructions` of their Codex overlay, so both seats share one contract) (importing an operator `~/.claude/CLAUDE.md` when present), and shares `skills`, `plugins`, and `commands` by symlink when they exist; each seat keeps its own claude.ai login (see [Claude seat login](#claude-seat-login)). The daily `claude` CLI keeps using `~/.claude` unchanged.

## What gets installed

The `home/` directory mirrors `$HOME`:

| Repository source | Local destination |
| --- | --- |
| `home/.config/codex-room/` | `~/.config/codex-room/` |
| `home/.local/bin/codex-room*`, `claude-room*`, `paseo-local-update` | `~/.local/bin/` |
| `home/.paseo/config.json.template` | `~/.paseo/config.json` |

The public installer creates this checkout-aware symlink:

```text
~/.local/bin/paseo
  -> ~/projects/supervisors/paseo/packages/cli/bin/paseo
```

`@@HOME@@` placeholders are rendered during installation. Runtime databases, sessions, logs, auth files, keypairs, tokens, worktrees, and backups are never installed from or exported into Git.

## Install

Prerequisites:

- macOS or Linux (verified on Ubuntu 26.04) with Bash, Python 3.11 or newer,
  Git, Node 22, npm 10 or newer, and jq. zsh is not required. Ubuntu's `npm`
  package is 9.2.0, which rejects Paseo's lockfile; replace it in your user
  prefix with `npm i -g npm@10`.
- One Codex CLI (0.150.1 or newer) on `PATH`. Paseo Desktop starts its daemon
  with the desktop session's `PATH` (from `~/.profile`), which can resolve an
  older copy than your terminal does, such as a standalone install in
  `~/.local/bin`. That copy cannot resume newer Codex threads ("paginated_threads
  is not supported yet"); `codex-room` refuses it and `scripts/doctor` warns.
- Claude Code CLI installed and logged in (`claude` on `PATH`) for the Lead and
  the Claude Supervisor/Peer seats.
- Codex CLI installed and authenticated, with an existing `~/.codex/config.toml`,
  `auth.json`, `AGENTS.md`, `skills/`, and `plugins/` available for runtime
  sharing. `hooks.json` is optional: an existing file is shared, while an
  absent file is skipped without creating anything in the operator home.
- `~/.local/bin` on `PATH`.

```bash
git clone https://github.com/hoangnb24/codex-room-setup.git codex-room-setup
cd codex-room-setup

./install                         # read-only plan and prerequisite check
./install --apply                 # transactional Paseo/config/runtime install
./install --verify                # installed checks plus live provider inventory
```

The root command preflights the pinned Paseo checkout, installs dependencies,
builds the Paseo server/CLI bundles, renders managed HOME files (including
the Claude overlays and `claude-room` launcher), stages the Supervisor and
Peer Codex runtimes, and publishes the complete transition with rollback on a
dependency, build, generation, or final verification failure. It does not
install or authenticate Codex or Claude Code, touch `~/.codex` or `~/.claude`,
start a daemon, or build
Paseo Desktop. Start and reach the local provider daemon explicitly before
live verification:

```bash
paseo daemon start
paseo daemon status
./install --verify
```

`./install --verify` is read-only and fails when the live Paseo provider
inventory cannot be reached. Use `scripts/verify` for an installed-only
diagnostic while the daemon is stopped. Repeating `./install --apply` is the
upgrade path: it regenerates the three managed runtimes, preserves operator
Codex files and existing runtime/session data, and retires only recognized,
unchanged legacy artifacts.

## Disposable container acceptance test

With Docker available, one command exercises the public installer twice against
a fresh, fake operator home:

```bash
make test-container
```

The test uses a digest-pinned Node 22 base with Debian's Python 3.11, mounts
this checkout read-only, and supplies `tests/fixtures/model-catalog.json` so it
does not need Codex API authentication. It downloads the pinned Paseo source
and npm dependencies (excluding untested Electron/Playwright GUI binaries),
but never mounts or copies the host's `~/.codex`, auth,
sessions, plugins, or other operator data. A successful run prints the exact
Codex role inventory, Paseo MCP recipients, runtime tree, and
`CONTAINER_ACCEPTANCE_OK`.

This Linux container checks installer topology, legacy-role rejection,
repeatability, preservation, and real Paseo daemon startup with a provider RPC.
Authenticated Codex sessions, Paseo Desktop/GUI behavior, and macOS
signing/TCC/application restart remain operator checks.

The Paseo source manifest pins official stable release **v0.11.4** and its immutable commit.
It never installs a daily main build or beta. See [release selection and fork migration](docs/paseo-release.md). The public installer
preflights Paseo in a disposable location before changing live state. Paseo uses
`npm ci` and refuses custom Git hooks because its audited `prepare` lifecycle
installs lefthook. The public transaction makes the audited tag authoritative for
a clean checkout on the configured branch and official origin, including when
the checkout is ahead or divergent; the standalone helper remains
fast-forward-only. The recognized old Room fork is migrated once inside the
backed-up install transaction.

The installer backs up every replaced managed file and the Paseo checkout under
`~/.codex-room-backups/core3-<UTC timestamp>-<pid>-<nanoseconds>/` with
owner-only permissions. The coordinator owns the CLI-link backup as part of
the same transaction; the delegated Paseo helper does not create a second
backup. Customized obsolete files are preserved with a warning; only
recognized, unchanged legacy artifacts are retired after backup.

If `Ctrl-C` or `SIGTERM` arrives during apply, the installer settles its
owned helper process group and rolls back the published state. A power loss or
`SIGKILL` can interrupt before rollback and remains an operating-system
durability limit; inspect the restricted transaction backup before retrying.

It never writes to `~/.codex`.

## Paseo Desktop

After the stable checkout exists at `~/projects/supervisors/paseo`:

```bash
paseo daemon start
paseo daemon status
paseo-local-update
```

That command validates provenance and hook/lock safety, advances only to the
audited commit, runs `npm ci`, builds the local Desktop app, backs up the
prior install, installs the new build, and restarts Paseo.

- **macOS:** ad-hoc signs the build and replaces `/Applications/Paseo.app`.
- **Linux (Ubuntu):** builds the unpacked directory target (no AppImage, so no
  FUSE 2 dependency), installs it under `~/.local/opt/paseo-desktop` without
  sudo, keeps the previous build as `paseo-desktop.previous-<timestamp>`, and
  registers `~/.local/share/applications/paseo-desktop.desktop` plus the
  `paseo://` link handler. Ubuntu 23.10 and newer restrict the unprivileged user
  namespaces Chromium's sandbox uses. Paseo's own launcher (`Paseo` wrapping
  `Paseo.bin`) then falls back to `--no-sandbox`, so the default needs no sudo.
  `paseo-local-update --sandbox` instead makes `chrome-sandbox` a root-owned
  SUID helper (sudo, on every update) so Desktop keeps the Chromium sandbox.

## Roles

| Role | Provider | Default model | Reasoning | Paseo MCP injection |
| --- | --- | --- | --- | --- |
| Supervisor | `codex-supervisor` | `gpt-6.1-sol` | medium | yes |
| Supervisor | `claude-supervisor` | `claude-opus-5-5` | medium | yes |
| Lead | `claude-lead` | `claude-opus-5-5` | high | yes |
| Peer | `codex-peer` | `gpt-6.1-sol` | medium | no |
| Peer | `claude-peer` | `claude-sonnet-5-5` (Opus 5.5 high selectable) | medium | no |

Human retains product, cost, external-effect, and irreversible-risk decisions.
Supervisor routes Human intent and bounded recovery. Lead owns technical
framing, dependency order, verification, and explicit candidate acceptance.
Peer owns one bounded outcome and returns an immutable candidate or a concrete
block signal. Lead may request a fresh read-only Peer review when independent
judgment can change a technical decision. The Codex overlays request
`danger-full-access` with `approval_policy = "never"`; the Claude overlays
set `permissions.defaultMode = "bypassPermissions"` for direct launches (Paseo
chooses the session mode in its UI). Every Claude runtime and `claude-*`
provider denies native Claude Code subagents, agent teams, workflows, and
scheduled/remote triggers so that Paseo remains the only coordination path. Read
[docs/architecture.md](docs/architecture.md) before changing these boundaries.

## Provider fallback

When a Codex seat stops for a provider reason (usage limit, quota, rate limit,
or expired login), its conversation cannot move to Claude: the two providers
do not share thread formats. What survives is what was written down, so the
shared contract makes the hand-over explicit:

- A writable Peer keeps a short recovery checkpoint at
  `$(git rev-parse --git-path codex-room/progress.md)`. It lives in the Git
  directory of its worktree, so it is never committed.
- Lead (always on Claude) confirms the stopped Peer is no longer running and
  creates one replacement on the other Peer provider in the same worktree, with
  the original brief, the checkpoint, and the stopped agent's ID. The
  replacement inspects `git status`, the diff, and the checkpoint, repeats any
  unverified step, and inherits the write scope. Lead tells Human which
  provider now carries the work, because cost moves with it.
- When Codex is available again, the Claude replacement finishes its current
  assignment and new briefs go back to `codex-peer`. An unfinished assignment
  moves back only at a natural stop (committed partial work, current
  checkpoint, nothing running), because each switch loses unwritten reasoning.
- A technical failure is routed as `BLOCKED` or `REOPEN_REQUEST`, never as a
  provider switch.
- For the Supervisor, Human opens a `claude-supervisor` chat. It creates its
  own heartbeat; Human removes the stopped Supervisor's heartbeat or archives
  that agent, since Paseo heartbeats belong to the agent that created them.

Work already on disk is kept; the replacement loses only the unwritten
reasoning of the step in progress. The switch is deliberate rather than
automatic, so a provider error is never misread silently and Human always
knows which account is paying.

## Common operations

```bash
# Lower-level maintenance: regenerate all role runtimes after changing an overlay
./scripts/sync-all

# Validate source only, without requiring installed runtimes
./scripts/verify --source

# Verify installed state and the live Paseo provider inventory
./install --verify

# Optional sanitized runtime summaries for local comparison
./scripts/export-runtime-snapshots

```

### Claude seat login

Each Claude seat has its own claude.ai login in
`~/.claude-runtime/<role>/.credentials.json`. Log in once per seat, in a
terminal:

```bash
claude-room supervisor auth login
claude-room lead auth login
claude-room peer auth login
```

Seats must not share one login: OAuth refresh tokens rotate, and Claude Code
serialises refreshes only within one config dir, so seats sharing a login race
when the access token expires and the loser's login dies ("this login reached
its time limit"). `claude-room-sync` therefore never links
`~/.claude/.credentials.json` and drops a legacy link. A login lasts about 30
days; `scripts/doctor` shows how long each seat has left and warns three days
ahead. Restart open seats in Paseo after a login.

`claude-room` also honours a `claude setup-token` token in
`~/.config/claude-room/oauth-token` (mode `600`, override with
`CLAUDE_ROOM_OAUTH_TOKEN_FILE`) or an existing `CLAUDE_CODE_OAUTH_TOKEN`. Such a
token only carries inference scope: seats then lose claude.ai connectors (Google
Sheets/Drive/Docs, AWS, ...), so use it only for seats that need none.

The lower-level scripts are maintenance interfaces used by the public
lifecycle and are not alternate fresh-install commands. See
[docs/operations.md](docs/operations.md) for scope-owned parallel work and handoff,
candidate acceptance, and maintenance runbooks. The composed evidence and
single final Human runbook are in
[docs/acceptance/core4.md](docs/acceptance/core4.md).

Official Codex configuration precedence is documented by OpenAI in the [Codex config basics](https://learn.chatgpt.com/docs/config-file/config-basic.md). `codex-room` uses a separate `CODEX_HOME` per role; this is a local orchestration layer, not a replacement for the operator's Codex installation.
