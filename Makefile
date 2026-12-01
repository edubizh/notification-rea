# notification-rea task runner. `make help` lists targets.
.DEFAULT_GOAL := help
SHELL := /bin/bash

.PHONY: help setup hooks check test lint fmt typecheck validate guard status doctor bootstrap

help: ## list targets
	@grep -hE '^[a-z-]+:.*## ' $(MAKEFILE_LIST) | awk -F':.*## ' '{printf "  %-12s %s\n", $$1, $$2}'

setup: hooks ## install Python deps + git hooks
	uv sync

hooks: ## point git at .githooks (identity, attribution and content guards)
	git config core.hooksPath .githooks
	git config user.name "Eli Dubizh"

check: lint typecheck test validate guard ## everything CI runs

test: ## unit tests
	uv run pytest

lint: ## ruff lint + format check
	uv run ruff check .
	uv run ruff format --check .

fmt: ## auto-format
	uv run ruff format .
	uv run ruff check --fix .

typecheck: ## mypy strict
	uv run mypy

validate: ## evidence/findings schema + cross-reference checks
	uv run nrea validate

guard: ## public-repo content guard over all tracked files
	uv run nrea guard --all

status: ## one-screen progress summary
	@uv run --quiet nrea status

doctor: ## which RE tools are installed (no changes made)
	@scripts/doctor.sh

bootstrap: ## install the RE toolchain, project-local (no brew, no sudo, Homebrew's node untouched)
	@scripts/bootstrap.sh
