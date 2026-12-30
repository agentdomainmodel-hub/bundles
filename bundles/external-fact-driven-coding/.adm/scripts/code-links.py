#!/usr/bin/env python3
"""Read-only code_links lookup and verification helper for external-fact-driven-coding.

When adapting this bundle to different Entity or field names—or linking multiple
decision Entities—adjust only the constants in the configuration block below.

Subcommands:
  for-file <codebase-id> <rel-path>...
  for-file <codebase-id> --diff <base> [repo-root]
      List active linked records (spec Active) whose code_links match the given
      paths in <codebase-id>. With --diff, checks every path returned by
      `git diff --no-renames --name-only <base>` in <repo-root> (defaults to
      Codebase.path), so renamed files are checked under their old path as well.
  verify <codebase-id> [repo-root]
      Verify active linked records' code_links against <repo-root> (defaults to
      Codebase.path): missing files/globs, missing #symbol/@label anchors,
      orphan @label comments, and missing verified_by test files/symbols.

Encodes model rules:
  - Policy: SyncCodeLinks
  - Spec: TechTopic.Active (status = active)
"""

from __future__ import annotations

import fnmatch
import json
import os
import re
import subprocess
import sys
from pathlib import Path
from typing import Iterable

# Adjust these constants when adopting into a model with renamed or multiple Entities.
LINKED_ENTITIES: tuple[str, ...] = ("TechTopic",)
CODEBASE_ENTITY = "Codebase"
ACTIVE_STATUS_FIELD = "status"
ACTIVE_STATUS_VALUE = "active"
CODE_LINKS_FIELD = "code_links"

SKIP_DIRS = {
    ".git",
    "node_modules",
    "target",
    "dist",
    "build",
    ".next",
    ".turbo",
    ".venv",
    "__pycache__",
    ".pytest_cache",
    ".ruff_cache",
}

LABEL_RE = re.compile(r"(?:^|[\s/#*-])@label\s+([A-Za-z0-9][A-Za-z0-9_-]*)")


def die(message: str, code: int = 1) -> None:
    print(f"error: {message}", file=sys.stderr)
    sys.exit(code)


def run_adm(args: list[str]) -> str:
    try:
        proc = subprocess.run(
            ["adm", *args],
            capture_output=True,
            text=True,
            timeout=20,
            check=False,
        )
    except FileNotFoundError:
        die("adm binary not found on PATH")
    except subprocess.TimeoutExpired:
        die(f"adm {' '.join(args)} timed out")
    if proc.returncode != 0:
        msg = proc.stderr.strip() or proc.stdout.strip() or f"exit {proc.returncode}"
        die(f"adm {' '.join(args)} failed: {msg}")
    return proc.stdout


def normalize_codebase_ref(raw: str) -> str:
    prefix = f"{CODEBASE_ENTITY}/"
    return raw if raw.startswith(prefix) else f"{prefix}{raw}"


def load_active_topics() -> list[dict]:
    topics: list[dict] = []
    for entity in LINKED_ENTITIES:
        out = run_adm(["export", entity])
        for line in out.splitlines():
            line = line.strip()
            if not line:
                continue
            item = json.loads(line)
            if item.get(ACTIVE_STATUS_FIELD) == ACTIVE_STATUS_VALUE:
                item["_entity"] = entity
                topics.append(item)
    return topics


def resolve_codebase_path(codebase_ref: str) -> Path:
    out = run_adm(["read", codebase_ref, "--json"])
    payload = json.loads(out)
    path_str = payload.get("data", {}).get("path")
    if not path_str:
        die(f"{codebase_ref} has no path field")
    return Path(path_str).expanduser()


def expand_braces(pattern: str) -> list[str]:
    match = re.search(r"\{([^{}]+)\}", pattern)
    if not match:
        return [pattern]
    prefix = pattern[: match.start()]
    suffix = pattern[match.end() :]
    results: list[str] = []
    for opt in match.group(1).split(","):
        results.extend(expand_braces(f"{prefix}{opt}{suffix}"))
    return results


def split_location(loc: str) -> tuple[str, str | None]:
    if "#" in loc:
        path_part, anchor = loc.split("#", 1)
        return path_part.strip(), anchor.strip() or None
    return loc.strip(), None


def glob_matches_path(pattern: str, rel_path: str) -> bool:
    rel_norm = rel_path.lstrip("./")
    for expanded in expand_braces(pattern.lstrip("./")):
        if expanded.endswith("/**"):
            base = expanded[:-3].rstrip("/")
            if rel_norm == base or rel_norm.startswith(base + "/"):
                return True
        if "**" in expanded:
            escaped = re.escape(expanded)
            escaped = escaped.replace(r"\*\*/", "(?:.+/)?")
            escaped = escaped.replace(r"\*\*", ".*")
            escaped = escaped.replace(r"\*", "[^/]*")
            if re.match(f"^{escaped}$", rel_norm):
                return True
        elif fnmatch.fnmatchcase(rel_norm, expanded):
            return True
    return False


def iter_repo_files(repo_root: Path) -> list[str]:
    files: list[str] = []
    try:
        os.listdir(repo_root)
    except OSError as exc:
        die(f"cannot access repo root {repo_root}: {exc}")

    for dirpath, dirnames, filenames in os.walk(repo_root):
        dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS]
        rel_dir = Path(dirpath).relative_to(repo_root)
        for name in filenames:
            rel = (rel_dir / name).as_posix() if str(rel_dir) != "." else name
            files.append(rel)
    return files


def match_files_in_repo(pattern: str, repo_files: list[str]) -> list[str]:
    return [f for f in repo_files if glob_matches_path(pattern, f)]


def read_text_safe(path: Path) -> str | None:
    try:
        data = path.read_bytes()
    except OSError:
        return None
    if b"\x00" in data[:4096]:
        return None
    return data.decode("utf-8", errors="replace")


def has_anchor(text: str, anchor: str) -> bool:
    if re.search(rf"@label\s+{re.escape(anchor)}(?![A-Za-z0-9_-])", text):
        return True
    if re.search(rf"(?<![A-Za-z0-9_]){re.escape(anchor)}(?![A-Za-z0-9_])", text):
        return True
    if "." in anchor:
        parts = [p for p in anchor.split(".") if p]
        if parts and all(
            re.search(rf"(?<![A-Za-z0-9_]){re.escape(p)}(?![A-Za-z0-9_])", text)
            for p in parts
        ):
            return True
    return False


def matches_for_path(
    topics: list[dict], codebase_ref: str, rel_path: str
) -> list[tuple[dict, list[str], list[str]]]:
    matches: list[tuple[dict, list[str], list[str]]] = []
    for topic in topics:
        matched_locs: list[str] = []
        verified_by: list[str] = []
        for link in topic.get(CODE_LINKS_FIELD) or []:
            if link.get("codebase") != codebase_ref:
                continue
            link_matched: list[str] = []
            for loc in link.get("locations") or []:
                path_pat, _ = split_location(loc)
                if glob_matches_path(path_pat, rel_path):
                    link_matched.append(loc)
            if link_matched:
                matched_locs.extend(link_matched)
                for v in link.get("verified_by") or []:
                    if v not in verified_by:
                        verified_by.append(v)
        if matched_locs:
            matches.append((topic, matched_locs, verified_by))
    return matches


def diff_paths(codebase_ref: str, base: str, repo_root: str | None) -> list[str]:
    root = Path(repo_root).expanduser() if repo_root else resolve_codebase_path(codebase_ref)
    try:
        out = subprocess.run(
            ["git", "-C", str(root), "diff", "--no-renames", "--name-only", base],
            capture_output=True,
            text=True,
            timeout=60,
            check=False,
        )
    except (OSError, subprocess.TimeoutExpired) as exc:
        die(f"git diff failed in {root}: {exc}")
    if out.returncode != 0:
        die(f"git diff {base} failed in {root}: {out.stderr.strip()}")
    return [line for line in out.stdout.splitlines() if line]


def cmd_for_file(args: list[str]) -> None:
    usage = (
        "usage: for-file <codebase-id> <rel-path>... | "
        "for-file <codebase-id> --diff <base> [repo-root]"
    )
    if len(args) < 2:
        die(usage)
    codebase_ref = normalize_codebase_ref(args[0])
    if args[1] == "--diff":
        if len(args) not in (3, 4):
            die(usage)
        paths = diff_paths(codebase_ref, args[2], args[3] if len(args) == 4 else None)
    else:
        paths = [a[2:] if a.startswith("./") else a for a in args[1:]]

    topics = load_active_topics()
    found = 0
    for rel_path in paths:
        matches = matches_for_path(topics, codebase_ref, rel_path)
        if not matches:
            if len(paths) == 1:
                print(f"No active code links match {codebase_ref} :: {rel_path}")
            continue
        found += 1
        print(f"Active links matching {codebase_ref} :: {rel_path} ({len(matches)}):")
        for topic, locs, tests in matches:
            entity = topic["_entity"]
            print(f"- {entity}/{topic['id']} ({topic.get('title', '')})")
            print(f"  locations: {', '.join(locs)}")
            if tests:
                print(f"  verified_by: {', '.join(tests)}")
    if len(paths) != 1:
        print(f"checked {len(paths)} path(s); {found} with active links")


def collect_repo_labels(
    repo_root: Path, repo_files: Iterable[str]
) -> list[tuple[str, str]]:
    found: list[tuple[str, str]] = []
    for rel in repo_files:
        text = read_text_safe(repo_root / rel)
        if text is None or "@label" not in text:
            continue
        for m in LABEL_RE.finditer(text):
            found.append((rel, m.group(1)))
    return found


def cmd_verify(args: list[str]) -> None:
    if len(args) not in (1, 2):
        die("usage: verify <codebase-id> [repo-root]")
    codebase_ref = normalize_codebase_ref(args[0])
    repo_root = (
        Path(args[1]).expanduser()
        if len(args) == 2
        else resolve_codebase_path(codebase_ref)
    )
    if not repo_root.is_dir():
        die(f"repo root does not exist or is not a directory: {repo_root}")

    repo_files = iter_repo_files(repo_root)
    topics = load_active_topics()

    issues: list[str] = []
    referenced_labels: set[tuple[str, str]] = set()
    checked_links = 0
    checked_tests = 0

    for topic in topics:
        entity = topic["_entity"]
        tid = topic["id"]
        for link in topic.get(CODE_LINKS_FIELD) or []:
            if link.get("codebase") != codebase_ref:
                continue
            for loc in link.get("locations") or []:
                checked_links += 1
                path_pat, anchor = split_location(loc)
                branches = expand_braces(path_pat)
                matched: list[str] = []
                missing_branches: list[str] = []
                for branch in branches:
                    branch_matched = match_files_in_repo(branch, repo_files)
                    if not branch_matched:
                        missing_branches.append(branch)
                    else:
                        matched.extend(branch_matched)
                for missing in missing_branches:
                    label = loc if len(branches) == 1 else f"{loc} (branch: {missing})"
                    issues.append(f"[missing-path] {entity}/{tid}: {label}")
                if not matched:
                    continue
                if anchor is not None:
                    found_in_any = False
                    for rel in matched:
                        text = read_text_safe(repo_root / rel)
                        if text is not None and has_anchor(text, anchor):
                            found_in_any = True
                            referenced_labels.add((rel, anchor))
                    if not found_in_any:
                        issues.append(f"[missing-anchor] {entity}/{tid}: {loc}")

            for v in link.get("verified_by") or []:
                checked_tests += 1
                v_pat, v_anchor = split_location(v)
                branches = expand_braces(v_pat)
                matched = []
                missing_branches = []
                for branch in branches:
                    branch_matched = match_files_in_repo(branch, repo_files)
                    if not branch_matched:
                        missing_branches.append(branch)
                    else:
                        matched.extend(branch_matched)
                for missing in missing_branches:
                    label = v if len(branches) == 1 else f"{v} (branch: {missing})"
                    issues.append(f"[missing-test] {entity}/{tid}: {label}")
                if not matched:
                    continue
                if v_anchor is not None:
                    found_in_any = False
                    for rel in matched:
                        text = read_text_safe(repo_root / rel)
                        if text is not None and has_anchor(text, v_anchor):
                            found_in_any = True
                    if not found_in_any:
                        issues.append(
                            f"[missing-test-anchor] {entity}/{tid}: {v}"
                        )

    for rel, label in collect_repo_labels(repo_root, repo_files):
        if (rel, label) not in referenced_labels:
            issues.append(f"[orphan-label] {rel}: @label {label}")

    if issues:
        print(
            f"FAILED {codebase_ref} ({repo_root}): {len(issues)} issue(s) across "
            f"{checked_links} link(s), {checked_tests} test ref(s)",
            file=sys.stderr,
        )
        for item in issues:
            print(f"  {item}", file=sys.stderr)
        sys.exit(1)

    print(
        f"OK {codebase_ref} ({repo_root}): {checked_links} link(s), "
        f"{checked_tests} test ref(s), 0 orphan @label"
    )


def main() -> None:
    if len(sys.argv) < 2:
        die("usage: code-links.py <for-file|verify> ...")
    cmd, rest = sys.argv[1], sys.argv[2:]
    if cmd == "for-file":
        cmd_for_file(rest)
    elif cmd == "verify":
        cmd_verify(rest)
    else:
        die(f"unknown subcommand: {cmd}")


if __name__ == "__main__":
    main()
