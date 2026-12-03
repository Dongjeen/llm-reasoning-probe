import json

import pytest

from reasoning_probe.cli import DEFAULT_PROBLEMS, main
from reasoning_probe.problems import load_problems
from reasoning_probe.providers import ProviderError, make_provider
from reasoning_probe.report import pass_rates, to_markdown
from reasoning_probe.runner import run


@pytest.fixture(scope="module")
def problems():
    return load_problems(DEFAULT_PROBLEMS)


def test_every_problem_has_both_languages(problems):
    for p in problems:
        assert set(p.prompts) == {"ko", "en"}, p.id


@pytest.mark.parametrize("lang", ["ko", "en"])
def test_perfect_mock_passes_everything(problems, lang):
    results = run([make_provider("mock:perfect", problems)], problems, lang, trials=2)
    failed = [(r.problem_id, r.reason) for r in results if not r.passed]
    assert not failed


def test_naive_mock_fails_everything(problems):
    results = run([make_provider("mock:naive", problems)], problems, "ko", trials=1)
    assert not any(r.passed for r in results)


def test_provider_exception_is_recorded_not_raised(problems):
    class Broken:
        name = "broken:model"

        def ask(self, prompt):
            raise TimeoutError("took too long")

    results = run([Broken()], problems[:1], "en", trials=1)
    assert results[0].error == "TimeoutError: took too long"
    assert not results[0].passed


def test_report_contains_table_and_failures(problems):
    providers = [make_provider("mock:perfect", problems), make_provider("mock:naive", problems)]
    results = run(providers, problems, "en", trials=1)
    rates = pass_rates(results)
    assert rates["mock:perfect"]["decimal-compare"] == (1, 1)
    md = to_markdown(results)
    assert "| decimal-compare |" in md
    assert "**100%**" in md and "**0%**" in md
    assert "## Failures" in md


@pytest.mark.parametrize("spec", ["nocolon", "mock:", "mystery:model", "mock:clever"])
def test_bad_model_spec(problems, spec):
    with pytest.raises(ProviderError):
        make_provider(spec, problems)


def test_cli_end_to_end(tmp_path, capsys):
    code = main(["run", "-m", "mock:perfect", "mock:naive", "-n", "2", "-o", str(tmp_path), "-q"])
    assert code == 0
    jsonl = next(tmp_path.glob("*.jsonl"))
    rows = [json.loads(line) for line in jsonl.read_text(encoding="utf-8").splitlines()]
    assert len(rows) == 2 * 2 * 6
    assert "mock:perfect" in capsys.readouterr().out


def test_chat_kwargs_omits_temperature_by_default():
    from reasoning_probe.providers import chat_kwargs

    kw = chat_kwargs("gpt-5-mini", "hi", None, 4096)
    assert "temperature" not in kw
    assert "max_tokens" not in kw  # rejected by reasoning models
    assert kw["max_completion_tokens"] == 4096
    assert chat_kwargs("gpt-4o-mini", "hi", 0.2, 100)["temperature"] == 0.2


def _fake_response(content, finish_reason):
    from types import SimpleNamespace

    message = SimpleNamespace(content=content)
    return SimpleNamespace(choices=[SimpleNamespace(message=message, finish_reason=finish_reason)])


def test_empty_reply_at_token_limit_is_an_error():
    from reasoning_probe.providers import TokenLimitError, response_text

    assert response_text(_fake_response("ANSWER: 3", "stop"), 100) == "ANSWER: 3"
    with pytest.raises(TokenLimitError, match="--max-tokens"):
        response_text(_fake_response(None, "length"), 100)


def test_report_merges_reruns(tmp_path, problems):
    from reasoning_probe.report import load_results

    main(["run", "-m", "mock:naive", "-n", "2", "-o", str(tmp_path / "first"), "-q"])
    main(["run", "-m", "mock:perfect", "-n", "1", "-o", str(tmp_path / "second"), "-q", "--only", "water-jugs"])
    first = next((tmp_path / "first").glob("*.jsonl"))
    second = next((tmp_path / "second").glob("*.jsonl"))

    # Pretend the re-run came from the same model so it replaces the old water-jugs trials.
    rerun = second.read_text(encoding="utf-8").replace("mock:perfect", "mock:naive")
    second.write_text(rerun, encoding="utf-8")

    rates = pass_rates(load_results([first, second]))["mock:naive"]
    assert rates["water-jugs"] == (1, 1)
    assert rates["decimal-compare"] == (0, 2)

    out = tmp_path / "merged.md"
    assert main(["report", str(first), str(second), "-o", str(out)]) == 0
    assert "| water-jugs | ✅ 1/1 |" in out.read_text(encoding="utf-8")
