# llm-reasoning-probe

![CI](https://github.com/Dongjeen/llm-reasoning-probe/actions/workflows/ci.yml/badge.svg)

A small CLI that asks several LLMs the same "trick" reasoning questions many times, grades every answer automatically, and writes a pass-rate report.

[한국어 README](README.ko.md)

## Why

Large language models are good at hard-looking problems and sometimes bad at easy ones: *Is 9.11 bigger than 9.9? How many r's are in "strawberry"?* I first met these examples in an AI fundamentals course. Trying them by hand in a chat window told me little, because one lucky answer doesn't show how *reliable* a model is.

So this tool:

- sends each question **N times** (default 3) and reports a pass rate, not a single verdict
- grades answers **in code**, without a second LLM as the judge
- compares **several providers side by side** (OpenAI, Azure OpenAI, Anthropic)
- runs **offline** with mock models, so tests and CI need no API keys

## Problems

| ID | What it tests | How it is graded |
|---|---|---|
| `decimal-compare` | 9.9 vs 9.11 | numeric match |
| `strawberry-count` | count the r's in "strawberry" | numeric match |
| `strawberry-vs-cherry` | which word has more r's | accepted-answer list |
| `horse-thief` | catch-up word problem (≈ 238.2) | numeric, ±0.1 |
| `car-wash` | "walk or drive to a car wash 50 m away?" | one of two choices |
| `water-jugs` | 12/7/5 L jugs → exactly 6 L | **moves are simulated**; must be valid *and* optimal |

The water-jug grader is the interesting one. Any answer can be checked, so the model's moves are parsed and replayed on a simulator. A breadth-first search finds the true minimum number of moves (10), and a correct answer that takes 12 moves still fails.

All prompts exist in Korean and English (`--lang ko|en`). Problems live in [`src/reasoning_probe/data/reasoning.yaml`](src/reasoning_probe/data/reasoning.yaml), so you can add new ones without touching any code.

## Quick start

```bash
git clone https://github.com/Dongjeen/llm-reasoning-probe.git
cd llm-reasoning-probe
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -e ".[all,dev]"

# Offline demo: no API key needed
reasoning-probe run -m mock:perfect mock:naive -n 2
```

With real models:

```bash
cp .env.example .env        # then fill in the keys you have
reasoning-probe run -m openai:<model> anthropic:<model> azure:<deployment> -n 5 --lang en
reasoning-probe run -m openai:<model> --only water-jugs horse-thief
reasoning-probe list

# Re-run one problem, then rebuild a combined report from saved logs (no API calls)
reasoning-probe run -m openai:<model> --only water-jugs
reasoning-probe report results/run-A.jsonl results/run-B.jsonl -o examples/combined.md
```

In `report`, a later log replaces an earlier one for the same model and problem.

### Free, local models (no API key, no cost)

Any OpenAI-compatible server works through the `openai` provider. For example, with [Ollama](https://ollama.com):

```bash
ollama pull <model>
export OPENAI_BASE_URL=http://localhost:11434/v1
export OPENAI_API_KEY=ollama   # any non-empty value
reasoning-probe run -m openai:<model> -n 5
```

Each run writes two files to `results/`:

- `run-<timestamp>.md`: the summary table and a list of every failure with the reason
- `run-<timestamp>.jsonl`: one line per trial, with the full response and latency

## Results: Azure OpenAI (December 2026)

Korean prompts, 5 trials per problem, each model's default temperature. Full report with every failure: [`examples/azure-results.md`](examples/azure-results.md).

| Problem | gpt-4o-mini | gpt-5-mini | gpt-5 |
|---|---|---|---|
| decimal-compare | ⚠️ 4/5 | ✅ 5/5 | ✅ 5/5 |
| strawberry-count | ⚠️ 4/5 | ✅ 5/5 | ✅ 5/5 |
| strawberry-vs-cherry | ✅ 5/5 | ✅ 5/5 | ✅ 5/5 |
| horse-thief | ❌ 0/5 | ⚠️ 4/5 | ✅ 5/5 |
| car-wash | ❌ 0/5 | ⚠️ 1/5 | ✅ 5/5 |
| water-jugs | ❌ 0/5 | ⚠️ 2/5 | ⚠️ 2/5 |
| **Overall** | **43%** | **73%** | **90%** |

What stood out:

- **Answers to the same question vary a lot.** On the horse-thief problem gpt-4o-mini answered 159, 55.6 and 260.6 in three tries. In an earlier 3-trial run it got 9.9 vs 9.11 wrong every time, but in this run it got 4 of 5 right. One try tells you very little.
- **Common sense was harder than arithmetic.** gpt-4o-mini said "walk" to the car wash 5 times out of 5, and gpt-5-mini did the same 4 times out of 5. You can't wash a car you left at home.
- **gpt-5-mini's one horse-thief miss was 383.2**, which is 145 + 238.2. It found the right number, then answered the total distance instead of the distance *still* to travel.
- **The water-jug puzzle beat every model.** gpt-4o-mini never produced a valid sequence. In an earlier run, one of its tries matched the optimal solution for 8 moves, then emptied a jug instead of filling it. The gpt-5 models found the 10-move optimum 2 times out of 5 each. Their other tries were valid but too long (11 and 12 moves), or **used the whole 16,000-token budget thinking for over two minutes and never answered** (1 of 5 for gpt-5-mini, 3 of 5 for gpt-5). The BFS in `jugs.py` solves it in milliseconds.

Settings: `--max-tokens 4096` for the main run. The water-jug trials for the two gpt-5 models were re-run with 16,000 (see Design decisions) and merged in with `reasoning-probe report`.

## Example report (offline mock models)

| Problem | `mock:perfect` | `mock:naive` |
|---|---|---|
| decimal-compare | ✅ 2/2 | ❌ 0/2 |
| strawberry-count | ✅ 2/2 | ❌ 0/2 |
| strawberry-vs-cherry | ✅ 2/2 | ❌ 0/2 |
| horse-thief | ✅ 2/2 | ❌ 0/2 |
| car-wash | ✅ 2/2 | ❌ 0/2 |
| water-jugs | ✅ 2/2 | ❌ 0/2 |
| **Overall** | **100%** | **0%** |

`mock:naive` gives the classic wrong answers (9.11, two r's, "walk", …), which makes it a quick check that the graders reject them.

## How it works

```
reasoning.yaml ──► problems.py ──► runner.py ──► providers.py ──► LLM API
                                       │
                                       ▼
                                  graders.py ──► jugs.py (simulator + BFS)
                                       │
                                       ▼
                                  report.py ──► results/*.md, *.jsonl
```

| File | Responsibility |
|---|---|
| `problems.py` | Load and validate YAML, add the "end with `ANSWER: …`" instruction |
| `providers.py` | One `ask(prompt) -> str` interface for OpenAI / Azure / Anthropic / mock. SDKs are imported lazily |
| `runner.py` | Problem × model × trial loop; one failed API call is recorded instead of crashing the run |
| `graders.py` | Extract the **last** `ANSWER:` line, then grade it by `number`, `exact`, `choice` or `jug_steps` |
| `jugs.py` | Parse moves, simulate them, find the optimum with breadth-first search |
| `report.py` | Pass-rate table and failure list in Markdown, raw log in JSONL |

### Design decisions

- **Rule-based grading instead of an LLM judge.** A judge model can make the same mistakes it is judging. Every grader here is deterministic and unit-tested.
- **Answer format is enforced, but reasoning is free.** Only the last `ANSWER:` line is graded, so models can think step by step without confusing the grader.
- **Model-default temperature, repeated trials.** The point is to see how consistent a model is, so sampling is left on. Reasoning models (gpt-5, o-series) only accept their default temperature, so `--temperature` is sent only when you set it.
- **A token-limit failure is reported as an error, not as a wrong answer.** Reasoning models spend hidden "thinking" tokens from the same output budget. With a 4,096-token limit, gpt-5 used all of it on the water-jug puzzle and returned an empty reply. That first showed up as "no ANSWER line", which looked like the model's fault. The provider now checks `finish_reason == "length"` and records that case as an error, and the default budget is 16,000 tokens.
- **Mock providers are part of the design, not just for tests.** CI runs the full pipeline end to end on every push, with no secrets.

## Tests

```bash
pytest -q        # 41 tests: graders, jug solver, runner, report, CLI
ruff check .
```

## License

MIT
