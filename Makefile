# sketchif: one place to start every check, build and package.
#
#   make              show this list
#   make test         run a whole group
#   make test.wide    run one command of a group

.DEFAULT_GOAL := help

PYTHON ?= python3
RUFF ?= uvx ruff
CONFIG := --config workshop/pyproject.toml
SKETCHIF := $(PYTHON) skills/sketchif/scripts/sketchif.py
export PYTHONDONTWRITEBYTECODE := 1

help: ## show this list
	@awk -F ':.*## ' '/^[a-z.]+:.*## / { printf "  make %-18s %s\n", $$1, $$2 }' $(MAKEFILE_LIST)

lint: lint.format lint.ruff lint.validate ## every check that runs no drawing
lint.format: ## is the Python code formatted?
	$(RUFF) format --check $(CONFIG) .
lint.ruff: ## common mistakes in the Python code
	$(RUFF) check $(CONFIG) .
lint.validate: ## the skill, its plugin files and its evals
	$(PYTHON) workshop/tools/validate.py

format: ## fix and format the Python code
	$(RUFF) check --fix $(CONFIG) .
	$(RUFF) format $(CONFIG) .

test: test.unit test.viewer ## all the normal tests
test.unit: ## the Python tests, side by side
	$(PYTHON) workshop/tools/side_by_side.py
test.viewer: ## the page's own code (needs Node)
	node --test workshop/tests/*.test.js
test.wide: ## 200 made-up systems, each with a random look, which takes minutes
	cd workshop && SYSTEMS=0:200 $(PYTHON) -m unittest tests.test_drawing tests.test_looks tests.test_flow \
		tests.test_bring tests.test_language
	SYSTEMS=0:200 node --test workshop/tests/doors.test.js workshop/tests/sheet.test.js workshop/tests/acts.test.js workshop/tests/paint.test.js

examples: ## draw the pictures of the guide again
	$(SKETCHIF) looks examples/jitsi.json -o docs/diagrams/looks.svg
	$(SKETCHIF) export examples/flamenco.json svg -o docs/diagrams/ways.svg
	$(SKETCHIF) export examples/kubernetes.json svg -o docs/diagrams/inside.svg
	$(SKETCHIF) export examples/jellyfin.json svg --view steps -o docs/diagrams/steps.svg

package: package.zip package.verify ## a ZIP of each edition, for uploads and releases
package.zip: ## write dist/sketchif.zip and dist/sketchif-full.zip
	$(PYTHON) workshop/tools/package.py --out dist
package.verify: ## unpack each one in an empty place and draw with it
	$(PYTHON) workshop/tools/verify_package.py dist/sketchif.zip dist/sketchif-full.zip

clean: ## remove what the commands made
	rm -rf dist .ruff_cache
	find . -name __pycache__ -prune -exec rm -rf {} +

.PHONY: help lint lint.format lint.ruff lint.validate format test test.unit test.viewer \
	test.wide examples package package.zip package.verify clean
