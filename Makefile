# Starter corpus for the yadgar seeder (seeds plan SD2).
PYTHON ?= python3

.PHONY: check check-release build test image
check:
	$(PYTHON) scripts/seeds.py check

# The first-tag gate: the corpus must hold the `review-pr` pattern.
check-release:
	$(PYTHON) scripts/seeds.py check --release

build:
	$(PYTHON) scripts/seeds.py build --out out

test:
	$(PYTHON) -m pytest scripts/tests -q
	bash scripts/tests/test_export.sh

image:
	podman build -f Containerfile -t seeds:dev .
