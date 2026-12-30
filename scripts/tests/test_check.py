import pathlib

import helpers
from helpers import PROMPT, put, seeds


def errs(tmp_path, release=False):
    return seeds.check(pathlib.Path(tmp_path), release=release)


def test_empty_corpus_is_accepted(tmp_path):
    (tmp_path / "content").mkdir()
    assert errs(tmp_path) == []


def test_valid_corpus_is_accepted(tmp_path):
    put(tmp_path, "prompts/pattern/review-pr.md", PROMPT.format(name="review-pr"))
    put(tmp_path, "wiki/a/b.md", "---\ntitle: T\n---\nx\n")
    put(tmp_path, "memory/m.md", "just text, no front-matter\n")
    put(tmp_path, "dashboards/d.json", '{"name": "D"}')
    assert errs(tmp_path) == []


def test_missing_prompt_field_names_file_and_field(tmp_path):
    for field in ("kind", "name", "purpose"):
        lines = {"kind": "pattern", "name": "x", "purpose": "p"}
        del lines[field]
        fm = "".join(f"{k}: {v}\n" for k, v in lines.items())
        p = put(tmp_path, "prompts/pattern/x.md", f"---\n{fm}---\nb\n")
        out = errs(tmp_path)
        assert any("prompts/pattern/x.md" in e and field in e for e in out), out
        p.unlink()


def test_missing_wiki_title_and_dashboard_name(tmp_path):
    put(tmp_path, "wiki/w.md", "---\nfoo: 1\n---\nb\n")
    put(tmp_path, "dashboards/d.json", "{}")
    out = errs(tmp_path)
    assert any("wiki/w.md" in e and "title" in e for e in out), out
    assert any("dashboards/d.json" in e and "name" in e for e in out), out


def test_two_files_one_key_name_both(tmp_path):
    put(tmp_path, "wiki/x.md", "---\ntitle: A\n---\n")
    put(tmp_path, "wiki/y.md", "---\ntitle: B\nkey: x\n---\n")
    out = errs(tmp_path)
    assert any("wiki/x.md" in e and "wiki/y.md" in e for e in out), out


def test_two_prompts_one_kind_and_name_name_both(tmp_path):
    put(tmp_path, "prompts/pattern/a.md", PROMPT.format(name="same"))
    put(tmp_path, "prompts/pattern/b.md", PROMPT.format(name="same"))
    out = errs(tmp_path)
    assert any("a.md" in e and "b.md" in e for e in out), out


def test_bad_key_is_refused(tmp_path):
    put(tmp_path, "wiki/Bad_Key.md", "---\ntitle: T\n---\n")
    put(tmp_path, "wiki/" + "a" * 97 + ".md", "---\ntitle: T\n---\n")
    out = errs(tmp_path)
    assert any("Bad_Key.md" in e for e in out), out
    assert any("a" * 97 in e for e in out), out


def test_ask_and_system_paths_are_refused(tmp_path):
    put(tmp_path, "prompts/ask/x.md", PROMPT.format(name="x"))
    put(tmp_path, "system/contract.md", "x\n")
    out = errs(tmp_path)
    assert any("content/prompts/ask/x.md" in e for e in out), out
    assert any("content/system/contract.md" in e for e in out), out


def test_unknown_module_and_extension_are_refused(tmp_path):
    put(tmp_path, "nope/x.md", "x\n")
    put(tmp_path, "wiki/x.txt", "x\n")
    out = errs(tmp_path)
    assert any("nope" in e for e in out), out
    assert any("x.txt" in e for e in out), out


def test_bad_front_matter_is_refused(tmp_path):
    put(tmp_path, "wiki/x.md", "---\ntitle: [unclosed\n---\n")
    put(tmp_path, "dashboards/d.json", "{not json")
    out = errs(tmp_path)
    assert any("wiki/x.md" in e for e in out), out
    assert any("dashboards/d.json" in e for e in out), out


def test_release_needs_review_pr_and_refuses_system_names(tmp_path):
    (tmp_path / "content").mkdir()
    assert any("review-pr" in e for e in errs(tmp_path, release=True))
    put(tmp_path, "prompts/pattern/review-pr.md", PROMPT.format(name="review-pr"))
    assert errs(tmp_path, release=True) == []
    for name in ("contract", "capture-routing"):
        put(tmp_path, f"wiki/{name}.md", "---\ntitle: T\n---\n")
        out = errs(tmp_path)
        assert any(f"{name}.md" in e for e in out), out
        (tmp_path / "content" / "wiki" / f"{name}.md").unlink()
