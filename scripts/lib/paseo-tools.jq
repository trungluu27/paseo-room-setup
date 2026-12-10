# All known providers need an explicit policy: upstream defaults to enabled.
# muse and antigravity are builtin plugin providers since Paseo v0.11.0; hoplite since v0.11.3.
.daemon.mcp.enabled == true and
.daemon.mcp.injectIntoAgents == true and
(.daemon.mcp | has("injectIntoProviders") | not) and
(.agents.providers as $providers |
  (["claude", "codex", "copilot", "opencode", "pi", "omp", "muse", "antigravity", "hoplite", "codex-peer", "claude-lead", "codex-supervisor", "claude-supervisor", "claude-peer"] |
    all(.[]; . as $id | $providers | has($id)))
) and
(.agents.providers | to_entries | all(.[];
  .value.paseoTools.enabled == (.key == "codex-supervisor" or .key == "claude-supervisor" or .key == "claude-lead")
))
