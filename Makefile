.PHONY: install test unit e2e lint demo record

install:
	uv sync
	uv run playwright install --with-deps chromium

test: unit e2e

unit:
	uv run pytest tests/unit

e2e:
	uv run pytest tests/e2e

lint:
	uv run ruff check .
	uv run ruff format --check .
	uv run mypy

# Offline: replays the scripted model turns, tools run for real against the site.
demo:
	uv run python -m qa_ai_lab demo

# Live model, every turn saved next to the scripts as *.recorded.json. Needs .env.
record:
	set -a; . ./.env; set +a; LLM_MODE=record uv run python -m qa_ai_lab demo
