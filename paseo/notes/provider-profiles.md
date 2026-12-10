# Provider profiles

The live template defines exactly two derived Codex providers, Supervisor and
Peer, whose `command` launches `codex-room` with an isolated `CODEX_HOME`, and
three derived Claude providers, `claude-supervisor`, `claude-lead`, and
`claude-peer`, whose `command` launches `claude-room <role>` with an isolated
`CLAUDE_CONFIG_DIR`.

Paseo v0.11.4 (as in v0.8.0) resolves a replaced Claude `command` as the Claude Code executable:
it runs `claude-room <role> --version`, `claude-room <role> auth status`, and the
Agent SDK session as `claude-room <role> <sdk flags>`. The launcher must therefore
forward every argument and keep its own diagnostics on stderr.

`claude-supervisor` and `claude-lead` add `--chrome` after the role, so their
sessions get the Claude in Chrome tools (`mcp__claude-in-chrome__*`) and act in
the operator's signed-in Chrome through the paired extension. In print/SDK mode
Claude Code loads these tools only with `--chrome`; the `/chrome` "enabled by
default" setting is not enough. `claude-peer` never gets `--chrome`, and
`scripts/verify` enforces both. `--chrome` before `--version` and `auth status`
is accepted (checked with Claude Code 2.1.328).

Each `claude-*` provider also sets `env.CLAUDE_CONFIG_DIR` to the role's
runtime (`~/.claude-runtime/<role>`). `claude-room` exports the same value for
the CLI, but Paseo reads the session transcript itself, from
`$CLAUDE_CONFIG_DIR/projects/<cwd>/<session>.jsonl` (default `~/.claude`), when
it restores an agent's history after a daemon restart. Without the provider
`env`, a restarted daemon looks in `~/.claude`, finds nothing, and shows the
chat as empty although the session is intact. The provider's
`disallowedTools` list repeats the runtime deny list as defense in depth.

`models` is a replacement catalog for each custom profile. `additionalModels` would be additive; this setup does not currently use it.
