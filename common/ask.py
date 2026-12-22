"""Ask a Claude model a question through Claude Code, with every tool switched off, and save the answers.

Each call is `claude -p` in an empty folder: no tools, no web, no MCP servers, no user settings, no skills. Claude Code still
adds a short note to every request (operating system, today's date, account email); it is the same in every condition.
"""

from __future__ import annotations

import json
import re
import shutil
import subprocess
import tempfile
import threading
import time
import uuid
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

_EMAIL = re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+")


@dataclass
class Job:
    id: str
    model: str
    system: str
    turns: list[str]
    effort: str | None = None
    meta: dict[str, Any] = field(default_factory=dict)


@dataclass
class Answer:
    text: str = ""
    ok: bool = False
    cost_usd: float = 0.0
    duration_ms: int = 0


def find_claude(launcher: str | None) -> str:
    """The program behind npm's Windows launcher: a .cmd file cuts arguments at the first line break."""
    if launcher and launcher.lower().endswith(".cmd"):
        program = Path(launcher).parent / "node_modules/@anthropic-ai/claude-code/bin/claude.exe"
        if program.exists():
            return str(program)
    if not launcher:
        raise RuntimeError("Claude Code is not installed")
    return launcher


def build_command(claude: str, job: Job, session: str | None = None, first: bool = True) -> list[str]:
    """The prompt itself goes through stdin."""
    if "\n" in job.system:
        raise ValueError("the system prompt must be one line")
    command = [claude, "-p", "--model", job.model, "--tools", "", "--disable-slash-commands",
               "--setting-sources", "project,local", "--strict-mcp-config", "--output-format", "json",
               "--system-prompt", job.system]
    if job.effort:
        command += ["--effort", job.effort]
    if session is None:
        command.append("--no-session-persistence")
    else:
        command += ["--session-id" if first else "--resume", session]
    return command


def parse_result(completed: Any) -> Answer:
    start = completed.stdout.find('{"')
    if start < 0:
        return Answer(text=(completed.stderr or completed.stdout)[:500])
    try:
        data = json.loads(completed.stdout[start:])
    except json.JSONDecodeError:
        return Answer(text=completed.stdout[:500])
    return Answer(text=str(data.get("result", "")), ok=not data.get("is_error") and completed.returncode == 0 and data.get("num_turns") == 1,
                  cost_usd=float(data.get("total_cost_usd") or 0), duration_ms=int(data.get("duration_ms") or 0))


def extract_json(text: str) -> Any | None:
    """The first JSON object or array in the text. Models sometimes write 34,300 for 34300; that is accepted too."""
    decoder = json.JSONDecoder()
    plain = re.sub(r"(:\s*-?\d{1,3})((?:,\d{3})+)(?=[\s,.}])", lambda m: m[1] + m[2].replace(",", ""), text)
    for candidate in (text, plain):
        for match in re.finditer(r"[{\[]", candidate):
            try:
                return decoder.raw_decode(candidate[match.start():])[0]
            except json.JSONDecodeError:
                continue
    return None


def done_ids(path: Path) -> set[str]:
    if not path.exists():
        return set()
    return {json.loads(line)["id"] for line in path.read_text(encoding="utf-8").splitlines() if line.strip()}


def _converse(job: Job, claude: str, folder: str, runner: Callable) -> list[Answer]:
    session = str(uuid.uuid4()) if len(job.turns) > 1 else None
    answers = []
    for i, prompt in enumerate(job.turns):
        try:
            completed = runner(build_command(claude, job, session, first=i == 0), cwd=folder, input=prompt,
                               capture_output=True, text=True, encoding="utf-8",
                               errors="replace", timeout=600, check=False)
        except subprocess.TimeoutExpired:
            answers.append(Answer(text="timeout"))
            break
        answers.append(parse_result(completed))
        if not answers[-1].ok:
            break
    return answers


def run_jobs(jobs: list[Job], out: Path, *, workers: int = 3, retries: int = 4, pause: float = 20.0,
             check: Callable[[list[str]], bool] | None = None, runner: Callable = subprocess.run) -> list[str]:
    """Run the jobs that have no saved answer yet; return the ids that failed every attempt."""
    done = done_ids(out)
    todo = [j for j in jobs if j.id not in done]
    claude = find_claude(shutil.which("claude")) if runner is subprocess.run else "claude"
    lock, failed, finished = threading.Lock(), [], [0]
    out.parent.mkdir(parents=True, exist_ok=True)

    def work(job: Job) -> None:
        for attempt in range(retries):
            answers = _converse(job, claude, folder, runner)
            if all(a.ok for a in answers) and len(answers) == len(job.turns) \
                    and (check is None or check([a.text for a in answers])):
                record = {"id": job.id, "model": job.model, "effort": job.effort, "meta": job.meta,
                          "answers": [_EMAIL.sub("<email>", a.text) for a in answers],
                          "cost_usd": round(sum(a.cost_usd for a in answers), 6),
                          "duration_ms": sum(a.duration_ms for a in answers)}
                with lock, out.open("a", encoding="utf-8", newline="\n") as f:
                    f.write(json.dumps(record, ensure_ascii=False) + "\n")
                break
            print(f"{job.id}: attempt {attempt + 1} failed: {_EMAIL.sub('<email>', answers[-1].text)[:160]!r}", flush=True)
            time.sleep(pause * 3 ** attempt if attempt + 1 < retries else 0)
        else:
            failed.append(job.id)
        with lock:
            finished[0] += 1
            if finished[0] % 25 == 0 or finished[0] == len(todo):
                print(f"{finished[0]}/{len(todo)} done, {len(failed)} failed", flush=True)

    with tempfile.TemporaryDirectory(prefix="run-", ignore_cleanup_errors=True) as folder:
        with ThreadPoolExecutor(workers) as pool:
            list(pool.map(work, todo))
    return failed
