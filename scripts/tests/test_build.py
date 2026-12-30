import hashlib
import json

import pytest
from helpers import PROMPT, put, seeds


def test_manifest_lists_files_and_sha256(tmp_path):
    p = put(tmp_path, "prompts/pattern/review-pr.md", PROMPT.format(name="review-pr"))
    put(tmp_path, "wiki/a.md", "---\ntitle: T\n---\n")
    out = tmp_path / "out"
    seeds.build(tmp_path, out)
    m = json.loads((out / "manifest.json").read_text())
    assert m["format"] == 1
    entry = m["modules"]["prompts"]["files"][0]
    assert entry == {
        "path": "pattern/review-pr.md",
        "sha256": hashlib.sha256(p.read_bytes()).hexdigest(),
    }
    assert [f["path"] for f in m["modules"]["wiki"]["files"]] == ["a.md"]
    assert (out / "content" / "prompts" / "pattern" / "review-pr.md").read_bytes() == p.read_bytes()


def test_empty_corpus_builds_empty_manifest(tmp_path):
    (tmp_path / "content").mkdir()
    seeds.build(tmp_path, tmp_path / "out")
    m = json.loads((tmp_path / "out" / "manifest.json").read_text())
    assert m == {"format": 1, "modules": {}}


def test_build_is_deterministic(tmp_path):
    for n in "cab":
        put(tmp_path, f"wiki/{n}.md", "---\ntitle: T\n---\n")
    seeds.build(tmp_path, tmp_path / "o1")
    seeds.build(tmp_path, tmp_path / "o2")
    assert (tmp_path / "o1" / "manifest.json").read_bytes() == (tmp_path / "o2" / "manifest.json").read_bytes()


def test_oversize_module_fails_naming_module(tmp_path):
    put(tmp_path, "wiki/big.md", "---\ntitle: T\n---\n" + "x" * 200)
    put(tmp_path, "memory/small.md", "x")
    with pytest.raises(seeds.SeedsError) as e:
        seeds.build(tmp_path, tmp_path / "out", limit=100)
    assert "wiki" in str(e.value) and "memory" not in str(e.value)


def test_limit_is_3_5_mib():
    assert seeds.MAX_REQUEST_BYTES == 3_670_016


def test_build_refuses_an_invalid_corpus(tmp_path):
    put(tmp_path, "wiki/x.md", "---\nfoo: 1\n---\n")
    with pytest.raises(seeds.SeedsError):
        seeds.build(tmp_path, tmp_path / "out")
