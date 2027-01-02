# Spec Diff History

このファイルは `.github/workflows/update-yaml-spec.yml` が週次自動更新する。最新が上。
## 2026-12-28T04:44:33Z

実仕様ページに変更を検知。

```diff
--- 
+++ 
@@ -782,9 +782,9 @@
 in your terminal and look at the skill’s row labeled
 claude.ai sync
 .
-Typing the shared name,
+If you type the shared name,
 /<name>
-, runs the other command when that command is, for example:
+, in your terminal, commands such as these run instead of the synced skill:
 A built-in command or a
 bundled skill
 A skill at any
@@ -3607,9 +3607,9 @@
 Your organization’s allow rules still apply alongside yours.
 That’s expected: Claude Code merges
 permissions.allow
-across scopes, unless your organization sets
+across scopes. If your organization sets
 allowManagedPermissionRulesOnly
-.
+, the key limits which of your own rules apply.
 ##### Exceptions to managed settings precedence
 For a few keys whose values restrict a session, Claude Code honors a restrictive value from a scope that otherwise couldn’t override managed settings.
 The following table lists those keys, the value Claude Code honors, and from where:
@@ -3716,7 +3716,9 @@
 .claude/settings.json
 is ignored. See
 the key’s entry
-for a file you leave out at launch
+for when a user or local
+false
+doesn’t apply
 syncClaudeAiSkills
 false
 from any managed source,
@@ -3789,7 +3791,9 @@
 Shared project settings
 (
 .claude/settings.json
-): read in a session with one repository outside a project’s threads, because the file is part of the clone and the session starts inside it. Commit a setting there to apply it in those sessions.
+): read if the session started with one repository and none was added since. Commit a setting there to apply it in those sessions. Some sessions, such as a project’s threads,
+load less of the file
+.
 Shared project settings with several repositories
 : in an Anthropic-hosted environment, a session with several repositories starts above the clones and reads only the
 enabledPlugins
@@ -3825,11 +3829,11 @@
 /config
 : in your browser at claude.ai/code, opens
 Settings > Code
-instead of changing a value. To change a setting for a cloud session, set an
+. To change a setting for a cloud session, set an
 environment variable
-on the environment. In a session with one repository outside a project’s threads, you can instead commit the key to that repository’s
+on the environment. In a session that reads your repository’s
 .claude/settings.json
-.
+, you can instead commit the key to that file.
 What carries over from your setup
 lists the rest:
 CLAUDE.md
@@ -3990,7 +3994,15 @@
 /statusline
 to configure your status line
 claude-code-guide
-Haiku
+Haiku. The agent can switch if the
+default Haiku
+isn’t available in your cloud provider account or
+LLM gateway
+and you haven’t
+pinned one
+. It can then use the
+CLAUDE_CODE_SUBAGENT_MODEL
+variable’s value, or else your conversation’s model
 When you ask questions about Claude Code features
 web-fetch
 Haiku, or the model of the conversation that starts it
... (2691 more lines)
```

## 2026-12-21T03:55:16Z

実仕様ページに変更を検知。

```diff
--- 
+++ 
@@ -504,11 +504,11 @@
 add_dirs
 in Python load the same way, because the SDK passes them as
 --add-dir
-. The
+. If you list a directory under
 permissions.additionalDirectories
-setting in
-settings.json
-grants file access only and loads none of these.
+instead, see
+how to load its skills
+.
 Claude Code watches
 .claude/skills/
 in a directory you pass with
@@ -587,7 +587,7 @@
 , which omits bundled skills
 Any of those locations and a
 built-in command
-In a local terminal session, your skill replaces the built-in command, but not its aliases. A project
+In a local terminal session, your skill can replace the built-in command, but not its aliases. A project
 usage
 skill replaces
 /usage
@@ -630,9 +630,9 @@
 A plugin skill and a skill at any of the locations above
 Both load, because plugin skills are namespaced as
 /plugin-name:skill-name
-Any of the above and the short name of a skill
+Any of the above and a skill
 synced from your claude.ai account
-The other skill or command. The synced skill is then listed and runs only under its full name. See
+See
 When a synced skill name matches another command
 ##### Use skills in Cowork and cloud sessions
 Cowork
@@ -678,24 +678,20 @@
 skills locations
 .
 ###### Where synced skills load
-In a Cowork or cloud session, Claude Code loads the skills enabled for your claude.ai account, and
+How you get the skills enabled for your claude.ai account depends on the session:
+Cowork and cloud sessions
+: Claude Code loads the skills, and
 Skills in Cowork and cloud sessions
 says how to choose which skills those sessions get.
-In your terminal, Claude Code syncs those skills in sessions where you sign in with your claude.ai account. When the session starts, Claude Code downloads your account’s skills into
-~/.claude/skills/synced/
-in the background, then checks claude.ai for changes while the session runs. When a check finds that a skill was added, edited, or turned off on claude.ai, Claude Code adds, updates, or removes it in the running session without a restart. Syncing in terminal sessions requires Claude Code v2.1.273 or later.
-The checks run less often while the session is idle:
-While you or Claude work in the session
-: a check runs about every 10 minutes.
-While the session is idle
-: a check runs about every 40 minutes. When you type in the session again, Claude Code checks within a few minutes if the last check was more than 10 minutes ago.
+Terminal sessions
+: Claude Code syncs the skills in sessions where you sign in with your claude.ai account. When the session starts, Claude Code downloads your account’s skills in the background. Syncing in terminal sessions requires Claude Code v2.1.273 or later.
 A short
 non-interactive
-run can finish before a newly added skill downloads, in which case a later session downloads it. To make a non-interactive run download your skills and wait for the list before it answers the prompt, set
+run can finish before a newly added skill downloads, in which case a later session downloads it. On a machine that hasn’t synced your skills before, set
 CLAUDE_CODE_SYNC_SKILLS
 to
 1
-.
+to make the run wait for the skill list before it answers the prompt.
 To sync skills without
 CLAUDE_CODE_SYNC_SKILLS
 , a terminal session needs both of these:
@@ -770,54 +766,31 @@
 .
 To stop syncing for everyone, an organization can turn off the
 Plugins and skills
-setting on claude.ai. The downloaded skills then stop loading and move to
-~/.claude/skills/.trash/
-, where you can recover the files until Claude Code
-deletes them
-.
... (3284 more lines)
```

## 2026-12-14T12:23:38Z

実仕様ページに変更を検知。

```diff
--- 
+++ 
@@ -129,7 +129,7 @@
 auto mode
 your default permission mode and to
 pre-approve
-read-only commands that you frequently deny
+read-only commands that keep getting denied
 Usage
 : on a Pro, Max, Ultra, Team, or Enterprise plan, the
 changes
@@ -689,22 +689,30 @@
 : a check runs about every 10 minutes.
 While the session is idle
 : a check runs about every 40 minutes. When you type in the session again, Claude Code checks within a few minutes if the last check was more than 10 minutes ago.
-The sync never delays startup, because Claude waits for a skill’s download only when it invokes that skill. A short
+A short
 non-interactive
-run can therefore finish before a newly added skill downloads, in which case a later session downloads it. To make a non-interactive run download your skills and wait for the list before it answers the prompt, set
+run can finish before a newly added skill downloads, in which case a later session downloads it. To make a non-interactive run download your skills and wait for the list before it answers the prompt, set
 CLAUDE_CODE_SYNC_SKILLS
 to
 1
-. Before v2.1.273, terminal sessions downloaded them only in a
--p
-run with this variable set.
-To sync without
+.
+To sync skills without
 CLAUDE_CODE_SYNC_SKILLS
-, a terminal session must
-fetch feature flags
-and have a claude.ai
+, a terminal session needs both of these:
+A
 /login
-. That automatic sync is off when a
+sign-in with your claude.ai account
+Feature-flag fetching
+. If you set only
+DISABLE_TELEMETRY
+or
+DO_NOT_TRACK
+, which turn fetching off, you can still sync on v2.1.341 or later. You can’t sync if you also point
+ANTHROPIC_BASE_URL
+at a host other than Anthropic’s
+Without
+CLAUDE_CODE_SYNC_SKILLS
+, a terminal session doesn’t sync skills when a
 profile or federation credential
 ranks above your login or you set
 ANTHROPIC_AUTH_TOKEN
@@ -739,7 +747,6 @@
 If you sign in with
 /login
 during a session, restart Claude Code to start syncing.
-Skills that an earlier session synced stay on disk. Claude Code loads them in later sessions signed in to the same account, even when it can’t reach claude.ai.
 Claude Code downloads synced skills and never uploads them. If you or Claude edit a file under
 ~/.claude/skills/synced/
 , the change isn’t saved to your claude.ai account, and a later sync can overwrite or remove it. To change a synced skill, update it on claude.ai; the next sync downloads the new version.
@@ -753,20 +760,21 @@
 and
 xlsx
 , always sync. For the rest, turn a skill on or off in your skills settings on claude.ai to change whether it syncs.
-To stop syncing on a machine, set
+###### Turn off skill sync
+To stop downloading your claude.ai skills in a machine’s terminal sessions, set
 syncClaudeAiSkills
 to
 false
-in your user settings. Claude Code stops downloading, and the next time it starts it moves the skills it already synced to
-~/.claude/skills/.trash/
-and no longer loads them. Your organization can turn syncing off for everyone by turning off Skills on claude.ai. To stop syncing while leaving Skills on, it can set the same key in
+in your user settings. An organization can set the same key in
 managed settings
 .
-If your organization turns Skills off on claude.ai, Claude Code removes the downloaded skills and they stop loading. The removed skills move to
+To stop syncing for everyone, an organization can turn off the
+Plugins and skills
+setting on claude.ai. The downloaded skills then stop loading and move to
... (2930 more lines)
```

## 2026-12-07T06:08:20Z

実仕様ページに変更を検知。

```diff
--- 
+++ 
@@ -198,17 +198,11 @@
 simplify
 in place, Claude Code’s commit instructions tell Claude to run it right before each commit, except for changes to docs or tests. This requires Claude Code v2.1.286 or later. Claude gets that instruction when these conditions hold at the start of the session:
 Location
-: the skill loads from the enterprise, personal, project, or additional-directory
+: the skill, or a
+.claude/commands/
+file with the same name, loads from the enterprise, personal, or project
 location
-, or from a
-.claude/commands/
-file with that name. The recipe that
-/verify
-records at your repo root is a project skill, so it counts. The bundled
-/verify
-and
-/simplify
-, plugin skills, and skills from your claude.ai account don’t count.
+. Bundled skills, plugin skills, and skills from your claude.ai account don’t count.
 Invocation
 : Claude can invoke the skill. If you’ve
 stopped Claude from invoking it
@@ -274,6 +268,9 @@
 prompt-audit
 Flag instructions written for older models in your prompts, skills, and tool descriptions and propose fixes as a diff
 v2.1.221 or later
+harness-audit
+Flag agent harness code written for older models, such as loop limits, subagents, or context management, and propose fixes as a diff
+v2.1.335 or later
 cost-optimize
 Profile where your project’s Claude API spend goes and propose savings from options such as prompt caching, trimming unneeded input and output tokens, batch processing, effort, and model choice, one change at a time
 v2.1.247 or later
@@ -474,6 +471,11 @@
 with the subdirectory’s path, which requires Claude Code v2.1.257 or later. For a worktree session that you start from the desktop app, see
 What worktrees share with the main checkout
 .
+While the
+sandbox
+is on, and until you restart after turning it off, nested skills don’t load when Claude works on files in their subdirectory. To use them, start Claude Code in the subdirectory or run
+/cd
+with its path.
 When a nested skill’s directory name matches another skill’s name, both stay available. With a
 deploy
 skill at the repository root and another in
@@ -574,19 +576,15 @@
 runs the personal one
 Any of those locations and a
 bundled skill
-with a name other than
-ship
-,
-ship-local
-, or
-steward
-Your skill replaces the bundled command, but not its aliases. A project
-code-review
+Your skill, unless Claude Code reserves the name. A project
+doctor
 skill replaces
-/code-review
-, and the bundled alias
-/review
-doesn’t run your skill
+/doctor
+, and the alias
+/checkup
+still runs the bundled skill. To confirm yours loaded in a local terminal session, look for it in
+/skills
+, which omits bundled skills
 Any of those locations and a
 built-in command
 In a local terminal session, your skill replaces the built-in command, but not its aliases. A project
@@ -651,7 +649,7 @@
 ~/.claude/skills/
 on your machine, Claude Code reports that the skill was not found when a
 cloud scheduled task
-invokes it. This happens because each run starts as a fresh cloud session. To make a personal skill available in these sessions:
+invokes it. This happens because each run starts as a fresh cloud session. You can make a personal skill available in these sessions through your claude.ai account or the repository:
... (4961 more lines)
```

## 2026-11-30T06:05:44Z

実仕様ページに変更を検知。

```diff
--- 
+++ 
@@ -574,13 +574,19 @@
 runs the personal one
 Any of those locations and a
 bundled skill
+with a name other than
+ship
+,
+ship-local
+, or
+steward
 Your skill replaces the bundled command, but not its aliases. A project
 code-review
 skill replaces
 /code-review
 , and the bundled alias
 /review
-never runs your skill
+doesn’t run your skill
 Any of those locations and a
 built-in command
 In a local terminal session, your skill replaces the built-in command, but not its aliases. A project
@@ -593,6 +599,20 @@
 A skill and a file in
 .claude/commands/
 The skill
+A skill or command of yours named
+ship
+,
+ship-local
+, or
+steward
+Where
+/ship
+is available, the bundled
+/ship
+or
+/steward
+. Claude Code
+doesn’t load yours
 A project-root skill and a nested skill
 Both load. See
 monorepos and subdirectories
@@ -680,29 +700,43 @@
 . Before v2.1.273, terminal sessions downloaded them only in a
 -p
 run with this variable set.
-Claude Code syncs only in a session that signs in with your claude.ai account and
-fetches feature flags from Anthropic
-. It doesn’t sync in these sessions:
-A session that doesn’t use a sign-in stored by
+To sync without
+CLAUDE_CODE_SYNC_SKILLS
+, a terminal session must
+fetch feature flags
+and have a claude.ai
 /login
-, such as one that authenticates with an API key, or one where
+. That automatic sync is off when a
+profile or federation credential
+ranks above your login or you set
 ANTHROPIC_AUTH_TOKEN
 ,
 CLAUDE_CODE_OAUTH_TOKEN
-, or an
+, or
 apiKeyHelper
-script supplies the credential
-A session that doesn’t fetch feature flags, such as one on Amazon Bedrock or one where you set
+. With or without
+CLAUDE_CODE_SYNC_SKILLS
+, terminal sessions that don’t sync include:
+A session with only
+CLAUDE_CODE_OAUTH_TOKEN
+and no account in
+~/.claude.json
+, or with no claude.ai credential, such as one with only an API key
+A
+Claude apps gateway
... (2201 more lines)
```

## 2026-11-23T05:42:41Z

実仕様ページに変更を検知。

```diff
--- 
+++ 
@@ -30,17 +30,26 @@
 commands reference
 .
 Custom commands have been merged into skills.
-A file at
+Your existing
+.claude/commands/
+files keep working. Claude can invoke them without you typing the command. Edit a command to stop Claude from invoking it on its own, or convert a command that needs more than one file to a skill:
+Stop Claude from invoking a command on its own
+: add
+disable-model-invocation: true
+to the command file’s
+frontmatter
+Add
+supporting files
+such as scripts
+: convert the command to a skill. For example, move
 .claude/commands/deploy.md
-and a skill at
+to
 .claude/skills/deploy/SKILL.md
-both create
+. The
+folder name becomes the command
+, so you still type
 /deploy
-and work the same way. Your existing
-.claude/commands/
-files keep working. Skills add optional features: a directory for supporting files, frontmatter to
-control whether you or Claude invokes them
-, and the ability for Claude to load them automatically when relevant.
+.
 Claude Code skills follow the
 Agent Skills
 open standard, which works across multiple AI tools. Claude Code extends the standard with additional features like
@@ -350,15 +359,17 @@
 Cowork or cloud sessions
 Project
 .claude/skills/<skill-name>/SKILL.md
-Sessions in this repository, but not
-cloud threads in a project
+Sessions in this repository. For a project’s cloud threads, check
+which threads load it
 . Commit it so your team gets it too
 Nested
 <subdir>/.claude/skills/<skill-name>/SKILL.md
 Sessions started in or below
 <subdir>
-, but not cloud threads in a project. Outside those threads, a session started above it loads the skill once Claude works on files there. See
+. A session started above it can load the skill once Claude works on files there. See
 monorepos and subdirectories
+. For a project’s cloud threads, check
+which threads load it
 Additional directory
 .claude/skills/<skill-name>/SKILL.md
 in a directory you pass with
@@ -613,9 +624,9 @@
 cloud scheduled tasks
 , don’t read
 ~/.claude/skills/
-on your machine. Both interactive and scheduled Cowork sessions load the skills enabled for your claude.ai account, synced at session start. Manage them from
-Customize
-in the Desktop app sidebar or from the skills settings on claude.ai.
+on your machine. Both interactive and scheduled Cowork sessions load the skills enabled for your claude.ai account, synced at session start. Manage those skills at
+claude.ai/customize/skills/yours
+.
 If a skill exists only in
 ~/.claude/skills/
 on your machine, Claude Code reports that the skill was not found when a
@@ -623,16 +634,14 @@
 invokes it. This happens because each run starts as a fresh cloud session. To make a personal skill available in these sessions:
 For Cowork sessions, cloud sessions, and cloud threads in a
 project
-, enable the skill for your claude.ai account. In a project’s cloud thread, skills committed to a repository’s
-.claude/skills/
-aren’t available.
+, enable the skill for your claude.ai account.
 Some sessions in a self-hosted environment
... (5201 more lines)
```

## 2026-11-16T04:42:26Z

実仕様ページに変更を検知。

```diff
--- 
+++ 
@@ -30,17 +30,26 @@
 commands reference
 .
 Custom commands have been merged into skills.
-A file at
+Your existing
+.claude/commands/
+files keep working. Claude can invoke them without you typing the command. Edit a command to stop Claude from invoking it on its own, or convert a command that needs more than one file to a skill:
+Stop Claude from invoking a command on its own
+: add
+disable-model-invocation: true
+to the command file’s
+frontmatter
+Add
+supporting files
+such as scripts
+: convert the command to a skill. For example, move
 .claude/commands/deploy.md
-and a skill at
+to
 .claude/skills/deploy/SKILL.md
-both create
+. The
+folder name becomes the command
+, so you still type
 /deploy
-and work the same way. Your existing
-.claude/commands/
-files keep working. Skills add optional features: a directory for supporting files, frontmatter to
-control whether you or Claude invokes them
-, and the ability for Claude to load them automatically when relevant.
+.
 Claude Code skills follow the
 Agent Skills
 open standard, which works across multiple AI tools. Claude Code extends the standard with additional features like
@@ -52,7 +61,6 @@
 . See
 Using skill frontmatter outside Claude Code
 for which frontmatter fields are part of the standard and which are Claude Code extensions.
-​
 Bundled skills
 Claude Code includes a set of bundled skills, such as
 /doctor
@@ -67,11 +75,9 @@
 , and
 /claude-api
 . Bundled skills are prompt-based: they give Claude detailed instructions and let it orchestrate the work using its tools. Most built-in commands instead execute fixed logic directly.
-You invoke a bundled skill the same way as any other skill, by typing
+You invoke a bundled skill by typing
 /
-followed by the skill name. Claude invokes some bundled skills automatically when relevant; others, including
-/verify
-, run only when you invoke them, which keeps you in control of when these longer-running checks spend time and tokens.
+followed by the skill name. Claude invokes some bundled skills automatically when relevant.
 Most bundled skills are available in every session. A few depend on a specific feature:
 /workflow-authoring
 , for example, is available only when
@@ -96,7 +102,6 @@
 , marked
 Skill
 in the Purpose column.
-​
 Check your setup with
 /doctor
 Run
@@ -148,7 +153,6 @@
 for outdated or conflicting instructions instead of running the checkup. The
 prompt-audit
 subcommand requires Claude Code v2.1.283 or later.
-​
 Run and verify your app
 Three bundled skills work together to launch your app and confirm changes against the running app instead of tests alone:
 Skill
@@ -188,7 +192,6 @@
 /verify
 .
 Claude edits the recorded file only when it steered a run wrong, such as a command that failed or a missing step, so you can commit the file without per-session diffs.
-​
... (3877 more lines)
```

## 2026-11-09T04:36:57Z

実仕様ページに変更を検知。

```diff
--- 
+++ 
@@ -1186,6 +1186,8 @@
 context: fork
 , the value sets the forked subagent’s effort level instead. When you omit it, the level comes from the
 effort resolution order
+. For a fork on another model, see
+Effort level of subagents and teammates
 . Options:
 low
 ,
@@ -1577,9 +1579,7 @@
 ${CLAUDE_SKILL_DIR}
 and
 ${CLAUDE_PROJECT_DIR:-$PWD}
-in two places: the skill’s markdown content, and Bash rules in the
-allowed-tools
-frontmatter. In
+in two places: the sk
 
 ## Source (settings): https://docs.claude.com/en/docs/claude-code/settings
 
@@ -2036,6 +2036,9 @@
 : use
 /effort
 to change effort mid-session
+If you remove
+permissions.blockReadsOutsideWorkingDirectories
+mid-session, the file tools keep the block in the running session. To lift it, remove the key from every settings file that sets it, then restart each running session.
 ​
 Confirm what loaded
 Run
@@ -2078,15 +2081,13 @@
 Configuration error
 :
 ~/.claude.json
-can’t be parsed. Claude Code copies the broken file to
+can’t be parsed. A
+claude -p
+run exits, and your file is unchanged. See
+Configuration error in ~/.claude.json
+to restore an earlier copy. Claude Code copies the broken file to
 ~/.claude/backups/.claude.json.corrupted.<timestamp>
-and asks whether to exit and fix it by hand or reset to the default configuration; a
--p
-run prints the error and exits. To recover your previous state, copy back one of the five most recent
-.claude.json.backup.<timestamp>
-files in
-~/.claude/backups/
-, which Claude Code saves before it writes the file.
+, and in an interactive session asks whether to exit and fix it or reset to the default configuration. When the file is blank and there’s no backup to restore, Claude Code starts with default settings.
 After you continue, run
 /status
 to see the affected files and
@@ -2096,11 +2097,11 @@
 -p
 run shows no dialog. Unless
 a managed settings document can’t be parsed
-, Claude Code skips the broken file or values and continues with the rest, so after a
+, Claude Code skips a broken user, project, or local file or its broken values and continues with the rest. After a
 -p
 run that ignores a setting, run
 claude doctor
-to see what it dropped.
+from your terminal to see what it dropped.
 ​
 Settings precedence
 When the same key appears in more than one place, Claude Code uses the value from the highest level that sets it. The stack below shows the levels, highest on top; a key at a higher level overrides the same key anywhere below it.
@@ -2412,6 +2413,12 @@
 Honored even when a managed source sets
 false
 . Requires Claude Code v2.1.257 or later
+permissions.blockWritesOutsideWorkingDirectories
+true
+from any scope
+Honored even when a managed source sets
+false
+. Requires Claude Code v2.1.314 or later
 autoMode.classifyAllShell
 true
... (1322 more lines)
```

## 2026-11-02T04:20:49Z

実仕様ページに変更を検知。

```diff
--- 
+++ 
@@ -10,6 +10,8 @@
 /docs/llms.txt
 Use this file to discover all available pages before exploring further.
 Skip to main content
+Assistant
+Responses are generated using AI and may contain mistakes.
 Skills extend what Claude can do. Create a
 SKILL.md
 file with instructions, and Claude adds it to its toolkit. Claude uses skills when relevant, or you can invoke one directly with
@@ -125,7 +127,7 @@
 pre-approve
 read-only commands that you frequently deny
 Usage
-: on a Pro, Max, Team, or Enterprise plan, the
+: on a Pro, Max, Ultra, Team, or Enterprise plan, the
 changes
 /usage
 recommends
@@ -242,9 +244,7 @@
 Update your existing Claude API code to a newer model
 Earlier than v2.1.221
 upgrade
-Move your project’s Anthropic SDK dependency across a major version, currently the Python
-anthropic
-package from 0.x to 1.x
+Upgrade your project’s Anthropic SDK to a new major version and update your code for its breaking changes
 v2.1.236 or later
 api-version
 Update your Claude API code for a newer
@@ -1058,7 +1058,23 @@
 Your skill instructions here...
 All fields are optional. Only
 description
-is recommended so Claude knows when to use the skill. A field name must match the table exactly, hyphens included: Claude Code ignores a field it doesn’t recognize without reporting an error.
+is recommended so Claude knows when to use the skill. A field name must match the table exactly, hyphens included: Claude Code ignores a field it doesn’t recognize without reporting an error. Boolean fields accept
+yes
+,
+no
+,
+on
+,
+off
+,
+1
+, and
+0
+in any letter case, in addition to
+true
+and
+false
+.
 Claude Code reads the frontmatter only when the opening
 ---
 is the file’s first line. Otherwise it treats the whole file,
@@ -1066,27 +1082,6 @@
 markers included, as skill content. If the YAML between the markers doesn’t parse, the skill still loads with no fields set; see
 Skill not triggering
 to find and fix the error.
-Boolean fields accept
-yes
-,
-no
-,
-on
-,
-off
-,
-1
-, and
-0
-in any letter case, in addition to
-true
-and
-false
-. Before v2.1.218, Claude Code recognized only
-true
-and
-false
... (1291 more lines)
```

## 2026-10-26T03:08:57Z

実仕様ページに変更を検知。

```diff
--- 
+++ 
@@ -124,6 +124,16 @@
 your default permission mode and to
 pre-approve
 read-only commands that you frequently deny
+Usage
+: on a Pro, Max, Team, or Enterprise plan, the
+changes
+/usage
+recommends
+to lower your plan usage, measured over the last 7 days. Claude proposes the changes it can make itself and reports the rest as advice, such as a command for you to run. The usage check requires Claude Code v2.1.305 or later, and
+/doctor
+leaves it out while
+Remote Control
+is connected.
 For read-only installation diagnostics without starting a session, run
 claude doctor
 in your terminal instead.
@@ -236,6 +246,11 @@
 anthropic
 package from 0.x to 1.x
 v2.1.236 or later
+api-version
+Update your Claude API code for a newer
+API version
+, then switch your requests to that version
+v2.1.307 or later
 managed-agents-onboard
 Walk through creating a new Managed Agent
 Earlier than v2.1.221
@@ -248,6 +263,13 @@
 deep-researcher
 . If you give one word that isn’t a template name, Claude lists the valid names
 v2.1.290 or later
+managed-agents-secure [<agent-id>]
+Read the settings of one Managed Agent and report where they match the
+Secure your Managed Agents deployment
+guide or differ from it. Requires the
+ant
+CLI
+v2.1.304 or later
 prompt-audit
 Flag instructions written for older models in your prompts, skills, and tool descriptions and propose fixes as a diff
 v2.1.221 or later
@@ -336,12 +358,14 @@
 Cowork or cloud sessions
 Project
 .claude/skills/<skill-name>/SKILL.md
-Sessions in this repository. Commit it so your team gets it too
+Sessions in this repository, but not
+cloud threads in a project
+. Commit it so your team gets it too
 Nested
 <subdir>/.claude/skills/<skill-name>/SKILL.md
 Sessions started in or below
 <subdir>
-. A session started above it loads the skill once Claude works on files there. See
+, but not cloud threads in a project. Outside those threads, a session started above it loads the skill once Claude works on files there. See
 monorepos and subdirectories
 Additional directory
 .claude/skills/<skill-name>/SKILL.md
@@ -409,13 +433,15 @@
 Skill folder as a plugin
 : add a
 .claude-plugin/plugin.json
-to a skill folder and it loads as a
+to a personal or project skill folder and Claude Code can load it as a
 plugin
 named
 <name>@skills-dir
-, so it can bundle agents, hooks, and MCP servers. In a project’s
+with its own agents, hooks, and MCP servers. In a project’s
 .claude/skills/
-, this requires accepting the workspace trust dialog first.
+, this requires accepting the workspace trust dialog first, and in either location it requires that your administrator hasn’t
+blocked skills-directory plugins
+.
 ​
 Load skills in monorepos and subdirectories
... (2103 more lines)
```

## 2026-10-19T03:11:54Z

実仕様ページに変更を検知。

```diff
--- 
+++ 
@@ -82,15 +82,13 @@
 /doctor
 setup checkup stays typable when
 disableBundledSkills
-is on, in Claude Code v2.1.205 and later. To hide it, set the
+is on. To hide it, set the
 DISABLE_DOCTOR_COMMAND
 environment variable or a
 skillOverrides
 entry of
 "doctor": "off"
-. Before v2.1.205,
-/doctor
-was a built-in command rather than a bundled skill.
+.
 Bundled skills are listed alongside built-in commands in the
 commands reference
 , marked
@@ -177,7 +175,7 @@
 at the repo root, or in the touched package directory in a monorepo, so later runs and other agents follow the same steps. At the repo root, the recorded skill replaces the bundled
 /verify
 .
-Claude edits the recorded file only when it steered a run wrong, such as a command that failed or a missing step, so you can commit the file without per-session diffs. Before v2.1.205, the bundled skill told Claude to fold in anything a run learned, which caused frequent merge conflicts.
+Claude edits the recorded file only when it steered a run wrong, such as a command that failed or a missing step, so you can commit the file without per-session diffs.
 ​
 Run your checks before each commit
 When a session starts with a skill named
@@ -387,6 +385,12 @@
 anthropic-skills:
 doesn’t load. See
 Names reserved for synced skills
+.
+Characters in the name
+: outside a plugin, a skill folder doesn’t load when its name has a character such as a zero-width space or
+<
+. See
+Characters a skill name can’t hold
 .
 Command files
 : a Markdown file in
@@ -1368,6 +1372,53 @@
 name
 field, Claude Code falls back to the plugin’s directory name.
 ​
+Characters a skill name can’t hold
+If a skill or custom command is missing from the
+/
+menu, or the menu doesn’t show a skill’s frontmatter
+name
+, check the name. Claude Code refuses a command name or a frontmatter
+name
+that contains characters such as these:
+A zero-width space or a control character
+A private-use or unassigned character, such as a glyph from an icon font
+A character that changes the direction of the text around it
+A blank other than one plain space between words, such as a no-break space, two spaces in a row, or a space at the start or end
+<
+or
+>
+A custom command or skill doesn’t load when Claude Code refuses its directory or file name. Rename that folder or file to remove the characters. A skill still loads when these characters are only in a plugin skill folder’s name or in its frontmatter
+name
+:
+Folder in a plugin’s
+skills/
+directory or its manifest’s
+skills
+paths
+: you don’t need to rename the folder. These characters become hyphens in the skill’s command name, so type the command with the hyphens.
+Frontmatter
+name
+: the
+/
+menu doesn’t show the
+name
+value and typing it doesn’t invoke the skill. Edit the
+name:
+line to remove the characters.
+To find out which name Claude Code refused, start it with
... (1440 more lines)
```

## 2026-10-12T04:16:04Z

実仕様ページに変更を検知。

```diff
--- 
+++ 
@@ -97,8 +97,50 @@
 Skill
 in the Purpose column.
 ​
+Check your setup with
+/doctor
+Run
+/doctor
+at the Claude Code prompt for a setup checkup that diagnoses issues and can fix them. Claude reports its findings first and asks for confirmation before changing anything. The checkup covers these areas:
+Installation health
+: duplicate or leftover installs,
+PATH
+problems, unparseable settings files, and whether a newer version is available on your
+release channel
+Extensions
+: unused skills, MCP servers, and plugins compared with their context cost, and slow
+hooks
+CLAUDE.md
+files
+: local
+CLAUDE.md
+files that duplicate checked-in ones, checked-in
+CLAUDE.md
+content Claude could derive from the codebase
+, and the always-loaded guidance that remains, which Claude offers to migrate into skills and nested
+CLAUDE.md
+files that load on demand
+Permissions
+: an offer to make
+auto mode
+your default permission mode and to
+pre-approve
+read-only commands that you frequently deny
+For read-only installation diagnostics without starting a session, run
+claude doctor
+in your terminal instead.
+To audit your instructions rather than your setup, run
+/doctor prompt-audit
+at the Claude Code prompt. Claude
+checks your
+CLAUDE.md
+files, skills, and other configuration
+for outdated or conflicting instructions instead of running the checkup. The
+prompt-audit
+subcommand requires Claude Code v2.1.283 or later.
+​
 Run and verify your app
-Three bundled skills work together to launch your app and confirm changes against the running app instead of just tests:
+Three bundled skills work together to launch your app and confirm changes against the running app instead of tests alone:
 Skill
 Purpose
 /run
@@ -134,7 +176,7 @@
 .claude/skills/verify/SKILL.md
 at the repo root, or in the touched package directory in a monorepo, so later runs and other agents follow the same steps. At the repo root, the recorded skill replaces the bundled
 /verify
-. This requires Claude Code v2.1.200 or later.
+.
 Claude edits the recorded file only when it steered a run wrong, such as a command that failed or a missing step, so you can commit the file without per-session diffs. Before v2.1.205, the bundled skill told Claude to fold in anything a run learned, which caused frequent merge conflicts.
 ​
 Run your checks before each commit
@@ -199,6 +241,15 @@
 managed-agents-onboard
 Walk through creating a new Managed Agent
 Earlier than v2.1.221
+managed-agents-onboard <url>
+Build the Managed Agent that the page at the URL describes, such as a page in the
+Managed Agents docs
+v2.1.290 or later
+managed-agents-onboard <quickstart-name>
+Build one of the Console’s quickstart templates, such as
+deep-researcher
+. If you give one word that isn’t a template name, Claude lists the valid names
+v2.1.290 or later
 prompt-audit
 Flag instructions written for older models in your prompts, skills, and tool descriptions and propose fixes as a diff
 v2.1.221 or later
@@ -373,6 +424,10 @@
... (1953 more lines)
```

## 2026-10-05T03:59:23Z

実仕様ページに変更を検知。

```diff
--- 
+++ 
@@ -136,6 +136,86 @@
 /verify
 . This requires Claude Code v2.1.200 or later.
 Claude edits the recorded file only when it steered a run wrong, such as a command that failed or a missing step, so you can commit the file without per-session diffs. Before v2.1.205, the bundled skill told Claude to fold in anything a run learned, which caused frequent merge conflicts.
+​
+Run your checks before each commit
+When a session starts with a skill named
+verify
+or
+simplify
+in place, Claude Code’s commit instructions tell Claude to run it right before each commit, except for changes to docs or tests. This requires Claude Code v2.1.286 or later. Claude gets that instruction when these conditions hold at the start of the session:
+Location
+: the skill loads from the enterprise, personal, project, or additional-directory
+location
+, or from a
+.claude/commands/
+file with that name. The recipe that
+/verify
+records at your repo root is a project skill, so it counts. The bundled
+/verify
+and
+/simplify
+, plugin skills, and skills from your claude.ai account don’t count.
+Invocation
+: Claude can invoke the skill. If you’ve
+stopped Claude from invoking it
+, for example with
+disable-model-invocation: true
+, Claude doesn’t get the instruction.
+Git instructions
+: you haven’t turned off
+includeGitInstructions
+. Turning it off removes this instruction together with the rest of the built-in commit and PR instructions.
+​
+Work on Claude API projects
+The bundled
+/claude-api
+skill loads
+Claude API
+and
+Managed Agents
+reference material for your project’s language. Claude also activates it automatically when your code imports
+anthropic
+or
+@anthropic-ai/sdk
+.
+To start one of the skill’s workflows, type a subcommand after the skill name at the Claude Code prompt, for example
+/claude-api migrate
+. The table lists what each subcommand does and the earliest Claude Code version that includes it.
+migrate
+and
+managed-agents-onboard
+predate v2.1.221, the oldest version the table tracks.
+Subcommand
+What it does
+Minimum version
+migrate
+Update your existing Claude API code to a newer model
+Earlier than v2.1.221
+upgrade
+Move your project’s Anthropic SDK dependency across a major version, currently the Python
+anthropic
+package from 0.x to 1.x
+v2.1.236 or later
+managed-agents-onboard
+Walk through creating a new Managed Agent
+Earlier than v2.1.221
+prompt-audit
+Flag instructions written for older models in your prompts, skills, and tool descriptions and propose fixes as a diff
+v2.1.221 or later
+cost-optimize
+Profile where your project’s Claude API spend goes and propose savings from options such as prompt caching, trimming unneeded input and output tokens, batch processing, effort, and model choice, one change at a time
+v2.1.247 or later
+build-eval
+Build an eval set for your Claude-powered app
+v2.1.259 or later
+hillclimb
+Iteratively improve your app against an existing eval
... (2088 more lines)
```

## 2026-09-28T03:34:28Z

実仕様ページに変更を検知。

```diff
--- 
+++ 
@@ -155,7 +155,9 @@
 SKILL.md
 file with two parts: YAML frontmatter between
 ---
-markers that tells Claude when to use the skill, and markdown content with the instructions Claude follows when the skill runs. The directory name becomes the command you type, and the
+markers that tells Claude when to use the skill, and markdown content with the instructions Claude follows when the skill runs. The directory name, or the frontmatter
+name
+when you set one, becomes the command you type, and the
 description
 helps Claude decide when to load the skill automatically.
 Save this to
@@ -238,6 +240,7 @@
 handle symlinks differently
 .
 Reserved name
+synced
 : don’t name a skill folder
 synced
 , in any capitalization. Claude Code uses
@@ -245,6 +248,15 @@
 for
 skills downloaded from claude.ai
 and skips a skill you author at that name in the enterprise, personal, and project locations.
+Reserved name
+anthropic-skills
+: outside a plugin, a skill folder or command file whose name is
+anthropic-skills
+or starts with
+anthropic-skills:
+doesn’t load. See
+Names reserved for synced skills
+.
 Command files
 : a Markdown file in
 .claude/commands/
@@ -279,6 +291,13 @@
 move the session with
 /cd
 on v2.1.246 or later, Claude Code adds the new directory’s project skills.
+In a session running in a linked
+git worktree
+, Claude Code searches parent directories only up to the worktree root. On Claude Code v2.1.277 or later, when the worktree checkout has no
+.claude/skills
+directory at its root, Claude Code loads the main checkout’s project skills instead. See
+What worktrees share with the main checkout
+.
 Skills in a
 .claude/skills/
 directory below where you started don’t load at startup. They load the first time Claude reads or edits a file in that subdirectory and stay available for the rest of the session. Until then they don’t appear in the
@@ -286,7 +305,7 @@
 menu and you can’t invoke them by name. To load them sooner, run
 /add-dir
 with the subdirectory’s path, which requires Claude Code v2.1.257 or later.
-When a nested skill shares a name with another skill, both stay available. With a
+When a nested skill’s directory name matches another skill’s name, both stay available. With a
 deploy
 skill at the repository root and another in
 apps/web/.claude/skills/
@@ -347,9 +366,13 @@
 and plugin settings.
 ​
 Resolve skills that share a name
-When two skills share a name, where each one came from decides which one
+When two skills share a directory or file name, where each one came from decides which one
 /name
-runs. The table covers the enterprise, personal, project, nested, plugin, and claude.ai locations, bundled skills, and command files:
+runs. For a name set by the frontmatter
+name
+field, see
+How a skill gets its command name
+. The table covers the enterprise, personal, project, nested, plugin, and claude.ai locations, bundled skills, and command files:
 Same name in
 Which one runs
 Two of enterprise, personal, and project
@@ -380,11 +403,9 @@
 A plugin skill and a skill at any of the locations above
 Both load, because plugin skills are namespaced as
 /plugin-name:skill-name
... (6880 more lines)
```

## 2026-09-21T03:15:50Z

実仕様ページに変更を検知。

```diff
--- 
+++ 
@@ -225,10 +225,9 @@
 is enabled, as
 /plugin-name:skill-name
 claude.ai account
-Skills you enable in your claude.ai settings
-Cowork and cloud sessions. See
+Skills enabled for your claude.ai account
+Cowork sessions, cloud sessions, and terminal sessions where you sign in with that account. See
 Skills synced from claude.ai
-for local sessions
 Skill folders also follow these rules:
 Symlinked folders
 : a
@@ -405,7 +404,7 @@
 ~/.claude/skills/
 on your machine, Claude Code reports that the skill was not found when a
 routine
-invokes it, because each routine run starts as a fresh remote session. To make a personal skill available in these sessions:
+invokes it, because each routine run starts as a fresh cloud session. To make a personal skill available in these sessions:
 For Cowork and cloud sessions, enable the skill for your claude.ai account.
 For cloud sessions, you can instead commit the skill to the repository’s
 .claude/skills/
@@ -420,11 +419,13 @@
 .
 ​
 Skills synced from claude.ai
-This section applies to you if you enabled skills for your claude.ai account. In Cowork and cloud sessions, Claude Code loads those skills without any setup on your machine. In any other session on your machine, Claude Code loads them only after you turn syncing on with
-CLAUDE_CODE_SYNC_SKILLS
-in a non-interactive run, as
+This section applies to you if you use Cowork or cloud sessions, or sign in to Claude Code in your terminal with a claude.ai account. In those sessions, Claude Code loads the skills enabled for your claude.ai account, with no setup on your part, as
 Where synced skills load
-describes.
+describes. Those skills include the ones you create or turn on in your claude.ai settings, skills your organization provides there, and Anthropic’s built-in skills such as
+pdf
+and
+xlsx
+.
 Claude Code downloads a synced skill from your account rather than reading a file you wrote on the machine where the session runs, so it applies rules to synced skills that don’t apply to the skills you store in the
 skills locations
 .
@@ -433,47 +434,68 @@
 In a Cowork or cloud session, Claude Code loads the skills enabled for your claude.ai account, and
 Skills in Cowork and cloud sessions
 says how to choose which skills those sessions get.
-In any other session on your machine, Claude Code loads them only after you download them once in a non-interactive run:
-1
-Enable the skills for your claude.ai account
-Enable each skill you want for your claude.ai account, as
-Skills in Cowork and cloud sessions
-describes. Claude Code downloads only the skills you enabled, and it needs your claude.ai sign-in to download them.
-2
-Run Claude Code in non-interactive mode with syncing turned on
-Claude Code downloads synced skills only when you run it in
-non-interactive mode
-with the
--p
-flag and set
+In your terminal, Claude Code syncs those skills in sessions where you sign in with your claude.ai account. When the session starts, Claude Code downloads your account’s skills into
+~/.claude/skills/synced/
+in the background, then checks claude.ai for changes about every 10 minutes while the session runs. When a check finds that a skill was added, edited, or turned off on claude.ai, Claude Code adds, updates, or removes it in the running session without a restart. Syncing in terminal sessions requires Claude Code v2.1.273 or later.
+The sync never delays startup, because Claude waits for a skill’s download only when it invokes that skill. A short
+non-interactive
+run can therefore finish before a newly added skill downloads, in which case a later session downloads it. To make a non-interactive run download your skills and wait for the list before it answers the prompt, set
 CLAUDE_CODE_SYNC_SKILLS
 to
 1
-. The prompt you pass doesn’t affect the download.
-CLAUDE_CODE_SYNC_SKILLS
-=
-1
-claude
--p
-"List the skills you have available"
-Claude Code downloads the skills into
-~/.claude/skills/synced/
-, answers the prompt, and exits like any other non-interactive run. The downloaded skills stay on disk after it exits, so you don’t need to keep the run open. Claude Code downloads skills only during a run with
-CLAUDE_CODE_SYNC_SKILLS
-set, so after you enable or change a skill on claude.ai, run the command again. To change how long the run waits for the sync before it answers the prompt, set
... (2084 more lines)
```

## 2026-09-14T03:19:14Z

実仕様ページに変更を検知。

```diff
--- 
+++ 
@@ -77,9 +77,7 @@
 are enabled.
 To turn bundled skills off, use the
 disableBundledSkills
-setting, which disables every bundled skill except
-/doctor
-.
+setting.
 The
 /doctor
 setup checkup stays typable when
@@ -191,115 +189,79 @@
 /summarize-changes
 Either way, Claude should respond with a short summary of your edit and a list of risks.
 ​
-Where skills live
-Where you store a skill determines who can use it:
+Choose where skills load
+Where you save a skill decides which sessions load it. Save it under your home directory to get it in every project, commit it to a repository to share it with everyone who works there, or distribute it through a plugin or managed settings to reach a whole team.
 Location
 Path
-Applies to
+Loads in
 Enterprise
-See
-managed settings
-All users in your organization
+.claude/skills/<skill-name>/SKILL.md
+in the
+managed settings directory
+All users on machines where your organization deploys it
 Personal
 ~/.claude/skills/<skill-name>/SKILL.md
-All your projects
+All your projects on this machine, but not
+Cowork or cloud sessions
 Project
 .claude/skills/<skill-name>/SKILL.md
-This project only
+Sessions in this repository. Commit it so your team gets it too
+Nested
+<subdir>/.claude/skills/<skill-name>/SKILL.md
+Sessions started in or below
+<subdir>
+. A session started above it loads the skill once Claude works on files there. See
+monorepos and subdirectories
+Additional directory
+.claude/skills/<skill-name>/SKILL.md
+in a directory you pass with
+--add-dir
+That session. See
+directories outside the project
 Plugin
 <plugin>/skills/<skill-name>/SKILL.md
-Where plugin is enabled
-When skills share the same name, Claude Code resolves the conflict by source:
-Across levels, enterprise overrides personal, and personal overrides project.
-For example, with a
-deploy
-skill in both
-~/.claude/skills/
-and your project’s
-.claude/skills/
-,
-/deploy
-runs the personal one.
-A skill at any of these levels also overrides a bundled skill with the same name, but not the bundled skill’s aliases.
-For example, a
-code-review
-skill in your project’s
-.claude/skills/
-replaces the bundled
-/code-review
-, and typing the bundled alias
-/review
-never runs your skill.
-Plugin skills use a
-plugin-name:skill-name
... (2897 more lines)
```

## 2026-09-07T02:49:42Z

実仕様ページに変更を検知。

```diff
--- 
+++ 
@@ -348,11 +348,14 @@
 on v2.1.246 or later, Claude Code adds the new directory’s project skills.
 Skills in nested
 .claude/skills/
-directories below your starting directory aren’t loaded at startup. They load the first time Claude reads or edits a file inside that subdirectory, and stay available for the rest of the session. For example, after Claude edits a file under
+directories below your starting directory don’t load at startup. They load the first time Claude reads or edits a file in the subdirectory that contains them, and stay available for the rest of the session. For example, after Claude edits a file under
 packages/frontend/
 , skills in
 packages/frontend/.claude/skills/
-become available. Until then, those skills don’t appear in autocomplete and can’t be invoked by name.
+become available. Until then, those skills don’t appear in autocomplete, and you can’t invoke them by name.
+To load a subdirectory’s skills before Claude reads or edits a file there, run
+/add-dir
+with that subdirectory’s path. This requires Claude Code v2.1.257 or later.
 Files in
 .claude/commands/
 support the same
@@ -1066,23 +1069,19 @@
 already carried it.
 In
 non-interactive sessions
-, Claude Code doesn’t reserve the names
+, the names
 help
 and
 feedback
-for their terminal-only built-in commands, so a plugin skill with one of those names keeps its bare command there. Claude Code still reserves the name of every other terminal-only built-in, such as
+aren’t reserved for their terminal-only built-in commands, so a plugin skill with one of those names keeps its bare command there. Every other terminal-only built-in’s name, such as
 /login
-, even though the command can’t run in those sessions. In those sessions Claude Code also skips a synced skill named
+, stays reserved even though the command can’t run in those sessions. A synced skill named
 help
 or
 feedback
-, because it
+is still skipped there, because Claude Code
 skips a synced skill
-whose name matches any built-in command whether or not that command can run. From v2.1.216 through v2.1.220,
-help
-and
-feedback
-were reserved too, so a plugin skill with one of those names was invocable only by its namespaced command in non-interactive sessions.
+whose name matches any built-in command whether or not that command can run.
 For a plugin-root
 SKILL.md
 , there is no skill directory to take the name from, so
@@ -1577,7 +1576,9 @@
 , regardless of this setting.
 How Claude Code handles the body of a synced skill
 says what Claude receives in place of the command in each kind of session.
-To request deeper reasoning when
+To request deeper reasoning when a skill runs, include
+ultrathink
+anywhere 
 
 ## Source (settings): https://docs.claude.com/en/docs/claude-code/settings
 
@@ -1963,6 +1964,8 @@
 --effort
 for
 effortLevel
+and
+modelSettings
 .
 An environment variable
 : export the key’s paired variable before you run
@@ -1977,21 +1980,22 @@
 lists its per-session overrides and which one takes precedence, so check the entry for the key you want to change.
 Commands you run inside a session mostly save your choice:
 /config
-writes to your settings files, and
+writes to your settings files,
 /model
-and
+saves the value as your default for new sessions, and
 /effort
-save the value as your default for new sessions. Pressing
+on your machine saves the level as your default for the model you’re using.
... (1733 more lines)
```

## 2026-08-31T03:32:29Z

実仕様ページに変更を検知。

```diff
--- 
+++ 
@@ -70,7 +70,12 @@
 followed by the skill name. Claude invokes some bundled skills automatically when relevant; others, including
 /verify
 , run only when you invoke them, which keeps you in control of when these longer-running checks spend time and tokens.
-Bundled skills are available in every session. To turn them off, use the
+Most bundled skills are available in every session. A few depend on a specific feature:
+/workflow-authoring
+, for example, is available only when
+dynamic workflows
+are enabled.
+To turn bundled skills off, use the
 disableBundledSkills
 setting, which disables every bundled skill except
 /doctor
@@ -337,7 +342,10 @@
 --add-dir
 . Claude Code reads
 .claude/skills/
-inside each added directory alongside the project skills.
+inside each added directory alongside the project skills. When you
+move the session with
+/cd
+on v2.1.246 or later, Claude Code adds the new directory’s project skills.
 Skills in nested
 .claude/skills/
 directories below your starting directory aren’t loaded at startup. They load the first time Claude reads or edits a file inside that subdirectory, and stay available for the rest of the session. For example, after Claude edits a file under
@@ -368,24 +376,76 @@
 .claude/skills/
 and
 .claude/commands/
-from each added directory automatically. This exception applies only to
+from each added directory automatically. This exception applies to
 --add-dir
-and
+,
 /add-dir
-. The
+, and directories the Agent SDK adds through
+additionalDirectories
+in TypeScript or
+add_dirs
+in Python, which the SDK passes to Claude Code as
+--add-dir
+.
+The
 permissions.additionalDirectories
 setting in
 settings.json
-grants file access only and doesn’t load skills, commands, or subagents. See
+grants file access only and doesn’t load skills, commands, or subagents, even though the TypeScript option has the same name. See
 Live change detection
 for how skill edits are picked up during a session.
-Subagents follow the same exception: when you add a directory, Claude Code loads its
+Claude Code loads skills, commands, and subagents from an added directory only when the
+project
+setting source
+is enabled, which is the default. If you pass
+--setting-sources
+on the CLI, or set
+settingSources
+or
+setting_sources
+explicitly in the SDK, include
+project
+in the list. In
+--safe-mode
+, Claude Code loads none of the three. A
+strictPluginOnlyCustomization
+managed policy and
+bare mode
+treat the three differently:
+Skills
+in
+.claude/skills/
+: a policy that locks skills turns them off. Bare mode still loads them.
+Commands
+in
+.claude/commands/
... (3840 more lines)
```

## 2026-08-24T01:06:20Z

実仕様ページに変更を検知。

```diff
--- 
+++ 
@@ -108,11 +108,6 @@
 and
 /verify
 how to build and launch your project
-All three skills require Claude Code v2.1.145 or later. Check your version with
-claude --version
-or the
-/status
-command.
 /run
 and
 /verify
@@ -350,23 +345,6 @@
 , skills in
 packages/frontend/.claude/skills/
 become available. Until then, those skills don’t appear in autocomplete and can’t be invoked by name.
-Each skill is a directory with
-SKILL.md
-as the entrypoint:
-my-skill/
-├── SKILL.md           # Main instructions (required)
-├── template.md        # Template for Claude to fill in
-├── examples/
-│   └── sample.md      # Example output showing expected format
-└── scripts/
-└── validate.sh    # Script Claude can execute
-The
-SKILL.md
-contains the main instructions and is required. Other files are optional and let you build more powerful skills: templates for Claude to fill in, example outputs showing the expected format, scripts Claude can execute, or detailed reference documentation. Reference these files from your
-SKILL.md
-so Claude knows what they contain and when to load them. See
-Add supporting files
-for more details.
 Files in
 .claude/commands/
 support the same
@@ -375,7 +353,9 @@
 name
 and
 paths
-, which Claude Code ignores in a command file. You invoke a command file by its file name. Skills are recommended since they support additional features like supporting files.
+, which Claude Code ignores in a command file. You invoke a command file by its file name. Skills are recommended since they support additional features like
+supporting files
+.
 ​
 Skills from additional directories
 The
@@ -396,10 +376,14 @@
 permissions.additionalDirectories
 setting in
 settings.json
-grants file access only and doesn’t load skills or commands. See
+grants file access only and doesn’t load skills, commands, or subagents. See
 Live change detection
 for how skill edits are picked up during a session.
-Other
+Subagents follow the same exception: when you add a directory, Claude Code loads its
+.claude/agents/
+folder too. It doesn’t watch that folder, or the added directory’s
+.claude/commands/
+, so after you add or edit a subagent or command file there, restart the session to load the change. Other
 .claude/
 configuration such as output styles is not loaded from additional directories. See the
 exceptions table
@@ -559,6 +543,66 @@
 disableSkillShellExecution
 is on.
 ​
+Remove a skill
+How you remove a skill depends on where it came from:
+Personal or project skill
+: delete the skill’s directory,
+~/.claude/skills/<skill-name>/
+or
+.claude/skills/<skill-name>/
+. Claude Code
+drops it from
+/skills
... (4779 more lines)
```

## 2026-08-17T01:05:13Z

実仕様ページに変更を検知。

```diff
--- 
+++ 
@@ -69,13 +69,7 @@
 /
 followed by the skill name. Claude invokes some bundled skills automatically when relevant; others, including
 /verify
-and
-/code-review
-, run only when you invoke them, which keeps you in control of when these longer-running checks spend time and tokens. Before v2.1.215, Claude could also run
-/verify
-and
-/code-review
-on its own.
+, run only when you invoke them, which keeps you in control of when these longer-running checks spend time and tokens.
 Bundled skills are available in every session. To turn them off, use the
 disableBundledSkills
 setting, which disables every bundled skill except
@@ -215,17 +209,59 @@
 Plugin
 <plugin>/skills/<skill-name>/SKILL.md
 Where plugin is enabled
-When skills share the same name across levels, enterprise overrides personal, and personal overrides project. A skill at any of these levels also overrides a bundled skill with the same name. For example, a
+When skills share the same name, Claude Code resolves the conflict by source:
+Across levels, enterprise overrides personal, and personal overrides project.
+For example, with a
+deploy
+skill in both
+~/.claude/skills/
+and your project’s
+.claude/skills/
+,
+/deploy
+runs the personal one.
+A skill at any of these levels also overrides a bundled skill with the same name, but not the bundled skill’s aliases.
+For example, a
 code-review
 skill in your project’s
 .claude/skills/
 replaces the bundled
 /code-review
-. Plugin skills use a
+, and typing the bundled alias
+/review
+never runs your skill.
+Plugin skills use a
 plugin-name:skill-name
-namespace, so they cannot conflict with other levels. If you have files in
+namespace, so they can’t conflict with other levels.
+For example,
+my-plugin/skills/deploy/SKILL.md
+becomes
+/my-plugin:deploy
+and loads alongside a
+deploy
+skill in your project’s
+.claude/skills/
+.
+If you have files in
 .claude/commands/
 , those work the same way, but if a skill and a command share the same name, the skill takes precedence.
+For example, with both
+.claude/commands/deploy.md
+and
+.claude/skills/deploy/SKILL.md
+,
+/deploy
+runs the skill.
+A skill or command from any of these sources overrides a skill
+synced from your claude.ai account
+with the same name.
+For example, with a
+deploy
+skill enabled on claude.ai and another in your project’s
+.claude/skills/
+,
+/deploy
+runs the project one.
 Skills also load from nested
 .claude/skills/
 directories below your working directory. When Claude reads or edits a file in a subdirectory, skills from that subdirectory’s
... (4423 more lines)
```

## 2026-08-10T01:27:37Z

実仕様ページに変更を検知。

```diff
--- 
+++ 
@@ -47,7 +47,9 @@
 subagent execution
 , and
 dynamic context injection
-.
+. See
+Using skill frontmatter outside Claude Code
+for which frontmatter fields are part of the standard and which are Claude Code extensions.
 ​
 Bundled skills
 Claude Code includes a set of bundled skills, such as
@@ -65,8 +67,7 @@
 . Bundled skills are prompt-based: they give Claude detailed instructions and let it orchestrate the work using its tools. Most built-in commands instead execute fixed logic directly.
 You invoke a bundled skill the same way as any other skill, by typing
 /
-followed by the skill name. Claude invokes some bundled skills automatically when relevant; others,
-including
+followed by the skill name. Claude invokes some bundled skills automatically when relevant; others, including
 /verify
 and
 /code-review
@@ -323,7 +324,7 @@
 for more details.
 Files in
 .claude/commands/
-still work and support the same
+support the same
 frontmatter
 . Skills are recommended since they support additional features like supporting files.
 ​
@@ -443,11 +444,6 @@
 1. Run the test suite
 2. Build the application
 3. Push to the deployment target
-Your
-SKILL.md
-can contain anything, but thinking through how you want the skill invoked (by you, by Claude, or both) and where you want it to run (inline or in a subagent) helps guide what to include. For complex skills, you can also
-add supporting files
-to keep the main skill focused.
 Keep the body itself concise. Once a skill loads, its content
 stays in context across turns
 , so every line is a recurring token cost. State what to do rather than narrating how or why, and apply the same conciseness test you would for
@@ -540,8 +536,7 @@
 /name
 . Also prevents the skill from being
 preloaded into subagents
-.
-As of v2.1.196, also prevents the skill from running when a
+. As of v2.1.196, also prevents the skill from running when a
 scheduled task
 fires with the skill as its prompt. Default:
 false
@@ -575,7 +570,13 @@
 inherit
 to keep the active model. A value excluded by your organization’s
 availableModels
-allowlist is not used and the session keeps its current model.
+allowlist is not used and the session keeps its current model. With
+context: fork
+, the value sets the
+forked subagent’s model
+instead, and an excluded value follows the
+same rules as a subagent model override
+.
 effort
 No
 Effort level
@@ -612,8 +613,7 @@
 running it in the background
 . Default:
 true
-.
-Requires Claude Code v2.1.218 or later.
+. Requires Claude Code v2.1.218 or later.
 hooks
 No
 Hooks scoped to this skill’s lifecycle. See
@@ -641,6 +641,67 @@
... (3690 more lines)
```

## 2026-08-03T02:33:54Z

実仕様ページに変更を検知。

```diff
--- 
+++ 
@@ -136,6 +136,13 @@
 , and any other agent in the repo follow the recorded recipe instead of rediscovering it. Run
 /run-skill-generator
 once per project, and again if the build or launch process changes.
+/verify
+can also record its own recipe. When it has to build and drive your app without a recorded recipe, it writes what worked to
+.claude/skills/verify/SKILL.md
+at the repo root, or in the touched package directory in a monorepo, so later runs and other agents follow the same steps. At the repo root, the recorded skill replaces the bundled
+/verify
+. This requires Claude Code v2.1.200 or later.
+Claude edits the recorded file only when it steered a run wrong, such as a command that failed or a missing step, so you can commit the file without per-session diffs. Before v2.1.205, the bundled skill told Claude to fold in anything a run learned, which caused frequent merge conflicts.
 ​
 Getting started
 ​
@@ -257,7 +264,7 @@
 , this requires accepting the workspace trust dialog first.
 ​
 Live change detection
-Claude Code watches skill directories for file changes. Adding, editing, or removing a skill under
+Claude Code watches skill directories for file changes. When you add, edit, or remove a skill under
 ~/.claude/skills/
 , the project
 .claude/skills/
@@ -265,7 +272,7 @@
 .claude/skills/
 inside an
 --add-dir
-directory takes effect within the current session without restarting. Creating a top-level skills directory that did not exist when the session started requires restarting Claude Code so the new directory can be watched.
+directory, Claude Code picks up the change within the current session, without a restart. If you create a top-level skills directory that didn’t exist when the session started, restart Claude Code so it can watch the new directory.
 Live change detection covers
 SKILL.md
 text only. For a skill folder that is also a
@@ -282,16 +289,21 @@
 /reload-plugins
 to take effect.
 ​
-Automatic discovery from parent and nested directories
+Discovery from parent and nested directories
 Project skills load from
 .claude/skills/
-in your starting directory and in every parent directory up to the repository root, so starting Claude in a subdirectory still picks up skills defined at the root. When you work with files in subdirectories below your starting directory, Claude Code also discovers skills from nested
+in the directory where you start Claude Code and in every parent directory up to the repository root. Starting Claude in a subdirectory still picks up skills defined at the root. To load skills from a directory outside that path at startup, pass it with
+--add-dir
+. Claude Code reads
 .claude/skills/
-directories on demand. For example, if you’re editing a file in
+inside each added directory alongside the project skills.
+Skills in nested
+.claude/skills/
+directories below your starting directory aren’t loaded at startup. They load the first time Claude reads or edits a file inside that subdirectory, and stay available for the rest of the session. For example, after Claude edits a file under
 packages/frontend/
-, Claude Code also looks for skills in
+, skills in
 packages/frontend/.claude/skills/
-. This supports monorepo setups where packages have their own skills.
+become available. Until then, those skills don’t appear in autocomplete and can’t be invoked by name.
 Each skill is a directory with
 SKILL.md
 as the entrypoint:
@@ -1878,62 +1890,7 @@
 =
 f
 '''<!DOCTYPE html>
-<html><head>
-<meta charset="utf-8"><title>Codebase Explorer</title>
-<style>
-body
-{{
-font: 14px/1.5 system-ui, sans-serif; margin: 0; background: #1a1a2e; color: #eee;
-}}
-.container
-{{
-display: flex; height: 100vh;
-}}
-.sidebar
-{{
-width: 280px; background: #252542; padding: 20px; border-right: 1px solid #3d3d5c; overflow-y: auto; flex-shrink: 0;
-}}
... (1004 more lines)
```

## 2026-07-27T02:40:22Z

実仕様ページに変更を検知。

```diff
--- 
+++ 
@@ -50,9 +50,7 @@
 .
 ​
 Bundled skills
-Claude Code includes a set of bundled skills that are available in every session unless disabled with the
-disableBundledSkills
-setting, including
+Claude Code includes a set of bundled skills, such as
 /doctor
 ,
 /code-review
@@ -64,14 +62,29 @@
 /loop
 , and
 /claude-api
-. Unlike most built-in commands, which execute fixed logic directly, bundled skills are prompt-based: they give Claude detailed instructions and let it orchestrate the work using its tools. You invoke them the same way as any other skill, by typing
+. Bundled skills are prompt-based: they give Claude detailed instructions and let it orchestrate the work using its tools. Most built-in commands instead execute fixed logic directly.
+You invoke a bundled skill the same way as any other skill, by typing
 /
-followed by the skill name.
+followed by the skill name. Claude invokes some bundled skills automatically when relevant; others,
+including
+/verify
+and
+/code-review
+, run only when you invoke them, which keeps you in control of when these longer-running checks spend time and tokens. Before v2.1.215, Claude could also run
+/verify
+and
+/code-review
+on its own.
+Bundled skills are available in every session. To turn them off, use the
+disableBundledSkills
+setting, which disables every bundled skill except
+/doctor
+.
 The
 /doctor
-setup checkup is the one exception to
+setup checkup stays typable when
 disableBundledSkills
-in Claude Code v2.1.205 and later: it stays typable when the setting is on. To hide it, set the
+is on, in Claude Code v2.1.205 and later. To hide it, set the
 DISABLE_DOCTOR_COMMAND
 environment variable or a
 skillOverrides
@@ -453,6 +466,27 @@
 All fields are optional. Only
 description
 is recommended so Claude knows when to use the skill.
+Boolean fields accept
+yes
+,
+no
+,
+on
+,
+off
+,
+1
+, and
+0
+in any letter case, in addition to
+true
+and
+false
+. Before v2.1.218, Claude Code recognized only
+true
+and
+false
+.
 Field
 Required
 Description
@@ -460,7 +494,7 @@
 No
 Display name shown in skill listings. Defaults to the directory name. See
 How a skill gets its command name
-for how this differs from the name you type to invoke the skill.
... (2301 more lines)
```

## 2026-07-20T02:43:21Z

実仕様ページに変更を検知。

```diff
--- 
+++ 
@@ -100,7 +100,11 @@
 and
 /verify
 how to build and launch your project
-All three skills require Claude Code v2.1.145 or later.
+All three skills require Claude Code v2.1.145 or later. Check your version with
+claude --version
+or the
+/status
+command.
 /run
 and
 /verify
@@ -331,6 +335,35 @@
 Load from additional directories
 .
 ​
+Skills in Cowork and cloud sessions
+Cowork
+sessions and
+cloud sessions
+, including
+routines
+, don’t read
+~/.claude/skills/
+on your machine. Both interactive and scheduled Cowork sessions load the skills enabled for your claude.ai account, synced at session start; manage them from
+Customize
+in the Desktop app sidebar or from the skills settings on claude.ai. Cloud sessions additionally load project skills committed to the cloned repository’s
+.claude/skills/
+.
+If a skill exists only in
+~/.claude/skills/
+on your machine, Claude Code reports that the skill was not found when a
+routine
+invokes it, because each routine run starts as a fresh remote session. To make a personal skill available in these sessions:
+For Cowork and cloud sessions, enable the skill for your claude.ai account.
+For cloud sessions, you can instead commit the skill to the repository’s
+.claude/skills/
+, or ship it in a plugin declared in the repository’s
+.claude/settings.json
+. Repo-declared plugins
+install at session start
+; plugins enabled only in your user settings don’t transfer.
+Desktop scheduled tasks
+are different: they run locally on your machine and load skills from the same locations as any other local session.
+​
 Configure skills
 Skills are configured through YAML frontmatter at the top of
 SKILL.md
@@ -361,7 +394,11 @@
 /skill-name
 rather than letting Claude decide when to run them. Add
 disable-model-invocation: true
-to prevent Claude from triggering it automatically.
+to prevent Claude from triggering it automatically. The example below adds
+context: fork
+, which runs the skill in its own subagent context; see
+Run skills in a subagent
+.
 ---
 name
 :
@@ -474,7 +511,9 @@
 .
 allowed-tools
 No
-Tools Claude can use without asking permission when this skill is active. Accepts a space- or comma-separated string, or a YAML list.
+Tools Claude can use without asking permission during the turn that invokes this skill. The grant clears when you send your next message. Accepts a space- or comma-separated string, or a YAML list. See
+Pre-approve tools for a skill
+.
 disallowed-tools
 No
 Tools removed from Claude’s available pool while this skill is active. Use for autonomous skills that should never call certain tools, such as
@@ -507,7 +546,9 @@
 No
 Set to
 fork
-to run in a forked subagent context.
... (3206 more lines)
```

## 2026-07-13T02:32:50Z

実仕様ページに変更を検知。

```diff
--- 
+++ 
@@ -53,6 +53,8 @@
 Claude Code includes a set of bundled skills that are available in every session unless disabled with the
 disableBundledSkills
 setting, including
+/doctor
+,
 /code-review
 ,
 /batch
@@ -65,6 +67,19 @@
 . Unlike most built-in commands, which execute fixed logic directly, bundled skills are prompt-based: they give Claude detailed instructions and let it orchestrate the work using its tools. You invoke them the same way as any other skill, by typing
 /
 followed by the skill name.
+The
+/doctor
+setup checkup is the one exception to
+disableBundledSkills
+in Claude Code v2.1.205 and later: it stays typable when the setting is on. To hide it, set the
+DISABLE_DOCTOR_COMMAND
+environment variable or a
+skillOverrides
+entry of
+"doctor": "off"
+. Before v2.1.205,
+/doctor
+was a built-in command rather than a bundled skill.
 Bundled skills are listed alongside built-in commands in the
 commands reference
 , marked
@@ -206,6 +221,7 @@
 runs the project-root skill. Type the qualified name
 /apps/web:deploy
 to run the nested variant explicitly.
+When you or Claude invoke the unqualified name, the project-root skill loads, and Claude Code appends a list of the directory-qualified variants to its content with an instruction to also invoke any variant whose directory holds the files Claude is working on. A nested skill therefore still applies to work in its directory when only the unqualified name is invoked. Requires Claude Code v2.1.203 or later.
 A
 <skill-name>
 entry in the enterprise, personal, or project locations can be a symlink to a directory elsewhere on disk. Claude Code follows the symlink and reads
@@ -782,6 +798,9 @@
 When you or Claude invoke a skill, the rendered
 SKILL.md
 content enters the conversation as a single message and stays there for the rest of the session. Claude Code does not re-read the skill file on later turns, so write guidance that should apply throughout a task as standing instructions rather than one-time steps.
+When Claude re-invokes a skill whose rendered content is identical to the copy already in context, Claude Code adds a short note that the skill is already loaded rather than a second copy of the content. When the rendered content differs, because the arguments changed or a
+dynamic context
+command produced new output, Claude Code appends the full content again. Before v2.1.202, every re-invocation appended another full copy of the skill’s instructions.
 Auto-compaction
 carries invoked skills forward within a token budget. When the conversation is summarized to free context, Claude Code re-attaches the most recent invocation of each skill after the summary, keeping the first 5,000 tokens of each. Re-attached skills share a combined budget of 25,000 tokens. Claude Code fills this budget starting from the most recently invoked skill, so older skills can be dropped entirely after compaction if you have invoked many in one session.
 If a skill seems to stop influencing behavior after the first response, the content is usually still present and the model is choosing other tools or approaches. Strengthen the skill’s
@@ -1957,14 +1976,15 @@
 if you only want manual invocation
 ​
 Skill descriptions are cut short
-Skill descriptions are loaded into context so Claude knows what’s available. All skill names are always included, but if you have many skills, descriptions are shortened to fit the character budget, which can strip the keywords Claude needs to match your request. The budget scales at 1% of the model’s context window. When it overflows, descriptions for the skills you invoke least are dropped first, so the skills you actually use keep their full text. Run
+Claude Code loads a listing of skill names and descriptions into context so Claude knows what’s available. The listing always contains every skill name, but if you have many skills, Claude Code shortens descriptions to fit the listing’s character budget, which can strip the keywords Claude needs to match your request. The budget scales at 1% of the model’s context window. When the listing overflows, Claude Code drops descriptions starting with the skills you invoke least, so the skills you use most keep their full text.
+Run
 /doctor
-to see how many skill descriptions are being shortened or dropped and which skills are affected.
-As of v2.1.196, the Skills row in
+for an estimate of the listing’s context cost and its biggest contributors. When the listing exceeds its budget, Claude Code also writes a warning to the debug log, visible with
+--debug
+.
+The Skills row in
 /context
-reports the size of the listing after the budget is applied, so it matches what the model receives. Earlier versions counted the full text of every description, so the row could show a value several times larger than the budget
-/doctor
-reports.
+reports the size of the listing after the budget is applied, so it matches what the model receives. Before v2.1.196, the row counted the full text of every description and could show a value several times larger than the configured budget.
 To raise the budget, set the
 skillListingBudgetFraction
 setting (e.g.
@@ -2003,16 +2023,7 @@
 Permissions
 : control tool and skill access
 Claude Tag skills
-: project skills committed to a repo also load when that repo is used in a Claude Tag channel
-Was this page helpful?
-Yes
-No
-Reference
... (1239 more lines)
```

## 2026-07-06T03:50:24Z

実仕様ページに変更を検知。

```diff
--- 
+++ 
@@ -1,24 +1,15094 @@
+# YAML Spec Cache
+
+fetcher: scripts/build-yaml-spec-cache.py
+
+## Source (skills): https://docs.claude.com/en/docs/claude-code/skills
+
+Extend Claude with skills - Claude Code Docs
+Documentation Index
+Fetch the complete documentation index at:
+/docs/llms.txt
+Use this file to discover all available pages before exploring further.
+Skip to main content
+Skills extend what Claude can do. Create a
+SKILL.md
+file with instructions, and Claude adds it to its toolkit. Claude uses skills when relevant, or you can invoke one directly with
+/skill-name
+.
+Create a skill when you keep pasting the same instructions, checklist, or multi-step procedure into chat, or when a section of CLAUDE.md has grown into a procedure rather than a fact. Unlike CLAUDE.md content, a skill’s body loads only when it’s used, so long reference material costs almost nothing until you need it.
+For built-in commands like
+/help
+and
+/compact
+, and bundled skills like
+/debug
+and
+/code-review
+, see the
+commands reference
+.
+Custom commands have been merged into skills.
+A file at
+.claude/commands/deploy.md
+and a skill at
+.claude/skills/deploy/SKILL.md
+both create
+/deploy
+and work the same way. Your existing
+.claude/commands/
+files keep working. Skills add optional features: a directory for supporting files, frontmatter to
+control whether you or Claude invokes them
+, and the ability for Claude to load them automatically when relevant.
+Claude Code skills follow the
+Agent Skills
+open standard, which works across multiple AI tools. Claude Code extends the standard with additional features like
+invocation control
+,
+subagent execution
+, and
+dynamic context injection
+.
+​
+Bundled skills
+Claude Code includes a set of bundled skills that are available in every session unless disabled with the
+disableBundledSkills
+setting, including
+/code-review
+,
+/batch
+,
+/debug
+,
+/loop
+, and
+/claude-api
+. Unlike most built-in commands, which execute fixed logic directly, bundled skills are prompt-based: they give Claude detailed instructions and let it orchestrate the work using its tools. You invoke them the same way as any other skill, by typing
+/
+followed by the skill name.
+Bundled skills are listed alongside built-in commands in the
+commands reference
+, marked
+Skill
+in the Purpose column.
+​
+Run and verify your app
+Three bundled skills work together to launch your app and confirm changes against the running app instead of just tests:
+Skill
+Purpose
... (15032 more lines)
```

