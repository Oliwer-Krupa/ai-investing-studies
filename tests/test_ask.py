import json
from types import SimpleNamespace

import pytest

from common.ask import Job, build_command, done_ids, extract_json, find_claude, parse_result, run_jobs


def completed(result="{}", is_error=False, code=0, turns=1):
    out = json.dumps({"type": "result", "result": result, "is_error": is_error, "total_cost_usd": 0.01,
                      "duration_ms": 1200, "session_id": "s", "num_turns": turns,
                      "modelUsage": {"claude-haiku-5-5": {"outputTokens": 1},
                                     "claude-opus-5-6": {"outputTokens": 9, "thinkingTokens": 3}}})
    return SimpleNamespace(stdout=out, stderr="", returncode=code)


def test_command_turns_off_tools_settings_and_history():
    command = build_command("claude", Job("a", "claude-opus-5-6", "sys", ["hello"], effort="low"))
    assert command[command.index("--tools") + 1] == ""
    for flag in ("--disable-slash-commands", "--strict-mcp-config", "--no-session-persistence"):
        assert flag in command
    assert command[command.index("--effort") + 1] == "low"
    assert command[command.index("--system-prompt") + 1] == "sys"


def test_a_multi_turn_job_keeps_one_session():
    job = Job("a", "m", "sys", ["one", "two"])
    first = build_command("claude", job, session="u", first=True)
    second = build_command("claude", job, session="u", first=False)
    assert "--no-session-persistence" not in first
    assert first[first.index("--session-id") + 1] == "u"
    assert second[second.index("--resume") + 1] == "u"


def test_parse_result_reads_the_answer_and_cost():
    answer = parse_result(completed('{"x": 1}'))
    assert (answer.text, answer.ok, answer.cost_usd) == ('{"x": 1}', True, 0.01)


def test_parse_result_marks_errors():
    assert not parse_result(completed("limit reached", is_error=True)).ok
    assert not parse_result(SimpleNamespace(stdout="", stderr="boom", returncode=1)).ok


@pytest.mark.parametrize("text", ['{"a": 1}', '```json\n{"a": 1}\n```', 'Here:\n{"a": 1}\nDone {not json}'])
def test_extract_json_finds_the_object(text):
    assert extract_json(text) == {"a": 1}


def test_extract_json_returns_none_without_an_object():
    assert extract_json("no") is None


def test_jobs_are_saved_and_resumed_and_failures_are_not_saved(tmp_path):
    out = tmp_path / "r.jsonl"
    calls = []

    def runner(command, **options):
        calls.append(options["input"])
        return completed("bad", is_error=True) if calls[-1] == "p2" else completed('{"v": 1}')

    jobs = [Job("1", "m", "s", ["p1"], meta={"k": 7}), Job("2", "m", "s", ["p2"])]
    assert run_jobs(jobs, out, workers=1, runner=runner, retries=2, pause=0) == ["2"]
    assert calls == ["p1", "p2", "p2"]
    assert done_ids(out) == {"1"}
    saved = json.loads(out.read_text(encoding="utf-8"))
    assert (saved["id"], saved["meta"], saved["answers"]) == ("1", {"k": 7}, ['{"v": 1}'])
    run_jobs(jobs, out, workers=1, runner=runner, retries=1, pause=0)
    assert calls == ["p1", "p2", "p2", "p2"]


def test_a_check_can_reject_an_answer(tmp_path):
    out = tmp_path / "r.jsonl"
    failed = run_jobs([Job("1", "m", "s", ["p"])], out, workers=1, runner=lambda c, **_: completed("prose"),
                      retries=2, pause=0, check=lambda answers: extract_json(answers[-1]) is not None)
    assert failed == ["1"] and done_ids(out) == set()


def test_an_email_address_never_reaches_the_results(tmp_path):
    out = tmp_path / "r.jsonl"
    run_jobs([Job("1", "m", "s", ["p"])], out, workers=1, pause=0,
             runner=lambda c, **_: completed('{"to": "someone.x@example.com"}'))
    assert "@" not in out.read_text(encoding="utf-8")


def test_the_prompt_goes_through_stdin_so_that_no_shell_can_cut_it(tmp_path):
    seen = {}

    def runner(command, **options):
        seen.update(options, command=command)
        return completed("{}")

    run_jobs([Job("1", "m", "s", ["line one\nline two"])], tmp_path / "r.jsonl", workers=1, pause=0, runner=runner)
    assert seen["input"] == "line one\nline two"
    assert not any("line one" in part for part in seen["command"])


def test_a_system_prompt_must_be_one_line():
    with pytest.raises(ValueError):
        build_command("claude", Job("a", "m", "one\ntwo", ["p"]))


def test_the_windows_batch_launcher_is_replaced_by_the_program_it_starts(tmp_path):
    launcher = tmp_path / "claude.CMD"
    launcher.write_text("")
    program = tmp_path / "node_modules/@anthropic-ai/claude-code/bin/claude.exe"
    program.parent.mkdir(parents=True)
    program.write_text("")
    assert find_claude(str(launcher)) == str(program)
    assert find_claude("/usr/bin/claude") == "/usr/bin/claude"


def test_an_answer_that_took_more_than_one_step_is_rejected():
    # With no tools there is nothing to do in a second step, so a second step means that the isolation failed.
    assert parse_result(completed("{}")).ok
    assert not parse_result(completed("{}", turns=2)).ok


def test_extract_json_reads_numbers_with_thousands_separators():
    assert extract_json('{"1": 34,300, "2": 1,234,567.5, "3": 98}') == {"1": 34300, "2": 1234567.5, "3": 98}
