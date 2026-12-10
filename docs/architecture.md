# Architecture

## Control flow

```text
~/.paseo/config.json
  custom provider command
      |
      v
~/.local/bin/codex-room <role>
      |
      +-- codex-room-sync <role>
      |     +-- reads ~/.codex/config.toml
      |     +-- reads ~/.config/codex-room/overlays/<role>.config.toml
      |     +-- reads codex debug models
      |     `-- writes ~/.codex-runtime/<role>/
      |
      `-- CODEX_HOME=~/.codex-runtime/<role> codex ...
```

Claude seats follow the same pattern on Claude Code. The Lead is Claude-only;
Supervisor and Peer also have a Claude seat so work can continue when Codex
stops for a provider reason:

```text
~/.paseo/config.json  provider claude-<role> (extends "claude")
      |
      v
~/.local/bin/claude-room <role> <Agent SDK flags>
      |
      +-- claude-room-sync <role>
      |     +-- reads ~/.claude/settings.json (optional base)
      |     +-- reads ~/.config/codex-room/overlays/<role>.claude.json
      |     +-- reads instructions: lead.claude.md, or developer_instructions
      |     |   of <role>.config.toml for Supervisor and Peer
      |     `-- writes ~/.claude-runtime/<role>/{settings.json,CLAUDE.md}
      |
      `-- CLAUDE_CONFIG_DIR=~/.claude-runtime/<role> claude ...
```

Reusing the Codex `developer_instructions` keeps one role contract for both
seats of a role. Provider hand-over is described in the shared contract
(`WORKSPACE_PROTOCOL.md`, "Checkpoints and provider handoff").

## Ownership

| Layer | Owner | Mutable state |
| --- | --- | --- |
| `~/.codex` | Operator/Codex | Auth, global config, skills, plugins, sessions |
| `~/.config/codex-room` | This repository | Role overlays and the workspace protocol reference |
| `~/.codex-runtime` | `codex-room-sync` | Generated configs plus role-local sessions and databases |
| `~/.claude` | Operator/Claude Code | Daily Claude Code config, credentials, skills, plugins |
| `~/.claude-runtime` | `claude-room-sync` | Generated settings/instructions plus sessions and state for each Claude seat |
| `~/.paseo` | Paseo | Provider config, agents, projects, worktrees, logs and identity |
| Paseo stable release checkout | Git | Source code for CLI, daemon and Desktop |

## Runtime merge

For a role, the sync script:

1. Reads the operator's Codex user config as the base.
2. Replaces an allowlisted set of top-level scalar values from the role overlay.
3. Adds role-specific `developer_instructions`.
4. Generates a model catalog with native multi-agent metadata removed.
5. Forces `[agents].enabled = false` and all native multi-agent feature flags off.
6. Symlinks shared Codex resources and the common model instructions.

Supervisor, Lead, and Peer retain a canonical
`plugins -> ~/.codex/plugins` symlink. Existing additional runtime directories
and private workflow files are not generated, inspected, migrated, or removed.
The launcher has one public route: it accepts one of the three retained roles,
regenerates that role's runtime, and starts Codex with its isolated
`CODEX_HOME`.

The retained `WORKSPACE_PROTOCOL.md` is not linked into role runtimes. Each
workspace can provide its own `docs/WORKSPACE_PROTOCOL.md`.

CLI flags and trusted project `.codex/config.toml` files can still override generated user-level values according to normal Codex precedence.
