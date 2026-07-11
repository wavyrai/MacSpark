#!/usr/bin/env python3
"""Validate MacSpark's public documentation and agent skills."""

from __future__ import annotations

import json
import re
import subprocess
import sys
from pathlib import Path
from urllib.parse import unquote


ROOT = Path(__file__).resolve().parents[1]
SKIP_PARTS = {
    ".git",
    ".mypy_cache",
    ".pytest_cache",
    ".ruff_cache",
    ".venv",
    "__pycache__",
}
TEXT_SUFFIXES = {
    "",
    ".conf",
    ".hujson",
    ".json",
    ".jsonc",
    ".md",
    ".py",
    ".service",
    ".txt",
    ".yaml",
    ".yml",
}
MARKDOWN_LINK = re.compile(r"(?<!!)\[[^\]]+\]\(([^)]+)\)")
SECRET_PATTERNS = {
    "private key": re.compile(r"-----BEGIN (?:OPENSSH |RSA |EC )?PRIVATE KEY-----"),
    "GitHub token": re.compile(r"\b(?:github_pat_|gh[pousr]_)[A-Za-z0-9_]{20,}\b"),
    "Hugging Face token": re.compile(r"\bhf_[A-Za-z0-9]{20,}\b"),
    "long API token": re.compile(r"\bsk-[A-Za-z0-9_-]{24,}\b"),
}
PRIVATE_REMNANTS = {
    "absolute macOS home": re.compile(
        r"/Users/(?!exampleuser(?:/|$))[A-Za-z0-9._-]+(?:/|$)"
    ),
    "absolute Linux home": re.compile(
        r"/home/(?!exampleuser(?:/|$))[A-Za-z0-9._-]+(?:/|$)"
    ),
    "tailnet hostname": re.compile(r"(?i)\b[a-z0-9-]+\.[a-z0-9-]+\.ts\.net\b"),
}
EMAIL = re.compile(r"\b[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}\b", re.IGNORECASE)
ALLOWED_EMAILS = {"operator@example.com"}


def tracked_files() -> list[Path]:
    try:
        result = subprocess.run(
            [
                "git",
                "ls-files",
                "--cached",
                "--others",
                "--exclude-standard",
                "-z",
            ],
            cwd=ROOT,
            check=True,
            capture_output=True,
        )
        return sorted(
            ROOT / item.decode("utf-8") for item in result.stdout.split(b"\0") if item
        )
    except (FileNotFoundError, subprocess.CalledProcessError, UnicodeDecodeError):
        pass

    files = []
    for path in ROOT.rglob("*"):
        if not path.is_file() or any(part in SKIP_PARTS for part in path.parts):
            continue
        files.append(path)
    return sorted(files)


def read_text(path: Path) -> str:
    data = path.read_bytes()
    if b"\0" in data:
        raise ValueError("binary file is not allowed")
    try:
        return data.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise ValueError("file is not UTF-8") from exc


def check_text(path: Path, text: str, errors: list[str]) -> None:
    relative = path.relative_to(ROOT)
    if path.suffix not in TEXT_SUFFIXES and path.name not in {
        ".editorconfig",
        ".gitattributes",
        ".gitignore",
        "LICENSE",
    }:
        errors.append(f"{relative}: unexpected file type")
    if text and not text.endswith("\n"):
        errors.append(f"{relative}: missing final newline")
    for number, line in enumerate(text.splitlines(), 1):
        if line.rstrip(" \t") != line:
            errors.append(f"{relative}:{number}: trailing whitespace")

    if "TO" + "DO" in text:
        errors.append(f"{relative}: unresolved work marker")
    for label, pattern in {**SECRET_PATTERNS, **PRIVATE_REMNANTS}.items():
        if pattern.search(text):
            errors.append(f"{relative}: possible {label}")
    for email in EMAIL.findall(text):
        if email.lower() not in ALLOWED_EMAILS:
            errors.append(f"{relative}: unexpected email address")


def check_links(path: Path, text: str, errors: list[str]) -> int:
    count = 0
    for match in MARKDOWN_LINK.finditer(text):
        target = match.group(1).strip()
        if target.startswith("<") and target.endswith(">"):
            target = target[1:-1]
        if not target or target.startswith(("http://", "https://", "mailto:", "#")):
            continue
        count += 1
        file_target = unquote(target.split("#", 1)[0])
        if not file_target:
            continue
        resolved = (path.parent / file_target).resolve()
        try:
            resolved.relative_to(ROOT)
        except ValueError:
            errors.append(f"{path.relative_to(ROOT)}: link leaves repository: {target}")
            continue
        if not resolved.exists():
            errors.append(f"{path.relative_to(ROOT)}: missing link target: {target}")
    return count


def frontmatter(path: Path, text: str, errors: list[str]) -> dict[str, str]:
    lines = text.splitlines()
    if len(lines) < 4 or lines[0] != "---":
        errors.append(f"{path.relative_to(ROOT)}: missing YAML frontmatter")
        return {}
    try:
        end = lines.index("---", 1)
    except ValueError:
        errors.append(f"{path.relative_to(ROOT)}: unterminated YAML frontmatter")
        return {}
    values: dict[str, str] = {}
    for line in lines[1:end]:
        if ":" not in line:
            errors.append(f"{path.relative_to(ROOT)}: invalid frontmatter line: {line}")
            continue
        key, value = line.split(":", 1)
        values[key.strip()] = value.strip()
    return values


def check_skills(errors: list[str]) -> int:
    count = 0
    skills_root = ROOT / ".agents" / "skills"
    for skill_dir in sorted(skills_root.iterdir()):
        if not skill_dir.is_dir():
            continue
        count += 1
        skill_file = skill_dir / "SKILL.md"
        metadata_file = skill_dir / "agents" / "openai.yaml"
        if not skill_file.is_file() or not metadata_file.is_file():
            errors.append(f"{skill_dir.relative_to(ROOT)}: incomplete skill structure")
            continue
        values = frontmatter(skill_file, read_text(skill_file), errors)
        if values.get("name") != skill_dir.name:
            errors.append(f"{skill_file.relative_to(ROOT)}: name must match directory")
        if len(values.get("description", "")) < 80:
            errors.append(f"{skill_file.relative_to(ROOT)}: description is too short")
        unknown = set(values) - {"name", "description"}
        if unknown:
            errors.append(
                f"{skill_file.relative_to(ROOT)}: unsupported frontmatter: {sorted(unknown)}"
            )
        if "$" + skill_dir.name not in read_text(metadata_file):
            errors.append(
                f"{metadata_file.relative_to(ROOT)}: default prompt must name the skill"
            )
    return count


def main() -> int:
    errors: list[str] = []
    files = tracked_files()
    markdown_links = 0

    for path in files:
        if path.is_symlink():
            errors.append(f"{path.relative_to(ROOT)}: symbolic links are not allowed")
            continue
        try:
            text = read_text(path)
        except ValueError as exc:
            errors.append(f"{path.relative_to(ROOT)}: {exc}")
            continue
        check_text(path, text, errors)
        if path.suffix == ".md":
            markdown_links += check_links(path, text, errors)

    try:
        json.loads(read_text(ROOT / "examples" / "zed" / "settings.jsonc"))
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        errors.append(f"examples/zed/settings.jsonc: invalid JSON: {exc}")

    skill_count = check_skills(errors)

    if errors:
        for error in errors:
            print(f"ERROR: {error}", file=sys.stderr)
        print(f"Validation failed with {len(errors)} error(s).", file=sys.stderr)
        return 1

    print(
        f"Validated {len(files)} files, {markdown_links} relative Markdown links, "
        f"and {skill_count} skills."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
