"""Shared test helpers: load scripts/seeds.py and write corpus trees."""

import importlib.util
import pathlib

SCRIPTS = pathlib.Path(__file__).resolve().parent.parent
REPO = SCRIPTS.parent

_spec = importlib.util.spec_from_file_location("seeds", SCRIPTS / "seeds.py")
seeds = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(seeds)


def put(root, rel, text):
    path = pathlib.Path(root) / "content" / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)
    return path


PROMPT = "---\nkind: pattern\nname: {name}\npurpose: p\n---\nbody\n"
