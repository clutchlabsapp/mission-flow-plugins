"""Checks plugins.yaml against each plugin's own repository.

Usage: python check.py [plugins.yaml]
Nothing in a plugin's repository is run: only its manifest is read.
"""
import json
import os
import re
import subprocess
import sys
import tempfile

import yaml

MANIFEST = "mission-flow-plugin.json"
CATEGORIES = {"fundraising", "programs", "events", "communication", "integrations", "other"}
REQUIRED = ["id", "name", "summary", "author", "category", "repo", "version", "commit"]
# Ids MissionFlow keeps for itself or for the plugins that come with it.
RESERVED = {"mf", "mission", "missionflow", "system", "admin", "api", "core", "plugin", "plugins",
            "paypal", "square"}
LIMITS = {"name": 80, "summary": 140, "author": 80}
PATTERNS = {
    "id": r"[a-z][a-z0-9]{1,19}",
    "repo": r"(https://)?[a-z0-9.-]+\.[a-z]+(/[A-Za-z0-9_][A-Za-z0-9._-]*)+",
    "version": r"v?(0|[1-9]\d*)(\.(0|[1-9]\d*)){2}(-[0-9A-Za-z.-]+)?",
    "commit": r"[0-9a-f]{40}",
    "requires": r"v20\d\d\.([1-9]|1[0-2])\.([1-9]|[12]\d|3[01])",
}


def shape(entry):
    """What is wrong with an entry on its own."""
    if not isinstance(entry, dict):
        return ["is not a set of keys and values"]
    problems = [f"has no {key}" for key in REQUIRED if not entry.get(key)]
    problems += [f"has an unknown key, {key}" for key in entry if key not in REQUIRED + ["requires"]]
    for key, value in entry.items():
        if value and not isinstance(value, str):
            problems.append(f"{key} must be text; put it in quotes")
        elif value and key in PATTERNS and not re.fullmatch(PATTERNS[key], value):
            problems.append(f"{key} is not in the right form: {value}")
        elif value and len(value) > LIMITS.get(key, 200):
            problems.append(f"{key} is longer than {LIMITS.get(key, 200)} characters")
    if entry.get("id") in RESERVED:
        problems.append("the id is reserved by MissionFlow")
    if isinstance(entry.get("category"), str) and entry["category"] not in CATEGORIES:
        problems.append(f"category must be one of {', '.join(sorted(CATEGORIES))}")
    return problems


def git(*args):
    env = {**os.environ, "GIT_TERMINAL_PROMPT": "0"}
    return subprocess.run(["git", *args], env=env, capture_output=True, text=True, timeout=120)


def tag(version):
    """A version with its leading v, as MissionFlow compares them."""
    return "v" + version.removeprefix("v")


def against_repository(entry):
    """What differs between an entry and the release it names."""
    url = "https://" + entry["repo"].removeprefix("https://")
    with tempfile.TemporaryDirectory() as folder:
        cloned = git("clone", "--quiet", "--bare", "--depth", "1", "--branch", entry["version"], "--", url, folder)
        if cloned.returncode:
            return [f"the release {entry['version']} can't be read from {url}: {cloned.stderr.strip()}"]
        commit = git("-C", folder, "rev-parse", f"refs/tags/{entry['version']}^{{commit}}")
        if commit.returncode:
            return [f"{entry['version']} is a branch, not a tag"]
        if commit.stdout.strip() != entry["commit"]:
            return [f"{entry['version']} points to {commit.stdout.strip()}, not {entry['commit']}"]
        found = git("-C", folder, "show", f"{entry['commit']}:{MANIFEST}")
    if found.returncode:
        return [f"the repository has no {MANIFEST} at its top level"]
    try:
        manifest = json.loads(found.stdout)
    except ValueError as error:
        return [f"{MANIFEST} can't be read: {error}"]
    problems = [f"{key} is {entry[key]!r}, but the manifest says {manifest.get(key)!r}"
                for key in ("id", "name", "author") if entry[key] != manifest.get(key)]
    if tag(entry["version"]) != tag(manifest.get("version", "")):
        problems.append(f"version is {entry['version']}, but the manifest says {manifest.get('version')}")
    needs = manifest.get("minMissionFlowVersion", "")
    if entry.get("requires", "") != (tag(needs) if needs else ""):
        problems.append(f"requires is {entry.get('requires')}, but the manifest says {needs or 'nothing'}")
    return problems


def check(path):
    with open(path, encoding="utf-8") as file:
        catalog = yaml.safe_load(file)
    if not isinstance(catalog, dict) or catalog.get("format") != 1 or not isinstance(catalog.get("plugins"), list):
        return [f"{path} must have format: 1 and a list of plugins"]
    problems, seen = [], set()
    for number, entry in enumerate(catalog["plugins"], 1):
        name = entry.get("id") if isinstance(entry, dict) else None
        found = shape(entry)
        if name and name in seen:
            found.append("another plugin on the list already uses this id")
        seen.add(name)
        problems += [f"{name or f'entry {number}'}: {p}" for p in found or against_repository(entry)]
    if not problems:
        print(f"{len(catalog['plugins'])} plugins checked, no problems")
    return problems


if __name__ == "__main__":
    issues = check(sys.argv[1] if len(sys.argv) > 1 else "plugins.yaml")
    print("\n".join(issues), file=sys.stderr) if issues else None
    sys.exit(bool(issues))
