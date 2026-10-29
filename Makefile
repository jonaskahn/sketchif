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
test.unit: ## the Python tests
	$(PYTHON) -m unittest discover -s workshop/tests -t workshop
test.viewer: ## the page's own code (needs Node)
	node --test workshop/tests/*.test.js
test.wide: ## 200 made-up systems, each with a random look, which takes minutes
	cd workshop && SYSTEMS=0:200 $(PYTHON) -m unittest tests.test_drawing tests.test_looks

examples: ## draw the examples and the README pictures again
	$(SKETCHIF) make examples/shop.json
	$(SKETCHIF) make examples/new-teammate.json
	$(SKETCHIF) make examples/search.json
	$(SKETCHIF) export examples/shop.html svg -o docs/diagrams/shop.svg
	$(SKETCHIF) export examples/search.html svg -o docs/diagrams/search.svg
	$(SKETCHIF) looks examples/new-teammate.json -o docs/diagrams/looks.svg
	$(SKETCHIF) export examples/shop.html svg --view steps -o docs/diagrams/shop-steps.svg

package: package.zip package.verify ## one ZIP for apps that take a skill as an upload
package.zip: ## write dist/sketchif.zip
	$(PYTHON) workshop/tools/package.py --out dist
package.verify: ## unpack it in an empty place and draw with it
	$(PYTHON) workshop/tools/verify_package.py dist/sketchif.zip

clean: ## remove what the commands made
	rm -rf dist .ruff_cache
	find . -name __pycache__ -prune -exec rm -rf {} +

.PHONY: help lint lint.format lint.ruff lint.validate format test test.unit test.viewer \
	test.wide examples package package.zip package.verify clean
