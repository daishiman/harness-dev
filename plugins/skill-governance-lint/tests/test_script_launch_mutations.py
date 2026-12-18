"""起動検査の規則を AST から列挙し、元のファイルに触れずに変異させる。

case の正規化した CLI 診断を固定する。AST の if の条件と規則の要素に
通過した case を記録するため、未到達と到達したが検出できない変異を区別する。
"""
import ast
import contextlib
import io
import json
import os
import re
import runpy
import signal
import string
import subprocess
import sys
import types
from collections import defaultdict
from pathlib import Path

import pytest

from test_script_frontmatter_launch import CASES, EXTRACTOR, SCRIPT, outcome, prepare_fixture

HERE = Path(__file__).parent
SOURCES = {"extractor": EXTRACTOR, "linter": SCRIPT}
META_CASES = HERE / "script-launch-meta-cases.jsonl"
CONTRACT = HERE / "script-launch-mutation-contract.json"


class MutationTimeout(BaseException):
    """変異で停止条件を失った場合。通常の検査エラーとは区別する。"""


def regex_alternatives(pattern):
    """引用された | と文字クラス内の | を除き、各選択肢の開始位置を返す。"""
    stack = [[0, []]]
    result = []
    in_class = False
    i = 0
    while i < len(pattern):
        char = pattern[i]
        if char == "\\":
            i += 2
            continue
        if char == "[" and not in_class:
            in_class = True
        elif char == "]" and in_class:
            in_class = False
        elif not in_class:
            if char == "(":
                # 群の修飾子や名前は選択肢の本文ではない。
                prefix = re.match(r"\(\?(?:P<[^>]+>|[:=!]|<[=!]|[aiLmsux-]+:)", pattern[i:])
                stack.append([i + (prefix.end() if prefix else 1), []])
            elif char == "|":
                stack[-1][1].append(i + 1)
            elif char == ")":
                start, branches = stack.pop()
                if branches:
                    result.extend([start, *branches])
        i += 1
    start, branches = stack.pop()
    if branches:
        result.extend([start, *branches])
    return sorted(result)


class Instrument(ast.NodeTransformer):
    """条件の反転と規則の項目除去を、実際に評価される位置に挿入する。"""

    def __init__(self, source):
        self.source = source
        self.rules = {}
        self.branches = set()
        self.owner = ""

    def key(self, node, label):
        return f"{self.source}:{node.lineno}:{node.col_offset}:{label}"

    def wrap(self, node, choices, label):
        key = self.key(node, label)
        self.rules[key] = choices
        return ast.copy_location(ast.Call(ast.Name("_rule_probe", ast.Load()),
                                         [ast.Constant(key), node], []), node)

    def visit_If(self, node):
        key = self.key(node, "if")
        self.branches.add(key)
        self.generic_visit(node)
        if (isinstance(node.test, ast.BoolOp) and isinstance(node.test.op, ast.Or)
                and ast.unparse(node.test.values[0]) == "key in entries"):
            # 所見12 の変異は他の形式検査を保ったまま重複判定だけを外す。
            duplicate = node.test.values[0]
            name = self.key(duplicate, "duplicate")
            self.rules[name] = ["omit"]
            node.test.values[0] = ast.copy_location(ast.Call(ast.Name("_rule_probe", ast.Load()),
                                                             [ast.Constant(name), duplicate], []), duplicate)
        if ast.unparse(node.test) == "option == '--' and (not equals)":
            name = self.key(node.test, "option-end")
            self.rules[name] = ["omit"]
            node.test = ast.copy_location(ast.Call(ast.Name("_rule_probe", ast.Load()),
                                                  [ast.Constant(name), node.test], []), node.test)
        node.test = ast.copy_location(ast.Call(ast.Name("_branch_probe", ast.Load()),
                                              [ast.Constant(key), node.test], []), node.test)
        return node

    def visit_Expr(self, node):
        # 所見13 の変異。末尾一致の通常ファイル照合を保ったまま __main__.py の探索を落とす。
        if (isinstance(node.value, ast.Call) and isinstance(node.value.func, ast.Attribute)
                and node.value.func.attr == "extend" and any(isinstance(child, ast.Constant)
                    and child.value == "__main__.py" for child in ast.walk(node.value))):
            key = self.key(node, "main-suffix")
            self.rules[key] = ["omit"]
            test = ast.Call(ast.Name("_rule_probe", ast.Load()), [ast.Constant(key), ast.Constant(True)], [])
            return ast.copy_location(ast.If(test, [node], []), node)
        return self.generic_visit(node)

    def visit_Assign(self, node):
        previous = self.owner
        if len(node.targets) == 1 and isinstance(node.targets[0], ast.Name) and node.targets[0].id.isupper():
            self.owner = node.targets[0].id
        self.generic_visit(node)
        self.owner = previous
        return node

    def visit_Set(self, node):
        self.generic_visit(node)
        if node.elts and all(isinstance(item, ast.Constant) for item in node.elts):
            return self.wrap(node, [repr(item.value) for item in node.elts], "set")
        return node

    def visit_Dict(self, node):
        keys = [key.value for key in node.keys if isinstance(key, ast.Constant)]
        self.generic_visit(node)
        # 規則のデータとして宣言された辞書を対象にする。
        # ローカルの引数組み立て、出力用の辞書は実行時の値であり、規則表ではない。
        if self.owner and keys and len(keys) == len(node.keys):
            return self.wrap(node, [repr(key) for key in keys], "dict")
        return node

    def visit_Tuple(self, node):
        # 定数として置いた集合的な選択肢、前置きの選択肢、検査母集団の位置。
        if self.owner and node.elts:
            try:
                values = ast.literal_eval(node)
            except (ValueError, TypeError):
                values = ()
            if values and all(isinstance(item, (str, tuple)) for item in values):
                if self.owner not in {"EXECUTION_BASES", "SURFACES", "LINTER_LOCATION"}:
                    return self.wrap(node, [repr(item) for item in values], "tuple")
        return self.generic_visit(node)

    def visit_Call(self, node):
        if (isinstance(node.func, ast.Name) and node.func.id in {"set", "frozenset"}
                and len(node.args) == 1 and isinstance(node.args[0], ast.Constant)
                and isinstance(node.args[0].value, str)):
            return self.wrap(node, [repr(char) for char in sorted(set(node.args[0].value))], "set")
        if (isinstance(node.func, ast.Name) and node.func.id in {"set", "frozenset"}
                and len(node.args) == 1 and isinstance(node.args[0], ast.Attribute)
                and isinstance(node.args[0].value, ast.Name) and node.args[0].value.id == "string"
                and node.args[0].attr in {"ascii_letters", "digits"}):
            return self.wrap(node, [repr(char) for char in getattr(string, node.args[0].attr)], "set")
        if (isinstance(node.func, ast.Attribute) and isinstance(node.func.value, ast.Name)
                and node.func.value.id == "re" and node.args):
            pattern = node.args[0]
            if node.func.attr in {"search", "match", "fullmatch", "finditer", "sub", "split"}:
                if isinstance(pattern, ast.Constant) and isinstance(pattern.value, str):
                    choices = [str(pos) for pos in regex_alternatives(pattern.value)]
                    if choices:
                        node.args[0] = self.wrap(pattern, choices, "regex-pattern")
                return self.generic_visit(node)
            if node.func.attr != "compile":
                return self.generic_visit(node)
            if isinstance(pattern, ast.Constant) and isinstance(pattern.value, str):
                choices = [str(pos) for pos in regex_alternatives(pattern.value)] or ["all"]
                if self.owner == "NOT_COMMAND_NAME":
                    choices.append("colon")
                if self.owner == "PLACEHOLDER":
                    choices.append("space")
                return self.wrap(node, choices, "regex")
            # f-string の展開後の regex も実行時に同じ規則で調べる。
            return self.wrap(node, ["expanded"], "regex")
        return self.generic_visit(node)


def changed_rule(value, label):
    if isinstance(value, str):
        pos = int(label)
        return value[:pos] + "(?!)" + value[pos:]
    if isinstance(value, re.Pattern):
        pattern = value.pattern
        if label == "all":
            pattern = "(?!)" + pattern
        elif label == "colon":
            pattern = pattern.replace("[:", "[", 1)
        elif label == "space":
            pattern = pattern.replace(r"[^<>\n]", r"[^<>\s]")
        else:
            pos = int(label)
            pattern = pattern[:pos] + "(?!)" + pattern[pos:]
        return re.compile(pattern, value.flags)
    item = ast.literal_eval(label)
    if isinstance(value, dict):
        return {key: val for key, val in value.items() if key != item}
    if isinstance(value, tuple):
        return tuple(element for element in value if element != item)
    return value - {item}


def statement_lines(tree):
    """Python の版で異なる命令列を使わず、実行文の開始行を母集団にする。"""
    return {node.lineno for node in ast.walk(tree)
            if isinstance(node, (ast.stmt, ast.ExceptHandler))
            and not (isinstance(node, ast.Expr) and isinstance(node.value, ast.Constant)
                     and isinstance(node.value.value, str))}


class Experiment:
    def __init__(self):
        self.rules = {}
        self.branches = set()
        self.lines = set()
        self.codes = {}
        self.branch_hits = defaultdict(set)
        self.rule_hits = defaultdict(set)
        self.line_hits = set()
        self.target = None
        self.case = ""
        self.fixture = {}
        self.expanded = {}
        self.loaded = {}
        self.dependencies = {}
        self.git_results = {}
        self.filenames = {str(path): name for name, path in SOURCES.items()}
        for name, path in SOURCES.items():
            tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
            self.lines.update(f"{name}:{line}" for line in statement_lines(tree))
            instrument = Instrument(name)
            tree = instrument.visit(tree)
            code = compile(ast.fix_missing_locations(tree), str(path), "exec")
            self.codes[name] = code
            self.rules.update(instrument.rules)
            self.branches.update(instrument.branches)

    def branch(self, key, value):
        truth = bool(value)
        if self.target is None:
            self.branch_hits[key, truth].add(self.case)
        return not truth if self.target == (key, "invert") else truth

    def rule(self, key, value):
        if self.target is None:
            self.rule_hits[key].add(self.case)
            if self.rules[key] == ["expanded"]:
                self.expanded[key] = [str(pos) for pos in regex_alternatives(value.pattern)] or ["all"]
        if self.target and self.target[0] == key:
            if self.target[1] == "omit":
                return False
            return changed_rule(value, self.target[1])
        return value

    def trace(self, frame, event, arg):
        name = self.filenames.get(frame.f_code.co_filename)
        if name is None:
            return None
        if event == "line":
            self.line_hits.add(f"{name}:{frame.f_lineno}")
        return self.trace

    def load(self, name):
        module = types.ModuleType(f"_script_launch_meta_{name}")
        module.__file__ = str(SOURCES[name])
        module.__dict__.update(_branch_probe=self.branch, _rule_probe=self.rule)
        sys.modules[module.__name__] = module
        try:
            exec(self.codes[name], module.__dict__)
        finally:
            sys.modules.pop(module.__name__, None)
        return module.__dict__

    def run_path(self, path):
        if Path(path) == EXTRACTOR:
            return self.loaded["extractor"]
        if path not in self.dependencies:
            self.dependencies[path] = runpy.run_path(path)
        return self.dependencies[path]

    def reset(self, target=None):
        self.target = target
        self.loaded = {}
        for name in SOURCES:
            self.loaded[name] = self.load(name)
        self.loaded["linter"]["runpy"] = self
        self.loaded["extractor"]["subprocess"] = types.SimpleNamespace(
            run=self.run_git, CalledProcessError=subprocess.CalledProcessError)

    def run_git(self, args, **kwargs):
        if "git_inventory" in self.fixture:
            if "rev-parse" in args:
                return subprocess.CompletedProcess(args, 0, os.fsencode(Path.cwd()) + b"\n", b"")
            paths = self.fixture["git_inventory"]
            return subprocess.CompletedProcess(args, 0, b"\0".join(map(os.fsencode, paths)) + b"\0", b"")
        if self.fixture.get("git_error"):
            return subprocess.CompletedProcess(args, 128, b"", b"fixture: broken checkout\n")
        if self.fixture.get("git_missing"):
            raise FileNotFoundError("git")
        key = tuple(args), kwargs.get("check", False)
        if key not in self.git_results:
            self.git_results[key] = subprocess.run(args, **kwargs)
        return self.git_results[key]

    def run(self, case, repository):
        self.case = case["id"]
        self.fixture = case
        previous = Path.cwd()
        argv = sys.argv
        stdout, stderr = io.StringIO(), io.StringIO()
        try:
            os.chdir(repository)
            sys.argv = [str(SCRIPT), *case.get("argv", ["--repo"])]
            with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
                status = self.invoke(case, repository)
        finally:
            sys.argv = argv
            os.chdir(previous)
        def normalize(output):
            return (output.replace(str(repository), "<fixture>").replace(str(repository.parent), "<fixture-parent>")
                    .replace(str(SCRIPT.parents[3]), "<checkout>"))
        return {"exit": status, "stdout": normalize(stdout.getvalue()), "stderr": normalize(stderr.getvalue())}

    def invoke(self, case, repository):
        lint = self.loaded["linter"]
        check = case.get("check", "cli")
        if check == "cli":
            return lint["main"]()
        if check == "scope":
            try:
                constants = dict(lint)
                for missing in case.get("missing_constants", []):
                    constants.pop(missing, None)
                excluded, hashes = lint["validate_repo_scope"](case["scope"], constants)
            except (ValueError, TypeError, KeyError) as exc:
                print(exc, file=sys.stderr)
                return 2
            print(sorted(excluded), sorted((str(path), digest) for path, digest in hashes.items()))
            return 0
        if check == "scan":
            scan = lint["_prepare_repo"](Path("plugins"))[3]
            print(json.dumps({
                "targets": sorted(map(str, scan.targets)),
                "direct": sorted(map(str, scan.direct)),
                "ignored": sorted(map(str, scan.ignored)),
                "counts": scan.counts(),
                "ledger": sorted((list(key), len(value)) for key, value in lint["unresolved_entries"](scan).items()),
                "references": sorted((str(row.source), row.line, row.result.status, row.result.reason,
                                      row.reference, row.location or ()) for row in scan.candidates),
            }, ensure_ascii=False, sort_keys=True))
            return 0
        if check == "vendor":
            original = lint["_linter_checkout"]
            lint["_linter_checkout"] = lambda: repository
            try:
                sys.argv = [str(SCRIPT), "--vendor-digests", *(["--check"] if case["verify"] else [])]
                return lint["main"]()
            finally:
                lint["_linter_checkout"] = original
        if check == "component":
            try:
                return self.component_case(case, repository)
            except ValueError as exc:
                print(exc, file=sys.stderr)
                return 2
        if check == "entry":
            namespace = {**lint, "__name__": "__main__"}
            try:
                exec(self.codes["linter"], namespace)
            except SystemExit as exc:
                return exc.code
            return 2
        if check == "setup":
            original = lint["_linter_checkout"]
            def checkout():
                if case.get("bad_checkout"):
                    raise ValueError("fixture: 検査器の位置が不正です")
                return repository
            lint["_linter_checkout"] = checkout
            try:
                return lint["main"]()
            finally:
                lint["_linter_checkout"] = original
        raise ValueError(f"試験の種別が不正です: {check}")

    def component_case(self, case, repository):
        """CLI の入力だけでは到達しない補助関数の防御条件を個別に再現する。"""
        lint, extractor = self.loaded["linter"], self.loaded["extractor"]
        plugin = Path("plugins/p")
        source = plugin / "skills/s/SKILL.md"
        validator = lint["_load_retirement_validator"](SCRIPT.parents[3] / lint["RETIREMENT_VALIDATOR_PATH"])
        retired = {Path(path): target for path, target in case.get("retired", {}).items()}
        scan = extractor["LaunchScan"](Path("plugins"), validator, retired.get,
                                       outside=lambda path: lint["_outside_population"](
                                           path, {"tests", "vendor"}, extractor["test_directory"]))
        action = case["action"]
        if action == "bounds":
            print(extractor["View"].original(case["text"]).bounds(*case["bounds"]))
        elif action == "spans":
            print([(start, end, bang, view.text) for start, end, bang, view in
                   extractor["code_spans"](extractor["View"].original(case["text"]))])
        elif action == "local-paths":
            print(extractor["local_paths"](case["word"], plugin, extractor["RuntimeBase"](source, plugin)))
        elif action == "substitution":
            print(extractor["substitution_end"](case["text"], 0, ")"))
        elif action == "module":
            print(scan.module(plugin, None, case["word"]))
        elif action == "counts":
            if case["fault"] == "count":
                scan.discovered[source] = 1
            else:
                scan.discovered[source] = 1
                scan.candidates.append(extractor["Candidate"](source, 1, "syntax"))
            try:
                print(scan.counts())
            except ValueError as exc:
                print(exc, file=sys.stderr)
                return 2
        elif action == "sweep":
            view = extractor["View"].original(case["text"])
            if state := case.get("state"):
                scan.record(source, extractor["Result"](state, "既存の候補"))
            scan.sweep(source, plugin, view, plugin, 0)
            if case.get("repeat"):
                scan.sweep(source, plugin, view, plugin, 0)
            print(scan.counts(), scan.sweep_total, scan.sweep_matched, dict(scan.recovered))
            lint["_report_launches"](scan, scan.counts())
        elif action == "shape-error":
            shape = extractor["Shape"]("python", 0, 1, "tests/sample.py")
            print(scan.shape_result(repository.parent / "outside.md", plugin, plugin, shape, documented=True))
        elif action == "command":
            scan.command(source, plugin, case["command"], case.get("args"), base=plugin)
            print(scan.counts(), sorted(map(str, scan.targets)))
        elif action == "lexical":
            text = case["text"]
            print([(word.text, word.operator, word.start, word.end) for word in extractor["shell_words"](text)])
            print([(word.text, word.operator, word.start, word.end) for word in extractor["lexical_words"](text, prose=False)])
            print([[word.text for word in group] for group in extractor["command_groups"](extractor["shell_words"](text))])
            print([[word.text for word in group] for group in extractor["lexical_groups"](text, prose=True)])
            print(extractor["document_launch_hint"](text), extractor["static_eval"](list(extractor["lexical_words"](text))))
        elif action == "launch-target":
            words = [extractor["Word"](word, index, index + len(word)) for index, word in enumerate(case["args"])]
            print(extractor["launch_target"](case["kind"], words))
        elif action == "owner":
            print(scan.owner(plugin, extractor["DocumentBase"](source, plugin), case["word"]))
        elif action == "path-word":
            base = extractor["RuntimeBase"](source, plugin) if case.get("runtime") else plugin
            print(scan.plugin_script(source, plugin, base, case["word"]))
        elif action == "explanation":
            if rule := case.get("rule"):
                scan.explained[source].append((0, 1, rule))
            print(scan.explanation(source, 0, 1))
        elif action == "word":
            word = extractor["read_word"](case["text"], 0)
            print(word.text, word.end)
        elif action == "expand":
            print(scan.expand(case["word"], case["variables"]))
        elif action == "root-fallback":
            print(extractor["unknown_relative_base"](case["word"], extractor["RuntimeBase"](source, plugin)))
        elif action == "expanded-name":
            print(extractor["NOT_COMMAND_NAME"].search(extractor["EXPANSIONS"].sub("", case["word"])) is not None)
        elif action == "launch":
            base = (extractor["RuntimeBase"] if case.get("runtime") else extractor["DocumentBase"])(source, plugin)
            print(scan.launch(source, plugin, base, case["word"], case["word"], [], True, False, False, False, {}))
        elif action == "generated-shape":
            source = Path("plugins/harness-creator/skills/ref-yaml-spec-fetcher/references/yaml-spec-cache.md")
            scan.generated.add(source)
            scan.shapes[source].add(1)
            scan.record(source, extractor["Result"]("unresolved", "fixture", ref="test.py"))
            scan.settle_candidates()
            print(scan.counts())
        elif action == "cache-raw":
            print(scan.generated_cache(Path("spec-diff-history.md"), bytes.fromhex(case["bytes"])))
        elif action == "line-index":
            print(extractor["LineIndex"](case["text"])(case["position"]))
        elif action == "frontmatter":
            print(lint["extract_frontmatter"](case["text"]))
        elif action == "ledger-key":
            scan.record(source, extractor["Result"]("unresolved", "fixture", ref=case.get("ref", "")),
                        reference=case.get("reference", ""))
            print(lint["ledger_key"](scan, scan.candidates[0]))
        elif action == "segment":
            segment = extractor["Segment"](extractor["View"].original(case["text"]), plugin, case["surface"])
            views = []
            scan.segment(source, plugin, segment, views, parse=case["parse"])
            print(scan.counts(), [(view.text, str(base), prose) for view, base, prose in views])
        elif action == "module-path":
            print(lint["_import_path"](ast.parse(case["expression"], mode="eval").body,
                                       {"__file__": plugin / "scripts/active.py"}))
        elif action == "shell-retired":
            scan.shell(plugin / "scripts/env.sh", plugin)
            print(scan.counts(), sorted(map(str, scan.targets)))
        elif action == "retired-path":
            from datetime import datetime, timezone
            today = validator["retirement_date"](datetime.now(timezone.utc))
            print(lint["_retired_target"](plugin / case["path"], validator, today))
        elif action == "settle":
            result = extractor["Result"]("unresolved", "test", ref="sample.py")
            for origin in ("sweep", "syntax"):
                scan.record(source, result, origin=origin, location=(1, 1, 1, 10))
            scan.settle_candidates()
            print(scan.counts(), [row.origin for row in scan.candidates])
        elif action == "retirement":
            candidates = [Path(path) for path in case["retired"]]
            print(sorted(map(str, lint["_retirement_routes"](Path("plugins"), candidates, scan, retired.get))),
                  sorted(map(str, scan.targets)))
            scan.targets.update(candidates)
            lint["_follow_imports"](scan, Path("plugins"), retired.get, {}, set())
        elif action == "follow-retired":
            scan.targets.update(map(Path, case["retired"]))
            lint["_follow_imports"](scan, Path("plugins"), retired.get, {}, set())
            print(sorted(map(str, scan.targets)))
        elif action == "imports":
            print(sorted(map(str, lint["_local_imports"](plugin / "scripts/active.py", plugin))))
        elif action == "unresolved-lines":
            for name in case["sources"]:
                scan.record(Path(name), extractor["Result"]("unresolved", "例", ref="sample.py"))
            print([text for _, text, _ in lint["_unresolved_lines"](scan)])
        elif action == "report":
            lint["_report_launches"](scan, scan.counts())
        elif action == "validator":
            try:
                lint["_load_retirement_validator"](repository / case["validator"])
            except (TypeError, KeyError) as exc:
                print(type(exc).__name__, exc, file=sys.stderr)
                return 2
        elif action == "checkout":
            original = lint["__file__"]
            lint["__file__"] = str(repository / "elsewhere.py")
            try:
                lint["_linter_checkout"]()
            except ValueError as exc:
                print(exc, file=sys.stderr)
                return 2
            finally:
                lint["__file__"] = original
        else:
            raise ValueError(f"補助関数の試験種別が不正です: {action}")
        return 0

    def mutations(self):
        return {(key, "invert") for key in self.branches} | {
            (key, label) for key, labels in self.rules.items() for label in self.expanded.get(key, labels)
        }


def cases_in(directory):
    cases = [*CASES, *(json.loads(line) for line in META_CASES.read_text().splitlines())]
    assert len({case["id"] for case in cases}) == len(cases), "ケース ID が重複しています"
    repositories = {}
    for index, case in enumerate(cases):
        repository = directory / f"case-{index}"
        repository.mkdir()
        prepare_fixture(repository, case)
        repositories[case["id"]] = case, repository
    return repositories


def baseline(experiment, repositories):
    trace = sys.gettrace()
    sys.settrace(experiment.trace)
    try:
        experiment.case = "<load>"
        experiment.reset()
        outputs = {name: experiment.run(case, repo) for name, (case, repo) in repositories.items()}
    finally:
        sys.settrace(trace)
    for case in CASES:
        actual = outputs[case["id"]]
        assert outcome(actual["exit"], actual["stdout"]) == {
            key: case["expect"][key] for key in ("exit", "violations")}, case["id"]
        assert case.get("reason", "") in actual["stderr"], case["id"]
    return outputs


def timed_run(experiment, mutation, case, repo, *, reset=True):
    def timeout(*_):
        raise MutationTimeout()
    handler = signal.signal(signal.SIGALRM, timeout)
    signal.setitimer(signal.ITIMER_REAL, 1.0)
    previous, argv = Path.cwd(), sys.argv
    try:
        if reset:
            os.chdir(repo)
            sys.argv = [str(SCRIPT), *case.get("argv", ["--repo"])]
            with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                experiment.reset(mutation)
        return experiment.run(case, repo)
    except MutationTimeout:
        return {"timeout": True}
    except (Exception, SystemExit) as exc:
        return {"exception": type(exc).__name__}
    finally:
        os.chdir(previous)
        sys.argv = argv
        signal.setitimer(signal.ITIMER_REAL, 0)
        signal.signal(signal.SIGALRM, handler)


def coverage_gaps(experiment):
    branches = {f"{key}:{value}" for key in experiment.branches for value in (False, True)
                if not experiment.branch_hits[key, value]}
    return {"lines": sorted(experiment.lines - experiment.line_hits), "branches": sorted(branches)}


def test_ast_rules_and_branches(tmp_path):
    experiment = Experiment()
    repositories = cases_in(tmp_path)
    outputs = baseline(experiment, repositories)
    contract = json.loads(CONTRACT.read_text())
    assert outputs.keys() == contract["observations"].keys()
    for case_id, observed in outputs.items():
        assert observed == contract["observations"][case_id], case_id
    gaps = coverage_gaps(experiment)
    # 未到達の上限も固定する。理由を追加するだけでは被覆の退行を許可できない。
    gap_limits = {"lines": 0, "branches": 2}
    for category in gaps:
        assert len(gaps[category]) <= gap_limits[category], (category, gaps[category])
        assert set(gaps[category]) == set(contract["coverage_exceptions"][category])
        assert all(contract["coverage_exceptions"][category].values())
    witnesses = contract["witnesses"]
    exceptions = contract["mutation_exceptions"]
    mutations = {"|".join(mutation): mutation for mutation in experiment.mutations()}
    assert mutations.keys() == witnesses.keys() | exceptions.keys()
    assert not (witnesses.keys() & exceptions.keys())
    assert len(exceptions) <= 7, "等価変異の例外を増やすには根拠の再確認が必要です"
    failures = []
    for name, witness in witnesses.items():
        case_id = witness["case"]
        case, repo = repositories[case_id]
        actual = timed_run(experiment, mutations[name], case, repo)
        if witness["kind"] == "exception":
            detected = actual == {"exception": witness["exception"]}
        else:
            detected = "exception" not in actual and "timeout" not in actual and actual != outputs[case_id]
        if not detected:
            failures.append((name, case_id, actual))
    assert not failures, failures
    assert all(exception["reason"] and exception["kind"] == "equivalent" for exception in exceptions.values())
