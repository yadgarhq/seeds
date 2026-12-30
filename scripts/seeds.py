#!/usr/bin/env python3
"""Validate and build the yadgar starter corpus (seeds plan SD2).

Layout: content/<module>/<key>.md (dashboards: .json) with YAML front-matter.
`check` validates the tree. `build` validates, then writes out/manifest.json
and a copy of content/ under out/content/.
"""

import argparse
import hashlib
import json
import pathlib
import re
import shutil
import sys

import yaml

MANIFEST_FORMAT = 1
# ADR-1708: one request per module per origin is at most 3.5 MiB.
MAX_REQUEST_BYTES = 3_670_016
KEY_RE = re.compile(r"^[a-z0-9][a-z0-9._/-]{0,95}$")
# module directory -> (file extension, required front-matter fields)
MODULES = {
    "prompts": (".md", ("kind", "name", "purpose")),
    "blocks": (".md", ()),
    "wiki": (".md", ("title",)),
    "memory": (".md", ()),
    "dashboards": (".json", ("name",)),
}
PROMPT_KINDS = ("pattern", "discipline")
# SYSTEM names (ADR-1618, SD-S1): never in the starter corpus.
SYSTEM_NAMES = ("contract", "capture-routing")
# The release gate: the first tag holds at least this PATTERN.
RELEASE_REQUIRED = ("pattern", "review-pr")


class SeedsError(Exception):
    pass


def _front_matter(path, text):
    """Return (mapping, error). A .md file with no `---` block has an empty mapping."""
    if path.suffix == ".json":
        try:
            data = json.loads(text)
        except ValueError as e:
            return None, f"invalid JSON: {e}"
        if not isinstance(data, dict):
            return None, "JSON top level must be an object"
        return data, None
    if not text.startswith("---\n"):
        return {}, None
    end = text.find("\n---\n", 3)
    if end < 0 and text.endswith("\n---"):
        end = len(text) - 4
    if end < 0:
        return None, "front-matter block is not closed"
    try:
        data = yaml.safe_load(text[4 : end + 1])
    except yaml.YAMLError as e:
        return None, f"invalid front-matter: {e}".replace("\n", " ")
    if data is None:
        return {}, None
    if not isinstance(data, dict):
        return None, "front-matter must be a mapping"
    return data, None


def _files(root):
    content = root / "content"
    if not content.is_dir():
        return []
    return sorted(p for p in content.rglob("*") if p.is_file() and not p.name.startswith("."))


def _scan(root):
    """Return (errors, entries). entry = (module, rel_in_module, path, key)."""
    errors, entries, seen = [], [], {}
    for path in _files(root):
        rel = path.relative_to(root).as_posix()
        parts = path.relative_to(root / "content").parts
        module = parts[0]
        if module == "system":
            errors.append(f"{rel}: SYSTEM content is chart files, not starter content (ADR-1618)")
            continue
        if module not in MODULES:
            errors.append(f"{rel}: unknown module directory {module!r}")
            continue
        if len(parts) < 2:
            errors.append(f"{rel}: a corpus file belongs in a module directory")
            continue
        if module == "prompts" and parts[1] == "ask":
            errors.append(f"{rel}: no `ask` definition is seedable (ADR-0705)")
            continue
        ext, required = MODULES[module]
        if path.suffix != ext:
            errors.append(f"{rel}: module {module} takes {ext} files")
            continue
        fm, err = _front_matter(path, path.read_text(encoding="utf-8"))
        if err:
            errors.append(f"{rel}: {err}")
            continue
        bad = False
        for field in required:
            if fm.get(field) in (None, ""):
                errors.append(f"{rel}: missing required field {field!r}")
                bad = True
        if bad:
            continue
        path_key = "/".join(parts[1:])[: -len(ext)]
        if module == "prompts":
            kind, name = fm["kind"], fm["name"]
            if kind not in PROMPT_KINDS:
                errors.append(f"{rel}: kind must be one of {', '.join(PROMPT_KINDS)}")
                continue
            if not isinstance(name, str) or not KEY_RE.fullmatch(name):
                errors.append(f"{rel}: name {name!r} fails {KEY_RE.pattern}")
                continue
            key = f"{kind}/{name}"
            if name in SYSTEM_NAMES:
                errors.append(f"{rel}: {name!r} is a SYSTEM name (SD-S1)")
                continue
        else:
            key = fm.get("key", path_key)
            if not isinstance(key, str) or not KEY_RE.fullmatch(key):
                errors.append(f"{rel}: key {key!r} fails {KEY_RE.pattern}")
                continue
            if key in SYSTEM_NAMES:
                errors.append(f"{rel}: {key!r} is a SYSTEM name (SD-S1)")
                continue
        if not KEY_RE.fullmatch(path_key):
            errors.append(f"{rel}: path key {path_key!r} fails {KEY_RE.pattern}")
            continue
        slot = (module, key)
        if slot in seen:
            errors.append(f"{rel}: builds seed key starter/{key} of module {module}, as {seen[slot]} does")
            continue
        seen[slot] = rel
        entries.append((module, "/".join(parts[1:]), path, key))
    return errors, entries


def check(root, release=False):
    """Return a list of error strings; empty means the corpus is valid."""
    root = pathlib.Path(root)
    errors, entries = _scan(root)
    if release:
        have = {(m, k) for m, _, _, k in entries}
        if ("prompts", "/".join(RELEASE_REQUIRED)) not in have:
            errors.append("content/prompts: the first tag needs the agent-prompt pattern 'review-pr'")
    return errors


def build(root, out, limit=MAX_REQUEST_BYTES):
    root, out = pathlib.Path(root), pathlib.Path(out)
    errors, entries = _scan(root)
    if errors:
        raise SeedsError("\n".join(errors))
    modules, sizes = {}, {}
    for module, rel, path, _ in sorted(entries, key=lambda e: (e[0], e[1])):
        data = path.read_bytes()
        sizes[module] = sizes.get(module, 0) + len(data)
        modules.setdefault(module, {"files": []})["files"].append(
            {"path": rel, "sha256": hashlib.sha256(data).hexdigest()}
        )
    over = [f"{m} ({n} bytes, limit {limit})" for m, n in sorted(sizes.items()) if n >= limit]
    if over:
        raise SeedsError("request size estimate is over the limit for module: " + ", ".join(over))
    if out.exists():
        shutil.rmtree(out)
    for module, rel, path, _ in entries:
        dest = out / "content" / module / rel
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(path, dest)
    out.mkdir(parents=True, exist_ok=True)
    (out / "manifest.json").write_text(
        json.dumps({"format": MANIFEST_FORMAT, "modules": modules}, indent=2, sort_keys=True) + "\n"
    )


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    sub = ap.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("check")
    c.add_argument("--root", default=".")
    c.add_argument("--release", action="store_true", help="also apply the first-tag gate")
    b = sub.add_parser("build")
    b.add_argument("--root", default=".")
    b.add_argument("--out", default="out")
    args = ap.parse_args(argv)
    try:
        if args.cmd == "check":
            errors = check(args.root, release=args.release)
            if errors:
                print("\n".join(errors), file=sys.stderr)
                return 1
        else:
            build(args.root, args.out)
    except SeedsError as e:
        print(e, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
