#!/usr/bin/env python3
# /// script
# name: lint-script-frontmatter
# version: 0.3.0
# purpose: 28章§7 規格に従い、指定した範囲またはリポジトリで探索した現役スクリプトの PEP 723 frontmatter 必須キーを検証する
# inputs:
#   - argv: 検査対象のディレクトリか .py ファイル（既定 plugins）。-h/--help は使い方を出して 0。他の - で始まる引数・存在しないパス・.py でないファイルは 2
#   - --repo: 作業ディレクトリの plugins/ 配下の Python を検査する。起動設定と正規の退役フックの転送先が指す Python は、テスト用ディレクトリや通常は除外する名前でも検査する
#   - --repo --emit-unresolved-ledger: 現在の未解決の台帳を stdout に出す（台帳ファイルへの書き込みは行わない）
#   - --vendor-digests [--check]: 台帳が宣言する同梱 Python のバイト列から SHA-256 を表示する。--check で台帳と照合する
#   - --repo の参照元: この検査器と同じ checkout の lint-matrix.json、scripts/validate-hook-retirement.py、scripts/lint-vendored-ssot.py、同梱の extract-script-launch-references.py
#   - --repo の検査入力: 起動設定、実行欄、スクリプト。同梱された第三者の Python は台帳が列挙したファイルの SHA-256 を照合する
# outputs:
#   - stdout: 違反一覧（path: missing_key1, missing_key2 ... / 読めないファイルは path: unreadable (例外名) / vendor/ の下の未登録の Python）
#   - stderr: 検査件数と合否、動的な起動の未解決一覧、または設定・検査器の読み込みエラー
#   - exit: 0=OK / 1=違反あり / 2=引数不正、--repo で検査件数が 0、または検査の準備に失敗
# requires-python: ">=3.10"
# dependencies: ["extract-script-launch-references.py (only --repo)"]
# contexts: [E, C]
# network: false
# write-scope: none
# ///
"""Python ファイルの PEP 723 inline frontmatter を機械検証する。"""
from __future__ import annotations
import ast
import hashlib
import json
import posixpath
import subprocess
import re
import runpy
import sys
from collections import Counter
from datetime import datetime, timezone
from functools import lru_cache
from pathlib import Path
from stat import S_ISREG

REQUIRED_KEYS = ("name", "purpose", "inputs", "outputs", "contexts", "network", "write-scope", "dependencies")
# lint-matrix.json の file_exemptions が参照する定数。
EXEMPT_NAMES = frozenset({"__init__.py"})
EXEMPT_DIRECTORIES = frozenset({"__pycache__"})
REPO_EXCLUDABLE_DIRECTORIES = frozenset({"tests", "vendor"})
LEDGER_PATH = Path("plugins/skill-governance-lint/references/script-launch-unresolved.json")
MATRIX_PATH = Path("plugins/harness-creator/references/lint-matrix.json")
RETIREMENT_VALIDATOR_PATH = Path("scripts/validate-hook-retirement.py")
VENDORED_SSOT_PATH = Path("scripts/lint-vendored-ssot.py")
LINTER_LOCATION = ("plugins", "skill-governance-lint", "scripts")
SCOPE_KEYS = {"description", "exclude_directories", "vendored_third_party", "file_exemptions"}
EXEMPTION_CONSTANTS = {"EXEMPT_NAMES", "EXEMPT_DIRECTORIES"}
REPO_CHECKOUT_HINT = (
    "--repo は作業ディレクトリの plugins/ を検査し、台帳・退役検査器・写しの登録をこの検査器と同じ checkout から読みます。インストール済みのプラグインには含まれないので、"
    "リポジトリの checkout で python3 -I plugins/skill-governance-lint/scripts/lint-script-frontmatter.py --repo を実行してください"
)


class SetupError(Exception):
    """--repo の検査範囲を決められない。exit 2 で理由を出す。"""


def _setup_error(prefix: str, exc: BaseException) -> SetupError:
    # checkout に正本が無いときだけ、検査器の置き場所を案内する。
    hint = f"\n{REPO_CHECKOUT_HINT}" if isinstance(exc, FileNotFoundError) else ""
    return SetupError(f"{prefix}: {type(exc).__name__}: {exc}{hint}")


def extract_frontmatter(text: str) -> dict | None:
    lines = text.splitlines()
    in_block = False
    keys: dict = {}
    last_key = None
    for ln in lines:
        s = ln.strip()
        if s == "# /// script":
            in_block = True
            continue
        if in_block and s == "# ///":
            return keys
        if in_block:
            body = ln[1:].lstrip() if ln.startswith("#") else ""
            if not body:
                continue
            if ":" in body and not body.lstrip().startswith("-"):
                k, _, v = body.partition(":")
                k = k.strip()
                keys[k] = v.strip()
                last_key = k
            elif body.lstrip().startswith("-") and last_key:
                keys[last_key] = keys.get(last_key, "") + " " + body.strip()
    return None


def _iter_scripts(targets: list[Path]):
    """検査する .py を順に返す。ディレクトリは配下を再帰で、ファイルはそのものを。同じファイルは1回だけ。

    tests/<script>.py/ のように .py で終わるディレクトリもあるので、rglob の結果からディレクトリを除く。
    壊れた symlink はディレクトリではないので残り、読めないファイルとして報告される。
    """
    seen: set[Path] = set()
    for t in targets:
        found = [t] if t.is_file() else sorted(t.rglob("*.py"))
        for p in found:
            if (p.name in EXEMPT_NAMES or EXEMPT_DIRECTORIES.intersection(p.parts)
                    or p in seen or p.is_dir()):
                continue
            seen.add(p)
            yield p


def _reason(value: object) -> bool:
    return isinstance(value, str) and bool(value.strip())


def _third_party_path(declared: object) -> Path:
    parts = declared.split("/") if isinstance(declared, str) else []
    if (
        len(parts) < 4 or parts[0] != "plugins" or "vendor" not in parts[2:-1]
        or {"", ".", ".."}.intersection(parts) or "\\" in declared
    ):
        raise ValueError(f"vendored_third_party には plugins/<plugin>/.../vendor/ の下のパスを書いてください: {declared!r}")
    return Path(declared)


def validate_repo_scope(scope: object, constants: dict) -> tuple[set[str], dict[Path, str]]:
    """--repo と台帳の同期検査で使う、script-frontmatter の ci_scope 契約。"""
    if not isinstance(scope, dict):
        raise TypeError("script-frontmatter の ci_scope は object で指定してください")
    missing, unknown = SCOPE_KEYS - scope.keys(), scope.keys() - SCOPE_KEYS
    if missing or unknown:
        raise ValueError(f"ci_scope の不足キー: {sorted(missing)}、未知のキー: {sorted(unknown)}")
    if not _reason(scope["description"]):
        raise ValueError("ci_scope.description が空です")
    exclusions = scope["exclude_directories"]
    allowed = constants.get("REPO_EXCLUDABLE_DIRECTORIES")
    if allowed is None or not isinstance(exclusions, dict) or exclusions.keys() != allowed or not all(
        _reason(reason) for reason in exclusions.values()
    ):
        raise ValueError(
            "exclude_directories は検査器の REPO_EXCLUDABLE_DIRECTORIES と同じ名前と理由が必要です "
            f"(検査器: {sorted(allowed) if allowed is not None else '定義なし'}, 台帳: {exclusions!r})"
        )
    exemptions = scope["file_exemptions"]
    canonical = exemptions.get("canonical") if isinstance(exemptions, dict) else None
    if (
        not isinstance(exemptions, dict) or set(exemptions) != {"canonical", "description"}
        or not _reason(exemptions["description"]) or not isinstance(canonical, list)
        or not all(isinstance(name, str) for name in canonical)
        or len(canonical) != len(EXEMPTION_CONSTANTS) or set(canonical) != EXEMPTION_CONSTANTS
    ):
        raise ValueError("file_exemptions は EXEMPT_NAMES と EXEMPT_DIRECTORIES を指す canonical と description が必要です")
    for name in canonical:
        if constants.get(name) is None:
            raise ValueError(f"file_exemptions.canonical の {name} が検査器の最上位で文字列の集合として定義されていません")

    declared = scope["vendored_third_party"]
    if not isinstance(declared, dict):
        raise ValueError("vendored_third_party には配布元のパッケージ名、version、reason と files を指定してください")
    hashes: dict[Path, str] = {}
    for package, record in declared.items():
        if (
            not _reason(package) or not isinstance(record, dict) or set(record) != {"version", "reason", "files"}
            or not _reason(record["version"]) or not _reason(record["reason"])
            or not isinstance(record["files"], dict) or not record["files"]
        ):
            raise ValueError(f"vendored_third_party の配布元、version、reason、files の宣言が不正です: {package!r}")
        for name, digest in record["files"].items():
            path = _third_party_path(name)
            if path.suffix != ".py" or path in hashes or not isinstance(digest, str) or not re.fullmatch(r"[0-9a-f]{64}", digest):
                raise ValueError(f"vendored_third_party の Python ファイルまたは SHA-256 が不正または重複しています: {name}")
            hashes[path] = digest
    return set(exclusions), hashes


def _repo_scope(matrix: Path) -> tuple[set[str], dict[Path, str]]:
    lints = json.loads(matrix.read_text(encoding="utf-8"))["lints"]
    scopes = [entry.get("ci_scope") for entry in lints if entry["id"] == "script-frontmatter"]
    if len(scopes) != 1:
        raise ValueError("script-frontmatter の ci_scope は 1 件必要です")
    return validate_repo_scope(scopes[0], globals())


def vendor_digest(path: Path, root: Path) -> str | None:
    # 宣言と異なるファイルをリンクで差し替えても、第三者の同梱物にはできない。
    try:
        if path.absolute().resolve() != root.resolve() / path.relative_to(root):
            return None
        if not S_ISREG(path.lstat().st_mode):
            return None
        return hashlib.sha256(path.read_bytes()).hexdigest()
    except (OSError, RuntimeError):
        return None


def vendor_digest_matches(path: Path, root: Path, digest: str) -> bool:
    return vendor_digest(path, root) == digest


def vendor_digests(check: bool) -> int:
    try:
        checkout = _linter_checkout()
        _, declared = _repo_scope(checkout / MATRIX_PATH)
    except (OSError, ValueError, KeyError, TypeError) as exc:
        print(f"同梱台帳を読めません: {exc}", file=sys.stderr)
        return 2
    failures = 0
    for path, expected in sorted(declared.items()):
        digest = vendor_digest(checkout / path, checkout)
        if digest is None or check and digest != expected:
            detail = "通常ファイルを読めません" if digest is None else f"SHA-256 が不一致 ({digest})"
            print(f"{path}: {detail}", file=sys.stderr)
            failures += 1
        elif not check:
            print(f"{digest}  {path}")
    if check:
        print(f"vendor SHA-256 (declared={len(declared)} violations={failures})", file=sys.stderr)
    return int(bool(failures))


def _linter_checkout() -> Path:
    here = Path(__file__).resolve()
    if here.parts[-4:-1] != LINTER_LOCATION:
        raise ValueError(f"{here} が {'/'.join(LINTER_LOCATION)}/ にありません")
    return here.parents[3]


def _load_retirement_validator(path: Path) -> dict:
    namespace = runpy.run_path(str(path))
    for name in ("parse_tombstone", "retirement_date"):
        if not callable(namespace[name]):
            raise TypeError(f"{name} は呼び出し可能でなければなりません")
    configs = namespace["HOOK_CONFIGS"]
    if not isinstance(configs, (set, frozenset)) or not configs or not all(isinstance(c, str) for c in configs):
        raise TypeError("HOOK_CONFIGS は hook 設定のパスの集合でなければなりません")
    for name in ("MARKER_CANDIDATE", "ANTIGRAVITY_CONFIG", "ANTIGRAVITY_BRIDGE"):
        if name not in namespace:
            raise KeyError(name)
    return namespace


def _registered_copies(path: Path) -> set[Path]:
    """lint-vendored-ssot に登録した写しを、リポジトリルートからの相対パスで返す。"""
    namespace = runpy.run_path(str(path))
    root = Path(namespace["ROOT"])
    return {Path(vendored).relative_to(root) for _, vendored in namespace["VENDORED_PAIRS"]}


def _retired_target(path: Path, validator: dict, today) -> str | None:
    if path.suffix not in {".py", ".sh"} or path.is_symlink():
        return None
    try:
        if not S_ISREG(path.lstat().st_mode):
            return None
        with path.open("rb") as stream:
            prefix = stream.readline(256) + stream.readline(256)
            if not validator["MARKER_CANDIDATE"].match(prefix):
                return None
            source = prefix + stream.read()
        return validator["parse_tombstone"](path.as_posix(), source.decode("utf-8"), today)[1]
    except (OSError, ValueError):
        return None


def _retirement_routes(plugins: Path, candidates: list[Path], scan, retired_target) -> set[Path]:
    """正本の判定を同じ日付で使い、退役ファイルと転送先を求める。"""
    pending = list(candidates) + sorted(path for path in scan.inventory if path.suffix == ".sh") + sorted(scan.targets | scan.shells)
    visited: set[Path] = set()
    retired: set[Path] = set()
    while pending:
        path = pending.pop()
        if path in visited:
            continue
        visited.add(path)
        target = retired_target(path)
        if target is None:
            continue
        retired.add(path)
        if target != "none":
            plugin = plugins / path.parts[1]
            scan.target(path, plugin, plugin / target)
            pending.extend((scan.targets | scan.shells) - visited)
    return retired


def _attribute_name(node):
    if isinstance(node, ast.Name):
        return node.id
    if isinstance(node, ast.Attribute):
        return f"{_attribute_name(node.value)}.{node.attr}"
    return ""


def _import_path(node, names):
    """静的なファイル位置だけを求める。ソースのコードは実行しない。"""
    if isinstance(node, ast.Name):
        return names.get(node.id)
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        return Path(node.value)
    if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Div):
        left, right = _import_path(node.left, names), _import_path(node.right, names)
        return left / right if left is not None and right is not None else None
    if isinstance(node, ast.Attribute) and node.attr == "parent":
        path = _import_path(node.value, names)
        return path.parent if path is not None else None
    if isinstance(node, ast.Subscript) and isinstance(node.value, ast.Attribute) and node.value.attr == "parents":
        path = _import_path(node.value.value, names)
        if path is not None and isinstance(node.slice, ast.Constant) and type(node.slice.value) is int:
            index = node.slice.value
            return path.parents[index] if 0 <= index < len(path.parents) else None
    if isinstance(node, ast.Call):
        function = _attribute_name(node.func)
        args = [_import_path(arg, names) for arg in node.args]
        if args and all(arg is not None for arg in args) and not node.keywords:
            if function in {"Path", "pathlib.Path", "str", "os.path.join", "os.path.abspath", "os.fspath"}:
                return Path(*args)
            if function == "os.path.dirname":
                return args[0].parent
        if isinstance(node.func, ast.Attribute) and node.func.attr in {"resolve", "absolute"} and not node.args:
            return _import_path(node.func.value, names)
    return None


def _module_files(directory, names):
    """実体のある通常のパッケージと名前空間パッケージをたどる。"""
    for name in names:
        stem = directory / name
        package = stem / "__init__.py"
        file = stem.with_suffix(".py")
        if package.is_file():
            yield package
        elif file.is_file():
            yield file
            return
        elif not stem.is_dir():
            return
        directory = stem


def _local_imports(path, plugin, dynamic=None):
    """import の閉包に入るファイルを返す。静的に決まらない sys.path の引数は dynamic に (行, 式) で足す。"""
    try:
        tree = ast.parse(path.read_bytes(), filename=str(path))
    except (SyntaxError, OSError):
        # ヘッダーの検査は、それとは独立して行う。
        return
    nodes = sorted(ast.walk(tree), key=lambda node: getattr(node, "lineno", 0))
    names = {"__file__": path.absolute()}
    directories = [path.parent.absolute(), plugin.absolute()]
    imports = []
    for node in nodes:
        if isinstance(node, ast.Assign):
            for target in node.targets:
                if isinstance(target, ast.Name) and (value := _import_path(node.value, names)) is not None:
                    names[target.id] = value
        elif isinstance(node, ast.Call):
            function = _attribute_name(node.func)
            if function in {"sys.path.append", "sys.path.insert", "sys.path.extend"} and node.args:
                args = node.args[-1]
                paths = args.elts if function.endswith(".extend") and isinstance(args, (ast.List, ast.Tuple)) else [args]
                for arg in paths:
                    if (directory := _import_path(arg, names)) is not None:
                        directories.append((plugin / directory).absolute())
                    elif dynamic is not None:
                        dynamic.append((node.lineno, ast.unparse(arg)))
            elif function in {"importlib.util.spec_from_file_location", "runpy.run_path"} and node.args:
                if (target := _import_path(node.args[-1], names)) is not None:
                    yield (plugin / target).absolute()
            elif function == "importlib.import_module" and node.args and isinstance(node.args[0], ast.Constant):
                module = node.args[0].value
                if isinstance(module, str) and all(part.isidentifier() for part in module.split(".")):
                    imports.append((False, path.parent, module.split(".")))
        elif isinstance(node, ast.Import):
            imports.extend((False, path.parent, item.name.split(".")) for item in node.names)
        elif isinstance(node, ast.ImportFrom):
            parent = path.parent
            for _ in range(1, node.level):
                parent = parent.parent
            parts = node.module.split(".") if node.module else []
            imports.append((bool(node.level), parent, parts))
            imports.extend((bool(node.level), parent, [*parts, item.name]) for item in node.names if item.name != "*")
    for relative, parent, parts in imports:
        for directory in [parent.absolute()] if relative else dict.fromkeys(directories):
            yield from _module_files(directory, parts)


def _follow_imports(scan, plugins, retired_target, third_party, retired):
    seen = set()
    pending = list(scan.targets)
    while pending:
        path = pending.pop()
        if path in seen or path in third_party:
            continue
        seen.add(path)
        plugin = plugins / path.relative_to(plugins).parts[0]
        if (forward := retired_target(path)) is not None:
            if path not in retired:
                retired.add(path)
                if forward != "none":
                    known = scan.targets.copy()
                    scan.target(path, plugin, plugin / forward)
                    pending.extend(scan.targets - known)
            continue
        dynamic = []
        for target in set(_local_imports(path, plugin, dynamic)):
            try:
                resolved = scan.local_file(target, plugin)
            except ValueError:
                continue  # 通常のライブラリや別プラグインは、このプラグインの import 閉包の外。
            if resolved.suffix == ".py" and resolved in scan.inventory and resolved not in scan.targets:
                scan.targets.add(resolved)
                pending.append(resolved)
        for line, text in dynamic:
            scan.dynamic(path, f"import の検索パスを静的に決められません ({text})", line=line)


def _outside_population(path: Path, excluded, test_directory) -> bool:
    """検査の母集団から外す位置か。_plan_repo と、起動先を末尾の一致で探す候補が、この 1 つの定義を使う。"""
    relative = Path(*path.parts[2:])
    if "vendor" not in relative.parts[:-1] and EXEMPT_DIRECTORIES.intersection(relative.parts[:-1]):
        return True
    return "tests" in excluded and test_directory(relative)


def _prepare_repo(plugins: Path):
    try:
        checkout = _linter_checkout()
    except (OSError, ValueError) as exc:
        raise SetupError(f"検査器の checkout を特定できません: {type(exc).__name__}: {exc}\n{REPO_CHECKOUT_HINT}") from exc
    matrix = checkout / MATRIX_PATH
    try:
        excluded, third_party = _repo_scope(matrix)
    except (OSError, ValueError, KeyError, TypeError) as exc:
        raise _setup_error(f"検査範囲の設定を読めません: {matrix}", exc) from exc
    validator = checkout / RETIREMENT_VALIDATOR_PATH
    try:
        v = _load_retirement_validator(validator)
    except (Exception, SystemExit) as exc:
        raise _setup_error(f"退役フックの検査器を読めません: {validator}", exc) from exc
    registered: set[Path] = set()
    if "vendor" in excluded:
        registry = checkout / VENDORED_SSOT_PATH
        try:
            registered = _registered_copies(registry)
        except (Exception, SystemExit) as exc:
            raise _setup_error(f"写しの登録を読めません: {registry}", exc) from exc
    try:
        today = v["retirement_date"](datetime.now(timezone.utc))

        @lru_cache(maxsize=None)
        def retired_target(path: Path) -> str | None:
            return _retired_target(path, v, today)

        launch_script = Path(__file__).with_name("extract-script-launch-references.py")
        extractor = runpy.run_path(str(launch_script))
        inventory = extractor["repository_files"](plugins)
        candidates = sorted(path for path in inventory if path.suffix == ".py"
                            and ("vendor" in path.parts[2:-1]
                                 or not EXEMPT_DIRECTORIES.intersection(path.parts[2:-1])))
        test_directory = extractor["test_directory"]
        scan = extractor["LaunchScan"](plugins, v, retired_target, inventory,
                                       outside=lambda path: _outside_population(path, excluded, test_directory))
        scan.collect()
        retired = _retirement_routes(plugins, candidates, scan, retired_target)
        _follow_imports(scan, plugins, retired_target, third_party, retired)
    except (OSError, ValueError, TypeError, AttributeError, subprocess.CalledProcessError) as exc:
        raise SetupError(f"実行される経路を読めません: {type(exc).__name__}: {exc}") from exc
    return excluded, third_party, registered, scan, retired, candidates


LAUNCH_LABELS = {"unresolved": "未解決", "excluded": "対象外", "inert": "起動の指示でない文書"}


def _report_launches(scan, counts, ledger=None) -> None:
    """起動候補の内訳、網の照合、理由ごとの件数、未解決と拾い直しの一覧を stderr に出す。"""
    recovered = sum(scan.recovered.values())
    statuses = " ".join(f"{status}={number}" for status, number in counts.items())
    print(f"起動候補 (candidates={len(scan.candidates)} {statuses} sweep={recovered})", file=sys.stderr)
    print(f"起動の形をした参照 (total={scan.sweep_total} matched={scan.sweep_matched} recovered={recovered})",
          file=sys.stderr)
    for reason, number in sorted(scan.recovered.items()):
        print(f"  拾い直し {number}: {reason}", file=sys.stderr)
    explained = sum(scan.path_explained.values())
    print(f"パスの語 (total={scan.path_total} launch={scan.path_launch} explained={explained} "
          f"unexplained={scan.path_unexplained})", file=sys.stderr)
    for rule, number in sorted(scan.path_explained.items(), key=lambda item: (-item[1], item[0])):
        print(f"  {number:>6} {rule}", file=sys.stderr)
    for status, label in LAUNCH_LABELS.items():
        kinds = Counter(scan.reason_kind(candidate.result.reason)
                        for candidate in scan.candidates if candidate.result.status == status)
        if kinds:
            print(f"{label}の理由別 ({status}={counts[status]}):", file=sys.stderr)
            for kind, number in sorted(kinds.items(), key=lambda item: (-item[1], item[0])):
                print(f"  {number:>6} {kind}", file=sys.stderr)
    if counts["unresolved"] or recovered:
        print(f"起動先未解決 (unresolved={counts['unresolved']}):", file=sys.stderr)
    if ledger is not None:
        for candidate in scan.candidates:
            if candidate.result.error:
                print(f"  設定・起動先のエラー {candidate_location(candidate)}: {candidate.result.reason}",
                      file=sys.stderr)
    # 台帳差分は別に全件を表示する。上限は既知の未解決と拾い直しの要約にだけ掛ける。
    lines = _unresolved_lines(scan, ledger)
    for _, text, _ in lines[:UNRESOLVED_LIST_LIMIT]:
        print(f"  {text}", file=sys.stderr)
    hidden = Counter()
    for _, _, members in lines[UNRESOLVED_LIST_LIMIT:]:
        for candidate in members:
            hidden[scan.reason_kind(candidate.result.reason)] += 1
    if hidden:
        print(f"一覧に出さなかった未解決の理由別 (lines={len(lines) - UNRESOLVED_LIST_LIMIT} "
              f"unresolved={sum(hidden.values())}):", file=sys.stderr)
        for kind, number in sorted(hidden.items(), key=lambda item: (-item[1], item[0])):
            print(f"  {number:>6} {kind}", file=sys.stderr)


# 未解決の一覧に出す行の目安。超えた分は理由ごとの件数で出す。
UNRESOLVED_LIST_LIMIT = 100


def _unresolved_lines(scan, ledger=None) -> list[tuple[tuple, str, list]]:
    """未解決と拾い直しの一覧の行。

    プラグインをまたぐ写しの同じ位置・同じ理由は 1 行に束ねる。並びは、拾い直し、起動の形をした参照、
    実行の面での誤り、そのほかの順で、それぞれパスと行の順。
    """
    groups: dict[tuple, list] = {}
    for candidate in scan.candidates:
        if candidate.result.status != "unresolved" and candidate.origin != "sweep":
            continue
        if ledger is not None and candidate.origin != "sweep" and ledger_key(scan, candidate) not in ledger:
            continue
        parts = candidate.source.parts
        plugin = parts[1] if len(parts) > 2 and parts[0] == "plugins" else None
        reason = " ".join(candidate.result.reason.replace("\x01", "$").split())
        if plugin is not None:
            relative = "/".join(parts[2:])
            reason = reason.replace(f"plugins/{plugin}/", "plugins/*/").replace(f"<{plugin} のルート>", "<* のルート>")
        else:
            relative = str(candidate.source)
        last = candidate.line if candidate.last is None else candidate.last
        shaped = any(candidate.line <= row <= last for row in scan.shapes[candidate.source])
        rank = 0 if candidate.origin == "sweep" else 1 if shaped else 2 if candidate.result.error else 3
        groups.setdefault((rank, relative, candidate.line, reason), []).append(candidate)
    lines = []
    for (rank, relative, line, reason), members in sorted(groups.items()):
        prefix = "拾い直し: " if rank == 0 else ""
        sources = {candidate.source for candidate in members}
        if len(sources) == 1:
            where = f"{members[0].source}:{line}" + (f" ({len(members)} 件)" if len(members) > 1 else "")
            reason = " ".join(members[0].result.reason.replace("\x01", "$").split())
        else:
            # 同じ位置に 1 プラグインで 2 件以上あるときは、プラグインの数と件数を分けて書く。
            extra = f", {len(members)} 件" if len(members) > len(sources) else ""
            where = f"plugins/*/{relative}:{line} ({len(sources)} プラグイン{extra})"
        lines.append(((rank, relative, line), f"{where}: {prefix}{reason}", members))
    return lines


LEDGER_FIELDS = ("source", "reference", "reason")


def ledger_key(scan, candidate):
    raw = candidate.result.ref or candidate.reference or candidate.result.reason
    reference = raw.replace("\x01", "$").strip().replace(str(Path.cwd()) + "/", "")
    if not candidate.result.ref:
        reference = " ".join(reference.split())
    if "/" in reference and not re.search(r"[$`*?<>]", reference) and reference.endswith((".py", ".sh", ".bash")):
        reference = posixpath.normpath(reference)
    return candidate.source.as_posix(), reference, scan.reason_kind(candidate.result.reason)


def unresolved_entries(scan):
    entries = {}
    for candidate in scan.candidates:
        if candidate.result.status in {"unresolved", "inert"} and not candidate.result.error:
            entries.setdefault(ledger_key(scan, candidate), []).append(candidate)
    return entries


def load_ledger(path):
    # 対象 checkout の台帳を読む。別の checkout の台帳で新しい未解決を隠さない。
    if not path.is_file() and not (path.parent.parent / "scripts/lint-script-frontmatter.py").exists():
        return {}
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict) or data.get("schema_version") != 2 or not isinstance(data.get("entries"), list):
        raise ValueError(f"{path}: 未解決の台帳の形式が不正です")
    entries = {}
    for row in data["entries"]:
        if (not isinstance(row, dict) or set(row) != {*LEDGER_FIELDS, "count"}
                or not all(_reason(row[key]) for key in LEDGER_FIELDS)
                or type(row["count"]) is not int or row["count"] < 1):
            raise ValueError(f"{path}: 未解決の台帳の項目が不正です: {row!r}")
        key = tuple(row[field] for field in LEDGER_FIELDS)
        if key in entries or not key[0].startswith("plugins/") or ".." in Path(key[0]).parts:
            raise ValueError(f"{path}: 台帳の重複または無効な文書パス: {key}")
        entries[key] = row["count"]
    return entries


def report_ledger(entries, ledger):
    new, stale = entries.keys() - ledger.keys(), ledger.keys() - entries.keys()
    common = entries.keys() & ledger.keys()
    changed = {key for key in common if len(entries[key]) != ledger[key]}
    print(f"未解決の台帳 (known={len(common)} new={len(new)} stale={len(stale)} changed={len(changed)} "
          f"count={sum(map(len, entries.values()))} ledger_count={sum(ledger.values())})", file=sys.stderr)
    for source, reference, reason in sorted(new):
        for candidate in entries[source, reference, reason]:
            where = candidate_location(candidate)
            label = "新しい inert" if candidate.result.status == "inert" else "新しい未解決"
            print(f"  {label} {where}: {reference} [{reason}]", file=sys.stderr)
    for source, reference, reason in sorted(stale):
        print(f"  台帳にだけある未解決 {source}: {reference} [{reason}]", file=sys.stderr)
    for key in sorted(changed):
        source, reference, reason = key
        print(f"  台帳との件数差 {source}: {reference} [{reason}] "
              f"(ledger={ledger[key]} current={len(entries[key])})", file=sys.stderr)
    return bool(new or stale or changed)


def candidate_location(candidate):
    if candidate.location:
        row, column, last, end = candidate.location
        return f"{candidate.source}:{row}:{column}-{last}:{end}"
    return f"{candidate.source}:{candidate.line}"


USAGE = "usage: lint-script-frontmatter.py [DIR|FILE.py ... | --repo [--emit-unresolved-ledger] | --vendor-digests [--check]]  (既定 plugins)"
VENDOR_VIOLATION = (
    "vendor/ の下の Python は、lint-vendored-ssot に登録した写しか、"
    "lint-matrix.json にファイルの SHA-256 を記録した第三者の同梱物に限ります"
)


IGNORED_VIOLATION = "Git が無視するファイルを起動先に指しています。新しい checkout にはこのファイルがありません"


def _launch_sources(scan, path):
    return sorted({candidate_location(candidate) for candidate in scan.candidates
                   if candidate.result.status == "resolved" and candidate.result.reason == str(path)})


def _plan_repo(candidates, excluded, third_party, registered, forced, retired, direct, test_directory):
    for path in sorted(set(candidates) | forced):
        relative = Path(*path.parts[2:])
        vendor = "vendor" in excluded and "vendor" in relative.parts[:-1]
        test = _outside_population(path, excluded, test_directory)
        vendor_issue = None
        if vendor and path not in registered:
            digest = third_party.get(path)
            if digest is None:
                vendor_issue = VENDOR_VIOLATION
            elif not vendor_digest_matches(path, Path("."), digest):
                vendor_issue = f"{VENDOR_VIOLATION} (宣言と SHA-256 が一致しません)"
            if digest is not None:
                if path in direct:
                    violation = "第三者の同梱ファイルは import 用です。起動先には指定できません"
                    yield path, f"{violation}。{vendor_issue}" if vendor_issue else violation, False
                elif vendor_issue:
                    yield path, vendor_issue, False
                continue
        if path in forced:
            if path not in retired or vendor_issue:
                yield path, vendor_issue, path not in retired
        elif vendor_issue:
            yield path, vendor_issue, False
        elif path not in retired and (vendor or (not test and path.name not in EXEMPT_NAMES)):
            yield path, None, True


def main() -> int:
    args = sys.argv[1:]
    if any(a in ("-h", "--help") for a in args):
        print(USAGE)
        print(__doc__)
        print(REPO_CHECKOUT_HINT)
        return 0
    if args in (["--vendor-digests"], ["--vendor-digests", "--check"]):
        return vendor_digests(check="--check" in args)
    plugins = Path("plugins")
    emit_ledger = args == ["--repo", "--emit-unresolved-ledger"]
    repo = args == ["--repo"] or emit_ledger
    ledger_failure = False
    if repo:
        if not plugins.is_dir() or not any(plugins.iterdir()):
            print(f"{plugins}: 検査対象のディレクトリがありません\n{USAGE}\n{REPO_CHECKOUT_HINT}", file=sys.stderr)
            return 2
        targets = [plugins]
    else:
        unknown = [a for a in args if a.startswith("-")]
        if unknown:
            # オプションの綴り違いをディレクトリ名と見なして OK を返すと、CI が何も検査せずに通る
            print(f"unknown option: {' '.join(unknown)}\n{USAGE}", file=sys.stderr)
            return 2
        targets = [Path(p) for p in args] if args else [plugins]
    # 名前の変更や打ち間違いで対象が消えたとき、何も検査せずに OK を返すと CI が素通りする
    bad = [f"not found: {t}" for t in targets if not t.exists()]
    bad += [f"not a .py file: {t}" for t in targets if t.is_file() and t.suffix != ".py"]
    if bad:
        print("\n".join(bad) + f"\n{USAGE}", file=sys.stderr)
        return 2

    if repo:
        try:
            excluded, third_party, registered, scan, retired, candidates = _prepare_repo(plugins)
            counts = scan.counts()
            entries = unresolved_entries(scan)
            ledger = {} if emit_ledger else load_ledger(LEDGER_PATH)
        except (OSError, SetupError, ValueError) as exc:
            print(exc, file=sys.stderr)
            return 2
        launch_errors = any(candidate.result.error for candidate in scan.candidates)
        if emit_ledger:
            rows = [{**dict(zip(LEDGER_FIELDS, key)), "count": len(entries[key])} for key in sorted(entries)]
            print(json.dumps({"schema_version": 2, "entries": rows}, ensure_ascii=False, indent=2))
            return 2 if launch_errors else 0
        _report_launches(scan, counts, ledger)
        ledger_failure = report_ledger(entries, ledger)
        if launch_errors:
            print("実行される経路を読めません。未解決の一覧を確認してください。", file=sys.stderr)
        plan = list(_plan_repo(candidates, excluded, third_party, registered, scan.targets, retired, scan.direct,
                               scan.test_directory))
        plan += [(path, f"{IGNORED_VIOLATION} (起動元: {', '.join(_launch_sources(scan, path))})", False)
                 for path in sorted(scan.ignored)]
    else:
        plan = [(p, None, True) for p in _iter_scripts(targets)]

    violations = []
    checked = len(plan)
    for p, vendor_issue, check_header in plan:
        if not check_header:
            violations.append(f"{p}: {vendor_issue}")
            continue
        try:
            text = p.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError) as e:
            # 壊れた symlink や非 UTF-8 は traceback で止めず、違反として報告する
            violations.append(f"{p}: unreadable ({type(e).__name__})")
            continue
        fm = extract_frontmatter(text)
        if fm is None:
            msg = f"{p}: missing # /// script ... # /// block"
        else:
            missing = [k for k in REQUIRED_KEYS if k not in fm]
            if not missing:
                if vendor_issue:
                    violations.append(f"{p}: {vendor_issue}")
                continue
            msg = f"{p}: missing keys: {', '.join(missing)}"
        violations.append(msg)

    if repo and checked == 0:
        # 台帳の除外や配置の誤りで対象が消えたとき、何も検査せずに OK を返さない
        print(f"{plugins}: 検査した Python が 0 件です。--repo の対象と lint-matrix.json の除外を確かめてください", file=sys.stderr)
        return 2
    if violations:
        for v in violations:
            print(v)
        print(f"\nchecked={checked} violations={len(violations)}", file=sys.stderr)
        return 2 if repo and launch_errors else 1
    if repo and launch_errors:
        print(f"checked={checked} violations=0", file=sys.stderr)
        return 2
    if ledger_failure:
        print(f"checked={checked} violations=0", file=sys.stderr)
        return 1
    print(f"OK (checked={checked})", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
