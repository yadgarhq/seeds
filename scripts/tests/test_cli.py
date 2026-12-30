import subprocess
import sys

from helpers import SCRIPTS, put


def run(*args):
    return subprocess.run([sys.executable, "-I", str(SCRIPTS / "seeds.py"), *args], capture_output=True, text=True)


def test_check_exits_nonzero_naming_the_file(tmp_path):
    put(tmp_path, "wiki/w.md", "---\nfoo: 1\n---\n")
    r = run("check", "--root", str(tmp_path))
    assert r.returncode != 0
    assert "wiki/w.md" in r.stderr and "title" in r.stderr


def test_check_and_build_succeed_on_empty(tmp_path):
    (tmp_path / "content").mkdir()
    assert run("check", "--root", str(tmp_path)).returncode == 0
    assert run("build", "--root", str(tmp_path), "--out", str(tmp_path / "out")).returncode == 0
    assert (tmp_path / "out" / "manifest.json").is_file()


def test_check_release_fails_on_empty(tmp_path):
    (tmp_path / "content").mkdir()
    assert run("check", "--release", "--root", str(tmp_path)).returncode != 0
