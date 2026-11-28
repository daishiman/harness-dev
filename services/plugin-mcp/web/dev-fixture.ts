// 開発のときだけ、見本のデータで画面を描く (T08 の画面の照合のため)。
//
// jp-web-design の画面の照合 (catalog-runtime-audit) は、Chrome を毎回まっさらな profile で開く。cookie が無いので
// ログインと確認コードを通せず、ログインの後の画面を描けない。そこで URL に ?fixture=admin か ?fixture=member を
// 付けたときだけ、この画面から送る要求を見本のデータで返す。
// ?fixture=signed-out は、ログインしていない人への応答 (Worker と同じ形) を返し、ログインの画面を描く。
// ログインの画面は session の確かめ (API 2 本) を待ってから描くので、本物の Worker へ問い合わせると、
// 冷えた Worker の応答が照合の待ち時間 (load と rAF 2 回) に間に合わないことがある。見本なら待たずに描ける
//
// - 読み込むのは main.tsx の import.meta.env.DEV の中だけ。本番の build には入らない (dist を grep して確かめる)
// - Worker の認証は回避しない。差し替えるのはこの画面の中の送る口 (api.ts の setTransport) だけ
// - 変更の操作は 403 (fixture_read_only) で止める。見本のデータは読むだけ
// - ?fixture=off で見本を終える。ログアウトしても終える
// - 選んだ見本は sessionStorage に持つ (画面の移動で URL の ? 以降が消えても続ける)
//
// 文言は、ローカルの seed (scripts/seed-local.ts) と実際の応答を小さく写したもの。

import { PLUGIN_DIR_REASON } from "../src/catalog.ts";
import { TOOL_TEXT, type ToolName } from "../src/mcp/tool-text.ts";
import { setTransport } from "./api.ts";
import type {
  AccountSession,
  AuditRow,
  ConnectionList,
  EmailChangeRequest,
  ExcludedKind,
  ExcludedVia,
  GrantsView,
  LocalRuntimeSpec,
  MyPlugin,
  MyPluginDetail,
  MyProfile,
  Pair,
  PendingEmailChange,
  PluginGuide,
  PluginRow,
  PluginSpec,
  SessionInfo,
  UsageRow,
  UserRow,
} from "./api.ts";

type Mode = "admin" | "member" | "signed-out";
const MODES: readonly string[] = ["admin", "member", "signed-out"] satisfies readonly Mode[];

function isMode(v: string | null): v is Mode {
  return v !== null && MODES.includes(v);
}

const KEY = "plugin-mcp:fixture";
const DAY_MS = 86_400_000;
const HOUR_MS = 3_600_000;
const NOW = Date.now();

// --- 見本のデータ ----------------------------------------------------------------------------

/** [id, 説明, / で呼べるか]。並びは id の順 (実際の目録と同じ)。 */
type SkillDef = readonly [id: string, description: string, userInvocable: boolean];

interface PluginDef {
  slug: string;
  version: string;
  published: boolean;
  description: string;
  skills: readonly SkillDef[];
  scripts?: { id: string; title: string }[];
  resources: number;
  /** [種類, 届け方, ファイル数]。並びは plugin-spec.ts の excludedSummary と同じ (種類の順、同じ種類は届け方の順)。 */
  excluded: readonly (readonly [ExcludedKind, ExcludedVia, number])[];
  guide: PluginGuide;
}

/**
 * 種類ごとの見本の置き場と理由。本物は目録を作るとき (scripts/build-bundles.ts) に部品ごとに付く。
 * 見本は種類ごとに 1 つだけ持ち、利用者の画面 (届かないもの) と管理者の画面 (配らないものの理由) の形を確かめるのに使う。
 * プラグイン直下の agents/・commands/・hooks/ の理由は正本 (src/catalog.ts の PLUGIN_DIR_REASON) を読む。
 * 残りの理由は build-bundles.ts (画面からは import できない) の文の写しで、ずれないことは test/web/dev-fixture-parity.test.ts が確かめる。
 */
const EXCLUDED_SAMPLE: Record<ExcludedKind, { path: string; reason: string }> = {
  agent: { path: "agents/", reason: PLUGIN_DIR_REASON.agent },
  command: { path: "commands/", reason: PLUGIN_DIR_REASON.command },
  hook: { path: "hooks/", reason: PLUGIN_DIR_REASON.hook },
  script: { path: "scripts/", reason: "手元のファイルを読み書きするので、利用者の手元で動かす" },
  test: { path: "tests/", reason: "試験用のファイルで、利用者には要らない" },
  binary: { path: "assets/", reason: "text でないファイル (画像など)。MCP の本文には入れない" },
  other: { path: "vendor/", reason: "依存の置き場 (vendor など) で、skill の本文ではない" },
};

/**
 * MCP の経路から外したプラグイン (目録の skippedPlugins) の見本。管理の一覧の末尾に出る。
 * 理由は build-bundles.ts の文の写しで、ずれないことは test/web/dev-fixture-parity.test.ts が確かめる。
 */
const SKIPPED_SAMPLE: GrantsView["skippedPlugins"] = [
  { slug: "notes-draft", reason: "manifest (.claude-plugin/plugin.json) が無いので、プラグインとして読まない" },
];

/** [name, 説明, 引数の案内]。プラグインの slash command (MCP の prompt)。 */
type CommandDef = readonly [name: string, description: string, argumentHint: string];
/** [name, 説明, tools, model]。subagent (get_agent で定義を返す)。 */
type AgentDef = readonly [name: string, description: string, tools: string, model: string];

/** 手元で動かす部品 (本物の目録 build/bundles/catalog.js から写した値)。 */
interface LocalPartsDef {
  commands: readonly CommandDef[];
  agents: readonly AgentDef[];
  local: LocalRuntimeSpec;
}

const FEEDBACK: SkillDef = ["run-skill-feedback", "既存スキルへの改善要望を構造化するとき、Notion 改善要望 DB へ登録するときに使う。", true];

/** 「できることを一覧にして」の例 (どのプラグインにも付く)。 */
const overview = (slug: string) => ({ prompt: `${slug} でできることを一覧にして、いまの作業に合うものを教えて。` });

const PLUGINS: PluginDef[] = [
  {
    slug: "contract-generator",
    version: "0.1.22",
    published: false,
    description: "業務委託契約書を台帳とひな形から下書き・確定・ひな形の同期の 3 つの skill で半自動に作る。",
    skills: [
      ["run-contract-finalize", "業務委託契約書の下書きを確認後に PDF 発行・確定したいときに使う。", true],
      ["run-contract-generate", "管理台帳から個人/法人のひな形に差し込んで契約書の下書きを作りたいときに使う。", true],
      FEEDBACK,
      ["run-template-sync", "契約書ひな形の変更を同期し、影響する行を作り直し対象にしたいときに使う。", true],
    ],
    resources: 31,
    excluded: [["agent", "agent", 3], ["hook", "pack", 2], ["script", "pack", 30]],
    guide: {
      source: "derived",
      summary: "業務委託契約書を台帳とひな形から下書き・確定・ひな形の同期の 3 つの skill で半自動に作る。",
      examples: [
        { prompt: "contract-generator の run-contract-generate を使って、管理台帳から契約書の下書きを作りたい。", skill: "run-contract-generate" },
        overview("contract-generator"),
      ],
    },
  },
  {
    slug: "dev-graph",
    version: "0.1.37",
    published: true,
    description: "ローカル task graph と Markdown を正本に、feature orchestration、tracker 投影、複数 worktree 実行を管理する開発グラフ harness。",
    skills: [
      ["run-dev-graph-decompose", "大きな自然文構想を feature・architecture・機能間依存へマクロ分解したいときに使う。", true],
      ["run-dev-graph-init", "dev-graph を呼出し元 repository/worktree 内へ冪等初期化したいときに使う。", true],
      ["run-dev-graph-render", "dev-graph を静的 HTML に可視化したいときに使う。", true],
      ["run-dev-graph-schedule", "依存・resource scope・active lease を満たす並列実行の順序を決めたいときに使う。", true],
      ["run-dev-graph-status", "dev-graph node を metadata で検索し、依存と完了の状態を副作用なしで確認したいときに使う。", true],
      FEEDBACK,
    ],
    resources: 98,
    excluded: [["agent", "agent", 4], ["command", "prompt", 1], ["hook", "pack", 4], ["script", "pack", 43], ["test", "none", 65]],
    guide: {
      source: "derived",
      summary: "ローカル task graph と Markdown を正本に、feature orchestration、tracker 投影、複数 worktree 実行を管理する開発グラフ harness。",
      examples: [
        { prompt: "dev-graph の run-dev-graph-decompose を使って、大きな自然文構想を feature・architecture・機能間依存へマクロ分解したい。", skill: "run-dev-graph-decompose" },
        { prompt: "dev-graph の run-dev-graph-status を使って、未完了の node と依存を確認したい。", skill: "run-dev-graph-status" },
        overview("dev-graph"),
      ],
    },
  },
  {
    slug: "flyer-studio",
    version: "1.3.7",
    published: false,
    description: "一括ヒアリングから既存紙面の診断・制作・別担当による新画像の評価・知見の還元までを、参照指針と印刷検査でつなぐチラシ制作プラグイン",
    skills: [
      ["assign-flyer-evaluator", "最新の完成画像や修正後の画像を独立評価したいときに使う。", false],
      ["run-analyze-flyer", "既存チラシを最新要望に沿って診断・比較したいときに使う。", true],
      ["run-create-flyer", "確定した brief の用途・素材・公開条件からチラシを制作したいときに使う。", true],
      ["run-intake-flyer", "作りたいチラシを少ない往復で聞き取って brief.json を作りたいときに使う。", true],
    ],
    resources: 83,
    excluded: [["agent", "agent", 3], ["script", "pack", 22], ["test", "none", 18]],
    guide: {
      source: "derived",
      summary: "一括ヒアリングから既存紙面の診断・制作・別担当による新画像の評価・知見の還元までを、参照指針と印刷検査でつなぐチラシ制作プラグイン",
      examples: [
        { prompt: "flyer-studio の run-intake-flyer を使って、作りたいチラシを少ない往復で聞き取って brief.json を作りたい。", skill: "run-intake-flyer" },
        overview("flyer-studio"),
      ],
    },
  },
  {
    slug: "harness-creator",
    version: "1.4.71",
    published: true,
    description: "Codex と Claude Code のハーネスを新規作成・既存改善し、Capability の評価・統治・プラグイン配布を一貫して行うメタプラグイン。",
    skills: [
      ["assign-skill-design-evaluator", "生成済み SKILL.md を評価したいとき、rubric 準拠を確認したいときに使う。", false],
      ["delegate-codex-skill-review", "自セッションで評価せず外部 LLM に委譲したいとき、Sycophancy を避けたいときに使う。", true],
      ["ref-skill-glossary", "未知の用語に遭遇したとき、用語統一を確認するときに読む。", false],
      ["run-build-skill", "brief から単一スキルの骨格を生成したいときに使う。", true],
      ["run-codex-plugin-package", "Claude Code のプラグインを Codex で使える形に包みたいときに使う。", true],
      ["run-elegant-review", "成果物を俯瞰し、論理・構造・戦略の観点で見直したいときに使う。", true],
      ["run-goal-seek", "ゴールと完了条件を決め、満たすまで手順を立てて進めたいときに使う。", true],
      ["run-plugin-package-check", "プラグインを出荷前に検査し、落ちた項目と直し方を知りたいときに使う。", true],
      ["run-skill-create", "新しい skill を要望の聞き取りから評価まで通しで作りたいときに使う。", true],
      ["run-skill-elicit", "作りたい skill の要望を聞き取り、brief.json にまとめたいときに使う。", true],
      ["run-skill-iter-improve", "既存の skill を実際に動かしながら改善したいときに使う。", true],
      ["wrap-git-commit-safe", "検査を通してから安全に commit したいときに使う。", true],
    ],
    resources: 305,
    excluded: [["agent", "agent", 7], ["command", "prompt", 6], ["hook", "pack", 6], ["script", "pack", 120], ["test", "none", 40], ["other", "pack", 1]],
    guide: {
      source: "contract",
      summary: "Claude Code の skill とプラグインを、品質の検査を通しながら作り、直し、出荷前に検査する。",
      examples: [
        { prompt: "harness-creator の run-skill-create で、会議メモから議事録を作る skill を新しく作って。", skill: "run-skill-create" },
        { prompt: "作りたい skill の要望を、run-skill-elicit で聞き取りながら brief.json にまとめて。", skill: "run-skill-elicit" },
        {
          prompt: "plugins/ の中の自分のプラグインを run-plugin-package-check で出荷前に検査して、落ちた項目と直し方を教えて。",
          skill: "run-plugin-package-check",
        },
        { prompt: "既存の skill を run-skill-iter-improve で実際に動かしながら改善して。", skill: "run-skill-iter-improve" },
        overview("harness-creator"),
      ],
    },
  },
  {
    slug: "prompt-creator",
    version: "2.1.20",
    published: true,
    // 区切りの無い長い語を含める (狭い画面ではみ出さないかを確かめるため)
    description:
      "7 層プロンプトアーキテクチャ (Role/Context/Principles/Workflow/Constraints/Output/Evaluation) で SubAgent 向けプロンプトを生成・更新する skill 群。改善要望は `/run-skill-feedback prompt-creator` で投入可能 (SSOT: harness-creator/skills/run-skill-feedback、symlink 配備)。",
    skills: [
      ["assign-prompt-design-evaluator", "生成済みプロンプトを C1-C4 と 4 パスで評価したいときに使う。", false],
      ["run-prompt-create", "新規プロンプト作成・既存プロンプト更新を端から端まで実行するときに使う。", true],
      ["run-prompt-creator-7layer", "7 層構造プロンプトを生成・更新するときに使う。", true],
      ["run-prompt-elicit", "プロンプト要望を対話でヒアリングして prompt-brief.json を生成するときに使う。", true],
      FEEDBACK,
    ],
    resources: 52,
    excluded: [["agent", "agent", 3], ["script", "pack", 14]],
    guide: {
      source: "derived",
      summary: "7 層プロンプトアーキテクチャ (Role/Context/Principles/Workflow/Constraints/Output/Evaluation) で SubAgent 向けプロンプトを生成・更新する skill 群。",
      examples: [
        { prompt: "prompt-creator の run-prompt-create を使って、新規プロンプト作成・既存プロンプト更新を端から端まで実行したい。", skill: "run-prompt-create" },
        { prompt: "prompt-creator の run-prompt-elicit を使って、プロンプト要望を対話でヒアリングして prompt-brief.json を生成したい。", skill: "run-prompt-elicit" },
        overview("prompt-creator"),
      ],
    },
  },
  {
    slug: "slide-report-generator",
    version: "0.1.39",
    published: true,
    description: "スライドとレポートの 2 つの形で、意匠と検証の仕組みを共有しながら資料を生成するビジュアル生成ハーネス。",
    skills: [
      ["ref-diagram-system", "図解 1 枚で何をどの順に決めるかを引きたいときに使う。", false],
      ["run-cross-deck-review", "複数の slide deck をシリーズ横断で用語・意匠・構成の整合性を検証したいときに使う。", true],
      FEEDBACK,
      ["run-slide-report-generate", "スライドやレポートを新規に生成したいときに使う。", true],
      ["run-slide-report-modify", "既存のスライドやレポートを指定箇所だけ部分修正したいときに使う。", true],
      ["run-slide-report-status", "生成中の資料の現在の段階と、中断後の次の操作を確認したいときに使う。", true],
    ],
    resources: 293,
    excluded: [["agent", "agent", 17], ["command", "prompt", 2], ["hook", "pack", 2], ["script", "pack", 33], ["test", "none", 25], ["other", "pack", 220]],
    guide: {
      source: "derived",
      summary: "スライドとレポートの 2 つの形で、意匠と検証の仕組みを共有しながら資料を生成するビジュアル生成ハーネス。",
      examples: [
        { prompt: "slide-report-generator の run-slide-report-generate を使って、スライドやレポートを新規に生成したい。", skill: "run-slide-report-generate" },
        overview("slide-report-generator"),
      ],
    },
  },
  {
    slug: "system-spec-harness",
    version: "0.1.32",
    published: true,
    description: "カテゴリ×プラットフォームの網羅マトリクス、公式出典、独立完成度評価を用いてシステム仕様書を生成するハーネス plugin。",
    skills: [
      ["assign-system-spec-completeness-evaluator", "生成された仕様書ドキュメントセットの完成度を独立 context で評価したいときに使う。", false],
      ["ref-system-design-knowledge", "システム設計知識の深いカードと一次資料を参照したいときに使う。", true],
      FEEDBACK,
      ["run-system-spec-compile", "収集済みの仕様を章立ての複数 Markdown と index の仕様書へまとめたいときに使う。", true],
      ["run-system-spec-doc-fetch", "使う予定のツールやフレームワークの最新公式ドキュメントを集めたいときに使う。", true],
      ["run-system-spec-elicit", "システム仕様のヒアリングを開始するときに使う。", true],
    ],
    scripts: [{ id: "validate-coverage-matrix", title: "収集マトリクスの網羅の検証" }],
    resources: 82,
    excluded: [["agent", "agent", 3], ["command", "prompt", 2], ["hook", "pack", 6], ["script", "pack", 23], ["test", "pack", 10], ["test", "none", 48]],
    guide: {
      source: "derived",
      summary: "カテゴリ×プラットフォームの網羅マトリクス、公式出典、独立完成度評価を用いてシステム仕様書を生成するハーネス plugin。",
      examples: [
        { prompt: "system-spec-harness の run-system-spec-elicit を使って、システム仕様のヒアリングを開始したい。", skill: "run-system-spec-elicit" },
        overview("system-spec-harness"),
      ],
    },
  },
  {
    slug: "x-longpost-creator",
    version: "1.3.13",
    published: true,
    description: "キャッチコピーとメモ (または音声の文字起こし) から X の長文投稿・短文投稿を作成する skill 群。",
    skills: [
      ["ref-x-longpost-canon", "X 長文投稿のルールがどのファイルにあるか迷ったときに読む。", false],
      FEEDBACK,
      ["run-x-longpost-create", "キャッチコピーと文字起こしから X 長文投稿を作りたいときに使う。", true],
      ["run-x-multipost-create", "文字起こしから X の短文投稿を 8 本まとめて作りたいときに使う。", true],
      ["run-x-shortpost-optimize", "冗長で未整理の文章を X の短文投稿へ整えたいときに使う。", true],
    ],
    scripts: [{ id: "validate-title", title: "見出し1タイトルの絶対ルール検証 (T1〜T6)" }],
    resources: 59,
    excluded: [["script", "pack", 24], ["binary", "pack", 4]],
    guide: {
      source: "derived",
      summary: "キャッチコピーとメモ (または音声の文字起こし) から X の長文投稿・短文投稿を作成する skill 群。",
      examples: [
        { prompt: "x-longpost-creator の run-x-longpost-create を使って、キャッチコピーと文字起こしから X 長文投稿を作りたい。", skill: "run-x-longpost-create" },
        overview("x-longpost-creator"),
      ],
    },
  },
];

/** プラグインごとの slash command・subagent・手元で動かす部品。本物の目録 (build/bundles/catalog.js) を写した。 */
const PARTS: Record<string, LocalPartsDef> = {
  "contract-generator": {
    commands: [
    ],
    agents: [
      ["contract-draft-agent", "業務委託契約書の下書きを作成したいとき、管理台帳から個人/法人ひな形に差込みDocs生成しSlack通知したいときに使う。", "Read, Bash", "sonnet"],
      ["contract-finalize-agent", "発火をこのfinalize実行のみ(pull型)に限定しSlack✅/OKは任意の承認記録で発火条件ではない前提で、ユーザーがClaude Codeで確定を指示した契約書を提出用PDF(黄色除去)として発行・Slack再共有し台帳completedにしたいときに使う。", "Read, Bash", "sonnet"],
      ["template-sync-agent", "契約書のひな形(.docx)が変わったとき、差分を診断して差込マッピング・台帳を追従させ影響行を作り直し対象にしたいときに使う。", "Read, Edit, Bash", "sonnet"],
    ],
    local: {"mode": "pack", "bytes": 156101, "files": 70, "needs": ["bash", "python3"], "hooks": [{"event": "PreToolUse", "matcher": "Bash"}]},
  },
  "dev-graph": {
    commands: [
      ["dev-graph", "システム開発を要件定義から運用まで毎回同じ手順で進めたいとき、init/spec/decompose/plan/requirements/node/next/worktree/status/sync/render の11 verbを正規 capability へ dispatch したいときに使う。", "<init|spec|decompose|plan|requirements|node|next|worktree|status|sync|render> [args] | plan --feature-id ID --feature-context RELATIVE_JSON"],
    ],
    agents: [
      ["dev-graph-integrity-auditor", "dev-graph の schema・DAG・orphan を独立監査したいとき、macro feature と exact-13 package の境界を検証したいときに使う。", "Read, Bash", "sonnet"],
      ["dev-graph-parallel-safety-verifier", "schedule の ready-set を独立再計算したいとき、parallel batch の resource_scope・lease・依存競合を検証したいときに使う。", "Read, Bash", "sonnet"],
      ["dev-graph-requirements-verifier", "requirements handoff の readiness と lineage を独立確認したいとき、external exact-13 package と実装境界を検証したいときに使う。", "Read, Bash", "sonnet"],
      ["dev-graph-sync-conflict-verifier", "Beads/GitHub 同期 authority を独立検証したいとき、3-way conflict・冪等投影・edge parity を監査したいときに使う。", "Read, Bash", "sonnet"],
    ],
    local: {"mode": "pack", "bytes": 422998, "files": 154, "needs": ["python3"], "hooks": [{"event": "PreToolUse", "matcher": "Bash|Write|Edit|MultiEdit|NotebookEdit"}, {"event": "SessionStart", "matcher": "startup|resume"}, {"event": "PostToolUse", "matcher": "Bash"}, {"event": "PostToolUse", "matcher": "Bash"}, {"event": "TaskCompleted", "matcher": ""}]},
  },
  "flyer-studio": {
    commands: [
    ],
    agents: [
      ["flyer-color-reviewer", "役割色・主従・写真との調和を、公演ポスターの形と色面から学んだ観点で、呼び出した担当とは別 context から実画像で確かめたいときに使う。", "Read, Glob, Grep", ""],
      ["flyer-composition-reviewer", "構図・余白・光学均衡を、公演ポスターの可変グリッドから学んだ観点で、呼び出した担当とは別 context から実画像で確かめたいときに使う。", "Read, Glob, Grep", ""],
      ["flyer-typography-reviewer", "文字階層・書体・読み順を、演劇告知の主題表現から学んだ観点で、呼び出した担当とは別 context から実画像で確かめたいときに使う。", "Read, Glob, Grep", ""],
    ],
    local: {"mode": "pack", "bytes": 305140, "files": 112, "needs": ["node", "python3"], "hooks": []},
  },
  "harness-creator": {
    commands: [
      ["capability-build", "Capability (Skill/Agent/Hook/Command/Plugin-Composition/Prompt/Workflow) を新規作成または更新する統一入口。通常 kind は run-build-skill Skill、script route は build-script-route.py に委譲する。", "<kind> <name> [options] | --handoff <path> [--route-id <Cxx>] [--stage draft|release] [--verification-profile incremental|exhaustive|build-only] [--max-workers N] [--max-model-actions N] [--max-live-trials N] 例: --handoff plugin-plans/x/handoff-run-plugin-dev-plan.json (既定=draft・incremental)"],
      ["capability-review", "既存 Capability に対し run-elegant-review を dry-run で起動する。多視点 agent 並列レビュー → 集約 → 4 条件ゲート判定までを analyse-only で実行する薄いラッパ (改善実行はしない)。", "<target-path> [scope_mode] 例: plugins/harness-creator/skills/run-build-skill skill / plugins/harness-creator plugin"],
      ["install-bundle", "harness の plugin bundle を 1 コマンドで一括 install する。bundles.json の定義を実在する plugin identity 群へ展開し、各pluginの公式 dependencies と併せて依存閉包を保証する。", "<bundle-name> 例: skills-full / skills-intake"],
      ["marketplace-register", "harness の plugin を Claude Code または Codex へ登録する手順を、ローカル clone 指定と GitHub ref 指定の 2 パターンで案内する。", "[local|github] 省略時は両方を提示"],
      ["plugin-compose", "plugin-composition.yaml を編集または新規生成する。capabilities[] / dependencies を対話的に組み立て、ref-skill-design-rubric の構成評価に通る最小構成を出力する。", "<plugin-name> 例: harness-creator / skill-intake / prompt-creator"],
      ["skill-improve", "既存 Skill/Capability を run-elegant-review で分析し、findings を提示して利用者が選んだものだけを elegant-improvement-executor で改善する入口。選ばれなかった finding には手を付けない。", "<capability-path> 例: plugins/harness-creator/skills/run-build-skill / agents/elegant-reset-observer.md"],
    ],
    agents: [
      ["elegant-improvement-executor", "elegant-reviewの分析結果や初回診断のfindingから、選んだものだけを指定round内で改善したいときに使う。", "Read, Glob, Grep, Edit, MultiEdit, Write, Bash(python3 *), Bash(git diff *), Bash(git grep *)", "inherit"],
      ["elegant-initial-draft-evaluator", "usable artifact提示後に利用者が診断を明示選択したときだけ1context起動する。", "Read, Glob, Grep", "inherit"],
      ["elegant-logical-structural-analyst", "elegant-reviewで俯瞰後に論理と構造を分析したいとき、4条件に照らして検証したいときに使う。", "Read, Glob, Grep", "inherit"],
      ["elegant-meta-divergent-analyst", "elegant-reviewで俯瞰後にメタ・抽象・発想拡張の分析をしたいとき、代替案を検討したいときに使う。", "Read, Glob, Grep", "inherit"],
      ["elegant-reset-observer", "elegant-reviewで分析前に先入観なしの俯瞰確認が必要なとき、read-onlyで対象を観察したいときに使う。", "Read, Glob, Grep", "inherit"],
      ["elegant-system-strategic-analyst", "elegant-reviewで俯瞰後にシステム・戦略・価値・根本原因を分析したいとき、優先順位を決めたいときに使う。", "Read, Glob, Grep", "inherit"],
      ["run-build-skill-subagent", "run-build-skillでbriefから単一スキル骨格を生成したいとき、独立workerで更新したいときに使う。", "Read, Glob, Grep, Write, Edit, Bash(python3 *)", "inherit"],
    ],
    local: {"mode": "pack", "bytes": 1822302, "files": 449, "needs": ["bash", "python3"], "hooks": [{"event": "PostToolUse", "matcher": "Skill|shell_command|exec_command|apply_patch"}, {"event": "PostToolUse", "matcher": "Edit|Write"}, {"event": "PostToolUse", "matcher": "Edit"}, {"event": "PreToolUse", "matcher": "Bash"}, {"event": "PostToolUseFailure", "matcher": "Bash|shell_command|exec_command|apply_patch|Skill|Edit|Write"}, {"event": "SessionEnd", "matcher": ".*"}]},
  },
  "prompt-creator": {
    commands: [
    ],
    agents: [
      ["prompt-creator-generate-prompt", "Prompt 作成シートから 7 層構造プロンプトを生成したいとき、Layer 単位で本文を組み立てたいときに使う。", "Read, Write, Edit, Bash", "sonnet"],
      ["prompt-creator-interview-user", "プロンプト要件をユーザにヒアリングしたいとき、Prompt 作成シートを対話で埋めたいときに使う。", "Read, Write, AskUserQuestion", "sonnet"],
      ["prompt-creator-review-prompt", "生成済み 7 層プロンプトを C1-C4 + 4 パスで独立評価し findings.json を返したいときに使う。", "Read, Write, Bash", "sonnet"],
    ],
    local: {"mode": "pack", "bytes": 177970, "files": 73, "needs": ["python3"], "hooks": []},
  },
  "slide-report-generator": {
    commands: [
      ["slide-report-generate", "スライドデッキ / HTML レポートを生成 — --mode slide|report で出力形態を選び、run-slide-report-generate スキル (ヒアリング→構成設計→仕様確定ゲート→生成→生成後評価) を一気通貫で起動する", "[--mode slide|report] [--report-type internal-analysis|client-proposal|tech-doc|learning] <topic>"],
      ["slide-report-status", "生成中の slide デッキ / レポートの進行フェーズを確認 — vendor workflow-manager と成果物の有無で現在 Phase と次アクションを表示する", "<project-dir>"],
    ],
    agents: [
      ["ai-image-diagram-producer", "Codex Image2 全面画像/差替を独立 context で生成(build-image-prompts→generate-images-codex→build-deck-html→validate・PNG署名回収)したいときに使う。", "Read, Write, Bash", "sonnet"],
      ["cross-deck-reviewer", "シリーズ横断整合性を独立 context で 3並列分析×4条件で検証(P5)したいときに使う。", "Read, Bash", "sonnet"],
      ["d3-diagram-designer", "D3 インタラクティブ図解を独立 context で設計し両モードの図解ノードへ配置したいときに使う。", "Read, Write", "sonnet"],
      ["data-visualizer", "データ可視化(グラフ/chart)を独立 context で設計し両モードのビジュアルノードへ配置したいときに使う。", "Read, Write", "sonnet"],
      ["deck-evaluator", "生成後に30種思考法で視覚品質と読者フック(入口は広く本文は深く自分ごと化)を mode-aware 区分評価(R6・diagnose 後)し所見を主 skill へ返したいときに使う。", "Read, Bash", "sonnet"],
      ["hearing-facilitator", "ヒアリングを独立 context で行い output_mode(slide/report)・読者価値ブリーフ・全面画像化ゲート(CONST_006)・report固有要件を確定したいときに使う。", "Read, Write", "sonnet"],
      ["html-generator", "slide HTML を独立 context で LLM 経路生成(R3。R6・diagnose 後は所見の範囲だけ再生成)したいときに使う。", "Read, Write", "sonnet"],
      ["layout-optimizer", "レイアウトを独立 context で最適化(precheck-layout と layout-calculator を連携)し両モードで崩れを抑えたいときに使う。", "Read, Write, Bash", "sonnet"],
      ["report-composer", "承認済み構造の読者価値・専門的深さを保った report HTML/prose を独立 context で生成し、指定ビジュアルを埋め込みたいときに使う。", "Read, Write, Bash", "sonnet"],
      ["report-quality-reviewer", "report 品質を RQ1-RQ37 観点(読者中心の入口設計・図解の溶け込みを含む)と wide・narrow・print の実描画・navigation・computed metrics・本質図解で独立 context から fail-closed 検証し補正指針を返したいときに使う。", "Read, Bash", "sonnet"],
      ["report-structure-designer", "4 reportType 骨格と読者価値ブリーフで、入口は読者中心・本文は専門的に深い report 構成を独立 context で設計したいときに使う。", "Read, Write", "sonnet"],
      ["slide-renderer", "決定論経路で render-slide.cjs(vendor Node engine)を Bash(node *) 起動し slide HTML を独立 context で生成したいときに使う。", "Read, Bash", "sonnet"],
      ["slide-report-modifier", "既存成果物(slide deck / report)の指定箇所を独立 context で部分修正(P4)したいときに使う。", "Read, Write, Bash", "sonnet"],
      ["structure-designer", "読者価値ブリーフを入口は広く本文は深い slide 構成へ翻訳し、1スライド1メッセージの structure.json を独立 context で設計したいときに使う。", "Read, Write", "sonnet"],
      ["structure-validator", "slide/report の構成を独立 context で仕様確定ゲート(validate-structure の V_DEFINITIONS 全件・phase-gate・spec-registry の SR-ID)にかけ合否を判定したいときに使う。", "Read, Bash", "sonnet"],
      ["ui-quality-reviewer", "UI 品質(テキスト切れ/改行/バランス S1-S26)を独立 context で検証(R6・diagnose 後)し所見を主 skill へ返したいときに使う。", "Read, Bash", "sonnet"],
      ["visual-strategist", "固定比率なしで各セクションの SVG図解/Mermaid/Codex生成画像 の三択を独立 context で最適化し、両モードに波及する配置(grid/zones/readingOrder/focalPoint)を決めたいときに使う。", "Read, Write, Bash", "sonnet"],
    ],
    local: {"mode": "pack", "bytes": 12989065, "files": 564, "needs": ["node", "python3"], "hooks": [{"event": "PostToolUse", "matcher": "Write|Edit|MultiEdit"}]},
  },
  "system-spec-harness": {
    commands: [
      ["spec-compile", "収集済み仕様情報を章立て仕様書ドキュメントセットへコンパイルする。コンパイル完了後に C05 完成度評価を起動する", "[--out-dir DIR]"],
      ["spec-hearing-start", "システム仕様の往復ヒアリングを手動起動する。--status は進捗 (マトリクス充足状況) 表示のみを行う", "[--resume] [--status]"],
    ],
    agents: [
      ["system-spec-doc-freshness-auditor", "取得済み公式ドキュメントを独立 context で公式サイトへ再照合し、対象一覧の欠落・非公式host・古いversion/更新日・確認時刻や出典の欠落を検出したいときに使う。", "Read, Bash, WebSearch, WebFetch", "sonnet"],
      ["system-spec-hearing-auditor", "往復ヒアリングの質問設計と回答反映を独立 context で監査し、聞き漏れ/誘導質問/早期停止/根拠切れ/foundation の利用者根拠欠落を検出したいときに使う。", "Read, Bash", "sonnet"],
      ["system-spec-matrix-auditor", "カテゴリ×プラットフォームの収集マトリクス状態を独立 context で監査し、未収集セルの放置や対象外理由の妥当性を検証したいときに使う。", "Read, Bash", "sonnet"],
    ],
    local: {"mode": "pack", "bytes": 468988, "files": 128, "needs": ["python3"], "hooks": [{"event": "PreToolUse", "matcher": "Write|Edit|MultiEdit|Bash"}, {"event": "PostToolUse", "matcher": "Task|Agent"}, {"event": "SubagentStop", "matcher": ""}]},
  },
  "x-longpost-creator": {
    commands: [
    ],
    agents: [
    ],
    local: {"mode": "pack", "bytes": 3235766, "files": 92, "needs": ["node", "python3"], "hooks": []},
  },
};

function partsOf(p: PluginDef): LocalPartsDef {
  return PARTS[p.slug] ?? { commands: [], agents: [], local: { mode: "none" } };
}

/** ローカルの seed と同じ 11 人 (名前と所属が未登録の人も含める)。 */
const USERS: Omit<UserRow, "createdAt">[] = [
  { id: "u-admin", email: "admin@example.com", name: "青木 葵", org: "情報システム部", status: "active", role: "admin", signedIn: true, totp: true },
  { id: "u-analyst", email: "analyst@example.com", name: null, org: null, status: "active", role: "member", signedIn: false, totp: false },
  { id: "u-designer", email: "designer@example.com", name: "加藤 結衣", org: "デザイン室", status: "active", role: "member", signedIn: false, totp: false },
  { id: "u-member", email: "member@example.com", name: "石井 誠", org: "開発部", status: "active", role: "member", signedIn: true, totp: true },
  { id: "u-newbie", email: "newbie@example.com", name: "上田 新", org: "開発部", status: "active", role: "member", signedIn: true, totp: false },
  { id: "u-nogrant", email: "nogrant@example.com", name: "江口 凛", org: "営業部", status: "active", role: "member", signedIn: true, totp: true },
  { id: "u-ops", email: "ops@example.com", name: "清水 悠真", org: "情報システム部", status: "active", role: "member", signedIn: false, totp: false },
  { id: "u-planner", email: "planner@example.com", name: "木村 航", org: "企画部", status: "active", role: "member", signedIn: false, totp: false },
  { id: "u-sales", email: "sales@example.com", name: "斉藤 陽菜", org: "営業部", status: "active", role: "member", signedIn: false, totp: false },
  { id: "u-suspended", email: "suspended@example.com", name: "小野 湊", org: "外部委託（制作会社）", status: "suspended", role: "member", signedIn: true, totp: true },
  { id: "u-writer", email: "writer@example.com", name: "工藤 遥", org: "外部委託（制作会社）", status: "active", role: "member", signedIn: false, totp: false },
];

/** 利用者ごとの権限 (seed の割り当てのうち、見本の 8 件に入るもの)。 */
const GRANTS: Record<string, string[]> = {
  "u-admin": ["harness-creator", "system-spec-harness"],
  "u-analyst": ["system-spec-harness"],
  "u-designer": ["slide-report-generator", "x-longpost-creator"],
  "u-member": ["dev-graph", "flyer-studio", "harness-creator", "prompt-creator", "slide-report-generator", "system-spec-harness"],
  "u-newbie": ["harness-creator", "prompt-creator"],
  "u-planner": ["dev-graph"],
  "u-sales": ["contract-generator"],
  "u-suspended": ["harness-creator"],
  "u-writer": ["x-longpost-creator"],
};

/**
 * 待っているメールアドレスの変更の申請 (並びは src/api/email-change.ts の一覧と同じく古い順)。
 * 見本の member (石井 誠) は申請を出していて、アカウントの画面では「承認を待っている」を見せる。
 * 管理者 (青木 葵) は出していないので、アカウントの画面では申請の欄を見せる。
 */
const EMAIL_CHANGES: readonly { userId: string; newEmail: string; createdAt: number }[] = [
  { userId: "u-designer", newEmail: "yui.kato@example.com", createdAt: NOW - 3 * DAY_MS },
  { userId: "u-member", newEmail: "makoto.ishii@example.com", createdAt: NOW - DAY_MS - 2 * HOUR_MS },
];

// --- 応答の組み立て (src/api/my.ts・plugin-spec.ts と同じ形) ----------------------------------------

function toMyPlugin(p: PluginDef): MyPlugin {
  const url = `${location.origin}/${p.slug}/mcp`;
  return {
    slug: p.slug,
    name: p.slug,
    description: p.description,
    url,
    claudeCommand: `claude mcp add --transport http ${p.slug} ${url}`,
    codexConfig: `[mcp_servers.${p.slug}]\nurl = "${url}"`,
    codexLogin: `codex mcp login ${p.slug}`,
  };
}

/**
 * server.ts の toolNamesFor と同じ並び (持っている部品に応じて出す)。見出しと説明は正本の TOOL_TEXT をそのまま使う
 * (画面の api と同じ)。並びが toolNamesFor とずれないことは test/web/dev-fixture-parity.test.ts が確かめる。
 */
function toolsOf(p: PluginDef) {
  const parts = partsOf(p);
  const names: ToolName[] = [
    "get_skill",
    "get_reference",
    ...(parts.commands.length > 0 ? (["get_command"] as const) : []),
    ...(parts.agents.length > 0 ? (["get_agent"] as const) : []),
    ...((p.scripts ?? []).length > 0 ? (["run_script"] as const) : []),
    ...(parts.local.mode === "pack" ? (["prepare_runtime"] as const) : []),
  ];
  return names.map((name) => ({ name, ...TOOL_TEXT[name] }));
}

/**
 * / で呼べるもの。skill が先、command が後。command は全件 (server.ts の promptCommands と同じ。
 * skill の id と同じ名前の command は build-bundles が止めるので、目録に来ない)。
 */
function promptsOf(p: PluginDef) {
  return { skills: p.skills.filter(([, , u]) => u), commands: partsOf(p).commands };
}

function toDetail(p: PluginDef): MyPluginDetail {
  const base = toMyPlugin(p);
  return {
    ...base,
    version: p.version,
    claudeUserCommand: `claude mcp add --transport http --scope user ${p.slug} ${base.url}`,
    guide: p.guide,
    commands: [
      ...promptsOf(p).skills.map(([id, description]) => ({
        kind: "skill" as const,
        prompt: id,
        name: id,
        description,
        argumentHint: "",
        slash: `/mcp__${p.slug}__${id}`,
      })),
      ...promptsOf(p).commands.map(([name, description, argumentHint]) => ({
        kind: "command" as const,
        prompt: name,
        name,
        description,
        argumentHint,
        slash: `/mcp__${p.slug}__${name}`,
      })),
    ],
    agents: partsOf(p).agents.map(([name, description]) => ({ name, description })),
    local: partsOf(p).local,
    tools: toolsOf(p),
    excluded: p.excluded.map(([kind, via, files]) => ({ path: EXCLUDED_SAMPLE[kind].path, kind, via, reason: EXCLUDED_SAMPLE[kind].reason, files })),
  };
}

function toSpec(p: PluginDef): PluginSpec {
  const base = toMyPlugin(p);
  return {
    slug: p.slug,
    name: p.slug,
    description: p.description,
    version: p.version,
    url: base.url,
    claudeCommand: base.claudeCommand,
    skills: p.skills.map(([id, description, userInvocable]) => ({ id, name: id, description, userInvocable })),
    tools: toolsOf(p),
    scripts: p.scripts ?? [],
    prompts: promptsOf(p).skills.length + promptsOf(p).commands.length,
    commands: promptsOf(p).commands.map(([name, description, argumentHint]) => ({ name, description, argumentHint })),
    agents: partsOf(p).agents.map(([name, description, tools, model]) => ({ name, description, tools, model })),
    local: partsOf(p).local,
    resources: p.resources,
    excluded: p.excluded.map(([kind, via, files]) => ({ kind, via, files, reasons: [EXCLUDED_SAMPLE[kind].reason] })),
    guide: p.guide,
  };
}

function grantsView(): GrantsView {
  const createdAt = NOW - 10 * DAY_MS;
  const plugins: PluginRow[] = PLUGINS.map((p) => ({
    slug: p.slug,
    name: p.slug,
    description: p.description,
    version: p.version,
    skills: p.skills.length,
    published: p.published,
    inCatalog: true,
    updatedAt: NOW - 3 * DAY_MS,
  }));
  const grants: Pair[] = Object.entries(GRANTS).flatMap(([userId, slugs]) => slugs.map((slug) => ({ userId, slug })));
  return { users: USERS.map((u) => ({ ...u, createdAt })), plugins, grants, skippedPlugins: SKIPPED_SAMPLE };
}

/** 14 日分。値は決まった式で作る (読み込み直しても変わらない)。警告は直近の 1 日だけ。 */
function usageDays(days: number): UsageRow[] {
  const today = Math.floor(NOW / DAY_MS) * DAY_MS;
  return Array.from({ length: Math.min(days, 14) }, (_, i) => {
    const start = today - (i + 1) * DAY_MS;
    const calls = 380 + ((i * 437) % 1200);
    const recent = i === 0;
    return {
      day: new Date(start).toISOString().slice(0, 10),
      calls,
      denied: Math.round(calls * (0.01 + (i % 4) * 0.012)),
      d1RowsWritten: Math.round(calls * 1.08),
      dbSizeBytes: 2_700_000 - i * 31_500,
      kvWritesEst: recent ? 742 : 90 + ((i * 113) % 260),
      purgeBacklog: 0,
      warnings: recent ? ["kv_writes:742/1000", "register_attempts:152/200"] : [],
      computedAt: start + DAY_MS + 5 * 60_000,
    };
  });
}

interface Visit {
  user: string;
  plugin: string;
  minutesAgo: number;
  methods: string[];
  /** 拒否の理由。あれば最後の 1 件だけ拒否として記録する (実際の Worker と同じく、拒否で止まる) */
  deny?: string;
}

const VISITS: Visit[] = [
  { user: "u-suspended", plugin: "harness-creator", minutesAgo: 95, methods: ["tools/call:get_skill"], deny: "suspended" },
  { user: "u-admin", plugin: "system-spec-harness", minutesAgo: 140, methods: ["refresh_token", "initialize", "tools/list", "tools/call:get_skill"] },
  { user: "u-member", plugin: "slide-report-generator", minutesAgo: 230, methods: ["refresh_token", "initialize", "tools/list", "tools/call:get_skill", "tools/call:get_reference"] },
  { user: "u-member", plugin: "flyer-studio", minutesAgo: 300, methods: ["tools/call:get_skill"], deny: "unpublished" },
  { user: "u-member", plugin: "harness-creator", minutesAgo: 420, methods: ["initialize", "prompts/list", "prompts/get", "tools/call:get_skill"] },
  { user: "u-member", plugin: "system-spec-harness", minutesAgo: 1_380, methods: ["tools/call:get_skill", "tools/call:run_script"] },
  { user: "u-nogrant", plugin: "harness-creator", minutesAgo: 1_700, methods: ["initialize"], deny: "no_grant" },
  { user: "u-newbie", plugin: "prompt-creator", minutesAgo: 2_100, methods: ["refresh_token", "initialize", "tools/list", "tools/call:get_skill"] },
  { user: "u-admin", plugin: "harness-creator", minutesAgo: 2_900, methods: ["initialize", "tools/list", "tools/call:get_skill", "tools/call:get_reference"] },
  { user: "u-suspended", plugin: "harness-creator", minutesAgo: 3_300, methods: ["initialize"], deny: "suspended" },
];

function corr(n: number): string {
  return `${((n + 1) * 2_654_435_761 >>> 0).toString(16).padStart(8, "0")}${((n * 40_503) % 65_536).toString(16).padStart(4, "0")}`;
}

function auditRows(): AuditRow[] {
  const byId = new Map(USERS.map((u) => [u.id, u]));
  const rows: Omit<AuditRow, "id">[] = [];
  VISITS.forEach((v, n) => {
    const u = byId.get(v.user);
    v.methods.forEach((method, i) => {
      const denied = v.deny !== undefined && i === v.methods.length - 1;
      rows.push({
        at: NOW - v.minutesAgo * 60_000 + i * 20_000,
        event: method === "refresh_token" ? "token" : "mcp",
        userId: v.user,
        email: u?.email ?? null,
        name: u?.name ?? null,
        plugin: v.plugin,
        method,
        allowed: !denied,
        reason: denied ? (v.deny ?? null) : null,
        actor: null,
        corr: corr(n),
      });
    });
  });
  const blank = { userId: null, email: null, name: null, plugin: null, corr: null };
  for (const minutesAgo of [600, 1_500, 2_400]) {
    rows.push({ ...blank, at: NOW - minutesAgo * 60_000, event: "register", method: "register", allowed: true, reason: null, actor: null });
  }
  const designer = byId.get("u-designer");
  rows.push({
    at: NOW - 900 * 60_000,
    event: "admin",
    userId: "u-designer",
    email: designer?.email ?? null,
    name: designer?.name ?? null,
    plugin: "slide-report-generator",
    method: "grant",
    allowed: true,
    reason: null,
    actor: "u-admin",
    corr: corr(90),
  });
  rows.push({ ...blank, at: NOW - 2_000 * 60_000, event: "admin", method: "audit.delete", allowed: true, reason: "deleted:12", actor: "u-admin", corr: corr(91) });
  rows.sort((a, b) => b.at - a.at);
  return rows.map((r, i) => ({ ...r, id: 400 - i }));
}

// --- アカウント (本人のログインと MCP の接続) -------------------------------------------------

/** 本人のログイン。いま開いているもの (current) と、ほかの端末のもの。期限は Better Auth の既定 (7 日) に合わせる。 */
function sessionsOf(): { sessions: AccountSession[] } {
  const at = (hoursAgo: number) => NOW - hoursAgo * 3_600_000;
  return {
    sessions: [
      { id: "s-current", createdAt: at(2), expiresAt: at(2) + 7 * DAY_MS, current: true },
      { id: "s-laptop", createdAt: at(30), expiresAt: at(30) + 7 * DAY_MS, current: false },
      { id: "s-phone", createdAt: at(120), expiresAt: at(120) + 7 * DAY_MS, current: false },
    ],
  };
}

/** MCP の接続。持っている権限のプラグインに、Claude Code と Codex からつないだ形にする (名乗らないアプリも 1 つ)。 */
function connectionsOf(userId: string): ConnectionList {
  const slugs = (GRANTS[userId] ?? []).slice(0, 3);
  const clients = ["Claude Code", "Codex", null] as const;
  return {
    connections: slugs.map((plugin, i) => ({
      id: `g-${userId}-${i}`,
      plugin,
      client: clients[i % clients.length] ?? null,
      createdAt: NOW - (i + 1) * 4 * DAY_MS,
      expiresAt: i === 2 ? null : NOW + (30 - i * 7) * DAY_MS,
    })),
    truncated: false,
  };
}

/** GET /api/me/profile (src/api/account.ts の profileOf と同じ形)。ログインの方法は LOGIN と同じく password だけ。 */
function profileOf(userId: string): MyProfile | null {
  const u = USERS.find((x) => x.id === userId);
  return u === undefined ? null : { email: u.email, name: u.name, org: u.org, role: u.role, logins: ["password"] };
}

/** GET /api/me/email-change。 */
function myEmailChangeOf(userId: string): { request: EmailChangeRequest | null } {
  const hit = EMAIL_CHANGES.find((x) => x.userId === userId);
  return { request: hit === undefined ? null : { newEmail: hit.newEmail, createdAt: hit.createdAt } };
}

/** GET /api/users/email-changes (管理者だけ)。 */
function pendingEmailChanges(): { requests: PendingEmailChange[] } {
  return {
    requests: EMAIL_CHANGES.flatMap((x) => {
      const u = USERS.find((y) => y.id === x.userId);
      return u === undefined
        ? []
        : [{ userId: u.id, email: u.email, name: u.name, org: u.org, role: u.role, newEmail: x.newEmail, createdAt: x.createdAt }];
    }),
  };
}

// --- 送る口 ----------------------------------------------------------------------------------

function json(status: number, body: unknown): Response {
  return new Response(JSON.stringify(body), { status, headers: { "Content-Type": "application/json" } });
}

/** 使えるログインの方法 (ローカルの .dev.vars と同じく、password だけ)。 */
const LOGIN: SessionInfo["login"] = { google: false, password: true };

function viewerOf(mode: "admin" | "member"): SessionInfo {
  const email = mode === "admin" ? "admin@example.com" : "member@example.com";
  return { viewer: { email, role: mode, mfa: true, twoFactorEnabled: true, hasPassword: true }, login: LOGIN };
}

/**
 * ログインしていない人への応答。Worker と同じ形にする:
 * /api/session は viewer:null (src/api/app.ts)、Better Auth の get-session は null、ほかは 401 (src/api/guard.ts の signedIn)。
 */
function signedOut(p: string): Response {
  if (p === "/api/session") return json(200, { viewer: null, login: LOGIN } satisfies SessionInfo);
  if (p === "/api/auth/get-session") return json(200, null);
  return json(401, { error: "unauthenticated" });
}

function route(mode: Mode, path: string, method: string): Response {
  const url = new URL(path, location.origin);
  const p = url.pathname;
  if (p === "/api/auth/sign-out" && method === "POST") {
    stop();
    return json(200, { success: true });
  }
  // ログイン (sign-in) も変更の操作として止める。見本のままでは本物の session を作らない。
  // 管理の API (api.ts の call) は error を、Better Auth の口 (callAuth) は code を読むので、両方に入れる
  if (method !== "GET") return json(403, { error: "fixture_read_only", code: "fixture_read_only" });
  if (mode === "signed-out") return signedOut(p);

  const userId = mode === "admin" ? "u-admin" : "u-member";

  if (p === "/api/session") return json(200, viewerOf(mode));
  if (p === "/api/auth/get-session") return json(200, { session: { userId } });

  // アカウントの画面 (本人の分。管理者も同じ口を使う)
  if (p === "/api/me/sessions") return json(200, sessionsOf());
  if (p === "/api/me/connections") return json(200, connectionsOf(userId));
  if (p === "/api/me/profile") {
    const me = profileOf(userId);
    return me === null ? json(404, { error: "not_found" }) : json(200, me);
  }
  if (p === "/api/me/email-change") return json(200, myEmailChangeOf(userId));

  const mine = PLUGINS.filter((x) => x.published && (GRANTS[userId] ?? []).includes(x.slug));
  if (p === "/api/my/plugins") return json(200, { plugins: mine.map(toMyPlugin) });
  const my = /^\/api\/my\/plugins\/([^/]+)$/.exec(p);
  if (my !== null) {
    const hit = mine.find((x) => x.slug === decodeURIComponent(my[1] ?? ""));
    return hit === undefined ? json(404, { error: "not_found" }) : json(200, toDetail(hit));
  }

  // ここから先は管理者だけ (実際の Worker と同じく、member には 403)
  if (mode !== "admin") return json(403, { error: "forbidden" });
  if (p === "/api/grants") return json(200, grantsView());
  if (p === "/api/users/email-changes") return json(200, pendingEmailChanges());
  const conns = /^\/api\/users\/([^/]+)\/connections$/.exec(p);
  if (conns !== null) return json(200, connectionsOf(decodeURIComponent(conns[1] ?? "")));
  const spec = /^\/api\/plugins\/([^/]+)$/.exec(p);
  if (spec !== null) {
    const hit = PLUGINS.find((x) => x.slug === decodeURIComponent(spec[1] ?? ""));
    return hit === undefined ? json(404, { error: "not_found" }) : json(200, toSpec(hit));
  }
  if (p === "/api/usage") return json(200, { days: usageDays(Number(url.searchParams.get("days") ?? "30")) });
  if (p === "/api/audit") {
    const q = url.searchParams;
    const before = q.get("before");
    const limit = Number(q.get("limit") ?? "50");
    const day = q.get("day");
    const all = auditRows().filter(
      (r) =>
        (before === null || r.id < Number(before)) &&
        (q.get("user") === null || r.userId === q.get("user")) &&
        (q.get("plugin") === null || r.plugin === q.get("plugin")) &&
        (day === null || new Date(r.at).toISOString().slice(0, 10) === day),
    );
    const rows = all.slice(0, limit);
    return json(200, { rows, nextBefore: all.length > limit ? (rows[rows.length - 1]?.id ?? null) : null });
  }
  return json(404, { error: "not_found" });
}

function stop(): void {
  try {
    sessionStorage.removeItem(KEY);
  } catch {
    // sessionStorage が使えない (保存を止めている) ときは、この読み込みの間だけ見本を続けない
  }
  setTransport((path, init) => fetch(path, init));
  document.title = document.title.replace(/^\[見本\] /, "");
}

/** URL の ?fixture= と、前に選んだ見本から、使う見本を決める。 */
function pickMode(): Mode | null {
  const asked = new URLSearchParams(location.search).get("fixture");
  try {
    if (isMode(asked)) sessionStorage.setItem(KEY, asked);
    else if (asked === "off") sessionStorage.removeItem(KEY);
    const kept = sessionStorage.getItem(KEY);
    return isMode(kept) ? kept : null;
  } catch {
    return isMode(asked) ? asked : null;
  }
}

/** 開発のときだけ main.tsx から呼ぶ。見本を選んでいなければ何もしない。 */
export function installDevFixture(): void {
  const mode = pickMode();
  if (mode === null) return;
  setTransport(async (path, init) => route(mode, path, init.method ?? "GET"));
  document.title = `[見本] ${document.title}`;
}
