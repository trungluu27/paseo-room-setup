#!/usr/bin/env python3
"""Read-only comparison of explicit Room defaults; not model availability proof."""

import argparse
import json
from pathlib import Path
import sys

try:
    import tomllib
except ImportError:
    raise SystemExit("ERROR: model alignment requires Python 3.11+ with tomllib; set CODEX_ROOM_TOML_PYTHON")


# (Role, Paseo provider, overlay kind). Codex seats use TOML overlays and
# runtime config.toml; Claude seats use a JSON overlay and settings.json.
# Supervisor and Peer have one seat per provider so either can take over.
SEATS = (
    ("supervisor", "codex-supervisor", "codex"),
    ("supervisor", "claude-supervisor", "claude"),
    ("lead", "claude-lead", "claude"),
    ("peer", "codex-peer", "codex"),
    ("peer", "claude-peer", "claude"),
)


def identifier(value, context):
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{context}: expected a nonempty string ID")
    return value


def default_entry(entries, context):
    if not isinstance(entries, list):
        raise ValueError(f"{context}: expected an array with exactly one default")
    for index, entry in enumerate(entries):
        if not isinstance(entry, dict):
            raise ValueError(f"{context}[{index}]: expected an object")
        identifier(entry.get("id"), f"{context}[{index}].id")
        if "isDefault" in entry and not isinstance(entry["isDefault"], bool):
            raise ValueError(f"{context}[{index}].isDefault: expected a boolean")
    defaults = [entry for entry in entries if entry.get("isDefault") is True]
    if len(defaults) != 1:
        raise ValueError(f"{context}: expected exactly one default, found {len(defaults)}")
    return defaults[0]


def toml_defaults(path, layer):
    try:
        with path.open("rb") as stream:
            config = tomllib.load(stream)
    except (OSError, ValueError) as error:
        # Do not echo arbitrary config content (which may contain credentials).
        raise ValueError(f"cannot read {layer} TOML {path} ({type(error).__name__})") from error
    return tuple(identifier(config.get(key), f"{layer} {path}: {key}")
                 for key in ("model", "model_reasoning_effort"))


def json_overlay_defaults(path):
    try:
        overlay = json.loads(path.read_text())
    except (OSError, ValueError) as error:
        raise ValueError(f"cannot read overlay JSON {path} ({type(error).__name__})") from error
    if not isinstance(overlay, dict):
        raise ValueError(f"overlay {path}: expected an object")
    return tuple(identifier(overlay.get(key), f"overlay {path}: {key}") for key in ("model", "effort"))


def claude_runtime_model(path):
    try:
        settings = json.loads(path.read_text())
    except (OSError, ValueError) as error:
        raise ValueError(f"cannot read runtime settings {path} ({type(error).__name__})") from error
    if not isinstance(settings, dict):
        raise ValueError(f"runtime settings {path}: expected an object")
    return identifier(settings.get("model"), f"runtime {path}: model")


def compare(expected, actual, layer):
    mismatches = []
    for key, want, got in zip(("model", "model_reasoning_effort"), expected, actual):
        if want != got:
            mismatches.append(f"{layer} {key}={got!r}; overlay {key}={want!r}")
    if mismatches:
        raise ValueError("; ".join(mismatches))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("providers", type=Path)
    parser.add_argument("overlays", type=Path)
    parser.add_argument("--runtime-root", type=Path)
    parser.add_argument("--claude-runtime-root", type=Path)
    args = parser.parse_args()
    try:
        config = json.loads(args.providers.read_text())
        providers = config["agents"]["providers"]
        if not isinstance(providers, dict):
            raise TypeError("providers must be an object")
    except (OSError, ValueError, KeyError, TypeError) as error:
        print(f"ERROR: cannot read Paseo providers from {args.providers} ({type(error).__name__})", file=sys.stderr)
        return 1

    failures = 0
    for role, provider_id, kind in SEATS:
        try:
            provider = providers.get(provider_id)
            if not isinstance(provider, dict):
                raise ValueError(f"missing or invalid Paseo provider {provider_id}")
            model = default_entry(provider.get("models"), "Paseo models")
            effort = default_entry(model.get("thinkingOptions"), "Paseo default model thinkingOptions")
            if kind == "claude":
                expected = json_overlay_defaults(args.overlays / f"{role}.claude.json")
            else:
                expected = toml_defaults(args.overlays / f"{role}.config.toml", "overlay")
            compare(expected, (model["id"], effort["id"]), "Paseo")
            if kind == "codex" and args.runtime_root is not None:
                actual = toml_defaults(args.runtime_root / role / "config.toml", "runtime")
                compare(expected, actual, "runtime")
            if kind == "claude" and args.claude_runtime_root is not None:
                actual = claude_runtime_model(args.claude_runtime_root / role / "settings.json")
                compare(expected[:1], (actual,), "runtime")
        except ValueError as error:
            print(f"ERROR: {role} model alignment ({provider_id}): {error}", file=sys.stderr)
            failures += 1
    return int(failures > 0)


if __name__ == "__main__":
    sys.exit(main())
