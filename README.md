# qa-ai-lab

[![CI](https://github.com/willycedric/qa-ai-lab/actions/workflows/ci.yml/badge.svg)](https://github.com/willycedric/qa-ai-lab/actions/workflows/ci.yml)

> **En bref.** Trois agents IA pour le test, qui pilotent un vrai navigateur Playwright via MCP :
> un planificateur lit une user story et propose un plan de test, un générateur écrit les tests
> pytest-playwright, un « healer » propose un correctif quand un test casse. Rien n'est appliqué
> automatiquement : chaque sortie est une proposition à relire, et un garde-fou refuse tout correctif
> qui touche aux assertions.

Test planning, generation and healing agents that drive a real Playwright browser through the
Model Context Protocol, with a human review gate on everything they produce.

## Run it

```bash
make install   # uv sync + Chromium
make demo      # plan, generate and heal on the bundled story and broken test
make test      # unit tests + an e2e smoke test against the demo site
```

`make demo` needs no API key: it replays scripted model turns (see below) while every tool call
runs for real against the browser and the site.

## How it works

```
story.md ──► planner ──► proposals/plans/*.md ──► generator ──► proposals/generated/test_*.py
                │                                     │              (run with pytest before
                └──── MCP tools: navigate, snapshot, fill, click, list_test_ids ────┘  being proposed)

broken test ──► healer ──► proposals/heal/*.diff ──► review guard ──► patched copy re-run
```

- **`browser_server.py`**: a small MCP server (MCP Python SDK) exposing Playwright as tools. They
  return ARIA snapshots rather than HTML, so the model reasons on roles, names and test ids. A failed
  action returns the error plus the current snapshot instead of raising, which is what lets the
  healer see why a locator broke. Set `MCP_BROWSER_COMMAND` to plug any other MCP browser server in
  its place.
- **`agent.py`**: a plain tool-use loop over the Anthropic Messages API, with a transcript of every
  tool call.
- **`agents.py`**: the three roles, each with its prompt in `prompts/`. They write only to
  `proposals/`, never to `tests/`. The generated test is executed before being proposed; the healer's
  patch is applied to a copy under `proposals/heal/` and re-run, the original file is left untouched.
- **`review.py`**: the guard. A healing diff may only touch the target file and may not change any
  assertion matcher or expected value: a fix that makes a test pass by weakening it is rejected.

Sample outputs from the demo are committed in [`examples/outputs/`](examples/outputs/).

## Model modes

| `LLM_MODE` | Needs | Behaviour |
|---|---|---|
| `scripted` (default) | nothing | replays `scripted/*.json`, deterministic, used in CI |
| `live` | `ANTHROPIC_API_KEY`, `LLM_MODEL` | calls the model |
| `record` | same as live | calls the model and saves each turn to `scripted/*.recorded.json` |

The files in `scripted/` are **hand-written** turns that reproduce what an agent run looks like, so
the pipeline can be shown and tested offline. They are not recordings of a model. To replace them
with real recordings, copy `.env.example` to `.env`, fill it in and run `make record`.

## Layout

```
src/qa_ai_lab/   MCP server and client, LLM modes, agent loop, roles, review guard, CLI
prompts/         system prompts for planner, generator, healer
stories/         user stories (French)
scripted/        offline model turns for the demo
examples/        a deliberately broken test and sample outputs
tests/unit/      guard, agent loop and MCP server tests
tests/e2e/       smoke test against the demo site
```

## Notes

- The target is [saucedemo.com](https://www.saucedemo.com), a public practice site. Its login
  password is published on the site itself; it is read from `DEMO_PASSWORD` with that public value
  as default.
- Python 3.12, uv, ruff, mypy (strict), pytest-playwright.

## License

MIT, see [LICENSE](LICENSE).
