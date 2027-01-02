"""scripts/extract-ci-workflow-steps.py と、それを使う run-ci-checks.sh の検査。

PR #83 では run-ci-checks.sh が CI の段を手で写した一覧だったため、
validate-plugin-packages.py (PKG-007) をローカルが持たず、push 後の CI で初めて落ちた。
本テストは「workflow の run 段が、書き出されるか理由付きで除外されるかのどちらかになる」
ことと、「run-ci-checks.sh が書き出した段を実行する」ことを固定する。
"""
from __future__ import annotations

import importlib.util
import json
import os
import pathlib
import re
import shlex
import subprocess
import sys
import textwrap

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "scripts" / "extract-ci-workflow-steps.py"
WORKFLOWS = ROOT / ".github" / "workflows"
PKG_VALIDATOR = (
    ROOT / "plugins/harness-creator/skills/assign-plugin-package-evaluator/scripts/"
    "validate-plugin-package.py"
)


def _load(path: pathlib.Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    # dataclass は文字列化された注釈を解決するため sys.modules から自 module を引く。
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


MOD = _load(SCRIPT, "_extract_ci_workflow_steps")


def _write(path: pathlib.Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(textwrap.dedent(text), encoding="utf-8")


@pytest.fixture
def workflows(tmp_path: pathlib.Path) -> pathlib.Path:
    wf = tmp_path / "workflows"
    _write(wf / "pr.yml", """\
        name: pr
        on:
          pull_request:
        defaults:
          run:
            working-directory: plugins/x
        jobs:
          lint:
            runs-on: ubuntu-latest
            steps:
              - uses: actions/checkout@v4
              - name: plain
                run: |
                  python3 -m pip install --quiet -r requirements-dev.txt
                  python3 scripts/lint-a.py
              - name: soft
                run: python3 scripts/lint-b.py
                continue-on-error: true
              - name: explicit blocking
                run: python3 scripts/lint-c.py
                continue-on-error: false
              - name: conditional
                if: ${{ env.TOKEN != '' }}
                run: python3 scripts/remote.py
              - name: secret env
                env:
                  TOKEN: ${{ secrets.TOKEN }}
                run: python3 scripts/remote.py
              - name: pwsh
                shell: pwsh
                run: Write-Host hi
          heavy:
            runs-on: ubuntu-latest
            defaults:
              run:
                working-directory: .
            steps:
              - name: tests
                run: python3 -m pytest tests/
        """)
    _write(wf / "scheduled.yml", """\
        name: scheduled
        on:
          schedule:
            - cron: '0 0 * * 0'
        jobs:
          poll:
            runs-on: ubuntu-latest
            steps:
              - name: poll
                run: python3 scripts/poll.py
        """)
    return wf


def test_writes_blocking_and_soft_steps_and_skips_github_only(workflows):
    steps, skipped = MOD.build_steps(workflows)
    by_label = {s.label: s for s in steps}

    assert set(by_label) == {
        "pr.yml:lint: plain",
        "pr.yml:lint: soft",
        "pr.yml:lint: explicit blocking",
        "pr.yml:heavy: tests",
    }
    # pip install はローカル環境を書き換えないよう除く。
    assert by_label["pr.yml:lint: plain"].body == "python3 scripts/lint-a.py"
    assert by_label["pr.yml:lint: soft"].mode == "soft"
    assert by_label["pr.yml:lint: explicit blocking"].mode == "hard"
    # workflow の defaults を job の defaults が上書きする。
    assert by_label["pr.yml:lint: plain"].working_directory == "plugins/x"
    assert by_label["pr.yml:heavy: tests"].working_directory == "."

    reasons = dict(skipped)
    assert "if 条件" in reasons["pr.yml:lint: conditional"]
    assert "GitHub 式" in reasons["pr.yml:lint: secret env"]
    assert "shell=pwsh" in reasons["pr.yml:lint: pwsh"]
    # schedule だけの workflow は PR の合否に関わらないので段にも除外にも出ない。
    assert not any(label.startswith("scheduled.yml") for label in [*by_label, *reasons])


def test_skip_jobs_is_reported_not_silently_dropped(workflows):
    steps, skipped = MOD.build_steps(workflows, frozenset({"heavy"}))
    assert "pr.yml:heavy: tests" not in {s.label for s in steps}
    assert dict(skipped)["pr.yml:heavy: tests"] == "CI_CHECKS_SKIP_JOBS で利用者が除外した"


def test_hook_retirement_is_exported_once_as_a_blocking_governance_step():
    steps, _ = MOD.build_steps(WORKFLOWS)
    script_name = "scripts/validate-hook-retirement.py"
    [retirement] = [step for step in steps if script_name in step.body]

    assert retirement.label.startswith("governance-check.yml:governance-validation: ")
    assert retirement.mode == "hard"
    assert retirement.body == f'python3 -I {script_name} --base "origin/${{GITHUB_BASE_REF:-main}}"'
    assert script_name not in (ROOT / "scripts" / "run-ci-checks.sh").read_text(encoding="utf-8")


def test_render_step_header_and_cd(workflows):
    steps, _ = MOD.build_steps(workflows)
    text = MOD.render_step(next(s for s in steps if s.label == "pr.yml:lint: plain"))
    assert text.splitlines()[:4] == [
        "# label: pr.yml:lint: plain",
        "# mode: hard",
        "set -eo pipefail",
        "cd plugins/x",
    ]


def test_literal_env_is_merged_and_shell_quoted_when_executed(tmp_path):
    wf = tmp_path / "workflows"
    literal = "it's $HOME $(printf injected) with spaces"
    body = "import json, os; print(json.dumps({k: os.environ[k] for k in ['VALUE', 'LITERAL', 'NUMBER', 'BOOL']}))"
    _write(wf / "pr.yml", json.dumps({
        "on": "pull_request", "env": {"VALUE": "workflow", "LITERAL": literal},
        "jobs": {"lint": {
            "env": {"VALUE": "job", "NUMBER": 42, "BOOL": True},
            "steps": [{"env": {"VALUE": "step"},
                       "run": f"{shlex.quote(sys.executable)} -c {shlex.quote(body)}"}],
        }},
    }))
    steps, skipped = MOD.build_steps(wf)
    assert skipped == []
    env = dict(os.environ, VALUE="local")
    done = subprocess.run(["bash", "-c", MOD.render_step(steps[0])],
                          env=env, capture_output=True, text=True, check=False)
    assert done.returncode == 0, done.stderr
    assert json.loads(done.stdout) == {"VALUE": "step", "LITERAL": literal, "NUMBER": "42", "BOOL": "true"}


@pytest.mark.parametrize("name", ["BAD-NAME", "1VALUE", "VALUE; touch injected", ""])
def test_invalid_env_name_is_an_input_error(tmp_path, name, capsys):
    wf = tmp_path / "workflows"
    _write(wf / "pr.yml", json.dumps({
        "on": "pull_request", "jobs": {"lint": {"steps": [{"env": {name: "value"}, "run": "echo hi"}]}},
    }))
    assert MOD.main(["--out-dir", str(tmp_path / "out"), "--workflows-dir", str(wf)]) == 2
    assert "invalid env name" in capsys.readouterr().err
    assert not (tmp_path / "out").exists()


@pytest.mark.parametrize("scope", ["workflow", "job", "step"])
def test_effective_working_directory_expression_is_skipped(tmp_path, scope):
    wf = tmp_path / "workflows"
    step = {"run": "echo hi"}
    job = {"steps": [step]}
    data = {"on": "pull_request", "jobs": {"lint": job}}
    target = {"workflow": data, "job": job, "step": step}[scope]
    if scope == "step":
        target["working-directory"] = "${{ github.workspace }}"
    else:
        target["defaults"] = {"run": {"working-directory": "${{ github.workspace }}"}}
    _write(wf / "pr.yml", json.dumps(data))
    steps, skipped = MOD.build_steps(wf)
    assert steps == []
    assert len(skipped) == 1 and "working-directory" in skipped[0][1] and "GitHub" in skipped[0][1]
    step["working-directory"] = "."
    _write(wf / "pr.yml", json.dumps(data))
    steps, skipped = MOD.build_steps(wf)
    assert skipped == [] and steps[0].working_directory == "."


def test_main_writes_files_and_skipped_tsv(workflows, tmp_path, capsys):
    out = tmp_path / "out"
    assert MOD.main(["--out-dir", str(out), "--workflows-dir", str(workflows)]) == 0
    assert sorted(p.name for p in out.glob("*.sh")) == ["001.sh", "002.sh", "003.sh", "004.sh"]
    assert len((out / "skipped.tsv").read_text(encoding="utf-8").splitlines()) == 3
    assert "4 steps, 3 skipped" in capsys.readouterr().out


def test_main_refuses_out_dir_with_existing_steps(workflows, tmp_path):
    out = tmp_path / "out"
    out.mkdir()
    (out / "001.sh").write_text("echo stale\n", encoding="utf-8")
    assert MOD.main(["--out-dir", str(out), "--workflows-dir", str(workflows)]) == 2


def test_main_fails_closed_when_no_pr_workflow(tmp_path):
    wf = tmp_path / "workflows"
    _write(wf / "scheduled.yml", """\
        on:
          schedule:
            - cron: '0 0 * * 0'
        jobs:
          poll:
            steps:
              - run: echo hi
        """)
    assert MOD.main(["--out-dir", str(tmp_path / "out"), "--workflows-dir", str(wf)]) == 1


@pytest.mark.parametrize("text", [
    "on: pull_request\njobs: {lint: {steps: [{run: echo hi}]\n",  # 閉じ括弧の欠落
    "on: pull_request\njobs:\n  lint:\n    steps:\n      - run: 'unterminated\n",
    "- on: pull_request\n- jobs: {}\n",  # root が list
    "just a string\n",  # root が scalar
])
def test_unreadable_or_non_mapping_workflow_is_an_input_error(tmp_path, text, capsys):
    """YAML の構文エラーや root の型違いは traceback (rc 1) ではなく入力エラー rc 2 で止める。"""
    wf = tmp_path / "workflows"
    _write(wf / "pr.yml", text)
    assert MOD.main(["--out-dir", str(tmp_path / "out"), "--workflows-dir", str(wf)]) == 2
    err = capsys.readouterr().err
    assert "invalid workflow input" in err and "pr.yml" in err
    assert not (tmp_path / "out").exists()


@pytest.mark.parametrize("jobs", [
    ["lint"],  # jobs が list
    {"lint": "echo hi"},  # job が scalar
    {"lint": {"steps": {"run": "echo hi"}}},  # steps が mapping
    {"lint": {"steps": ["echo hi"]}},  # 段が scalar
    {"lint": {"defaults": ["run"], "steps": [{"run": "echo hi"}]}},  # defaults が list
])
def test_wrongly_typed_jobs_or_steps_are_an_input_error(tmp_path, jobs, capsys):
    wf = tmp_path / "workflows"
    _write(wf / "pr.yml", json.dumps({"on": "pull_request", "jobs": jobs}))
    assert MOD.main(["--out-dir", str(tmp_path / "out"), "--workflows-dir", str(wf)]) == 2
    assert "invalid workflow input" in capsys.readouterr().err


def test_reusable_workflow_job_is_recorded_in_skipped(tmp_path):
    """job 単位の uses: は段を持たないが、黙って消さず理由付きで skipped に残す。"""
    wf = tmp_path / "workflows"
    _write(wf / "pr.yml", json.dumps({
        "on": "pull_request",
        "jobs": {
            "shared": {"uses": "./.github/workflows/shared.yml"},
            "lint": {"steps": [{"run": "echo hi"}]},
        },
    }))
    steps, skipped = MOD.build_steps(wf)
    assert [s.label for s in steps] == ["pr.yml:lint: step 1"]
    assert len(skipped) == 1
    label, reason = skipped[0]
    assert label.startswith("pr.yml:shared:")
    assert "./.github/workflows/shared.yml" in reason and "GitHub" in reason


def test_every_pip_install_form_and_its_continuation_lines_are_stripped():
    body = "\n".join([
        "python3 -m pip install --quiet \\",
        "    -r requirements-dev.txt \\",
        "    pytest",
        "pip install foo",
        "  pip3 install bar",
        "python -m pip install baz",
        "python3.11 -m pip install qux",
        "pytest -q",
        "echo 'pip install is only text here'",
        "pipx run thing",
    ])
    assert MOD._strip_local_only(body) == "\n".join([
        "pytest -q",
        "echo 'pip install is only text here'",
        "pipx run thing",
    ])


def test_yaml_1_1_only_booleans_stay_strings_like_on_github(tmp_path):
    """GitHub は YAML 1.2 で読むので yes / on は文字列。1.1 の真偽値に化けて "true" にしない。"""
    wf = tmp_path / "workflows"
    _write(wf / "pr.yml", """\
        on:
          pull_request:
        env:
          FLAG: yes
          MODE: on
          OFF_VALUE: off
          REAL: true
        jobs:
          lint:
            steps:
              - run: echo hi
        """)
    steps, skipped = MOD.build_steps(wf)
    assert skipped == []
    assert steps[0].env == {"FLAG": "yes", "MODE": "on", "OFF_VALUE": "off", "REAL": "true"}


def test_real_workflows_every_run_step_is_written_or_skipped_with_reason():
    """workflow に段を足せば、ローカルの一括検査にも自動で入る (手写しの一覧を持たない)。"""
    steps, skipped = MOD.build_steps(WORKFLOWS)
    total = 0
    for _, data in MOD.iter_pr_workflows(WORKFLOWS):
        for job in data["jobs"].values():
            if "uses" in job:  # reusable workflow の job は job ごと 1 件 skipped に入る
                total += 1
                continue
            total += sum(1 for step in job.get("steps") or [] if "run" in step)
    assert len(steps) + len(skipped) == total
    # 除外は GitHub 上でしか評価できない段だけ。
    for label, reason in skipped:
        assert "GitHub" in reason, (label, reason)


def test_real_workflows_include_plugin_package_check_as_blocking():
    """PR #83 で CI だけが持っていた PKG-007 の段が、ローカルでも blocking で走る。"""
    steps, _ = MOD.build_steps(WORKFLOWS)
    pkg = [s for s in steps if "python3 scripts/validate-plugin-packages.py" in s.body]
    assert pkg and all(s.mode == "hard" for s in pkg)


def test_real_workflow_steps_run_on_macos_default_bash():
    """run-ci-checks.sh は macOS の bash 3.2 で段を実行するので、bash 4 の構文を使わない。"""
    steps, _ = MOD.build_steps(WORKFLOWS)
    for step in steps:
        code = "\n".join(
            line for line in step.body.splitlines() if not line.lstrip().startswith("#")
        )
        for token in ("mapfile", "readarray", "declare -A"):
            assert token not in code, (step.label, token)


def test_run_ci_checks_executes_extracted_steps():
    text = (ROOT / "scripts" / "run-ci-checks.sh").read_text(encoding="utf-8")
    assert "python3 scripts/extract-ci-workflow-steps.py --out-dir" in text
    assert 'run "$label" run_step "$job_env" "$step"' in text
    assert 'run_soft "$label" run_step "$job_env" "$step"' in text
    # 除外した段はサマリに出す (黙って捨てない)。
    assert 'skipped.tsv' in text and "Skipped CI steps" in text


def _run_step_function() -> str:
    text = (ROOT / "scripts" / "run-ci-checks.sh").read_text(encoding="utf-8")
    match = re.search(r"^run_step\(\) \{\n.*?^\}\n", text, re.MULTILINE | re.DOTALL)
    assert match, "run-ci-checks.sh に run_step() が無い"
    return match.group(0)


def test_run_step_passes_github_env_to_later_steps_of_the_same_job(tmp_path):
    """GITHUB_ENV に書いた KEY=VALUE が、同じ job の後ろの段に効く (PR #85)。

    手元に GITHUB_ENV が無いと、PYTHONPYCACHEPREFIX を $RUNNER_TEMP へ向ける段が落ち、
    後ろの段は __pycache__ をツリーへ書いて偽の失敗を出していた。
    """
    env_file = tmp_path / "job.env"
    env_file.write_text("", encoding="utf-8")
    writer = tmp_path / "001.sh"
    writer.write_text(
        'set -eo pipefail\necho "PYTHONPYCACHEPREFIX=$RUNNER_TEMP/pycache" >> "$GITHUB_ENV"\n'
        'echo "1BAD=x" >> "$GITHUB_ENV"\necho "no-equal-sign" >> "$GITHUB_ENV"\n',
        encoding="utf-8",
    )
    reader = tmp_path / "002.sh"
    reader.write_text('set -eo pipefail\nprintf "%s" "$PYTHONPYCACHEPREFIX"\n', encoding="utf-8")
    script = (
        _run_step_function()
        + f'export RUNNER_TEMP={tmp_path}/runner-temp\n'
        + f'run_step {env_file} {writer}\n'
        + f'run_step {env_file} {reader}\n'
    )
    proc = subprocess.run(
        ["bash", "-c", script], capture_output=True, text=True, check=False,
        env={"PATH": os.environ["PATH"]},
    )
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout == f"{tmp_path}/runner-temp/pycache"


def test_run_step_does_not_leak_env_into_other_jobs(tmp_path):
    job_a = tmp_path / "a.env"
    job_a.write_text("ONLY_IN_A=1\n", encoding="utf-8")
    job_b = tmp_path / "b.env"
    job_b.write_text("", encoding="utf-8")
    reader = tmp_path / "reader.sh"
    reader.write_text('printf "[%s]" "${ONLY_IN_A:-}"\n', encoding="utf-8")
    script = _run_step_function() + f"run_step {job_a} {reader}\nrun_step {job_b} {reader}\n"
    proc = subprocess.run(
        ["bash", "-c", script], capture_output=True, text=True, check=False,
        env={"PATH": os.environ["PATH"]},
    )
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout == "[1][]"


def test_pkg_007_blocks_shebang_script_without_exec_bit(tmp_path):
    """新規 script が 100644 のまま入ると PKG-007 で止まる (blocking 扱い)。"""
    validator = _load(PKG_VALIDATOR, "_validate_plugin_package")
    wrapper = _load(ROOT / "scripts" / "validate-plugin-packages.py", "_validate_plugin_packages")
    script = tmp_path / "plugin" / "scripts" / "new-tool.py"
    script.parent.mkdir(parents=True)
    script.write_text("#!/usr/bin/env python3\nprint('hi')\n", encoding="utf-8")

    os.chmod(script, 0o644)
    findings = validator.check_pkg_007(tmp_path / "plugin")
    assert [f for f in findings if "+x" in str(f)]
    assert "PKG-007" not in wrapper.ADVISORY_PKG

    os.chmod(script, 0o755)
    assert validator.check_pkg_007(tmp_path / "plugin") == []
