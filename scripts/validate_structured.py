#!/usr/bin/env python3
"""Validate structured examples that require small third-party parsers."""

from __future__ import annotations

import configparser
import sys
from pathlib import Path

import json5
import yaml


ROOT = Path(__file__).resolve().parents[1]
SKIP_PARTS = {".git", ".venv", "__pycache__"}


def error(errors: list[str], path: Path, message: str) -> None:
    errors.append(f"{path.relative_to(ROOT)}: {message}")


def load_yaml(path: Path, errors: list[str]) -> object:
    try:
        return yaml.safe_load(path.read_text(encoding="utf-8"))
    except (OSError, yaml.YAMLError) as exc:
        error(errors, path, f"invalid YAML: {exc}")
        return None


def check_yaml(errors: list[str]) -> None:
    yaml_paths = [
        path
        for pattern in ("*.yaml", "*.yml")
        for path in ROOT.rglob(pattern)
        if not any(part in SKIP_PARTS for part in path.parts)
    ]
    for path in yaml_paths:
        load_yaml(path, errors)

    lite_path = ROOT / "examples" / "litellm" / "config.yaml"
    lite = load_yaml(lite_path, errors)
    if not isinstance(lite, dict):
        error(errors, lite_path, "configuration must be a mapping")
    else:
        models = lite.get("model_list")
        if not isinstance(models, list) or not models:
            error(errors, lite_path, "model_list must be a non-empty list")
        general = lite.get("general_settings")
        if not isinstance(general, dict) or general.get("master_key") != (
            "os.environ/LITELLM_MASTER_KEY"
        ):
            error(errors, lite_path, "master key must come from the environment")
        if isinstance(models, list):
            for model in models:
                params = (
                    model.get("litellm_params", {}) if isinstance(model, dict) else {}
                )
                if params.get("api_key") != "os.environ/LOCAL_RUNTIME_API_KEY":
                    error(
                        errors,
                        lite_path,
                        "local backend key must come from LOCAL_RUNTIME_API_KEY",
                    )

    for metadata_path in sorted(ROOT.glob(".agents/skills/*/agents/openai.yaml")):
        metadata = load_yaml(metadata_path, errors)
        interface = metadata.get("interface") if isinstance(metadata, dict) else None
        skill_name = metadata_path.parents[1].name
        if not isinstance(interface, dict):
            error(errors, metadata_path, "missing interface mapping")
            continue
        required = {"display_name", "short_description", "default_prompt"}
        if set(interface) != required:
            error(errors, metadata_path, f"interface keys must be {sorted(required)}")
        if not all(isinstance(interface.get(key), str) for key in required):
            error(errors, metadata_path, "interface values must be strings")
        if "$" + skill_name not in str(interface.get("default_prompt", "")):
            error(errors, metadata_path, "default prompt must name the skill")


def check_skill_frontmatter(errors: list[str]) -> None:
    for skill_path in sorted(ROOT.glob(".agents/skills/*/SKILL.md")):
        text = skill_path.read_text(encoding="utf-8")
        parts = text.split("---", 2)
        if len(parts) != 3 or parts[0] != "":
            error(errors, skill_path, "missing or unterminated YAML frontmatter")
            continue
        try:
            frontmatter = yaml.safe_load(parts[1])
        except yaml.YAMLError as exc:
            error(errors, skill_path, f"invalid YAML frontmatter: {exc}")
            continue
        if not isinstance(frontmatter, dict):
            error(errors, skill_path, "frontmatter must be a mapping")
            continue
        if set(frontmatter) != {"name", "description"}:
            error(errors, skill_path, "frontmatter must contain name and description")
        if frontmatter.get("name") != skill_path.parent.name:
            error(errors, skill_path, "name must match the skill directory")
        if not isinstance(frontmatter.get("description"), str):
            error(errors, skill_path, "description must be a string")


def check_hujson(errors: list[str]) -> None:
    path = ROOT / "examples" / "tailscale" / "grants.hujson"
    try:
        policy = json5.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        error(errors, path, f"invalid HuJSON: {exc}")
        return
    if not isinstance(policy, dict):
        error(errors, path, "policy must be an object")
        return
    if "ssh" in policy:
        error(errors, path, "example must not silently enable Tailscale SSH")
    grants = policy.get("grants")
    if not isinstance(grants, list) or not grants:
        error(errors, path, "grants must be a non-empty list")
        return
    for grant in grants:
        ports = grant.get("ip", []) if isinstance(grant, dict) else []
        if not isinstance(ports, list) or not ports:
            error(errors, path, "each grant must contain explicit IP capabilities")
            continue
        if "*" in ports or any(not str(port).startswith("tcp:") for port in ports):
            error(errors, path, "example grants must use explicit TCP ports")


def check_systemd(errors: list[str]) -> None:
    path = ROOT / "examples" / "systemd" / "vllm.service"
    parser = configparser.ConfigParser(interpolation=None, strict=True)
    parser.optionxform = str
    try:
        parser.read_string(path.read_text(encoding="utf-8"))
    except (OSError, configparser.Error) as exc:
        error(errors, path, f"invalid unit syntax: {exc}")
        return

    required_sections = {"Unit", "Service", "Install"}
    if set(parser.sections()) != required_sections:
        error(errors, path, f"sections must be {sorted(required_sections)}")
        return
    service = parser["Service"]
    expected = {
        "Type": "simple",
        "UMask": "0077",
        "Restart": "on-failure",
    }
    for key, value in expected.items():
        if service.get(key) != value:
            error(errors, path, f"{key} must be {value}")
    env_file = service.get("EnvironmentFile", "")
    if not env_file or env_file.startswith("-"):
        error(errors, path, "EnvironmentFile must be required")
    if not service.get("ExecStart", "").startswith("%h/"):
        error(errors, path, "ExecStart must use an explicit user-owned path")
    if "User" in service:
        error(errors, path, "a user unit must not change runtime user")


def main() -> int:
    errors: list[str] = []
    check_yaml(errors)
    check_skill_frontmatter(errors)
    check_hujson(errors)
    check_systemd(errors)
    if errors:
        for message in errors:
            print(f"ERROR: {message}", file=sys.stderr)
        print(
            f"Structured validation failed with {len(errors)} error(s).",
            file=sys.stderr,
        )
        return 1
    print(
        "Validated YAML, skill frontmatter, HuJSON, agent metadata, and systemd examples."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
