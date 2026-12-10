# Desktop build

`paseo-local-update` is a Bash script (zsh is not required) with a macOS and a
Linux flow. Both first:

1. Validate the official stable release tag/commit, normalized remotes, tracking,
   clean tracked/index state, lockfile, and lifecycle-hook policy.
2. Fetch the stable tag and verify its immutable commit and allow only an exact-pin no-op or a
   clean fast-forward to it. No pull, merge, rebase, or reset is used.
3. Run `npm ci` and prove `package-lock.json` is unchanged.

macOS then:

4. Builds the architecture-specific Desktop directory bundle.
5. Applies an ad-hoc code signature and verifies it.
6. Stops the current Desktop and daemon.
7. Backs up and replaces `/Applications/Paseo.app`.
8. Relinks the local CLI, starts the daemon and opens Desktop.

Linux (verified target: Ubuntu 26.04, x86_64) then:

4. Builds the unpacked `--linux dir` target. The AppImage target is not used:
   its runtime needs FUSE 2 (`libfuse2t64`), which current Ubuntu does not
   install by default.
5. Since v0.11, Paseo's after-pack step installs a launcher script as `Paseo`
   and the Electron binary as `Paseo.bin`. The launcher uses user namespaces
   when available, then a root-owned SUID `chrome-sandbox`, and otherwise starts
   with `--no-sandbox`. With `--sandbox`, the updater makes the staged
   `chrome-sandbox` `root:root 4755` (sudo), as the upstream `.deb` does;
   without it, an AppArmor-restricted host runs Desktop unsandboxed and the
   updater prints a note. No AppArmor profile is installed.
6. Stops the current Desktop and daemon.
7. Moves the previous install to `paseo-desktop.previous-<timestamp>` and
   publishes the new build into `~/.local/opt/paseo-desktop` (no sudo).
8. Writes `~/.local/share/applications/paseo-desktop.desktop`, registers the
   `paseo://` handler, relinks the local CLI, starts the daemon, and launches
   Desktop when a graphical session is present.

Both flows should be run interactively by the operator. Override paths with
`PASEO_INSTALLED_APP` and `PASEO_DESKTOP_ENTRY`.
