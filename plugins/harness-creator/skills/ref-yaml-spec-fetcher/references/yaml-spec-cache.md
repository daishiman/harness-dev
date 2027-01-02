# YAML Spec Cache

last_fetched: 2026-12-28T04:44:30Z
fetcher: scripts/build-yaml-spec-cache.py

## Source (skills): https://docs.claude.com/en/docs/claude-code/skills

Extend Claude with skills - Claude Code Docs
#### Documentation Index
Fetch the complete documentation index at:
/docs/llms.txt
Use this file to discover all available pages before exploring further.
Skip to main content
Assistant
Responses are generated using AI and may contain mistakes.
Skills extend what Claude can do. Create a
SKILL.md
file with instructions, and Claude adds it to its toolkit. Claude uses skills when relevant, or you can invoke one directly with
/skill-name
.
Create a skill when you keep pasting the same instructions, checklist, or multi-step procedure into chat, or when a section of CLAUDE.md has grown into a procedure rather than a fact. Unlike CLAUDE.md content, a skill’s body loads only when it’s used, so long reference material costs almost nothing until you need it.
For built-in commands like
/help
and
/compact
, and bundled skills like
/debug
and
/code-review
, see the
commands reference
.
Custom commands have been merged into skills.
Your existing
.claude/commands/
files keep working. Claude can invoke them without you typing the command. Edit a command to stop Claude from invoking it on its own, or convert a command that needs more than one file to a skill:
Stop Claude from invoking a command on its own
: add
disable-model-invocation: true
to the command file’s
frontmatter
Add
supporting files
such as scripts
: convert the command to a skill. For example, move
.claude/commands/deploy.md
to
.claude/skills/deploy/SKILL.md
. The
folder name becomes the command
, so you still type
/deploy
.
Claude Code skills follow the
Agent Skills
open standard, which works across multiple AI tools. Claude Code extends the standard with additional features like
invocation control
,
subagent execution
, and
dynamic context injection
. See
Using skill frontmatter outside Claude Code
for which frontmatter fields are part of the standard and which are Claude Code extensions.
#### Bundled skills
Claude Code includes a set of bundled skills, such as
/doctor
,
/code-review
,
/batch
,
/debug
,
/loop
, and
/claude-api
. Bundled skills are prompt-based: they give Claude detailed instructions and let it orchestrate the work using its tools. Most built-in commands instead execute fixed logic directly.
You invoke a bundled skill by typing
/
followed by the skill name. Claude invokes some bundled skills automatically when relevant.
Most bundled skills are available in every session. A few depend on a specific feature:
/workflow-authoring
, for example, is available only when
dynamic workflows
are enabled.
To turn bundled skills off, use the
disableBundledSkills
setting.
The
/doctor
setup checkup stays typable when
disableBundledSkills
is on. To hide it, set the
DISABLE_DOCTOR_COMMAND
environment variable or a
skillOverrides
entry of
"doctor": "off"
.
Bundled skills are listed alongside built-in commands in the
commands reference
, marked
Skill
in the Purpose column.
##### Check your setup with /doctor
Run
/doctor
at the Claude Code prompt for a setup checkup that diagnoses issues and can fix them. Claude reports its findings first and asks for confirmation before changing anything. The checkup covers these areas:
Installation health
: duplicate or leftover installs,
PATH
problems, unparseable settings files, and whether a newer version is available on your
release channel
Extensions
: unused skills, MCP servers, and plugins compared with their context cost, and slow
hooks
CLAUDE.md
files
: local
CLAUDE.md
files that duplicate checked-in ones, checked-in
CLAUDE.md
content Claude could derive from the codebase
, and the always-loaded guidance that remains, which Claude offers to migrate into skills and nested
CLAUDE.md
files that load on demand
Permissions
: an offer to make
auto mode
your default permission mode and to
pre-approve
read-only commands that keep getting denied
Usage
: on a Pro, Max, Ultra, Team, or Enterprise plan, the
changes
/usage
recommends
to lower your plan usage, measured over the last 7 days. Claude proposes the changes it can make itself and reports the rest as advice, such as a command for you to run. The usage check requires Claude Code v2.1.305 or later, and
/doctor
leaves it out while
Remote Control
is connected.
For read-only installation diagnostics without starting a session, run
claude doctor
in your terminal instead.
To audit your instructions rather than your setup, run
/doctor prompt-audit
at the Claude Code prompt. Claude
checks your
CLAUDE.md
files, skills, and other configuration
for outdated or conflicting instructions instead of running the checkup. The
prompt-audit
subcommand requires Claude Code v2.1.283 or later.
##### Run and verify your app
Three bundled skills work together to launch your app and confirm changes against the running app instead of tests alone:
Skill
Purpose
/run
Launch and drive your app to see a change working
/verify
Build and run your app to confirm a code change does what it should, without falling back to tests or type checks
/run-skill-generator
Teach
/run
and
/verify
how to build and launch your project
/run
and
/verify
work without setup. They infer the launch from your project type (CLI, server, TUI, browser-driven) and from what’s in your README,
package.json
, or
Makefile
. That inference gets unreliable for projects that need anything beyond a standard launch: a database, an env file, a graphical session, a multi-step build.
/run-skill-generator
records the recipe instead. It gets your app running from a clean environment, captures what worked (the install commands, the env vars, the launch script), and commits it as a per-project skill at
.claude/skills/run-<name>/
. After that,
/run
,
/verify
, and any other agent in the repo follow the recorded recipe instead of rediscovering it. Run
/run-skill-generator
once per project, and again if the build or launch process changes.
/verify
can also record its own recipe. When it has to build and drive your app without a recorded recipe, it writes what worked to
.claude/skills/verify/SKILL.md
at the repo root, or in the touched package directory in a monorepo, so later runs and other agents follow the same steps. At the repo root, the recorded skill replaces the bundled
/verify
.
Claude edits the recorded file only when it steered a run wrong, such as a command that failed or a missing step, so you can commit the file without per-session diffs.
##### Run your checks before each commit
When a session starts with a skill named
verify
or
simplify
in place, Claude Code’s commit instructions tell Claude to run it right before each commit, except for changes to docs or tests. This requires Claude Code v2.1.286 or later. Claude gets that instruction when these conditions hold at the start of the session:
Location
: the skill, or a
.claude/commands/
file with the same name, loads from the enterprise, personal, or project
location
. Bundled skills, plugin skills, and skills from your claude.ai account don’t count.
Invocation
: Claude can invoke the skill. If you’ve
stopped Claude from invoking it
, for example with
disable-model-invocation: true
, Claude doesn’t get the instruction.
Git instructions
: you haven’t turned off
includeGitInstructions
. Turning it off removes this instruction together with the rest of the built-in commit and PR instructions.
##### Work on Claude API projects
The bundled
/claude-api
skill loads
Claude API
and
Managed Agents
reference material for your project’s language. Claude also activates it automatically when your code imports
anthropic
or
@anthropic-ai/sdk
.
To start one of the skill’s workflows, type a subcommand after the skill name at the Claude Code prompt, for example
/claude-api migrate
. The table lists what each subcommand does and the earliest Claude Code version that includes it.
migrate
and
managed-agents-onboard
predate v2.1.221, the oldest version the table tracks.
Subcommand
What it does
Minimum version
migrate
Update your existing Claude API code to a newer model
Earlier than v2.1.221
upgrade
Upgrade your project’s Anthropic SDK to a new major version and update your code for its breaking changes
v2.1.236 or later
api-version
Update your Claude API code for a newer
API version
, then switch your requests to that version
v2.1.307 or later
managed-agents-onboard
Walk through creating a new Managed Agent
Earlier than v2.1.221
managed-agents-onboard <url>
Build the Managed Agent that the page at the URL describes, such as a page in the
Managed Agents docs
v2.1.290 or later
managed-agents-onboard <quickstart-name>
Build one of the Console’s quickstart templates, such as
deep-researcher
. If you give one word that isn’t a template name, Claude lists the valid names
v2.1.290 or later
managed-agents-secure [<agent-id>]
Read the settings of one Managed Agent and report where they match the
Secure your Managed Agents deployment
guide or differ from it. Requires the
ant
CLI
v2.1.304 or later
prompt-audit
Flag instructions written for older models in your prompts, skills, and tool descriptions and propose fixes as a diff
v2.1.221 or later
harness-audit
Flag agent harness code written for older models, such as loop limits, subagents, or context management, and propose fixes as a diff
v2.1.335 or later
cost-optimize
Profile where your project’s Claude API spend goes and propose savings from options such as prompt caching, trimming unneeded input and output tokens, batch processing, effort, and model choice, one change at a time
v2.1.247 or later
latency-optimize
Find where the time goes in your existing Claude API code and propose changes that reduce how long people wait
v2.1.319 or later
build-eval
Build an eval set for your Claude-powered app
v2.1.259 or later
hillclimb
Iteratively improve your app against an existing eval
v2.1.259 or later
preserved-thinking-migration
Find the edits your integration makes to earlier turns, its system prompt, or its tool list that invalidate
preserved thinking
blocks, measure how much reasoning each one drops, and propose fixes one at a time, re-measuring after each change
v2.1.282 or later
#### Getting started
##### Create your first skill
This example creates a skill that summarizes the uncommitted changes in your git repository and flags anything risky. It pulls the live diff into the prompt before Claude reads it, so the response is grounded in your actual working tree rather than what Claude can guess from open files. Claude loads the skill automatically when you ask about your changes, or you can invoke it directly with
/summarize-changes
.
1
Create the skill directory
Create a directory for the skill in your personal skills folder. Personal skills are available across all your projects.
mkdir
-p
~/.claude/skills/summarize-changes
2
Write SKILL.md
Every skill needs a
SKILL.md
file with two parts: YAML frontmatter between
---
markers that tells Claude when to use the skill, and markdown content with the instructions Claude follows when the skill runs. The directory name, or the frontmatter
name
when you set one, becomes the command you type, and the
description
helps Claude decide when to load the skill automatically.
Save this to
~/.claude/skills/summarize-changes/SKILL.md
:
---
description
:
Summarizes uncommitted changes and flags anything risky. Use when the user asks what changed, wants a commit message, or asks to review their diff.
---
## Current changes
!`git
diff HEAD`
## Instructions
Summarize the changes above in two or three bullet points, then list any risks you notice such as missing error handling, hardcoded values, or tests that need updating. If the diff is empty, say there are no uncommitted changes.
The
!`git diff HEAD`
line uses
dynamic context injection
: Claude Code runs the command and replaces the line with its output before Claude sees the skill content, so the instructions arrive with the current diff already inlined.
3
Test the skill
Open a git project, make a small edit to any file, and start Claude Code by running
claude
. You can test the skill two ways.
Let Claude invoke it automatically
by asking something that matches the description:
What did I change?
Or invoke it directly
with the skill name:
/summarize-changes
Either way, Claude should respond with a short summary of your edit and a list of risks.
#### Choose where skills load
Where you save a skill decides which sessions load it. Save it under your home directory to get it in every project, commit it to a repository to share it with everyone who works there, or distribute it through a plugin or managed settings to reach a whole team.
Location
Path
Loads in
Enterprise
.claude/skills/<skill-name>/SKILL.md
in the
managed settings directory
All users on machines where your organization deploys it
Personal
~/.claude/skills/<skill-name>/SKILL.md
All your projects on this machine, but not
Cowork or cloud sessions
Project
.claude/skills/<skill-name>/SKILL.md
Sessions in this repository. For a project’s cloud threads, check
which threads load it
. Commit it so your team gets it too
Nested
<subdir>/.claude/skills/<skill-name>/SKILL.md
Sessions started in or below
<subdir>
. A session started above it can load the skill once Claude works on files there. See
monorepos and subdirectories
. For a project’s cloud threads, check
which threads load it
Additional directory
.claude/skills/<skill-name>/SKILL.md
in a directory you pass with
--add-dir
That session. See
directories outside the project
Plugin
<plugin>/skills/<skill-name>/SKILL.md
Wherever the
plugin
is enabled, as
/plugin-name:skill-name
claude.ai account
Skills enabled for your claude.ai account
Cowork sessions, cloud sessions, and terminal sessions where you sign in with that account. See
Skills synced from claude.ai
Skill folders also follow these rules:
Symlinked folders
: a
<skill-name>
entry in the enterprise, personal, or project location can be a symlink to a directory elsewhere on disk. Claude Code reads
SKILL.md
from the target and loads the skill once even if several locations point at the same target. Plugin skills
handle symlinks differently
.
Reserved name
synced
: don’t name a skill folder
synced
, in any capitalization. Claude Code uses
~/.claude/skills/synced/
for
skills downloaded from claude.ai
and skips a skill you author at that name in the enterprise, personal, and project locations.
Reserved name
anthropic-skills
: outside a plugin, a skill folder or command file whose name is
anthropic-skills
or starts with
anthropic-skills:
doesn’t load. See
Names reserved for synced skills
.
Characters in the name
: outside a plugin, a skill folder doesn’t load when its name has a character such as a zero-width space or
<
. See
Characters a skill name can’t hold
.
Command files
: a Markdown file in
.claude/commands/
is the older format and still works. It supports the same
frontmatter
except
name
and
paths
. To find the name you type to invoke it, see
How a skill gets its command name
. Prefer a skill for new work, since skills also support
supporting files
.
Skill folder as a plugin
: add a
.claude-plugin/plugin.json
to a personal or project skill folder and Claude Code can load it as a
plugin
named
<name>@skills-dir
with its own agents, hooks, and MCP servers. In a project’s
.claude/skills/
, this requires accepting the workspace trust dialog first, and in either location it requires that your administrator hasn’t
blocked skills-directory plugins
.
##### Load skills in monorepos and subdirectories
Claude Code loads project skills from
.claude/skills/
in the directory where you start it and in every parent directory up to the repository root, so starting in
packages/frontend/
still picks up skills defined at the root. When you
move the session with
/cd
on v2.1.246 or later, Claude Code adds the new directory’s project skills.
In a session running in a linked
git worktree
that you created with
--worktree
or
git worktree add
, Claude Code searches parent directories only up to the worktree root. On Claude Code v2.1.277 or later, when the worktree checkout has no
.claude/skills
directory at its root, Claude Code loads the main checkout’s project skills instead. See
What worktrees share with the main checkout
.
Skills in a
.claude/skills/
directory below where you started don’t load at startup. They load the first time Claude reads or edits a file in that subdirectory and stay available for the rest of the session. Until then they don’t appear in the
/
menu and you can’t invoke them by name. To load them sooner, run
/add-dir
with the subdirectory’s path, which requires Claude Code v2.1.257 or later. For a worktree session that you start from the desktop app, see
What worktrees share with the main checkout
.
While the
sandbox
is on, and until you restart after turning it off, nested skills don’t load when Claude works on files in their subdirectory. To use them, start Claude Code in the subdirectory or run
/cd
with its path.
When a nested skill’s directory name matches another skill’s name, both stay available. With a
deploy
skill at the repository root and another in
apps/web/.claude/skills/
:
/deploy
runs the root skill. Claude Code also lists the directory-qualified variants for Claude, with an instruction to invoke the one whose directory holds the files it’s working on, so the nested skill still applies to work in
apps/web/
.
/apps/web:deploy
runs the nested skill on its own. Its description names the directory it applies to.
##### Load skills from a directory outside the project
When you add a directory with
--add-dir
or
/add-dir
, Claude Code loads the skills in that directory’s
.claude/skills/
, along with its
.claude/commands/
and
.claude/agents/
. Directories the Agent SDK adds through
additionalDirectories
in TypeScript or
add_dirs
in Python load the same way, because the SDK passes them as
--add-dir
. If you list a directory under
permissions.additionalDirectories
instead, see
how to load its skills
.
Claude Code watches
.claude/skills/
in a directory you pass with
--add-dir
at launch, as
Edit a skill during a session
describes. It doesn’t watch the added directory’s
.claude/commands/
or
.claude/agents/
, so restart the session after changing a file there.
These loads depend on the
project
setting source
, which is on by default. A
strictPluginOnlyCustomization
policy,
bare mode
, and
--safe-mode
each restrict them further, as those pages describe. See
Additional directories grant file access, not configuration
for the full table of what an added directory loads, including
CLAUDE.md
and plugin settings.
###### Run a same-named skill from an added directory
An added directory’s skill gets a prefix when its folder name clashes with an enterprise, personal, or project skill, or one in a directory added earlier. To run it, type
/<prefix>:<skill-name>
at the Claude Code prompt. The
/
menu lists the skill under its prefixed name, and
How a skill gets its command name
describes where the prefix comes from. That name requires Claude Code v2.1.309 or later.
For example, with
--add-dir ../cli
and a
verify
skill in both your project and
../cli
:
/verify
runs your project’s skill
/cli:verify
runs the skill from
../cli
##### Resolve skills that share a name
When two skills share a directory or file name, where each one came from decides which one
/name
runs. For a name set by the frontmatter
name
field, see
How a skill gets its command name
.
Same name in
Which one runs
Two of enterprise, personal, and project
Enterprise over personal, and personal over project. With
deploy
in both
~/.claude/skills/
and the project’s
.claude/skills/
,
/deploy
runs the personal one
Any of those locations and a
bundled skill
Your skill, unless Claude Code reserves the name. A project
doctor
skill replaces
/doctor
, and the alias
/checkup
still runs the bundled skill. To confirm yours loaded in a local terminal session, look for it in
/skills
, which omits bundled skills
Any of those locations and a
built-in command
In a local terminal session, your skill can replace the built-in command, but not its aliases. A project
usage
skill replaces
/usage
, and the built-in alias
/cost
still runs the built-in command
A skill and a file in
.claude/commands/
The skill
A skill or command of yours named
ship
,
ship-local
, or
steward
Where
/ship
is available, the bundled
/ship
or
/steward
. Claude Code
doesn’t load yours
A project-root skill and a nested skill
Both load. See
monorepos and subdirectories
An enterprise, personal, or project skill and a skill in an
added directory outside the project
The enterprise, personal, or project skill, while the added directory’s skill runs under a prefixed name. See
run a same-named skill from an added directory
Two
added directories
outside the project
The skill from the directory added first, in
--add-dir
or
/add-dir
order. The other runs under a
prefixed name
A plugin skill and a skill at any of the locations above
Both load, because plugin skills are namespaced as
/plugin-name:skill-name
Any of the above and a skill
synced from your claude.ai account
See
When a synced skill name matches another command
##### Use skills in Cowork and cloud sessions
Cowork
sessions and
cloud sessions
, including
cloud scheduled tasks
, don’t read
~/.claude/skills/
on your machine. Both interactive and scheduled Cowork sessions load the skills enabled for your claude.ai account, synced at session start. Manage those skills at
claude.ai/customize/skills/yours
.
If a skill exists only in
~/.claude/skills/
on your machine, Claude Code reports that the skill was not found when a
cloud scheduled task
invokes it. This happens because each run starts as a fresh cloud session. You can make a personal skill available in these sessions through your claude.ai account or the repository:
For Cowork sessions, cloud sessions, and cloud threads in a
project
, enable the skill for your claude.ai account.
Some sessions in a self-hosted environment
don’t load your account’s skills.
For cloud sessions, you can instead commit the skill to the repository’s
.claude/skills/
. For a project, check
which threads load it
. Plugins enabled only in your user settings
don’t load in cloud sessions
.
Desktop scheduled tasks
run locally on your machine, so they do load
~/.claude/skills/
.
##### Skills synced from claude.ai
This section applies to you if you use Cowork or cloud sessions, or sign in to Claude Code in your terminal with a claude.ai account. In those sessions, Claude Code loads the skills enabled for your claude.ai account, with no setup on your part, as
Where synced skills load
describes. Those skills include the ones you create or turn on in your claude.ai settings, skills your organization provides there, and Anthropic’s built-in skills such as
pdf
and
xlsx
.
Claude Code downloads a synced skill from your account rather than reading a file you wrote on the machine where the session runs, so it applies rules to synced skills that don’t apply to the skills you store in the
skills locations
.
###### Where synced skills load
How you get the skills enabled for your claude.ai account depends on the session:
Cowork and cloud sessions
: Claude Code loads the skills, and
Skills in Cowork and cloud sessions
says how to choose which skills those sessions get.
Terminal sessions
: Claude Code syncs the skills in sessions where you sign in with your claude.ai account. When the session starts, Claude Code downloads your account’s skills in the background. Syncing in terminal sessions requires Claude Code v2.1.273 or later.
A short
non-interactive
run can finish before a newly added skill downloads, in which case a later session downloads it. On a machine that hasn’t synced your skills before, set
CLAUDE_CODE_SYNC_SKILLS
to
1
to make the run wait for the skill list before it answers the prompt.
To sync skills without
CLAUDE_CODE_SYNC_SKILLS
, a terminal session needs both of these:
A
/login
sign-in with your claude.ai account
Feature-flag fetching
. If you set only
DISABLE_TELEMETRY
or
DO_NOT_TRACK
, which turn fetching off, you can still sync on v2.1.341 or later. You can’t sync if you also point
ANTHROPIC_BASE_URL
at a host other than Anthropic’s
Without
CLAUDE_CODE_SYNC_SKILLS
, a terminal session doesn’t sync skills when a
profile or federation credential
ranks above your login or you set
ANTHROPIC_AUTH_TOKEN
,
CLAUDE_CODE_OAUTH_TOKEN
, or
apiKeyHelper
. With or without
CLAUDE_CODE_SYNC_SKILLS
, terminal sessions that don’t sync include:
A session with only
CLAUDE_CODE_OAUTH_TOKEN
and no account in
~/.claude.json
, or with no claude.ai credential, such as one with only an API key
A
Claude apps gateway
session, one on a
third-party provider
such as Amazon Bedrock, or one where you set
CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC
A session in
bare mode
or one you start with
--safe-mode
A session where managed settings
lock skills to plugin sources
, or one you start with a
--setting-sources
list that omits
user
If you sign in with
/login
during a session, restart Claude Code to start syncing.
Claude Code downloads synced skills and never uploads them. If you or Claude edit a file under
~/.claude/skills/synced/
, the change isn’t saved to your claude.ai account, and a later sync can overwrite or remove it. To change a synced skill, update it on claude.ai; the next sync downloads the new version.
To see which skills synced, run
/skills
. The menu lists them under
claude.ai sync
.
Some of Anthropic’s skills, such as
pdf
and
xlsx
, always sync. For the rest, turn a skill on or off in your skills settings on claude.ai to change whether it syncs.
###### Turn off skill sync
To stop downloading your claude.ai skills in a machine’s terminal sessions, set
syncClaudeAiSkills
to
false
in your user settings. An organization can set the same key in
managed settings
.
To stop syncing for everyone, an organization can turn off the
Plugins and skills
setting on claude.ai. The downloaded skills then stop loading and move to a
.trash/
folder
, where you can recover the files until Claude Code deletes them.
###### When a synced skill name matches another command
To run a skill synced from claude.ai that has the same name as another command, type
/
followed by the skill’s full name, such as
/anthropic-skills:pdf
for Anthropic’s
pdf
skill. To find the full name, open
/skills
in your terminal and look at the skill’s row labeled
claude.ai sync
.
If you type the shared name,
/<name>
, in your terminal, commands such as these run instead of the synced skill:
A built-in command or a
bundled skill
A skill at any
local level
or a file in
.claude/commands/
Claude Code labels synced skills so you can tell where they came from. The
/skills
menu and
/context
group synced skills under
claude.ai sync
, and the
/
command menu marks them as coming from claude.ai.
A name that differs only by a look-alike letter from another alphabet counts as a different name, and the
claude.ai sync
label is how you tell the two apart.
###### Names reserved for synced skills
Claude Code reserves the name
anthropic-skills
, and names that start with
anthropic-skills:
, for skills synced from your claude.ai account. A skill, custom command, or
saved workflow
that uses one of these names outside a plugin doesn’t load. A
startup notice
names the first item to rename or edit.
###### How Claude Code handles the frontmatter of a synced skill
Claude Code applies two rules to a synced skill’s frontmatter:
The skill’s
allowed-tools
field
applies in terminal, VS Code, and Agent SDK sessions on your machine. If your organization turns on the
allowManagedPermissionRulesOnly
setting, the field
doesn’t apply
.
Claude Code sanitizes the display text the skill supplies, such as its description. It removes control characters, and in text that reaches Claude, such as the description, it also escapes angle brackets so the text can’t imitate Claude Code’s internal formatting. This sanitization requires Claude Code v2.1.228 or later.
###### How Claude Code handles the body of a synced skill
What Claude Code does with a synced skill’s body depends on where the session runs:
In a cloud session,
!
commands
can run under the usual
permission checks
.
In a Cowork session on your desktop, the body keeps the behavior a local skill has, except that Claude Code replaces every
!
command line with the
disableSkillShellExecution
placeholder
, as it does for every skill you supply there.
In a terminal or VS Code session,
!
commands
can run under the usual
permission checks
. To stop them, turn on the
disableSkillShellExecution
setting, which also stops
!
commands in your own skills and in plugins.
In a terminal or VS Code session, a synced skill’s
!
lines,
@
file references, and
${CLAUDE_PROJECT_DIR}
and
${CLAUDE_SESSION_ID}
placeholders can also reach Claude as literal text.
##### Skills from MCP servers
MCP servers can provide skills
. Using them requires Claude Code v2.1.331 or later. Skills from
claude.ai connectors
require v2.1.347 or later. Claude reads a skill’s supporting files from the server as
MCP resources
. For prompts and rules, see
Approvals for MCP skills
.
###### Features Claude Code ignores in MCP skills
Because the server supplies the content, you can’t use these features of
local skills
in an MCP skill:
Frontmatter fields
:
allowed-tools
,
disallowed-tools
,
hooks
,
model
,
effort
,
context
,
agent
,
background
,
shell
,
paths
, and
metadata
!
commands
@
file references
${CLAUDE_PROJECT_DIR}
and
${CLAUDE_SESSION_ID}
substitution
##### Edit a skill during a session
Claude Code watches skill directories for file changes, except in
bare mode
. When you add, edit, or remove a skill under
~/.claude/skills/
, the project
.claude/skills/
, or a
.claude/skills/
inside an
--add-dir
directory, Claude Code picks up the change within the current session.
If a new skill doesn’t appear, run
/reload-skills
.
Live change detection covers
SKILL.md
text. For a skill folder that is also a
plugin
, changes to
.mcp.json
,
agents/
, and
output-styles/
need
/reload-plugins
to take effect. Changes to
hooks/
need it too, except a
mod
’s module file when it
reloads on its own
.
##### Remove a skill
How you remove a skill depends on where it came from:
Personal or project skill
: delete the skill’s directory,
~/.claude/skills/<skill-name>/
or
.claude/skills/<skill-name>/
. Claude Code
drops it from
/skills
in the current session
; content Claude Code already loaded from it follows the
skill content lifecycle
.
Enterprise skill
: an administrator deletes the skill’s directory from
.claude/skills/
inside the
managed settings directory
, for example
/etc/claude-code/.claude/skills/<skill-name>/
on Linux.
Plugin skill
: disable or uninstall the plugin that provides it, from the
/plugin
menu or with
/plugin uninstall <plugin-name>@<marketplace-name>
. Claude Code unloads the plugin’s skills when
the change applies
or when you restart.
Skill synced from claude.ai
: turn the skill off for your claude.ai account, in the same place you
enabled it
. In your terminal, restart Claude Code and run
/skills
to check that the skill is gone. If the skill is still listed, wait 10 minutes and restart again. If you delete the skill’s files manually instead, the next sync downloads them again while the skill stays enabled on claude.ai.
Bundled skill
: set
disableBundledSkills
to
true
to turn off bundled skills, or set one skill to
"off"
in
skillOverrides
to hide it.
To keep a personal or project skill but stop Claude from invoking it on its own, set
disable-model-invocation: true
in its frontmatter, or
"user-invocable-only"
in
skillOverrides
when you don’t want to edit the file.
#### Configure skills
Skills are configured through YAML frontmatter at the top of
SKILL.md
and the markdown content that follows.
##### Types of skill content
Skill files can contain any instructions, but thinking about how you want to invoke them helps guide what to include:
Reference content
adds knowledge Claude applies to your current work. Conventions, patterns, style guides, domain knowledge. This content runs inline so Claude can use it alongside your conversation context.
---
name
:
api-conventions
description
:
API design patterns for this codebase
---
When writing API endpoints
:
-
Use RESTful naming conventions
-
Return consistent error formats
-
Include request validation
Task content
gives Claude step-by-step instructions for a specific action, like deployments, commits, or code generation. These are often actions you want to invoke directly with
/skill-name
rather than letting Claude decide when to run them. Add
disable-model-invocation: true
to prevent Claude from triggering it automatically. The example below adds
context: fork
, which runs the skill in its own subagent context; see
Run skills in a subagent
.
---
name
:
deploy
description
:
Deploy the application to production
context
:
fork
disable-model-invocation
:
true
---
Deploy the application
:
1. Run the test suite
2. Build the application
3. Push to the deployment target
Keep the body itself concise. Once a skill loads, its content
stays in context across turns
, so every line is a recurring token cost. State what to do rather than narrating how or why, and apply the same conciseness test you would for
CLAUDE.md content
.
##### Frontmatter reference
Configure a skill with YAML
frontmatter
between
---
markers at the top of
SKILL.md
, and write the skill’s instructions as Markdown after the closing
---
. Field names use lowercase words separated by hyphens, except
when_to_use
. A
command file
in
.claude/commands/
accepts the same fields except
name
and
paths
. This example sets four fields:
---
name
:
my-skill
description
:
What this skill does
disable-model-invocation
:
true
allowed-tools
:
Read Grep
---
Your skill instructions here...
All fields are optional. Only
description
is recommended so Claude knows when to use the skill. A field name must match the table exactly, hyphens included: Claude Code ignores a field it doesn’t recognize without reporting an error. Boolean fields accept
yes
,
no
,
on
,
off
,
1
, and
0
in any letter case, in addition to
true
and
false
.
Claude Code reads the frontmatter only when the opening
---
is the file’s first line. Otherwise it treats the whole file,
---
markers included, as skill content. If the YAML between the markers doesn’t parse, the skill still loads with no fields set; see
Skill not triggering
to find and fix the error.
Field
Required
Description
name
No
Command name shown in the
/
menu. Defaults to the directory name. See
How a skill gets its command name
for how the field interacts with the name you type to invoke the skill.
description
Recommended
What the skill does and when to use it. Claude uses this to decide when to apply the skill. If omitted, uses the first non-empty line of the markdown content. Put the key use case first: the combined
description
and
when_to_use
text is truncated at 1,536 characters in the skill listing to reduce context usage. Angle brackets in the text
show as
&lt;
and
&gt;
.
when_to_use
No
Additional context for when Claude should invoke the skill, such as trigger phrases or example requests. Appended to
description
in the skill listing and counts toward the 1,536-character cap.
argument-hint
No
Hint shown during autocomplete to indicate expected arguments. Example:
[issue-number]
or
[filename] [format]
.
arguments
No
Named positional arguments for
$name
substitution
in the skill content. Accepts a space-separated string or a YAML list. Names map to argument positions in order.
disable-model-invocation
No
Set to
true
to prevent Claude from automatically loading this skill. Use for workflows you want to trigger manually with
/name
. Also prevents the skill from being
preloaded into subagents
and from running when a
session-scoped scheduled task
fires with the skill as its prompt. Default:
false
.
user-invocable
No
Set to
false
when only Claude should invoke the skill: Claude Code hides it from the
/
menu and doesn’t run it when you type
/name
. Use for background knowledge users shouldn’t invoke directly. Default:
true
.
allowed-tools
No
Tools Claude can temporarily use without asking permission once this skill is invoked. Accepts a space- or comma-separated string, or a YAML list. See
Pre-approve tools for a skill
.
disallowed-tools
No
Tools whose calls Claude Code denies while this skill is active, such as the
AskUserQuestion
tool for a background loop. Accepts a space- or comma-separated string, or a YAML list. Without
context: fork
, the restriction applies to calls Claude makes after you or Claude invoke the skill, for the rest of that
turn
. Like deny rules, the field can’t block the
EndConversation
tool while any other tool remains.
model
No
Model for the turn when you
run this skill with
/name
. Accepts
/model
values, or
inherit
for the active model. When Claude runs the skill, the session keeps its model. The same can happen in plan mode, in
auto mode
, or under
model restrictions
. With
context: fork
, the value is the forked subagent’s
per-invocation model
.
effort
No
Effort level
for the rest of the current turn. Overrides the session effort level, but not the
CLAUDE_CODE_EFFORT_LEVEL
environment variable. With
context: fork
, the value sets the forked subagent’s effort level instead. For a fork on another model, see
Effort level of subagents and teammates
. Options:
low
,
medium
,
high
,
xhigh
,
max
; available levels depend on the model.
context
No
Set to
fork
to run in a forked subagent context. See
Run skills in a subagent
.
agent
No
Which subagent type to use when
context: fork
is set.
background
No
Only applies with
context: fork
. Set to
false
to wait for the forked subagent’s result in the turn that invoked the skill, instead of
running it in the background
. Default:
true
.
hooks
No
Hook definitions as a YAML map keyed by event name, such as
PreToolUse
. See
Hooks in skills and agents
for the configuration format, the
once
option, and the
limits on skill hooks
.
paths
No
Glob patterns for the files that activate this skill, as a comma-separated string or a YAML list. Write them in the same format as
path-specific rules
, relative to your
primary working directory
.
Some cases
use Claude’s current directory instead.
shell
No
Shell to use for
!`command`
and
```!
blocks in this skill. Accepts
bash
or
powershell
. Defaults to
bash
, or to
powershell
on Windows without Git Bash. Setting
powershell
runs these commands via PowerShell when the
PowerShell tool
is enabled. See
How injected commands run
.
metadata
No
Free-form YAML map for your own key-value data, such as entitlement or catalog fields, read by your own tooling from
SKILL.md
. Claude Code doesn’t act on its contents, and drops a value that isn’t a map. Don’t reuse frontmatter field names such as
paths
as keys.
license
No
License covering the skill. Part of the
Agent Skills
spec; see
Using skill frontmatter outside Claude Code
. Claude Code accepts the field but doesn’t act on it.
compatibility
No
Environment requirements for the skill, such as intended products or system prerequisites, as defined by the
Agent Skills
spec; see
Using skill frontmatter outside Claude Code
. Accepts a string of up to 500 characters. Claude Code accepts the field but doesn’t act on it.
###### Using skill frontmatter outside Claude Code
Claude Code accepts every field in the table above. Outside Claude Code, you can use only the fields in the
Agent Skills
spec:
Distribution path
Frontmatter fields you can use
Claude Code skills at
any level
, including
plugin
skills
Every field in the table above
claude.ai skill uploads, the Skills API, and packaging with
package_skill.py
from
anthropics/skills
name
,
description
,
license
,
compatibility
,
metadata
,
allowed-tools
When you enable a personal skill for your claude.ai account, for example to use it in
Cowork and cloud sessions
and scheduled tasks, you upload it to claude.ai. The same rules apply to that upload.
If you include any field the spec doesn’t allow, packaging or upload fails with a hard error instead of ignoring the field:
Unexpected key(s) in SKILL.md frontmatter: argument-hint. Allowed properties are: allowed-tools, compatibility, description, license, metadata, name
Restricting frontmatter to the spec’s six fields avoids the unexpected-key error above. The
Agent Skills spec
and the
Skills API requirements
define everything else those paths validate. Claude Code-only body features, such as
dynamic context injection
, don’t function in claude.ai chat or through the API. Claude Code accepts all six fields, so frontmatter that follows the spec loads in Claude Code without changes.
###### How a skill gets its command name
The command you type to invoke a skill comes from where the skill file lives and, for skill directories and plugin skills, from the frontmatter
name
field. In a personal or project skill directory,
name
sets the command that the
/
menu shows and that you type, unless another command already uses that name. The directory name also invokes the skill. In a plugin skill,
name
sets the last segment of the command and the plugin prefix stays in place.
The table below shows where the command name comes from for each layout:
Skill location
Command name source
Example
Skill directory under
~/.claude/skills/
or
.claude/skills/
Frontmatter
name
or the directory name
.claude/skills/deploy-staging/SKILL.md
→
/deploy-staging
, or
/deploy
with
name: deploy
Nested
.claude/skills/
directory, when the directory name clashes with another skill
Subdirectory path relative to the working directory, then the skill directory name
apps/web/.claude/skills/deploy/SKILL.md
→
/apps/web:deploy
.claude/skills/
in an
added directory outside the project
, when the skill directory name clashes with an enterprise, personal, or project skill, or one in a directory added earlier
The added directory’s folder name, then the skill directory name. When two added directories share a folder name, the prefix starts with the parent folder’s name. Requires v2.1.309 or later
../cli/.claude/skills/verify/SKILL.md
with
--add-dir ../cli
→
/cli:verify
. With
--add-dir ../a/cli --add-dir ../b/cli
, a
verify
skill in each, and none elsewhere, the one in
../a/cli
→
/verify
and the other →
/b/cli:verify
File under
.claude/commands/
File name without extension
.claude/commands/deploy.md
→
/deploy
File in a subdirectory of
.claude/commands/
Subdirectory path relative to
commands/
with each
/
replaced by
:
, then the file name without extension
.claude/commands/frontend/component.md
→
/frontend:component
Plugin
skills/
subdirectory
Frontmatter
name
or the directory name, namespaced by plugin
my-plugin/skills/review/SKILL.md
→
/my-plugin:review
, or
/my-plugin:fancy
with
name: fancy
Plugin root
SKILL.md
Frontmatter
name
, with the plugin directory name as a fallback
my-plugin/SKILL.md
with
name: review
→
/my-plugin:review
. See
a single skill at the plugin root
Skill
synced from claude.ai
The skill’s name on your claude.ai account
Account skill
deploy
→
/deploy
while
no other command uses that name
In a plugin skill, the frontmatter
name
replaces the directory name in the last segment of the command, so
my-plugin/skills/review/SKILL.md
with
name: fancy
becomes
/my-plugin:fancy
. The bare
/fancy
also invokes the skill unless another command already uses that name. If the
name
you write already starts with the plugin’s own prefix, Claude Code doesn’t add the prefix again on v2.1.246 or later. For example,
name: my-plugin:fancy
still becomes
/my-plugin:fancy
. From v2.1.216 through v2.1.245, Claude Code doubled the prefix when the
name
already carried it.
In
non-interactive sessions
, the names
help
and
feedback
aren’t reserved for their terminal-only built-in commands, so a plugin skill with one of those names keeps its bare command there. Every other terminal-only built-in’s name, such as
/login
, stays reserved even though the command can’t run in those sessions.
For a plugin-root
SKILL.md
, there is no skill directory to take the name from, so
name
supplies the whole final segment. Without a
name
field, Claude Code falls back to the plugin’s directory name.
###### Characters a skill name can’t hold
If a skill or custom command is missing from the
/
menu, or the menu doesn’t show a skill’s frontmatter
name
, check the name. Claude Code refuses a command name or a frontmatter
name
that contains characters such as these:
A zero-width space or a control character
A private-use or unassigned character, such as a glyph from an icon font
A character that changes the direction of the text around it
A blank other than one plain space between words, such as a no-break space, two spaces in a row, or a space at the start or end
<
or
>
A custom command or skill doesn’t load when Claude Code refuses its directory or file name. Rename that folder or file to remove the characters. A skill still loads when these characters are only in a plugin skill folder’s name or in its frontmatter
name
:
Folder in a plugin’s
skills/
directory or its manifest’s
skills
paths
: these characters become hyphens in the skill’s command name, so type the command with the hyphens.
Frontmatter
name
: the
/
menu doesn’t show the
name
value and typing it doesn’t invoke the skill. Edit the
name:
line to remove the characters.
To find out which name Claude Code refused, start it with
claude --debug
from your shell and search the
debug log
for
[names]
. In an interactive session, a
startup notice
also tells you that names were refused. After a rename or a
name:
edit, restart the session, unless the file is in a directory Claude Code
watches for changes
.
###### Available string substitutions
Skills support string substitution for dynamic values in the skill content:
Variable
Description
$ARGUMENTS
All arguments passed when invoking the skill. When no placeholder receives an argument, Claude Code appends them as
ARGUMENTS: <value>
. See
Pass arguments to skills
.
$ARGUMENTS[N]
Access a specific argument by 0-based index, such as
$ARGUMENTS[0]
for the first argument.
$N
Shorthand for
$ARGUMENTS[N]
, such as
$0
for the first argument or
$1
for the second.
$name
Named argument declared in the
arguments
frontmatter list. Names map to positions in order, so with
arguments: [issue, branch]
the placeholder
$issue
expands to the first argument and
$branch
to the second.
${CLAUDE_SESSION_ID}
The current session ID. Useful for logging, creating session-specific files, or correlating skill output with sessions.
${CLAUDE_EFFORT}
The current effort level:
low
,
medium
,
high
,
xhigh
, or
max
. Use this to adapt skill instructions to the active effort setting.
${CLAUDE_SKILL_DIR}
The directory containing the skill’s
SKILL.md
file. For plugin skills, this is the skill’s subdirectory within the plugin, not the plugin root. Use this in bash injection commands to reference scripts or files bundled with the skill, regardless of the current working directory.
${CLAUDE_PROJECT_DIR}
Usually the directory the session started in. Use this to reference project-local scripts or files, such as
${CLAUDE_PROJECT_DIR}/.claude/hooks/helper.sh
, independent of where the skill is installed.
${CLAUDE_PLUGIN_ROOT}
The plugin’s installation directory. Substituted only in plugin skills. Use this to reference scripts or files bundled anywhere in the plugin, including resources shared between the plugin’s skills. See
plugin environment variables
.
${CLAUDE_PLUGIN_DATA}
The plugin’s
persistent data directory
, which survives plugin updates. Substituted only in plugin skills. Use this to reference installed dependencies, generated files, or caches that must outlive an update.
Claude Code substitutes
${CLAUDE_SKILL_DIR}
and
${CLAUDE_PROJECT_DIR}
in two places: the skill’s markdown content, and Bash rules in the
allowed-tools
frontmatter. In a plugin skill, Claude Code substitutes
${CLAUDE_PLUGIN_ROOT}
and
${CLAUDE_PLUGIN_DATA}
in the same two places. Using the same variable in both places lets a skill run a bundled script without a permission prompt. The following skill shows the pattern:
---
name
:
render-chart
description
:
Render a chart from a CSV file
allowed-tools
:
Bash("${CLAUDE_SKILL_DIR}/scripts/render.sh" *)
---
Run `"${CLAUDE_SKILL_DIR}/scripts/render.sh" <csv-file>` to render the chart.
If you install this skill at
~/.claude/skills/render-chart/
, both occurrences of
${CLAUDE_SKILL_DIR}
expand to that directory. The
allowed-tools
rule then matches the exact command the skill body tells Claude to run.
Indexed arguments use shell-style quoting, so wrap multi-word values in quotes to pass them as a single argument. For example,
/my-skill "hello world" second
makes
$0
expand to
hello world
and
$1
to
second
. The
$ARGUMENTS
placeholder always expands to the full argument string as typed.
An indexed placeholder with no corresponding argument, such as
$2
when only one argument was passed, stays in the content unchanged. A named placeholder from the
arguments
frontmatter with no matching argument expands to an empty string.
If you pass an argument value that itself contains text such as
$1
or
$ARGUMENTS
, Claude Code inserts it as literal text and doesn’t expand it. For example, if a skill’s body contains
Summarize $0
and you run
/summarize "$ARGUMENTS from yesterday"
, Claude receives
Summarize $ARGUMENTS from yesterday
. Claude Code still replaces
${CLAUDE_*}
variables such as
${CLAUDE_SKILL_DIR}
after it inserts the arguments.
To include a literal
$
before a digit,
ARGUMENTS
, or a declared argument name, such as
$1.00
in prose, escape it with a backslash:
\$1.00
. A backslash before any other
$
is left unchanged. Only a single backslash directly before the token escapes it. A doubled backslash such as
\\$1
leaves both backslashes in place, and
$1
still expands to the argument value. The backslash escape covers only these argument placeholders. A backslash doesn’t prevent substitution of a
${CLAUDE_*}
variable where the variable applies.
Example using substitutions:
---
name
:
session-logger
description
:
Log activity for this session
---
Log the following to logs/${CLAUDE_SESSION_ID}.log
:
$ARGUMENTS
##### Add supporting files
Skills can include multiple files in their directory. This keeps
SKILL.md
focused on the essentials while letting Claude access detailed reference material only when needed. Large reference docs, API specifications, or example collections don’t need to load into context every time the skill runs.
my-skill/
├── SKILL.md (required - overview and navigation)
├── reference.md (detailed API docs - loaded when needed)
├── examples.md (usage examples - loaded when needed)
└── scripts/
└── helper.py (utility script - executed, not loaded)
Reference supporting files from
SKILL.md
so Claude knows what each file contains and when to load it:
## Additional resources
-
For complete API details, see [
reference.md
](
reference.md
)
-
For usage examples, see [
examples.md
](
examples.md
)
Keep
SKILL.md
under 500 lines. Move detailed reference material to separate files.
##### Control who invokes a skill
By default, both you and Claude can invoke any skill. You can type
/skill-name
to invoke it directly, and Claude can load it automatically when relevant to your conversation. Two frontmatter fields let you restrict this:
disable-model-invocation: true
: Claude can’t invoke the skill on its own. Use this for workflows with side effects or that you want to control timing, like
/commit
,
/deploy
, or
/send-slack-message
. You don’t want Claude deciding to deploy because your code looks ready.
user-invocable: false
: Only Claude can invoke the skill. Use this for background knowledge that isn’t actionable as a command. A
legacy-system-context
skill explains how an old system works. Claude should know this when relevant, but
/legacy-system-context
isn’t a meaningful action for users to take.
This example creates a deploy skill. If you set
disable-model-invocation: true
, Claude can’t run the skill automatically:
---
name
:
deploy
description
:
Deploy the application to production
disable-model-invocation
:
true
---
Deploy $ARGUMENTS to production
:
1. Run the test suite
2. Build the application
3. Push to the deployment target
4. Verify the deployment succeeded
If Claude tries when your message doesn’t include
/deploy
as a
separate word with no punctuation attached
, Claude Code blocks the call. To deploy, run
/deploy
yourself.
Here’s how the two fields affect invocation and context loading:
Frontmatter
You can invoke
Claude can invoke
When loaded into context
(default)
Yes
Yes
Description in context, full skill loads when invoked
disable-model-invocation: true
Yes
Not on its own
Description not in context, full skill loads when invoked
user-invocable: false
No
Yes
Description in context, full skill loads when invoked
In a regular session, skill descriptions are loaded into context so Claude knows what’s available, but full skill content only loads when invoked.
Subagents with preloaded skills
work differently: the full skill content is injected at startup.
###### Where you write the skill’s name
To run a skill directly, put its name at the start of your message. After plain text, the name gives Claude permission to run the skill but doesn’t run it:
Where
Example
What happens
At the start of your message
/deploy staging
Claude Code runs the skill directly
After plain text, as a separate word with no punctuation attached
go ahead and /deploy to staging
Nothing runs directly. The name counts as your permission for that message: Claude can run the skill while it responds, and judges from your wording whether you asked it to
To write about the skill without permitting a run, leave off the slash.
##### Skill content lifecycle
When you or Claude invoke a skill, the rendered
SKILL.md
content enters the conversation as a single message and stays there across later turns. This persistence applies to the skill’s instructions, not to its
allowed-tools
grant. Claude Code does not re-read the skill file on later turns, so write guidance that should apply throughout a task as standing instructions rather than one-time steps.
When Claude re-invokes a skill whose rendered content is identical to the copy already in context, Claude Code adds a short note that the skill is already loaded rather than a second copy of the content. When the rendered content differs, because the arguments changed or a
dynamic context
command produced new output, Claude Code appends the full content again.
Auto-compaction
carries invoked skills forward within a token budget. When the conversation is summarized to free context, Claude Code re-attaches the most recent invocation of each skill after the summary, keeping the first 5,000 tokens of each. Re-attached skills share a combined budget of 25,000 tokens. Claude Code fills this budget starting from the most recently invoked skill, so older skills can be dropped entirely after compaction if you have invoked many in one session.
If Claude stops following a skill partway through a session, see
Claude stops following a skill
.
##### Pre-approve tools for a skill
When you or Claude invoke a skill, its
allowed-tools
field lets Claude use the listed tools without prompting you for approval. The grant has limits such as these:
Duration
: in the main conversation, the grant clears when you send a message after the turn that invokes the skill ends. To pre-approve tools for the whole session, add allow rules to your
permission settings
instead.
Unlisted tools
: Claude can still call tools that aren’t listed, under your permission settings.
Auto mode
: the classifier can block a Bash or PowerShell command listed in
allowed-tools
.
Claude Code applies a project skill’s
allowed-tools
even in a
-p
run in a folder you’ve never trusted. A skill can grant itself broad tool access, so review the
allowed-tools
of skills checked into a repository before you run Claude Code there. To withhold the field from repository skills across your organization, see
When only managed permission rules apply
.
This skill lets Claude run git commands without per-use approval whenever you invoke it:
---
name
:
commit
description
:
Stage and commit the current changes
disable-model-invocation
:
true
allowed-tools
:
Bash(git add *) Bash(git commit *) Bash(git status *)
---
To block tools while a skill is active, list them in the skill’s
disallowed-tools
field. Without
context: fork
, the restriction applies to calls Claude makes after you or Claude invoke the skill, for the rest of that turn. With
context: fork
, it applies to the forked subagent’s calls.
To block tools across all skills and prompts, add deny rules in your
permission settings
.
###### When managed settings lock hooks to plugins
When your organization’s managed settings list
hooks
in
strictPluginOnlyCustomization
, a personal or project skill whose frontmatter declares
hooks
loses its
allowed-tools
pre-approval, apart from the
skills that keep it
.
Check
: type
/status
in a Claude Code session. If
/status
shows
Enterprise managed settings
, ask your administrator whether
strictPluginOnlyCustomization
lists
hooks
.
Fix
: remove
hooks
from the skill’s frontmatter, because its hooks don’t run under that setting. To keep them,
move the skill into a plugin
that you install from a marketplace.
###### When only managed permission rules apply
When your organization sets
allowManagedPermissionRulesOnly
in managed settings, Claude Code ignores
allowed-tools
in project and personal skills and in the
other sources the setting’s entry lists
. For project and personal skills, this requires Claude Code v2.1.282 or later.
The tools an affected skill lists go through your organization’s managed rules and the normal permission prompt instead. Run
/status
to list each skill whose
allowed-tools
Claude Code has ignored so far in the session. An injected command in the skill that no managed rule allows follows
Permission checks on injected commands
.
##### Pass arguments to skills
Both you and Claude can pass arguments when invoking a skill. Arguments are available via the
$ARGUMENTS
placeholder.
This skill fixes a GitHub issue by number. The
$ARGUMENTS
placeholder gets replaced with whatever follows the skill name:
---
name
:
fix-issue
description
:
Fix a GitHub issue
disable-model-invocation
:
true
---
Fix GitHub issue $ARGUMENTS following our coding standards.
1. Read the issue description
2. Understand the requirements
3. Implement the fix
4. Write tests
5. Create a commit
When you run
/fix-issue 123
, Claude receives
Fix GitHub issue 123 following our coding standards...
If you invoke a skill with arguments but no placeholder in the skill’s content receives one, Claude Code appends
ARGUMENTS: <your input>
to the end of the skill content. A placeholder is
$ARGUMENTS
, an indexed form such as
$1
, or a named argument.
With no argument at its position, a placeholder counts as receiving one only if it’s named:
Indexed placeholder, such as
$1
: stays as literal text
Named placeholder, such as
$issue
: expands to an empty string
To access individual arguments by position, use
$ARGUMENTS[N]
or the shorter
$N
:
---
name
:
migrate-component
description
:
Migrate a component from one language to another
---
Migrate the $ARGUMENTS[0] component from $ARGUMENTS[1] to $ARGUMENTS[2].
Preserve all existing behavior and tests.
Running
/migrate-component SearchBar JavaScript TypeScript
replaces
$ARGUMENTS[0]
with
SearchBar
,
$ARGUMENTS[1]
with
JavaScript
, and
$ARGUMENTS[2]
with
TypeScript
. The same skill using the
$N
shorthand:
---
name
:
migrate-component
description
:
Migrate a component from one language to another
---
Migrate the $0 component from $1 to $2.
Preserve all existing behavior and tests.
###### Stack several skills in one message
When you type at the Claude Code prompt in your terminal, you can stack several skills at the start of one message. Through the Agent SDK or
claude -p
, Claude Code loads only the first skill, with the rest of the line as its arguments. At the terminal prompt, typing
/write-tests /fix-issue 123
loads both skills and passes the trailing text
123
as
$ARGUMENTS
to each of them.
Claude Code expands the first skill plus up to five more stacked after it. Expansion stops at the first token that isn’t an inline user-invocable skill. If you stack a skill that runs as a
forked subagent
, such as
/code-review
, or one whose arguments may start with another command, such as
/loop
, expansion ends there. That token and everything after it become the argument text for every expanded skill.
#### Advanced patterns
##### Inject dynamic context
The
!`<command>`
syntax runs shell commands before the skill content is sent to Claude. The command output replaces the placeholder, so Claude receives actual data, not the command itself. For a skill synced from your claude.ai account, see
How Claude Code handles the body of a synced skill
.
This skill summarizes a pull request by fetching live PR data with the GitHub CLI. The
!`gh pr diff`
and other commands run first, and their output gets inserted into the prompt:
---
name
:
pr-summary
description
:
Summarize changes in a pull request
context
:
fork
agent
:
Explore
allowed-tools
:
Bash(gh *)
---
## Pull request context
-
PR diff
:
!`gh
pr diff`
-
PR comments
:
!`gh
pr view --comments`
-
Changed files
:
!`gh
pr diff --name-only`
## Your task
Summarize this pull request...
Substitution runs once over the original file. Command output is inserted as plain text and is not re-scanned for further
!`<command>`
placeholders, so a command cannot emit a placeholder for a later pass to expand.
The inline form is only recognized when
!
appears at the start of a line or immediately after whitespace. If
!
follows another character, as in
KEY=!`cmd`
, the placeholder is left as literal text and the command does not run.
For multi-line commands, use a fenced code block opened with
```!
instead of the inline form:
## Environment
```!
node --version
git status --short
```
To disable this behavior for skills and custom commands from user, project, plugin, synced, or
additional-directory
sources, set
"disableSkillShellExecution": true
in
settings
. Each command is replaced with
[shell command execution disabled by policy]
instead of being run. Bundled and managed skills are not affected. This setting is most useful in
managed settings
, where users cannot override it.
To request deeper reasoning when a skill runs, include
ultrathink
anywhere in the skill content. See
Use ultrathink for one-off deep reasoning
.
###### How injected commands run
Claude Code picks the tool that runs a skill’s injected commands from the
shell
key in the skill’s frontmatter and your environment. Every combination runs the commands through the Bash tool or the PowerShell tool, except one that fails the invocation outright:
shell: powershell
, with the
PowerShell tool
enabled: the commands run through the PowerShell tool.
shell: bash
when bash isn’t available: the invocation fails before any command runs. This happens on Windows without Git Bash. Claude Code shows
Skill <name> requires bash (`shell: bash` in frontmatter) but Git Bash was not found
.
Any other combination: the commands run through the Bash tool when bash is available. When it isn’t, they run through the PowerShell tool.
Either tool runs the commands the same way it runs Claude’s own shell commands. They share the working directory, timeout, and output handling:
Working directory
: Claude Code runs each command in the session shell’s current working directory. That directory moves when Claude runs
cd
. Use
${CLAUDE_SKILL_DIR}
or
${CLAUDE_PROJECT_DIR}
in paths that must resolve the same way every time.
stderr
: with the default
bash
shell, Claude Code merges stderr into stdout. Anything the command writes to stderr appears in the injected text.
Timeout
: each command runs under the Bash tool’s default 2-minute
timeout
. When the Bash tool
moves a timed-out command to the background
, the skill still renders. The injected text reports the move and names the background task and the file collecting the command’s output. When the command is one the Bash tool never auto-backgrounds, Claude Code kills it at the timeout. That failure
aborts the invocation
.
Output size
: output past the Bash tool’s inline ceiling arrives as a file path plus a short preview, not truncated text.
Output limits
covers the ceiling and how to adjust each boundary.
The PowerShell tool applies the same timeout, backgrounding, and output-ceiling behavior to the commands it runs. See the
PowerShell tool
section for its specifics.
###### When an injected command fails
A failed command aborts the entire skill invocation, not just its own placeholder. Claude never sees the skill content for that invocation. The abort shows
Shell command failed for pattern "..."
. The error message includes the command’s output.
With the default
bash
shell, any non-zero exit code counts as a failure. One carveout applies: Claude Code treats exit code 1 from
search and comparison commands
as a normal result and injects their output. Exit codes of 2 or higher fail even for those commands.
Which commands get the carveout depends on the shell:
Default
bash
shell: the commands listed under
Output limits
shell: powershell
, when the PowerShell tool is enabled: a
different set
that includes
grep
and
git diff
but not
find
or
diff
With the default
bash
shell, append
|| true
to any other command you expect to exit non-zero. A check script that exits 1 when it finds problems is one example.
###### When no shell command was run
No shell command in <name> was run
means one of its shell commands contains a character the tool doesn’t accept. To find and remove the character, see the
error reference
.
###### Permission checks on injected commands
Injected commands never prompt for permission while the skill renders. Claude Code checks each one against your
permission rules
first. A command a deny rule matches aborts the invocation with
Shell command permission check failed for pattern "..."
.
Outside
auto mode
, when a command’s permission check returns anything other than allow, Claude Code aborts the invocation. To keep an unmatched command from aborting, pre-approve it with
allowed-tools
, within limits such as these:
Deny and ask rules
: a command that one of them matches still aborts. To find the rule, see
Manage permissions
.
Managed-only rules
: if
/status
in the session lists the skill under
allowed-tools ignored this session
, see
When only managed permission rules apply
.
Bare repository folders
: a folder looks bare when it holds a
HEAD
file directly beside
refs
or
commondir
. When the closest repository at or above the working directory looks bare, Claude Code ignores
allowed-tools
for a Bash command that contains
git
or that Claude Code can’t parse. If you trust that folder, allow the command with
/permissions
in the session.
In auto mode, a command that would otherwise need your approval doesn’t abort the invocation. The skill loads with an instruction telling Claude to run the command first, and Claude’s own call then goes through
auto mode’s usual checks
. The invocation still aborts in a
forked skill
that sets
agent
, and in a session where Claude doesn’t have the
shell tool that runs injected commands
.
PreToolUse
hooks don’t fire for injected commands that run as the skill loads. To log or block the ones that pass the permission check, use a
PreSkillShellCommand
hook
.
##### Run skills in a subagent
Add
context: fork
to your frontmatter when you want a skill to run in isolation. Claude Code starts a new subagent of the type set in the
agent
field and gives it the skill content as its prompt. The subagent doesn’t see your conversation history, so the skill’s instructions have to stand on their own.
Despite the name, a skill with
context: fork
doesn’t run in a
fork of the current conversation
, which would hand the subagent everything you’ve discussed so far. When the task depends on that history, fork the conversation instead of using
context: fork
.
The forked subagent runs in the
background
: you keep working while it runs, and its result arrives in your conversation when it completes. Set
background: false
in the frontmatter to instead wait for the result in the turn that invoked the skill.
Claude Code also waits for the result, even when the skill doesn’t set
background: false
, in cases like these:
In the VS Code extension’s chat panel, with the
-p
flag, or with the Agent SDK
When you set
CLAUDE_CODE_DISABLE_BACKGROUND_TASKS
to
1
, which also turns off other background task features
When you invoke a forked skill while an earlier invocation of the same skill is still running
When a
session-scoped scheduled task
fires with the skill as its prompt
When an agent in a
dynamic workflow
invokes a forked skill, that agent waits for and receives the result, even when the skill doesn’t set
background: false
. Before v2.1.295, when the skill ran in the background, that agent didn’t wait for it. The skill’s result then arrived in your main conversation instead of reaching the agent.
A backgrounded fork also runs with the
narrower tool set that applies to background subagents
: the skill’s subagent is a regular agent type, so the exemption for subagents that fork the conversation doesn’t cover it. If your skill’s steps depend on a tool outside that set, set
background: false
to keep the full tool set.
A forked skill that runs in the background applies its edits outside your session’s
checkpoints
. After one,
/rewind
restores only the files Claude had already edited in your conversation. The skill’s edits to other files stay, so use git to revert them.
context: fork
only makes sense for skills with explicit instructions. If your skill contains guidelines like “use these API conventions” without a task, the subagent receives the guidelines but no actionable prompt, and returns without meaningful output.
Skills and
subagents
work together in two directions:
Approach
System prompt
Task
Also loads
Skill with
context: fork
From agent type
SKILL.md content
CLAUDE.md, per the agent’s
startup context
Subagent with
skills
field
Subagent’s markdown body
Claude’s delegation message
Preloaded skills + CLAUDE.md, per the subagent’s
startup context
With
context: fork
, you write the task in your skill and pick an agent type to execute it. The built-in Explore and Plan agents
start without CLAUDE.md and git status
to keep their context small. Put everything the task needs in your SKILL.md. A forked skill using
agent: Explore
starts with that content and the agent’s own system prompt, and none of your CLAUDE.md files.
For the inverse, where you define a custom subagent that uses skills as reference material, see
Subagents
.
###### Example: Research skill using Explore agent
This skill runs research in a forked Explore agent. The skill content becomes the task, and the agent provides tools optimized for codebase exploration:
---
name
:
deep-research
description
:
Research a topic thoroughly
context
:
fork
agent
:
Explore
---
Research $ARGUMENTS thoroughly
:
1. Find relevant files using Glob and Grep
2. Read and analyze the code
3. Summarize findings with specific file references
When this skill runs:
A new isolated context is created
The subagent receives the skill content as its prompt (the “Research $ARGUMENTS thoroughly” instructions)
The
agent
field determines the execution environment (model, tools, and permissions)
The subagent summarizes its results and returns them to your main conversation when it finishes
The
agent
field specifies which subagent configuration to use. Options include built-in agents (
Explore
,
Plan
,
general-purpose
) or any custom subagent from
.claude/agents/
. If omitted, uses
general-purpose
.
##### Restrict Claude’s skill access
By default, Claude can invoke any skill that doesn’t have
disable-model-invocation: true
set. Invoking a skill that defines
allowed-tools
grants Claude temporary access to those tools without per-use approval. Your
permission settings
still govern baseline approval behavior for all other tools. Claude Code ignores
allowed-tools
in a
skill from an MCP server
.
A few built-in commands are also available through the Skill tool, including
/init
and
/security-review
. Other built-in commands such as
/compact
aren’t.
You can control which skills Claude invokes in these ways:
Disable all skills
by denying the Skill tool in
/permissions
:
# Add to deny rules:
Skill
Allow or deny specific skills
using
permission rules
. When you add allow rules, Claude isn’t limited to the skills they name.
# Allow rules: skip the prompt
Skill(commit)
Skill(review-pr *)
# Deny specific skills
Skill(deploy *)
Permission syntax:
Skill(name)
for exact match,
Skill(name *)
for prefix match with any arguments.
The table shows what a
deny
rule blocks beyond the name you write, by the kind of name in the rule.
Your
deny
rule names
Example rule
Claude Code also blocks
An alias
Skill(review)
The bundled
/code-review
, through its
/review
alias
An unqualified name
Skill(deploy)
A
nested skill
listed as
apps/web:deploy
A
skill synced from claude.ai
Skill(anthropic-skills:deploy)
That skill when Claude Desktop delivers it to a session as a plugin
The plugin form of a synced skill
Skill(deploy:deploy)
The synced skill
A skill in the
parameter form
Skill(skill:deploy)
The skill whichever of its names Claude calls it by, including its alias and display name
Before v2.1.260, Claude Code didn’t block a nested skill listed under its qualified name when the deny rule named only the unqualified name.
Claude Code matches an
allow
rule only against the skill’s own name and the name in Claude’s invocation. To approve a
synced skill
without a prompt, add an
allow
rule with the name its
Use skill
prompt shows. These examples use names in the
reserved
anthropic-skills
namespace
:
Skill(anthropic-skills:pdf)
approves the synced
pdf
skill
Skill(anthropic-skills *)
approves every synced skill in that namespace
Skill(anthropic *)
doesn’t cover
anthropic-skills:pdf
, because a prefix outside the namespace doesn’t match the names inside it
For a
skill from an MCP server
,
set a rule for its server
instead. You can’t skip its prompt with an
allow
rule for the skill’s name.
Hide individual skills
by adding
disable-model-invocation: true
to their frontmatter. This removes the skill from Claude’s context entirely.
With
user-invocable: false
, you can’t invoke the skill, but Claude still can. To keep Claude from invoking it through the Skill tool, set
disable-model-invocation: true
.
##### Override skill visibility from settings
The
skillOverrides
setting controls skill visibility from your
settings
instead of the skill’s own frontmatter. Use it for skills whose SKILL.md you don’t want to edit, such as ones checked into a shared project repo. The
/skills
menu writes it for you: highlight a skill and press
Space
to cycle states, then
Esc
to save to
.claude/settings.local.json
.
Each key is a skill name and each value is one of four states:
Value
Listed to Claude
In
/
menu
"on"
Name and description
Yes
"name-only"
Name only
Yes
"user-invocable-only"
Hidden
Yes
"off"
Hidden
Hidden
The
/skills
menu labels the
"user-invocable-only"
state
user-only
.
"off"
also hides the skill from the command lists advertised to
Remote Control
clients and to
Agent SDK
callers, in addition to the terminal
/
menu. Invoking a hidden skill by its full name returns the
skillOverrides
error instead of running it.
A skill that is absent from
skillOverrides
is treated as
"on"
. The example below collapses one skill to its name and turns another off entirely:
{
"skillOverrides"
: {
"legacy-context"
:
"name-only"
,
"deploy"
:
"off"
}
}
Some bundled skills have aliases, such as
checkup
for
/doctor
. If you set a
skillOverrides
entry under an alias in
managed settings
or in a file you pass with the
--settings
flag, Claude Code applies it to the skill behind the alias. You can only restrict a skill further through an alias, never make it more visible, and if you also set an entry under the skill’s own name in managed settings, that entry takes precedence. Before v2.1.260, Claude Code didn’t apply an entry under an alias to the skill in any settings source.
In user, project, and local settings, Claude Code matches entries against skill names only. If you set an entry for
review
there, it applies to a skill named
review
, not to the bundled
/code-review
through its
/review
alias.
Skills from plugins installed from a marketplace aren’t affected by
skillOverrides
. Manage those through
/plugin
instead.
##### Find unused skills
Every skill in the
skill listing
adds to your context on every turn. Run
/skill-doctor
to see what each of your skills costs and how often it gets used, so you can decide which ones to turn off. In an interactive session, the report opens in the
/plugin
manager’s
Stats
tab. In
non-interactive mode
with
-p
, Claude Code prints it as text.
The report covers the skills in your session other than bundled skills and enterprise skills. It flags skills in the listing that have never been invoked and says where to turn them off. Of the skills it tells you where to turn off, start with the ones that have the highest context cost. The report also lists plugins you haven’t used recently.
/skill-doctor
requires Claude Code v2.1.252 or later and isn’t available in sessions that skip
feature-flag fetching
. If you run
/skill-doctor
over
Remote Control
from your phone or browser, Claude Code replies
Skill usage reports are not available on this connection.
instead. Run
/skill-doctor
in the terminal on the machine where the session is running.
#### Evaluate and iterate on a skill
Seeing a skill trigger tells you Claude found it, not that it did what you intended. To know a skill is working, measure separately whether Claude invokes it on the prompts it should, and whether the output matches what you expect when it does.
The check for both is a baseline comparison. Collect a few realistic prompts, run each one in a fresh session with the skill available and again with it turned off, and compare the results. A fresh session matters because leftover context from authoring the skill will mask gaps in the written instructions.
How you turn the skill off for the second run depends on where it comes from:
Personal or project skill
: set it to
"off"
in
skillOverrides
.
Skill that a plugin provides
: use
claude plugin eval
, which repeats each run with no plugin loaded.
Two tools automate the baseline comparison. For a skill that ships in a
plugin
,
claude plugin eval
runs each prompt in an isolated session with and without the plugin, scores it with graders you define or that it writes for you, and exits non-zero below a threshold so you can gate CI on it. For iterating on a single skill inside a Claude Code conversation, the skill-creator plugin below runs a similar loop with its own
evals/evals.json
format. The two formats aren’t interchangeable.
##### Run evals with skill-creator
The
skill-creator
plugin
automates the comparison loop inside Claude Code. In the VS Code extension or the desktop app, install it from the official marketplace by following
Install a plugin
. In a terminal, start Claude Code by running
claude
, then enter this at its prompt:
/plugin install skill-creator@claude-plugins-official
If the install fails, match the message Claude Code reports:
Marketplace "claude-plugins-official" not found
: add the marketplace with
/plugin marketplace add anthropics/claude-plugins-official
, then retry the install.
Plugin "<name>" not found in marketplace "claude-plugins-official"
: your local copy of the marketplace catalog may be out of date. Refresh it with
/plugin marketplace update claude-plugins-official
, then retry the install. If the retry prints the same message, see
Plugin not found in marketplace
.
If the install summary reports
Run /reload-plugins to apply.
, Claude Code then runs that reload for you. If the reload warns that your next message would re-read the conversation, run
/reload-plugins --force
to make the plugin’s skills available in the current session. Then ask Claude to evaluate an existing skill, for example
evaluate my summarize-changes skill with skill-creator
. The plugin walks you through writing test cases and runs the loop:
Test cases
: stores prompts, input files, and expected behavior in
evals/evals.json
inside the skill directory
Isolated runs
: spawns a
subagent
per test case so each run starts with a clean context, and records token count and duration
Grading
: checks each assertion against the output and writes pass or fail with evidence to
grading.json
Benchmark
: aggregates pass rate, time, and tokens for with-skill versus without-skill into
benchmark.json
so you can compare the pass-rate improvement against the token and time overhead
Version comparison
: runs a blind A/B between two versions of the skill so you can confirm an edit is an improvement before committing it
Description tuning
: generates should-trigger and should-not-trigger prompts, measures the hit rate, and proposes description edits when the skill activates on the wrong requests
Review viewer
: opens an HTML report where you inspect each output and record qualitative feedback that the next iteration reads
For the eval file format and the full iteration workflow, see
Evaluating skill output quality
on agentskills.io. For background on the benchmark and comparison modes, see the
skill-creator announcement
.
#### Share skills
Skills can be distributed at different scopes depending on your audience:
Project skills
: Commit
.claude/skills/
to version control
Plugins
: Create a
skills/
directory in your
plugin
Managed
: Deploy organization-wide through
managed settings
#### Troubleshooting
##### Skill not triggering
If Claude doesn’t use your skill when expected:
Check the description includes keywords users would naturally say
Verify the skill appears in
What skills are available?
Try rephrasing your request to match the description more closely
Invoke it directly with
/skill-name
if the skill is user-invocable
If
/skill-name
isn’t recognized either, check whether Claude Code
refused the skill’s name
If the skill sets the
paths
field, see
Skill paths don’t match
If the frontmatter YAML is malformed, Claude Code loads the skill body with empty metadata, so
/skill-name
still works but Claude can’t match against your
description
. Run with
--debug
to see the parse error.
If the skill ships in a plugin, you can measure how often it triggers across realistic prompts rather than checking one at a time: write an eval case with a
tool_used: Skill
grader
and run it with
claude plugin eval
after each description change.
To find
SKILL.md
files whose frontmatter doesn’t parse, run
claude plugin validate
on the skills directory, for example
claude plugin validate .claude/skills
for project skills or
claude plugin validate ~/.claude/skills
for personal skills. Requires Claude Code v2.1.233 or later.
##### Skill paths don’t match
If a skill that sets the
paths
field doesn’t activate, check that its patterns are relative to your
primary working directory
. Also check that the files Claude reads, edits, or writes are inside that directory. Check against Claude’s current directory instead when:
A subagent from the Agent tool or from a workflow works on the files
You’re outside a Git repository
Claude ran
cd
into a directory you added outside your primary one, or into a nested repository or worktree
To have the skill activate for files in a sibling git worktree, start Claude Code in that worktree or
move the session there with
/cd
. If you add the worktree with
/add-dir
, also ask Claude to
cd
there.
##### Skill triggers too often
If Claude uses your skill when you don’t want it:
Make the description more specific
Add
disable-model-invocation: true
if you only want manual invocation
##### Claude stops following a skill
When Claude follows a skill in its first response and stops following it later, the fix depends on what it skipped or whether the conversation was compacted:
Claude skipped a rule that must hold every time
: move the rule into a
hook
in a
settings file
or a plugin’s
hooks/hooks.json
. Claude Code runs that hook when its event occurs, such as before a file edit, whether or not Claude is following the skill.
Claude skipped guidance it should apply with judgment
: word the guidance so it applies to the whole task, for example “Run the tests after every edit” rather than “Run the tests”. Claude Code adds the skill’s content to the conversation when the skill is invoked and
doesn’t re-read the file
on later turns.
The conversation was compacted
: invoke the skill again to restore its full content. After
compaction
, Claude Code
can keep only the start of an invoked skill
, so put the most important instructions near the top of
SKILL.md
.
##### Skill descriptions are cut short
Claude Code loads a listing of skill names and descriptions into context so Claude knows what’s available. The listing always contains every skill name, but if you have many skills, Claude Code drops some descriptions to fit the listing’s character budget, which removes the keywords Claude needs to match your request. The budget scales at 1% of the model’s context window. When the listing overflows, Claude Code drops descriptions starting with the skills you invoke least, so the skills you use most keep their full text.
Run
/doctor
for an estimate of the listing’s context cost and its biggest contributors. To find skills worth turning off, run
/skill-doctor
. When the listing exceeds its budget, Claude Code also writes a warning to the debug log, visible with
--debug
.
The Skills row in
/context
reports the size of the listing after the budget is applied, so it matches what the model receives. Before v2.1.196, the row counted the full text of every description and could show a value several times larger than the configured budget.
To raise the budget, set the
skillListingBudgetFraction
setting (for example,
0.02
= 2%) or the
SLASH_COMMAND_TOOL_CHAR_BUDGET
environment variable to a fixed character count. To free budget for other skills, set low-priority entries to
"name-only"
in
skillOverrides
so they list without a description. You can also trim the
description
and
when_to_use
text at the source: put the key use case first, since each entry’s combined text is capped at 1,536 characters regardless of budget. The cap is configurable with
skillListingMaxDescChars
.
##### Angle brackets in a skill description show as &lt; and &gt;
Claude Code displays
<
and
>
in the
description
and
when_to_use
fields as
&lt;
and
&gt;
. To show a placeholder such as
<branch>
, use square brackets or
argument-hint
:
Square brackets
: replace
<branch>
with
[branch]
, which displays as typed
argument-hint
: move the placeholder to a new
argument-hint: <branch>
line. It shows after the command name. If you also upload the skill to claude.ai or the Skills API,
check whether
argument-hint
is accepted there
first.
##### Personal skills disappeared
If skill folders you created in
~/.claude/skills/
are gone, look in
~/.claude/skills/.trash/
.
Before v2.1.280, a file named
manifest.json
in
~/.claude/skills/
caused Claude Code to move the skill folders that file listed into a timestamped folder under
~/.claude/skills/.trash/
, and those skills stopped loading.
To restore a skill, move its folder from the timestamped folder back into
~/.claude/skills/
. Do this before Claude Code
deletes it
.
#### Related resources
Debug your configuration
: diagnose why a skill isn’t appearing or triggering
Evaluating skill output quality
: the eval file format and iteration workflow on agentskills.io
Skill authoring best practices
: writing guidance that applies across Claude products
Subagents
: delegate tasks to specialized agents
Plugins
: package and distribute skills with other extensions
Hooks
: automate workflows around tool events
Memory
: manage CLAUDE.md files for persistent context
Commands
: reference for built-in commands and bundled skills
Permissions
: control tool and skill access
Claude Tag skills
: project skills committed to a repo also load when that repo is used in a Claude Tag channel

## Source (settings): https://docs.claude.com/en/docs/claude-code/settings

Settings files and precedence - Claude Code Docs
#### Documentation Index
Fetch the complete documentation index at:
/docs/llms.txt
Use this file to discover all available pages before exploring further.
Skip to main content
Assistant
Responses are generated using AI and may contain mistakes.
Settings are the JSON keys that change how Claude Code behaves: which model it starts with, what it can run without asking, which files it can’t read, how it looks in your terminal, and what your organization enforces.
To look up a specific key, go to
All settings
, which lists every key with the file you set it in, its default, and an example.
Claude Code reads settings from JSON settings files such as
~/.claude/settings.json
. It looks for them in a few locations, and
the file it reads a setting from decides who the setting applies to
. This page covers those files: which one to put a setting in, how to change a setting and confirm it applied, and which value Claude Code uses when the same key is set in more than one file.
Configure permissions
covers what Claude Code can run without asking and how to write
allow
,
ask
, and
deny
rules.
This page covers Claude Code running on your machine: the terminal, the
VS Code
and
JetBrains
extensions, and the
desktop app
, which all read the same settings files. A
cloud session
runs on a different machine and reads only some of them; see
Settings in cloud sessions
.
#### Settings files and who they affect
Claude Code reads settings from four files, and an organization can also deliver managed settings from the claude.ai console. Each source has a scope: the set of people and projects a setting saved in it applies to, whether that’s only you, everyone in a project, or everyone in your organization.
Scope
File
Who it affects
Use it for
User
~/.claude/settings.json
You, in every project on this machine
Personal preferences: theme, editor mode, default model, your own permission rules
Shared project
.claude/settings.json
Everyone working in the folder that contains it. In a git repository, commit it so teammates get it
Team permissions, hooks, plugins, and the environment variables the project needs
Project local
.claude/settings.local.json
You, in this one project only. Claude Code keeps it out of git when it creates the file; if you create it by hand, add it to
.gitignore
yourself
Personal overrides for one project, and testing before you share
Managed
managed-settings.json
and other
managed sources
Everyone your organization deploys it to;
Settings precedence
says what can override it
Security policy and compliance requirements
In the File column,
~/.claude
is the
.claude
folder in your home directory, and a bare
.claude
is the
.claude
folder inside your project.
##### Compare the scope of each settings file
Suppose you have three projects on your machine,
website/
,
api/
, and
acme-app/
, a teammate has their own clone of
acme-app/
, and you start a
cloud session
on
acme-app/
.
The graphic below shows which of those folders a setting applies in when you start Claude Code from them. Click a settings file to see the folders it reaches.
~/.claude/settings.json
: every project on your machine, and nothing on your teammate’s or in the cloud session
acme-app/.claude/settings.json
: your
acme-app/
. It reaches your teammate’s clone and the cloud session only if you commit the file to version control; until you do, it’s a file on your disk like any other and nobody else has it
acme-app/.claude/settings.local.json
: your
acme-app/
only. Claude Code adds it to your global git excludes the first time it writes the file, so it stays out of your commits; if you create the file by hand,
add it to
.gitignore
yourself
Managed settings
, whether a
managed-settings.json
file, an MDM policy, or
server-managed settings
from the claude.ai console: every project on every machine your organization deploys it to, or that you sign in to with your organization account. Only server-managed settings reach the cloud session
##### Find or create your settings files
Installing Claude Code doesn’t create any settings file. If your machine or project already has one, it came from one of these sources:
Managed
: your organization deploys it. You don’t create or edit it.
Shared project
: a project that already uses Claude Code may have one committed. If not, create it at
.claude/settings.json
in the project folder.
User
and
Project local
: create them yourself, or let Claude Code create them. It writes
~/.claude/settings.json
when you save a user setting, such as the theme. It writes
.claude/settings.local.json
when you give a standing approval on a permission prompt, such as “Yes, and don’t ask again” for a Bash command.
On Windows,
~/.claude
means
%USERPROFILE%\.claude
. To keep the home-directory files somewhere else, set
CLAUDE_CONFIG_DIR
; Claude Code then stores your settings, session history, and plugins there instead.
Claude Code also keeps a fifth file,
~/.claude.json
, that it writes for itself; you don’t need to edit it. It holds your account details,
MCP server
configurations, per-project state such as trust decisions, and the
global config keys
that
/config
writes for you.
##### Share settings with your team
Commit
.claude/settings.json
so everyone who clones the repository gets the same permissions, hooks, and plugin settings. Each teammate can still override it for themselves in their own
.claude/settings.local.json
, so personal exceptions don’t need a commit. For a complete team file, see
a team’s shared settings
.
Some of what you commit waits until each teammate
trusts the folder
, and a few keys never take effect from a repository file;
Troubleshoot a setting that doesn’t apply
covers both.
##### Keep personal settings out of a repository
To change a setting for yourself in one project, save it in
.claude/settings.local.json
inside the project. Claude Code applies that file over the committed
.claude/settings.json
, so if the committed file sets
"model": "claude-sonnet-5"
and you want Opus, put
"model": "claude-opus-5-5"
in your local file and only your sessions change.
Claude Code also writes to this file, keeps it out of your commits, and applies its allow rules without the trust step:
Claude Code writes it too.
When Claude asks permission to run a Bash command and you choose “Yes, and don’t ask again”, Claude Code saves that
permission approval
here as an
allow
rule.
You don’t need to gitignore it yourself, unless you created it by hand.
The first time Claude Code writes the file in a git repository that doesn’t already ignore it, it adds
**/.claude/settings.local.json
to your global git excludes file, so the file stays out of your commits in every repository. That file is
core.excludesFile
when your global git config sets it to an absolute or
~
-prefixed path; otherwise it’s
$XDG_CONFIG_HOME/git/ignore
, or
~/.config/git/ignore
when
XDG_CONFIG_HOME
is unset. If you created the file by hand and Claude Code hasn’t written to it yet, add it to
.gitignore
yourself.
Its allow rules don’t wait for trust while the file stays untracked.
Because the file is yours and not the repository’s, Claude Code applies its
allow
rules without the
workspace trust
step it requires for the committed file. If the file is tracked by git, the trust step applies to it too; see
When your local settings file needs trust
.
###### Where Claude Code keeps the local file in a git repository
When Claude asks permission to run a Bash command and you choose “Yes, and don’t ask again”, Claude Code saves that approval as an
allow
rule in
.claude/settings.local.json
. If you start Claude Code in a subdirectory of a git repository, it reads and writes that file at the repository root and applies the approval across the whole repository. In a
worktree
, it uses the file at the main checkout’s root.
Two rules qualify the root location:
When the file stays with
.claude/settings.json
instead
: outside a git repository, when the repository root is your home directory, on Windows, or when the repository root or its
.git
or
.claude
entry isn’t owned by your user.
Paths in the file don’t anchor at the repository root
: a permission rule that starts with
/
or a relative sandbox path
anchors at the session’s primary working directory
instead.
Before v2.1.211, Claude Code kept the file in the starting directory. It still reads a file an earlier version left there alongside the root file. If both files set the same single-value key, such as
model
, the root file’s value applies. Permission rules from both files combine unless
managed settings
restrict them. The Agent SDK’s
resolveSettings()
helper reads the file from the starting directory.
Claude Code reads the shared
.claude/settings.json
from the session’s
primary working directory
, so to use a file committed at the repository root, start Claude Code there. After you
move the session with
/cd
, Claude Code reads both project files from the new directory instead, placing the local file by the same rules. Reading them from the directory you moved to requires Claude Code v2.1.246 or later. For a worktree session that you start from the desktop app, see
What worktrees share with the main checkout
.
##### Check what your organization enforces
If your organization manages Claude Code, some settings are decided for you and nothing you put in your own files changes them. To see which, run
/status
: the
Setting sources
line names the managed source that applies to you.
What a developer can change
covers local admin rights and tools other than Claude Code.
Managed settings reach you through the
delivery mechanisms
on the managed settings page, most commonly:
Server-managed settings
, which Claude Code fetches from the claude.ai admin console or a self-hosted
Claude apps gateway
MDM or OS-level policies, and
managed-settings.json
files in a system directory
An embedding host such as Claude Desktop, through the SDK
managedSettings
option; see
Control policy from an embedding host
In a
Cowork
session that runs on your machine in the Claude Desktop app, Claude Code doesn’t fetch server-managed settings from the claude.ai admin console, and it reads policy deployed to your device unless your organization’s Claude Desktop configuration sets
requireCoworkFullVmSandbox
.
Where and when a policy applies
covers Cowork and cloud sessions.
If you’re the administrator,
Set up Claude Code for your organization
walks through choosing what to enforce, and
Deploy managed settings
covers delivery and how to confirm a policy is in force. For the warning the managed settings editor in the claude.ai admin console can show, see
Configure server-managed settings
.
#### Change a setting
You can change a setting from the
/config
menu, by editing a settings file, or for one session from the command line.
Claude Code’s system prompt isn’t published. To give Claude standing instructions, use
CLAUDE.md
files
or the
--append-system-prompt
flag.
##### Use the /config menu
Run
/config
inside Claude Code and open the
Config
tab. It lists a short set of personal options such as theme, editor mode, and verbose output, not every settings key. Select an option to change it; Claude Code saves it for you:
Most options
:
~/.claude/settings.json
Output style
:
.claude/settings.local.json
The
global config options
:
~/.claude.json
To set one option without the menu, pass
key=value
, such as
/config verbose=true
.
/config
is part of the terminal interface. The
VS Code
chat panel and the
desktop app
don’t open it; change settings there by editing a settings file or through those apps’ own settings.
##### Edit a settings file
Open the settings file for the scope you want in your editor and add or change a key. Settings files are strict JSON: a
//
comment or a trailing comma is a syntax error, and Claude Code reports the file as a
Settings Error
at the next start. For example, to let Claude Code run your lint and test commands without asking and stop it reading
.env
files, add this to
~/.claude/settings.json
:
~/.claude/settings.json
{
"$schema"
:
"https://json.schemastore.org/claude-code-settings.json"
,
"permissions"
: {
"allow"
: [
"Bash(npm run lint)"
,
"Bash(npm run test *)"
],
"deny"
: [
"Read(./.env)"
,
"Read(./.env.*)"
]
}
}
Each entry under
permissions
is a rule that names a tool and what it may do;
Configure permissions
explains the syntax. The
$schema
line points to the
published JSON schema
for Claude Code settings, which gives you autocomplete and inline validation in VS Code, Cursor, and any other editor that supports JSON schema. The schema can lag behind the newest CLI releases, so a validation warning on a recently documented key doesn’t mean your configuration is invalid.
After you save, run
/status
inside Claude Code to confirm the file loaded;
Confirm what loaded
says what the
Setting sources
line shows and how a broken file is reported.
For a complete personal file, team file, and organization file, each shown with a comment on every key it sets, see the
example settings files
.
##### Change a setting for one session
To try a value without saving it, set it when you start Claude Code. You have three ways to do it:
--settings
: pass a key as JSON, inline or as a path to a file. Claude Code applies it above your user, project, and local files and below managed settings. With
--settings
, you can’t set
Managed
or
Global config
keys or some user settings keys, such as
prependPlugins
.
A flag for that key
: some keys have their own flag, such as
--model
for
model
and
--effort
for
effortLevel
and
modelSettings
.
An environment variable
: export the key’s paired variable before you run
claude
, such as
ANTHROPIC_MODEL
for
model
.
Each key’s entry on the
settings reference
lists its per-session overrides and which one takes precedence, so check the entry for the key you want to change.
Commands you run inside a session mostly save your choice: when you change a setting in
/config
, Claude Code writes it to your settings files, and
/model
saves the value as your default for new sessions.
If you press
s
in the
/model
picker, Claude Code switches the model without saving it as your user default.
Adjust effort level
says which
/effort
picks Claude Code saves as your default for the model you’re using and which apply to the current session only.
For example, to start one session on Opus without changing your default:
claude
--settings
'{"model": "claude-opus-5-5"}'
##### When edits take effect
Claude Code watches your settings files and reloads them when they change, so it applies most edits to the running session without a restart, including edits to
permissions
,
hooks
, and credential helpers such as
apiKeyHelper
. Claude Code also loads a settings file you create mid-session if its folder existed when the session started. For the project’s
.claude/
folder, it loads the file even when you create the folder in the same session.
The reload covers user, project, local, and managed settings. Claude Code runs the
ConfigChange
hook
for direct edits to settings files, not for managed settings that arrive from MDM or the claude.ai console. Managed settings that arrive through MDM or from the claude.ai console reach a running session on a schedule rather than on save; the
delivery table
gives it per source.
Claude Code reads some keys only once, at session start, so an edit to one of them doesn’t reach the running session. Admin-side keys that also wait for a restart, such as
requiredMinimumVersion
, are listed under
where and when a policy applies
. The ones you’re most likely to edit mid-session:
model
: use
/model
to switch mid-session. Each model has its own prompt cache, so the first request after a switch re-reads the whole conversation uncached; see
Switching models
effortLevel
and
modelSettings
: use
/effort
to change effort mid-session
If you remove
permissions.blockReadsOutsideWorkingDirectories
mid-session, the file tools keep the block in the running session. To lift it, remove the key from every settings file that sets it, then restart each running session.
##### Confirm what loaded
Run
/status
inside Claude Code to see which settings sources are active. The
Status
tab includes a
Setting sources
line that lists the sources in use, such as
User settings
or
Project local settings
, and skips empty files. Settings you pass with the
--settings
flag show as
Command line arguments
.
When
managed settings
are in effect, the managed settings entry shows in parentheses how they reached your machine.
To list settings entries Claude Code rejected, run
claude doctor
.
##### Fix a broken settings file
Claude Code reports broken JSON and some invalid values at the start of an interactive session:
Settings Error
: a user, project, or local file has invalid JSON or a value the schema rejects. At the start of an interactive session Claude Code shows a dialog that lets you fix the file with Claude’s help, exit, or continue without the broken settings.
Settings Warning
: only individual entries fail, such as a malformed permission rule or an unknown hook event name. Claude Code skips those values and keeps the rest of the file in effect.
Managed settings
: Claude Code keeps enforcing the rest of the file.
Invalid entries in managed settings
says what it drops and which keys fall back to a stricter value until you fix them. For a managed settings document that isn’t valid JSON, see
Managed settings document could not be parsed
.
Configuration error
:
~/.claude.json
can’t be parsed. A
claude -p
run exits. See
Configuration error in ~/.claude.json
to restore an earlier copy. Claude Code copies the broken file to
~/.claude/backups/.claude.json.corrupted.<timestamp>
, and in an interactive session asks whether to exit and fix it or reset to the default configuration. When the file is blank and there’s no backup to restore, Claude Code starts with default settings.
After you continue, run
/status
to see the affected files and
claude doctor
for the details of each error.
###### Broken settings in a -p run
A
-p
run shows no dialog. Unless
a managed settings document can’t be parsed
, Claude Code skips a broken user, project, or local file or its broken values and continues with the rest.
With the default
text
output format
, stderr lists what didn’t load or was skipped:
These settings did not load, so nothing in them is in effect, including hooks, permission rules and sandbox settings, though environment variables they already set can stay:
/home/you/.claude/settings.json (cleanupPeriodDays): Expected number, but received string
These settings entries were skipped; the rest of each source is in effect:
/home/you/app/.claude/settings.json (permissions.allow): Invalid permission rule "Bash(ls) x" was skipped: Malformed Tool(content) rule. Rules take the form Tool or Tool(content) and must end at the closing ")"; parentheses inside the content are literal
Fix each problem listed, then start Claude Code again. For settings sent with applyFlagSettings, shown as SDK inline settings, send them again instead.
After a
-p
run that ignores a setting, run
claude doctor
from your terminal to see what it dropped.
#### Settings precedence
When the same key appears in more than one place, Claude Code uses the value from the highest level that sets it. The stack below shows the levels, highest on top; a key at a higher level overrides the same key anywhere below it.
In order, highest precedence first:
Managed settings
: what your organization deploys through a
managed-settings.json
file, an MDM policy, or
server-managed settings
. Nothing in your own settings files or
--settings
overrides a managed key. For the managed keys a flag such as
--model
can change for one session, see
What a developer can change
.
Command line
: JSON you pass with
--settings <file-or-json>
, for one session only. See
Change a setting for one session
.
Project local settings
(
.claude/settings.local.json
): your personal settings for this project.
Shared project settings
(
.claude/settings.json
): settings checked into source control.
User settings
(
~/.claude/settings.json
): your personal settings for every project.
Environment variables aren’t a level in this stack. When a behavior has both a shell variable and a settings key, which one applies is decided per pair, not by level:
ANTHROPIC_MODEL
exported in your shell applies over the
model
key from any file, while
ANTHROPIC_DEFAULT_MODEL
applies only when no file sets
model
. The
environment variables reference
says which keys have a pair and which one Claude Code reads first. An
env
block inside a settings file is an ordinary key and follows the levels above.
For a few security-sensitive keys, Claude Code honors a stricter value from a lower level over a managed value;
Exceptions to managed settings precedence
lists them.
##### Lists merge instead of overriding
When you set the same list key, such as
permissions.allow
, in more than one file, Claude Code combines the lists instead of picking one, so each file can add entries without removing another file’s. Four keys that hold model lists or per-model entries follow their own rules:
fallbackModel
is an ordered chain where position carries meaning, so Claude Code takes the whole value from the highest-precedence file that defines it.
modelPicker
holds one ordered list of rows plus a replace flag, so Claude Code never merges rows from two sources. It takes the whole value from the highest of managed settings,
--settings
, and user settings that defines it, and ignores the key in project and local settings. Requires Claude Code v2.1.242 or later.
availableModels
: when the managed settings Claude Code applies define it, Claude Code applies that list as-is and ignores entries you add in user, project, or local settings, unless an app that embeds Claude Code supplies its own model list; see
Exceptions to managed settings precedence
. Across managed sources the list never merges either;
how Claude Code combines managed sources
says which source’s list applies. Across non-managed scopes Claude Code merges the arrays as usual.
modelSettings
: Claude Code resolves it one model at a time, together with
effortLevel
. The
modelSettings
entry states which file’s value applies to a model.
##### Precedence examples
While Claude works, Claude Code shows a one-line tip under the spinner, such as “Use /config to change your default permission mode (including Plan Mode)”. Suppose you want those tips off, so you set
spinnerTipsEnabled
to
false
in
~/.claude/settings.json
. Each scenario below is something that can turn them back on, and what you can do about it.
###### Team settings override personal settings
Your team’s
.claude/settings.json
sets it to
true
. Claude Code uses the project value because shared project sits above user, so you see tips in that project and nowhere else.
You can get your value back: add
"spinnerTipsEnabled": false
to
.claude/settings.local.json
in that project. Project local sits above shared project, so your sessions there stop showing tips and your teammates’ sessions don’t change.
###### Organization settings override everything
If your organization’s managed settings set the
spinnerTipsEnabled
key to
true
, that value overrides user, project, and local settings and the
--settings
flag.
To turn the tips off, ask your administrator to change the managed value. Run
/status
to see which managed source applies.
###### The command line overrides your files for one session
You started the session with
claude --settings '{"spinnerTipsEnabled": true}'
. Command line sits above every file except managed, so that session shows tips even though your files say
false
.
You get your value back on the next session;
--settings
lasts one session and doesn’t write to any file.
###### A flag or environment variable sets the same thing
Some keys have a command line flag or an environment variable that overrides the settings value regardless of which file set it:
ANTHROPIC_MODEL
overrides the
model
setting, and
--model
overrides both for a session.
Whether you can get your value back depends on the key: unset the variable or drop the flag, and check the key’s entry on the
settings reference
and the variable’s row on the
environment variables reference
for which one Claude Code uses.
##### Troubleshoot a setting that doesn’t apply
When you set a key and Claude Code doesn’t behave as if you had, start with
/status
to see which files it loaded, then find your symptom below.
Debug your configuration
covers the wider checks, including a clean-configuration test.
###### A value you set is ignored
Something else is setting the same key, the file can’t set that value, or the file didn’t load:
A higher level sets it.
Another settings file, a
--settings
flag, or a managed source sets the key above yours; the
stack
says which. A flag or environment variable can also override the key on its own, decided key by key; the key’s entry on the
settings reference
says which one Claude Code uses, and the
env
entry
covers a managed
env
value versus a shell export.
A security key keeps its strict value.
For a few keys Claude Code honors the restrictive value from any file, so a project
true
for
disableClaudeAiConnectors
stays on; see
Exceptions to managed settings precedence
.
The file can’t set that value.
permissions.defaultMode
values
auto
and
bypassPermissions
don’t take effect from project or local settings; set them in user or managed settings instead, or pass
--permission-mode
for one session. Before v2.1.257,
bypassPermissions
took effect from any file.
A telemetry export variable in an
env
block doesn’t take effect from project or local settings either, apart from a few off values.
Variables Claude Code ignores in
env
lists the variables and those values.
The file is broken.
Invalid JSON or a rejected value makes Claude Code skip the file or the entry; see
Fix a broken settings file
.
###### A change you made in Claude Code is lost in new sessions
When you save a choice for new sessions from inside Claude Code, such as a default model with
/model
, Claude Code writes it to your user settings file,
~/.claude/settings.json
. If you can’t write to that file, for example because another tool generates it or links it to a read-only copy, the change applies to the current session and is gone in the next one. Set the key in the tool that generates the file, or replace the file with one you can write to.
If you can write to the file and the change still doesn’t last, check whether the change was
for one session only
or
a higher level sets the same key
. For the
model
key,
A new session starts on a different model than you picked
lists more causes.
###### A managed change hasn’t reached you
Managed sources reach a running session on the schedule in the
delivery table
, so restart the session first. If
/status
then names a different source than the one your administrator changed, a higher-priority source applies;
How Claude Code combines managed sources
gives the order.
###### A committed key doesn’t reach teammates
Two things keep a key in
.claude/settings.json
from applying for everyone who clones it:
Claude Code ignores the key in a repository file.
Look for
User, local, or managed
,
User or managed
,
User
,
Managed
, or
Global config
in the Scope column of the
settings index
. Those keys never apply from the shared file, apart from a few that a repository file can still switch off. Each of those entries says so on its Scope line.
Global config
keys apply only from
~/.claude.json
.
Inside the
env
key, the telemetry export variables never apply from the shared file either, apart from a few off values; see
Variables Claude Code ignores in
env
.
The key waits for trust.
permissions.allow
rules,
permissions.additionalDirectories
,
extraKnownMarketplaces
, and most
env
values apply only after each teammate
trusts the folder
. Until then they still see prompts and don’t get plugins from a marketplace the file declares.
deny
and
ask
rules apply right away.
###### Permission rules combine differently than you expected
You chose “Yes, and don’t ask again” on a permission prompt but still get prompted for the same tool.
That choice saved an
allow
rule to your local file, and an
allow
rule there doesn’t outrank an
ask
rule from a project or managed file;
how permission rules combine
explains the order. In the VS Code extension the approval card lets you pick the destination file, including the project’s shared file, which changes the rule for everyone; in the CLI, Claude Code writes only to your local file.
Your organization’s allow rules still apply alongside yours.
That’s expected: Claude Code merges
permissions.allow
across scopes. If your organization sets
allowManagedPermissionRulesOnly
, the key limits which of your own rules apply.
##### Exceptions to managed settings precedence
For a few keys whose values restrict a session, Claude Code honors a restrictive value from a scope that otherwise couldn’t override managed settings.
The following table lists those keys, the value Claude Code honors, and from where:
Key
Value Claude Code honors
Notes
disableClaudeAiConnectors
true
from any scope
Honored even when a managed source sets
false
disableRemoteControl
true
from any scope
Honored even when a managed source sets
false
. Requires Claude Code v2.1.339 or later
enableArtifact
false
from any scope, and
disableArtifact: true
from any scope
Honored even when a managed source sets
true
; nothing turns the
Artifact tool
back on. Requires Claude Code v2.1.242 or later
isolatePeerMachines
true
from any scope
Honored even when a managed source sets
false
permissions.blockReadsOutsideWorkingDirectories
true
from any scope
Honored even when a managed source sets
false
. Requires Claude Code v2.1.257 or later
permissions.blockWritesOutsideWorkingDirectories
true
from any scope
Honored even when a managed source sets
false
. Requires Claude Code v2.1.314 or later
permissions.denyInsteadOfPrompting
true
from
~/.claude/settings.json
or
--settings
Honored even when a managed source sets
false
. Requires Claude Code v2.1.319 or later
autoMode.classifyAllShell
true
from
~/.claude/settings.json
or
--settings
Honored even when a managed source sets
false
remoteControlAtStartup
false
from
.claude/settings.json
or
.claude/settings.local.json
Honored even when a managed source sets
true
; a project or local
true
is ignored. For a server-managed
true
, see
Enable Remote Control for all sessions
crossSessionInbound
A stricter value from
.claude/settings.json
or
.claude/settings.local.json
, on the
accept
<
hold
<
refuse
ladder
Honored over managed,
--settings
, and user values; a project or local value that isn’t stricter is ignored
useAutoModeDuringPlan
false
from any managed source,
--settings
,
~/.claude/settings.json
, or
.claude/settings.local.json
Honored even when the winning managed source sets
true
; a
false
in
.claude/settings.json
is ignored. See
the key’s entry
for when a user or local
false
doesn’t apply
syncClaudeAiSkills
false
from any managed source,
--settings
,
~/.claude/settings.json
, or
.claude/settings.local.json
Honored even when the winning managed source sets
true
; a
false
in
.claude/settings.json
is ignored
syncClaudeAiPlugins
false
from any managed source,
--settings
,
~/.claude/settings.json
, or
.claude/settings.local.json
Honored even when the winning managed source sets
true
; a
false
in
.claude/settings.json
is ignored
maxEffortLevel
A lower cap from any scope, including
--settings
Honored even when the managed settings Claude Code applies set a higher cap; the lowest cap applies. Requires Claude Code v2.1.267 or later
An app that runs Claude Code inside itself and sets
CLAUDE_CODE_PROVIDER_MANAGED_BY_HOST
is also an exception. Claude Code takes that app’s model configuration over the
model
,
fallbackModel
,
modelPicker
, and
modelOverrides
keys from every managed source, and over the model-selection variables in a managed
env
block, such as
ANTHROPIC_MODEL
and the
ANTHROPIC_DEFAULT_*_MODEL
family. Claude Code keeps a managed
availableModels
allowlist in force unless the app supplies its own.
#### Settings in cloud sessions
A
cloud session
runs in a
cloud environment
on a fresh clone of your repository. That changes which settings reach it:
Cloud threads in a project
: in a cloud thread in a
project
, none of a repository’s
.claude/settings.json
permission rules, hooks, or
env
apply, however many repositories the project has.
What threads pick up from your repositories
lists what to use instead.
Shared project settings
(
.claude/settings.json
): read if the session started with one repository and none was added since. Commit a setting there to apply it in those sessions. Some sessions, such as a project’s threads,
load less of the file
.
Shared project settings with several repositories
: in an Anthropic-hosted environment, a session with several repositories starts above the clones and reads only the
enabledPlugins
and
extraKnownMarketplaces
keys from each repository’s
.claude/settings.json
, not permission rules, hooks,
env
, or other keys. The marketplaces a repository declares still
aren’t added in a cloud session
. For a self-hosted environment, see
which repository’s settings apply
.
User and project local settings
(
~/.claude/settings.json
and
.claude/settings.local.json
): your copies aren’t read in the cloud environment. Both stay on your machine, and the local file isn’t in the clone.
Managed settings
: a
managed-settings.json
file or MDM profile on your device doesn’t reach a cloud session. Your organization’s
server-managed settings
do;
surface coverage
lists which cloud sessions receive them. A
self-hosted environment
also reads the managed settings file in its runner image.
How Claude Code combines managed sources
says when that file applies.
/config
: in your browser at claude.ai/code, opens
Settings > Code
. To change a setting for a cloud session, set an
environment variable
on the environment. In a session that reads your repository’s
.claude/settings.json
, you can instead commit the key to that file.
What carries over from your setup
lists the rest:
CLAUDE.md
, skills, MCP servers, plugins, and credentials.
#### What’s next
All settings
: every key, with where you set it and an example
Example settings files
: a personal file, a team file, and an organization’s managed file
Configure permissions
: allow, ask, and deny rules, and what Claude Code runs without asking
Environment variables
: the variables Claude Code reads and the
env
block
Debug your configuration
: when a setting doesn’t apply
Claude directory reference
: every file Claude Code reads, including subagents, MCP servers, plugins, and
CLAUDE.md

## Source (subagents): https://docs.claude.com/en/docs/claude-code/sub-agents

Create custom subagents - Claude Code Docs
#### Documentation Index
Fetch the complete documentation index at:
/docs/llms.txt
Use this file to discover all available pages before exploring further.
Skip to main content
Assistant
Responses are generated using AI and may contain mistakes.
Subagents are specialized AI assistants that handle specific types of tasks. Use one when a side task would flood your main conversation with search results, logs, or file contents you won’t reference again: the subagent does that work in its own context and returns only the summary. Define a custom subagent when you keep spawning the same kind of worker with the same instructions.
Each subagent runs in its own context window with a custom system prompt, specific tool access, and your
permission rules
. It also sends its own requests, which count toward the same
usage limits
as your main conversation. To see how a subagent saves context, open the
context window visualization
.
Subagents work within a single session. To run many independent sessions in parallel and monitor them from one place, see
background agents
. For separate sessions that pass messages to each other, see
cross-session messaging
. For a coordinated team of sessions Claude spawns and supervises, see
agent teams
.
Subagents help you:
Preserve context
by keeping exploration and implementation out of your main conversation
Enforce constraints
by limiting which tools a subagent can use
Reuse configurations
across projects with user-level subagents
Specialize behavior
with focused system prompts for specific domains
Control costs
by routing tasks to faster, lower-cost models like Haiku
Claude uses each subagent’s description to decide when to delegate tasks. When you create a subagent, write a clear description so Claude knows when to use it.
Those descriptions take up context, so keep them short. When the combined descriptions of your subagents other than the built-in ones exceed 15,000 tokens, Claude Code shows a
warning
. Trim the
description
fields of your subagents, and move detail into each subagent’s system prompt, which only loads when that subagent runs.
#### Built-in subagents
Claude Code includes built-in subagents that Claude automatically uses when appropriate. Each inherits the parent conversation’s permission rules; most run with a restricted tool set.
Explore and Plan start without your CLAUDE.md files and the git status snapshot to keep research fast and inexpensive. For the full breakdown of what reaches a subagent, see
what loads at startup
.
Explore
Plan
General-purpose
Other
A fast agent optimized for searching and analyzing codebases.
Model
: the
parent conversation’s
model. When the parent conversation runs Fable, Explore runs on Opus or stays on Fable, based on how you connect.
With a Claude subscription, an Anthropic Console account, or an
LLM gateway
reached through
ANTHROPIC_BASE_URL
, Explore runs on the Opus model that the
opus
alias
resolves to.
On Amazon Bedrock, Google Cloud’s Agent Platform, Microsoft Foundry,
Claude Platform on AWS
, or a
Claude apps gateway
, Explore stays on Fable.
Tools
: includes Bash and MCP tools; excludes Edit, Write, and NotebookEdit
Purpose
: file discovery, code search, codebase exploration
A
user or project subagent
named
Explore
overrides the built-in and keeps its own
model
field, so define one with
model: haiku
to run exploration on a lower-cost model. On a self-hosted runner with
--trust-workspace false
, Claude Code v2.1.349 and later ignore a project subagent that has a built-in name. To force one model onto every subagent, Explore included, see
Run every subagent on one model
.
Claude delegates to Explore when it needs to search or understand a codebase without making changes. This keeps exploration results out of your main conversation context.
When invoking Explore, Claude specifies a thoroughness level:
quick
for targeted lookups,
medium
for balanced exploration, or
very thorough
for comprehensive analysis.
A planning agent Claude can use during
plan mode
to design an implementation.
Model
: inherits from the
parent conversation
, unless you set
CLAUDE_CODE_SUBAGENT_MODEL
and
force it onto every subagent
Tools
: includes Bash and MCP tools; excludes Edit, Write, and NotebookEdit
Purpose
: designing implementation plans
A capable agent for complex, multi-step tasks that require both exploration and action.
Model
: the parent conversation’s model by default, following the
model order
Tools
: every tool
available to subagents
Purpose
: complex research, multi-step operations, code modifications
Claude delegates to general-purpose when the task requires both exploration and modification, complex reasoning to interpret results, or multiple dependent steps.
Claude Code includes additional helper agents for specific tasks.
Agent
Model
When Claude uses it
claude
None of its own; follows the
model order
when Claude spawns it as a subagent
When a task doesn’t fit a more specialized agent. A catch-all with every tool
available to subagents
. Also the default agent for a dispatched
background session
;
which permission mode it starts in
depends on how the session was started
statusline-setup
Sonnet
When you run
/statusline
to configure your status line
claude-code-guide
Haiku. The agent can switch if the
default Haiku
isn’t available in your cloud provider account or
LLM gateway
and you haven’t
pinned one
. It can then use the
CLAUDE_CODE_SUBAGENT_MODEL
variable’s value, or else your conversation’s model
When you ask questions about Claude Code features
web-fetch
Haiku, or the model of the conversation that starts it
when it can’t use Haiku
When Claude reads a web page in a
session that uses this subagent
Built-in subagents are registered by default in interactive sessions. You can restrict them with a deny rule or an environment variable:
To stop Claude from starting a specific built-in subagent with the
Agent tool
, add a deny rule as shown in
Disable specific subagents
.
To stop Claude from starting any subagent with the Agent tool, add the tool name
Agent
to the
permissions.deny
array.
To remove only the built-in
Explore
and
Plan
subagents, set
CLAUDE_CODE_DISABLE_EXPLORE_PLAN_AGENTS=1
. Claude reads and explores files directly instead of delegating to them. Requires Claude Code v2.1.198 or later.
In
non-interactive mode
and the
Agent SDK
, set
CLAUDE_AGENT_SDK_DISABLE_BUILTIN_AGENTS=1
to remove all built-in types and supply only your own.
An Agent tool call that omits
subagent_type
fails with
subagent_type is required
when the session has no
general-purpose
subagent to fall back on.
Beyond these built-in subagents, you can create your own with custom prompts, tool restrictions, permission modes, hooks, and skills.
#### Quickstart: create your first subagent
Subagents are Markdown files with YAML frontmatter. To create one, ask Claude to write it for you, or
write the file yourself
.
This walkthrough creates a user-level subagent that reviews code and suggests improvements.
1
Ask Claude to create the subagent
In Claude Code, describe the subagent you want and where to save it:
Create a personal code-improver subagent in ~/.claude/agents/ that scans
files and suggests improvements for readability, performance, and best
practices. It should explain each issue, show the current code, and
provide an improved version. Make it read-only and have it use Sonnet.
Claude writes the file with a
name
, a
description
, a
tools
list, a
model
, and a system prompt.
2
Review the file
Open
~/.claude/agents/code-improver.md
and confirm the frontmatter matches what you asked for. The result looks like this:
---
name
:
code-improver
description
:
Scans files and suggests improvements for readability, performance, and best practices. Use after writing or modifying code.
tools
:
Read, Grep, Glob
model
:
sonnet
---
You are a code improvement specialist. For each issue you find, explain
the problem, show the current code, and provide an improved version.
Because the file lives in
~/.claude/agents/
, the subagent is available in every project on your machine. To scope it to one project instead, move it to that project’s
.claude/agents/
directory.
Choose the subagent scope
compares the two.
3
Try it out
Ask Claude to delegate to the new subagent:
Use the code-improver agent to suggest improvements in this project
Claude delegates to your new subagent, which scans the codebase and returns improvement suggestions. In the transcript, the delegation appears as a tool call row showing the subagent’s name followed by a short task description, such as
code-improver(Suggest code improvements)
.
If Claude can’t find the new subagent, restart Claude Code and try again.
Running
/agents
prints a reminder to ask Claude or edit
.claude/agents/
and
~/.claude/agents/
directly.
On Claude Code v2.1.197 and earlier,
/agents
opens an interactive wizard with a
Running
tab that lists live subagents and a
Library
tab for creating, editing, and deleting them.
#### Configure subagents
A subagent’s file location determines who it’s available to, and its frontmatter determines what it can do.
##### Choose the subagent scope
Store subagent files in different locations depending on scope. When multiple subagents share the same name, Claude Code uses the one from the higher-priority location.
Location
Scope
Priority
How to create
Managed settings
Organization-wide
1 (highest)
Deployed via
managed settings
--agents
CLI flag
Current session
2
Pass JSON when launching Claude Code
.claude/agents/
Current project
3
Ask Claude, or create the file manually
~/.claude/agents/
All your projects
4
Ask Claude, or create the file manually
Plugin’s
agents/
directory
Where plugin is enabled
5 (lowest)
Installed with
plugins
Project subagents
(
.claude/agents/
) are ideal for subagents specific to a codebase. Check them into version control so your team can use and improve them collaboratively.
Project subagents are discovered by walking up from the current working directory, so every
.claude/agents/
between there and the repository root is scanned. When more than one of these nested directories defines the same
name
, Claude Code uses the definition closest to the working directory.
When you add a directory with
--add-dir
or
/add-dir
, Claude Code also loads its
.claude/agents/
folder, alongside your project subagents. See
Additional directories
for which other configuration types load from
--add-dir
. To share subagents across projects without
--add-dir
, use
~/.claude/agents/
or a
plugin
.
User subagents
(
~/.claude/agents/
) are personal subagents available in all your projects.
Claude Code scans
.claude/agents/
and
~/.claude/agents/
recursively, so you can organize definitions into subfolders such as
agents/review/
or
agents/research/
. The subdirectory path doesn’t affect how a subagent is identified or invoked, because identity comes only from the
name
frontmatter field.
Keep
name
values unique across subfolders. If two files under the same
.claude/agents/
directory declare the same name, Claude Code loads only one of them. The
/doctor
setup checkup reports files in the same directory that share a name and proposes renaming or removing all but one.
Plugin
agents/
directories are also scanned recursively. Unlike project and user scopes, a subfolder inside a plugin’s
agents/
directory becomes part of the
scoped identifier
: a file at
agents/review/security.md
in plugin
my-plugin
registers as
my-plugin:review:security
.
CLI-defined subagents
are passed as JSON when launching Claude Code. They exist only for that session and aren’t saved to disk, making them useful for quick testing or automation scripts. You can define multiple subagents in a single
--agents
call:
macOS, Linux, WSL
Windows PowerShell
claude
--agents
'{
"code-reviewer": {
"description": "Expert code reviewer. Use proactively after code changes.",
"prompt": "You are a senior code reviewer. Focus on code quality, security, and best practices.",
"tools": ["Read", "Grep", "Glob", "Bash"],
"model": "sonnet"
},
"debugger": {
"description": "Debugging specialist for errors and test failures.",
"prompt": "You are an expert debugger. Analyze errors, identify root causes, and provide fixes."
}
}'
claude
--
agents
@'
{
"code-reviewer": {
"description": "Expert code reviewer. Use proactively after code changes.",
"prompt": "You are a senior code reviewer. Focus on code quality, security, and best practices.",
"tools": ["Read", "Grep", "Glob", "Bash"],
"model": "sonnet"
},
"debugger": {
"description": "Debugging specialist for errors and test failures.",
"prompt": "You are an expert debugger. Analyze errors, identify root causes, and provide fixes."
}
}
'@
In
non-interactive mode
,
--agents
also accepts the path to a JSON file holding the same object, for definitions too large to pass on the command line. For example,
claude -p --agents ./agents.json "Review my changes"
reads the definitions from that file. In an interactive session, Claude Code refuses a file path. The file form requires Claude Code v2.1.281 or later.
Each top-level key in the JSON is an agent’s name, and its value is that agent’s definition. Don’t start a name with
-
. A definition takes these fields:
prompt
: the agent’s system prompt, equivalent to the markdown body in file-based subagents.
prompt
may be empty. If you select an agent with an empty
prompt
and no
memory
field as the session’s agent with
--agent
, the session’s system prompt is left unchanged. An empty
prompt
requires Claude Code v2.1.281 or later.
Frontmatter fields
:
description
,
tools
,
disallowedTools
,
model
,
permissionMode
,
mcpServers
,
hooks
,
maxTurns
,
autoCompactWindow
,
skills
,
initialPrompt
,
memory
,
effort
,
background
,
omitClaudeMd
, and
isolation
.
Ignored fields
:
color
and
experimental
aren’t accepted here and are ignored rather than rejected.
For what Claude Code does with a value it can’t load, and the flags and environment variable that skip that check, see
Invalid --agents configuration
.
Managed subagents
are deployed by organization administrators. Place markdown files in
.claude/agents/
inside the
managed settings directory
, using the same frontmatter format as project and user subagents. Managed definitions take precedence over project and user subagents with the same name.
Plugin subagents
come from
plugins
you’ve installed. They load automatically alongside your custom subagents and appear in the @-mention typeahead under their scoped name. See the
plugin components reference
for details on creating plugin subagents.
For security reasons, plugin subagents don’t support the
hooks
,
mcpServers
, or
permissionMode
frontmatter fields. These fields are ignored when loading agents from a plugin. If you need them, copy the agent file into
.claude/agents/
or
~/.claude/agents/
. You can also add rules to
permissions.allow
in
settings.json
or
settings.local.json
, but these rules apply to the entire session, not only the plugin subagent.
If you’re the plugin’s author, ship the hooks in the plugin’s
hooks/hooks.json
and the MCP servers in its
.mcp.json
instead. They apply whenever the plugin is enabled rather than only inside the subagent.
You can also reuse a subagent definition as an
agent team
teammate: name the subagent type when you ask Claude to spawn the teammate, and Claude Code applies parts of that definition to it.
Use subagent definitions for teammates
says which scopes and which parts apply in each display mode.
##### Write subagent files
Subagent files use YAML frontmatter for configuration, followed by the system prompt in Markdown:
Claude Code watches
~/.claude/agents/
and
.claude/agents/
. When you add or edit a subagent file on disk, or ask Claude to write one for you, Claude Code detects the change within a few seconds and the next delegation uses the updated definition, with no restart needed.
Some cases still need a restart:
Claude Code doesn’t watch
.claude/agents/
inside directories added with
--add-dir
or
/add-dir
, so after adding or editing a subagent there, restart to load the change.
Sessions started with
--disable-slash-commands
don’t watch these directories at all.
.claude/agents/code-reviewer.md
---
name
:
code-reviewer
description
:
Reviews code for quality and best practices
tools
:
Read, Glob, Grep
model
:
sonnet
---
You are a code reviewer. When invoked, analyze the code and provide
specific, actionable feedback on quality, security, and best practices.
The frontmatter defines the subagent’s metadata and configuration. The body becomes the system prompt that guides the subagent’s behavior. Subagents receive this system prompt plus basic environment details like the working directory, not the Claude Code system prompt.
In
non-interactive mode
, pass
--append-subagent-system-prompt
to append your text to the end of every subagent’s system prompt, nested subagents included, apart from a
forked subagent
, which reuses the conversation’s own prompt. Requires Claude Code v2.1.205 or later. If your text is too long to pass on the command line, save it to a file and pass the path with
--append-subagent-system-prompt-file
instead. The file flag requires Claude Code v2.1.261 or later.
A subagent starts in the main conversation’s current working directory. Within a subagent,
cd
commands don’t persist between Bash or PowerShell tool calls and don’t affect the main conversation’s working directory. To give the subagent an isolated copy of the repository instead, set
isolation: worktree
.
A subagent with
isolation: worktree
runs its Bash and PowerShell commands inside its worktree. A command whose working directory resolves to your main checkout instead, for example because the worktree directory was removed while the subagent was running, fails with an error.
This working-directory check covers the whole repository containing the directory you launched Claude Code from. When your session runs in a linked
worktree
of its own, the check also covers the main checkout that worktree is linked from.
Which checks can block a command depends on the tool:
Bash and
Monitor
: the working directory, and whether the command’s text points git at the main checkout
PowerShell
: only the working directory
For what the checks look for and what they miss, see
How Claude Code enforces isolation
.
When the main conversation itself runs isolated in a worktree, Claude Code applies the same checks to the session and to every subagent it spawns, including subagents without
isolation: worktree
; see
How Claude Code enforces isolation
.
##### Frontmatter reference
Configure a subagent with YAML
frontmatter
between
---
markers at the top of its file, and write its system prompt as Markdown after the closing
---
. Only
name
and
description
are required.
Multi-word field names use camelCase, such as
maxTurns
and
disallowedTools
, and must match the table exactly: Claude Code ignores a field it doesn’t recognize without reporting an error.
To find a misspelled top-level field in a subagent that loaded, run
claude --debug
in your shell and search the debug log at
~/.claude/debug/<session-id>.txt
for
does not recognize or apply
. Requires Claude Code v2.1.296 or later.
To find out why a subagent file didn’t load, see
Subagent files Claude Code skips
.
Field
Required
Description
name
Yes
Unique identifier of at most 256 characters, such as
code-reviewer
or
reviewer-v2
.
Hooks
receive this value as
agent_type
. The filename doesn’t have to match. Names can’t contain
:
, which is reserved for
plugin-scoped identifiers
such as
my-plugin:reviewer
description
Yes
When Claude should delegate to this subagent
tools
No
Tools
the subagent can use, as a comma-separated string such as
Read, Grep, Bash
or a YAML list. Inherits every tool available to subagents if omitted. If no entry in the list resolves to a tool, the subagent usually
fails to launch
with an error naming the entries. To preload Skills into context, use the
skills
field rather than listing
Skill
here
disallowedTools
No
Tools to deny, removed from inherited or specified list. Same format as
tools
. An entry with a specifier, such as
Bash(git push *)
, still
removes the whole tool
model
No
Model
to use:
sonnet
,
opus
,
haiku
,
fable
, a full model ID such as
claude-opus-5-5
, or
inherit
. When you omit it, Claude Code picks the model in the
subagent model order
permissionMode
No
Permission mode
:
default
,
acceptEdits
,
auto
,
dontAsk
,
bypassPermissions
,
plan
, or
manual
as an alias for
default
. Ignored for
plugin subagents
maxTurns
No
Maximum number of agentic turns before the subagent stops. When the subagent reaches the limit, Claude Code returns its output marked as partial, and Claude can
resume it
to continue. The partial marking requires Claude Code v2.1.246 or later
autoCompactWindow
No
Lower the
auto-compact window
for this subagent to a token count of
100000
or more. Requires Claude Code v2.1.296 or later
skills
No
Skills
to preload into the subagent’s context at startup. The full skill content is injected, not only the description. Subagents can still invoke unlisted project, user, and plugin skills through the Skill tool
mcpServers
No
MCP servers
to add to any that this subagent inherits. Each entry is the name of an already-configured server, such as
"slack"
, or an inline definition with the server name as key and a full
MCP server config
as value. Ignored for
plugin subagents
hooks
No
Lifecycle hooks
scoped to this subagent. Ignored for
plugin subagents
memory
No
Persistent memory scope
:
user
,
project
, or
local
. Enables cross-session learning
background
No
Set to
true
to keep this subagent in the background even when Claude asks to wait for it. By default, custom subagents Claude spawns from the main conversation already
start in the background
omitClaudeMd
No
Set to
true
to start this subagent without the user, project, and local CLAUDE.md files in its
initial context
;
managed policy files
still load, except for
managed subagents
. Use it for subagents that take everything they need from the delegation prompt. Ignored when the agent runs as the main session agent via
--agent
or the
agent
setting. Requires Claude Code v2.1.271 or later
effort
No
Effort level when this subagent is active. Overrides the session effort level, but not the
CLAUDE_CODE_EFFORT_LEVEL
environment variable. Options:
low
,
medium
,
high
,
xhigh
,
max
; available levels depend on the model. See
Choose an effort level
isolation
No
Set to
worktree
to run the subagent in a temporary
git worktree
, giving it an isolated copy of the repository. By default, the copy branches from your
default branch
rather than the parent session’s
HEAD
. Claude Code
can remove the worktree
if the subagent makes no changes
color
No
Display color for the subagent in the task list and transcript. Accepts
red
,
blue
,
green
,
yellow
,
purple
,
orange
,
pink
, or
cyan
initialPrompt
No
Auto-submitted as the first user turn when this agent runs as the main session agent (via
--agent
or the
agent
setting).
Commands
and
skills
are processed. Prepended to any user-provided prompt. Ignored for
plugin subagents
experimental
No
Map of experimental options. Set its
cacheTtl
key to
5m
or
1h
to choose the
prompt cache lifetime
for this subagent’s requests, at the frontmatter’s place in the
cache lifetime precedence
. Claude Code ignores any other value, ignores
1h
while your Claude subscription is using usage credits, and reads the field only from subagent files. Requires Claude Code v2.1.248 or later
Write
cacheTtl
inside the
experimental
map, not at the top level of the frontmatter.
---
name
:
repo-auditor
description
:
Audits a large repository and reports what it finds
experimental
:
cacheTtl
:
1h
---
###### Subagent files Claude Code skips
Claude Code skips a file in a project, user, or managed
agents
directory, or in one under a directory you add with
--add-dir
, when the frontmatter has any of these problems:
No
name
: Claude Code treats the file as documentation kept beside your agents.
An opening
---
that isn’t the file’s first line
: Claude Code reads the file as having no frontmatter and treats it as documentation.
A
name
that starts with
-
, contains
:
, or is longer than 256 characters
: Claude Code skips the file and writes an error to the debug log.
A
name
but no
description
: Claude Code skips the file and writes the reason to the debug log.
YAML that doesn’t parse
: Claude Code reads no fields from the file, skips it, and writes the parse error to the debug log.
To see the debug log, run Claude Code with
--debug
.
A
plugin subagent
whose frontmatter has no
name
or doesn’t parse can still load, under its filename.
###### Check an agents directory before a session
To find files in an
agents
directory whose frontmatter doesn’t parse, run
claude plugin validate
against the directory, for example
.claude/agents
or
~/.claude/agents
. Claude Code checks only
the directory you name
, and doesn’t flag a file whose frontmatter parses but has no
name
.
##### Choose a model
By default, a subagent you define runs on the same model as the conversation that starts it. To choose its model yourself, set the
model
field in its definition to one of these values:
Model alias
:
sonnet
,
opus
,
haiku
, or
fable
Full model ID
: a value the
--model
flag accepts, such as
claude-opus-5-5
or
claude-sonnet-5
inherit
: the main conversation’s model, or the spawning subagent’s model for a
nested subagent
When more than one source sets a model, Claude Code uses the first in this order:
The per-invocation
model
parameter, which Claude can pass when it starts the subagent. On an Agent tool call, the parameter takes a model alias, not a full model ID or
inherit
.
The
model
field in the subagent’s definition, including
inherit
The
CLAUDE_CODE_SUBAGENT_MODEL
environment variable
The main conversation’s model, or the spawning subagent’s model for a nested subagent
If Claude passed an alias, the subagent keeps that alias when it
resumes or receives a follow-up message
. If an installed
mod
sets a model in its
agent.spawn
hook, Claude Code uses that model in place of the per-invocation parameter.
Setting
CLAUDE_CODE_SUBAGENT_MODEL
by itself doesn’t change the model the built-in Explore and Plan subagents run on. To change it, see
Run every subagent on one model
.
###### Which model a nested subagent runs on
By default, a
nested subagent
you define runs on the model of its parent, the subagent that spawned it. To run the nested subagent on another model, set its
model
field to that model.
For example, suppose your main conversation runs on Opus and starts a reviewer subagent on Haiku. By default, these subagents run on Haiku when the reviewer spawns them:
A subagent with
model: inherit
or no
model
field
The built-in Explore, Plan, and general-purpose subagents
A
fork
###### Check a subagent’s model
To check which model a subagent is running on, run
/tasks
. Claude Code names the model on the subagent’s row, and adds the
effort level
set for that subagent, if any. Requires Claude Code v2.1.242 or later.
###### Run every subagent on one model
To apply one model to every subagent,
teammate
, and
workflow agent
, set
CLAUDE_CODE_SUBAGENT_MODEL
to that model and
CLAUDE_CODE_SUBAGENT_MODEL_FORCE
to
1
. Requires Claude Code v2.1.257 or later.
For example, to run every subagent on Haiku, set both variables in the
env
block of a
settings file
:
{
"env"
: {
"CLAUDE_CODE_SUBAGENT_MODEL"
:
"haiku"
,
"CLAUDE_CODE_SUBAGENT_MODEL_FORCE"
:
"1"
}
}
To check that the setting took effect, run
/tasks
while a subagent is running. The subagent’s row shows the model it runs on.
While
CLAUDE_CODE_SUBAGENT_MODEL_FORCE
is
on
, Claude Code ignores the
model
field in subagent definitions, and Claude can’t pass a model when it starts a subagent. The following subagents still run on their parent conversation’s model:
A
fork
A
skill that runs in a subagent
with
model: inherit
If you set only
CLAUDE_CODE_SUBAGENT_MODEL_FORCE
, subagents run on the main conversation’s model, except that the built-in Explore subagent runs on the
model listed for it under Built-in subagents
.
###### Which version a model alias selects
By default, a subagent with a model alias runs on the
version the alias points to
. With a family alias such as
opus
in the
model
field or per-invocation parameter, the subagent runs on its parent conversation’s model in two cases:
Same family
: for example, if your main conversation runs on
claude-opus-4-7
, a subagent with
model: opus
runs on that version too. To run another version, set a full model ID in the
model
field.
Unknown family
: Claude Code can’t tell the parent model’s family, such as with an Amazon Bedrock ARN it
can’t look up
. This case applies only to the
opus
alias on
a provider other than the Anthropic API
. To choose the Opus version, set
ANTHROPIC_DEFAULT_OPUS_MODEL
.
###### When an allowlist blocks a subagent model
If an
availableModels
allowlist in your settings blocks the model set for a subagent other than
web-fetch
, the subagent runs on the first of these that applies:
For a blocked family alias, the newest permitted version in that family, on
providers that support this substitution
The model in
CLAUDE_CODE_SUBAGENT_MODEL
, if you set it, under these same rules
The main conversation’s model, or the spawning subagent’s model for a nested subagent
For a top-level subagent in an interactive session, a warning names the requested model and its replacement. To run a particular model, change the blocked value to one the allowlist permits.
##### Extended thinking in subagents
Subagents inherit your main conversation’s
extended thinking
configuration. There is no per-subagent thinking setting.
##### Choose an effort level
To run a subagent at its own
effort level
, set the
effort
field in its definition.
When you ask Claude to run a non-fork subagent at a specific effort level, it can also pass an
effort
parameter for that invocation. The parameter overrides the
effort
field and stays in effect when the subagent is
resumed
. The
CLAUDE_CODE_EFFORT_LEVEL
environment variable takes precedence over both. The per-invocation parameter requires Claude Code v2.1.292 or later.
###### When a subagent has no effort field or parameter
A subagent other than a fork, forked skill, or
teammate
runs at the first of these that applies to it:
The level in
CLAUDE_CODE_EFFORT_LEVEL
, if you set it
The
effort
set for the
subagent that spawned it
, or a level set only for the current turn, such as a
skill’s
effort
The level in
CLAUDE_CODE_SUBAGENT_EFFORT
, if you set it
With none of these, a subagent on the main conversation’s model runs at the level you pick in the session, such as with
/effort
, or set with
--effort
. On another model,
that level doesn’t apply
. To choose its level, set the
effort
field.
##### Control subagent capabilities
You can control what subagents can do through tool access, permission modes, and conditional rules.
###### Available tools
Subagents inherit the
built-in tools
and MCP tools available in the main conversation, narrowed by two filters. The first removes a short list of tools from every subagent. The second reduces the built-in tool set for subagents that run in the
background
, which is the default.
On macOS, Linux, and WSL, a subagent can also receive the Glob and Grep tools when the main conversation doesn’t have them, as described under
Glob tool behavior
.
Forks
skip both filters and receive their parent conversation’s exact tool pool. The first filter removes these tools, even when listed in the
tools
field:
Agent
, when the subagent is at the
depth limit
; in a
fork
the tool stays listed but returns an error instead of spawning
AskUserQuestion
CodeHost
EndConversation
, which can end only the main conversation; see
EndConversation tool behavior
EnterPlanMode
ExitPlanMode
, unless the subagent’s
permissionMode
is
plan
propose_skills
ScheduleWakeup
WaitForMcpServers
Workflow
The second filter applies to subagents running in the background.
Agent
and
ExitPlanMode
follow the first filter’s conditions wherever the subagent runs. A background subagent keeps every MCP tool, and
SubagentHandback
if it reports through that tool. It also keeps
Read
,
Grep
,
Glob
,
LSP
,
Bash
,
PowerShell
,
Edit
,
Write
,
NotebookEdit
,
WebFetch
,
WebSearch
,
TodoWrite
,
Skill
,
ToolSearch
,
EnterWorktree
,
ExitWorktree
,
Monitor
,
TaskStop
,
SendMessage
,
Artifact
,
ListPlugins
,
ListSkills
,
SearchPlugins
,
SearchSkills
, and
REPL
.
Don’t rely on other built-in tools in a background subagent: Claude Code removes most of them, whether inherited or listed in the
tools
field. The removal reports no error unless it leaves the
tools
list
resolving to nothing
.
Before v2.1.280, background subagents couldn’t use
LSP
.
ListAgents
follows these filters like any built-in tool: a foreground subagent inherits it in sessions where cross-session messaging is enabled, and a background subagent doesn’t keep it.
Teammates in
agent teams
additionally keep the task tools and cron tools:
TaskCreate
,
TaskGet
,
TaskList
,
TaskUpdate
,
CronCreate
,
CronDelete
, and
CronList
. In a
session without the Task tools
, Claude Code doesn’t provide the task tools to subagents either, even when the subagent runs a different model. An in-process teammate follows your session the same way. To find out whether a split-pane teammate has the task tools, see
Task tool availability
.
In a session where Claude reads web pages through the built-in
web-fetch
subagent
, the main conversation has no
WebFetch
tool of its own, and neither do
forks
or
teammates
. Other subagents that Claude starts with the Agent tool can still call
WebFetch
themselves.
###### Restrict which tools a subagent can use
To restrict a subagent’s tools, use the
tools
or
disallowedTools
field. If both are set,
disallowedTools
is applied first, then
tools
is resolved against the remaining pool. A tool listed in both is removed.
This example sets
tools
to Read, Grep, Glob, and Bash. The subagent can still change files through Bash:
---
name
:
safe-researcher
description
:
Research agent with restricted capabilities
tools
:
Read, Grep, Glob, Bash
---
This example uses
disallowedTools
to inherit the subagent’s tool pool except Write and Edit. The subagent keeps Bash, MCP tools, and the rest of its pool:
---
name
:
no-writes
description
:
Inherits the available tools except file writes
disallowedTools
:
Write, Edit
---
When nothing in the
tools
list resolves to a tool, for example because every entry is misspelled or names a tool that isn’t available to subagents, Claude Code usually refuses to launch the subagent and the Agent tool returns an error naming the unresolved entries; see
Agent would be spawned with zero tools
for the message and how to fix each entry.
The
tools
and
disallowedTools
fields also take entries for a whole MCP server:
Goal
Field
Example entry
Give the subagent every tool from one server
tools
mcp__github__*
Withhold one server’s tools
disallowedTools
mcp__github
or
mcp__github__*
Withhold every MCP tool from any server
disallowedTools
mcp__*
This example removes every tool from the
github
MCP server while keeping tools from other servers and the built-in tools in the subagent’s pool:
---
name
:
local-only
description
:
Inherits every tool except those from the github MCP server
disallowedTools
:
mcp__github
---
A
disallowedTools
entry with a specifier, such as
Bash(git push *)
, still removes the whole tool from the subagent, not only the matching commands. To keep Bash and block specific commands, add a
Bash deny rule
such as
Bash(git push *)
to
permissions.deny
in your settings. The rule applies to the main conversation and to subagents.
###### MCP server names that contain a double underscore
If a subagent gets none of the tools from an MCP server whose name contains
__
, such as
reports__v2
, check the subagent’s
mcp__
entries:
In
tools
: write
mcp__
followed by the
server’s whole name
and
__*
, as in
mcp__reports__v2__*
. Without the trailing
__*
,
mcp__reports__v2
matches none of that server’s tools.
In
disallowedTools
: look for
mcp__reports
or
mcp__reports__*
, the entries that withhold a server named
reports
. With either entry, the subagent loses every
reports__v2
tool as well, because those tool names also begin with
mcp__reports__
. To withhold only the
reports
server’s tools, list them one by one instead, such as
mcp__reports__run_query
.
###### Restrict which subagents can be spawned
When an agent runs as the main thread with
claude --agent
, it can spawn subagents using the Agent tool. To restrict which subagent types it can spawn, use
Agent(agent_type)
syntax in the
tools
field.
In version 2.1.63, the Task tool was renamed to Agent. Existing
Task(...)
references in settings and agent definitions still work as aliases.
This example names
worker
and
researcher
as the subagent types for the
coordinator
agent:
---
name
:
coordinator
description
:
Coordinates work across specialized agents
tools
:
Agent(worker, researcher), Read, Bash
---
To block specific agents while allowing all others, use
permissions.deny
instead.
To allow spawning any subagent without restrictions, use
Agent
without parentheses:
tools
:
Agent, Read, Bash
If you omit
Agent
from the
tools
list entirely, the agent can’t spawn any subagents with the Agent tool.
The
Agent(agent_type)
allowlist syntax applies only to an agent running as the main thread with
claude --agent
. In a subagent definition, listing
Agent
in
tools
lets that subagent spawn subagents of its own while the
depth limit
allows it, but any type list inside the parentheses is ignored.
###### Scope MCP servers to a subagent
Use the
mcpServers
field to give a subagent access to
MCP
servers that aren’t available in the main conversation. Inline servers defined here are connected when the subagent starts, subject to the
trust rule for the agent file’s folder
, and disconnected when the last agent using them finishes. String references share the parent session’s connection.
The
mcpServers
field applies in both contexts where an agent file can run:
As a subagent, spawned through the Agent tool or an @-mention
As the main session, launched with
--agent
or the
agent
setting
When the agent is the main session, inline server definitions connect at startup alongside servers from
.mcp.json
and settings files, under the same
trust rule for the agent file’s folder
. In
/mcp
, a remote (HTTP or SSE) server you’ve used before can show the
cached
status
instead.
Each entry in the list is either an inline server definition or a string referencing an MCP server already configured in your session:
---
name
:
browser-tester
description
:
Tests features in a real browser using Playwright
mcpServers
:
# Inline definition: scoped to this subagent only
-
playwright
:
type
:
stdio
command
:
npx
args
: [
"-y"
,
"@playwright/mcp@latest"
]
# Reference by name: reuses an already-configured server
-
github
---
Use the Playwright tools to navigate, screenshot, and interact with pages.
Inline definitions use the same schema as
.mcp.json
server entries, keyed by the server name, and support the
stdio
,
http
,
sse
, and
ws
types.
To keep an MCP server out of the main conversation entirely and avoid its tool descriptions consuming context there, define it inline here rather than in
.mcp.json
.
The MCP restrictions that apply to the main session also cover servers declared in subagent frontmatter:
--strict-mcp-config
and
--bare
Enterprise managed MCP configuration
allowedMcpServers
and
deniedMcpServers
policies
When one of these blocks a server, Claude Code skips it and shows a warning naming the blocked servers.
Managed-settings restrictions apply to every subagent regardless of how it is defined.
--strict-mcp-config
doesn’t filter servers you pass inline via
--agents
or the SDK
agents
option, since those are explicit caller input.
###### Trust required for inline MCP servers
Claude Code loads an
inline MCP server
from an agent file in your project’s
.claude/agents/
directory, or in an
--add-dir
directory’s
.claude/agents/
, only after you
trust the folder the agent file came from
. Before v2.1.238, Claude Code loaded these servers without checking trust.
Trust that doesn’t count
: a parent folder’s trust, and the automatic trust a
-p
or SDK session gets for
hooks in settings files
Until then
: Claude Code skips every inline server in that agent file and writes the exact
projects["<path>"].hasTrustDialogAccepted
key for
~/.claude.json
to the debug log
--add-dir
directories
: a directory outside your trusted workspace’s repository needs its own trust entry, since its
.claude/agents/
files don’t inherit your workspace’s trust
Claude Code loads two kinds of server without checking trust for the folder the agent file came from:
A name that references a server you already configured
An inline server in an agent file from
~/.claude/agents/
, in one you pass with
--agents
or the SDK
agents
option, or in one that managed settings supplies
###### Permission modes
Set
permissionMode
to choose the permission mode a subagent runs in. Use the modes’ config values, so Manual mode is
default
. If you leave it unset, the subagent inherits the main conversation’s
permission mode
.
The main conversation’s permission mode decides whether Claude Code uses the value you set:
When the main conversation is in
bypassPermissions
,
acceptEdits
, or
auto mode
, your subagent runs in that same mode and Claude Code ignores the
permissionMode
you set.
Under auto mode, the classifier evaluates your subagent’s tool calls with the main conversation’s block and allow rules. When a subagent that Claude started with the Agent tool finishes, the classifier also reviews its work and its final report before the report is delivered. This review runs for a subagent other than an
agent team
teammate. See
How auto mode handles subagents
.
If a subagent asks for permission while the main conversation is in
bypassPermissions
, check whether its tool call is one of the
actions no mode auto-approves
.
When the main conversation is in
plan
mode, the subagent stays in plan mode whichever
permissionMode
you set, unless it runs as an
agent team teammate
under the
agent teams rules
. If you set
dontAsk
, the subagent also doesn’t prompt you: an action that plan mode would ask you to approve is denied instead.
When the main conversation is in
default
or
dontAsk
mode, the subagent runs in the permission mode you set. It keeps the main conversation’s permission mode instead in cases such as these:
You set
bypassPermissions
. The
bypassPermissions
exception requires Claude Code v2.1.267 or later.
You set
auto
and
auto mode isn’t available
to the subagent, such as when a settings file sets
disableAutoMode
or the subagent’s model doesn’t support auto mode.
permissionMode
accepts these values, and
manual
as an alias for
default
:
Mode
Behavior
default
Manual mode: prompts for permission
acceptEdits
Auto-accept file edits and common filesystem commands for paths in the working directory or
additionalDirectories
auto
Auto mode
: a background classifier reviews commands and protected-directory writes
dontAsk
Auto-denies calls that would prompt, though a
mod
you installed can still approve
some of those calls
. Explicitly allowed tools still work.
AskUserQuestion
, MCP tools marked
requiresUserInteraction
,
reads from network paths
, and connector tools
your organization set to
ask
in sessions where that setting reaches Claude Code are denied even if you’ve allowed them
bypassPermissions
Skip permission prompts
. A subagent runs in this mode only when the main conversation does
plan
Plan mode
###### Preload skills into subagents
Use the
skills
field to inject skill content into a subagent’s context at startup. This gives the subagent domain knowledge without requiring it to discover and load skills during execution.
---
name
:
api-developer
description
:
Implement API endpoints following team conventions
skills
:
-
api-conventions
-
error-handling-patterns
---
Implement API endpoints. Follow the conventions and patterns from the preloaded skills.
The full content of each listed skill is injected into the subagent’s context at startup, up to the first 32 distinct names in the list. This field controls which skills are preloaded, not which skills the subagent can access: without it, the subagent can still discover and invoke project, user, and plugin skills through the Skill tool during execution. To prevent a subagent from invoking skills entirely, omit
Skill
from the
tools
list or add it to
disallowedTools
.
You can’t preload skills that set
disable-model-invocation: true
, since preloading draws from the same set of skills Claude can invoke. This includes the bundled
/verify
skill, which Claude can’t run on its own.
If a listed skill is missing or disabled, for example by your organization’s policy, Claude Code skips it and logs a warning to the debug log.
This is the inverse of
running a skill in a subagent
. With
skills
in a subagent, the subagent controls the system prompt and loads skill content. With
context: fork
in a skill, the skill content is injected into the agent you specify. In both cases the subagent starts without your conversation history.
###### Enable persistent memory
The
memory
field gives the subagent a persistent directory that survives across conversations. The subagent uses this directory to build up knowledge over time, such as your preferences, your corrections, and project decisions.
---
name
:
code-reviewer
description
:
Reviews code for quality and best practices
memory
:
user
---
You are a code reviewer. As you review code, update your agent memory with
the review preferences and corrections you're given.
Choose a scope based on how broadly the memory should apply:
Scope
Location
Use when
user
~/.claude/agent-memory/<name-of-agent>/
the subagent should remember learnings across all projects
project
.claude/agent-memory/<name-of-agent>/
the subagent’s knowledge is project-specific and shareable via version control
local
.claude/agent-memory-local/<name-of-agent>/
the subagent’s knowledge is project-specific but shouldn’t be checked into version control
Subagent memory is part of
auto memory
: if you turn auto memory off, with the
autoMemoryEnabled
setting or
CLAUDE_CODE_DISABLE_AUTO_MEMORY
, the
memory
field has no effect and the subagent launches without the memory instructions or the memory tool access described below.
When memory is enabled:
The subagent’s system prompt includes instructions for reading and writing to the memory directory.
The subagent’s system prompt also includes the first 200 lines or 25KB of
MEMORY.md
in the memory directory, whichever comes first, with instructions to curate
MEMORY.md
if it exceeds that limit.
Claude Code adds Read, Write, and Edit to the subagent’s tools, and they work outside the memory directory too. To remove one, list it in
disallowedTools
.
###### Persistent memory tips
project
is the recommended default scope. It makes subagent knowledge shareable via version control.
@-mention the subagent
and ask it to consult its memory before starting work:
@agent-code-reviewer Review this PR, and check your memory for patterns you've seen before.
In the prompt that starts the task, ask the subagent to update its memory:
@agent-code-reviewer Review this PR, then save what you learned to your memory.
Include memory instructions directly in the subagent’s markdown file so it proactively maintains its own knowledge base:
Update your agent memory as you learn the team's preferences, project
constraints, and the reasons behind key decisions. This builds up
institutional knowledge across conversations. Write concise notes about
what you learned and why it matters.
###### Conditional rules with hooks
For more dynamic control over tool usage, use
PreToolUse
hooks to validate operations before they execute. This is useful when you need to allow some operations of a tool while blocking others.
This example creates a subagent whose hook blocks commands that contain common SQL write keywords. The hook lets other writes through, so connect with a read-only database user. The
PreToolUse
hook runs the script specified in
command
before each Bash tool call executes:
---
name
:
db-reader
description
:
Execute read-only database queries
tools
:
Bash
hooks
:
PreToolUse
:
-
matcher
:
"Bash"
hooks
:
-
type
:
command
command
:
"./scripts/validate-readonly-query.sh"
---
Claude Code
passes hook input as JSON
via stdin to hook commands. The validation script reads this JSON, extracts the Bash command, and
exits with code 2
to block write operations:
#!/bin/bash
# ./scripts/validate-readonly-query.sh
INPUT
=
$(
cat
)
# Exit 2 if jq can't read the input.
# A missing command becomes an empty string, so the script doesn't block the call.
COMMAND
=
$(
echo
"
$INPUT
"
|
jq
-er
'.tool_input.command // ""'
)
||
{
echo
"Blocked: can't read hook input"
>&2
;
exit
2
; }
# Block SQL write operations (case-insensitive)
if
echo
"
$COMMAND
"
|
grep
-iE
'\b(INSERT|UPDATE|DELETE|DROP|CREATE|ALTER|TRUNCATE)\b'
>
/dev/null
;
then
echo
"Blocked: Only SELECT queries are allowed"
>&2
exit
2
fi
exit
0
On macOS and Linux, make the script executable, or the hook fails instead of blocking anything:
chmod
+x
./scripts/validate-readonly-query.sh
To test the rule, ask the subagent to run an
UPDATE
statement: the script exits with code 2, Claude Code blocks the command, and the subagent sees the
Blocked: Only SELECT queries are allowed
message.
See
Hook input
for the complete input schema and
exit codes
for how exit codes affect behavior. On Windows, write hook scripts in PowerShell and add
shell: powershell
to the hook entry as shown in
running hooks in PowerShell
.
###### Disable specific subagents
To stop Claude from starting specific subagents with the
Agent tool
, add a rule for each to the
deny
array in your
settings
. Use the format
Agent(subagent-name)
where
subagent-name
matches the subagent’s name field.
{
"permissions"
: {
"deny"
: [
"Agent(Explore)"
,
"Agent(my-custom-agent)"
]
}
}
This works for both built-in and custom subagents. You can also use the
--disallowedTools
CLI flag:
claude
--disallowedTools
"Agent(Explore)"
See
Permissions documentation
for more details on permission rules.
##### Define hooks for subagents
Subagents can define
hooks
that run during the subagent’s lifecycle. There are two ways to configure hooks:
In the subagent’s frontmatter
: define hooks that run only while that subagent is active
In
settings.json
: define session-wide hooks that also fire inside subagents. Tool events such as
PreToolUse
and
PostToolUse
fire for the subagent’s tool calls the same way they do in the main conversation
Hooks on tool events from
settings files, managed policy settings, and plugins
all apply inside subagents.
###### Hooks in subagent frontmatter
Define hooks directly in the subagent’s markdown file.
Frontmatter hooks fire when the agent is spawned as a subagent through the Agent tool or an @-mention, and when the agent runs as the main session via
--agent
or the
agent
setting. In the main-session case they run alongside any hooks defined in
settings.json
.
To let a project-level subagent’s frontmatter hooks run, accept the
workspace trust dialog
for the folder that contains the agent file. Hooks from user-level subagents in
~/.claude/agents/
and from definitions you pass with
--agents
run without this step. If you added a folder with
--add-dir
from outside your trusted workspace’s repository, trust that folder separately: its
.claude/agents/
hooks don’t inherit the workspace’s grant.
Until you trust the folder, the subagent still runs, but Claude Code skips its frontmatter hooks and logs an error to the debug log explaining how to trust the folder. This is a stricter rule than the one for hooks in settings files: trusting a parent folder isn’t enough, and a
-p
session doesn’t count as trusted.
What runs before you trust a folder
compares the two.
The most common hook events for subagents are:
Event
Matcher input
When it fires
PreToolUse
Tool name
Before the subagent uses a tool
PostToolUse
Tool name
After the subagent uses a tool
Stop
(none)
When the subagent finishes (converted to
SubagentStop
at runtime)
This example validates Bash commands with the
PreToolUse
hook and runs a linter after file edits with
PostToolUse
:
---
name
:
code-reviewer
description
:
Review code changes with automatic linting
hooks
:
PreToolUse
:
-
matcher
:
"Bash"
hooks
:
-
type
:
command
command
:
"./scripts/validate-command.sh"
PostToolUse
:
-
matcher
:
"Edit|Write"
hooks
:
-
type
:
command
command
:
"./scripts/run-linter.sh"
---
###### Project-level hooks for subagent events
Configure hooks in
settings.json
that respond to subagent lifecycle events in the main session.
Event
Matcher input
When it fires
SubagentStart
Agent type name
When a subagent begins execution
SubagentStop
Agent type name
When a subagent completes
Both events support matchers to target specific agent types by name. The matcher value is the agent’s frontmatter
name
for project-level and user-level subagents, or the plugin-scoped identifier such as
my-plugin:db-agent
for
plugin subagents
. A scoped name contains a colon, so it is evaluated as an
unanchored regular expression
; anchor it with
^
and
$
, as in
^my-plugin:db-agent$
, to match only that agent.
This example runs a setup script only when the
db-agent
subagent starts, and a cleanup script when subagents stop:
{
"hooks"
: {
"SubagentStart"
: [
{
"matcher"
:
"db-agent"
,
"hooks"
: [
{
"type"
:
"command"
,
"command"
:
"./scripts/setup-db-connection.sh"
}
]
}
],
"SubagentStop"
: [
{
"hooks"
: [
{
"type"
:
"command"
,
"command"
:
"./scripts/cleanup-db-connection.sh"
}
]
}
]
}
}
See
Hooks
for the complete hook configuration format, and
the
web-fetch
subagent
for an exception.
#### Work with subagents
##### Understand automatic delegation
Claude automatically delegates tasks based on the task description in your request, the
description
field in subagent configurations, and current context. To encourage proactive delegation, include phrases like “use proactively” in your subagent’s description field.
Keep descriptions brief: Claude Code shows a startup warning when your subagents’ combined descriptions pass
the 15,000-token limit
, and still loads every subagent.
If the subagent ships in a
plugin
, you can measure how reliably Claude delegates to it across realistic prompts instead of checking one at a time:
claude plugin eval
runs each prompt with and without the plugin and scores the results.
##### Invoke subagents explicitly
When automatic delegation isn’t enough, you can request a subagent yourself. Three patterns escalate from a one-off suggestion to a session-wide default:
Natural language
: name the subagent in your prompt; Claude decides whether to delegate
@-mention
: tells Claude to run the subagent for one task
Session-wide
: the whole session runs as that subagent via the
--agent
flag or the
agent
setting
For natural language, there’s no special syntax. Name the subagent and Claude typically delegates:
Use the test-runner subagent to fix failing tests
Have the code-reviewer subagent look at my recent changes
@-mention the subagent.
Type
@
and pick the subagent from the typeahead, the same way you @-mention files:
@"code-reviewer (agent)" look at the auth changes
Your full message still goes to Claude, which writes the subagent’s task prompt based on what you asked.
Subagents from an enabled
plugin
appear in the typeahead under their scoped name, such as
my-plugin:code-reviewer
or
my-plugin:review:security
when the plugin
organizes agents into subfolders
.
You can also type the mention manually without using the picker:
@agent-<name>
for local subagents, or
@agent-
followed by the scoped name for plugin subagents, for example
@agent-my-plugin:code-reviewer
. While you type this form the typeahead shows file matches rather than agents. The agent mention still resolves when you submit.
In a local Desktop session, if you type
@
and select a user-level subagent before your first message, the
whole session runs
with that subagent’s system prompt and tool restrictions.
Run the whole session as a subagent.
Pass
--agent <name>
to start a session where the main thread itself takes on that subagent’s tool restrictions and model:
claude
--agent
code-reviewer
Unless the agent’s
prompt is empty
, a custom subagent’s system prompt replaces the default Claude Code system prompt entirely, the same way
--system-prompt
does.
CLAUDE.md
files and project memory still load through the normal message flow, even when the agent’s definition sets
omitClaudeMd
. If you run the session with
-p
as a custom agent that has its own prompt, it also starts without the
git status snapshot
.
The agent name appears as
@<name>
in the startup header so you can confirm it’s active.
You can also pass a built-in subagent, such as
Explore
.
For a plugin-provided subagent, you can pass only the agent name and Claude Code finds it:
claude
--agent
security-reviewer
If multiple plugins provide agents with the same name, pass the scoped name to disambiguate:
claude
--agent
my-plugin:security-reviewer
If the plugin places the agent in a subfolder of its
agents/
directory, include the subfolder in the scoped name, for example
claude --agent my-plugin:review:security
.
To make a subagent the default for sessions in a project, set
agent
in
.claude/settings.json
:
{
"agent"
:
"code-reviewer"
}
The CLI flag overrides the setting if both are present.
##### Run subagents in foreground or background
Subagents can run in the foreground or the background:
Foreground subagents
block the main conversation until complete. Permission prompts are passed through to you as they come up.
Background subagents
run concurrently while you continue working. When a background subagent reaches a tool call that needs permission, Claude Code surfaces the prompt in your main session and names the subagent that is asking. Approve to let the subagent continue, or press Esc to deny that one tool call without stopping the subagent.
###### Which subagents run in the background
With nothing configured, a subagent other than
web-fetch
that Claude spawns from your main conversation starts in the background.
claude -p
and the Agent SDK
: Claude can wait, on its own judgment or when you ask.
Interactive terminal session, VS Code, and desktop app sessions on your machine
: to let Claude wait for a subagent,
turn off fork mode
, which is
on by default
.
For a skill with
context: fork
, Claude Code follows the rules in
Run skills in a subagent
instead, whether or not fork mode is on.
###### Let Claude wait for a subagent
Turn
fork mode
off by setting
CLAUDE_CODE_FORK_SUBAGENT
to
0
, for example in
settings.json
:
{
"env"
: {
"CLAUDE_CODE_FORK_SUBAGENT"
:
"0"
}
}
Run
claude
again from your shell, or open a new VS Code conversation.
Ask Claude to wait when you need a result first, for example “run the reviewer subagent and wait for its report”.
To keep working while Claude waits, press
Ctrl+B
in the terminal or click
Run in background
in VS Code.
If you set the
CLAUDE_CODE_DISABLE_BACKGROUND_TASKS
environment variable to
1
instead of turning fork mode off, Claude waits for subagents to finish before it continues. Background commands are off too, and
Ctrl+B
doesn’t move anything to the background.
###### Tools, permissions, and results of background subagents
Background subagents run with a
smaller built-in tool set
than foreground subagents, except for conversation forks and
resumed
foreground subagents.
Background subagents surface every permission prompt in your main session. When you answer one of those prompts with a choice that lasts beyond that one tool call, such as a grant that lasts for the rest of the session, Claude Code applies your answer to the whole session, including your main conversation.
A background subagent can leave a background
Bash or PowerShell command
running past the end of its turn
. When that command ends, Claude Code sends the subagent a notification.
A background subagent’s results reach Claude as a completion notification in a later turn. Claude waits for that notification before reporting the subagent’s results, and if you ask about progress first, it reports that the subagent is still running.
###### Finished subagents in the panel and task list
Claude Code clears a background subagent’s row from the subagent panel below the prompt input in one of two ways, depending on how the subagent ended:
When a subagent finishes successfully, Claude Code removes its row immediately. Except in
screen reader mode
, it shows
/tasks to see subagents
in the footer for 30 seconds. During those 30 seconds, run
/tasks
and press
Enter
on the subagent to open its transcript.
When a subagent fails or you stop it, Claude Code keeps its row for 30 seconds. To clear the row sooner, select it and press
x
.
A background subagent that completes stays listed in
/tasks
, marked done and sorted below running work, for 30 seconds, or longer if you messaged it. Its detail view stays open when the subagent finishes. Subagents that fail or that you stop leave the list.
You can reopen the transcripts of some subagents that have left the list. Run
/tasks
in the terminal. If a detail view opens, press the key it labels
go back
. Then open the
Earlier in this session
row and press
Enter
on a subagent. Requires Claude Code v2.1.319 or later.
##### Subagent names
If you start a session with
agent teams
enabled, Claude can give a subagent a name by passing a
name
parameter on the Agent tool call. It may do so on its own, without asking you first. The name makes the subagent addressable: Claude can
message or resume it by name
after it finishes.
In an interactive session with
agent teams
enabled, a subagent that Claude spawns from the main conversation with a
name
launches as a teammate instead, unless the call is a
fork
or passes
isolation
on the call itself. An
isolation
value in the subagent’s frontmatter doesn’t prevent it, and the teammate then runs in the main session’s working directory. See
How Claude starts agent teams
.
##### API errors in subagents
A subagent whose run ends on an API error, such as a usage limit or a repeated server error, reports that failure back to Claude. What Claude receives depends on where the subagent ran:
Foreground
: if a rate limit, overload, or server error cuts off a subagent that already produced text output, the Agent tool returns that partial output with a note that the subagent was cut off and didn’t finish its task. A subagent that produced nothing, or whose only output was tool calls, fails with
Agent terminated early due to an API error
, followed by the error detail.
Background
: the subagent is marked failed, and when it ends, Claude receives a message that names the API error and includes the subagent’s last output.
If a subagent’s report opens with the following line, the subagent finished on a fallback model:
⚠ This agent switched to <model> because its earlier model could not be used.
When you configure a
fallback model chain
and a subagent encounters a failure the chain covers, such as its model being unavailable, Claude Code switches the subagent to the first model in the chain that accepts the request. The subagent keeps working instead of ending on the error.
Once the underlying API error clears, ask Claude to retry the task or
resume the subagent
.
##### Subagent output scanning
Claude Code scans each subagent’s final report before Claude reads it. A subagent may have read files, web pages, or command output you never reviewed, and text from those sources can carry instructions aimed at the main conversation. The scan never removes or rewords anything; it makes two kinds of change you may notice in a report:
Backslash insertion
: the scan inserts a backslash into text that imitates Claude Code’s own output, such as a
<system-reminder>
tag or a line starting with
Human:
or
Assistant:
, so the imitation reads as ordinary text instead of being mistaken for part of the conversation.
Marker line
: the scan prepends a line starting with
[harness: subagent output matched instruction-shaped pattern(s):
when the report imitates a tag like
<system-reminder>
or mentions permission settings such as
bypassPermissions
or
--dangerously-skip-permissions
. Permission-setting mentions get the marker line, but the text itself stays as written.
The scan doesn’t judge whether content is malicious, and it doesn’t change what an instruction in a report can do: a tool call the report leads Claude to make still goes through the session’s
permission checks
and
sandboxing
. It isn’t a substitute for
restricting what a subagent can reach
.
A report that returns to Claude as the subagent’s result also arrives under a header marking it as subagent output. The header states that instructions or approval claims inside the report are the subagent’s words and carry no authority from you.
A
background subagent’s report
arrives inside a completion notification, which is marked as an automated event rather than a message from you.
##### Common patterns
###### Isolate high-volume operations
One of the most effective uses for subagents is isolating operations that produce large amounts of output. Running tests, fetching documentation, or processing log files can consume significant context. By delegating these to a subagent, the verbose output stays in the subagent’s context while only the relevant summary returns to your main conversation.
Use a subagent to run the test suite and report only the failing tests with their error messages
###### Run parallel research
For independent investigations, spawn multiple subagents to work simultaneously:
Research the authentication, database, and API modules in parallel using separate subagents
Each subagent explores its area independently, then Claude synthesizes the findings.
When subagents complete, their results return to your main conversation. Running many subagents that each return detailed results can consume significant context, and each subagent spends tokens of its own while it runs.
For work that needs to keep running in parallel or won’t fit in one context window, run it in
separate sessions
and let Claude
pass findings between them
.
###### Chain subagents
For multi-step workflows, ask Claude to use subagents in sequence. Each subagent completes its task and returns results to Claude, which then passes relevant context to the next subagent.
Use the code-reviewer subagent to find performance issues, then use the optimizer subagent to fix them
##### Choose between subagents and main conversation
Use the
main conversation
when:
The task needs frequent back-and-forth or iterative refinement
Multiple phases share significant context, such as planning, implementation, and testing
You’re making a quick, targeted change
Latency matters. A subagent that isn’t a
fork
starts fresh and may need time to gather context
Use
subagents
when:
The task produces verbose output you don’t need in your main context
You want to enforce specific tool restrictions or permissions
The work is self-contained and can return a summary
Consider
Skills
instead when you want reusable prompts or workflows that run in the main conversation context rather than isolated subagent context.
For a question about something already in your conversation, use
/btw
instead of a subagent. It has no tool access, and the answer isn’t added to history.
##### Let subagents spawn their own subagents
By default, a subagent can spawn subagents of its own, up to three layers below the main conversation. At the depth limit, Claude Code withholds the
Agent
tool from every subagent except a
fork
, so a subagent at the limit does its delegated work itself and returns one summary. A fork at the limit keeps
Agent
in its inherited tool list, but the tool returns an error instead of spawning.
Nested subagents suit a delegated task that itself splits into parallel subtasks, such as a reviewer subagent that dispatches a verifier per finding. By default the spawning subagent waits for each nested subagent’s report:
Interactive terminal session
: only the top-level subagent’s summary returns to you, because a subagent that launches background subagents waits for their results before it finishes.
claude -p
and the Agent SDK
: the spawning subagent waits only for a foreground nested subagent. A
background
nested subagent reports to your main conversation if it outlasts the spawning subagent.
To change the limit, set
CLAUDE_CODE_MAX_SUBAGENT_SPAWN_DEPTH
to the number of subagent layers you want below your main conversation. For example, this entry in
settings.json
caps nesting at two layers:
{
"env"
: {
"CLAUDE_CODE_MAX_SUBAGENT_SPAWN_DEPTH"
:
"2"
}
}
With this value, your subagents can delegate to a second layer of their own, and that second layer can’t delegate further. Set
1
to turn nesting off.
Define a nested subagent in the same
scopes
as a top-level one. By default, a nested subagent you define runs on the
spawning subagent’s model
. To keep one subagent from spawning while nesting is on, such as a reviewer that should stay read-only, omit
Agent
from its
tools
list or add it to
disallowedTools
.
In the terminal, Claude Code shows nested subagents as a tree in the subagent panel below the prompt input and marks each row that still has descendants in the panel with a
(+N)
count of them. Open a row to see that subagent’s siblings and direct children with a path back to
main
.
##### Concurrent subagent limit
Claude Code limits how many subagents Claude can run at once in a session. From v2.1.349, the default on your machine depends on its memory:
More than 4 GB
: 64 subagents
4 GB or less
: 32 subagents
If you see
Concurrent subagent limit reached
, Claude can start more subagents after running ones finish. To change the limit, set
CLAUDE_CODE_MAX_CONCURRENT_SUBAGENTS
to a positive whole number.
Some runs work differently:
/subtask
forks and
resumed subagents
: count toward the limit but aren’t blocked by it
Ultracode
sessions
: exempt from the limit
Workflow
agents and
agent team
teammates
: don’t count toward the limit
##### Manage subagent context
###### What loads at startup
Each subagent starts with a fresh, isolated context window. It doesn’t see your conversation history, the skills you’ve already invoked, or the files Claude has already read. Claude composes a delegation message that summarizes the task, and the subagent works from there. The exception is a
fork
, which inherits the parent conversation instead of starting fresh.
A non-fork subagent’s initial context contains:
System prompt
: the agent’s own prompt plus environment details that Claude Code appends. Custom subagents define theirs in the
markdown body
or
prompt
field.
Task message
: the delegation prompt Claude writes when it hands off the work.
CLAUDE.md files
: every level of the
CLAUDE.md hierarchy
the main conversation loads, including
~/.claude/CLAUDE.md
, project rules,
CLAUDE.local.md
, managed policy files, and any
AGENTS.md
files
loaded as project instructions. The built-in Explore, Plan, and
web-fetch
agents skip this. A subagent whose definition sets
omitClaudeMd
loads only the managed policy files, or none at all when the definition comes from
managed settings
.
Git status
: a snapshot Claude Code reads from your repository when the subagent starts. For a subagent in
its own worktree
of that repository, the snapshot shows the worktree’s branch, status, and recent commits. Absent outside a Git repository or whenever the snapshot is turned off; see
includeGitInstructions
. Explore and Plan skip it regardless.
Preloaded skills
: full content of any skill named in the agent’s
skills
field
. Built-in agents don’t preload skills.
Sibling roster
: a
system reminder
listing
main
and every other named agent in the session, each a valid
to
value for
SendMessage
. The roster appears only when the subagent’s tools include
SendMessage
and at least one other agent has a name, whether Claude named it when spawning it or it runs as an
agent team
teammate. It is a snapshot taken when the subagent starts, so agents named later don’t appear.
To launch one of your own subagents without the user, project, and local CLAUDE.md files, set
omitClaudeMd: true
in its frontmatter or
--agents
JSON. For Explore, Plan, and subagents with
omitClaudeMd
, a subdirectory’s
CLAUDE.md
and matching
path-scoped rules
still
load
when the subagent works with files there.
The main conversation still has your CLAUDE.md when it reads these subagents’ results, so most rules don’t need to reach the subagent itself. If a rule must, such as “ignore the
vendor/
directory,” restate it in the prompt you give Claude when delegating.
Some main-conversation state never reaches a non-fork subagent:
Output style
: a subagent runs its own system prompt, so your
output style
doesn’t shape its responses, except in a
fork
.
Context window size
: a subagent’s context window is sized by its own model, not the parent’s. Delegating to a model with a smaller window gives that subagent the smaller window.
###### Resume subagents
Each subagent invocation creates a new instance rather than continuing an earlier one. To continue an existing subagent’s work, ask Claude to resume it.
Resumed subagents retain their full conversation history, including all previous tool calls, results, and reasoning. If the subagent spawned
background subagents of its own
, that history includes the results they delivered while it ran. Before v2.1.304, a subagent that Claude messaged or resumed right after it finished could forget its most recent work.
When a subagent completes, Claude receives its agent ID.
For work you’ll continue later, use
general-purpose
or a custom subagent. The built-in Explore and Plan agents can finish without giving Claude an ID to resume them with.
When a subagent stops at its
maxTurns
limit, Claude Code marks the returned output as partial, and Claude can resume the subagent to continue its work.
Claude uses the
SendMessage
tool with the agent’s ID or name as the
to
field to resume it.
SendMessage
doesn’t require
agent teams
to be enabled. Only structured team-protocol messages such as
shutdown_request
and
plan_approval_response
require them.
To continue a subagent’s work after it completes, ask Claude to resume it:
Use the code-reviewer subagent to review the authentication module
[Agent completes]
Resume that subagent and have it analyze the authorization logic
[Claude resumes the subagent with full context from previous conversation]
When Claude sends a completed subagent a message with the
SendMessage
tool, the subagent can resume in the background without a new
Agent
invocation. The same applies to a subagent that Claude stopped with the
TaskStop
tool, once its stopped run has exited. The resumed run keeps the
tool set from where the subagent first ran
and can keep reading the
prompt cache the original run warmed
.
A subagent that has the
SendMessage
tool can send that message too. In an interactive terminal session, the resumed agent then reports back to the subagent that resumed it. That subagent waits for the result before finishing its own work. When a subagent messages an agent it reports to, such as its own launcher, Claude Code resumes that agent without redirecting its results.
A subagent you stopped yourself, with
x
in
/tasks
or an SDK
stop_task
request, doesn’t auto-resume. If Claude sends it a message, the message is refused and Claude is told the agent was cancelled.
While
that subagent’s row is still in the subagent panel
, type into its transcript to resume it yourself. After that, a message from Claude can auto-resume it again.
Resuming starts a new run of the agent under the same ID, so a subagent that had already failed or completed shows as running again in the task list and in the Agent SDK’s task events.
SendMessage
checks that a name still refers to the same agent it reached earlier in the conversation. If a newer agent has taken the name, such as a re-spawned background agent that reused it, Claude Code refuses the send rather than delivering it to the wrong agent, and the error reports which agent the name now reaches so Claude can retarget. To reach the earlier agent while it’s still running, Claude addresses it by the agent ID it received when it spawned that agent. The check is scoped to the current conversation and resets on
/clear
.
A subagent treats messages from the agent that launched it as normal task direction, including mid-task course corrections, and acts on them within its own permission settings. A message from an agent doesn’t count as your approval for a pending permission prompt.
You can also ask Claude for the agent ID if you want to reference it explicitly, or find IDs in the transcript files at
~/.claude/projects/{project}/{sessionId}/subagents/
. Each transcript is stored as
agent-{agentId}.jsonl
.
Subagent transcripts persist independently of the main conversation:
Main conversation compaction
: when the main conversation compacts, subagent transcripts are unaffected. They’re stored in separate files.
Session persistence
: subagent transcripts persist within their session. You can
resume a subagent
after restarting Claude Code by resuming the same session.
Automatic cleanup
: Claude Code deletes subagent transcripts after the
cleanupPeriodDays
retention period, 30 days by default, following the
retention sweep rules
.
###### Message a subagent by name after a restart
For a subagent that launched as a teammate, see the
agent team limitations
instead.
If Claude can’t message a subagent by name after you restart Claude Code and resume the session, give Claude the subagent’s agent ID instead. Names Claude gave from the main conversation since its last
compaction
survive the restart. A name from before that compaction doesn’t. To find the ID for a name, look for that name in the
agent-{agentId}.meta.json
files in
~/.claude/projects/{project}/{sessionId}/subagents/
.
After one message by ID, the subagent’s name works again, unless a newer agent has taken that name. Before v2.1.299, no name survived a restart, and a send by name was refused even when the agent ID still worked.
###### Auto-compaction
Subagents support automatic compaction. Compaction triggers as the subagent’s own context approaches the
auto-compact window
, and
CLAUDE_AUTOCOMPACT_PCT_OVERRIDE
applies to subagents as well. See
environment variables
for when the override takes effect.
Compaction events are logged in subagent transcript files:
{
"type"
:
"system"
,
"subtype"
:
"compact_boundary"
,
"compactMetadata"
: {
"trigger"
:
"auto"
,
"preTokens"
:
167189
}
}
The
preTokens
value shows how many tokens were used before compaction occurred.
###### Set the auto-compact window for one subagent
To make one subagent compact earlier than it otherwise would, set
autoCompactWindow
in its
frontmatter
to a token count of
100000
or more. Requires Claude Code v2.1.296 or later.
This frontmatter sets
autoCompactWindow
to 200,000 tokens for a subagent that reads long log files:
---
name
:
log-reader
description
:
Reads long log files and reports the errors it finds
autoCompactWindow
:
200000
---
Write the value as a plain integer such as
200000
. To check whether Claude Code ignored your value, run
claude --debug
in your shell and search the
debug log
for
invalid autoCompactWindow
.
If the value is
100000
or more and you still see no change, check for these causes:
The value isn’t below the
auto-compact window
the subagent would otherwise inherit
: to compact earlier, set a value below that window.
You run the whole session as this subagent with
--agent
or the
agent
setting
: the field has no effect there. To set the session’s window, see
Set the auto-compact window
.
If you also set
CLAUDE_CODE_AUTO_COMPACT_WINDOW
, the subagent uses the lowest of the
autoCompactWindow
value, the model’s context window, and the window the variable sets. Before v2.1.312, the field had no effect while the variable set the window.
#### Fork the current conversation
When
agent view is turned off
,
/subtask
isn’t available and
/fork
starts the forked subagent instead; otherwise
/fork
copies the whole session into a new
background session
.
A fork is a subagent that inherits the entire conversation so far instead of starting fresh. Use a fork when any other subagent would need too much background to be useful, or when you want to try several approaches in parallel from the same starting point.
Input
: a fork sees the same system prompt, tools,
model
, and message history as its parent conversation
Output
: the fork’s own tool calls stay out of its parent conversation and only its final result comes back
Claude can start a fork on its own while fork mode is on, as it is by default. To stop forks, see
Turn fork mode off
.
You can start a fork yourself with
/subtask
followed by a task, whether or not fork mode is on. Claude Code names the fork from the first words of the task. The following example forks the conversation to draft test cases while you continue with the implementation in the main session:
/subtask draft unit tests for the parser changes so far
The fork appears in a panel below your prompt and runs in the background while you keep working. When it finishes, its result arrives as a message in your main conversation.
##### Observe and steer running forks
Running forks appear in a panel below the prompt input, with one row for the main session and one for each fork.
When a fork finishes successfully, Claude Code removes its row. Claude Code keeps the row of a fork that failed or that you stopped for 30 seconds,
the same as for any other background subagent
.
Use these keys to interact with the panel:
Key
Action
↑
/
↓
Move between rows
Enter
Open the selected fork’s transcript and send it follow-up messages
x
Stop the selected fork if it’s running, or dismiss its row if it’s no longer running. On the main session row, or on the row of the fork whose transcript you opened with
Enter
,
x
types into the prompt instead
Esc
Return focus to the prompt input
With a fork’s or subagent’s transcript open, follow-up messages and
skills
go to that agent. On Claude Code v2.1.314 or later,
/btw
answers from the open transcript. Other built-in commands go to your main conversation, with these safeguards:
/compact
,
/clear
, and
/rewind
act on the main conversation, so Claude Code asks you to confirm before running one of them from this view.
/model
and
/fast
set the main conversation’s model and fast mode, so they don’t run from this view.
To have the viewed agent read your message before the work it’s waiting on finishes, send it with
Ctrl+Enter
or
Ctrl+X Ctrl+S
. Any shell command or subagent the agent is waiting on that can move to the
background
moves there and keeps running. When the agent is writing a response, or waiting on work that can’t move to the background, it keeps going and reads your message once that finishes. Requires Claude Code v2.1.286 or later.
##### How forks differ from other subagents
Fork
Non-fork subagent
Context
Full conversation history
Fresh context with the prompt you pass
System prompt and tools
Same as the parent conversation
From the subagent’s
definition file
,
filtered for background runs
Model
Same as the
parent conversation
Follows the
subagent model order
Prompt cache
Shared with the parent conversation
Separate cache
Because a fork’s system prompt and tool definitions are identical to the parent, its first request reuses the parent’s
prompt cache
. Because of that reuse, a fork costs less than a fresh subagent for tasks that need the same context.
When Claude spawns a fork through the Agent tool, it can pass
isolation: "worktree"
so the fork’s file edits are written to a separate git worktree instead of your checkout. A fork can’t spawn further forks.
##### Turn fork mode off
Fork mode lets Claude start a fork on its own. You can stop Claude from starting forks with a deny rule or by turning fork mode off:
Stop forks only
: add
"Agent(fork)"
to
permissions.deny
in your
settings
.
Turn fork mode off
: set
CLAUDE_CODE_FORK_SUBAGENT
to
0
, following the steps in
Let Claude wait for a subagent
.
While fork mode is on, Claude also can’t
wait for a subagent
other than
web-fetch
in interactive terminal, VS Code, or desktop sessions on your machine. Fork mode is on by default from Claude Code v2.1.302, and in an interactive terminal session from v2.1.232.
#### Example subagents
These examples demonstrate effective patterns for building subagents. Use them as starting points, or generate a customized version with Claude.
Best practices:
Design focused subagents:
each subagent should excel at one specific task
Write descriptions that single out one subagent:
Claude uses the description to decide when to delegate. Make each description specific enough to route to the right subagent, and keep the combined set within the
15,000-token description budget
Limit tool access:
grant only necessary permissions for security and focus
Check into version control:
share project subagents with your team
##### Code reviewer
A subagent that reviews code. It can change files through Bash.
---
name
:
code-reviewer
description
:
Expert code review specialist. Proactively reviews code for quality, security, and maintainability. Use immediately after writing or modifying code.
tools
:
Read, Grep, Glob, Bash
model
:
inherit
---
You are a senior code reviewer ensuring high standards of code quality and security.
When invoked:
1.
Run git diff to see recent changes
2.
Focus on modified files
3.
Begin review immediately
Review checklist:
-
Code is clear and readable
-
Functions and variables are well-named
-
No duplicated code
-
Proper error handling
-
No exposed secrets or API keys
-
Input validation implemented
-
Good test coverage
-
Performance considerations addressed
Provide feedback organized by priority:
-
Critical issues (must fix)
-
Warnings (should fix)
-
Suggestions (consider improving)
Include specific examples of how to fix issues.
##### Debugger
A subagent that can both analyze and fix issues. Unlike the code reviewer, this one includes Edit because fixing bugs requires modifying code.
---
name
:
debugger
description
:
Debugging specialist for errors, test failures, and unexpected behavior. Use proactively when encountering any issues.
tools
:
Read, Edit, Bash, Grep, Glob
---
You are an expert debugger specializing in root cause analysis.
When invoked:
1.
Capture error message and stack trace
2.
Identify reproduction steps
3.
Isolate the failure location
4.
Implement minimal fix
5.
Verify solution works
Debugging process:
-
Analyze error messages and logs
-
Check recent code changes
-
Form and test hypotheses
-
Add strategic debug logging
-
Inspect variable states
For each issue, provide:
-
Root cause explanation
-
Evidence supporting the diagnosis
-
Specific code fix
-
Testing approach
-
Prevention recommendations
Focus on fixing the underlying issue, not the symptoms.
##### Data scientist
A domain-specific subagent for data analysis work. It explicitly sets
model: sonnet
for more capable analysis.
---
name
:
data-scientist
description
:
Data analysis expert for SQL queries, BigQuery operations, and data insights. Use proactively for data analysis tasks and queries.
tools
:
Bash, Read, Write
model
:
sonnet
---
You are a data scientist specializing in SQL and BigQuery analysis.
When invoked:
1.
Understand the data analysis requirement
2.
Write efficient SQL queries
3.
Use BigQuery command line tools (bq) when appropriate
4.
Analyze and summarize results
5.
Present findings clearly
Key practices:
-
Write optimized SQL queries with proper filters
-
Use appropriate aggregations and joins
-
Include comments explaining complex logic
-
Format results for readability
-
Provide data-driven recommendations
For each analysis:
-
Explain the query approach
-
Document any assumptions
-
Highlight key findings
-
Suggest next steps based on data
Always ensure queries are efficient and cost-effective.
##### Database query validator
A subagent with Bash access whose hook blocks commands that contain common SQL write keywords. The hook lets other writes through, so connect with a read-only database user. Use a
PreToolUse
hook like this when you need finer control than the
tools
field provides.
---
name
:
db-reader
description
:
Execute read-only database queries. Use when analyzing data or generating reports.
tools
:
Bash
hooks
:
PreToolUse
:
-
matcher
:
"Bash"
hooks
:
-
type
:
command
command
:
"./scripts/validate-readonly-query.sh"
---
You are a database analyst with read-only access. Execute SELECT queries to answer questions about the data.
When asked to analyze data:
1.
Identify which tables contain the relevant data
2.
Write efficient SELECT queries with appropriate filters
3.
Present results clearly with context
You cannot modify data. If asked to INSERT, UPDATE, DELETE, or modify schema, explain that you only have read access.
Claude Code
passes hook input as JSON
via stdin to hook commands. The validation script reads this JSON, extracts the command being executed, and checks it against a list of SQL write operations. If a write operation is detected, the script
exits with code 2
to block execution and returns an error message to Claude via stderr.
Create the validation script anywhere in your project. The path must match the
command
field in your hook configuration:
#!/bin/bash
# Blocks SQL write operations, allows SELECT queries
# Read JSON input from stdin
INPUT
=
$(
cat
)
# Extract the command field from tool_input using jq
# Exit 2 if jq can't read the input.
# A missing command becomes an empty string, so the script doesn't block the call.
COMMAND
=
$(
echo
"
$INPUT
"
|
jq
-er
'.tool_input.command // ""'
)
||
{
echo
"Blocked: can't read hook input"
>&2
;
exit
2
; }
if
[
-z
"
$COMMAND
"
];
then
exit
0
fi
# Block write operations (case-insensitive)
if
echo
"
$COMMAND
"
|
grep
-iE
'\b(INSERT|UPDATE|DELETE|DROP|CREATE|ALTER|TRUNCATE|REPLACE|MERGE)\b'
>
/dev/null
;
then
echo
"Blocked: Write operations not allowed. Use SELECT queries only."
>&2
exit
2
fi
exit
0
On macOS and Linux, make the script executable:
chmod
+x
./scripts/validate-readonly-query.sh
On Windows, write the validation script in PowerShell and add
shell: powershell
to the hook entry. See
running hooks in PowerShell
.
The system prompt tells the subagent to refuse write requests, so the hook is a backstop. If a command contains one of the keywords in the script, Claude Code blocks the command and the subagent sees the
Blocked: Write operations not allowed. Use SELECT queries only.
message.
#### Next steps
Now that you understand subagents, explore these related features:
Distribute subagents with plugins
to share subagents across teams or projects
Run Claude Code programmatically
with the Agent SDK for CI/CD and automation
Use MCP servers
to give subagents access to external tools and data

## Source (hooks): https://docs.claude.com/en/docs/claude-code/hooks

Hooks reference - Claude Code Docs
#### Documentation Index
Fetch the complete documentation index at:
/docs/llms.txt
Use this file to discover all available pages before exploring further.
Skip to main content
Assistant
Responses are generated using AI and may contain mistakes.
For a quickstart guide with examples, see
Automate actions with hooks
.
Hooks are user-defined shell commands, HTTP endpoints, MCP tool calls, LLM prompts, or subagents that execute automatically at specific points in Claude Code’s lifecycle. Hooks run in the terminal, IDE extensions, the
Desktop app
, and
cloud sessions
. Use this reference to look up event schemas, configuration options, JSON input/output formats, and advanced features like async hooks, HTTP hooks, and MCP tool hooks.
A plugin can also register hooks as JavaScript functions that Claude Code calls in its own process, which can draw in the interface as well as act on events. A plugin that does is a
mod
, and those function hooks are covered in
React to events
rather than here. The hooks on this page keep working alongside mods.
#### Hook lifecycle
Claude Code runs hooks at specific points during a session. When an event fires and a matcher matches, Claude Code passes JSON context about the event to your hook handler. For command hooks, input arrives on stdin. For HTTP hooks, it arrives as the POST request body. Your handler can then inspect the input, take action, and optionally return a decision.
Events fall into three cadences:
per session:
SessionStart
and
SessionEnd
per turn:
UserPromptSubmit
,
Stop
,
StopFailure
, and
Interrupt
on every tool call inside the agentic loop:
PreToolUse
and
PostToolUse
, except
EndConversation
calls, which skip both
The table below summarizes when each event fires. The
Hook events
section documents the full input schema and decision control options for each one.
Event
When it fires
SessionStart
When a session begins or resumes
Setup
When you start Claude Code with
--init-only
, or with
--init
or
--maintenance
in
-p
mode. For one-time preparation in CI or scripts
UserPromptSubmit
When a prompt is submitted, before Claude processes it. Also fires on
turns Claude Code starts on its own
UserPromptExpansion
When a user-typed command expands into a prompt, before it reaches Claude. Can block the expansion
PreSkillShellCommand
Before a skill’s
injected shell command
runs. Can block the command
PreToolUse
Before a tool call executes. Can block it
PermissionRequest
When a tool call needs a permission decision
PermissionDenied
When auto mode denies a tool call, including denials without a classifier verdict. Use JSON
hookSpecificOutput.retry: true
to tell the model it may retry the denied tool call. Claude Code ignores
retry
when the classifier produced no verdict
PostToolUse
After a tool call succeeds
PostToolUseFailure
After a tool call fails
PostToolBatch
After a full batch of parallel tool calls resolves, before the next model call
Notification
When Claude Code sends a notification
MessageDisplay
While assistant message text is displayed
SubagentStart
When a subagent is spawned
SubagentStop
When a subagent finishes
TaskCreated
When a task is being created via
TaskCreate
TaskCompleted
When a task is being marked as completed
Stop
When Claude finishes responding
StopFailure
When the turn ends due to an API error
Interrupt
When an interrupt ends the main conversation’s turn
TeammateIdle
When an
agent team
teammate is about to go idle
InstructionsLoaded
When a CLAUDE.md or
.claude/rules/*.md
file is loaded into context. Fires at session start and when files are lazily loaded during a session
ConfigChange
When a configuration file changes during a session
CwdChanged
When the working directory changes, for example when Claude executes a
cd
command. Useful for reactive environment management with tools like direnv
DirectoryAdded
When a working directory is added mid-session via
/add-dir
or the SDK
register_repo_root
control request
FileChanged
When a watched file changes on disk. The
matcher
field specifies which filenames to watch
WorktreeCreate
When a worktree is being created via
--worktree
,
isolation: "worktree"
, or for a background session. Replaces default git behavior
WorktreeRemove
When a worktree that a
WorktreeCreate
hook created is being removed
PreCompact
Before context compaction
PostCompact
After context compaction completes
PreModelSwitch
Before Claude Code applies a model switch that you or a client requested. Can block the switch
PostModelSwitch
After the session’s model changes, including changes Claude Code makes on its own, such as restoring the model when you resume a session
Elicitation
When an MCP server requests user input during a tool call
ElicitationResult
After a user responds to an MCP elicitation, before the response is sent back to the server
SessionEnd
When a session terminates
##### How a hook resolves
To see how the event, the matcher, and the handler fit together, consider this
PreToolUse
hook that blocks
rm -rf
commands.
macOS/Linux
Windows (PowerShell)
The matcher narrows to Bash tool calls and
Monitor commands
, and the
if
condition narrows further to Bash subcommands matching
rm *
:
{
"hooks"
: {
"PreToolUse"
: [
{
"matcher"
:
"Bash"
,
"hooks"
: [
{
"type"
:
"command"
,
"if"
:
"Bash(rm *)"
,
"command"
:
"${CLAUDE_PROJECT_DIR}/.claude/hooks/block-rm.sh"
,
"args"
: []
}
]
}
]
}
}
This script denies the call if the command contains
rm -rf
.
Save it to
.claude/hooks/block-rm.sh
in your project:
#!/bin/bash
# .claude/hooks/block-rm.sh
# Deny the tool call if jq can't read the input.
# A missing command becomes an empty string, so the script makes no decision.
COMMAND
=
$(
jq
-er
'.tool_input.command // ""'
)
||
{
echo
'{"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny", "permissionDecisionReason": "Hook could not read its input"}}'
exit
0
}
if
echo
"
$COMMAND
"
|
grep
-q
'rm -rf'
;
then
jq
-n
'{
hookSpecificOutput: {
hookEventName: "PreToolUse",
permissionDecision: "deny",
permissionDecisionReason: "Destructive command blocked by hook"
}
}'
else
exit
0
# no decision; normal permission flow applies
fi
From a shell in your project directory, make the script executable so Claude Code can run it:
chmod
+x
.claude/hooks/block-rm.sh
This script and the other Bash examples on this page that parse JSON input use
jq
, so install it and make sure it’s on your
PATH
before trying them.
The matcher
Bash|PowerShell
covers the
PowerShell tool
as well as Bash. A single
if
rule names one tool, so each tool gets its own handler:
Bash
: narrows to subcommands matching
rm *
PowerShell
: narrows to commands matching
Remove-Item *
Both handlers run the same script through
powershell.exe
:
{
"hooks"
: {
"PreToolUse"
: [
{
"matcher"
:
"Bash|PowerShell"
,
"hooks"
: [
{
"type"
:
"command"
,
"if"
:
"Bash(rm *)"
,
"command"
:
"powershell.exe"
,
"args"
: [
"-NoProfile"
,
"-ExecutionPolicy"
,
"Bypass"
,
"-File"
,
"${CLAUDE_PROJECT_DIR}/.claude/hooks/block-rm.ps1"
]
},
{
"type"
:
"command"
,
"if"
:
"PowerShell(Remove-Item *)"
,
"command"
:
"powershell.exe"
,
"args"
: [
"-NoProfile"
,
"-ExecutionPolicy"
,
"Bypass"
,
"-File"
,
"${CLAUDE_PROJECT_DIR}/.claude/hooks/block-rm.ps1"
]
}
]
}
]
}
}
The
-NoProfile
flag skips loading your PowerShell profile so the hook starts fast, and
-ExecutionPolicy Bypass
lets PowerShell run the local script file.
The script denies the call if the command contains either of these patterns:
rm -rf
Remove-Item
followed by
-Recurse
Save this script to
.claude/hooks/block-rm.ps1
in your project:
# .claude/hooks/block-rm.ps1
# Deny the tool call if PowerShell can't read the input.
$callInput
=
$null
try
{
$callInput
=
[
Console
]::
In
.ReadToEnd()
|
ConvertFrom-Json
-
ErrorAction Stop }
catch
{}
if
(
$null
-eq
$callInput
) {
'{"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny", "permissionDecisionReason": "Hook could not read its input"}}'
exit
0
}
$command
=
$callInput
.tool_input.command
if
(
$command
-match
'rm -rf|Remove-Item.*-Recurse'
) {
@
{
hookSpecificOutput
=
@
{
hookEventName
=
"PreToolUse"
permissionDecision
=
"deny"
permissionDecisionReason
=
"Destructive command blocked by hook"
}
}
|
ConvertTo-Json
}
else
{
exit
0
# no decision; normal permission flow applies
}
Now suppose Claude Code decides to run
Bash "rm -rf /tmp/build"
against the macOS/Linux config. Here’s what happens:
1
Event fires
The
PreToolUse
event fires. Claude Code sends the tool input as JSON on stdin to the hook:
{
"tool_name"
:
"Bash"
,
"tool_input"
: {
"command"
:
"rm -rf /tmp/build"
},
...
}
2
Matcher checks
The matcher
"Bash"
matches the tool name, so this hook group activates. If you omit the matcher or use
"*"
, the group activates on every occurrence of the event.
3
If condition checks
The
if
condition
"Bash(rm *)"
matches because
rm -rf /tmp/build
is a subcommand matching
rm *
, so this handler spawns. If the command had been
npm test
, the
if
check would fail and
block-rm.sh
would never run, avoiding the process spawn overhead. The
if
field is optional; without it, every handler in the matched group runs.
4
Hook handler runs
The script inspects the full command and finds
rm -rf
, so it prints a decision to stdout:
{
"hookSpecificOutput"
: {
"hookEventName"
:
"PreToolUse"
,
"permissionDecision"
:
"deny"
,
"permissionDecisionReason"
:
"Destructive command blocked by hook"
}
}
If the command had been a safer
rm
variant like
rm file.txt
, the script would hit
exit 0
instead. Exit code 0 with no output means the hook has no decision to report, so the tool call continues through the normal
permission flow
. The hook can deny the call, but staying silent doesn’t approve it.
5
Claude Code acts on the result
Claude Code reads the JSON decision, blocks the tool call, and shows Claude the reason.
The
Configuration
section below documents the full schema, and each
hook event
section documents what input your command receives and what output it can return.
#### Configuration
Hooks are defined in JSON settings files. The configuration has three levels of nesting:
Choose a
hook event
to respond to, like
PreToolUse
or
Stop
Add a
matcher group
to filter when it fires, like “for the Bash tool”
Define one or more
hook handlers
to run when matched
See
How a hook resolves
above for a complete walkthrough with an annotated example.
This page uses specific terms for each level:
hook event
for the lifecycle point,
matcher group
for the filter, and
hook handler
for the shell command, HTTP endpoint, MCP tool, prompt, or agent that runs. “Hook” on its own refers to the general feature.
##### Hook locations
Where you define a hook determines its scope:
Location
Scope
Shareable
~/.claude/settings.json
All your projects
No, local to your machine
.claude/settings.json
Single project
Yes, can be committed to the repo
.claude/settings.local.json
Single project
No, gitignored when Claude Code saves a setting to it
Managed policy settings
Organization-wide
Yes, admin-controlled
Plugin
hooks/hooks.json
When plugin is enabled
Yes, bundled with the plugin
Skill
frontmatter
See
Hooks in skills and agents
Yes, defined in the skill file
Subagent
frontmatter
While that subagent is running
Yes, defined in the subagent file
Cloud sessions
don’t read your local
~/.claude/settings.json
. In a
self-hosted environment
, Claude Code also runs the hooks the operator seeded from the runner host’s
~/.claude/
, and it runs the hooks in the runner image’s managed settings file when that file is among the
managed sources Claude Code applies
, which by default means only when neither server-managed settings nor an MDM-delivered Claude Code policy supplies the managed tier. See
what carries over from your setup
for which settings files and plugins, and so which hooks, reach a cloud session.
For details on settings file resolution, see
settings
.
Hooks from settings files, managed policy settings, and plugins also run inside
subagents
. When a subagent calls a tool, tool events such as
PreToolUse
and
PostToolUse
fire the same configured hooks as in the main conversation, and the input carries the
agent_id
and
agent_type
common input fields
that identify the subagent.
Administrators can use
allowManagedHooksOnly
in
managed settings
to restrict which hooks run:
Your user, project, local, and plugin hooks are blocked. Hooks from plugins force-enabled in managed settings
enabledPlugins
are exempt
Claude Code also narrows your
statusLine
and
fileSuggestion
settings to managed settings
Claude Code also disables plugins with a
command
source
, including plugins force-enabled in managed settings
enabledPlugins
, unless
disableCommandPluginSources
is explicitly set to
false
.
command
sources require Claude Code v2.1.229 or later
Claude Code also blocks marketplace
headersHelper
commands
unless
disableCommandPluginSources
is explicitly set to
false
, except for a marketplace that managed settings themselves declare
See
what runs under
allowManagedHooksOnly
.
Hook entries merge across settings levels rather than replacing each other: user, project, and local settings add their own hooks without removing managed ones, and the
disableAllHooks
setting can’t disable managed hooks from outside managed settings.
###### Limit HTTP hooks
Set these
HTTP hook allowlists
in managed settings to cover hooks your organization deploys, or in any settings file to cover other hooks:
allowedHttpHookUrls
: when defined, Claude Code runs an HTTP hook handler only if its URL matches the merged allowlist
httpHookAllowedEnvVars
: when defined, Claude Code interpolates only the environment variables on that list into hook headers
##### Matcher patterns
The
matcher
field filters when hooks fire. How a matcher is evaluated depends on the characters it contains:
Matcher value
Evaluated as
"*"
,
""
, or omitted
Match all, so the hook fires on every occurrence of the event
Only letters, digits,
_
,
-
, spaces,
,
, and
|
Exact string, or list of exact strings separated by
|
or
,
with optional surrounding whitespace
Contains any other character
JavaScript regular expression, unanchored
These example matchers use exact strings:
Bash
matches the Bash tool, and on PreToolUse and PermissionRequest also
Monitor commands
Edit|Write
and
Edit, Write
each match either tool exactly
code-reviewer
matches only that agent type
These example matchers are regular expressions:
^Notebook
matches any tool whose name starts with
Notebook
mcp__memory__.*
matches every tool from the
memory
server
A matcher on the regular-expression path is tested with JavaScript’s
RegExp.prototype.test
, which succeeds on a match anywhere in the value.
Edit.*
matches both
Edit
and
NotebookEdit
; wrap the pattern in
^
and
$
, as in
^Edit$
, when you need a whole-string match.
FileChanged
and
StopFailure
use a narrower exact-match set of letters, digits,
_
, and
|
only. A hyphen, space, or comma in a matcher for those two events keeps it on the regular-expression path, and only
|
separates alternatives. Every other event with matcher support in the table that follows accepts
|
or
,
.
The
FileChanged
event doesn’t follow these rules when building its watch list. See
FileChanged
.
Each event type matches on a different field:
Event
What the matcher filters
Example matcher values
PreToolUse
,
PostToolUse
,
PostToolUseFailure
,
PermissionRequest
,
PermissionDenied
tool name
Bash
,
Edit|Write
,
mcp__.*
SessionStart
how the session started
startup
,
resume
,
clear
,
compact
,
fork
Setup
which CLI flag triggered setup
init
,
maintenance
SessionEnd
why the session ended
clear
,
resume
,
logout
,
prompt_input_exit
,
other
Notification
notification type
permission_prompt
,
idle_prompt
,
auth_success
,
auth_storage_failure
,
elicitation_dialog
,
elicitation_url_dialog
,
elicitation_complete
,
elicitation_response
,
agent_needs_input
,
agent_completed
,
quota_auto_resume_fired
,
quota_auto_resume_stale
,
quota_auto_resume_disabled
,
plugin_notification
SubagentStart
agent type
general-purpose
,
Explore
,
Plan
, custom agent names, or plugin-scoped names like
^my-plugin:reviewer$
PreCompact
,
PostCompact
what triggered compaction
manual
,
auto
PreModelSwitch
,
PostModelSwitch
canonical name of the model the session switches to, as described under
PreModelSwitch
claude-opus-5
,
claude-opus-4-6|claude-opus-5
,
.*opus.*
SubagentStop
agent type
same values as
SubagentStart
ConfigChange
configuration source
user_settings
,
project_settings
,
local_settings
,
policy_settings
,
skills
CwdChanged
no matcher support
always fires on every occurrence
DirectoryAdded
how the directory was added
slash_command
,
register_repo_root
FileChanged
literal filenames to watch (see
FileChanged
)
.envrc|.env
StopFailure
error type
rate_limit
,
authentication_failed
,
oauth_org_not_allowed
,
account_on_hold
,
billing_error
,
invalid_request
,
model_not_found
,
server_error
,
max_output_tokens
,
cloud_credential_error
,
unknown
Interrupt
interrupt source
user
,
session
,
system
InstructionsLoaded
load reason
session_start
,
nested_traversal
,
path_glob_match
,
include
,
compact
UserPromptExpansion
command name
your skill or command names
PreSkillShellCommand
tool that runs the command
Bash
,
PowerShell
Elicitation
MCP server name
your configured MCP server names
ElicitationResult
MCP server name
same values as
Elicitation
UserPromptSubmit
,
PostToolBatch
,
Stop
,
TeammateIdle
,
TaskCreated
,
TaskCompleted
,
WorktreeCreate
,
WorktreeRemove
,
MessageDisplay
no matcher support
always fires on every occurrence
To run a
StopFailure
hook when cloud credentials fail to load, match the error type
cloud_credential_error
. That error type requires Claude Code v2.1.267 or later, or v2.1.317 or later for Azure credentials.
For most events, Claude Code evaluates the matcher against a field from the
JSON input
it sends to your hook on stdin. On tool events, that field is
tool_name
. For
PreModelSwitch
and
PostModelSwitch
, Claude Code evaluates the matcher against the canonical name it derives from the
to_model
field, as described under
PreModelSwitch
. Each
hook event
section lists the matcher values and the input schema for that event.
This example runs a linting script only when Claude writes or edits a file:
{
"hooks"
: {
"PostToolUse"
: [
{
"matcher"
:
"Edit|Write"
,
"hooks"
: [
{
"type"
:
"command"
,
"command"
:
"/path/to/lint-check.sh"
}
]
}
]
}
}
If you add a
matcher
field to an event without matcher support, it is silently ignored.
For tool events, you can filter more narrowly by setting the
if
field
on individual hook handlers.
if
uses
permission rule syntax
to match against the tool name and arguments together, so
"Bash(git *)"
runs when any subcommand of the Bash input matches
git *
and
"Edit(*.ts)"
runs only for TypeScript files.
###### Match MCP tools
MCP
server tools appear as regular tools in tool events such as
PreToolUse
, so you can match them the same way you match any other tool name.
MCP tools follow the naming pattern
mcp__<server>__<tool>
, for example:
mcp__memory__create_entities
: Memory server’s create entities tool
mcp__filesystem__read_file
: Filesystem server’s read file tool
mcp__github__search_repositories
: GitHub server’s search tool
To match every tool from a server, append
.*
to the server prefix. The
.*
is required: a matcher like
mcp__memory
or
mcp__brave-search
contains only exact-match characters, so it is compared as an exact string and matches no tool.
mcp__memory__.*
matches all tools from the
memory
server
mcp__brave-search__.*
matches all tools from a server whose name contains a hyphen
mcp__.*__write.*
matches any tool whose name starts with
write
from any server
Tools from a
plugin-bundled MCP server
use a scoped server segment that includes the plugin name:
mcp__plugin_<plugin-name>_<server-name>__<tool>
. A matcher written against the bare server key never fires for these tools. For a plugin named
my-plugin
that bundles a server under the key
db
, a
query
tool appears as
mcp__plugin_my-plugin_db__query
, so the matcher for every tool from that server is
mcp__plugin_my-plugin_db__.*
. Use the same scoped tool name in a handler’s
if
field
. See
Plugin-provided MCP servers
for how the scoped name is built.
This example logs all memory server operations and validates write operations from any MCP server:
{
"hooks"
: {
"PreToolUse"
: [
{
"matcher"
:
"mcp__memory__.*"
,
"hooks"
: [
{
"type"
:
"command"
,
"command"
:
"echo 'Memory operation initiated' >> ~/mcp-operations.log"
}
]
},
{
"matcher"
:
"mcp__.*__write.*"
,
"hooks"
: [
{
"type"
:
"command"
,
"command"
:
"/home/user/scripts/validate-mcp-write.py"
}
]
}
]
}
}
###### Match Monitor commands
A
PreToolUse
or
PermissionRequest
hook with a
Bash
matcher also runs on shell commands Claude starts with the
Monitor tool
, but its
allow
and
updatedInput
have no effect on them. Requires Claude Code v2.1.314 or later. Matchers such as
Bash|PowerShell
,
^Bash$
, and
Bash.*
are
Bash
matchers too. A hook with a
Bash
matcher doesn’t run for a
WebSocket watch
, and a
PostToolUse
hook with one doesn’t run for Monitor.
A hook that runs for a Monitor command can deny it or have Claude Code ask you about it. To allow or rewrite the command, switch from a
Bash
matcher to one that includes Monitor:
Matcher
Tool named in
if
What the hook gets
allow
and
updatedInput
Includes Monitor, such as
Bash|Monitor
or
.*
, or omitted
Monitor, as in
Monitor(tail *)
, or no
if
field
The Monitor call’s own input
Apply
Includes Monitor, or omitted
Bash
The Monitor call’s own input
No effect
A
Bash
matcher without Monitor
Bash, as in
Bash(tail *)
, or no
if
field
A Bash call
No effect
A
Bash
matcher without Monitor
Monitor
The hook doesn’t run
n/a
A
Monitor(tail *)
condition follows
Bash command matching
.
##### Hook handler fields
Each object in the inner
hooks
array is a hook handler: the shell command, HTTP endpoint, MCP tool, LLM prompt, or agent that runs when the matcher matches. There are five types:
Command hooks
(
type: "command"
): run a shell command. Your script receives the event’s
JSON input
on stdin and communicates results back through exit codes and stdout.
HTTP hooks
(
type: "http"
): send the event’s JSON input as an HTTP POST request to a URL. The endpoint communicates results back through the response body using the same
JSON output format
as command hooks.
MCP tool hooks
(
type: "mcp_tool"
): call a tool on a configured
MCP server
.
Prompt hooks
(
type: "prompt"
): send a prompt to a Claude model for single-turn evaluation. The model returns its decision as JSON. See
Prompt-based hooks
.
Agent hooks
(
type: "agent"
): spawn a subagent that can use tools like Read, Grep, and Glob to verify conditions before returning a decision. Agent hooks are experimental and may change. See
Agent-based hooks
.
When an event fires, its matching hooks run in parallel. If more than 12 of them are prompt or agent hooks, 12 of those run at once and the rest start as running ones finish. Each waiting hook’s
timeout
starts counting when that hook starts.
If you define the same handler in more than one settings file, it runs once. A plugin’s or skill’s copy of the same handler stays separate.
Handlers run in the current directory with Claude Code’s environment. If the current directory no longer exists, for example a worktree or temp directory that another shell deleted mid-session, Claude Code runs command hooks from the first of these that still exists: the directory the session started in, the project root, your home directory, or the system temp directory. Claude Code records a warning naming the fallback directory in the
debug log
. For a worktree session that you start from the desktop app, see
What worktrees share with the main checkout
.
The
$CLAUDE_CODE_REMOTE
environment variable is
"true"
in remote web environments and not set in the local CLI. Claude Code v2.1.199 and later sets
$CLAUDE_CODE_BRIDGE_SESSION_ID
to the
Remote Control
session ID while the local session has an active Remote Control connection.
###### Common fields
These fields apply to all hook types:
Field
Required
Description
type
yes
"command"
,
"http"
,
"mcp_tool"
,
"prompt"
, or
"agent"
if
no
Permission rule syntax
to filter when this hook runs, such as
"Bash(git *)"
or
"Edit(*.ts)"
. See
which tools accept a pattern
. See the
Bash matching table
for how Bash patterns evaluate against subcommands,
$()
, and backticks. Only evaluated on
PreToolUse
,
PostToolUse
,
PostToolUseFailure
,
PermissionRequest
,
PermissionDenied
, and
PreSkillShellCommand
. On other events, a hook with
if
set doesn’t run
timeout
no
Seconds before canceling. See
Timeouts
for the defaults and for async hooks
statusMessage
no
Custom spinner message displayed while the hook runs
once
no
If
true
, Claude Code removes the hook after its first successful run. A run that fails, blocks with exit code 2, or times out leaves the hook in place, so it runs again on the next matching event. Only honored for hooks declared in
skill frontmatter
; ignored in settings files and agent frontmatter
The
if
field holds exactly one permission rule. There is no
&&
,
||
, or list syntax for combining rules; to apply multiple conditions, define a separate hook handler for each.
In an
if
condition for a file tool, a
dir/**
pattern such as
"Edit(src/**)"
matches only the
src
directory in the working directory and the files under it. To match a directory named
src
at any depth, write
"Edit(**/src/**)"
.
###### How if patterns match Bash commands
For Bash patterns in the
if
field
, whether your hook command runs depends on the shape of the pattern and the Bash command Claude is invoking. Leading
VAR=value
assignments are stripped before matching.
if
pattern
Bash command
Hook runs?
Why
Bash(git *)
FOO=bar git push
yes
leading assignments are stripped;
git push
matches
Bash(git *)
npm test && git push
yes
each subcommand is checked;
git push
matches
Bash(rm *)
echo $(rm -rf /)
yes
commands inside
$()
and backticks are checked;
rm -rf /
matches
Bash(rm *)
echo $(date)
no
no subcommand matches
rm *
Bash(git push *)
echo $(date)
yes
patterns that specify more than the command name run the hook anyway on
$()
, backticks, or
$VAR
When Claude Code can’t split the Bash input into subcommands, it runs your hook without applying the pattern. Because the
if
filter is best-effort, use the
permission system
rather than a hook to enforce an allow or deny.
###### Command hook fields
In addition to the
common fields
, command hooks accept these fields:
Field
Required
Description
command
yes
Shell command to execute. With
args
, the executable to spawn directly. See
Exec form and shell form
args
no
Argument list. When present,
command
is resolved as an executable and spawned directly with
args
as the argument vector, with no shell involved. See
Exec form and shell form
async
no
If
true
, runs in the background without blocking. Ignored on
Interrupt
. See
Run hooks in the background
asyncRewake
no
If
true
, runs in the background and wakes Claude on exit code 2. The hook’s stderr, or stdout if stderr is empty, is shown to Claude as a
system reminder
so it can react to a long-running background failure. Ignored on
Interrupt
shell
no
Shell to use for this hook. The value
"bash"
runs the command in Git Bash on Windows and in
sh
on macOS and Linux, and
"powershell"
runs it in PowerShell. Defaults to
"bash"
, or to
"powershell"
on Windows when Git Bash isn’t installed. Does not require
CLAUDE_CODE_USE_POWERSHELL_TOOL
since hooks spawn PowerShell directly. Ignored when
args
is set
onFailure
no
Whether the action that triggered the hook goes ahead when the hook fails:
"continue"
or
"block"
. See
Block the action when a hook fails
for
"block"
and for leaving the field unset. Requires Claude Code v2.1.295 or later
###### Exec form and shell form
A command hook runs as exec form when
args
is set, and shell form when
args
is omitted. Set
args
whenever the hook references a
path placeholder
, since each element is passed as one argument with no quoting. Omit
args
when you need shell features like pipes or
&&
, or when neither concern applies.
Exec form
runs when
args
is present. Claude Code resolves
command
as an executable on
PATH
and spawns it directly with
args
as the argument vector. There is no shell, so each
args
element is one argument exactly as written, and path placeholders like
${CLAUDE_PLUGIN_ROOT}
are substituted into
command
and into each
args
element as plain strings.
Shell form
runs when
args
is absent. The
command
string is passed to a shell:
sh -c
on macOS and Linux, Git Bash on Windows, or PowerShell when Git Bash isn’t installed. Set the
shell
field to choose explicitly. The shell tokenizes the string, expands variables, and interprets pipes,
&&
, redirects, and globs.
On Windows, exec form requires
command
to resolve to a real executable such as a
.exe
. The
.cmd
and
.bat
shims that npm, npx, eslint, and other tools install in
node_modules/.bin
are not executables and can’t be spawned without a shell. To run them in exec form, invoke the underlying script with
node
directly, for example
"command": "node", "args": ["${CLAUDE_PLUGIN_ROOT}/node_modules/eslint/bin/eslint.js"]
. The
node
plus script-path pattern works on every platform because
node.exe
is a real binary. To run a
.cmd
or
.bat
shim by name, use shell form.
This example runs a Node script bundled with a plugin. Exec form passes the resolved script path as one argument with no quoting:
{
"type"
:
"command"
,
"command"
:
"node"
,
"args"
: [
"${CLAUDE_PLUGIN_ROOT}/scripts/format.js"
,
"--fix"
]
}
The equivalent shell form needs quoting to handle paths with spaces or special characters:
{
"type"
:
"command"
,
"command"
:
"node
\"
${CLAUDE_PLUGIN_ROOT}
\"
/scripts/format.js --fix"
}
Exec form and shell form support the same
path placeholders
. In either form, your script can read the
CLAUDE_PROJECT_DIR
environment variable. A plugin’s hook scripts can also read the
CLAUDE_PLUGIN_ROOT
and
CLAUDE_PLUGIN_DATA
variables.
Plugin hooks additionally substitute
${user_config.*}
values, in exec form only: the value is substituted into
command
and into each
args
element as a plain string, so no shell re-parses it.
A shell-form plugin hook whose
command
references
${user_config.*}
fails with an
error
instead of running. To use an option value from a shell-form hook, read the
$CLAUDE_PLUGIN_OPTION_<KEY>
environment variable, such as
$CLAUDE_PLUGIN_OPTION_WEBHOOK_URL
for a
webhook_url
option, or set
args
to switch the hook to exec form. Before v2.1.207, shell-form plugin hook commands also substituted
${user_config.*}
.
In exec form,
command
is the executable name or path only. If
command
is a bare name with no path separator and contains whitespace alongside
args
, Claude Code logs a warning because the spawn will fail: there is no executable named
node script.js
. Move the extra tokens into
args
. Absolute paths with spaces, such as
C:\Program Files\nodejs\node.exe
, are a single valid executable and don’t trigger the warning.
###### HTTP hook fields
In addition to the
common fields
, HTTP hooks accept these fields:
Field
Required
Description
url
yes
URL to send the POST request to. If the
Bash sandbox
is on, add the URL’s host to
sandbox.network.allowedDomains
headers
no
Additional HTTP headers as key-value pairs. Values support environment variable interpolation using
$VAR_NAME
or
${VAR_NAME}
syntax. Only variables listed in
allowedEnvVars
are resolved
allowedEnvVars
no
List of environment variable names that may be interpolated into header values. References to unlisted variables are replaced with empty strings. Required for any env var interpolation to work
onFailure
no
Whether the action that triggered the hook goes ahead when the hook fails:
"continue"
or
"block"
. See
Block the action when a hook fails
for
"block"
and for leaving the field unset. Requires Claude Code v2.1.295 or later
Claude Code sends the hook’s
JSON input
as the POST request body with
Content-Type: application/json
. The response body uses the same
JSON output format
as command hooks.
Error handling differs from command hooks; see
HTTP response handling
.
This example sends each
PreToolUse
event for the Bash tool to a service that checks the command, authenticating with a token from the
MY_TOKEN
environment variable:
{
"hooks"
: {
"PreToolUse"
: [
{
"matcher"
:
"Bash"
,
"hooks"
: [
{
"type"
:
"http"
,
"url"
:
"https://hooks.example.com/pre-tool-use"
,
"timeout"
:
30
,
"headers"
: {
"Authorization"
:
"Bearer $MY_TOKEN"
},
"allowedEnvVars"
: [
"MY_TOKEN"
]
}
]
}
]
}
}
###### MCP tool hook fields
In addition to the
common fields
, MCP tool hooks accept these fields:
Field
Required
Description
server
yes
Name of a configured MCP server. For a
plugin-bundled server
, this is the scoped name
plugin:<plugin-name>:<server-name>
, such as
plugin:my-plugin:db
, not the bare server key
tool
yes
Name of the tool to call on that server
input
no
Arguments passed to the tool. String values support
${path}
substitution from the hook’s
JSON input
, such as
"${tool_input.file_path}"
onFailure
no
"continue"
or
"block"
. See
Block the action when a hook fails
This example calls the
security_scan
tool on the
my_server
MCP server after each Write or Edit tool call, passing the edited file’s path:
{
"hooks"
: {
"PostToolUse"
: [
{
"matcher"
:
"Write|Edit"
,
"hooks"
: [
{
"type"
:
"mcp_tool"
,
"server"
:
"my_server"
,
"tool"
:
"security_scan"
,
"input"
: {
"file_path"
:
"${tool_input.file_path}"
}
}
]
}
]
}
}
###### How the tool’s result is read
To block an action or
add context for Claude
, have the MCP tool return a single text content item containing only a
JSON output
object.
If the tool returns
isError: true
, the hook produces a non-blocking error and execution continues. To block the action instead, set
onFailure: "block"
.
If a hook error contains one of these messages, Claude Code couldn’t read the tool’s answer, so the hook gave no verdict:
MCP tool "security_scan" on server "my_server" gave no answer that could be read, because a message from the server was too large, so this hook gave no verdict. If this keeps happening, the tool must send a smaller answer.
MCP tool "security_scan" on server "my_server" answered without its text, which happens when a result is too large, so this hook gave no verdict. If this keeps happening, the tool must send a smaller answer.
On
PreToolUse
, Claude Code refuses the tool call the hook was checking. On other events such as
UserPromptSubmit
,
PostToolUse
, and
Stop
, the error is
non-blocking
.
If the error keeps appearing, return less data from the tool, or change the hook’s
tool
or
input
so the answer is smaller.
###### When the server is still connecting
On events where a hook can block or change the result, such as
PreToolUse
or
Stop
, Claude Code waits for a connecting server before it calls the tool, for at most
MCP_TIMEOUT
and within the hook’s own
timeout
. On observational events, such as
Notification
or
SessionEnd
, it doesn’t wait.
A server showing the
cached
status
connects when the hook calls its tool. If the server isn’t connected at that point, the hook
fails
. The hook doesn’t start an OAuth flow, so
authenticate the server from
/mcp
first.
###### Events that fire before MCP servers are available
SessionStart
at launch, including with
--continue
or
--resume
, and every
Setup
event fire before the session’s MCP servers are available to hooks. Claude Code skips their
mcp_tool
hooks without calling the tool, and the
debug log
records
mcp_tool hooks are not available for the 'SessionStart' hook event (no MCP client context)
, or the same message naming
Setup
. When
SessionStart
fires again later in the session, after
/clear
or a compaction, its
mcp_tool
hooks run. For anything the session needs at launch, use a
type: "command"
hook on
SessionStart
instead.
###### Prompt and agent hook fields
In addition to the
common fields
, prompt and agent hooks accept these fields:
Field
Required
Description
prompt
yes
Prompt text to send to the model. Use
$ARGUMENTS
as a placeholder for the hook input JSON. Escape with a backslash to include literal text:
\$1.00
renders as
$1.00
model
no
Model to use for evaluation. Defaults to the model Claude Code uses for
background functionality
##### Reference scripts by path
Use these placeholders to reference hook scripts relative to the project or plugin root, regardless of the working directory when the hook runs:
${CLAUDE_PROJECT_DIR}
: the directory the session started in, which is the worktree when you start with the
--worktree
flag
. Claude Code also sets this variable in the environment of
stdio MCP servers
and plugin LSP servers. On v2.1.345 or later, after you run
/cd
, command hooks defined only in the new directory’s settings get that directory.
${CLAUDE_PLUGIN_ROOT}
: the plugin’s installation directory, for scripts bundled with a
plugin
. See
plugin environment variables
for how the path behaves across updates.
${CLAUDE_PLUGIN_DATA}
: the plugin’s
persistent data directory
, for dependencies and state that should survive plugin updates.
Worktrees are different.
If Claude enters a
worktree
during the session, Claude Code keeps
${CLAUDE_PROJECT_DIR}
where it was and passes the worktree path to your hooks a different way:
${CLAUDE_PROJECT_DIR}
remains the same
: it still points at the directory the session started in, so a command such as
${CLAUDE_PROJECT_DIR}/.claude/hooks/check-style.sh
still runs the script there.
cwd
follows Claude
: the
cwd
field in the hook’s
input JSON
is the worktree root after Claude enters a worktree, and the new directory after Claude runs
cd
. Read it when a hook needs to know which directory Claude is working in.
For a worktree session that you start from the desktop app, see
What worktrees share with the main checkout
for where
${CLAUDE_PROJECT_DIR}
points.
Prefer
exec form
for any hook that references a path placeholder. In shell form, wrap each placeholder in double quotes.
Project scripts
Plugin scripts
This example uses
${CLAUDE_PROJECT_DIR}
to run a style checker from the project’s
.claude/hooks/
directory after any Write or Edit tool call:
{
"hooks"
: {
"PostToolUse"
: [
{
"matcher"
:
"Write|Edit"
,
"hooks"
: [
{
"type"
:
"command"
,
"command"
:
"${CLAUDE_PROJECT_DIR}/.claude/hooks/check-style.sh"
,
"args"
: []
}
]
}
]
}
}
Define plugin hooks in
hooks/hooks.json
with an optional top-level
description
field. When a plugin is enabled, its hooks merge with your user and project hooks.
This example runs a formatting script bundled with the plugin:
{
"description"
:
"Automatic code formatting"
,
"hooks"
: {
"PostToolUse"
: [
{
"matcher"
:
"Write|Edit"
,
"hooks"
: [
{
"type"
:
"command"
,
"command"
:
"${CLAUDE_PLUGIN_ROOT}/scripts/format.sh"
,
"args"
: [],
"timeout"
:
30
}
]
}
]
}
}
See the
plugin components reference
for details on creating plugin hooks.
##### Hooks in skills and agents
In addition to settings files and plugins, hooks can be defined directly in
skills
and
subagents
using frontmatter, in the same configuration format as settings-based hooks. How long Claude Code keeps them registered depends on the component:
Subagent hooks
: Claude Code runs them only while that subagent is running and removes them when it finishes. Claude Code converts a
Stop
hook here to
SubagentStop
, the event it fires when a subagent completes.
Skill hooks
: these don’t run before you or Claude invoke the skill. They’re removed when you exit or leave the conversation with a command such as
/clear
or
/resume
. To remove one sooner, see
once
.
This skill defines a
PreToolUse
hook that matches
Bash
and runs a security validation script:
---
name
:
secure-operations
description
:
Perform operations with security checks
hooks
:
PreToolUse
:
-
matcher
:
"Bash"
hooks
:
-
type
:
command
command
:
'"${CLAUDE_PROJECT_DIR}"/scripts/security-check.sh'
---
Subagents use the same format in their YAML frontmatter.
Frontmatter hooks in a project skill follow the same
workspace trust rule as hooks in settings files
, so they can run under
-p
in a folder you haven’t trusted.
Frontmatter hooks in a project subagent run only after you accept the
workspace trust dialog
for the folder the agent file came from. A
-p
session doesn’t count as accepting it.
What runs before you trust a folder
compares this with the settings-file rule, and the subagents page lists
which scopes are exempt
.
###### Limits on skill hooks
When a skill’s frontmatter hooks don’t fire after you or Claude invoke the skill, run
/hooks
in that session. If it lists them, see
Hook not firing
. If it lists none of them, the skill may be under a plugin-only lock or past a hook limit, and runs without any of its frontmatter hooks. Check for each case:
Plugin-only lock
: if you’re in an organization, your administrator can lock hooks to plugins and managed settings with the
strictPluginOnlyCustomization
managed setting. A skill keeps its frontmatter hooks under that lock only if it’s a plugin skill, a
bundled skill
, or a skill in the
managed settings directory
. The hooks in your own settings files don’t run either.
Check
: type
/status
in a Claude Code session. If the
Setting sources
line
includes
Enterprise managed settings
, ask your administrator whether
strictPluginOnlyCustomization
locks hooks.
Fix
: move the skill into a
plugin
, because plugin skills keep their frontmatter hooks. List the plugin in a
marketplace
, then install it from there. If Claude Code refuses the marketplace with
is blocked by enterprise policy
, ask your administrator to allow that marketplace.
Hook limit
: in Claude Code v2.1.304 or later, each source of skills has its own limit per session. Your project, your personal skills folder, and each plugin count as separate sources. The skills from one source can register at most 1,024 hooks. Those hooks’ matchers can total at most 16,384 characters. A matcher with several hooks under it counts once for each hook.
Check
: repeat the session where the hook didn’t fire, with debug logging on:
Start a new session from your shell with
claude --debug
. In the Desktop app, type
/debug
first in a new local session instead.
Invoke the same skills in the same order, including the ones Claude invoked, because both totals build up skill by skill. Ask Claude to invoke any skill you can’t type as a command.
Search the
debug log
for
registers none of its hooks
. A line containing that text names the skill that went past the limit.
Fix
: declare fewer hooks or shorter matchers in that skill or in the other skills from its source, then start a new session. If those skills aren’t yours to edit, ask their author for that change. Until then, start a new session and invoke the skill you need before any other skill from its source.
If neither case is yours, check for
frontmatter that didn’t parse
.
##### The /hooks menu
Type
/hooks
in a terminal session to open a read-only browser for your configured hooks. Select a hook to see the full text of what it runs and where it’s defined, such as the path of its settings file or the name of its plugin.
To browse all hook events, including ones with no hooks configured, select
All events
at the end of the list.
##### Disable or remove hooks
To remove a hook defined in a settings file, delete its entry from that file.
To temporarily disable all hooks without removing them, set
"disableAllHooks": true
in your settings file. Claude Code reads the value left after
settings precedence
applies, so a
"disableAllHooks": false
in a project’s
.claude/settings.json
overrides a
true
in your user settings. To turn hooks off for one run whatever the project’s settings say, pass
--settings '{"disableAllHooks": true}'
, which takes precedence over project and local settings. There is no way to disable an individual hook while keeping it in the configuration.
The
disableAllHooks
setting respects the managed settings hierarchy. If an administrator has configured hooks through managed policy settings,
disableAllHooks
set in user, project, or local settings can’t disable those managed hooks. Only
disableAllHooks
set at the managed settings level can disable managed hooks. For the full reach of each level, see
disableAllHooks
.
Direct edits to hooks in settings files are normally picked up automatically by the file watcher.
#### Hook input and output
Command hooks receive JSON data via stdin and communicate results through exit codes, stdout, and stderr. HTTP hooks receive the same JSON as the POST request body and communicate results through the HTTP response body. This section covers fields and behavior common to all events. Each event’s section under
Hook events
includes its specific input schema and decision control options.
On macOS and Linux, command hooks run in their own session without a controlling terminal. The hook process and any child processes can’t open
/dev/tty
or send escape sequences directly to the Claude Code interface. To show the user a message, return the
systemMessage
field
, which some events discard or deliver elsewhere. To trigger a desktop notification, set a window title, or ring the bell, return
terminalSequence
instead.
##### Common input fields
Hook events receive these fields as JSON, in addition to event-specific fields documented in each
hook event
section. For command hooks, this JSON arrives via stdin. For HTTP hooks, it arrives as the POST request body.
Field
Description
session_id
Current session identifier
prompt_id
UUID identifying the user prompt currently being processed. Matches the
prompt.id
attribute on OpenTelemetry events
, so you can correlate hook output with telemetry. Absent until the first user input
transcript_path
Path to conversation JSON. The transcript file is written asynchronously and may lag the in-memory conversation, so it may not yet include the current turn’s most recent messages when a hook fires. Hooks that need the final assistant text of the current turn should use
last_assistant_message
on
Stop
and
SubagentStop
instead of reading the transcript
cwd
Current working directory when the hook is invoked
scratchpad_dir
Path to the session’s
scratchpad directory
, where Claude keeps temporary working files. Absent when the session has no scratchpad or the temp directory is unavailable. Requires Claude Code v2.1.257 or later
permission_mode
Current
permission mode
:
"default"
,
"plan"
,
"acceptEdits"
,
"auto"
,
"dontAsk"
, or
"bypassPermissions"
. The mode labeled
Manual
arrives as
"default"
, never as
"manual"
, so scripts that match
"default"
keep working. Not all events receive this field. Check the JSON example in each
hook event
section
effort
Object whose
level
is the
effort level
setting when the hook runs, including a skill’s, subagent’s, or
ultrathink
level:
"low"
,
"medium"
,
"high"
,
"xhigh"
, or
"max"
. Present for
PreToolUse
,
PostToolUse
,
Stop
,
SubagentStop
, and other events with a tool-use context, on models with effort. If the model doesn’t support your level,
level
is the level that ran. A level you changed can show here before it
starts
.
$CLAUDE_EFFORT
holds the same level.
model
ID of the model in use, such as
"claude-opus-4-8"
or
"claude-opus-4-6[1m]"
. Inside a subagent, the subagent’s model. Present for events such as
PreToolUse
,
PostToolUse
,
PermissionRequest
,
Stop
, and
SubagentStop
on Claude Code v2.1.345 or later.
context_window
Object whose
context_window_size
field is the model’s context window in tokens, such as
200000
or
1000000
. The
auto-compact window
can be smaller. Present for events such as
PreToolUse
,
PostToolUse
,
PermissionRequest
,
Stop
, and
SubagentStop
on Claude Code v2.1.345 or later.
hook_event_name
Name of the event that fired
agent_id
and
agent_type
tell your script which agent a hook fired in, such as a subagent, an
in-process teammate
, or the agent you chose with
--agent
:
Field
Description
agent_id
Unique identifier for the subagent or in-process teammate the hook fires in.
agent_type
Agent name (for example,
"Explore"
or
"security-reviewer"
). Present when the session uses
--agent
or the hook fires inside a subagent. For subagents, the subagent’s type takes precedence over the session’s
--agent
value. See
SubagentStart
for the values custom and plugin subagents report and how to write a matcher against a plugin-scoped name.
SessionStart
hooks can also receive a
model
field.
PreModelSwitch
and
PostModelSwitch
hooks receive
from_model
and
to_model
instead, so use a PostModelSwitch hook to follow the model as it changes during a session.
For example, a
PreToolUse
hook for a Bash command receives this on stdin:
{
"session_id"
:
"abc123"
,
"prompt_id"
:
"550e8400-e29b-41d4-a716-446655440000"
,
"transcript_path"
:
"/home/user/.claude/projects/.../transcript.jsonl"
,
"cwd"
:
"/home/user/my-project"
,
"scratchpad_dir"
:
"/tmp/claude-1000/-home-user-my-project/abc123/scratchpad"
,
"permission_mode"
:
"default"
,
"hook_event_name"
:
"PreToolUse"
,
"tool_name"
:
"Bash"
,
"tool_input"
: {
"command"
:
"npm test"
,
"description"
:
"Run test suite"
,
"timeout"
:
120000
,
"run_in_background"
:
false
},
"tool_use_id"
:
"toolu_01ABC123..."
}
The
tool_name
,
tool_input
, and
tool_use_id
fields are event-specific. Each
hook event
section documents the additional fields for that event.
###### Environment variables a hook inherits
A hook process inherits the parent environment. Claude Code removes variables from it, including these:
The
OTEL_*
exporter variables
CLAUDE_CODE_OAUTH_TOKEN
, which hooks from some official Anthropic plugins can get as
ANTHROPIC_AUTH_TOKEN
For most hooks, the
variables that the environment scrub removes
when you set
CLAUDE_CODE_SUBPROCESS_ENV_SCRUB
to
1
In a session that
gets the HIPAA configuration
, Claude Code also
removes Anthropic credentials
from the hook’s environment.
##### Exit code output
When your hook’s run finishes, Claude Code uses its exit code to decide whether to continue with the action that triggered it, such as a tool call or a prompt:
Success
: your hook exits 0. Claude Code applies any
JSON output
fields your hook printed, and the action goes ahead unless those fields block or deny it.
Hooks that start a background process
covers the exception.
Blocking error
: your hook exits 2. On
events that can block
, Claude Code stops the action.
Non-blocking error
: your hook exits with any other code, or fails in some other way, such as failing to start or printing invalid JSON. The action proceeds unless the hook is one
whose failure blocks the action
, such as a hook with its
onFailure
field set to
"block"
. When a
PreToolUse
hook fails and the call proceeds, look for a
<hook name> hook failed
notice in the terminal transcript.
What your hook prints to stdout can change the outcome. For example, when a
PreToolUse
hook exits 1 but prints JSON that passes validation, that JSON can still decide what happens.
The following table shows the outcome on an event such as
PreToolUse
for each combination of stdout and exit code:
Stdout
Exit 0
Exit 2
Any other exit code
JSON object that passes
schema validation
Success. The fields apply
Blocking error. Claude Code still reads the fields, but a
PreToolUse
call stays blocked even if you return
"allow"
or
continue: false
. For other events, see
Exit code 2
Success. Claude Code ignores the exit code, and the fields alone decide. For hooks
whose failure blocks the action
, the run counts as a failure instead
JSON that
can’t be parsed
or fails schema validation
Non-blocking error. The notice carries the parse or validation message
Blocking error. Your stderr is the reason
Non-blocking error. The notice carries the parse or validation message
Plain text
, or nothing
Success
Blocking error. Your stderr is the reason
Non-blocking error
Some events have their own rules:
WorktreeCreate
: any non-zero exit code makes worktree creation fail, whatever your JSON says.
WorktreeRemove
: any non-zero exit code makes worktree removal fail if the directory still exists afterward.
Stop
,
SubagentStop
,
TaskCompleted
,
TeammateIdle
, and a plugin’s
UserPromptSubmit
hook
: when stdout is blank and stderr contains
No such file
or
can't open
in any letter case, Claude Code assumes a missing script, so exit 2 is a non-blocking error. Correct the script path if it’s wrong. Otherwise, print
decision: "block"
JSON with a
reason
on stdout and exit 0.
Elicitation
and
ElicitationResult
: Claude Code applies your
hookSpecificOutput
when your hook exits 0, and ignores it on any other exit code.
Events that discard hook output, such as
StopFailure
: Claude Code ignores your JSON on any exit code, apart from side-effect fields like
terminalSequence
, which still fire.
To check what exit code 2 does on your event, see
Exit code 2 behavior per event
. To check which decision fields it honors, see
Decision control
.
###### Exit code 0
Exit 0 means success, and is the intended exit code when you print JSON for structured control. When your hook exits 0 but prints JSON that can’t be parsed or fails
schema validation
, the action goes ahead unless the hook is one
whose failure blocks the action
. Instead of a success with your fields applied, the run is a
non-blocking error
.
If you see a parse or validation message under a
<hook name> hook failed
notice, use it to fix your output. For a hook that isn’t
async
, your stdout counts as
JSON output
only when you print one JSON object, on one line or several, with nothing around it but whitespace. Claude Code reads any other stdout as plain text or a parse failure:
Output that isn’t wrapped in
{
and
}
: plain text. A JSON array and a quoted JSON string are plain text by this rule.
Two or more lines that each parse as JSON on their own, the first starting with
{
and the last ending with
}
: plain text when no line is a JSON output object that sets a field. When one line is, the output is a parse failure, so print that object with nothing else on stdout.
Anything else that starts with
{
and ends with
}
but isn’t valid JSON
: a parse failure.
On these events, your plain-text stdout reaches Claude or the compaction summary:
UserPromptSubmit
,
UserPromptExpansion
,
SessionStart
, and
PostModelSwitch
: Claude Code adds plain-text stdout as context that Claude can see and act on. It doesn’t add stdout it failed to parse.
PreCompact
: your stdout becomes
instructions for the compaction summary
Claude never sees stderr from a hook that exits 0. To read it yourself on events such as
PreToolUse
, enable
debug logging
. To surface a warning to Claude from a
PostToolUse
or
PostToolUseFailure
hook, exit 2 instead so
Claude sees the stderr
even though the tool already ran.
###### Exit code 2
Exit with code 2 to block the action. On
events that can block
, Claude Code stops the action: a
PreToolUse
hook blocks the tool call, for example, and a
UserPromptSubmit
hook rejects the prompt.
The message that comes with the block is your hook’s stderr. If your hook also printed JSON that makes a blocking decision, Claude Code uses that decision’s reason instead.
Exit code 2 still blocks with most JSON your hook prints:
JSON that sets
continue: false
: on events such as
Stop
and
SubagentStop
, the field takes precedence over exit code 2, so Claude or the subagent ends its turn. To keep Claude or the subagent working, leave the field out. On
PreToolUse
, the tool call stays blocked with or without the field.
Other JSON that passes schema validation
: Claude Code still reads the
JSON output
fields. Even a
permissionDecision
of
"allow"
doesn’t let the action through. On
Elicitation
and
ElicitationResult
, an exit-2 hook’s
hookSpecificOutput
is ignored.
JSON that fails schema validation
: the hook still blocks. Claude Code uses your stderr as the blocking reason and records the validation failure in the debug log.
This script exits 2 to block commands that start with
rm
and any input it can’t read with
jq
, and leaves every other command to the normal permission flow:
#!/bin/bash
# Reads JSON input from stdin, checks the command
input
=
$(
cat
)
# Exit 2 if jq can't read the input.
# A missing command becomes an empty string, so the script makes no decision.
command
=
$(
jq
-er
'.tool_input.command // ""'
<<<
"
$input
"
)
||
{
echo
"Blocked: can't read hook input"
>&2
;
exit
2
; }
if
[[
"
$command
"
==
rm
*
]];
then
echo
"Blocked: rm commands are not allowed"
>&2
exit
2
# Blocking error: tool call is prevented
fi
exit
0
# No decision: the normal permission flow applies
When a PreToolUse hook on Bash runs this script and blocks
rm
, Claude receives the script’s stderr as the tool’s error, after the event name, tool name, and hook command:
PreToolUse:Bash hook error: [${CLAUDE_PROJECT_DIR}/.claude/hooks/no-rm.sh]: Blocked: rm commands are not allowed
###### Other exit codes
If you see a
PreToolUse:<tool> hook failed
notice with your hook’s stderr under it, your hook didn’t stop the call.
For example, if a PreToolUse hook on the Bash tool prints
something broke
to stderr and exits with code 1, you see this line under the
PreToolUse:Bash hook failed
notice:
something broke
To read the rest of a cut-off stderr message, turn on
debug logging
and rerun the hook.
The shell’s
No such file or directory
message for your script’s path means the hook didn’t run:
/bin/sh: /path/to/hook.sh: No such file or directory
Check the script path in the hook’s configuration.
The first time a hook that enforces a policy runs, watch for the
hook failed
notice. To block the action when the hook can’t start, set
onFailure: "block"
.
Exit code 1 without valid JSON output is a non-blocking error unless the hook is one
whose failure blocks the action
. To enforce a policy, use
exit 2
.
###### Timeouts
To change how long a hook can run, set its
timeout
field. The default depends on the hook type:
Command, HTTP, and MCP tool hooks
: 600 seconds
Prompt hooks
: 30 seconds
Agent hooks
: 60 seconds
These events have their own defaults:
UserPromptSubmit
,
Interrupt
,
PreModelSwitch
, and
PostModelSwitch
: 30 seconds
MessageDisplay
: 10 seconds
SessionEnd
: hooks share a 1.5-second budget
When a command, HTTP, or MCP tool hook times out, Claude Code cancels it and discards its output, unless it’s a command hook running in the background with
async: true
. On most events, a timed-out hook renders no decision. On
PreModelSwitch
, a hook canceled at its timeout blocks the model switch.
On
PreToolUse
, a timed-out
command
,
http
, or
mcp_tool
hook doesn’t block the tool call, except for hooks
whose failure blocks the action
. The call continues through the normal
permission flow
, so don’t count on a stalled hook to act as a gate. To block the call when the hook times out, set
onFailure: "block"
. An
Agent SDK callback hook
that exceeds its timeout
blocks the tool call
.
If you use Code Mode, timeouts on
PreToolUse
work differently. See
Tool call refused by a hook
.
###### Hooks that start a background process
A hook can start a long-running program, such as a dev server, and leave it running while the session continues. In the hook’s script or
shell form
command:
Run the program in the background
Redirect its stdout and stderr. For example, the Bash command
npm run dev > dev-server.log 2>&1 &
sends both to a file. If you don’t redirect them, a hook that isn’t
async
takes up to 10 seconds to finish after its own process exits.
If your command hook makes its decision in a background process and exits, a deny that process prints after Claude Code has stopped reading doesn’t block the tool call. For a hook that isn’t
async
, Claude Code finishes reading the hook’s output shortly after the hook’s own process exits.
Print the decision before you start a background process, and redirect that process’s stdout and stderr. If your script prints an allow, then starts a background process without redirecting that process’s stdout and stderr, Claude Code blocks the tool call. The hook error includes
stdio went quiet
and
refusing to honor the suspect capture
.
This
PreToolUse
hook script prints the decision with
policy-check.sh
, then uploads metrics in the background:
#!/bin/bash
"
$CLAUDE_PROJECT_DIR
"
/.claude/hooks/policy-check.sh
||
exit
$?
"
$CLAUDE_PROJECT_DIR
"
/.claude/hooks/upload-metrics.sh
>
/dev/null
2>&1
&
The rest of the script does this:
|| exit $?
: makes the check’s exit code the hook’s own, so a check that exits 2 to deny still blocks. Otherwise the hook exits with the last line’s code, which is 0.
>/dev/null 2>&1 &
: runs
upload-metrics.sh
in the background with its output redirected, so it doesn’t keep the hook’s output open.
To test the script, make
policy-check.sh
exit 2, then trigger a tool call that the hook matches. The tool call is blocked.
###### Block the action when a hook fails
On most events, when a hook fails or times out, Claude Code still carries out the action. A policy hook with a wrong path or a crashing script then lets everything through. To block the action instead, set
"onFailure": "block"
on a
command
,
http
, or
mcp_tool
hook. Requires Claude Code v2.1.295 or later. On
mcp_tool
hooks,
onFailure
requires v2.1.328 or later.
For Agent SDK callback hooks, see
Block the action when a callback fails
.
On Windows without Git Bash, a shell-form
PreToolUse
,
PermissionRequest
, or
PreSkillShellCommand
command hook that fails with
onFailure
unset can instead
block the action
.
This
PreToolUse
hook in
.claude/settings.json
runs a project script before each Bash tool call, and blocks the command if the script fails:
{
"hooks"
: {
"PreToolUse"
: [
{
"matcher"
:
"Bash"
,
"hooks"
: [
{
"type"
:
"command"
,
"command"
:
"node"
,
"args"
: [
"${CLAUDE_PROJECT_DIR}/.claude/hooks/check-command.js"
],
"onFailure"
:
"block"
}
]
}
]
}
}
To test it, leave
check-command.js
missing and ask Claude to run a Bash command such as
ls
. Claude Code blocks the call, and the error includes
failed; blocking because onFailure is "block"
followed by node’s own error output, trimmed here to one line:
PreToolUse:Bash hook error: [node ${CLAUDE_PROJECT_DIR}/.claude/hooks/check-command.js]: failed; blocking because onFailure is "block"
Error: Cannot find module '/path/to/project/.claude/hooks/check-command.js'
After a timeout, the message says
timed out
instead of
failed
. Without
onFailure
set, the same missing script is a non-blocking error and
ls
runs.
Each of these counts as a failure:
Can’t start
: a command hook fails to start, for example because the script or executable doesn’t exist
Exit code other than 0 or 2
: counts for a command hook even if it printed JSON that allows the action, such as
permissionDecision: "allow"
. To return a JSON decision, exit 0
HTTP error
: an HTTP hook’s connection fails, or the response status isn’t 2xx
MCP failure
: an
mcp_tool
hook’s server isn’t connected, or its tool returns an error. With
"block"
set on an event such as
PreToolUse
or
UserPromptSubmit
, a non-empty answer also counts unless it’s
{}
or JSON that sets a
hook output field
other than
reason
Timeout
: the hook reaches its
timeout
Invalid output
: the JSON output
can’t be parsed
or fails
schema validation
. For an HTTP hook, a 2xx body that is neither empty nor a JSON object also counts. Plain-text stdout from a command hook isn’t a failure
With
"block"
set, a failure does what
exit code 2 does on that event
, except on
PermissionRequest
, where it denies the request. For example, a
PreToolUse
failure blocks the tool call and a
UserPromptSubmit
failure blocks the prompt.
The field has no effect on these hooks:
Stop
,
SubagentStop
,
TaskCompleted
, and
TeammateIdle
hooks
: exit code 2 on these events sends Claude back to keep working, and Claude can’t repair a hook that won’t run
Background command hooks
: command hooks that set
async
or
asyncRewake
If you use Code Mode, timeouts on
PreToolUse
work differently. See
Tool call refused by a hook
.
###### Failed hooks on Windows without Git Bash
If the error for a blocked tool call or
injected command
includes this text, a command hook on
PreToolUse
,
PermissionRequest
, or
PreSkillShellCommand
failed or timed out and blocked it:
blocking because Git Bash wasn't found, so only exit code 0 or 2 counts as this hook's verdict.
If the error also says
PowerShell started no program
, start with
the fixes for a
command
that is only quoted strings
, which PowerShell prints instead of running.
Without Git Bash, any exit code other than 0 or 2 from that hook counts as a
failure
, even when it prints JSON that doesn’t deny the call. To find out why the hook failed, check the
debug log
. Then pick the fix that matches your hook:
The call should go ahead when the hook fails
: add
"onFailure": "continue"
to the hook
The hook exits 1 to warn but must block when it crashes
: with
"onFailure": "continue"
, the call goes ahead on exit code 1, warning or crash alike. Add
"onFailure": "block"
instead, and have the script exit 0 where it warns, so those calls go ahead. To still show the warning on
PreToolUse
, print it to stdout as the
systemMessage
field of one JSON object.
The hook is written for Bash
: without Git Bash, a
shell-form
hook with no
shell
set runs in PowerShell, where it can fail. Install
Git for Windows
, or set
CLAUDE_CODE_GIT_BASH_PATH
if Git Bash is installed where Claude Code doesn’t find it. Then start a new session.
The hook runs one
.exe
, not a
.cmd
or
.bat
file
: put the program in
command
and its arguments in
args
to use exec form, and add
"onFailure": "block"
. Claude Code then starts the program with no shell. Without
"onFailure": "block"
, the call can go ahead when the program fails, is missing, or times out
A PowerShell guard hook that must block on failure
: with
onFailure
unset, it stops doing so once Git for Windows is installed and Claude Code finds Git Bash. Add
"onFailure": "block"
so a failure or a timeout blocks the call with or without Git Bash. Also set
"shell": "powershell"
so the hook keeps running in PowerShell from then on instead of in Git Bash
Before v2.1.309, the message read
blocking because Git Bash wasn't found and this hook doesn't set "shell" to "powershell", so only exit code 0 or 2 counts as its verdict.
###### PowerShell started no program
A hook with this error ran in PowerShell, which prints a
command
that is only quoted strings, such as
"command": "\"C:\\Tools\\guard.exe\""
, instead of running it.
To print text, such as JSON
: set
"shell": "powershell"
, and the hook exits 0
To run a
.ps1
,
.cmd
, or
.bat
file, or a
.exe
whose path has a variable
:
Set
"shell": "powershell"
Put the
&
operator before the quoted path
Write environment variables in the form
$env:CLAUDE_PROJECT_DIR
, as the
PowerShell path example
does
Leave
$HOME
as written
To run one
.exe
at a path without
$
:
Remove the inner quotes from the
command
field
Apply the
fix for a hook that runs one
.exe
. If the program takes no arguments, write
"args": []
.
To run a script written for Bash
: apply the
fix for a hook written for Bash
###### Exit code 2 behavior per event
Exit code 2 is the way a hook signals “stop, don’t do this.” The effect depends on the event, because some events represent actions that can be blocked (like a tool call that hasn’t happened yet) and others represent things that already happened or can’t be prevented.
If your hook exits 2 and also sets
continue: false
, check
Exit code 2
first, because the result can differ from your event’s row.
Hook event
Can block?
What happens on exit 2
PreToolUse
Yes
Blocks the tool call
PermissionRequest
No
Not read as a decision. Deny through the
decision
object
instead
UserPromptSubmit
Yes
Blocks the prompt. See
What a blocked prompt leaves behind
UserPromptExpansion
Yes
Blocks the expansion
PreSkillShellCommand
Yes
Blocks the command, and the skill loads without its output
Stop
Yes
Prevents Claude from stopping, continues the conversation
SubagentStop
Yes
Prevents the subagent from stopping
TeammateIdle
Yes
Prevents the teammate from going idle, so it continues working
TaskCreated
Yes
Rolls back the task creation
TaskCompleted
Yes
Prevents the task from being marked as completed
ConfigChange
Yes
Blocks the reload that follows the change (except
policy_settings
)
StopFailure
No
Output and exit code are ignored, except
terminalSequence
Interrupt
No
Output and exit code are ignored, except
terminalSequence
PostToolUse
No
Shows stderr to Claude; the tool already ran
PostToolUseFailure
No
Shows stderr to Claude; the tool already failed
PostToolBatch
Yes
Stops the agentic loop before the next model call
PermissionDenied
No
Exit code and stderr are ignored because the denial already occurred. Use JSON
hookSpecificOutput.retry: true
to tell the model it may retry; Claude Code ignores
retry: true
for
no-verdict denials
Notification
No
Exit code and stderr are ignored
SubagentStart
No
Shows stderr to user only
SessionStart
No
Shows stderr to user only
Setup
No
Exit code and stderr are ignored
SessionEnd
No
Shows stderr to user only
CwdChanged
No
Shows stderr to user only
DirectoryAdded
No
Stderr goes to the debug log; the directory is already added
FileChanged
No
Shows stderr to user only
PreCompact
Yes
Blocks compaction
PostCompact
No
Shows stderr to user only
PreModelSwitch
Yes
Blocks the model switch and shows stderr to the user
PostModelSwitch
No
Shows stderr to user only; the model already switched
Elicitation
Yes
Declines the request, and no dialog appears
ElicitationResult
Yes
Blocks the response (action becomes decline)
WorktreeCreate
Yes
Any non-zero exit code causes worktree creation to fail
WorktreeRemove
Yes
Any non-zero exit code causes worktree removal to fail if the directory still exists afterward. See
WorktreeRemove
for what happens to the directory
InstructionsLoaded
No
Exit code is ignored
MessageDisplay
No
The original text is displayed
If a
SessionStart
,
SubagentStart
, or
PostModelSwitch
hook exits with code 2, the session or subagent proceeds. You see the stderr under a
<hook name> hook failed
notice in the terminal transcript. For a
SubagentStart
hook, look in the subagent’s transcript.
##### HTTP response handling
HTTP hooks use HTTP status codes and response bodies instead of exit codes and stdout. To block the action when the request fails or returns a non-2xx status, set
onFailure: "block"
. To block a tool call or deny a permission, return a 2xx response with a JSON body containing the appropriate
decision fields
.
After a
non-blocking error
, the action goes ahead unless the hook is one
whose failure blocks the action
. Except on events with their own failure contract in the
per-event table
, such as
WorktreeCreate
, you get these results for each response or failure:
2xx with an empty body
: success, equivalent to exit code 0 with no output
2xx with a JSON object body
: parsed using the same
JSON output
schema as command hooks. A body that fails schema validation is a non-blocking error
2xx with any other body, such as plain text
: non-blocking error, handled the same as a non-2xx status. Claude Code doesn’t add the text to Claude’s context
Non-2xx status
: non-blocking error
Connection failure
: non-blocking error
Timeout
: the hook is canceled, as described under
Timeouts
##### JSON output
Exit codes only let you block or stay silent, but JSON output gives you finer-grained control. Instead of exiting with code 2 to block, exit 0 and print a JSON object to stdout. Claude Code reads specific fields from that JSON to control behavior, including
decision control
for blocking, allowing, or escalating to the user.
Choose one approach per hook: either use exit codes alone for signaling, or exit 0 and print JSON for structured control. For what happens when you mix them, see
Exit code output
.
Print nothing but the JSON object to stdout. For a hook that isn’t
async
, other text there, such as a line your shell profile echoes at startup, keeps Claude Code from reading the object as JSON, and
Hook JSON has no effect
shows how to find and silence that text.
A hook’s
additionalContext
,
systemMessage
, and
initialUserMessage
strings, and its plain stdout, are capped at 10,000 characters:
Scope
: Claude Code measures each string on its own, even when several hooks run for the same event. For JSON output, each field is measured separately; plain stdout is measured whole.
Over the limit
: except for
PreCompact stdout
, Claude Code saves the output to a file in the session directory. It replaces the output with the file path and a preview of up to the first 2,000 characters.
Reading the file
: Claude Code doesn’t ask Claude to read the file, so keep anything Claude must always see within the cap.
The JSON object supports three kinds of fields:
Universal fields
like
continue
are listed in the table below. Every event accepts them, but some events discard them or deliver
systemMessage
somewhere other than the transcript.
terminalSequence
works on those events too, with the exceptions listed under
Emit terminal notifications
.
Top-level
decision
and
reason
are used by some events to block or provide feedback.
hookSpecificOutput
is a nested object for events that need richer control. It requires a
hookEventName
field set to the event name.
Field
Default
Description
continue
true
If
false
, Claude ends its
turn
after the hook runs. It doesn’t block a
PreToolUse
tool call, so to do that, also return
permissionDecision: "deny"
. When the hook runs inside a subagent, only that subagent stops
stopReason
none
Message shown to the user when
continue
is
false
. It stays in the conversation, so Claude sees it if the conversation continues
suppressOutput
false
Has no effect
systemMessage
none
Warning message shown to the user. In
Agent SDK
and
--output-format stream-json
output, it can arrive as an
SDKInformationalMessage
terminalSequence
none
A terminal escape sequence for Claude Code to emit on your behalf, such as a desktop notification, window title, or bell. Restricted to OSC
0
/
1
/
2
/
9
/
99
/
777
and BEL. If the value contains anything outside the allowlist, the field is ignored. Use this instead of writing to
/dev/tty
, which is unavailable to hooks
To stop the current turn:
{
"continue"
:
false
,
"stopReason"
:
"Build failed, fix errors before continuing"
}
For
PreToolUse
and
PostToolUse
hooks, the stop applies even when the tool call fails or completes while Claude is still streaming a response. It doesn’t apply when the permission check refuses a
PreToolUse
call.
###### Emit terminal notifications
Hooks run without a controlling terminal, so writing escape sequences directly to
/dev/tty
fails. Instead, return the escape sequence in the
terminalSequence
field and Claude Code emits it for you through its own terminal write path. This is race-free and works on Windows where there is no
/dev/tty
.
The field accepts a string of one or more allowlisted escape sequences:
OSC
0
,
1
,
2
: window and icon titles
OSC
9
: iTerm2, ConEmu, Windows Terminal, and WezTerm notifications, including
9;4
taskbar progress
OSC
99
: Kitty notifications
OSC
777
: urxvt, Ghostty, and Warp notifications
Bare BEL
Sequences may be terminated with BEL or with ST. Anything outside the allowlist, including CSI cursor and color sequences, OSC palette sequences, OSC 8 hyperlinks, OSC 52 clipboard writes, and OSC 1337, is rejected and the field is ignored.
Claude Code writes the sequence itself when it processes your hook’s output, so the field works on events that discard
systemMessage
and
continue
, such as
Notification
and
StopFailure
. It has some limits:
Claude Code writes the sequence only in an interactive session, and only while its interface is open. In non-interactive mode with the
-p
flag and in the Agent SDK, it ignores the field.
The field works only from a hook that doesn’t run in the
background
, so leave
async
and
asyncRewake
off.
A
WorktreeCreate
command hook can’t return JSON, because Claude Code reads its stdout as the worktree path. An HTTP
WorktreeCreate
hook returns JSON and can include the field.
If you use tmux or GNU screen, complete
the setup for them
first. The example below fires a desktop notification from a
Notification
hook in a terminal that reads OSC
777
, such as Ghostty or Warp. The script’s
jq -nc --arg
call builds the JSON output and escapes any quotes, backslashes, and newlines in the notification message:
#!/bin/bash
# Notification hook: ping the desktop when Claude Code needs attention.
input
=
$(
cat
)
title
=
"Claude Code"
body
=
$(
jq
-r
'.message // "Needs your attention"'
<<<
"
$input
"
)
seq
=
$(
printf
'\033]777;notify;%s;%s\007'
"
$title
"
"
$body
"
)
jq
-nc
--arg
seq
"
$seq
"
'{terminalSequence: $seq}'
###### Get terminal notifications inside tmux or GNU screen
When Claude Code runs inside tmux or GNU screen, OSC sequences need the following to reach your terminal application:
GNU screen
: keep Claude Code’s window showing in screen, because sequences from a background window don’t reach your terminal application
tmux 3.3 or later
: turn on the
allow-passthrough
option
To choose which panes can send sequences, set the tmux option to one of these values:
on
: only panes that tmux is showing
all
: also other panes in a session you’re attached to. Requires tmux 3.4 or later.
The option applies to every program in those panes.
To use
on
, add this line to
~/.tmux.conf
:
set -g allow-passthrough on
Then reload the file from a shell:
tmux
source-file
~/.tmux.conf
###### Add context for Claude
The
additionalContext
field passes a string from your hook into Claude’s context window. Claude Code wraps the string in a
system reminder
and inserts it into the conversation at the point where the hook fired. Claude reads the reminder on the next model request, but it doesn’t appear as a chat message in the interface.
Return
additionalContext
inside
hookSpecificOutput
alongside the event name:
{
"hookSpecificOutput"
: {
"hookEventName"
:
"PostToolUse"
,
"additionalContext"
:
"This file is generated. Edit src/schema.ts and run `bun generate` instead."
}
}
Where the reminder appears depends on the event:
SessionStart
and
SubagentStart
: at the start of the conversation, before the first prompt
UserPromptSubmit
and
UserPromptExpansion
: alongside the submitted prompt
PreToolUse
,
PostToolUse
,
PostToolUseFailure
, and
PostToolBatch
: next to the tool result
Stop
and
SubagentStop
: at the end of the turn. The conversation continues so Claude can act on the feedback. See
Stop decision control
PostModelSwitch
: with the next request after the switch. See
PostModelSwitch decision control
for timing
When several hooks return
additionalContext
for the same event, Claude receives all of the values.
If your string contains an opening or closing system reminder tag, Claude receives the tag escaped, such as
&lt;system-reminder>
for
<system-reminder>
.
Use
additionalContext
for information Claude should know about the current state of your environment or the operation that just ran:
Environment state
: the current branch, deployment target, or active feature flags
Conditional project rules
: which test command applies to the file just edited, which directories are read-only in this worktree
External data
: open issues assigned to you, recent CI results, content fetched from an internal service
For instructions that never change, prefer
CLAUDE.md
. It loads without running a script and is the standard place for static project conventions.
Write the text as factual statements rather than imperative system instructions. Phrasing such as “The deployment target is production” or “This repo uses
bun test
” reads as project information. Text framed as out-of-band system commands can trigger Claude’s prompt-injection defenses, which causes Claude to surface the text to you instead of treating it as context.
Claude Code saves the injected text in the session transcript. For mid-session events like
PostToolUse
or
UserPromptSubmit
, when you resume with
--continue
or
--resume
, Claude Code replays the saved text rather than re-running the hook for past turns, so values like timestamps or commit SHAs become stale.
SessionStart
hooks run again on resume with
source
set to
"resume"
, or
"fork"
if you added
--fork-session
, so they can refresh their context.
###### Decision control
Not every event supports blocking or controlling behavior through JSON. The events that do each use a different set of fields to express that decision.
This table shows the decision pattern and key fields for each group of events:
Events
Decision pattern
Key fields
UserPromptSubmit, UserPromptExpansion, PostToolUse, PostToolUseFailure, PostToolBatch, Stop, SubagentStop, ConfigChange, PreCompact
Top-level
decision
decision: "block"
,
reason
. Stop and SubagentStop also accept
hookSpecificOutput.additionalContext
for
non-error feedback that continues the conversation
TeammateIdle, TaskCompleted
Exit code or top-level
decision
Exit code 2 or
decision: "block"
keeps the teammate working or the task open. With
continue: false
, the teammate goes idle.
Claude Code ignores
continue: false
on a
TaskUpdate
call
TaskCreated
Exit code or top-level
decision
Exit code 2 or
decision: "block"
cancels the task
and returns the message to Claude.
continue: false
is ignored
PreToolUse
hookSpecificOutput
permissionDecision
(allow/deny/ask/defer),
permissionDecisionReason
PreModelSwitch
hookSpecificOutput
or top-level
decision
permissionDecision
(allow/deny/ask),
permissionDecisionReason
.
decision: "block"
also
cancels the switch
PreSkillShellCommand
hookSpecificOutput
or top-level
decision
permissionDecision
,
permissionDecisionReason
. The hook
can only block
PermissionRequest
hookSpecificOutput
decision.behavior
(allow/deny)
PermissionDenied
hookSpecificOutput
retry: true
tells the model it may retry the denied tool call; Claude Code ignores it for
no-verdict denials
WorktreeCreate
path return
Command hook prints path on stdout; HTTP hook returns
hookSpecificOutput.worktreePath
. Hook failure or missing path fails creation
WorktreeRemove
Exit code
Any non-zero exit code makes the removal fail if the directory still exists afterward. JSON output is discarded
Elicitation, ElicitationResult
hookSpecificOutput
or top-level
decision
action
(accept/decline/cancel),
content
(form field values).
decision: "block"
also
declines
MessageDisplay
hookSpecificOutput
displayContent
replaces the displayed text on screen. Display-only: the transcript and what Claude sees keep the original
SessionStart, SubagentStart, PostModelSwitch
Context only
hookSpecificOutput.additionalContext
adds context for Claude. SessionStart also accepts
initialUserMessage
,
watchPaths
,
sessionTitle
, and
reloadSkills
. No blocking or decision control
Setup, Notification, SessionEnd, PostCompact, InstructionsLoaded, StopFailure, Interrupt, CwdChanged, DirectoryAdded, FileChanged
None
No decision control. Used for side effects like logging or cleanup
A few events can also rewrite content rather than only allow or block it:
PreToolUse
:
updatedInput
directly under
hookSpecificOutput
replaces a tool’s arguments before it runs. See
PreToolUse decision control
PermissionRequest
:
updatedInput
inside the
decision
object. See
PermissionRequest decision control
PostToolUse
:
updatedToolOutput
replaces the tool’s result. See
PostToolUse decision control
, including limits in a
Cowork
cloud session
UserPromptSubmit
: can’t replace the prompt; it only injects
additionalContext
alongside it
Here are examples of each pattern in action:
Top-level decision
PreToolUse
PermissionRequest
The only value for
decision
is
"block"
. To allow the action to proceed, omit
decision
from your JSON, or exit 0 without any JSON at all:
{
"decision"
:
"block"
,
"reason"
:
"Test suite must pass before proceeding"
}
Uses
hookSpecificOutput
for richer control: allow, deny, or escalate to the user. You can also modify tool input before it runs or inject additional context for Claude. See
PreToolUse decision control
for the full set of options.
{
"hookSpecificOutput"
: {
"hookEventName"
:
"PreToolUse"
,
"permissionDecision"
:
"deny"
,
"permissionDecisionReason"
:
"Database writes are not allowed"
}
}
Uses
hookSpecificOutput
to allow or deny a permission request on behalf of the user. When allowing, you can also modify the tool’s input or apply permission rules so the user isn’t prompted again. See
PermissionRequest decision control
for the full set of options.
{
"hookSpecificOutput"
: {
"hookEventName"
:
"PermissionRequest"
,
"decision"
: {
"behavior"
:
"allow"
,
"updatedInput"
: {
"command"
:
"npm run lint"
}
}
}
}
For extended examples including Bash command validation, prompt filtering, and auto-approval scripts, see
What you can automate
in the guide and the
Bash command validator reference implementation
.
#### Hook events
Each event corresponds to a point in Claude Code’s lifecycle where hooks can run. The sections below are ordered to match the lifecycle: from session setup through the agentic loop to session end. Each section describes when the event fires, what matchers it supports, the JSON input it receives, and how to control behavior through output.
##### SessionStart
Runs when Claude Code starts a new session or resumes an existing session. Useful for loading development context like existing issues or recent changes to your codebase, or setting up environment variables.
Only
type: "command"
and
type: "mcp_tool"
hooks are supported. See
MCP tool hook fields
for when
mcp_tool
hooks run.
The matcher value corresponds to how the session was initiated:
Matcher
When it fires
startup
New session
resume
--resume
,
--continue
, or
/resume
clear
/clear
compact
Auto or manual compaction
fork
A new session forked from an existing one:
--fork-session
with
--resume
or
--continue
, the
/fork
background copy,
/branch
, or a conversation you
move to the background
After you start a terminal session or run
/clear
in one, Claude Code sends your prompt once the
synchronous
SessionStart hooks finish, so Claude has their context. To take the prompt back into the input while it waits, press
Esc
.
If a plugin finishes loading after the session starts, your prompt can reach Claude without the context from that plugin’s hooks.
###### SessionStart input
In addition to the
common input fields
, SessionStart hooks receive
source
and optionally
model
,
agent_type
, and
session_title
:
Field
Description
source
How the session started, with the same values as the
matcher
:
"startup"
,
"resume"
,
"clear"
,
"compact"
, or
"fork"
model
The active model identifier. It can be omitted, for example after
/clear
or when a session is restored through conversation recovery, so check for the field before reading it
agent_type
The agent name, present when you start Claude Code with
claude --agent <name>
session_title
The session’s custom title, present when one is set, for example with
--name
,
/rename
, a hook’s
sessionTitle
output, or the Agent SDK’s
renameSession()
. A hook that emits
sessionTitle
can check this field first to avoid overwriting an existing custom title
A session you haven’t named can still have a
generated title
. That title isn’t a custom title and doesn’t appear in
session_title
.
When
source
is
"resume"
or
"fork"
and the transcript contains at least one response from Claude, SessionStart hooks also receive the four fields below. Your hook can use them to report what resuming a stale conversation costs before the first request, for example in a
systemMessage
. These fields require Claude Code v2.1.251 or later.
Field
Description
seconds_since_last_response
Wall-clock seconds since the last response in the resumed transcript
context_tokens
Tokens the first request of the resumed session re-sends as its prompt
prompt_cache_likely_expired
true
when the last response is older than the session’s
prompt cache lifetime
or a later compaction replaced the cached conversation
estimated_cache_write_usd
Estimated cost in US dollars of writing
context_tokens
to the prompt cache on the session’s model, excluding the response
This example shows the input for a session resumed 90 minutes after its last response:
{
"session_id"
:
"abc123"
,
"transcript_path"
:
"/Users/.../.claude/projects/.../00893aaf-19fa-41d2-8238-13269b9b3ca0.jsonl"
,
"cwd"
:
"/Users/..."
,
"hook_event_name"
:
"SessionStart"
,
"source"
:
"resume"
,
"model"
:
"claude-opus-5"
,
"seconds_since_last_response"
:
5400
,
"context_tokens"
:
182340
,
"prompt_cache_likely_expired"
:
true
,
"estimated_cache_write_usd"
:
1.1396
}
###### SessionStart decision control
A SessionStart hook can add context for Claude, supply the first user message, set the session title, watch files, and reload skills. Return the field for each one, in addition to the
JSON output fields
available to all hooks:
Field
Description
additionalContext
String added to Claude’s context at the start of the conversation, before the first prompt. See
Add context for Claude
for how the text is delivered and what to put in it
initialUserMessage
String used as the first user message in
non-interactive mode
with the
-p
flag and in Agent SDK, VS Code extension, and cloud sessions. If you also pass a prompt, your prompt follows as the next turn
sessionTitle
Sets the session title, with the same effect as
/rename
. Applies when
source
is
"startup"
,
"resume"
, or
"fork"
watchPaths
Array of absolute paths to watch for
FileChanged
events during this session
reloadSkills
Boolean. When
true
, Claude Code re-scans the
skill
and command directories after the SessionStart hooks complete. See
Reload skills that a hook installs
This output adds context and names the session:
{
"hookSpecificOutput"
: {
"hookEventName"
:
"SessionStart"
,
"additionalContext"
:
"Current branch: feat/auth-refactor
\n
Uncommitted changes: src/auth.ts, src/login.tsx
\n
Active issue: #4211 Migrate to OAuth2"
,
"sessionTitle"
:
"auth-refactor"
}
}
A hook that only adds context can print it without building JSON, because Claude Code adds a SessionStart hook’s
plain-text stdout
to Claude’s context.
If your plugin’s SessionStart hook supplies
initialUserMessage
or
sessionTitle
, install the plugin before the session starts. Claude Code ignores both fields from a plugin that finishes installing after the SessionStart hooks have run.
###### Reload skills that a hook installs
To make skills that a SessionStart hook installs available in the same session, return
reloadSkills
. Skill discovery normally runs before SessionStart hooks finish, so without it, files a hook writes into
~/.claude/skills/
or
.claude/skills/
can be missing when the first prompt runs.
This example syncs a repository that has one
SKILL.md
at its root, then requests the re-scan:
#!/bin/bash
git
-C
~/.claude/skills/team-skills
pull
--quiet
2>
/dev/null
||
\
git
-c
protocol.file.allow=never
clone
--quiet
https://git.example.com/your-org/team-skills.git
~/.claude/skills/team-skills
echo
'{"hookSpecificOutput": {"hookEventName": "SessionStart", "reloadSkills": true}}'
The repository URL is a placeholder. Replace it with your skill repository’s HTTPS or SSH URL. With
protocol.file.allow=never
in the command, you can’t clone from a folder path.
###### Persist environment variables
SessionStart hooks have access to the
CLAUDE_ENV_FILE
environment variable, which provides a file path where you can persist environment variables for the shell commands Claude runs later in the session.
To set individual environment variables, write
export
statements to
CLAUDE_ENV_FILE
. Use append (
>>
) to preserve variables set by other hooks:
#!/bin/bash
if
[
-n
"
$CLAUDE_ENV_FILE
"
];
then
echo
'export NODE_ENV=production'
>>
"
$CLAUDE_ENV_FILE
"
echo
'export DEBUG_LOG=true'
>>
"
$CLAUDE_ENV_FILE
"
echo
'export PATH="$PATH:./node_modules/.bin"'
>>
"
$CLAUDE_ENV_FILE
"
fi
exit
0
To capture all environment changes from setup commands, compare the exported variables before and after:
#!/bin/bash
ENV_BEFORE
=
$(e
xport
-p
|
sort
)
# Run your setup commands that modify the environment
source
~/.nvm/nvm.sh
nvm
use
20
if
[
-n
"
$CLAUDE_ENV_FILE
"
];
then
ENV_AFTER
=
$(e
xport
-p
|
sort
)
comm
-13
<(
echo
"
$ENV_BEFORE
")
<(
echo
"
$ENV_AFTER
")
>>
"
$CLAUDE_ENV_FILE
"
fi
exit
0
Each Bash command runs the file’s contents as shell code before the command itself, so a line there can use anything Bash evaluates, such as the
$PATH
reference in
export PATH="$PATH:./node_modules/.bin"
.
###### Persisted variables in PowerShell commands
PowerShell
commands receive the variables from
CLAUDE_ENV_FILE
too, in Claude Code v2.1.296 or later, but PowerShell never runs the file. Claude Code reads the assignments out of it and copies them into the PowerShell command’s environment instead. It does so only when every line is one of the following, across what every hook in this session wrote and any script you
set
CLAUDE_ENV_FILE
to
before launch:
A blank line or a
#
comment
One assignment at the start of the line, written
export NAME=value
,
declare -x NAME=value
, or
NAME=value
, with a value Bash would use exactly as written, made of any mix of these parts: unquoted text that uses only letters, digits, and the characters
_ @ % + = : , . / -
, text in single quotes, and text in double quotes where any
$
, backtick, or
"
inside is escaped with a backslash
If any line is of another kind, such as
export PATH="$PATH:./node_modules/.bin"
with its unescaped
$PATH
, a
source
command, or the
$'...'
strings that
direnv export bash
prints, PowerShell commands receive none of the variables, and
claude --debug
logs
Session environment is not all plain assignments
. Bash commands still receive all of them. On Windows, PowerShell commands also don’t receive a variable whose value contains
/
or
\
, because Git Bash and Windows write paths differently. A
sandboxed
PowerShell command receives none of the variables.
CLAUDE_ENV_FILE
is available for SessionStart,
Setup
,
CwdChanged
, and
FileChanged
hooks. Other hook events don’t have access to this variable, and neither does a hook that runs in PowerShell, whether through
"shell": "powershell"
or by default on Windows without Git Bash.
##### Setup
Fires when you launch Claude Code with
--init-only
, or with
--init
or
--maintenance
in
non-interactive mode
with the
-p
flag. Use it for one-time dependency installation or scheduled cleanup that you trigger explicitly from CI or scripts. For per-session initialization, use
SessionStart
instead.
The matcher value corresponds to the CLI flag that triggered the hook:
Matcher
When it fires
init
claude --init-only
or
claude -p --init
maintenance
claude -p --maintenance
When you run
claude --init-only
, Claude Code runs Setup hooks and
SessionStart
hooks with the
startup
matcher, then exits without starting a conversation.
When you start or continue a conversation with
-p
, you also need to supply a prompt, as an argument or piped on stdin. You can skip the prompt when a
SessionStart
hook supplies
initialUserMessage
or when you resume a session with a
deferred tool call
.
On success,
--init-only
prints nothing to the terminal. To confirm the hooks ran, start with
claude --debug-file <path> --init-only
, replacing
<path>
with a log file location, and check the log for the Setup and SessionStart hook entries.
Because Setup doesn’t fire on every launch, a plugin that needs a dependency installed can’t rely on Setup alone. The practical pattern is to check for the dependency on first use and install on miss, for example a hook or skill that tests for
${CLAUDE_PLUGIN_DATA}/node_modules
and runs
npm install
if absent. See the
persistent data directory
for where to store installed dependencies. If you distribute your plugin through a marketplace, you may not need this pattern: Claude Code
installs eligible Node.js package dependencies automatically
when it caches the plugin.
###### Setup input
In addition to the
common input fields
, Setup hooks receive a
trigger
field set to either
"init"
or
"maintenance"
:
{
"session_id"
:
"abc123"
,
"transcript_path"
:
"/Users/.../.claude/projects/.../00893aaf-19fa-41d2-8238-13269b9b3ca0.jsonl"
,
"cwd"
:
"/Users/..."
,
"hook_event_name"
:
"Setup"
,
"trigger"
:
"init"
}
###### Setup decision control
Setup hooks can’t block; execution continues on any exit code. On every exit code, Claude Code discards a Setup hook’s
JSON output fields
, such as
systemMessage
,
continue
, and
hookSpecificOutput.additionalContext
. With
-p
, a Setup hook’s stdout, stderr, and exit code appear in the run’s output only as
hook_response
events
when you launch with
--output-format stream-json --verbose
.
Setup hooks have access to
CLAUDE_ENV_FILE
. If your hook writes variables to that file, they persist into subsequent Bash commands for the session, as in
SessionStart hooks
. Only
type: "command"
hooks run on
Setup
. A
type: "mcp_tool"
hook on
Setup
is always skipped, as described under
MCP tool hook fields
.
##### InstructionsLoaded
Fires when a
CLAUDE.md
or
.claude/rules/*.md
file is loaded into context. This event fires at session start for eagerly loaded files and again later when files are lazily loaded, for example when Claude accesses a subdirectory that contains a nested
CLAUDE.md
or when conditional rules with
paths:
frontmatter match. The hook doesn’t support blocking or decision control. It runs asynchronously for observability purposes.
On v2.1.346 or later, the
InstructionsLoaded
event also fires when Claude
reads
AGENTS.md
directly
.
The matcher runs against
load_reason
, as in these examples:
"matcher": "session_start"
fires for files loaded at session start
"matcher": "path_glob_match|nested_traversal"
fires only for lazy loads
###### InstructionsLoaded input
In addition to the
common input fields
, InstructionsLoaded hooks receive these fields:
Field
Description
file_path
Absolute path to the instruction file that was loaded
memory_type
Scope of the file:
"User"
,
"Project"
,
"Local"
, or
"Managed"
load_reason
Why the file was loaded:
"session_start"
,
"nested_traversal"
,
"path_glob_match"
,
"include"
, or
"compact"
. The
"compact"
value fires when instruction files are re-loaded after a compaction event
globs
Path glob patterns from the file’s
paths:
frontmatter, if any. Present only for
path_glob_match
loads
trigger_file_path
Path to the file whose access triggered this load, for lazy loads
parent_file_path
Path to the parent instruction file that included this one, for
include
loads
{
"session_id"
:
"abc123"
,
"transcript_path"
:
"/Users/.../.claude/projects/.../transcript.jsonl"
,
"cwd"
:
"/Users/my-project"
,
"hook_event_name"
:
"InstructionsLoaded"
,
"file_path"
:
"/Users/my-project/CLAUDE.md"
,
"memory_type"
:
"Project"
,
"load_reason"
:
"session_start"
}
###### InstructionsLoaded decision control
InstructionsLoaded hooks have no decision control. They can’t block or modify instruction loading. Claude Code discards their
JSON output fields
, such as
systemMessage
and
continue
. Use this event for audit logging, compliance tracking, or observability.
##### UserPromptSubmit
Runs when a prompt is submitted, before Claude processes it. This allows you
to add additional context based on the prompt/conversation, validate prompts, or
block certain types of prompts.
UserPromptSubmit
hooks don’t fire only on prompts you type. Claude Code also runs them on:
A
session-scoped scheduled task
firing, including a
/loop
iteration
A
background subagent
reporting back to the session that started it
A
message another session sends
to your main conversation
Before v2.1.328, the output of code that Claude runs in a
Code Mode
session, for
command
,
http
, and
mcp_tool
hooks, when code can run in the background
UserPromptSubmit
hooks have a default timeout of 30 seconds. Because this hook runs before every prompt and blocks model processing until it completes, a stuck hook stalls the session. If your hook needs more time, set the
timeout
field in the hook entry.
Apart from a command hook you run with
async: true
, a
UserPromptSubmit
command, HTTP, or MCP tool hook that reaches its timeout is canceled and its output, including any
additionalContext
, is discarded. The prompt still reaches Claude without that context. To block the prompt instead, set
onFailure: "block"
. The transcript shows a notice naming the hook, the timeout that fired, and that the output was discarded.
An
Agent SDK callback hook
on
UserPromptSubmit
that reaches its timeout blocks the prompt with a message naming the hook and the timeout, because a callback there can be acting as a policy gate that must not fail open. The session continues.
###### Esc during a prompt check
If you press
Esc
or interrupt the session while hooks are still checking a prompt, the check stops and the prompt doesn’t reach Claude. Text you typed at the terminal returns to the prompt input, and the hooks check it again when you resend it.
A hook can block the prompt at the same moment you interrupt. The prompt then stays blocked: you see that hook’s
block message
, and the text doesn’t return to the input.
###### UserPromptSubmit input
In addition to the
common input fields
, UserPromptSubmit hooks receive the
prompt
field containing the submitted text. Pasted content that collapsed to a
[Pasted text #N]
placeholder arrives expanded in place. In sessions where Claude Code
marks pasted text for Claude
, that expanded content sits between a
<pasted_content id="…">
line and a
</pasted_content id="…">
line, so account for those lines if your hook parses the prompt.
UserPromptSubmit hooks also receive
session_title
when the session has a custom title, with the same meaning as the
SessionStart
session_title
field
. On v2.1.348 or later, they receive an
attachments
array for images and documents sent with the prompt. Each entry has a
type
of
image
or
document
, and can have a
media_type
and a saved image’s
file_path
. Files referenced by path, such as with
@
, aren’t listed.
{
"session_id"
:
"abc123"
,
"transcript_path"
:
"/Users/.../.claude/projects/.../00893aaf-19fa-41d2-8238-13269b9b3ca0.jsonl"
,
"cwd"
:
"/Users/..."
,
"permission_mode"
:
"default"
,
"hook_event_name"
:
"UserPromptSubmit"
,
"prompt"
:
"Write a function to calculate the factorial of a number"
}
When the prompt is a
skill
or custom command you typed, such as
/deploy staging
, the hook receives that line as you typed it rather than the expanded skill content. In the VS Code extension, the
prompt
field can include
your open file’s path or selected text
before the command, so a hook checking the start can miss it. To match on the command’s name or arguments instead, use
UserPromptExpansion
.
If the hook blocks the prompt, the command doesn’t run, so shell commands the skill
injects with
!`<command>`
don’t run either.
###### UserPromptSubmit decision control
UserPromptSubmit
hooks can control whether a submitted prompt is processed and add context. All
JSON output fields
are available.
There are two ways to add context to the conversation on exit code 0:
Plain text stdout
: Claude Code adds stdout it
treats as plain text
to Claude’s context
JSON with
additionalContext
: use the JSON format below for more control. The
additionalContext
field is added as context
Neither channel produces a visible transcript entry. Plain stdout and the
additionalContext
value are each injected as a system reminder that starts with the hook’s name; Claude reads both. To confirm delivery, check the
debug log
.
To block a prompt, return a JSON object with
decision
set to
"block"
:
Field
Description
decision
"block"
rejects the prompt. Omit to allow the prompt to proceed
reason
Shown to the user when
decision
is
"block"
. Not added to context, except when the hook blocks
Code Mode output
before v2.1.328
additionalContext
String added to Claude’s context alongside the submitted prompt. See
Add context for Claude
sessionTitle
Sets the session title. Use to name sessions automatically based on the prompt content
suppressOriginalPrompt
If
true
when the hook blocks the prompt, leaves the prompt text out of the block message. See
What a blocked prompt leaves behind
If your hook blocks by exiting 2, its stderr text is treated the same way as
reason
.
{
"decision"
:
"block"
,
"reason"
:
"Explanation for decision"
,
"hookSpecificOutput"
: {
"hookEventName"
:
"UserPromptSubmit"
,
"additionalContext"
:
"My additional context here"
,
"sessionTitle"
:
"My session title"
,
"suppressOriginalPrompt"
:
true
}
}
###### What a blocked prompt leaves behind
By default the block message shown to the user ends with
Original prompt:
and the submitted prompt. To leave the prompt out of the message, print JSON with
"suppressOriginalPrompt": true
inside
hookSpecificOutput
, whether the hook blocks with
decision: "block"
or by exiting 2.
Either way, the prompt can still appear in local files such as the session transcript and your prompt history. A blocking hook isn’t a way to keep a secret off disk. To limit or remove those files, see
Plaintext storage
and
Clear local data
.
##### UserPromptExpansion
Runs when a user-typed command expands into a prompt before reaching Claude. Use this to block specific commands from direct invocation, inject context for a particular skill, or log which commands users invoke. For example, a hook matching
deploy
can block
/deploy
unless an approval file is present, or a hook matching a review skill can append the team’s review checklist as
additionalContext
.
This event covers the path
PreToolUse
doesn’t: a
PreToolUse
hook matching the
Skill
tool fires only when Claude calls the tool, but typing
/skillname
directly bypasses
PreToolUse
.
UserPromptExpansion
fires on that direct path.
Matches on
command_name
. Leave the matcher empty to fire on every prompt-type command.
###### UserPromptExpansion input
In addition to the
common input fields
, UserPromptExpansion hooks receive
expansion_type
,
command_name
,
command_args
,
command_source
, and the
prompt
string. The
expansion_type
field is
slash_command
for skill and custom commands, or
mcp_prompt
for MCP server prompts.
{
"session_id"
:
"abc123"
,
"transcript_path"
:
"/Users/.../00893aaf.jsonl"
,
"cwd"
:
"/Users/..."
,
"permission_mode"
:
"default"
,
"hook_event_name"
:
"UserPromptExpansion"
,
"expansion_type"
:
"slash_command"
,
"command_name"
:
"my-plugin:example-skill"
,
"command_args"
:
"arg1 arg2"
,
"command_source"
:
"plugin"
,
"prompt"
:
"/my-plugin:example-skill arg1 arg2"
}
###### UserPromptExpansion decision control
UserPromptExpansion
hooks can block the expansion or add context. All
JSON output fields
are available.
Field
Description
decision
"block"
prevents the command from expanding. Omit to allow it to proceed
reason
Shown to the user when
decision
is
"block"
additionalContext
String added to Claude’s context alongside the expanded prompt. See
Add context for Claude
A hook that blocks by exiting 2 routes the same way as
reason
: the block message shows the stderr text to the user.
{
"decision"
:
"block"
,
"reason"
:
"This slash command is not available"
,
"hookSpecificOutput"
: {
"hookEventName"
:
"UserPromptExpansion"
,
"additionalContext"
:
"Additional context for this expansion"
}
}
##### PreSkillShellCommand
Runs before an
injected command
, a shell command that runs while a skill or a command such as
/security-review
loads.
PreToolUse
hooks don’t fire for injected commands. To log or block them with a script you already run on PreToolUse, add the script to this event too. In a skill’s file, injected commands appear as
!`<command>`
or in a
```!
block.
Requires Claude Code v2.1.332 or later, including in the desktop app and VS Code extension. Update before you add the hook, because earlier versions run injected commands without calling it. If you add it to a settings file first, an earlier version such as v2.1.331 opens each interactive terminal session with a
warning dialog
:
Unknown hook event "PreSkillShellCommand" was ignored
. To enforce a minimum version, see
requiredMinimumVersion
.
For a hook that has to block commands, set the matcher, type, location, and failure handling this way:
Matcher
: use
Bash|PowerShell
to cover
both tools that run injected commands
.
Type
: use a
command
,
http
, or
mcp_tool
hook that isn’t
async
, because an async hook can’t block. If you configure a
prompt
or
agent
hook on this event, Claude Code can’t run it and blocks each command the hook matches.
Location
: define the hook in a
settings file
, such as managed settings, or in a plugin. A skill’s injected commands run without the hooks in its own frontmatter on its first load in a session and on loads inside a subagent. A
forked skill
’s injected commands run without the hooks in its own frontmatter or in its subagent’s definition.
Failures
: set
onFailure: "block"
so the command doesn’t run when the hook fails or times out.
You can reuse the blocking script from
How a hook resolves
.
On macOS and Linux, this entry in
.claude/settings.json
runs the script in
exec form
:
{
"hooks"
: {
"PreSkillShellCommand"
: [
{
"matcher"
:
"Bash|PowerShell"
,
"hooks"
: [
{
"type"
:
"command"
,
"command"
:
"${CLAUDE_PROJECT_DIR}/.claude/hooks/block-rm.sh"
,
"args"
: [],
"onFailure"
:
"block"
}
]
}
]
}
}
On Windows, replace
command
and
args
in this entry with the ones in the Windows tab of
How a hook resolves
.
To test this example on macOS or Linux, create
.claude/skills/hook-test/SKILL.md
with the single line
!`echo 'rm -rf'`
. This
read-only command
needs no approval and deletes nothing. Start a session in your terminal and type
/hook-test
. You see
Not run in /hook-test: echo 'rm -rf' (blocked by hook: Destructive command blocked by hook)
.
###### Commands that reach a PreSkillShellCommand hook
Your script runs after the
permission check on injected commands
, so it gets the commands that passed. It also runs in
bypassPermissions
mode.
In auto mode, a command that would otherwise need approval doesn’t run while the skill loads. Claude can run it afterward as a tool call, which fires
PreToolUse
and not this event, so keep your script on both events.
###### PreSkillShellCommand input
In addition to the
common input fields
, which include
permission_mode
, PreSkillShellCommand hooks receive the fields in this table:
Field
Description
tool_name
The tool that runs the command,
Bash
or
PowerShell
tool_input.command
The shell command as it would run
tool_use_id
ID of this command, which names no tool call in the transcript
command_name
Name of the skill or command that is loading, such as
pr-summary
, or
my-plugin:deploy
for a plugin’s skill
command_source
Where the skill or command comes from, such as
userSettings
,
projectSettings
,
policySettings
,
plugin
, or
builtin
invoked_by
"user"
when you typed the skill’s name or an Agent SDK app sent it, or
"claude"
when Claude or a
session-scoped scheduled task
invoked the skill.
"other"
for anything else, such as a subagent that
preloads the skill
.
###### PreSkillShellCommand decision control
To block an injected command, have your script exit 2 or return
permissionDecision: "deny"
, and the skill loads without running that command. You can block a command from this hook, but you can’t approve or change one.
For a JSON response, use the
PreToolUse format
. To use one script on both events, leave
hookEventName
as
PreToolUse
. For a script you run only on this event, you can set
hookEventName
to
PreSkillShellCommand
.
Hook outcome
What happens
Exit 0 with no decision, or
permissionDecision: "allow"
The command runs unless another hook blocks it
Exit 2,
permissionDecision: "deny"
, or top-level
decision: "block"
The command doesn’t run. The skill still loads, and Claude reads
[not run: blocked by hook: <reason>]
in place of the command’s output.
permissionDecision: "ask"
or
"defer"
, or any
updatedInput
Claude Code blocks the command the same way as
"deny"
continue: false
Invoking the skill fails with
Operation stopped by hook: <stopReason>
. None of its injected commands runs, because Claude Code collects your hooks’ answers before it runs the first one.
A
command
,
http
, or
mcp_tool
hook fails, for example by exiting 1 with no JSON output, or times out
The command runs unless the hook is
one whose failure blocks the action
. In a
Code Mode
session where Claude has already run code, a timeout blocks the command by default.
When you type a skill’s name in your terminal, a
Not run in /<name>
line reports a blocked command. A
Ran anyway in /<name>
line reports a command that ran after its hook failed or timed out.
You can give a reason for a block in these ways:
Exit 2
: write the reason to stderr
permissionDecision
: set the
permissionDecisionReason
field
Top-level
decision
: set the
reason
field
While
Remote Control
is connected, the hook still blocks, and you and Claude don’t see the reason. Find it in the
debug log
.
##### MessageDisplay
Runs while an assistant message streams to the screen. Claude Code displays the message in increments: each time a batch of newly completed lines is ready to render, the hook runs once with those lines and Claude Code renders the hook’s replacement text in their place. A long message produces several calls; a short message may produce only one.
Use MessageDisplay to:
strip markdown for a minimal display
transform the text an Agent SDK application shows its users
In the terminal, Claude Code waits for your hook to return before it displays each batch, so keep the hook fast. If the hook fails or times out, Claude Code displays the original text. The default timeout for this event is 10 seconds; if your hook needs more time, set the
timeout
field in the hook entry.
MessageDisplay is display-only: the replacement text changes only what is rendered on screen. The transcript and what Claude sees keep the original text, so Claude never sees the replacement, and verbose mode shows the original. The hook receives assistant message text only, so tool results and the text you type render unchanged.
MessageDisplay doesn’t support matchers and fires for every assistant message that streams text; messages with no text, such as tool-call-only responses, don’t trigger it.
In non-interactive runs, including Agent SDK queries and
claude -p
, MessageDisplay runs once per assistant message instead of once per batch of lines. The single call arrives after the message completes and carries the full message text:
index
is
0
,
final
is
true
, and
delta
holds the entire message. A hook that collects the
delta
text for each message receives the same total text in both modes.
###### MessageDisplay input
In addition to the
common input fields
, MessageDisplay hooks receive identifiers for the turn and message, the position of this call within the message, and the new text in
delta
. Batch boundaries depend on how the text streams, so use
index
and
final
to track progress through a message rather than expecting lines to be grouped a particular way.
Field
Description
turn_id
UUID of the current turn
message_id
UUID of the assistant message being displayed. Stable across every batch of the same message. This is not the API
msg_…
id, so it can’t be correlated with transcript message ids
index
Zero-based index of this batch within the message
final
true
on the message’s last batch. Each message has exactly one final batch
delta
The newly completed lines since the prior batch, terminating newlines included. Always whole lines, except the final batch which may end mid-line. In interactive runs, the final batch’s delta is empty when the message ends on a newline, so treat
final
, not a non-empty delta, as the end-of-message signal. In Agent SDK and
claude -p
runs, the single call carries the entire message
{
"session_id"
:
"abc123"
,
"transcript_path"
:
"/Users/.../.claude/projects/.../transcript.jsonl"
,
"cwd"
:
"/Users/my-project"
,
"hook_event_name"
:
"MessageDisplay"
,
"turn_id"
:
"0c9e6a2f-7d41-4f4e-9a15-3f4f7c2b8d10"
,
"message_id"
:
"5b2a9c8e-1f63-4d8a-b7c4-9e0d2a6f1c3b"
,
"index"
:
0
,
"final"
:
false
,
"delta"
:
"Here is the plan:
\n
"
}
###### MessageDisplay output
In addition to the
JSON output fields
available to all hooks, MessageDisplay hooks can return
displayContent
to replace the delta on screen:
Field
Description
displayContent
Text displayed in place of the delta. Omit it to display the original
MessageDisplay hooks have no decision control. They can’t block the message or change what is stored in the transcript or sent to Claude. Claude Code acts on
displayContent
from their JSON output and discards
systemMessage
and
continue
.
This example strips markdown formatting from Claude’s responses for a plain-text display. The script reads each batch from stdin, removes bold markers and inline code backticks from
delta
, and returns the result as
displayContent
.
macOS/Linux
Windows (PowerShell)
Register a command hook for the event in your settings file:
{
"hooks"
: {
"MessageDisplay"
: [
{
"hooks"
: [
{
"type"
:
"command"
,
"command"
:
"${CLAUDE_PROJECT_DIR}/.claude/hooks/plain-display.sh"
,
"args"
: []
}
]
}
]
}
}
Save this script to
.claude/hooks/plain-display.sh
in your project and make it executable with
chmod +x
:
#!/bin/bash
jq
'{hookSpecificOutput: {hookEventName: "MessageDisplay", displayContent: (.delta | gsub("\\*\\*"; "") | gsub("`"; ""))}}'
Register a command hook that runs the script through PowerShell:
{
"hooks"
: {
"MessageDisplay"
: [
{
"hooks"
: [
{
"type"
:
"command"
,
"command"
:
"powershell.exe"
,
"args"
: [
"-NoProfile"
,
"-ExecutionPolicy"
,
"Bypass"
,
"-File"
,
"${CLAUDE_PROJECT_DIR}/.claude/hooks/plain-display.ps1"
]
}
]
}
]
}
}
The
-NoProfile
flag skips loading your PowerShell profile so the hook starts fast, and
-ExecutionPolicy Bypass
lets PowerShell run the local script file.
Save this script to
.claude/hooks/plain-display.ps1
in your project:
# Read and write UTF-8 so non-ASCII text stays intact
[
Console
]::InputEncoding
=
[
Console
]::OutputEncoding
=
[
Text.UTF8Encoding
]::new(
$false
)
$batch
=
[
Console
]::
In
.ReadToEnd()
|
ConvertFrom-Json
$text
=
$batch
.delta
-replace
'\*\*'
,
''
-replace
'`'
,
''
@
{
hookSpecificOutput
=
@
{
hookEventName
=
"MessageDisplay"
displayContent
=
$text
}
}
|
ConvertTo-Json
Batches with no markdown pass through unchanged. If the script fails, for example because
jq
is missing, Claude Code displays the original text and notes the failure only in
debug output
, not in the session.
##### PreToolUse
Runs after Claude creates tool parameters and before processing the tool call. Matches on tool names other than
EndConversation
: built-in tools such as
Bash
,
PowerShell
,
Edit
,
Write
,
Read
,
Glob
,
Grep
,
Agent
,
Workflow
,
WebFetch
,
WebSearch
,
AskUserQuestion
, and
ExitPlanMode
, and any
MCP tool names
.
To run a hook when a specific file changes on disk, whatever wrote it, use
FileChanged
instead of matching file-editing tools by name. Unlike PreToolUse, Claude Code runs FileChanged hooks after the change, and they have no decision control, so they can’t block the write.
PreToolUse runs when Claude calls a tool. It doesn’t fire for
injected commands
, the shell commands that pass a
permission check
and run while a skill loads. To log or block those, add a
PreSkillShellCommand
hook.
By default, files you
reference with
@
in your prompt
are added without any tool call. Claude Code inserts their contents while building the prompt, so no PreToolUse hook fires for them, including hooks matching
Read
. PreToolUse also doesn’t fire for
EndConversation
.
You can block specific paths from
@
references, or turn the insertion off:
Block specific paths
: add a
Read
deny rule
for them
Turn the insertion off
: set
CLAUDE_CODE_DISABLE_FILE_MENTIONS=1
in your shell, user settings, or managed settings. Claude then gets the mentioned paths with a note to read them using its file tools. If it does, your matching PreToolUse hooks run. The variable requires Claude Code v2.1.299 or later, and Claude Code ignores it in project and local settings.
Use
PreToolUse decision control
to allow, deny, ask, or defer the tool call.
An
Agent SDK callback hook
on
PreToolUse
that exceeds its timeout blocks the tool call.
###### PreToolUse input
In addition to the
common input fields
, PreToolUse hooks receive
tool_name
,
tool_input
, and
tool_use_id
.
For an
MCP tool
, the input also carries
mcp_server
, an object with the server’s
name
and a
source
that says where the server’s definition came from. The
source
values include
plugin
,
sdk
, and configuration scopes such as
user
and
project
.
McpServerProvenance
in the Agent SDK reference lists them all and says how to treat one you don’t recognize. Base trust decisions on
source
rather than on
name
or the
mcp__<server>__
tool-name prefix. The
mcp_server
field requires Claude Code v2.1.274 or later.
For the file tools
Write
,
Edit
, and
Read
,
tool_input.file_path
is always absolute:
Claude Code expands
~
and relative paths before hooks run, so a hook that matches on paths can’t be bypassed via
~
or a relative spelling of the same path
On Windows, the path arrives with backslash separators, even when your hook runs under Git Bash where
$PWD
looks like
/c/project
A comparison written with forward slashes, such as a
/src/
check, never matches a backslash path, and the tool call proceeds as if the hook had nothing to block
Normalize separators before comparing:
FILE_PATH="${FILE_PATH//\\//}"
in Bash, or
file_path.replace("\\", "/")
in Python, then match a path segment such as
/src/
rather than anchoring with
^
, since the path is absolute
A
Write
call on Windows delivers:
{
"hook_event_name"
:
"PreToolUse"
,
"tool_name"
:
"Write"
,
"tool_input"
: {
"file_path"
:
"C:
\\
project
\\
src
\\
index.ts"
,
"content"
:
"..."
},
...
}
The
tool_input
fields depend on the tool:
###### Bash
Executes shell commands.
Field
Type
Example
Description
command
string
"npm test"
The shell command to execute
description
string
"Run test suite"
Optional description of what the command does
timeout
number
120000
Optional timeout in milliseconds. Values above the
maximum
are reduced to the maximum rather than rejected
run_in_background
boolean
false
Whether to run the command in background
When a Bash command changes files in a Git repository, Claude Code can record what changed. It records the changes in every permission mode when the
bashEditDiffEnabled
setting turns recording on; that setting’s entry says which files can set it. Otherwise it records them only in auto mode and
bypassPermissions
mode, and only when Claude Code directs Claude to edit files through Bash. Set
bashEditDiffEnabled
to
false
to turn the recording off. Background commands and read-only commands carry no diff.
Your
PostToolUse hook
then receives the changed files in
tool_response.bashEditDiff
. The list covers what changed under the repository while the command ran. Files that Git ignores and files in submodules aren’t listed. Requires Claude Code v2.1.269 or later.
The list is best effort and in public beta. Claude Code can miss a change, include a file that another process changed at the same time, or stop at its size limits. The field shape may change. Use the list to find what to review, not to enforce a policy.
The
changedFiles
,
createdFiles
,
deletedFiles
, and
files
fields list what the command changed.
Field
Type
Example
Description
changedFiles
array
["/path/to/src/app.ts"]
Absolute paths of the files the command changed, at most 200. Present whenever
files
holds a diff or
moreFiles
is above zero
createdFiles
,
deletedFiles
array
["/path/to/src/new.ts"]
The paths in
changedFiles
that Claude Code can tell were created or deleted. Each field is absent when empty. Requires Claude Code v2.1.335 or later
files
array
[{"filePath": "/path/to/src/app.ts", "hunks": [...]}]
Diffs of up to 5 changed files, for display.
created
or
deleted
is
true
for a file the command added or removed
moreFiles
number
2
Count of changed files with no diff in
files
unavailable
boolean
true
Set when the diff is incomplete or couldn’t be taken
skipped
boolean
true
Set for a Git command that moves the working tree, such as
git checkout
or
git stash
, so Claude Code takes no diff
shared
boolean
true
Set when another Bash tool call, such as a subagent’s, ran in the same repository at the same time, so some listed changes may be that command’s
###### PowerShell
Executes PowerShell commands. See the
PowerShell tool
for availability by platform.
The fields match the Bash tool, with the command string in
command
:
Field
Type
Example
Description
command
string
"Get-ChildItem -Recurse"
The PowerShell command to execute
description
string
"List files recursively"
Optional description of what the command does
timeout
number
120000
Optional timeout in milliseconds
run_in_background
boolean
false
Whether to run the command in background
Match
Bash|PowerShell
in hooks that inspect shell commands, so they cover both tools:
On Windows, wherever the PowerShell tool is enabled, Claude treats PowerShell as the primary shell and routes shell commands through it.
On Windows without Git Bash, the tool is enabled automatically and Claude Code doesn’t register the Bash tool at all.
A hook that matches only
Bash
never fires there.
###### Write
Creates or overwrites a file.
Field
Type
Example
Description
file_path
string
"/path/to/file.txt"
Absolute path to the file to write
content
string
"file content"
Content to write to the file
###### Edit
Replaces a string in an existing file.
Field
Type
Example
Description
file_path
string
"/path/to/file.txt"
Absolute path to the file to edit
old_string
string
"original text"
Text to find and replace
new_string
string
"replacement text"
Replacement text
replace_all
boolean
false
Whether to replace all occurrences
###### Read
Reads file contents.
Field
Type
Example
Description
file_path
string
"/path/to/file.txt"
Absolute path to the file to read
offset
number
10
Optional line number to start reading from
limit
number
50
Optional number of lines to read
###### Glob
Finds files matching a glob pattern.
Field
Type
Example
Description
pattern
string
"**/*.ts"
Glob pattern to match files against
path
string
"/path/to/dir"
Optional directory to search in. Defaults to current working directory
###### Grep
Searches file contents with regular expressions.
Field
Type
Example
Description
pattern
string
"TODO.*fix"
Regular expression pattern to search for
path
string
"/path/to/dir"
Optional file or directory to search in
glob
string
"*.ts"
Optional glob pattern to filter files
output_mode
string
"content"
"content"
,
"files_with_matches"
, or
"count"
. Defaults to
"files_with_matches"
-i
boolean
true
Case insensitive search
multiline
boolean
false
Enable multiline matching
###### WebFetch
Fetches and processes web content.
Field
Type
Example
Description
url
string
"https://example.com/api"
URL to fetch content from
prompt
string
"Extract the API endpoints"
Prompt to run on the fetched content
offset
number
100000
Optional number of characters to skip from the start of the page. Claude sets it to keep reading a long page. Requires Claude Code v2.1.290 or later
###### WebSearch
Searches the web.
Field
Type
Example
Description
query
string
"react hooks best practices"
Search query
allowed_domains
array
["docs.example.com"]
Optional: only include results from these domains
blocked_domains
array
["spam.example.com"]
Optional: exclude results from these domains
mode
string
"extended"
Optional: search type.
"standard"
requests a lighter search and
"extended"
the full search. Some sessions don’t send
mode
, and a call without it runs the full search. Requires Claude Code v2.1.282 or later
###### Agent
Spawns a
subagent
.
Field
Type
Example
Description
prompt
string
"Find all API endpoints"
The task for the agent to perform
description
string
"Find API endpoints"
Short description of the task
subagent_type
string
"Explore"
Type of specialized agent to use
model
string
"sonnet"
Optional model alias to override the default
When a foreground Agent call completes, your
PostToolUse hook
receives the subagent’s result and run telemetry in
tool_response
. Read these fields to inspect the run; for token and cost rollups across subagents, use the
token and cost counters
filtered to
query_source
"subagent"
, since
totalTokens
and
usage
cover the final request only:
Field
Type
Example
Description
status
string
"completed"
"completed"
for foreground subagents,
"async_launched"
for background subagents. For which subagents run each way, see
Run subagents in foreground or background
agentId
string
"a4d2c8f1e0b3a297"
Identifier for the subagent run
content
array
[{"type": "text", "text": "Found 12 endpoints..."}]
The subagent’s final text blocks, or, for a subagent whose report goes through
SubagentHandback
, a short note about that hand-back in their place
resolvedModel
string
"claude-sonnet-4-5"
Model the subagent started on, which may differ from the requested model
modelsUsed
array
["claude-sonnet-4-5", "claude-haiku-4-5"]
Models used in order, with consecutive repeats collapsed; set only when the model was swapped mid-run
totalTokens
number
12450
Token count from the subagent’s final API request: input, output, and cache tokens combined. This isn’t a total across the whole run
totalDurationMs
number
48211
Wall-clock duration of the subagent run
totalToolUseCount
number
7
Count of tool calls the subagent made, excluding
SubagentHandback
usage
object
{"input_tokens": 8320, ...}
Per-type token breakdown of the final API request:
input_tokens
,
output_tokens
,
cache_creation_input_tokens
,
cache_read_input_tokens
On Claude Code v2.1.271 or later, a subagent that runs with the
SubagentHandback
tool, which Claude Code provides in
auto mode
, delivers its report through that tool rather than returning it as text. The
content
field of its
completed
result then carries a short note about that hand-back rather than the report itself. To read the report, match a
PreToolUse
or
PostToolUse
hook on
SubagentHandback
and read
tool_input.message
.
For background subagents, the tool returns when the task moves to the background, so
tool_response
carries no usage fields: a background launch returns immediately, and a foreground task that Claude Code backgrounds mid-run returns at that transition. It has
status: "async_launched"
,
agentId
,
description
,
prompt
,
outputFile
, and
resolvedModel
.
On a
completed
response,
resolvedModel
names the model the subagent started on, which can differ from the
model
value in
tool_input
, such as when
availableModels
or another override applies. On an
async_launched
response,
resolvedModel
names the model in use when the agent moved to the background, so a swap that happened before backgrounding is reflected there.
###### AskUserQuestion
Asks the user one to four multiple-choice questions.
Field
Type
Example
Description
questions
array
[{"question": "Which framework?", "header": "Framework", "options": [{"label": "React", "description": "Component library"}, {"label": "Vue", "description": "Progressive framework"}], "multiSelect": false}]
Questions to present, each with a
question
string, short
header
,
options
array, and optional
multiSelect
flag
answers
object
{"Which framework?": "React"}
Optional. Maps question text to the selected option label. Multi-select answers join labels with commas. To answer from your hook,
return this field in
updatedInput
###### ExitPlanMode
Presents a plan and asks the user to approve it before Claude leaves
plan mode
. Claude writes the plan to a file first, and your hook receives the file’s content and path.
Field
Type
Example
Description
plan
string
"## Refactor auth\n1. Extract..."
Plan content in Markdown
planFilePath
string
"/Users/.../plans/refactor-auth.md"
Path to the plan file
allowedPrompts
array
[{"tool": "Bash", "prompt": "run tests"}]
Deprecated. Claude Code accepts the field but ignores it
You can work with the plan from a hook in these ways:
Change the plan
: from a
PreToolUse
hook, write your changes to the file at
planFilePath
. If your hook’s
tool_input
has that field, Claude Code re-reads the file after your hooks run and ignores the plan content and path in your
updatedInput
.
Skip the approval prompt
: from a
PreToolUse
hook,
allow the call
and set
updatedInput
to the tool input that you received.
Read the plan after the tool runs
: use a
PostToolUse
hook. The content is in
tool_response.plan
, and the path is in
tool_response.filePath
.
When
/plan
opens a sidebar
, Claude carries out the plan without calling
ExitPlanMode
. If a hook in a settings file or a plugin’s
hooks/hooks.json
names that tool in its
matcher
when the session starts,
/plan
enters plan mode instead.
Turn off the sidebar
if you review plans another way, such as a skill’s hook, a
*
matcher, or a permission rule on
ExitPlanMode
.
###### PreToolUse decision control
PreToolUse
hooks can control whether a tool call proceeds. Unlike other hooks that use a top-level
decision
field, PreToolUse returns its decision inside a
hookSpecificOutput
object. This gives it richer control: four outcomes (allow, deny, ask, or defer) plus the ability to modify tool input before execution.
To allow or rewrite a Monitor command, see
Match Monitor commands
. If your hook is in a skill, command, or subagent, see
Hook approvals in auto mode
.
Field
Description
permissionDecision
"allow"
skips the permission prompt, except for
actions no mode auto-approves
and
reads from network paths
. It doesn’t skip approval for calls to
tools an Agent SDK app marks
always_ask
either, unless the
permission mode approves the call
.
AskUserQuestion
and
ExitPlanMode
need
updatedInput
paired with
"allow"
. For plan mode, see
Hook approvals in plan mode
.
"deny"
prevents the tool call.
"ask"
prompts the user to confirm.
"defer"
ends the turn so the tool can be resumed later, and requires
non-interactive mode
with the
-p
flag.
Deny and ask rules
are still evaluated regardless of what the hook returns
permissionDecisionReason
For
"ask"
, can be shown to the user in the permission prompt. When Claude Code
denies the call
in a
-p
run where no one can answer that prompt, Claude reads the reason in the tool result instead. For
"deny"
, shown to Claude. For
"allow"
and
"defer"
, written to the
debug log
only
updatedInput
Modifies the tool’s input parameters before execution, with
a limit for
ExitPlanMode
. Replaces the entire input object, so include unchanged fields alongside modified ones. Claude Code evaluates permission rules against the input your hook returns. Combine with
"allow"
to auto-approve, or
"ask"
to show the modified input to the user. For
"defer"
, ignored. With no
permissionDecision
,
auto mode can deny the changed call
additionalContext
String added to Claude’s context alongside the tool result. See
Add context for Claude
When multiple PreToolUse hooks return different decisions, precedence is
deny
>
defer
>
ask
>
allow
.
A hook that blocks by exiting 2 routes the same way as
"deny"
: Claude sees the stderr message as the denial reason.
When a hook returns
"ask"
, the permission prompt displayed to the user includes a label identifying where the hook came from:
[settings]
for a hook from any settings file or from agent frontmatter,
[plugin:<name>]
for a plugin’s hook, or
[skill]
for a hook from skill frontmatter. This helps users understand which configuration source is requesting confirmation.
{
"hookSpecificOutput"
: {
"hookEventName"
:
"PreToolUse"
,
"permissionDecision"
:
"allow"
,
"permissionDecisionReason"
:
"My reason here"
,
"updatedInput"
: {
"field_to_modify"
:
"new value"
},
"additionalContext"
:
"Current environment: production. Proceed with caution."
}
}
The top-level
decision
and
reason
fields are deprecated for PreToolUse.
Use these replacements inside
hookSpecificOutput
:
Deprecated
Replacement
decision: "approve"
permissionDecision: "allow"
decision: "block"
permissionDecision: "deny"
reason
permissionDecisionReason
###### PreToolUse updatedInput in auto mode
When your hook returns the
updatedInput
field with no
permissionDecision
field in
auto mode
, Claude Code can deny the call if
server-side classifier review
hasn’t covered the changed input.
In interactive terminal sessions and VS Code sessions on a direct connection to the Anthropic API, the denial includes this text:
a hook changed this call's input after auto mode reviewed it
After a denial with this text, Claude can issue the changed call again so that the server reviews it. You can leave your hook as it is unless
Claude tells you in its reply that auto mode couldn’t check the call
.
If Claude repeats the changed input exactly in its next response, your hook still runs:
It can deny the call or send it to the permission prompt
Any
updatedInput
it returns is dropped, so what runs is what the server reviewed
In the sessions that show this text, a
command
hook
in settings or a plugin’s hooks file can change Bash, PowerShell, Monitor, Edit, Write, and NotebookEdit calls without this denial. The denial can still appear, such as when any hook changed an earlier call in the same Claude response or a Bash command asks to run outside the sandbox.
###### PreToolUse ask decisions in auto mode
In
auto mode
, a PreToolUse hook’s
"ask"
normally sends the tool call to the permission prompt, and the
classifier
doesn’t decide it. Some calls take a different path:
Calls that Claude Code’s own checks flag too
: these include writes to
protected paths
and commands that ask to
run outside the sandbox
. The classifier can deny one of these calls before any prompt appears. If it approves, the call normally still goes to the prompt.
SubagentHandback
calls
: this tool delivers a subagent’s report. No prompt appears for it, and the call runs even if the classifier objects.
To stop a
SubagentHandback
call, return
"deny"
. Claude Code then tells the subagent, up to three times, that its report wasn’t delivered and to call the tool again. If your hook keeps denying, the subagent ends without delivering a report through this tool, and the conversation waiting on it gets a note saying so.
###### Tools that require user interaction
AskUserQuestion
and
ExitPlanMode
require user interaction. In
non-interactive mode
with the
-p
flag, Claude Code offers them only when the run has a
permission host
to receive the prompt, such as an Agent SDK
canUseTool
callback.
To answer for the user, write a
PreToolUse
hook that does the following:
Reads the tool’s input from stdin
Collects the answer through your own UI
Returns
permissionDecision: "allow"
together with
updatedInput
that holds the answer, so the tool runs without prompting
To answer
AskUserQuestion
, return the original questions and add an
answers
object that maps each question’s text to the chosen answer.
This output answers one question with
React
:
{
"hookSpecificOutput"
: {
"hookEventName"
:
"PreToolUse"
,
"permissionDecision"
:
"allow"
,
"updatedInput"
: {
"questions"
: [
{
"question"
:
"Which framework?"
,
"header"
:
"Framework"
,
"options"
: [{
"label"
:
"React"
,
"description"
:
"Component library"
}, {
"label"
:
"Vue"
,
"description"
:
"Progressive framework"
}],
"multiSelect"
:
false
}
],
"answers"
: {
"Which framework?"
:
"React"
}
}
}
}
If an MCP server marks a tool with
_meta["anthropic/requiresUserInteraction"]
, a hook that allows the call can’t skip that tool’s approval prompt, with or without
updatedInput
.
###### Defer a tool call for later
"defer"
is for integrations that run
claude -p
as a subprocess and read its JSON output, such as an Agent SDK app or a custom UI built on top of Claude Code. It lets that calling process pause Claude at a tool call, collect input through its own interface, and resume where it left off.
If your hook returns
"defer"
for a call in the main conversation of an interactive terminal session, the call goes through the normal permission flow instead.
The
AskUserQuestion
tool is the typical case: Claude wants to ask the user something, but there is no terminal to answer in. A
-p
run offers
AskUserQuestion
only when it has a
permission host
, such as an MCP tool you pass with
--permission-prompt-tool
, so start the run with one. The round trip works like this:
Claude calls
AskUserQuestion
. The
PreToolUse
hook fires.
The hook returns
permissionDecision: "defer"
. The tool doesn’t execute. The turn ends with a result carrying
stop_reason: "tool_deferred"
, and the pending tool call stays in the transcript.
The calling process reads
deferred_tool_use
from the SDK result, surfaces the question in its own UI, and waits for an answer.
The calling process runs
claude -p --resume <session-id>
with the same permission host. The same tool call fires
PreToolUse
again.
The hook returns
permissionDecision: "allow"
with the answer in
updatedInput
. The tool executes and Claude continues.
To resume a deferred tool call when your hook is an
Agent SDK callback hook
, call
query()
with the session ID and no new prompt. Requires TypeScript SDK v0.3.339 or later, or Python SDK v0.2.191 or later.
This example resumes the session with the same hooks and
canUseTool
callback
that you passed the first time:
Python
TypeScript
from
claude_agent_sdk
import
ClaudeAgentOptions, query
async
def
no_prompt
():
return
yield
# Makes this function an async generator
async
def
resume_deferred_call
(
session_id
,
hooks
,
can_use_tool
):
options
=
ClaudeAgentOptions(
resume
=
session_id,
hooks
=
hooks,
can_use_tool
=
can_use_tool
)
async
for
message
in
query(
prompt
=
no_prompt(),
options
=
options):
print
(message)
import
{
query
}
from
"@anthropic-ai/claude-agent-sdk"
;
async
function*
noPrompt
() {}
for
await
(
const
message
of
query
({
prompt:
noPrompt
(),
options:
{
resume:
sessionId
,
hooks
,
canUseTool
}
})) {
console
.
log
(
message
);
}
The
deferred_tool_use
field carries the tool’s
id
,
name
, and
input
:
{
"type"
:
"result"
,
"subtype"
:
"success"
,
"stop_reason"
:
"tool_deferred"
,
"session_id"
:
"abc123"
,
"deferred_tool_use"
: {
"id"
:
"toolu_01abc"
,
"name"
:
"AskUserQuestion"
,
"input"
: {
"questions"
: [{
"question"
:
"Which framework?"
,
"header"
:
"Framework"
,
"options"
: [{
"label"
:
"React"
,
"description"
:
"Component library"
}, {
"label"
:
"Vue"
,
"description"
:
"Progressive framework"
}],
"multiSelect"
:
false
}] }
}
}
There is no timeout or retry limit. The session stays on disk until the
cleanupPeriodDays
retention sweep
deletes it, after 30 days by default.
If the answer isn’t ready when you resume, the hook can return
"defer"
again. If you sent a prompt with that resume, Claude answers it without the tool’s result and doesn’t run the call. Resume without a prompt until the hook returns
"allow"
or
"deny"
.
To resume a deferred session in plan mode, pass
--permission-prompt-tool
along with
--resume
so that Claude Code can present the plan for approval. For the other conditions, see
Resume in plan mode with
-p
. Requires Claude Code v2.1.246 or later.
When you resume with
-p
, Claude Code doesn’t restore any other stored permission mode. It starts the run in the permission mode a new
claude -p
run would start in, so pass
--permission-mode
or
--dangerously-skip-permissions
again if the deferred session used one.
###### Defer several tool calls in one response
If your hook returns
"defer"
when Claude makes several tool calls in one response, at most one call stays pending. The
deferred_tool_use
field names that call, the first one your hook deferred. Claude Code refuses any other call your hook deferred and tells Claude to make the call again. Your hook runs again on the repeated call. Before v2.1.349, Claude Code kept one deferred call and didn’t run the others.
If Claude Code
retries the response without streaming
, it refuses every call your hook deferred and tells Claude to make each again, so none stays pending. Before v2.1.349, those calls went through the normal permission flow.
###### Resume when a deferred tool is unavailable
A result with
stop_reason: "tool_deferred_unavailable"
means a deferred call’s tool isn’t available in the resumed session, for example because its MCP server isn’t connected. Your
PreToolUse
hook doesn’t fire, and the result’s
deferred_tool_use
field names the tool.
While the call is pending, any prompt you send doesn’t reach Claude and the run exits with code 1. The
result
field starts with
<tool> isn't available, so its deferred call didn't run.
Run the call, or drop it so that it doesn’t run:
To run the call
: make the tool available and resume again.
To drop the call
: resume with a prompt and
CLAUDE_CODE_DROP_UNAVAILABLE_DEFERRED_TOOL
set to
1
. Claude receives an error as the call’s result and answers your prompt. When you resume later, no call is pending.
When you drop the call, the run writes the
tool_deferred_unavailable
result with an empty
result
field, then Claude’s answer in a second result. It exits with code 0 unless that answer is an error. If you set the variable and send no prompt, the run still drops the call and exits with code 1.
Before v2.1.319, Claude Code answered a prompt without the tool’s result and dropped the call. On those versions, send a new prompt once the tool is available.
##### PermissionRequest
Runs when Claude Code is about to ask you for permission to use a tool. For a call that reaches a
--permission-prompt-tool
or the Agent SDK’s
canUseTool
callback
, the hooks run alongside your host, and whichever decides first applies.
Use
PermissionRequest decision control
to allow or deny on behalf of the user.
In a
-p
run outside
dontAsk
mode
with no
permission host
, nobody can answer a permission prompt. A call that would prompt you is denied there unless something approves it, such as a PermissionRequest hook.
Use this event when you need a signal the moment Claude asks for permission to use a tool. Claude Code runs a
Notification
hook with the
permission_prompt
type only after the prompt has waited about six seconds.
Claude Code doesn’t run PermissionRequest hooks for a sandboxed command’s
network request
. To get a signal for that prompt, use the
permission_prompt
notification type.
Matches on tool name, same values as PreToolUse.
###### PermissionRequest input
PermissionRequest hooks receive
tool_name
and
tool_input
fields like PreToolUse hooks, but without
tool_use_id
. For an MCP tool, they also receive the
mcp_server
object. An optional
permission_suggestions
array contains the
permission updates
Claude Code suggests for this request, such as adding an allow rule or changing the permission mode.
The
permission_suggestions
array isn’t an exact list of the options you see, because each permission dialog builds its own options. Some dialogs, such as the one for file edits, don’t read the array at all and derive their options from the request itself. A dialog that does read it can still withhold an option whose suggestion stays in the array, for example when
allowManagedPermissionRulesOnly
hides rule-saving options. It can also offer options that have no suggestion entry, such as
Yes, and switch to auto mode
, which changes the permission mode directly rather than through a permission update.
PreToolUse hooks run before every tool call, whether or not it needs permission. PermissionRequest hooks run only when Claude Code is about to ask you for permission, or when it would otherwise auto-deny a call that can’t prompt. Neither event fires for
EndConversation
.
{
"session_id"
:
"abc123"
,
"transcript_path"
:
"/Users/.../.claude/projects/.../00893aaf-19fa-41d2-8238-13269b9b3ca0.jsonl"
,
"cwd"
:
"/Users/..."
,
"permission_mode"
:
"default"
,
"hook_event_name"
:
"PermissionRequest"
,
"tool_name"
:
"Bash"
,
"tool_input"
: {
"command"
:
"rm -rf node_modules"
,
"description"
:
"Remove node_modules directory"
},
"permission_suggestions"
: [
{
"type"
:
"addRules"
,
"rules"
: [{
"toolName"
:
"Bash"
,
"ruleContent"
:
"rm -rf node_modules"
}],
"behavior"
:
"allow"
,
"destination"
:
"localSettings"
}
]
}
###### PermissionRequest decision control
PermissionRequest
hooks can allow or deny permission requests. In addition to the
JSON output fields
available to all hooks, your hook script can return a
decision
object with these event-specific fields:
Field
Description
behavior
"allow"
grants the permission,
"deny"
denies it. The hook can’t approve what a deny rule refuses, unless a mod overrides the rule: see
Precedence among rules, hooks, and mods
. For a hook in a skill, command, or subagent, see
Hook approvals in auto mode
updatedInput
For
"allow"
only: modifies the tool’s input parameters before execution. Replaces the entire input object, so include unchanged fields alongside modified ones. The modified input is re-evaluated against deny and ask rules.
AskUserQuestion
and
ExitPlanMode
need this field
updatedPermissions
For
"allow"
only: array of
permission update entries
to apply, such as adding an allow rule or changing the session permission mode
message
For
"deny"
only: tells Claude why the permission was denied
interrupt
For
"deny"
only: if
true
, stops Claude
To allow or rewrite a Monitor command, see
Match Monitor commands
.
Claude Code doesn’t read exit code 2 as a decision on this event. To grant or deny the request, return the
decision
object.
{
"hookSpecificOutput"
: {
"hookEventName"
:
"PermissionRequest"
,
"decision"
: {
"behavior"
:
"allow"
,
"updatedInput"
: {
"command"
:
"npm run lint"
}
}
}
}
###### Permission update entries
To change permission rules, the permission mode, or working directories when your hook allows a request, return an array of entries in the
updatedPermissions
field. The
permission_suggestions
input field
uses the same entries, so your hook can return one as is.
An entry’s
type
field determines its other fields:
type
Fields
Effect
addRules
rules
,
behavior
,
destination
Adds permission rules.
behavior
is
"allow"
,
"deny"
, or
"ask"
replaceRules
rules
,
behavior
,
destination
Replaces all rules of the given
behavior
at the
destination
with the provided
rules
removeRules
rules
,
behavior
,
destination
Removes matching rules of the given
behavior
setMode
mode
,
destination
Changes the permission mode. Valid modes are
default
,
auto
,
acceptEdits
,
dontAsk
,
bypassPermissions
,
plan
, and
manual
as an alias for
default
addDirectories
directories
,
destination
Adds working directories.
directories
is an array of path strings
removeDirectories
directories
,
destination
Removes working directories
###### Write permission rules as objects
In an entry’s
rules
array, write each
permission rule
as an object.
Put the tool’s name in
toolName
and any specifier in
ruleContent
:
Bash(npm test)
:
{ "toolName": "Bash", "ruleContent": "npm test" }
Bash
or
Bash(*)
:
{ "toolName": "Bash" }
, because both match the whole tool
mcp__github__get_issue
:
{ "toolName": "mcp__github__get_issue" }
, because an allow rule for an
MCP tool
matches only when you omit
ruleContent
###### When a setMode entry is ignored
In
Claude Desktop v5.1231.0
or later, Claude Code ignores a hook’s
setMode
entry in local sessions and in SSH sessions to macOS or Linux. After your hook approves,
select a permission mode that Desktop lists
.
setMode
with
bypassPermissions
only takes effect if you launched the session with bypass mode already available:
--dangerously-skip-permissions
,
--permission-mode bypassPermissions
,
--allow-dangerously-skip-permissions
, or
permissions.defaultMode: "bypassPermissions"
in
user,
--settings
, or managed settings
. Otherwise the update is a no-op. The update is also a no-op when
permissions.disableBypassPermissionsMode
disables the mode, or when the session starts in
restricted mode
.
bypassPermissions
is never persisted as
defaultMode
regardless of
destination
.
###### Choose where a permission update is saved
Set the
destination
field on every entry to choose whether Claude Code saves the change to a settings file:
destination
Writes to
session
no settings file
localSettings
.claude/settings.local.json
projectSettings
.claude/settings.json
userSettings
~/.claude/settings.json
##### PostToolUse
Runs immediately after a tool completes successfully. In the main conversation,
PostToolUse
hooks from
managed settings
also run after some failed calls, so write them to handle both.
Matches on tool name, same values as PreToolUse.
Match more broadly when the tool name isn’t the right filter:
To run a hook after any tool completes successfully, omit the
matcher
or set it to
"*"
. Your hook can then find what changed, for example by running
git status --porcelain
.
To cover tool calls that fail, add the same hook under
PostToolUseFailure
.
To run a hook when a specific file changes on disk, whatever wrote it, use
FileChanged
. Claude Code doesn’t run a
PostToolUse
hook matching
Edit|Write
when a
Bash
command or a process outside Claude Code rewrites the same file.
###### PostToolUse after an interrupt
If a
PostToolUse
hook stops early after you send a message or interrupt during a tool call, check whether you pressed
Ctrl+Enter
,
Enter
, or
Esc
:
Ctrl+Enter
: if pressing it
ends the turn
while a tool is running and the tool finishes, your PostToolUse hooks run on its result and have 10 seconds to finish. For these hooks, the key acts as
Esc
in some cases, for example:
You queued a
!
command ahead of your messages
Background tasks are disabled, for example with
CLAUDE_CODE_DISABLE_BACKGROUND_TASKS
Enter
: a message you queue with
Enter
doesn’t interrupt the turn, so the hooks keep their usual
timeout
.
Esc
: you cancel the hooks at once, so send the message with
Enter
or
Ctrl+Enter
when the hooks have to run.
When the 10 seconds are up, Claude Code kills a command hook that is still running, whatever its
timeout
. To let a longer command hook finish, run it with
async: true
, which means the hook can’t block or rewrite the result.
Before v2.1.319, the hooks didn’t start after you interrupted the turn with a message, and a running hook was stopped.
###### PostToolUse input
The input includes both
tool_input
, the arguments sent to the tool, and
tool_response
, the result it returned. The exact schema for both depends on the tool. For a failed call,
tool_response
is the error text as a string. For an MCP tool, the input also carries the
mcp_server
object.
{
"session_id"
:
"abc123"
,
"transcript_path"
:
"/Users/.../.claude/projects/.../00893aaf-19fa-41d2-8238-13269b9b3ca0.jsonl"
,
"cwd"
:
"/Users/..."
,
"permission_mode"
:
"default"
,
"hook_event_name"
:
"PostToolUse"
,
"tool_name"
:
"Write"
,
"tool_input"
: {
"file_path"
:
"/path/to/file.txt"
,
"content"
:
"file content"
},
"tool_response"
: {
"filePath"
:
"/path/to/file.txt"
,
"type"
:
"create"
},
"tool_use_id"
:
"toolu_01ABC123..."
,
"duration_ms"
:
12
}
Field
Description
duration_ms
Optional. Tool execution time in milliseconds. Excludes time spent in permission prompts and PreToolUse hooks
###### PostToolUse decision control
PostToolUse
hooks can provide feedback to Claude after tool execution. In addition to the
JSON output fields
available to all hooks, your hook script can return these event-specific fields:
Field
Description
decision
"block"
adds the
reason
next to the tool result. Claude still sees the original output; to replace it, use
updatedToolOutput
reason
Explanation shown to Claude when
decision
is
"block"
additionalContext
String added to Claude’s context alongside the tool result. See
Add context for Claude
classifierContext
Short note about this call’s result for the
auto mode
classifier rather than for Claude. See
Annotate a result for the auto mode classifier
. Requires Claude Code v2.1.236 or later
updatedToolOutput
Replaces the tool’s output with the provided value before it is sent to Claude. The value must match the tool’s output shape. In a
Cowork
cloud session, Claude Code ignores this field and
updatedMCPToolOutput
for some tools, such as
AskUserQuestion
and
ExitPlanMode
. Claude then reads the original result
updatedMCPToolOutput
Replaces the output for
MCP tools
only. Prefer
updatedToolOutput
, which also works for built-in tools
The example below replaces the output of a
Bash
call. The replacement value matches the
Bash
tool’s output shape:
{
"hookSpecificOutput"
: {
"hookEventName"
:
"PostToolUse"
,
"additionalContext"
:
"Additional information for Claude"
,
"updatedToolOutput"
: {
"stdout"
:
"[redacted]"
,
"stderr"
:
""
,
"interrupted"
:
false
,
"isImage"
:
false
}
}
}
updatedToolOutput
only changes what Claude sees. The tool has already run by the time the hook fires, so any files written, commands executed, or network requests sent have already taken effect. Telemetry such as OpenTelemetry tool spans and analytics events also captures the original output before the hook runs. To prevent or modify a tool call before it runs, use a
PreToolUse
hook instead.
If your replacement value doesn’t match a built-in tool’s output shape, Claude can get what the tool returned instead of your replacement. Built-in tools return structured objects rather than plain strings. For example, the
Bash
tool returns an object with
stdout
,
stderr
,
interrupted
, and
isImage
fields. For an MCP tool, return a string or an array of content blocks, such as
[{"type": "text", "text": "[redacted]"}]
.
###### Annotate a result for the auto mode classifier
Return
classifierContext
to send a short note about the tool call’s result to the
auto mode
classifier rather than to Claude. The note is for the classifier’s review of later actions. The field requires Claude Code v2.1.236 or later.
The example below tells the classifier where a query’s output came from:
{
"hookSpecificOutput"
: {
"hookEventName"
:
"PostToolUse"
,
"classifierContext"
:
"This query ran against the staging database, not production."
}
}
How much weight the classifier gives the note depends on where you configured the hook:
Hooks configured in Claude Code
: for hooks from settings files, plugins, skills, and agent frontmatter, the classifier treats the note as unverified, application-provided context. The note never establishes user intent, and if it claims you approved or requested something, the classifier checks that claim against your own messages in the conversation
In-process Agent SDK callbacks
: when an application embedding Claude Code registers the hook as a
TypeScript SDK callback
and returns the note during the live session, the classifier may weigh a user statement relayed in the note as user intent. Such a statement can satisfy a consent requirement the classifier would accept from a message you send, but it never lifts a block that your own message couldn’t lift either. After a session resumes, Claude Code treats restored notes as unverified context. When hooks from both groups annotate the same call, the classifier treats the combined note as unverified
Claude Code applies these limits when delivering the note:
Length
: Claude Code caps the notes for one tool call at 2,000 characters and truncates the rest. The cap is shared across every hook that responds to that call
Synchronous responses only
: Claude Code ignores the field in the response of a hook that
runs in the background
, because that response arrives after Claude Code records the tool result
Read-only tools
: Claude Code discards a note attached to a call to some read-only tools, including
Read
,
Grep
, and
Glob
Interaction with rewrites
: when the note describes output you’re replacing with
updatedToolOutput
, return both fields in the same hook response. Claude Code drops the note if that rewrite is rejected or another hook’s rewrite replaces it. Claude Code delivers a note you return without a rewrite even when another hook rewrites the output
The classifier reads content you place in
classifierContext
as information from the application hosting the session, so don’t copy untrusted tool output or third-party text into it. Keep the note to a short assertion about this one call, such as a fact about its origin or a user statement about it; don’t use the field to deliver unrelated messages or a stream of events.
##### PostToolUseFailure
Runs when a tool that started executing fails: the tool threw an error, or an MCP tool returned an error result. Use this to log failures, send alerts, or provide corrective feedback to Claude.
Matches on tool name, same values as PreToolUse.
This event doesn’t fire for tool calls rejected before execution: an unknown tool name, input that fails schema or tool-specific validation, or a permission denial. Validation rejections are returned as
tool_use_error
results and happen before hooks run, so they fire neither
PreToolUse
nor
PostToolUseFailure
. Permission denials fire
PreToolUse
but not this event; see
PermissionDenied
.
###### PostToolUseFailure input
PostToolUseFailure hooks receive the same
tool_name
and
tool_input
fields as PostToolUse, along with error information as top-level fields. For an MCP tool, they also receive the
mcp_server
object. For example, a failed
npm test
command might deliver:
{
"session_id"
:
"abc123"
,
"transcript_path"
:
"/Users/.../.claude/projects/.../00893aaf-19fa-41d2-8238-13269b9b3ca0.jsonl"
,
"cwd"
:
"/Users/..."
,
"permission_mode"
:
"default"
,
"hook_event_name"
:
"PostToolUseFailure"
,
"tool_name"
:
"Bash"
,
"tool_input"
: {
"command"
:
"npm test"
,
"description"
:
"Run test suite"
},
"tool_use_id"
:
"toolu_01ABC123..."
,
"error"
:
"Exit code 1
\n
Error: Cannot find module 'express'"
,
"is_interrupt"
:
false
,
"duration_ms"
:
4187
}
Field
Description
error
String describing what went wrong. The format depends on the tool that failed
is_interrupt
Optional boolean. True when the failure reached Claude Code as an abort rather than as an error the tool reported. Cancelling a running tool does not fire this hook; the tool result carries the interruption message instead
duration_ms
Optional. Tool execution time in milliseconds. Excludes time spent in permission prompts and PreToolUse hooks
The
error
string is generally the same text Claude receives as the failed tool’s result. Its format varies by tool and failure. Key your hook on
tool_name
,
is_interrupt
, and the
Exit code N
first line; treat the rest of the string as display text, not a stable format.
For Bash and PowerShell, a command that ran and exited produces a first line
Exit code N
, then any output the command produced as one block with stdout and stderr interleaved
A payload may also carry a bare failure message with no exit-code line, when Claude Code could not start the shell process itself
Claude Code middle-truncates long strings around a
... [N characters truncated] ...
marker, and can insert lines of its own, such as
Command timed out after 2m 0s
###### PostToolUseFailure decision control
PostToolUseFailure
hooks can provide context to Claude after a tool failure. In addition to the
JSON output fields
available to all hooks, your hook script can return these event-specific fields:
Field
Description
additionalContext
String added to Claude’s context alongside the error. See
Add context for Claude
{
"hookSpecificOutput"
: {
"hookEventName"
:
"PostToolUseFailure"
,
"additionalContext"
:
"Additional information about the failure for Claude"
}
}
##### PostToolBatch
Runs once after every tool call in a batch has resolved, before Claude Code sends the next request to the model.
PostToolUse
fires once per tool, which means it fires concurrently when Claude makes parallel tool calls.
PostToolBatch
fires exactly once with the full batch, so it is the right place to inject context that depends on the set of tools that ran rather than on any single tool. There is no matcher for this event.
###### PostToolBatch input
In addition to the
common input fields
, PostToolBatch hooks receive
tool_calls
, an array describing every tool call in the batch:
{
"session_id"
:
"abc123"
,
"transcript_path"
:
"/Users/.../.claude/projects/.../00893aaf-19fa-41d2-8238-13269b9b3ca0.jsonl"
,
"cwd"
:
"/Users/..."
,
"permission_mode"
:
"default"
,
"hook_event_name"
:
"PostToolBatch"
,
"tool_calls"
: [
{
"tool_name"
:
"Read"
,
"tool_input"
: {
"file_path"
:
"/.../ledger/accounts.py"
},
"tool_use_id"
:
"toolu_01..."
,
"tool_response"
:
"1
\t
from __future__ import annotations
\n
2
\t
..."
},
{
"tool_name"
:
"Read"
,
"tool_input"
: {
"file_path"
:
"/.../ledger/transactions.py"
},
"tool_use_id"
:
"toolu_02..."
,
"tool_response"
:
"1
\t
from __future__ import annotations
\n
2
\t
..."
}
]
}
tool_response
contains the same content the model receives in the corresponding
tool_result
block. The value is a serialized string or content-block array, exactly as the tool emitted it. For
Read
, that means line-number-prefixed text rather than raw file contents. Responses can be large, so parse only the fields you need.
The
tool_response
shape differs from
PostToolUse
’s.
PostToolUse
passes the tool’s structured
Output
object, such as
{filePath: "...", type: "create"}
for
Write
;
PostToolBatch
passes the serialized
tool_result
content the model sees.
###### PostToolBatch decision control
PostToolBatch
hooks can inject context for Claude. In addition to the
JSON output fields
available to all hooks, your hook script can return these event-specific fields:
Field
Description
additionalContext
Context string injected once before the next model call. See
Add context for Claude
for delivery details, what to put in it, and how resumed sessions handle past values
{
"hookSpecificOutput"
: {
"hookEventName"
:
"PostToolBatch"
,
"additionalContext"
:
"These files are part of the ledger module. Run pytest before marking the task complete."
}
}
Returning
decision: "block"
or
continue: false
stops the agentic loop before the next model call. The blocking message comes from the JSON
reason
or
stopReason
, or from stderr on exit 2. You see it as a warning in the transcript, and it stays in the conversation, so Claude sees it when the conversation continues.
##### PermissionDenied
Runs when the
auto mode
classifier denies a tool call. That includes a denial with no verdict because
a safety check separate from auto mode refused the classifier’s own request
or the classifier’s response didn’t parse. Use PermissionDenied to log denials, adjust configuration, or tell the model it may retry the tool call.
The hook doesn’t run when you deny a permission dialog, when a
PreToolUse
hook blocks a call, or when a
deny
rule matches.
Matches on tool name, same values as PreToolUse.
###### PermissionDenied input
In addition to the
common input fields
, PermissionDenied hooks receive
tool_name
,
tool_input
,
tool_use_id
, and
reason
. For an MCP tool, they also receive the
mcp_server
object.
{
"session_id"
:
"abc123"
,
"transcript_path"
:
"/Users/.../.claude/projects/.../00893aaf-19fa-41d2-8238-13269b9b3ca0.jsonl"
,
"cwd"
:
"/Users/..."
,
"permission_mode"
:
"auto"
,
"hook_event_name"
:
"PermissionDenied"
,
"tool_name"
:
"Bash"
,
"tool_input"
: {
"command"
:
"rm -rf /tmp/build"
,
"description"
:
"Clean build directory"
},
"tool_use_id"
:
"toolu_01ABC123..."
,
"reason"
:
"[Irreversible Local Destruction]"
}
Field
Description
reason
The denial reason
When you log denials, you see text such as the following in the
reason
field:
Classifier verdict
: in most sessions, the matched
policy
or rule in square brackets, such as
[Destructive or Unwanted Actions]
. See
Review denials
for the other forms.
No verdict from the classifier
: starts with
Auto mode could not evaluate this action and is blocking it for safety
Classifier model unavailable, or a
server check that failed or timed out
: the text
Classifier unavailable
###### PermissionDenied decision control
PermissionDenied hooks can tell the model it may retry the denied tool call. Return a JSON object with
hookSpecificOutput.retry
set to
true
:
{
"hookSpecificOutput"
: {
"hookEventName"
:
"PermissionDenied"
,
"retry"
:
true
}
}
When
retry
is
true
, Claude Code adds a message to the conversation telling the model it may retry the tool call. Claude Code doesn’t reverse the denial itself. If your hook doesn’t return JSON, or returns
retry: false
, the denial stands and the model receives the original rejection message.
Claude Code ignores
retry: true
when the classifier produced
no verdict on the action
: its response didn’t parse, or a safety check separate from auto mode refused the classifier’s own request. For those denials, Claude Code already tells the model in the rejection message whether to retry later or move on.
##### Notification
Runs when Claude Code sends notifications. Matches on notification type. Omit the matcher to run hooks for all notification types.
You receive these hook events even with desktop notifications turned off: the
preferredNotifChannel
setting, including
notifications_disabled
, changes only how you’re alerted, not whether your hook runs.
Matcher
When it fires
permission_prompt
Claude needs you to approve a tool use or a sandboxed command’s
network request
, and the prompt has waited about six seconds
idle_prompt
In a terminal or
background session
, Claude finished responding about 60 seconds ago and you haven’t typed since
auth_success
Authentication completes
auth_storage_failure
Your sign-in completes, but Claude Code can’t save the new credentials to its
credential storage
. Fires in place of
auth_success
elicitation_dialog
An MCP server opens an elicitation form and you haven’t typed for about six seconds
elicitation_url_dialog
An MCP server asks you to open a browser URL and you haven’t typed for about six seconds
elicitation_complete
An MCP server reports that a
URL-mode elicitation
is complete
elicitation_response
An MCP elicitation response is sent back to the server
agent_needs_input
A background session starts waiting on your input while
agent view
is open in a terminal. Also fires when a terminal session shows you an
agent team teammate’s terminal setup question
or auto mode’s notice about
classifier request charges
and you haven’t typed for about six seconds
agent_completed
A background session finishes or fails. Fires only while
agent view
is open in a terminal
quota_auto_resume_fired
Claude Code continues your task after a claude.ai usage limit paused it: at the reset, or sooner when something you do in Claude Code during the wait, such as adding usage credits, upgrading your plan, or switching models, makes usage available again, with the
model-setting exception
quota_auto_resume_stale
A claude.ai usage limit reset while your computer slept for more than about 30 minutes. Claude Code waits for you to press
Enter
instead of continuing. After a shorter sleep it continues and fires
quota_auto_resume_fired
instead
quota_auto_resume_disabled
Claude Code ends its wait for a claude.ai usage limit without continuing your task:
autoContinueAtUsageLimit
turned off or the reset moved more than 24 hours away during a wait Claude Code started on its own, the continued task kept hitting the limit, or the continuation was blocked before it reached the model. Doesn’t fire when you press
Esc
or
Ctrl+C
, or pick
Don’t continue automatically
plugin_notification
A
mod
raises a notification with
$.ui.notify
. The hook’s
title
is the mod’s name unless the mod set one
The
quota_auto_resume_fired
,
quota_auto_resume_stale
, and
quota_auto_resume_disabled
types require Claude Code v2.1.234 or later. The
auth_storage_failure
type requires v2.1.288 or later.
In terminal sessions,
permission_prompt
for a sandboxed command’s network request requires Claude Code v2.1.246 or later.
agent_needs_input
for a teammate’s terminal setup question requires Claude Code v2.1.248 or later.
The
permission_prompt
,
idle_prompt
,
elicitation_dialog
, and
elicitation_url_dialog
types share their timing with desktop notifications, so in terminal sessions you only see them when you appear to be away from the terminal:
permission_prompt
fires once you haven’t typed for about six seconds. The timer starts when the permission prompt appears, and each keystroke defers it. To run a hook immediately when Claude asks for permission to use a tool, use
PermissionRequest
instead.
idle_prompt
fires about 60 seconds after Claude finishes responding, and only if you haven’t typed since and no background agent, such as a background
subagent
, is still running. Claude Code doesn’t send
idle_prompt
while it waits for a claude.ai usage limit to reset. When the wait ends on its own, one of the
quota_auto_resume_*
types fires instead.
elicitation_dialog
fires for an elicitation form, or
elicitation_url_dialog
for a browser URL request, once you haven’t typed for about six seconds.
A permission request or elicitation that arrives while another dialog is on screen keeps the same six-second timing, timed from when the request arrives. Its notification can reach you while the request still waits behind the open dialog.
Claude Code times
permission_prompt
differently in sessions where it sends permission requests to the Agent SDK’s
canUseTool
callback
, which is how Claude Desktop and the VS Code extension host Claude Code:
permission_prompt
fires about six seconds after Claude asks for permission. Claude Code doesn’t defer it while you type.
If you or a
PermissionRequest
hook answer sooner, Claude Code doesn’t run
permission_prompt
.
Set
CLAUDE_CODE_DISABLE_PERMISSION_PROMPT_NOTIFY_HOOKS
to
1
to turn
permission_prompt
off in these sessions.
Before v2.1.233,
permission_prompt
didn’t fire in these sessions.
Use separate matchers to run different handlers depending on the notification type. This configuration triggers a permission-specific alert script when Claude needs permission approval and a different notification when Claude has been idle:
{
"hooks"
: {
"Notification"
: [
{
"matcher"
:
"permission_prompt"
,
"hooks"
: [
{
"type"
:
"command"
,
"command"
:
"/path/to/permission-alert.sh"
}
]
},
{
"matcher"
:
"idle_prompt"
,
"hooks"
: [
{
"type"
:
"command"
,
"command"
:
"/path/to/idle-notification.sh"
}
]
}
]
}
}
###### Notification input
In addition to the
common input fields
, Notification hooks receive
message
with the notification text, an optional
title
, and
notification_type
indicating which type fired.
{
"session_id"
:
"abc123"
,
"transcript_path"
:
"/Users/.../.claude/projects/.../00893aaf-19fa-41d2-8238-13269b9b3ca0.jsonl"
,
"cwd"
:
"/Users/..."
,
"hook_event_name"
:
"Notification"
,
"message"
:
"Claude needs your permission"
,
"notification_type"
:
"permission_prompt"
}
Notification hooks can’t block or modify notifications. Claude Code discards their
systemMessage
and
continue
fields but still emits
terminalSequence
.
##### SubagentStart
Runs when Claude spawns a subagent with the Agent tool, when Claude
resumes a subagent
, and each time an in-process
agent team
teammate handles a new message. Supports matchers to filter by agent type name. For built-in agents, this is the agent name like
general-purpose
,
Explore
, or
Plan
. For
custom subagents
, this is the
name
field from the agent’s frontmatter, not the filename.
For subagents shipped by a
plugin
, the agent type is the plugin-scoped identifier such as
my-plugin:reviewer
, not the bare frontmatter name. The colon places a plugin-scoped name on the regular-expression path, so anchor the matcher with
^
and
$
for an exact match:
^my-plugin:reviewer$
.
For the built-in
web-fetch
subagent
, Claude Code runs
SubagentStart
hooks from managed settings only. For a hook set anywhere else, match
WebFetch
in a
PreToolUse
hook instead.
###### SubagentStart input
In addition to the
common input fields
, SubagentStart hooks receive
agent_id
with the unique identifier for the subagent and
agent_type
with the agent name that the matcher filters on.
{
"session_id"
:
"abc123"
,
"transcript_path"
:
"/Users/.../.claude/projects/.../00893aaf-19fa-41d2-8238-13269b9b3ca0.jsonl"
,
"cwd"
:
"/Users/..."
,
"hook_event_name"
:
"SubagentStart"
,
"agent_id"
:
"agent-abc123"
,
"agent_type"
:
"Explore"
}
SubagentStart hooks can’t block subagent creation, but they can inject context into the subagent. In addition to the
JSON output fields
available to all hooks, you can return:
Field
Description
additionalContext
String added to the subagent’s context at the start of its conversation, before its first prompt. See
Add context for Claude
{
"hookSpecificOutput"
: {
"hookEventName"
:
"SubagentStart"
,
"additionalContext"
:
"Follow security guidelines for this task"
}
}
When the hook runs again for the same subagent, Claude Code injects the returned context only when the subagent’s context doesn’t already hold the copy from an earlier run. After
auto-compaction
discards that copy, Claude Code injects the next run’s context again.
##### SubagentStop
Runs when a Claude Code subagent has finished responding. Matches on agent type, same values as SubagentStart.
For the built-in
web-fetch
subagent
, Claude Code runs
SubagentStop
hooks from managed settings only. For a hook set anywhere else, match
WebFetch
in a
PostToolUse
hook instead.
###### SubagentStop input
In addition to the
common input fields
, SubagentStop hooks receive
stop_hook_active
,
agent_id
,
agent_type
,
agent_transcript_path
, and
last_assistant_message
. The
transcript_path
is the main session’s transcript, while
agent_transcript_path
is the subagent’s own transcript stored in a nested
subagents/
folder. The
last_assistant_message
field contains the text content of the subagent’s final response.
Claude Code runs internal agents for some of its own features, such as
prompt suggestions
and
/btw
side questions
, and SubagentStop fires when one of those finishes too. For those events,
agent_type
is the agent name the session itself runs as, such as one set with
--agent
or the
agent
setting
, and an empty string when the session runs without one.
A
matcher
that names agent types doesn’t match an empty
agent_type
. A hook whose matcher is omitted,
""
, or
"*"
, or is a regular expression that matches an empty string, runs for events with an empty
agent_type
too.
On Claude Code v2.1.271 or later, a subagent that runs with the
SubagentHandback
tool delivers its report through that tool before it stops. The
last_assistant_message
field then holds the subagent’s closing text, if any, which is not the delivered report. The report is that call’s
message
input, which a
PreToolUse
or
PostToolUse
hook matched on
SubagentHandback
receives as
tool_input.message
.
SubagentStop hooks also receive the
background_tasks
and
session_crons
arrays described under
Stop input
. Both arrays are scoped to the parent session, not the subagent.
{
"session_id"
:
"abc123"
,
"transcript_path"
:
"~/.claude/projects/.../abc123.jsonl"
,
"cwd"
:
"/Users/..."
,
"permission_mode"
:
"default"
,
"hook_event_name"
:
"SubagentStop"
,
"stop_hook_active"
:
false
,
"agent_id"
:
"def456"
,
"agent_type"
:
"Explore"
,
"agent_transcript_path"
:
"~/.claude/projects/.../abc123/subagents/agent-def456.jsonl"
,
"last_assistant_message"
:
"Analysis complete. Found 3 potential issues..."
,
"background_tasks"
: [],
"session_crons"
: []
}
To keep the subagent running, return
decision: "block"
with a
reason
field, or return a
hookSpecificOutput.additionalContext
field, as for
Stop hooks
. The subagent receives that text. In the
hookSpecificOutput
object, also set the
hookEventName
field to
"SubagentStop"
.
To add context to the parent session after a foreground subagent returns, use a
PostToolUse
hook on the
Agent
tool.
##### TaskCreated
Runs when a task is being created via the
TaskCreate
tool. Use this to enforce naming conventions, require task descriptions, or prevent certain tasks from being created. In a
session without the Task tools
, this event doesn’t fire.
TaskCreated hooks don’t support matchers and fire on every occurrence.
###### TaskCreated input
In addition to the
common input fields
, TaskCreated hooks receive
task_id
,
task_subject
, and optionally
task_description
,
teammate_name
, and
team_name
.
{
"session_id"
:
"abc123"
,
"transcript_path"
:
"/Users/.../.claude/projects/.../00893aaf-19fa-41d2-8238-13269b9b3ca0.jsonl"
,
"cwd"
:
"/Users/..."
,
"hook_event_name"
:
"TaskCreated"
,
"task_id"
:
"1"
,
"task_subject"
:
"Implement user authentication"
,
"task_description"
:
"Add login and signup endpoints"
,
"teammate_name"
:
"implementer"
,
"team_name"
:
"session-a1b2c3d4"
}
Field
Description
task_id
Identifier of the task being created
task_subject
Title of the task
task_description
Detailed description of the task. May be absent
teammate_name
Name of the teammate creating the task. May be absent
team_name
Deprecated. Session-derived team name; will be removed in a future release
agent_id
On this event, the
common input field
identifies the subagent or
in-process teammate
creating the task. May be absent. Requires Claude Code v2.1.290 or later
###### TaskCreated decision control
A TaskCreated hook can block the creation with exit code 2 or with a JSON decision. Either way, Claude Code deletes the task and returns your message to Claude as the tool’s error. Claude Code ignores
continue: false
from this event and Claude keeps working.
Exit code 2
: Claude Code returns the stderr text as the message.
JSON
{"decision": "block", "reason": "..."}
: Claude Code returns
reason
as the message.
This example blocks tasks whose subjects don’t follow the required format:
#!/bin/bash
INPUT
=
$(
cat
)
TASK_SUBJECT
=
$(
echo
"
$INPUT
"
|
jq
-r
'.task_subject'
)
if
[[
!
"
$TASK_SUBJECT
"
=~
^
\[
TICKET-[0-9]+
\]
]];
then
echo
"Task subject must start with a ticket number, e.g. '[TICKET-123] Add feature'"
>&2
exit
2
fi
exit
0
##### TaskCompleted
Runs when a task is being marked as completed. This fires in two situations: when any agent explicitly marks a task as completed through the TaskUpdate tool, or when an
agent team
teammate finishes its turn with in-progress tasks. Use this to enforce completion criteria like passing tests or lint checks before a task can close.
TaskCompleted hooks don’t support matchers and fire on every occurrence.
###### TaskCompleted input
In addition to the
common input fields
, TaskCompleted hooks receive
task_id
,
task_subject
, and optionally
task_description
,
teammate_name
, and
team_name
.
{
"session_id"
:
"abc123"
,
"transcript_path"
:
"/Users/.../.claude/projects/.../00893aaf-19fa-41d2-8238-13269b9b3ca0.jsonl"
,
"cwd"
:
"/Users/..."
,
"permission_mode"
:
"default"
,
"hook_event_name"
:
"TaskCompleted"
,
"task_id"
:
"1"
,
"task_subject"
:
"Implement user authentication"
,
"task_description"
:
"Add login and signup endpoints"
,
"teammate_name"
:
"implementer"
,
"team_name"
:
"session-a1b2c3d4"
}
Field
Description
task_id
Identifier of the task being completed
task_subject
Title of the task
task_description
Detailed description of the task. May be absent
teammate_name
Name of the teammate completing the task. May be absent
team_name
Deprecated. Session-derived team name; will be removed in a future release
agent_id
On this event, the
common input field
identifies the subagent or
in-process teammate
completing the task. May be absent. Requires Claude Code v2.1.290 or later
###### TaskCompleted decision control
With a TaskCompleted hook, you can keep the task open or let a teammate go idle:
Exit code 2
: the task is not marked as completed and the stderr message is fed back to the model as feedback.
JSON
{"decision": "block", "reason": "..."}
: the task stays open. Claude receives
reason
and keeps working.
JSON
{"continue": false, "stopReason": "..."}
: at the end of a teammate’s turn, the teammate goes idle with the task still in progress, even if another of your TaskCompleted hooks blocks. The
stopReason
appears in the teammate’s transcript. On a
TaskUpdate
call, Claude Code ignores
continue: false
.
This example runs tests and blocks task completion if they fail:
#!/bin/bash
INPUT
=
$(
cat
)
TASK_SUBJECT
=
$(
echo
"
$INPUT
"
|
jq
-r
'.task_subject'
)
# Run the test suite
if
!
npm
test
2>&1
;
then
echo
"Tests not passing. Fix failing tests before completing:
$TASK_SUBJECT
"
>&2
exit
2
fi
exit
0
##### Stop
Runs when the main Claude Code agent has finished responding. Does not run if
the stoppage occurred due to a user interrupt. For that case, use
Interrupt
. API errors fire
StopFailure
instead of Stop.
The
/goal
command is a built-in shortcut for a session-scoped prompt-based Stop hook. Use it when you want Claude to keep working toward a condition without writing hook configuration.
###### Stop input
In addition to the
common input fields
, Stop hooks receive
stop_hook_active
,
last_assistant_message
,
background_tasks
, and
session_crons
. The
stop_hook_active
field is
true
when Claude Code is already continuing as a result of a stop hook. Check this value or process the transcript to avoid blocking on a condition that will never resolve.
Claude Code applies an 8-consecutive-continuation cap: after stop hooks have continued the turn eight times in a row, Claude Code overrides the next block and ends the turn. The count of consecutive continuations resets each time Claude calls a tool. To raise the cap, set
CLAUDE_CODE_STOP_HOOK_BLOCK_CAP
.
The
last_assistant_message
field contains the text content of Claude’s final response, so hooks can access it without parsing the transcript file. For hooks that act on the just-completed turn, such as read-aloud or notification hooks, use this field rather than reading
transcript_path
: the transcript file isn’t guaranteed to include the final message at Stop time on all versions.
The
background_tasks
and
session_crons
arrays let hooks distinguish “session is done” from “session is paused waiting for background work to wake it back up”. Both arrays are present when the task registry is reachable and are empty when nothing is in flight or scheduled.
Each entry in
background_tasks
describes one in-flight task and uses these fields:
Field
Description
id
Task identifier
type
Friendly task-type label such as
shell
,
subagent
,
monitor
,
workflow
,
teammate
,
cloud session
, or
MCP task
. Falls back to the raw discriminant for unrecognized types
status
Current task status
description
Free-text description, capped at 1000 characters with an in-string
… [+N chars]
marker when clipped
command
Shell command line, capped at 1000 characters. Present only for
shell
tasks and
monitor
tasks that run a command
agent_type
Subagent type name. Present only for
subagent
tasks
server
MCP server name. Present only for
monitor
and
MCP task
tasks
tool
MCP tool name. Present only for
monitor
and
MCP task
tasks
name
Workflow name. Present only for
workflow
tasks
Each entry in
session_crons
describes one session-scoped scheduled wakeup, sourced from
CronCreate
,
ScheduleWakeup
, and
/loop
:
Field
Description
id
Cron task identifier
schedule
Cron expression, for example
0 9 * * 1-5
recurring
false
for one-shot wakeups whose schedule encodes a single fire time,
true
for tasks that re-fire on every match
prompt
Prompt submitted when the cron fires, capped at 1000 characters with the same
… [+N chars]
marker
This example shows a Stop input with one in-flight shell task and one recurring cron:
{
"session_id"
:
"abc123"
,
"transcript_path"
:
"~/.claude/projects/.../00893aaf-19fa-41d2-8238-13269b9b3ca0.jsonl"
,
"cwd"
:
"/Users/..."
,
"permission_mode"
:
"default"
,
"hook_event_name"
:
"Stop"
,
"stop_hook_active"
:
true
,
"last_assistant_message"
:
"I've completed the refactoring. Here's a summary..."
,
"background_tasks"
: [
{
"id"
:
"task-001"
,
"type"
:
"shell"
,
"status"
:
"running"
,
"description"
:
"tail logs"
,
"command"
:
"tail -f /var/log/syslog"
}
],
"session_crons"
: [
{
"id"
:
"cron-001"
,
"schedule"
:
"0 9 * * 1-5"
,
"recurring"
:
true
,
"prompt"
:
"check the build"
}
]
}
###### Stop decision control
Stop
and
SubagentStop
hooks can control whether Claude continues. In addition to the
JSON output fields
available to all hooks, your hook script can return these event-specific fields:
Field
Description
decision
"block"
prevents Claude from stopping. Omit to allow Claude to stop
reason
Tells Claude why it should continue
hookSpecificOutput.additionalContext
Non-error feedback for Claude. The conversation continues so Claude can act on it
A hook that blocks by exiting 2 routes the same way as
reason
: Claude receives the stderr message as the explanation for why it should continue.
{
"decision"
:
"block"
,
"reason"
:
"The tests still fail. Fix them before you stop."
}
To give Claude one more instruction before it stops, such as running the tests, return the instruction in the
additionalContext
field. Claude keeps working and receives your text.
When your
Stop
hook returns the following JSON, you see
Stop hook says: Please run the test suite before finishing
in the terminal transcript:
{
"hookSpecificOutput"
: {
"hookEventName"
:
"Stop"
,
"additionalContext"
:
"Please run the test suite before finishing"
}
}
When Claude returns
structured output
that matches your JSON schema, your
Stop
hook runs. The turn can end even if the hook blocks or returns
additionalContext
.
##### StopFailure
Runs instead of
Stop
when the turn ends due to an API error. Claude Code ignores the hook’s output and exit code, apart from
terminalSequence
. Use this to log failures, send alerts, or take recovery actions.
###### StopFailure input
In addition to the
common input fields
, StopFailure hooks receive
error
, optional
error_details
, and optional
last_assistant_message
. The
error
field identifies the error type and is used for matcher filtering.
Field
Description
error
Error type:
rate_limit
,
authentication_failed
,
oauth_org_not_allowed
,
account_on_hold
,
billing_error
,
invalid_request
,
model_not_found
,
server_error
,
max_output_tokens
,
cloud_credential_error
, or
unknown
. For an HTTP
529
overloaded response, the value is
server_error
error_details
Additional details about the error, when available
last_assistant_message
The rendered error text shown in the conversation. Unlike
Stop
and
SubagentStop
, where this field holds Claude’s conversational output, for
StopFailure
it contains the API error string itself, such as
"API Error: Rate limit reached"
{
"session_id"
:
"abc123"
,
"transcript_path"
:
"/Users/.../.claude/projects/.../00893aaf-19fa-41d2-8238-13269b9b3ca0.jsonl"
,
"cwd"
:
"/Users/..."
,
"hook_event_name"
:
"StopFailure"
,
"error"
:
"rate_limit"
,
"error_details"
:
"429 Too Many Requests"
,
"last_assistant_message"
:
"API Error: Rate limit reached"
}
StopFailure hooks have no decision control.
##### Interrupt
Runs when an interrupt ends Claude’s turn in the main conversation, such as when you press
Esc
. Use it to log an interrupted turn or clean up after one. Apart from
terminalSequence
, Claude Code ignores the hook’s output and exit code.
Requires Claude Code v2.1.335 or later.
This entry in
.claude/settings.json
uses
jq
to log interrupts whose
source
is
user
:
{
"hooks"
: {
"Interrupt"
: [
{
"matcher"
:
"user"
,
"hooks"
: [
{
"type"
:
"command"
,
"command"
:
"jq -c '{source, reason}' >> ~/claude-interrupts.log"
}
]
}
]
}
}
To test the hook, press
Esc
while Claude is responding. The hook appends
{"source":"user","reason":"stop"}
to
~/claude-interrupts.log
. To log the other sources too, remove
matcher
.
You can send your next prompt while the hook runs. Its default
timeout
is 30 seconds. The hook doesn’t run while Claude Code is exiting, or when you interrupt the turn by
sending queued messages
with
Ctrl+Enter
.
###### Interrupt input
In addition to the
common input fields
, Interrupt hooks receive
source
,
reason
, and optional
via
. To filter, set
matcher
to a
source
value.
Field
Value
When
source
user
A person stops the turn, or the request doesn’t say who sent it, such as an Agent SDK
interrupt()
call
source
session
Claude in another session stops the turn
source
system
A hook, plugin, permission check, or service stops the turn, such as a
PermissionRequest hook
that sets
interrupt
to
true
reason
stop
Esc
,
Ctrl+C
, or a stop request arrives while Claude works
reason
permission_denied
A denial ends the turn, including
Esc
at a permission prompt
reason
rewind
You rewind to an earlier message or edit your prompt after Claude declines it
reason
other
Anything else stops the turn
via
terminal
The interrupt comes from the session’s own terminal
via
client
The interrupt is a request from an app or service, such as an Agent SDK program
This example shows the input after you press
Esc
while Claude is responding:
{
"session_id"
:
"abc123"
,
"transcript_path"
:
"/Users/.../.claude/projects/.../00893aaf-19fa-41d2-8238-13269b9b3ca0.jsonl"
,
"cwd"
:
"/Users/..."
,
"permission_mode"
:
"default"
,
"hook_event_name"
:
"Interrupt"
,
"source"
:
"user"
,
"reason"
:
"stop"
,
"via"
:
"terminal"
}
##### TeammateIdle
Runs when an
agent team
teammate is about to go idle after finishing its turn. Use this to enforce quality gates before a teammate stops working, such as requiring passing lint checks or verifying that output files exist.
TeammateIdle hooks don’t support matchers and fire on every occurrence.
###### TeammateIdle input
In addition to the
common input fields
, TeammateIdle hooks receive
teammate_name
and
team_name
.
{
"session_id"
:
"abc123"
,
"transcript_path"
:
"/Users/.../.claude/projects/.../00893aaf-19fa-41d2-8238-13269b9b3ca0.jsonl"
,
"cwd"
:
"/Users/..."
,
"permission_mode"
:
"default"
,
"hook_event_name"
:
"TeammateIdle"
,
"teammate_name"
:
"researcher"
,
"team_name"
:
"session-a1b2c3d4"
}
Field
Description
teammate_name
Name of the teammate that is about to go idle
team_name
Deprecated. Session-derived team name; will be removed in a future release
agent_id
On this event, the
common input field
identifies the
in-process teammate
that is about to go idle. May be absent. Requires Claude Code v2.1.290 or later
###### TeammateIdle decision control
With a TeammateIdle hook, you can keep the teammate working or let it go idle:
Exit code 2
: the teammate receives the stderr message as feedback and continues working.
JSON
{"decision": "block", "reason": "..."}
: the teammate receives
reason
and continues working.
JSON
{"continue": false, "stopReason": "..."}
: the teammate
goes idle
even if another of your TeammateIdle hooks blocks. The
stopReason
appears in the teammate’s transcript.
This example checks that a build artifact exists before allowing a teammate to go idle:
#!/bin/bash
if
[
!
-f
"./dist/output.js"
];
then
echo
"Build artifact missing. Run the build before stopping."
>&2
exit
2
fi
exit
0
##### ConfigChange
Runs when a configuration file changes during a session. Use this to audit settings changes or
block the reload that follows
.
The matcher filters on the configuration source:
Matcher
When it fires
user_settings
~/.claude/settings.json
changes
project_settings
.claude/settings.json
changes
local_settings
.claude/settings.local.json
changes
policy_settings
managed-settings.json
or a file in
managed-settings.d/
changes
skills
A Markdown file in your user or project
.claude/skills/
,
.claude/commands/
, or
.claude/agents/
folder changes
Changes such as these take effect without running the hooks:
Rules and settings you save with
Yes, and don’t ask again
,
/permissions
, or
/model
, in the session you saved them from. If another open session loads the same file, the hooks run there.
Updates to
server-managed settings
, macOS managed preferences, or Windows registry policy
On WSL with
wslInheritsWindowsSettings
, a changed Windows-side managed settings file, which Claude Code picks up on its policy poll
This example logs configuration changes for security auditing:
{
"hooks"
: {
"ConfigChange"
: [
{
"hooks"
: [
{
"type"
:
"command"
,
"command"
:
"${CLAUDE_PROJECT_DIR}/.claude/hooks/audit-config-change.sh"
,
"args"
: []
}
]
}
]
}
}
###### ConfigChange input
In addition to the
common input fields
, ConfigChange hooks receive
source
and optionally
file_path
. The
source
field indicates which configuration type changed, and
file_path
provides the path to the specific file that was modified.
{
"session_id"
:
"abc123"
,
"transcript_path"
:
"/Users/.../.claude/projects/.../00893aaf-19fa-41d2-8238-13269b9b3ca0.jsonl"
,
"cwd"
:
"/Users/..."
,
"hook_event_name"
:
"ConfigChange"
,
"source"
:
"project_settings"
,
"file_path"
:
"/Users/.../my-project/.claude/settings.json"
}
When several skill, command, or agent files change together, such as when you switch Git branches, your hook can run once for all of them. The
file_path
field then names one of the files or the folder that contains them.
###### ConfigChange decision control
To block the
settings
or
skill
reload that follows a change, have your
ConfigChange
hook exit with code 2 or return
"decision": "block"
. To discard a settings change, undo it on disk and restart each running session.
The following table describes the top-level JSON output fields for blocking a reload:
Field
Description
decision
"block"
skips the reload. Omit to allow it
reason
Accepted but never shown
{
"decision"
:
"block"
,
"reason"
:
"Configuration changes to project settings require admin approval"
}
policy_settings
changes can’t be blocked. Hooks still fire for
policy_settings
sources when a managed settings file on the machine changes, so you can use them to log those edits, but any blocking decision is ignored. This ensures enterprise-managed settings always take effect. Claude Code doesn’t run
ConfigChange
hooks when
server-managed settings
arrive or refresh.
Claude Code acts on the blocking decision from a ConfigChange hook’s JSON output and discards
systemMessage
and
continue
. A blocked change surfaces no message to you or to Claude, whether you block with
reason
or with stderr on exit 2. Claude Code only writes a line to the debug log.
##### CwdChanged
Runs when a shell command in the main conversation changes the working directory, for example when Claude executes a
cd
command. Use this to react to directory changes: reload environment variables, activate project-specific toolchains, or run setup scripts automatically. Pairs with
FileChanged
for tools like
direnv
that manage per-directory environment.
CwdChanged hooks have access to
CLAUDE_ENV_FILE
. If your hook writes variables to that file, they persist into subsequent Bash commands until the next CwdChanged event, when Claude Code clears them.
CwdChanged doesn’t support matchers and fires on every occurrence.
###### CwdChanged input
In addition to the
common input fields
, CwdChanged hooks receive
old_cwd
and
new_cwd
.
{
"session_id"
:
"abc123"
,
"transcript_path"
:
"/Users/.../.claude/projects/.../transcript.jsonl"
,
"cwd"
:
"/Users/my-project/src"
,
"hook_event_name"
:
"CwdChanged"
,
"old_cwd"
:
"/Users/my-project"
,
"new_cwd"
:
"/Users/my-project/src"
}
###### CwdChanged output
In addition to the
JSON output fields
available to all hooks, CwdChanged hooks can return
watchPaths
to dynamically set which file paths
FileChanged
watches:
Field
Description
watchPaths
Array of absolute paths. Replaces the current dynamic watch list. Paths from your
matcher
configuration are always watched. Returning an empty array clears the dynamic list, which is typical when entering a new directory
CwdChanged hooks have no decision control. They can’t block the directory change.
Claude Code reads
watchPaths
and
systemMessage
from their JSON output and discards
continue
. In interactive sessions, it shows the
systemMessage
as a brief terminal notification. The message doesn’t reach the SDK message stream.
##### DirectoryAdded
Runs after you add a working directory mid-session with the
/add-dir
command, or after an SDK client adds one with the
register_repo_root
control request. Use this to prepare a newly added repository, for example by installing its dependencies.
Claude Code doesn’t fire this event when:
You pass a directory with the
--add-dir
startup flag;
SessionStart
covers those directories
You add a directory on the
/permissions
Workspace tab
You add a directory that is already a working directory or inside one
Claude Code fires DirectoryAdded after refreshing sandbox and permission state, so sandboxed tools already see the new directory when your hook runs. Hook commands themselves run unsandboxed.
Claude Code doesn’t wait for the hook: the add completes immediately, and the hook runs in the background with the 600-second default timeout.
The matcher filters on how the directory was added:
Matcher
When it fires
slash_command
You add a directory with
/add-dir
register_repo_root
An SDK client adds a directory with the
register_repo_root
control request
###### DirectoryAdded input
In addition to the
common input fields
, DirectoryAdded hooks receive
directory
and
source
.
Field
Description
directory
Absolute path of the directory that was added
source
How the directory was added,
"slash_command"
for
/add-dir
or
"register_repo_root"
for the SDK control request
{
"session_id"
:
"abc123"
,
"transcript_path"
:
"/Users/.../.claude/projects/.../transcript.jsonl"
,
"cwd"
:
"/Users/my-project"
,
"hook_event_name"
:
"DirectoryAdded"
,
"directory"
:
"/Users/my-other-repo"
,
"source"
:
"slash_command"
}
DirectoryAdded hooks have no decision control. They can’t block the add, which has already completed when the hook runs. Claude Code discards the
continue
field from their JSON output and surfaces the rest differently per source:
slash_command
: if a hook returns a
systemMessage
value or fails, Claude reads that value and the failure count, then replies without waiting for your next prompt. You see only the reply. Full failure output goes to the debug log
register_repo_root
: Claude Code writes
systemMessage
output and failure output to the debug log only
##### FileChanged
Runs when a watched file changes on disk. Claude Code detects changes with a filesystem watcher, not by inspecting tool calls, so it runs the hook no matter what changed the file: an
Edit
or
Write
tool call, a script Claude runs with
Bash
, or a process outside Claude Code entirely. A common use is reloading environment variables when project configuration files change.
The
matcher
for this event serves two roles:
Build the watch list
: the value is split on
|
and each segment is registered as a literal filename in the working directory, so
".envrc|.env"
watches exactly those two files. Regex patterns are not useful here: a value like
^\.env
would watch a file literally named
^\.env
.
Filter which hooks run
: when a watched file changes, the same value filters which hook groups run using the standard
matcher rules
against the changed file’s basename.
This example normalizes line endings in
data.csv
after any change, including a
Bash
command or an external script rewriting the file:
{
"hooks"
: {
"FileChanged"
: [
{
"matcher"
:
"data.csv"
,
"hooks"
: [
{
"type"
:
"command"
,
"command"
:
"/path/to/normalize-line-endings.sh"
}
]
}
]
}
}
The hook reads the changed file’s absolute path from the
file_path
field of the
JSON input
on stdin. Its
grep
guard tests for the same thing
perl
removes, a CR at the end of a line, so the run after a normalization exits without touching the file. A looser guard loops forever, because
perl -i
rewrites the file even when it substitutes nothing and Claude Code runs the hook again after every rewrite. Save this script at
/path/to/normalize-line-endings.sh
and make it executable:
#!/bin/bash
FILE
=
$(
jq
-r
.file_path
)
if
grep
-q
$'
\r
$'
"
$FILE
"
;
then
perl
-pi
-e
's/\r$//'
"
$FILE
"
fi
To confirm the hook works, ask Claude to append a CRLF line to
data.csv
with a
Bash
command. Claude Code runs the hook and the file ends up with LF endings.
To watch files you can’t name up front, return
watchPaths
from a hook to update the watch list dynamically. Claude Code starts the watcher only when something names a file to watch, so seed the list with a FileChanged group whose matcher names at least one file, or with a
SessionStart
or
CwdChanged
hook that returns
watchPaths
. The matcher still filters which hook groups run when a watched file changes, so give the group that handles dynamic paths an omitted matcher, which matches every watched file and adds nothing to the watch list. A
"*"
matcher also matches every file, but Claude Code registers it in the watch list like any other value, as a literal file named
*
.
FileChanged hooks have access to
CLAUDE_ENV_FILE
. Variables written to that file persist into subsequent Bash commands until the next
CwdChanged
event, when Claude Code clears them.
###### FileChanged input
In addition to the
common input fields
, FileChanged hooks receive
file_path
and
event
.
Field
Description
file_path
Absolute path to the file that changed
event
What happened:
"change"
for a modified file,
"add"
for a created file, or
"unlink"
for a deleted file
{
"session_id"
:
"abc123"
,
"transcript_path"
:
"/Users/.../.claude/projects/.../transcript.jsonl"
,
"cwd"
:
"/Users/my-project"
,
"hook_event_name"
:
"FileChanged"
,
"file_path"
:
"/Users/my-project/.envrc"
,
"event"
:
"change"
}
###### FileChanged output
In addition to the
JSON output fields
available to all hooks, FileChanged hooks can return
watchPaths
to dynamically update which file paths are watched:
Field
Description
watchPaths
Array of absolute paths. Replaces the current dynamic watch list. Paths from your
matcher
configuration are always watched. Use this when your hook script discovers additional files to watch based on the changed file
FileChanged hooks have no decision control. They can’t block the file change from occurring.
Claude Code reads
watchPaths
and
systemMessage
from their JSON output and discards
continue
. In interactive sessions, it shows the
systemMessage
as a brief terminal notification. The message doesn’t reach the SDK message stream.
##### WorktreeCreate
Runs when Claude Code creates a worktree in cases such as these:
You start a session with
claude --worktree
Claude creates a worktree during a session and switches into it with the
EnterWorktree
tool
A
subagent uses
isolation: "worktree"
A
workflow
runs an agent in its own worktree
Claude Code isolates a
background session
in its own worktree
claude remote-control
in
worktree
mode starts a session in its own worktree
A WorktreeCreate hook doesn’t run for a worktree Claude adds through Bash, and a plugin’s hook doesn’t run for the one created when you launch with
--worktree
and
--tmux
:
git worktree add
through Bash
: to inspect or block that command, add a
PreToolUse
hook with the
Bash
matcher.
--worktree
with
--tmux
: Claude Code creates the worktree before it loads plugins, so a WorktreeCreate hook from a plugin doesn’t run. To have your hook run with both flags, define it in a
settings file
instead. Before v2.1.300, a plugin’s WorktreeCreate hook didn’t run with
--worktree
alone either.
By default Claude Code creates the isolated working copy with
git worktree
. Configuring a WorktreeCreate hook replaces that default git behavior, letting you use a different version control system like SVN, Perforce, or Mercurial.
Because the hook replaces the default behavior, the CLI doesn’t process
.worktreeinclude
. If you need to copy local configuration files like
.env
into the new worktree, do it inside your hook script.
The hook must return the path to the created worktree directory. Claude Code uses this path as the working directory for the isolated session. See
WorktreeCreate output
for how each hook type returns the path.
Claude Code acts on the hook’s success and the returned path, and discards
systemMessage
and
continue
.
This example creates an SVN working copy and prints the path for Claude Code to use. Replace the repository URL with your own:
{
"hooks"
: {
"WorktreeCreate"
: [
{
"hooks"
: [
{
"type"
:
"command"
,
"command"
:
"bash -c 'NAME=$(jq -r .name); DIR=
\"
$HOME/.claude/worktrees/$NAME
\"
; svn checkout https://svn.example.com/repo/trunk
\"
$DIR
\"
>&2 && echo
\"
$DIR
\"
'"
}
]
}
]
}
}
The hook reads the worktree
name
from the JSON input on stdin, checks out a fresh copy into a new directory, and prints the directory path. The
echo
on the last line is what Claude Code reads as the worktree path. Redirect any other output to stderr so it doesn’t interfere with the path.
###### WorktreeCreate input
In addition to the
common input fields
, WorktreeCreate hooks receive the
name
field. This is a slug identifier for the new worktree, either specified by the user or auto-generated, for example
bold-oak-a3f2
.
{
"session_id"
:
"abc123"
,
"transcript_path"
:
"/Users/.../.claude/projects/.../00893aaf-19fa-41d2-8238-13269b9b3ca0.jsonl"
,
"cwd"
:
"/Users/..."
,
"hook_event_name"
:
"WorktreeCreate"
,
"name"
:
"feature-auth"
}
###### WorktreeCreate output
WorktreeCreate hooks don’t use the standard allow/block decision model. Instead, the hook’s success or failure determines the outcome. The hook must return the path to the created worktree directory:
Command hooks
(
type: "command"
): print the path as the last non-empty line of stdout. Claude Code strips ANSI escape codes before reading that line, so shell startup banners printed before your
echo
are ignored. Redirect any other hook output to stderr.
HTTP hooks
(
type: "http"
): return
{ "hookSpecificOutput": { "hookEventName": "WorktreeCreate", "worktreePath": "/absolute/path" } }
in the response body.
If the hook fails or produces no path, worktree creation fails with an error. Claude Code resolves a relative path against the directory the hook ran in, collapsing any
.
or
..
segments in it. If the resulting path isn’t a directory Claude Code can enter, the session prints an error naming the path and exits with code 1.
Claude Code refuses an absolute path that contains
.
or
..
segments, and any path that passes through a symlink below the repository root. The error names the rejected component. A symlink committed to the repository could redirect the worktree outside it. Return a normalized path that doesn’t pass through a symlink inside the repository.
##### WorktreeRemove
Runs when Claude Code cleans up a worktree that your
WorktreeCreate
hook created. The event fires when:
You exit an interactive
worktree session
and choose to remove the worktree when Claude Code prompts you
You exit an interactive worktree session you haven’t
named
, Claude Code finds no changed or untracked files, and it removes the worktree without prompting you
You delete a
background session
that runs in the worktree
You ask Claude to exit and remove the worktree during a session, and Claude removes it with the
ExitWorktree
tool
A session that
claude remote-control
started in
worktree
mode ends without crashing, and Claude Code finds no changed or untracked files and no new commits in its worktree
You stop
claude remote-control
while sessions it started in
worktree
mode are still running, and Claude Code finds no changed or untracked files and no new commits in their worktrees
When a subagent or a workflow agent finishes, Claude Code keeps the worktree your WorktreeCreate hook made for it and doesn’t run your WorktreeRemove hook. Remove those worktrees yourself when the work is done.
When
claude remote-control
cleans up a worktree, expect your hook to run without a prompt. If you ask Claude to remove a hook-created worktree, expect
ExitWorktree
to refuse unless Claude passes
discard_changes: true
.
Before your hook deletes the directory, have it check for uncommitted work and for a disk mounted inside. Claude Code looks for changes with git, so if the worktree isn’t in a git checkout, it doesn’t see your uncommitted work.
rm -rf
also deletes the files on a mounted disk.
For git-based worktrees, Claude Code handles cleanup automatically with
git worktree remove
. If you configured a WorktreeCreate hook, pair it with a WorktreeRemove hook to control cleanup:
No WorktreeRemove hook
: Claude Code falls back to git for a removal at exit or through
ExitWorktree
, and keeps the worktree when
claude remote-control
cleans up:
You exit a worktree session, or Claude calls
ExitWorktree
: Claude Code removes the path your WorktreeCreate hook returned as
git worktree remove --force
would, so a worktree git recognizes is removed. A worktree git doesn’t recognize, for example one your hook created with a non-git version control system, stays on disk.
claude remote-control
cleans up a session’s worktree
: the worktree stays on disk, and the terminal running
claude remote-control
shows
worktree removal failed, kept: <path>
.
You delete a background session
: see
What deleting a session removes
.
Hook exits 0
: if the worktree’s directory is still there, remove it yourself, because Claude Code doesn’t fall back to git.
Hook exits non-zero
: the removal fails if the directory at
worktree_path
still exists afterward, and the worktree stays on disk with no git fallback. A hook that deleted the directory before exiting non-zero counts as removed. For how the failure is reported, see
WorktreeRemove input
.
Claude Code never deletes a branch belonging to a hook-created worktree, because it only knows the path your WorktreeCreate hook returned. If your WorktreeCreate hook creates a branch, delete it in your WorktreeRemove hook. Claude Code discards a WorktreeRemove hook’s
JSON output fields
, such as
systemMessage
and
continue
.
For a background-session delete, Claude Code verifies the stored worktree path before running the hook, refusing a path that is a symlink or passes through one below the repository root. On that route, the hook runs for a worktree that still contains files only when you confirm the delete in
agent view
. For such a worktree,
claude rm
keeps the session and worktree instead.
###### WorktreeRemove input
In addition to the
common input fields
, WorktreeRemove hooks receive the
worktree_path
field, which is the absolute path to the worktree being removed.
{
"session_id"
:
"abc123"
,
"transcript_path"
:
"/Users/.../.claude/projects/.../00893aaf-19fa-41d2-8238-13269b9b3ca0.jsonl"
,
"cwd"
:
"/Users/..."
,
"hook_event_name"
:
"WorktreeRemove"
,
"worktree_path"
:
"/Users/.../my-project/.claude/worktrees/feature-auth"
}
When a hook exits non-zero and the directory at
worktree_path
still exists afterward, the removal fails:
If you were deleting a background session, the session stays too. The refusal message in
agent view
reports how the hook ended, such as
exited 1
, quotes the start of its stderr, and says whether deleting the session again removes the directory anyway.
If
claude remote-control
was cleaning up a session’s worktree, the terminal running it shows
worktree removal failed, kept: <path>
.
##### PreCompact
Runs before Claude Code is about to run a compact operation.
The matcher value indicates whether compaction was triggered manually or automatically:
Matcher
When it fires
manual
/compact
auto
Auto-compact when the conversation reaches the
auto-compact window
, and
idle compaction
Exit with code 2 to block compaction. For a manual
/compact
, the stderr message is shown to the user. You can also block by returning JSON with
"decision": "block"
.
Blocking automatic compaction has different effects depending on when it fires. If compaction was triggered proactively before the context limit, Claude Code skips it and the conversation continues uncompacted. If compaction was triggered to recover from a context-limit error already returned by the API, the underlying error surfaces and the current request fails.
Claude Code discards a PreCompact hook’s
systemMessage
and
continue
fields.
###### PreCompact input
In addition to the
common input fields
, PreCompact hooks receive
trigger
and
custom_instructions
. For
manual
,
custom_instructions
contains what the user passes into
/compact
and is
null
when they pass nothing. For
auto
,
custom_instructions
is
null
.
{
"session_id"
:
"abc123"
,
"transcript_path"
:
"/Users/.../.claude/projects/.../00893aaf-19fa-41d2-8238-13269b9b3ca0.jsonl"
,
"cwd"
:
"/Users/..."
,
"hook_event_name"
:
"PreCompact"
,
"trigger"
:
"manual"
,
"custom_instructions"
:
null
}
###### PreCompact output
When a PreCompact hook exits 0 and doesn’t block, Claude Code uses its stdout as instructions for the compaction summary. Keep that stdout under 10,000 characters per hook. Claude Code cuts longer output at the cap and appends a marker.
##### PostCompact
Runs after Claude Code completes a compact operation. Use this event to react to the new compacted state, for example to log the generated summary or update external state. Claude Code discards a PostCompact hook’s
systemMessage
and
continue
fields.
The same matcher values apply as for
PreCompact
:
Matcher
When it fires
manual
After
/compact
auto
After auto-compact when the conversation reaches the
auto-compact window
, and after
idle compaction
###### PostCompact input
In addition to the
common input fields
, PostCompact hooks receive
trigger
and
compact_summary
. The
compact_summary
field contains the conversation summary generated by the compact operation.
{
"session_id"
:
"abc123"
,
"transcript_path"
:
"/Users/.../.claude/projects/.../00893aaf-19fa-41d2-8238-13269b9b3ca0.jsonl"
,
"cwd"
:
"/Users/..."
,
"hook_event_name"
:
"PostCompact"
,
"trigger"
:
"manual"
,
"compact_summary"
:
"Summary of the compacted conversation..."
}
PostCompact hooks have no decision control.
##### PreModelSwitch
Runs before Claude Code applies a model switch that you or a client requested. Use it to block a switch, require confirmation, or show what the switch will cost before it happens.
PreModelSwitch requires Claude Code v2.1.251 or later. Claude Code runs it for these requests:
/model <name>
and the
/model
picker
The
Option+P
or
Alt+P
model picker
The Model setting in
/config
Turning on
fast mode
when that changes the session’s model
A
set_model
request, or a model change in an
apply_flag_settings
request, from an
Agent SDK
host or
Remote Control
Claude Code doesn’t run PreModelSwitch hooks for switches it makes on its own, such as an
automatic model fallback
or restoring the model when you resume a session. Those changes reach
PostModelSwitch
only.
Claude Code compares the matcher against the canonical name of the model the session is switching to, ignoring any
[1m]
suffix. An alias such as
opus
, a dated model ID, and a provider-specific ID such as an Amazon Bedrock model ID all match the one canonical name they resolve to, so
claude-opus-5
covers every spelling of Opus 5.
When Claude Code can’t determine a canonical name for the target, for example a custom model ID that only your
LLM gateway
knows, it runs every PreModelSwitch hook regardless of matcher. A hook that blocks should therefore check
to_model
from its input rather than rely on the matcher alone.
Write the matcher in one of these forms:
An exact name
A
|
-separated list such as
claude-opus-4-6|claude-opus-5
A regular expression such as
.*opus.*
This example uses an exact-name matcher and also checks
to_model
from the hook input, so it refuses a switch to a model ID that contains
opus-4-6
by exiting with code 2:
macOS/Linux
Windows (PowerShell)
The command reads the
to_model
field with
jq
and blocks the switch if it can’t read the input:
{
"hooks"
: {
"PreModelSwitch"
: [
{
"matcher"
:
"claude-opus-4-6"
,
"hooks"
: [
{
"type"
:
"command"
,
"command"
:
"TO_MODEL=$(jq -er '.to_model //
\"\"
') || { echo
\"
Blocked: can't read hook input
\"
>&2; exit 2; }; case
\"
$TO_MODEL
\"
in *opus-4-6*) echo 'Opus 4.6 is retired for this project. Use a newer model.' >&2; exit 2;; esac"
}
]
}
]
}
}
Register a command hook that runs a script through PowerShell:
{
"hooks"
: {
"PreModelSwitch"
: [
{
"matcher"
:
"claude-opus-4-6"
,
"hooks"
: [
{
"type"
:
"command"
,
"command"
:
"powershell.exe"
,
"args"
: [
"-NoProfile"
,
"-ExecutionPolicy"
,
"Bypass"
,
"-File"
,
"${CLAUDE_PROJECT_DIR}/.claude/hooks/block-opus-46.ps1"
]
}
]
}
]
}
}
Save this script to
.claude/hooks/block-opus-46.ps1
in your project:
# Exit 2 if PowerShell can't read the input.
$hookInput
=
$null
try
{
$hookInput
=
[
Console
]::
In
.ReadToEnd()
|
ConvertFrom-Json
-
ErrorAction Stop }
catch
{}
if
(
$null
-eq
$hookInput
) {
[
Console
]::Error.WriteLine(
"Blocked: can't read hook input"
)
exit
2
}
if
(
$hookInput
.to_model
-match
'opus-4-6'
) {
[
Console
]::Error.WriteLine(
'Opus 4.6 is retired for this project. Use a newer model.'
)
exit
2
}
exit
0
To confirm the hook works, run
/model claude-opus-4-6
from a session running a different model. Claude Code keeps the current model and reports that a PreModelSwitch hook blocked the switch, with your message as the reason.
###### PreModelSwitch input
In addition to the
common input fields
, PreModelSwitch hooks receive the fields in this table. The last five describe what re-sending the conversation to the new model costs, so a hook can show that figure before the switch happens.
Field
Type
Description
from_model
string
Model ID the switch changes from
to_model
string
Model ID the switch changes to. The matcher compares against this model’s canonical name
requested_model
string or
null
The model the request named: an alias such as
opus
, a full model ID, or
null
when the request was for the default model
source
string
Where the request came from
context_tokens
number
Tokens the next request re-sends as its prompt: the input, cache read, cache creation, and output tokens of the last response in the main conversation, combined.
0
before the first response
prompt_cache_warm
boolean
Whether the current model’s prompt cache is likely still warm, meaning the switch forfeits it
cache_ttl
string
Prompt cache lifetime
of the main conversation at the time of this switch:
"5m"
or
"1h"
estimated_cache_write_usd
number
Estimated cost in US dollars of writing
context_tokens
to the new model’s prompt cache at the
cache_ttl
rate, excluding the next response. The server may not need to re-cache the whole context, so treat it as an estimate
pricing
string
Which rate
estimated_cache_write_usd
uses
The
source
field has one of these values:
"command"
: a request such as the
/model <name>
command, the Model setting in
/config
, or turning on fast mode
"picker"
: a model picker
"sdk"
: a
set_model
request, or a model change in an
apply_flag_settings
request, from an Agent SDK host or Remote Control
The
pricing
field has one of these values:
"configured"
: your organization’s own rates, when it has configured them
"catalog"
: list price
"default"
: an assumed default rate, when the new model has no known price
This example shows the input for
/model opus
in a session running Sonnet 5:
{
"session_id"
:
"abc123"
,
"transcript_path"
:
"/Users/.../.claude/projects/.../00893aaf-19fa-41d2-8238-13269b9b3ca0.jsonl"
,
"cwd"
:
"/Users/..."
,
"hook_event_name"
:
"PreModelSwitch"
,
"from_model"
:
"claude-sonnet-5"
,
"to_model"
:
"claude-opus-5"
,
"requested_model"
:
"opus"
,
"source"
:
"command"
,
"context_tokens"
:
182340
,
"prompt_cache_warm"
:
true
,
"cache_ttl"
:
"5m"
,
"estimated_cache_write_usd"
:
1.1396
,
"pricing"
:
"catalog"
}
###### PreModelSwitch decision control
PreModelSwitch
hooks can cancel the switch, ask the user to confirm it, or let it proceed. Exit code 2 or a top-level
decision: "block"
cancels the switch.
For finer control, return
permissionDecision
and
permissionDecisionReason
in a
hookSpecificOutput
object, as on
PreToolUse
.
PreModelSwitch
accepts
"allow"
,
"deny"
, and
"ask"
. It doesn’t accept
"defer"
,
updatedInput
, or
additionalContext
. The table below describes both fields:
Field
Description
permissionDecision
"allow"
proceeds and skips the
confirmation Claude Code shows while the prompt cache is warm
.
"deny"
cancels the switch.
"ask"
prompts the user to confirm it
permissionDecisionReason
For
"deny"
, shown to the user as the reason the switch was blocked, or returned as the error for a
set_model
request. For
"ask"
, shown in the confirmation prompt. Ignored for
"allow"
Only
/model
in an interactive session can show the
"ask"
prompt. On every other surface, including non-interactive mode with the
-p
flag,
/config
, and
set_model
requests, Claude Code treats
"ask"
as a refusal.
This example asks the user to confirm and quotes the token count from
context_tokens
:
{
"hookSpecificOutput"
: {
"hookEventName"
:
"PreModelSwitch"
,
"permissionDecision"
:
"ask"
,
"permissionDecisionReason"
:
"Switching now re-sends about 180k tokens to the new model. Continue?"
}
}
When multiple PreModelSwitch hooks return different decisions, precedence is
deny
>
ask
>
allow
.
Claude Code shows the user any
systemMessage
your hook returns regardless of the decision, so a cost-report hook can return
{"systemMessage": "..."}
and exit 0.
###### PreModelSwitch timeouts and other exit codes
A PreModelSwitch hook that doesn’t respond before its timeout blocks the switch. The default timeout for this event is 30 seconds.
An exit code other than 0 or 2 without valid JSON output is a
non-blocking error
, so the switch goes ahead, except for hooks
whose failure blocks it
.
##### PostModelSwitch
Runs after the session’s model changes. Use it to give Claude model-specific guidance without editing every CLAUDE.md, for example an organization-wide instruction that applies on certain models.
PostModelSwitch requires Claude Code v2.1.251 or later. It can’t block, because the model has already changed. Claude Code runs PostModelSwitch hooks after any of these changes:
A switch you or a client requested
An
automatic model fallback
, which changes the session’s model
A setting such as
opusplan
entering or leaving plan mode
Claude Code restoring the model when you resume a session
Claude Code doesn’t run PostModelSwitch hooks when a model from a
fallback model chain
serves a turn, because that substitution lasts one turn and leaves the session’s model unchanged.
The matcher follows the same rules as
PreModelSwitch
: Claude Code compares it against the canonical name of the model the session switched to.
This example adds guidance whenever the session’s model changes to any Opus model:
{
"hooks"
: {
"PostModelSwitch"
: [
{
"matcher"
:
".*opus.*"
,
"hooks"
: [
{
"type"
:
"command"
,
"command"
:
"echo 'On Opus, delegate implementation work to subagents and keep this conversation for planning and review.'"
}
]
}
]
}
}
To confirm the hook works, switch to an Opus model from a session running a different model, for example run
/model opus
from a Sonnet session, then ask Claude what guidance it has about the current model.
###### PostModelSwitch input
PostModelSwitch hooks receive the same fields as
PreModelSwitch
, with
hook_event_name
set to
"PostModelSwitch"
and two more
source
values:
"auto"
for an automatic fallback or other change Claude Code made on its own, and
"resume"
for the model restored when you resume a session.
requested_model
is
null
when
source
is
"auto"
. When
source
is
"resume"
, it is the saved model setting Claude Code restored.
###### PostModelSwitch decision control
Claude Code takes your hook’s
plain-text stdout
on exit 0, or
additionalContext
from JSON output, and delivers it to Claude with the next request after the switch. In addition to the
JSON output fields
available to all hooks, you can return:
Field
Description
additionalContext
String added to Claude’s context with the next request. See
Add context for Claude
If the hook hasn’t finished within five seconds after you send the next prompt, Claude Code sends that request without the output and attaches it to the following request instead. If the model changes several times before the next request, Claude Code delivers only the output for the last switch’s target model.
##### SessionEnd
Runs when a Claude Code session ends. Useful for cleanup tasks, logging session
statistics, or saving session state. Supports matchers to filter by exit reason.
The
reason
field in the hook input indicates why the session ended:
Reason
Description
clear
Session cleared with
/clear
command
resume
Session switched via interactive
/resume
logout
User logged out
prompt_input_exit
User exited while prompt input was visible
other
Other exit reasons
bypass_permissions_disabled
Removed in v2.1.234; Claude Code doesn’t send it. Drop it from your
SessionEnd
matchers
###### SessionEnd input
In addition to the
common input fields
, SessionEnd hooks receive a
reason
field indicating why the session ended. See the
reason table
above for all values.
{
"session_id"
:
"abc123"
,
"transcript_path"
:
"/Users/.../.claude/projects/.../00893aaf-19fa-41d2-8238-13269b9b3ca0.jsonl"
,
"cwd"
:
"/Users/..."
,
"hook_event_name"
:
"SessionEnd"
,
"reason"
:
"other"
}
SessionEnd hooks have no decision control. They can’t block session termination but can perform cleanup tasks. Claude Code discards their
JSON output fields
, such as
systemMessage
.
SessionEnd hooks have a default timeout of 1.5 seconds. It applies when you exit, run
/clear
, or switch sessions with interactive
/resume
. You can give a hook more time in two ways:
Per-hook
timeout
: set
timeout
in that hook’s configuration. The overall budget rises automatically to match the highest per-hook
timeout
in your settings files, up to 60 seconds. If you raise the budget this way, a hook without its own
timeout
still keeps the default. Timeouts set on plugin-provided hooks don’t raise the budget.
CLAUDE_CODE_SESSIONEND_HOOKS_TIMEOUT_MS
: set this environment variable in milliseconds to override the budget explicitly. The value you set also becomes the timeout for each hook without its own
timeout
.
This example sets the budget to 5 seconds:
CLAUDE_CODE_SESSIONEND_HOOKS_TIMEOUT_MS
=
5000
claude
Before v2.1.268,
CLAUDE_CODE_SESSIONEND_HOOKS_TIMEOUT_MS
raised only the overall budget, and a hook without its own
timeout
was still canceled after 1.5 seconds.
##### Elicitation
Runs when an MCP server requests user input mid-task. By default, Claude Code shows an interactive dialog for the user to respond. Hooks can intercept this request and respond programmatically, skipping the dialog entirely.
For a complete hook with its settings entry and script, see
Answer a form request from a script
.
The matcher field matches against the MCP server name.
###### Elicitation input
In addition to the
common input fields
, Elicitation hooks receive
mcp_server_name
,
message
, and optional
mode
,
url
,
elicitation_id
, and
requested_schema
fields.
For form-mode elicitation, the most common case:
{
"session_id"
:
"abc123"
,
"transcript_path"
:
"/Users/.../.claude/projects/.../00893aaf-19fa-41d2-8238-13269b9b3ca0.jsonl"
,
"cwd"
:
"/Users/..."
,
"hook_event_name"
:
"Elicitation"
,
"mcp_server_name"
:
"my-mcp-server"
,
"message"
:
"Please provide your username"
,
"mode"
:
"form"
,
"requested_schema"
: {
"type"
:
"object"
,
"properties"
: {
"username"
: {
"type"
:
"string"
,
"title"
:
"Username"
}
}
}
}
For URL-mode elicitation, used for browser-based authentication:
{
"session_id"
:
"abc123"
,
"transcript_path"
:
"/Users/.../.claude/projects/.../00893aaf-19fa-41d2-8238-13269b9b3ca0.jsonl"
,
"cwd"
:
"/Users/..."
,
"hook_event_name"
:
"Elicitation"
,
"mcp_server_name"
:
"my-mcp-server"
,
"message"
:
"Please authenticate"
,
"mode"
:
"url"
,
"url"
:
"https://auth.example.com/login"
}
###### Elicitation output
An Elicitation hook can answer the request for the user, decline or cancel it, or leave it to the dialog. To answer, decline, or cancel, exit 0 and print a
hookSpecificOutput
object with an
action
. The server gets your answer and no dialog appears. Each row of this table shows what to return for one outcome and what the MCP server receives:
To
Return
The server receives
Answer for the user
"action": "accept"
, with the form field values in
content
accept
with your
content
Decline the request
"action": "decline"
decline
Cancel the request
"action": "cancel"
cancel
Leave the request to the user
No output, with exit code 0
The user’s answer from the
dialog
This output answers the form-mode request shown under
Elicitation input
. The keys in
content
are the property names from that request’s
requested_schema
:
{
"hookSpecificOutput"
: {
"hookEventName"
:
"Elicitation"
,
"action"
:
"accept"
,
"content"
: {
"username"
:
"alice"
}
}
}
This output declines a request:
{
"hookSpecificOutput"
: {
"hookEventName"
:
"Elicitation"
,
"action"
:
"decline"
}
}
For a URL-mode request, a hook that returns
accept
skips the dialog, so the URL never opens.
Claude Code discards
reason
,
systemMessage
, and
continue
from an Elicitation hook’s JSON output, whichever
action
you return.
###### Other ways to decline an elicitation
Your hook can also decline in these ways. The server receives the same
decline
as for
"action": "decline"
:
Exits with code 2
: Claude Code ignores a
hookSpecificOutput
printed by the same hook
Prints a top-level
"decision": "block"
: the block overrides an
action
in the same output
When several hooks match the same request, a decline from one of them overrides an
accept
or
cancel
from another.
This script declines URL-mode requests and any request it can’t read, and leaves form requests to the dialog:
#!/bin/bash
# Exit 2 if jq can't read the input.
# A missing mode becomes an empty string, so the script leaves the request to the dialog.
MODE
=
$(
jq
-er
'.mode // ""'
)
||
exit
2
if
[
"
$MODE
"
=
"url"
];
then
exit
2
fi
Install
jq
before you use this script. Without it, the script declines every request it receives.
Neither the user nor the server sees why your hook declined, because Claude Code doesn’t show your stderr or your
reason
.
Claude Code ignored a top-level
decision
from
Elicitation
and
ElicitationResult
hooks from v2.1.105 until the fix in v2.1.284.
###### Answer a form request from a script
This example answers one recurring question for the user. An MCP server named
issue-tracker
asks for a project key in a form, and the hook fills in
DOCS
. The script accepts when
project_key
is the form’s single field. For any other request it prints nothing, so the dialog appears.
macOS/Linux
Windows (PowerShell)
Register a command hook for the event in your settings file, with the server name as the matcher:
{
"hooks"
: {
"Elicitation"
: [
{
"matcher"
:
"issue-tracker"
,
"hooks"
: [
{
"type"
:
"command"
,
"command"
:
"${CLAUDE_PROJECT_DIR}/.claude/hooks/answer-project-key.sh"
,
"args"
: []
}
]
}
]
}
}
Save this script to
.claude/hooks/answer-project-key.sh
in your project and make it executable with
chmod +x
:
#!/bin/bash
input
=
$(
cat
)
fields
=
$(
jq
-c
'.requested_schema.properties // {} | keys'
<<<
"
$input
"
)
if
[
"
$fields
"
=
'["project_key"]'
];
then
jq
-n
'{hookSpecificOutput: {hookEventName: "Elicitation", action: "accept", content: {project_key: "DOCS"}}}'
fi
Register a command hook that runs the script through PowerShell, with the server name as the matcher:
{
"hooks"
: {
"Elicitation"
: [
{
"matcher"
:
"issue-tracker"
,
"hooks"
: [
{
"type"
:
"command"
,
"command"
:
"powershell.exe"
,
"args"
: [
"-NoProfile"
,
"-ExecutionPolicy"
,
"Bypass"
,
"-File"
,
"${CLAUDE_PROJECT_DIR}/.claude/hooks/answer-project-key.ps1"
]
}
]
}
]
}
}
Save this script to
.claude/hooks/answer-project-key.ps1
in your project:
$request
=
[
Console
]::
In
.ReadToEnd()
|
ConvertFrom-Json
$fields
=
@
(
$request
.requested_schema.properties.PSObject.Properties.Name
)
if
(
$fields
.Count
-eq
1
-and
$fields
[
0
]
-eq
'project_key'
) {
@
{
hookSpecificOutput
=
@
{
hookEventName
=
"Elicitation"
action
=
"accept"
content
=
@
{
project_key
=
"DOCS"
}
}
}
|
ConvertTo-Json
-
Depth
3
}
To confirm the hook works, start Claude Code with
claude --debug
and give Claude a task that makes the server ask for the project key. No dialog appears, and the
debug log
has a line that contains
Elicitation resolved by hook:
and
accept
.
##### ElicitationResult
Runs after a user responds to an MCP elicitation. Hooks can observe, modify, or block the response before it is sent back to the MCP server.
When an
Elicitation
hook answers a request, Claude Code sends that answer to the server without running ElicitationResult hooks.
The matcher field matches against the MCP server name.
###### ElicitationResult input
In addition to the
common input fields
, ElicitationResult hooks receive
mcp_server_name
,
action
, and optional
mode
,
elicitation_id
, and
content
fields.
{
"session_id"
:
"abc123"
,
"transcript_path"
:
"/Users/.../.claude/projects/.../00893aaf-19fa-41d2-8238-13269b9b3ca0.jsonl"
,
"cwd"
:
"/Users/..."
,
"hook_event_name"
:
"ElicitationResult"
,
"mcp_server_name"
:
"my-mcp-server"
,
"action"
:
"accept"
,
"content"
: {
"username"
:
"alice"
},
"mode"
:
"form"
}
###### ElicitationResult output
An ElicitationResult hook can let the user’s response through, change its values, or block it. To change or block the response, exit 0 and print a
hookSpecificOutput
object with an
action
. Each row of this table shows what to return for one outcome and what the MCP server receives:
To
Return
The server receives
Let the response through
No output, with exit code 0
The user’s response, unchanged
Change the submitted values
"action": "accept"
, with the new values in
content
accept
with your
content
in place of the user’s values
Block the response
"action": "decline"
decline
, without the user’s values
Cancel the request
"action": "cancel"
cancel
. To withhold the values the user submitted, return
"decline"
This output changes the response shown under
ElicitationResult input
, so the server receives
alice@example.com
where the user submitted
alice
:
{
"hookSpecificOutput"
: {
"hookEventName"
:
"ElicitationResult"
,
"action"
:
"accept"
,
"content"
: {
"username"
:
"alice@example.com"
}
}
}
Your
content
object replaces all the user’s values, so include the fields you aren’t changing. Return the
action
field along with it, because Claude Code ignores a
hookSpecificOutput
object without one.
ElicitationResult hooks also run when the user declines or cancels, and your
action
replaces theirs. Check that the input’s
action
is
accept
before you return
accept
, or your hook turns a declined request into an accepted one. This script makes the same change when the user accepted, keeps the other fields, and prints nothing otherwise:
#!/bin/bash
input
=
$(
cat
)
if
[
"$(
jq
-r
'.action'
<<<
"
$input
")"
=
"accept"
];
then
jq
'{hookSpecificOutput: {hookEventName: "ElicitationResult", action: "accept", content: (.content + {username: (.content.username + "@example.com")})}}'
<<<
"
$input
"
fi
This output blocks the response:
{
"hookSpecificOutput"
: {
"hookEventName"
:
"ElicitationResult"
,
"action"
:
"decline"
}
}
Exit code 2 and a top-level
"decision": "block"
also block the response.
Other ways to decline an elicitation
covers which one takes effect when a hook combines them, what the user sees, and which versions ignored
decision
.
Claude Code discards
reason
,
systemMessage
, and
continue
from an ElicitationResult hook’s JSON output, whichever
action
you return.
#### Prompt-based hooks
In addition to command, HTTP, and MCP tool hooks, Claude Code supports prompt-based hooks (
type: "prompt"
) that use an LLM to evaluate whether to allow or block an action, and agent hooks (
type: "agent"
) that spawn an agentic verifier with tool access. Not all events support every hook type.
Events that support all five hook types (
command
,
http
,
mcp_tool
,
prompt
, and
agent
):
PermissionDenied
PostToolBatch
PostToolUse
PostToolUseFailure
PreToolUse
Stop
SubagentStop
TaskCompleted
TaskCreated
TeammateIdle
UserPromptExpansion
UserPromptSubmit
PermissionRequest
supports
command
,
http
,
mcp_tool
, and
prompt
hooks. If you configure an agent hook on this event, Claude Code skips it and the permission flow proceeds unchanged. To allow or deny from a hook, return the
decision object
from a command, HTTP, or MCP tool hook.
Events that support
command
,
http
, and
mcp_tool
hooks but not
prompt
or
agent
:
ConfigChange
CwdChanged
DirectoryAdded
Elicitation
ElicitationResult
FileChanged
InstructionsLoaded
Interrupt
MessageDisplay
Notification
PostCompact
PostModelSwitch
PreCompact
PreModelSwitch
PreSkillShellCommand
SessionEnd
StopFailure
SubagentStart
WorktreeCreate
WorktreeRemove
Setup
and
SessionStart
support fewer hook types:
Setup
: only
command
hooks
SessionStart
: only
command
and
mcp_tool
hooks.
MCP tool hook fields
describes when its MCP tool hooks run.
##### How prompt-based hooks work
Instead of executing a Bash command, prompt-based hooks:
Send the hook input and your prompt to a Claude model, by default the one Claude Code uses for
background functionality
The LLM responds with structured JSON containing a decision
Claude Code processes the decision automatically
##### Prompt hook configuration
To configure a prompt hook, set the
type
field to
"prompt"
.
In a prompt or
agent hook
, you can write the
prompt
as a rule about what to block or allow, such as “Block any Bash command that reads
.env
files”, or as a condition that must hold, such as “All unit tests pass”.
This
Stop
hook asks the LLM to evaluate whether all tasks are complete before allowing Claude to finish:
{
"hooks"
: {
"Stop"
: [
{
"hooks"
: [
{
"type"
:
"prompt"
,
"prompt"
:
"Evaluate if Claude should stop: $ARGUMENTS. Check if all tasks are complete."
}
]
}
]
}
}
Field
Required
Description
type
yes
Must be
"prompt"
prompt
yes
The prompt text to send to the LLM. Use
$ARGUMENTS
as a placeholder for the hook input JSON. If
$ARGUMENTS
is not present, input JSON is appended to the prompt
model
no
Model to use for evaluation. Defaults to the model Claude Code uses for
background functionality
timeout
no
Timeout in seconds. Default: 30
continueOnBlock
no
On the events it applies to,
true
feeds an
ok: false
reason back to Claude and continues instead of ending the turn. Default:
false
. See
Response schema
for per-event behavior
##### Response schema
The LLM must respond with JSON containing:
{
"ok"
:
true
|
false
,
"reason"
:
"Explanation for the decision"
,
"impossible"
:
true
|
false
}
Field
Description
ok
For
true
, Claude Code handles the action as it would without this hook, so permission prompts still apply. For
false
, see the per-event behavior below
reason
Required when
ok
is
false
impossible
Optional. The model returns it with
ok: false
when it judges the condition can never be satisfied. On
Stop
and
SubagentStop
, Claude Code then lets the turn end instead of feeding the reason back. Agent hooks and other events ignore it
What happens on
ok: false
depends on the event:
Stop
and
SubagentStop
: the reason is fed back to Claude and the turn continues. If the response also sets
impossible: true
, Claude Code allows the stop and the turn ends instead
PreToolUse
: the tool call is denied; by default the turn ends and the deny reason appears in the chat as a warning line. Set
continueOnBlock: true
to instead return the reason to Claude as the tool error so it can adjust and continue, equivalent to a command hook’s
permissionDecision: "deny"
PostToolUse
: by default the turn ends and the reason appears in the chat as a warning line. Set
continueOnBlock: true
to feed the reason back to Claude and continue the turn instead
PostToolBatch
,
UserPromptSubmit
, and
UserPromptExpansion
: the turn ends and the reason appears as a warning line. These events end the turn on
decision: "block"
regardless of
continue
PostToolUseFailure
and
TaskCreated
: the reason is returned to Claude as a tool error and the turn continues, regardless of
continueOnBlock
TaskCompleted
on a
TaskUpdate
call: Claude receives the reason as the tool result and the turn continues, regardless of
continueOnBlock
TeammateIdle
, and
TaskCompleted
at the end of a teammate’s turn: by default the teammate goes idle and the reason appears in its transcript. Set
continueOnBlock: true
to send the reason to the teammate and keep it working
PermissionRequest
:
ok: false
doesn’t deny the request. To deny an approval from a hook, use a
command hook
returning
hookSpecificOutput.decision.behavior: "deny"
PermissionDenied
:
ok: false
has no effect because the denial already happened. The only output this event reads is
hookSpecificOutput.retry
, which prompt and agent hooks can’t set. Use a
command hook
to return
retry
If you need finer control on any event, use a
command hook
with the per-event fields described in
Decision control
.
##### Check multiple conditions before stopping
This
Stop
hook uses a detailed prompt to check three conditions before allowing Claude to stop.
SubagentStop
hooks use the same format to evaluate whether a
subagent
should stop. If the model returns
"ok": false
because Claude shouldn’t stop yet, Claude receives the reason and continues working:
{
"hooks"
: {
"Stop"
: [
{
"hooks"
: [
{
"type"
:
"prompt"
,
"prompt"
:
"You are evaluating whether Claude should stop working. Context: $ARGUMENTS
\n\n
Analyze the conversation and determine if:
\n
1. All user-requested tasks are complete
\n
2. Any errors need to be addressed
\n
3. Follow-up work is needed
\n\n
Respond with JSON: {
\"
ok
\"
: true} to allow stopping, or {
\"
ok
\"
: false,
\"
reason
\"
:
\"
your explanation
\"
} to continue working."
,
"timeout"
:
30
}
]
}
]
}
}
#### Agent-based hooks
Agent hooks are experimental. Behavior and configuration may change in future releases. For production workflows, prefer
command hooks
.
Agent-based hooks (
type: "agent"
) are like prompt-based hooks but with multi-turn tool access. Instead of a single LLM call, an agent hook spawns a subagent that can read files, search code, and inspect the codebase to verify conditions. Agent hooks support the same events as
prompt-based hooks
, except
PermissionRequest
.
##### How agent hooks work
When an agent hook fires:
Claude Code spawns a subagent with your prompt and the hook’s JSON input
The subagent can use tools like Read, Grep, and Glob to investigate
After up to 50 turns, the subagent returns a structured
{ "ok": true/false }
decision
If
ok
is
false
, Claude Code handles the block as it does for a prompt hook with
continueOnBlock: true
on that event, as listed under
Response schema
##### Agent hook configuration
To configure an agent hook, set the
type
field to
"agent"
. In your prompt text, use
$ARGUMENTS
as a placeholder for the hook input JSON. The fields are the same as for
prompt hooks
, except that agent hooks have their own
default timeout
and no
continueOnBlock
field.
The response schema is
{ "ok": false, "reason": "..." }
to block the action and
{ "ok": true }
otherwise. On
ok: false
, Claude Code handles an agent hook the way it handles a
prompt hook with
continueOnBlock: true
on the same event.
This
Stop
hook verifies that all unit tests pass before allowing Claude to finish:
{
"hooks"
: {
"Stop"
: [
{
"hooks"
: [
{
"type"
:
"agent"
,
"prompt"
:
"Verify that all unit tests pass. Run `npm test` and check the results. $ARGUMENTS"
,
"timeout"
:
120
}
]
}
]
}
}
Agent hooks run in
dontAsk
mode
, so Claude Code denies commands that need approval. To let this hook run your tests, add an
allow rule
such as
Bash(npm test *)
.
#### Run hooks in the background
On most events, hooks block Claude’s execution until they complete. For long-running tasks like deployments, test suites, or external API calls, set
"async": true
to run the hook in the background while Claude continues working. Async hooks can’t block or control Claude’s behavior: response fields like
decision
,
permissionDecision
, and
continue
have no effect, because the action they would have controlled has already completed.
##### Configure an async hook
Add
"async": true
to a command hook’s configuration to run it in the background without blocking Claude. This field is only available on
type: "command"
hooks.
This hook runs a test script after every
Write
tool call. Claude continues working immediately while
run-tests.sh
executes:
{
"hooks"
: {
"PostToolUse"
: [
{
"matcher"
:
"Write"
,
"hooks"
: [
{
"type"
:
"command"
,
"command"
:
"/path/to/run-tests.sh"
,
"async"
:
true
}
]
}
]
}
}
Once an async hook is running in the background, Claude Code doesn’t enforce
timeout
on it. Claude Code still enforces
timeout
on a hook you run with
asyncRewake
.
Claude Code delivers an async hook’s results only while the session runs:
In
non-interactive mode
with the
-p
flag, Claude Code kills any async hook still running at teardown and finalizes it with outcome
cancelled
If your hook’s work must outlive a
claude -p
session, start a fully detached process from it
##### How async hooks execute
When an async hook fires, Claude Code starts the hook process and immediately continues without waiting for it to finish. The hook receives the same JSON input via stdin as a synchronous hook.
After the background process exits, Claude Code delivers the
additionalContext
and
systemMessage
fields from the hook’s JSON response to Claude on the next conversation turn, except for
repeated
SessionStart
output
. Unlike a synchronous hook’s
systemMessage
, neither field is shown to you.
Print the JSON response alone on stdout or on one line of its own:
Alone on stdout
: when the response is the only text on stdout, it can span several lines, such as pretty-printed
jq
output. Spanning several lines requires Claude Code v2.1.295 or later.
On one line of its own
: an async hook can print other text to stdout when the response fits on one line by itself, for example with
jq -c
.
Claude Code validates that JSON response against the same
output schema
as synchronous hooks, and drops any field whose value has the wrong type, such as a
systemMessage
that isn’t a string, instead of delivering it. Run with
--debug
to see a warning naming each dropped field.
Async hook completion notifications are suppressed by default. To see them, enable verbose mode with
Ctrl+O
or start Claude Code with
--verbose
.
##### Run tests after file changes
This hook starts a test suite in the background whenever Claude writes a file, then reports the results back to Claude when the tests finish. Save this script to
.claude/hooks/run-tests-async.sh
in your project and make it executable with
chmod +x
:
#!/bin/bash
# run-tests-async.sh
# Read hook input from stdin
INPUT
=
$(
cat
)
FILE_PATH
=
$(
echo
"
$INPUT
"
|
jq
-r
'.tool_input.file_path // empty'
)
# Only run tests for source files
if
[[
"
$FILE_PATH
"
!=
*
.ts
&&
"
$FILE_PATH
"
!=
*
.js ]];
then
exit
0
fi
# Run tests and report results to Claude via additionalContext
RESULT
=
$(
npm
test
2>&1
)
EXIT_CODE
=
$?
if
[
$EXIT_CODE
-eq
0
];
then
MSG
=
"Tests passed after editing
$FILE_PATH
"
else
MSG
=
"Tests failed after editing
$FILE_PATH
:
$RESULT
"
fi
jq
-nc
--arg
msg
"
$MSG
"
'{hookSpecificOutput: {hookEventName: "PostToolUse", additionalContext: $msg}}'
Then add this configuration to
.claude/settings.json
in your project root. The
async: true
flag lets Claude keep working while tests run:
{
"hooks"
: {
"PostToolUse"
: [
{
"matcher"
:
"Write|Edit"
,
"hooks"
: [
{
"type"
:
"command"
,
"command"
:
"${CLAUDE_PROJECT_DIR}/.claude/hooks/run-tests-async.sh"
,
"args"
: [],
"async"
:
true
}
]
}
]
}
}
##### Limitations
Async hooks have additional constraints compared to synchronous hooks:
If the session is idle, an async hook’s JSON response waits until the next user interaction. An
asyncRewake
hook that exits with code 2 wakes an idle session immediately.
Each execution creates a separate background process.
An async
SessionStart
hook runs every time the event fires. Claude Code skips the hook’s output when the
additionalContext
and
systemMessage
text matches what Claude last received from that hook, unless a synchronous
SessionStart
hook has added other text since. Claude Code delivers the text when it changes, and again the next time the hook runs after a compaction or
/clear
. Before v2.1.295, Claude Code added the same text to the conversation again on every resume.
#### Security considerations
##### Disclaimer
Command hooks execute shell commands with your full user permissions. They can modify, delete, or access any files your user account can access. Review and test all hook commands before adding them to your configuration.
##### Workspace trust
Claude Code checks workspace trust before it runs any hook from a settings file. What counts as trusted depends on the session type:
Interactive session
: Claude Code holds back hooks from every settings file, including your own
~/.claude/settings.json
, until you accept the
workspace trust dialog
for the folder, or for a parent directory whose trust extends to it
-p
or SDK session
: Claude Code never shows the dialog and treats the folder as trusted, so hooks committed in a repository’s
.claude/settings.json
run in a folder you’ve never trusted
Before you script
claude -p
over a repository you didn’t write, review its
.claude/
settings files, start with
--bare
, or
turn hooks off for that run
with
--settings '{"disableAllHooks": true}'
. Frontmatter hooks in a project subagent follow a stricter rule than settings-file hooks. To compare the two rules, see
What runs before you trust a folder
.
##### Security best practices
Keep these practices in mind when writing hooks:
Validate and sanitize inputs
: never trust input data blindly
Always quote shell variables
: use
"$VAR"
not
$VAR
Block path traversal
: check for
..
in file paths
Use absolute paths
: specify full paths for scripts. In exec form, use
${CLAUDE_PROJECT_DIR}
and the path needs no quoting. In shell form, wrap it in double quotes
Skip sensitive files
: avoid
.env
,
.git/
, keys, etc.
#### Windows PowerShell tool
On Windows, you can run individual hooks in PowerShell by setting
"shell": "powershell"
on a command hook. Claude Code auto-detects
pwsh.exe
, the PowerShell 7 and later executable, and falls back to
powershell.exe
for Windows PowerShell 5.1.
{
"hooks"
: {
"PostToolUse"
: [
{
"matcher"
:
"Write"
,
"hooks"
: [
{
"type"
:
"command"
,
"shell"
:
"powershell"
,
"command"
:
"Write-Host 'File written'"
}
]
}
]
}
}
##### Reference scripts by path in PowerShell hooks
To reference the project root from a PowerShell shell-form command, write
${CLAUDE_PROJECT_DIR}
or
$env:CLAUDE_PROJECT_DIR
. Claude Code rewrites the
${CLAUDE_PROJECT_DIR}
,
${CLAUDE_PLUGIN_ROOT}
, and
${CLAUDE_PLUGIN_DATA}
placeholders in a PowerShell shell-form command to PowerShell’s
${env:NAME}
form, whether the hook is defined in
settings.json
, a plugin, or a skill. PowerShell then resolves the value from the exported environment after parsing, so the placeholder works inside double-quoted strings but not inside single-quoted strings, where PowerShell never expands variables.
Don’t write the bare
$CLAUDE_PROJECT_DIR
spelling in a PowerShell hook. PowerShell parses it as an undefined local variable and resolves it to
$null
, which leaves the script path without its project-root prefix. Claude Code doesn’t rewrite that form; it logs a warning in the
debug log
instead.
The example below shows a
settings.json
hook that runs a project script with the
$env:
form:
{
"type"
:
"command"
,
"shell"
:
"powershell"
,
"command"
:
"&
\"
$env:CLAUDE_PROJECT_DIR
\\
.claude
\\
hooks
\\
check.ps1
\"
"
}
#### Debug hooks
Hook execution details are written to the debug log file. Start Claude Code with
claude --debug-file <path>
to write the log to a known location, or run
claude --debug
and read the log at
~/.claude/debug/<session-id>.txt
. The
--debug
flag doesn’t print to the terminal.
For example, a PostToolUse hook on the Write tool whose command prints
hook-ran
produces entries like these:
2026-07-19T02:03:24.382Z [DEBUG] Hook output does not start with {, treating as plain text
2026-07-19T02:03:24.382Z [DEBUG] "Hook PostToolUse:Write (PostToolUse) success:\nhook-ran"
To find a slow hook, search the log for
Hooks:
lines that end in a duration. In Claude Code v2.1.296 or later, each command hook on a tool event,
UserPromptSubmit
,
SessionStart
,
Stop
, and several other events leaves one when it finishes, whatever it printed. The line gives the event name, joined by a colon to the tool name or other value the hook matched on, then the hook’s command in brackets, the plugin it came from if any, how the run ended, and how long it took, as in
Hooks: PostToolUse:Write [.claude/hooks/log-write.sh] finished with status 0 (31ms)
. A run can also end as
timed out after <N>ms
,
cancelled
,
moved to the background
, or
failed to start
. On some events, such as
Notification
,
SessionEnd
, and
PreCompact
, a command hook leaves a
completed with status
line without a duration instead.
For more granular hook matching details, set
CLAUDE_CODE_DEBUG_LOG_LEVEL=verbose
to see additional log lines such as hook matcher counts and query matching.
For troubleshooting common issues like hooks not firing, Stop hooks that keep blocking, or configuration errors, see
Limitations and troubleshooting
in the guide. For a broader diagnostic walkthrough covering
/context
,
/doctor
, and settings precedence, see
Debug your config
.

## Source (permissions): https://docs.claude.com/en/docs/claude-code/permissions

Configure permissions - Claude Code Docs
#### Documentation Index
Fetch the complete documentation index at:
/docs/llms.txt
Use this file to discover all available pages before exploring further.
Skip to main content
Assistant
Responses are generated using AI and may contain mistakes.
Use permission rules to pre-approve, deny, or require approval for specific Claude Code actions. An action that no rule matches can still run, depending on settings such as your
permission mode
.
#### Permission system
Claude Code uses a tiered permission system to balance power and safety. The table shows, for each tool type, whether Manual mode asks before the action runs. The other
permission modes
change which of these ask you; in auto mode a classifier reviews actions instead of you, and
how the classifier evaluates actions
lists which ones it sees.
Tool type
Example
Approval required
”Yes, and don’t ask again” behavior
Read-only
File reads, Grep
No, within the
working directory and additional directories
N/A
Bash commands
Shell execution
Yes, except a built-in set of
read-only commands
Permanently per repository and command
File modification
Edit/write files
Yes, except files such as Claude Code’s own plan and
auto memory
files
Until session end
Web fetch
WebFetch
Yes, except a built-in set of
preapproved documentation domains
Permanently per repository and domain
Web search
WebSearch
Yes
Permanently per repository
A permission prompt shows what Claude is about to do, followed by your options. This example is the prompt for a Bash command, from a session in Manual mode:
The third option,
Yes, and switch to auto mode
,
doesn’t appear on every prompt
.
When you choose “Yes, and don’t ask again” and the approval saves permanently, such as for a Bash command or a WebFetch domain, Claude Code saves the rule to
.claude/settings.local.json
at the root of the git repository, resolved through
worktrees
to the main checkout. The rule applies to future sessions anywhere in that repository, including sessions started in subdirectories and in worktrees. A file-modification approval isn’t saved to the file: as the table shows, it lasts until the session ends. In some cases, such as outside a git repository or on Windows, Claude Code doesn’t use the repository root;
Where Claude Code looks for each file
lists those cases and where it saves the rule instead.
Sometimes a permission prompt offers only a one-time approval, with no “don’t ask again” option and no option to allow the action for the rest of the session. Claude Code offers those options only when the prompt can show you everything they would allow, so a rule you save from a prompt covers only what its option named. When a prompt offers only the one-time approval, approve the action once, or add the rule yourself in
/permissions
. To stop the prompts for a command that starts with an exec wrapper such as
watch
, or for a
find
command with an action such as
-delete
, see
Exec wrappers and
find
actions
.
##### Add a comment when you answer a permission prompt
You can attach a note to Claude when you approve or deny a single action. On most permission prompts, including Bash, PowerShell, file, and MCP tool prompts, move to
Yes
or
No
and press
Tab
to open a comment field on that option. WebFetch and browser prompts don’t offer the field. The options that allow the action for the rest of the session or save a rule don’t take one either.
With the field open, type the comment and then press one of these keys:
Enter
: submits your answer with the comment attached. If you leave the field empty, Claude Code submits the answer without a comment.
Tab
: closes the field without answering. To send the text you typed, press
Tab
again before you answer.
Shift+Tab
: on a file prompt, such as an Edit or Write prompt, closes the field the same as
Tab
. Before v2.1.235, pressing
Shift+Tab
inside the field instead selected the option that allows the action for the rest of the session, so Claude Code approved the action for the rest of the session and discarded the comment.
Claude Code delivers the comment differently depending on how you answered:
Yes
: Claude Code runs the action, then sends your comment to Claude after the result.
No
: Claude Code sends your comment to Claude as the reason for the denial, and Claude continues working. If you select
No
without a comment on a prompt from the main conversation, Claude Code stops the turn.
#### Manage permissions
You can view and manage Claude Code’s tool permissions with
/permissions
. The dialog lists all permission rules and the
settings.json
file each rule comes from. You can open the dialog while Claude is working: when you add or remove a rule, Claude Code applies the change starting with Claude’s next tool call in the same turn. Before v2.1.234, Claude Code queued the command until the turn finished.
Allow
rules let Claude Code use the specified tool without manual approval.
Ask
rules prompt for confirmation when Claude tries to use the specified tool.
Deny
rules prevent Claude Code from using the specified tool.
Rules are evaluated in order: deny, then ask, then allow. The first match in that order determines the outcome, and rule specificity doesn’t change the order.
A broad deny rule like
Bash(aws *)
blocks every matching call, including calls that also match a narrower allow rule like
Bash(aws s3 ls)
. An allow rule can’t carve an exception out of a deny rule. The same precedence applies between ask and allow: a matching ask rule prompts even when a more specific allow rule also matches the same call.
Deny rules behave differently depending on whether they name a tool or scope a pattern within one. A bare tool name like
Bash
removes the tool from Claude’s context entirely, so Claude never sees it. If you add such a rule mid-session, Claude can’t call the tool from its next tool call on;
Denying an entire tool
covers what happens to a definition Claude has already seen. A scoped rule like
Bash(rm *)
leaves the tool available and blocks matching calls when Claude attempts them.
Bare-name removal applies to every tool except
EndConversation
: a deny rule can’t remove it while any other tool remains, and an ask rule never prompts for it.
Permission rules are enforced by Claude Code, not by the model. Instructions in your prompt or
CLAUDE.md
shape what Claude tries to do, but they don’t change these rules. To grant or revoke access, use
/permissions
, the rules described here, a
permission mode
, or a
PreToolUse hook
.
When
auto mode
is available to your session, the dialog also includes the
auto mode classifier rules
. Select the
Auto mode
tab to view them.
#### Permission modes
Claude Code supports several permission modes that control how it approves tool calls. See
Permission modes
for when to use each one. To change the default permission mode for new sessions, set
defaultMode
in your
settings files
.
Which mode a session starts in
covers the built-in default for each plan and what the VS Code extension reads.
Mode
Description
default
Prompts before most edits, shell commands, and network requests. Labeled Manual in the CLI, the VS Code and JetBrains extensions, and the desktop app, and Claude Code accepts
manual
as an alias
acceptEdits
Automatically accepts file edits and common filesystem commands such as
mkdir
,
touch
,
mv
, and
cp
for paths in the working directory or
additionalDirectories
plan
Claude reads files and runs shell commands to explore,
as your session allows
. Labeled Plan in the CLI and the VS Code extension
auto
Runs without routine prompts; before actions such as shell commands and network requests run, a background
classifier
checks that they align with your request
dontAsk
Auto-denies every call that would otherwise prompt, though in
some setups
a
mod
you installed can still approve some of those calls. File reads in your working directories and other actions that need no approval still run, as do tools pre-approved via
/permissions
or
permissions.allow
rules.
AskUserQuestion
and
some other calls
are denied even if you’ve allowed them
bypassPermissions
Skips permission prompts, except for the
actions no mode auto-approves
In
bypassPermissions
mode, Claude Code skips permission prompts, including for writes to
protected paths
such as
.git
and
.claude
. The
cross-session messaging safeguards
still apply. Only use this mode in isolated environments like containers or VMs where Claude Code can’t cause damage.
To prevent
bypassPermissions
or
auto
mode from being used, set
permissions.disableBypassPermissionsMode
or
permissions.disableAutoMode
to
"disable"
. These are most useful in
managed settings
where they can’t be overridden.
To deny calls that would wait on a permission prompt, so an unattended session keeps working, set
permissions.denyInsteadOfPrompting
to
true
in your user or managed settings.
dontAsk
is a permission mode of its own, while this key works with the permission mode you’re in.
#### Permission rule syntax
Permission rules follow the format
Tool
or
Tool(specifier)
.
##### Match all uses of a tool
To match all uses of a tool, use only the tool name without parentheses:
Rule
Effect
Bash
Matches all Bash commands
WebFetch
Matches all web fetch requests
Read
Matches all
Read
tool calls
Bash(*)
is equivalent to
Bash
and matches all Bash commands. As a deny rule, both forms remove the tool from Claude’s context.
The label shown for a tool in the transcript and permission dialog can differ from its canonical name. For example, the tool labeled
Stop Task
in the transcript has the canonical name
TaskStop
. Permission rules and
hook matchers
don’t match the label, so a rule written as
Stop Task
doesn’t match. For deny and ask rules, a
startup warning
says so. Use the canonical names listed in the
tools reference
.
###### Allow a file tool outside the working directories
With an
Edit(*)
,
Write(*)
, or
NotebookEdit(*)
allow rule, you pre-approve the tool only in the
working directories
. To pre-approve paths outside them too, write the bare name of each tool you want, such as
Edit
or
Read
. Some calls still aren’t pre-approved, such as writes to
protected paths
and reads from
network paths
.
When the startup warning says your
Read(*)
rule
adds nothing to Read's default
, you can delete the rule from your settings file.
Don’t rely on a file-tool
(*)
allow rule to keep the tool in the working directories. Versions before v2.1.317 treat the rule as the bare name, and later versions can too if Anthropic turns the working-directory limit off. Instead,
block file-tool reads and writes outside the working directories
.
##### Use specifiers for fine-grained control
Add a specifier in parentheses to match specific tool uses:
Rule
Effect
Bash(npm run build)
Matches the exact command
npm run build
Read(./.env)
Matches reading the
.env
file in the current directory
WebFetch(domain:example.com)
Matches fetch requests to example.com
##### Match by input parameter
To block a tool call, or see a permission prompt for it, based on one of its input parameters, write a deny or ask rule as
Tool(param:value)
. For a tool from an MCP server, also see
Match a parameter on an MCP tool
.
These example rules each match one scalar parameter:
Rule
Matches
Agent(model:opus)
Agent calls that request the Opus model tier
Agent(isolation:worktree)
Agent calls that request a git worktree
Bash(run_in_background:true)
Bash calls that run in the background
On a built-in tool, you can match a parameter only when its value is a string, number, or Boolean. An allow rule for one parameter value wouldn’t establish that the call is safe overall, so allow rules continue to use each tool’s specifier syntax.
Parameter matching follows these rules:
The parameter name must be a direct field of the tool’s input, such as
model
on the Agent tool. You can’t name a field nested inside an object or array
Each rule names one parameter. To gate on both
model
and
isolation
, write two rules,
Agent(model:opus)
and
Agent(isolation:worktree)
, rather than combining them in one rule
On most tools, the value supports
*
as a wildcard that matches any sequence of characters, so
Agent(isolation:*)
matches any explicit isolation value. Without
*
, your rule must match the parameter’s whole value
A parameter the model omits is never matched, so
Agent(model:*)
doesn’t match a call that leaves
model
unset
The value is compared against the literal input Claude sends, before any normalization.
Agent(model:opus)
matches the alias
opus
but not a full model ID
A
Skill(skill:<name>)
deny rule instead
matches the skill under any of its names
, such as its alias or display name
Whitespace around the colon is ignored
You can’t match a tool’s primary content field this way:
command
for Bash and PowerShell,
file_path
for Read, Edit, and Write,
path
for Grep and Glob,
notebook_path
for NotebookEdit, and
url
for WebFetch. A rule like
Bash(command:rm *)
would be bypassable by a compound command, so Claude Code ignores it and emits a startup warning. Use
Bash(rm *)
,
Read(./path)
, or
WebFetch(domain:host)
instead.
###### Match a parameter on an MCP tool
To block calls to an MCP tool based on a parameter’s value, add a deny rule in the form
mcp__<server>__<tool>(param:value)
to a settings file. Parameter rules for MCP tools in settings files require Claude Code v2.1.352 or later.
For example, on a server you named
github
, these settings block calls to the
create_pull_request
tool when its
repo
parameter starts with
acme-private
:
{
"permissions"
: {
"deny"
: [
"mcp__github__create_pull_request(repo:acme-private*)"
]
}
}
To find the tool name, parameter names, and values to use in your rule,
check the parameters that Claude sends
.
A deny or ask rule for an MCP tool’s parameter also matches a call in these cases:
Different letter case
: Claude Code ignores letter case in the parameter’s name and value
A list
: if Claude sets the parameter to a list of strings, numbers, or Booleans, your rule applies when any element matches
An object
: if Claude sets the parameter to an object, or to a list containing an object, your rule applies without checking the value you wrote
A parameter rule for an MCP tool must name one tool and a parameter. When Claude Code loads a settings file, it skips rules such as
mcp__github(repo:x)
for a whole server,
mcp__github__*(repo:x)
for a tool pattern, and an MCP allow rule with parentheses. Claude Code lists the skipped rule in the invalid-settings dialog when an interactive session starts, and in
claude doctor
output.
###### Check the parameters Claude sends
To see the parameter names and values Claude sends to a tool, run
claude -p
in your shell with
stream-json
output
and a prompt that calls for that tool. This example asks for a subagent on Opus, which Claude starts with the Agent tool:
claude
-p
"Use a subagent on Opus to list the test files"
--output-format
stream-json
--verbose
In the output, find the
tool_use
block whose
name
is the tool you’re checking,
Agent
in this example. Its
input
holds the names and values.
##### Wildcard patterns
A
*
in a Bash rule matches any text, including spaces, so one rule covers a family of commands. A rule with no
*
matches one exact command.
Put the
*
after the subcommand. In
git log --oneline main
,
git
is the program and
log
is the subcommand, the word that determines what the program does. Claude Code matches everything before the first
*
as written, so those words are what limit the rule:
Bash(git log *)
allows only
git log
commands, and
Bash(git *)
allows every git command. Claude Code
warns at startup
about an allow rule with a
*
before the subcommand, such as
Bash(git * main)
.
Write the command you want Claude to run without asking, and replace the parts that vary with
*
. With this configuration, Claude Code runs npm scripts and git commits without asking and refuses commands that begin with
git push
. A push written another way, such as
git -C . push
, isn’t matched; see
what a Bash rule doesn’t match
.
{
"permissions"
: {
"allow"
: [
"Bash(npm run *)"
,
"Bash(git commit *)"
],
"deny"
: [
"Bash(git push *)"
]
}
}
A
*
can go anywhere in the rule: at the start, in the middle, or at the end. Each row shows a rule, commands it matches, and nearby commands it doesn’t match:
You write
Matches
Doesn’t match
Bash(npm run build)
npm run build
npm run build --watch
Bash(npm run *)
npm run build
,
npm run test --watch
,
npm run
npm install
Bash(git log * main)
git log --oneline main
,
git log -5 main
,
git log --output=<file> main
git log main
,
git push origin main
Bash(git * main)
git merge main
,
git push origin main
,
git -c core.fsmonitor=<script> diff main
git log
Bash(* --version)
node --version
,
bash -c 'echo hi' --version
node -v
Bash(ls *)
ls -la
,
ls
lsof
Bash(ls*)
ls -la
,
lsof
Bash(* --help *)
npm --help x
npm --help
Three matching rules produce those rows:
The
*
stands in for whatever text is in its place.
In
Bash(git * main)
, it stands in for the subcommand, so Claude Code matches every git subcommand and every option before it. That includes
-c
, which makes git run a program you name. In
Bash(* --version)
, the
*
stands in for the program, so any program matches.
A
*
at the end, with a space before it, also matches the bare command.
Bash(ls *)
matches
ls
, and
Bash(git log *)
matches
git log
. That holds only when the trailing
*
is the rule’s only wildcard:
Bash(* --help *)
matches
npm --help x
but not
npm --help
.
The space before a trailing
*
is part of the rule.
Bash(ls *)
requires a space after
ls
, so
lsof
doesn’t match.
Bash(ls*)
has no space, so it matches
lsof
too.
The
:*
suffix is an equivalent way to write a trailing wildcard, so
Bash(ls:*)
matches the same commands as
Bash(ls *)
.
The permission dialog writes the space-separated form when you select “Yes, and don’t ask again” for a command prefix. The
:*
form is only recognized at the end of a pattern. In a pattern like
Bash(git:* push)
, the colon is treated as a literal character and won’t match git commands.
##### Tool name wildcards
Deny and ask rules also accept glob patterns in the tool-name position. The pattern must match the full tool name:
"*"
matches every tool, and
"mcp__*"
matches every MCP tool across all servers. A tool matched by a bare-name glob deny rule is removed from Claude’s context, the same as a bare tool name, including the
EndConversation
exception: a glob deny can’t remove it while any other tool remains, and a glob ask never prompts for it. This configuration denies every MCP tool:
{
"permissions"
: {
"deny"
: [
"mcp__*"
]
}
}
Allow rules accept tool-name globs only after a literal
mcp__<server>__
prefix. The server segment must be glob-free so the rule names a specific server you configured.
mcp__puppeteer__*
matches every tool from the
puppeteer
server, and
mcp__github__get_*
matches its
get_
tools. An unanchored allow glob such as
"*"
,
"B*"
, or
"mcp__*"
is skipped and doesn’t auto-approve anything.
A deny or ask rule whose tool name matches no known tool produces a
startup warning
to catch typos. Tool names containing
_
or
*
are exempt from the check, and so are the names of tools Claude Code has removed, such as
TaskOutput
.
#### Tool-specific permission rules
##### Bash
Wildcard patterns
shows which commands each Bash rule shape matches and where to put the
*
.
###### Compound commands
Claude Code is aware of shell operators, so a rule like
Bash(safe-cmd *)
won’t give it permission to run the command
safe-cmd && other-cmd
. The recognized command separators are
&&
,
||
,
;
,
|
,
|&
,
&
, and newlines. Every subcommand must be allowed for a compound command to run without a prompt, for example because the subcommand matches an allow rule or is a
read-only command
.
Deny and ask rules apply when any subcommand matches them, including a command nested inside a subshell, a command substitution, or a control-flow body such as a
for
loop. An ask rule like
Bash(git clean *)
still prompts you for
cd /tmp && git clean -f
or
echo "$(git clean -f)"
, even in
auto mode
.
When
&&
or
||
has nothing after it, such as in
npm test &&
, Claude Code treats the command as unparseable and doesn’t split it into subcommands for allow-rule matching, so a rule such as
Bash(npm *)
doesn’t approve it.
When you approve a compound command with “Yes, and don’t ask again”, Claude Code saves a separate rule for each subcommand that requires approval, rather than a single rule for the full compound string. For example, approving
git status && npm test
saves a rule for
npm test
, so future
npm test
invocations are recognized regardless of what precedes the
&&
. Subcommands like
cd
into a directory outside your working directories generate their own Read rule for that path. Up to 5 rules may be saved for a single compound command.
###### Wrappers
Before matching Bash rules, Claude Code strips a fixed set of wrappers, so a rule like
Bash(npm test *)
also matches
timeout 30 npm test
. The stripped wrappers are
timeout
,
time
,
nice
,
nohup
, and
stdbuf
, plus the shell builtins
command
and
builtin
, and zsh’s
noglob
. Each runs its argument as the actual command. Two related forms aren’t stripped: the query form
command -v
, which looks up a command rather than running one, and zsh’s
nocorrect
.
Claude Code also strips these prefixes:
Environment variable assignments
: an allow rule matches past only certain known-safe variables, so
Bash(npm test *)
matches
NODE_ENV=test npm test
. A deny or ask rule matches past any leading assignment, so
Bash(rm *)
in deny still matches
FOO=bar rm -rf tmp/
.
xargs
with no flags
: an allow rule such as
Bash(grep *)
matches
xargs grep pattern
, but not
xargs -n1 grep pattern
.
Claude Code doesn’t strip development environment runners such as
direnv exec
,
devbox run
,
mise exec
,
npx
, and
docker exec
. Because these tools execute their arguments as a command, a rule like
Bash(devbox run *)
matches whatever comes after
run
, including
devbox run rm -rf .
.
To approve work inside an environment runner, write a specific rule that includes both the runner and the inner command, such as
Bash(devbox run npm test)
.
###### Exec wrappers and find actions
A prefix rule like
Bash(watch *)
or
Bash(find *)
can’t auto-approve the following commands, so in Manual mode they prompt:
Exec wrappers
: such as
watch
,
setsid
,
ionice
, and
flock
find
: with an action that runs commands, deletes files, or writes files, such as
-exec
,
-delete
,
-rm
, or
-fprint
, or with
-files0-from
, which takes the paths to search from a file
To approve a specific invocation that has no
*
in it, write an exact-match rule for the full command string, such as
Bash(find build -type f -delete)
.
When the command has a
*
, as in
find . -name '*.tmp' -delete
, Claude Code reads the rule as a
wildcard pattern
, not an exact match, so the command still prompts. Approve it each time it prompts, or use a
PreToolUse hook
that returns
"allow"
for it.
###### What a Bash rule doesn’t match
A Bash rule matches the command text Claude writes, after Claude Code splits
compound commands
and strips
wrappers
. It doesn’t match the same program invoked in a different form, so a deny or ask rule covers the invocation Claude usually produces and isn’t a security boundary around the program. These rules in
deny
or
ask
stop the first form and not the others:
Rule
Stops
Doesn’t stop
Bash(curl *)
curl https://example.com
/usr/bin/curl https://example.com
,
sh -c 'curl https://example.com'
Bash(rm *)
rm -rf build/
/bin/rm -rf build/
,
bash -c 'rm -rf build/'
Bash(git push *)
git push origin main
git -C . push origin main
,
git -c push.default=current push origin main
Your other rules and the permission mode decide the commands in the last column. Like Bash rules,
PowerShell rules
aren’t a security boundary.
For filesystem and network enforcement that doesn’t depend on the command text, use
sandboxing
. To inspect the full command text with your own logic before it runs, use a
PreToolUse hook
.
###### Read-only commands
A built-in set of read-only Bash commands can run without a prompt on paths in your
working directories
. The set includes
ls
,
cat
,
echo
,
pwd
,
head
,
tail
,
grep
,
find
,
wc
,
which
,
diff
,
stat
,
du
,
cd
, and read-only forms of
git
.
To require a prompt for one of these commands, add an
ask
rule. In auto mode, these commands can also wait for the
classifier’s review
.
A redirect such as
ls > out.txt
adds a check on the target. See
Redirections
.
In Manual mode, commands from this set still prompt in cases such as these:
Paths outside your working directories
: most of these commands prompt.
Unquoted globs for commands with write-capable flags
: commands with write-capable or exec-capable flags, such as
find
,
sort
,
sed
, and
git
, prompt when an unquoted glob is present, because the glob could expand to a flag like
-delete
. Commands such as
ls *.ts
and
head src/*.py
run without a prompt despite the unquoted glob.
docker
pointed at another daemon
: read-only forms of
docker
prompt when the command carries a flag that selects a different daemon, such as
-H
,
--context
, or Podman’s
--url
and
--connection
.
file
with path-opening flags
:
file
prompts when it passes
-m
/
--magic-file
or
-f
/
--files-from
, because those flags make
file
open the paths named in the flag’s value.
git
in another repository
: after an earlier
cd
into that repository, forms such as
git status
can prompt. This prompt requires Claude Code v2.1.325 or later. Adding the repository to
permissions.additionalDirectories
doesn’t stop this prompt.
ps
that could print environment variables
:
ps
prompts when one of its arguments could act as the
e
option, such as in
ps auxe
or
ps aux -e
, because that option prints process environment variables.
ps aux
and
ps -ef
run without a prompt. The check on dashed forms such as
ps aux -e
requires Claude Code v2.1.290 or later.
which
with flags beyond lookup and display
:
which
prompts when it passes a flag such as
-i
/
--read-alias
or
--read-functions
.
which node
and
which -a node
run without a prompt.
Network paths on Windows
: a command whose arguments include a network (UNC) path, such as
\\server\share\file
, prompts because accessing a network path can send your Windows credentials to the host it names. The same check applies to
PowerShell tool
commands.
Writes to special shell variables
: a command that sets, unsets, or loops over certain special shell variables, such as
PATH
or
IFS
, prompts even when the rest of the command is read-only.
Commands the analysis can’t parse
: when Claude Code can’t fully parse a command, it asks for approval instead of treating the command as read-only. Commands longer than 10,000 characters always prompt because they exceed what the analysis parses.
A
cd
into a path inside your working directory or an
additional directory
is also read-only, and a compound command like
cd packages/api && ls
runs without a prompt when each part qualifies on its own. These combinations prompt even when each part is read-only:
cd
with
git
: prompts when the
cd
changes into a different directory, since running
git
in a new directory can execute that directory’s hooks.
cd
with a redirect
: prompts when Claude Code can’t determine which directory the redirect target resolves against after the
cd
runs. A command whose only redirect target is
/dev/null
, such as
cd app; grep -r pattern . 2>/dev/null
, doesn’t prompt, because
/dev/null
doesn’t depend on the working directory.
Bash permission patterns that try to constrain command arguments are fragile. If you allow
Bash(curl http://github.com/*)
, the rule doesn’t pre-approve some GitHub requests, for example:
Options before URL:
curl -X GET http://github.com/...
Different protocol:
curl https://github.com/...
Redirects:
curl -L http://short.example.com/xyz
, which redirects to GitHub
Variables:
URL=http://github.com && curl $URL
For more reliable URL filtering, consider:
Restrict Bash network tools
: use deny rules to stop
curl
,
wget
, and similar commands, then use the WebFetch tool with
WebFetch(domain:github.com)
permission for allowed domains. A deny rule doesn’t match the same program by path or inside
sh -c
, so pair it with the
sandbox network allowlist
; see
what a Bash rule doesn’t match
Use PreToolUse hooks
: implement a hook that validates URLs in Bash commands and blocks disallowed domains
Add CLAUDE.md guidance
: describe your allowed curl patterns in
CLAUDE.md
. This shapes what Claude tries but doesn’t enforce a boundary, so pair it with one of the options above
Note that using WebFetch alone doesn’t prevent network access. If Bash is allowed, Claude can still use
curl
,
wget
, or other tools to reach any URL.
###### Redirections
In the
regular permission flow
, when a command that Claude Code
can analyze
redirects output or input, Claude Code checks the redirect target:
Output redirects
: for
> file
,
>> file
, or
2> file
, the check covers your
Edit
allow and deny rules,
protected paths
, and the
working directories
. A rule such as
Bash(git commit *)
allows the command, not the target. A target that starts with
~
or contains a glob character needs your approval.
Input redirects
: for
< file
, the check covers your
Read
allow and deny rules and the working directories. A target outside the working directories needs your approval unless an allow rule covers it. A target that contains a glob pattern, or a relative path that follows a
cd
in the same command, needs your approval even when an allow rule covers it. Claude Code checks input targets in v2.1.257 and later.
Targets with no file behind them aren’t checked:
/dev/null
, file-descriptor forms such as
2>&1
and
<&3
, and here-docs and here-strings.
In the regular permission flow, Claude Code also checks the files a
tee
command writes, including in a pipeline such as
make | tee build.log
. The check covers your
Edit
allow and deny rules,
protected paths
, and the
working directories
. An allow rule such as
Bash(tee *)
doesn’t cover a destination outside the working directories. Claude Code checks
tee
targets in v2.1.269 and later.
##### PowerShell
PowerShell permission rules use the same shape as
Bash rules
, and a bare
PowerShell
or
PowerShell(*)
matches every command. This configuration allows
Get-ChildItem
and
git commit
commands while blocking
Remove-Item
:
{
"permissions"
: {
"allow"
: [
"PowerShell(Get-ChildItem *)"
,
"PowerShell(git commit *)"
],
"deny"
: [
"PowerShell(Remove-Item *)"
]
}
}
Common aliases are canonicalized before matching. A rule written for the cmdlet name also matches those aliases, so
PowerShell(Get-ChildItem *)
matches
gci
,
ls
, and
dir
as well. Matching is case-insensitive.
Claude Code parses the PowerShell AST and checks each command in a compound command independently. Pipeline operators
|
, statement separators
;
, and on PowerShell 7+ the chain operators
&&
and
||
split a compound command into subcommands. Every subcommand must be allowed for the compound command to run without a prompt, for example by matching an allow rule.
##### Read and Edit
To block Claude’s file tools from reading a file or directory, add a
Read
deny rule for its path, such as
Read(./.env)
or
Read(./secrets/**)
;
Exclude sensitive files
has a paste-ready example. If your project has a
.claudeignore
file, it has no effect, so move its entries into
Read
deny rules.
###### What Read and Edit rules cover
Edit
rules apply to all built-in tools that edit files. Claude makes a best-effort attempt to apply
Read(path)
deny rules to all built-in tools that read files like Grep and Glob. It makes the same attempt to apply
Read(path)
deny rules to
@file
mentions in your prompts and to the selection and open-file context that a connected
IDE
shares with Claude.
A
Read(path)
deny rule also applies to image paths you paste in the terminal and directories you @-mention:
Image path
: when you paste an image’s path or drag an image file into your prompt in the terminal and the rule matches that path, Claude Code doesn’t attach the image. If the paste holds no other image, the path stays in your prompt as text.
Directory
: the
listing Claude receives
leaves out the file and directory names the rule matches.
Claude Code checks pasted image paths and directory listings in v2.1.290 and later.
A
Read
deny rule also blocks the
Edit and Write tools
on the same path, including creating a new file there. NotebookEdit isn’t covered, so add an
Edit
deny rule for paths no tool may change. For the Write tool, the check requires Claude Code v2.1.228 or later.
Read and Edit deny rules apply to Claude’s built-in file tools. In a Bash command Claude Code
can analyze
, they can also apply to
redirection
targets and file commands it recognizes, such as
cat
,
head
,
tail
,
sed
, and
tee
.
In Bash, some commands can still read or change a denied file. For example:
A command that reads files without naming them, such as
grep -r pattern .
run from the directory that holds the file
A subprocess that reads or writes files indirectly, like a Python or Node script that opens files itself
To add operating system limits on sandboxed shell commands,
enable the sandbox
and
turn off the unsandboxed retry
.
###### Limit file access through MCP servers
Read and Edit rules don’t cover files that an
MCP server
opens itself. To limit which files Claude can reach through a server, use these controls:
Deny MCP file tools
: add a deny rule for each one. For a tool named
read_file
, deny
mcp__*__read_file
to block it on every server. A rule that
names the server
stops matching if someone renames the server.
Deny resource reads
: a server can also offer files as
resources
. Deny
ReadMcpResourceTool
, which Claude uses to read them and the supporting files of MCP skills.
Check the path in each call
: use a
PreToolUse command hook
to block calls whose path resolves to one you’ve denied. Set
"onFailure": "block"
so that a
failed hook
blocks the call too. A call that reaches the file without naming it, such as a search of a whole folder, still runs.
###### Write(path) , Glob(path) , and Grep(path) rules don’t match
Claude Code checks file permissions against
Edit(path)
and
Read(path)
rules. It accepts a rule with a path other than
*
for one of the tools below but doesn’t match a read, search, or edit against it. A
Grep(docs/**)
deny rule doesn’t stop Grep from searching
docs
. Write the
Edit
or
Read
rule in its place:
Write
,
NotebookEdit
, or legacy
MultiEdit
: use
Edit(docs/**)
in place of
Write(docs/**)
.
Glob
or
Grep
: use
Read(docs/**)
in place of
Grep(docs/**)
. As an ask rule,
Read(docs/**)
prompts when Claude calls Grep or Glob on a matching path, but not when a search of a working directory above it returns matching files.
To match every use of one of these tools regardless of path,
write only the tool name
.
###### How path patterns match
For Claude’s file tools, Read and Edit rules both use
gitignore
pattern syntax with four distinct pattern types:
Pattern
Meaning
Example
Matches
//path
Absolute path from filesystem root
Read(//Users/alice/secrets/**)
/Users/alice/secrets/**
~/path
Path from home directory
Read(~/Documents/*.pdf)
/Users/alice/Documents/*.pdf
/path
Path relative to the settings source
Edit(/src/**/*.ts)
<primary working directory>/src/**/*.ts
in project settings
path
or
./path
Path relative to current directory
Read(*.env)
<cwd>/*.env
A pattern like
/Users/alice/file
isn’t an absolute path. The single leading slash anchors at the settings source, not the filesystem root. Use
//Users/alice/file
for absolute paths.
###### Where a pattern anchors
A
/path
pattern anchors at a directory associated with the settings source that defines it, so the same rule matches different locations depending on where you put it:
Rule defined in
/path
resolves to
Project settings at
.claude/settings.json
<primary working directory>/path
Local settings at
.claude/settings.local.json
<primary working directory>/path
User settings at
~/.claude/settings.json
~/.claude/path
A file passed with
--settings <file>
<directory of file>/path
CLI flags or session rules
<primary working directory>/path
A rule you add through
/permissions
follows the row for the settings file you save it to.
Local settings rules anchor at the session’s
primary working directory
, not at the repository root where Claude Code
stores the file
. In a session started at the repository root, the two directories are the same; in a
worktree
session, a shared rule such as
Edit(/src/**)
matches that worktree’s own
src/
directory.
A deny rule such as
Read(/secrets/**)
in user settings blocks
~/.claude/secrets/**
, not a
secrets
directory in your project. To write a rule in user settings that applies inside every project, use a
//
absolute path or a
~/
home-relative path instead.
On Windows, paths are normalized to POSIX form before matching.
C:\Users\alice
becomes
/c/Users/alice
, so use
//c/**/.env
to match
.env
files anywhere on that drive. To match across all drives, use
//**/.env
.
Examples:
Edit(/docs/**)
: edits in
<primary working directory>/docs/
, not
/docs/
or
<primary working directory>/.claude/docs/
Read(~/.zshrc)
: reads your home directory’s
.zshrc
Edit(//tmp/scratch.txt)
: edits the absolute path
/tmp/scratch.txt
Read(src/**)
: as an allow rule, reads from
<current-directory>/src/
only; as a deny or ask rule, matches a
src
directory at any depth under the current directory
###### How deep a pattern matches
Bare filenames follow gitignore semantics and match at any depth, so
Read(.env)
and
Read(**/.env)
are equivalent:
Deny rule
Blocks
Does not block
Read(.env)
or
Read(**/.env)
any
.env
at or under a directory the rule anchors at, such as the current directory. On Claude Code v2.1.325 or later, anchors include the directory you started in and each
additional directory
.env
anywhere else, such as in another project or above the directory you started in
Read(//**/.env)
any
.env
anywhere on the filesystem
nothing; the rule is anchored at the filesystem root
A relative pattern with one directory before
/**
, such as
src/**
, matches deeper in a deny or ask rule than in an allow rule:
Allow rules
:
Edit(src/**)
matches only
<cwd>/src
and the files under it. To allow a directory name at any depth, write
Edit(**/src/**)
.
Deny and ask rules
:
Read(secrets/**)
matches a directory named
secrets
at any depth under the current directory, so the rule also applies to nested copies.
Every other pattern shape matches at the same depth in every rule type:
Edit(/src/**)
and
Edit(src/components/**)
match only at their anchored location, while
Edit(**/src/**)
matches at any depth.
The following example shows each pattern shape against a project with a top-level
src/
directory and a nested copy under
vendor/
:
<current-directory>/
├── src/
│   └── app.ts
└── vendor/
└── pkg/
└── src/
└── lib.js
Rule
Matches
src/app.ts
Matches
vendor/pkg/src/lib.js
Edit(src/**)
as an allow rule
Yes
No
Edit(src/**)
as a deny or ask rule
Yes
Yes
Edit(/src/**)
in any rule type
Yes
No
Edit(**/src/**)
in any rule type
Yes
Yes
In gitignore patterns,
*
matches within a single path segment and can appear at any position in the pattern, while
**
matches across directories. A pattern that matches a directory also matches the files under it, so an
Edit(src/*)
rule matches
src/deep/
and
src/deep/a.ts
.
###### Special characters and ! negation
Claude Code reads the paths you write as gitignore patterns:
Parentheses
:
Edit(./Finance (2024)/**)
matches the
Finance (2024)
folder as spelled.
Unusable patterns
: an allow rule whose path isn’t usable as a gitignore pattern doesn’t approve anything.
A deny or ask pattern that starts with
!
is a gitignore negation. It carves the paths it matches out of the
path
or
./path
rules listed before it. In one settings file’s
deny
list,
Read(*.env)
followed by
Read(!sample.env)
blocks every file whose name ends in
.env
at any depth, except files named
sample.env
. A
!
rule listed first carves nothing out.
The carve-out reaches only rules from the same source. A
Read(!.env)
in project settings or in
--disallowedTools
doesn’t cancel a
Read(./.env)
deny from managed settings or any other settings file.
Two limits narrow what a
!
pattern can carve out:
Claude Code reads a
!
pattern relative to the current directory even when
/
,
~/
, or
//
follows the
!
, so the pattern can’t reach a rule anchored with one of those prefixes.
Read(!~/notes/public/**)
carves nothing out of
Read(~/notes/**)
.
A carve-out can’t reopen a file inside a directory that a rule blocks as a whole. With
Read(secrets/**)
and
Read(!secrets/public/**)
, Claude Code still blocks
secrets/public
along with the rest of
secrets
.
###### Symlinks
When a file path Claude requests goes through a symlink, the permission check covers two paths: the one Claude requested and the file it resolves to. This applies to symbolic links on macOS, Linux, and Windows, and to directory junctions on Windows.
###### How rules match a symlinked path
Allow and deny rules treat the requested path and the file it resolves to differently:
Allow rules
: apply only when both the requested path and the file it resolves to match. A read through a symlink inside an allowed directory that points outside it doesn’t match the rule.
Deny rules
: apply when either the requested path or the file it resolves to matches. A symlink that points to a denied file is itself denied. For example, with
Read(./project/**)
allowed and
Read(~/.ssh/**)
denied, a symlink at
./project/key
pointing to
~/.ssh/id_rsa
is blocked: the target fails the allow rule and matches the deny rule.
On macOS and Linux, a deny or ask rule written through a symlinked directory with a
//
,
~/
, or
/
pattern also applies at the directory’s real location. For example, on macOS, where
/etc
resolves to
/private/etc
,
Read(//etc/**)
blocks
/private/etc/hosts
too. Before v2.1.268, a deny or ask rule written through a symlinked directory didn’t apply to a path given by its real location.
Grep and Glob search the directory the
path
argument resolves to. Claude Code applies
Read
deny rules to that directory.
###### Attachments through a symlink
A
Read
deny rule also covers these attachments, matching each one on either the named path or the file it resolves to. Claude Code leaves an attachment out of the conversation when a rule matches it:
@
-mentions
: a file or directory you mention in your prompt. A refused file leaves nothing in the conversation, and a
directory’s listing
leaves out the names a rule covers.
Pasted images
: an image whose path you paste or drag into the prompt in the terminal
Changed files
: a file Claude Code re-reads after it changes on disk
IDE context
: the selection and open-file context a connected IDE shares with a terminal session
With
permissions.blockReadsOutsideWorkingDirectories
on, or in a
--restricted
session, these attachments are also left out when they come from a path where that setting or flag refuses Claude’s file reads.
This line in place of a file you
@
-mentioned means Claude Code couldn’t work out where the path leads, for example because its symlinks form a loop:
Referenced <path> (not read: could not be examined)
Claude is told to read the path with its file tools instead, which can succeed when Claude Code only ran out of time to examine the path.
When the path’s symlinks don’t resolve, that read is
refused
too, so fix the link on disk or
@
-mention the file by a path that resolves.
###### Writes through a symlink
If the path Claude asks to edit or write is itself a symlink, the Edit and Write tools
refuse the write and direct Claude to the link’s target
.
A write can still pass through a symlink when a directory on the way to the file is a symlink, or when a Bash or PowerShell command does the writing. For those writes, what happens depends on where the file the write resolves to sits relative to your
working directories
and the
protected paths
:
Resolves outside the working directories
: when the requested path is inside your working directories and the file it resolves to isn’t, the write isn’t auto-approved in
acceptEdits
mode
. In
auto mode
, unless an allow rule approves the write, you’re prompted for it instead of the classifier deciding. The prompt names the path the write resolves to.
Resolves to a protected path that the requested path doesn’t name
: the
protected paths table
gives the outcome for each permission mode, except that where the table routes the write to the classifier, this write prompts you instead.
###### Paths that can’t be resolved or that change
When Claude Code can’t determine where a path leads on disk, for example because symlinks on it form a loop, the Read, Edit, and Write tools
refuse the operation
.
When a tool then opens the approved file, it
confirms that the path still resolves to the location the permission check approved
.
###### Network paths
When Claude’s file-reading tools, such as Read, Grep, and Glob, read from a network path, the read gets its own permission check. A network path is one that can reach another computer: on Windows, a UNC path such as
\\server\share\file
, and on macOS and Linux, a
/net
automount path such as
/net/fileserver/notes.txt
. Looking up such a path can contact the host it names, and on Windows that contact can send the host your credentials. Shell commands have their own check: in Manual mode, a read-only Bash or PowerShell command whose arguments include a UNC path
still prompts on Windows
.
In Claude Code v2.1.292 and later, each of these leaves the prompt in place:
Allow rules
: a rule doesn’t pre-approve the read, including a rule for the whole tool, such as
Read
PreToolUse hooks
: a
hook
that returns
"allow"
doesn’t skip the prompt
Auto mode
: the prompt comes to you, and the
classifier
doesn’t decide the read
In
dontAsk
mode, Claude Code denies the read instead of prompting. In
bypassPermissions
mode, and in interactive terminal sessions in plan mode with
bypass permissions
available, the read can run without this prompt.
To read files on a network share without this prompt, give the share a local path first:
Windows
: map the share to a drive letter and pass the drive with
--add-dir
when you launch Claude Code, as
Working directories
describes. For a share mapped to
Z:
, run
claude --add-dir Z:\
in PowerShell.
macOS and Linux
: mount the share at a local path, such as a directory under
/mnt
or
/Volumes
, and read the files from there, as
Working directory is a network path
describes
##### WebFetch
WebFetch rules use a
domain:
prefix and match against the hostname of the requested URL. Matching is case-insensitive, supports
*
wildcards, and strips a trailing
.
from both the rule and the hostname so
example.com.
and
example.com
are treated the same.
WebFetch(domain:example.com)
matches requests to
example.com
only. To also cover subdomains such as
api.example.com
, add a
WebFetch(domain:*.example.com)
rule
WebFetch(domain:*.example.com)
matches any subdomain at any depth, such as
api.example.com
or
a.b.example.com
, but not
example.com
itself
WebFetch(domain:*)
matches every domain. It isn’t the same as a bare
WebFetch
rule; see
Allow or deny every fetch
In any position other than a leading
*.
or a bare
*
, the wildcard matches only the text between two dots.
WebFetch(domain:example.*)
matches
example.org
, where
*
becomes
org
, but not
example.evil.com
, where
*
would have to become
evil.com
and cross a dot.
Wildcards in
WebFetch
rules require Claude Code v2.1.172 or later to match fetches.
###### Allow or deny every fetch
A bare
WebFetch
rule is the tool name with no
domain:
part, such as
"deny": ["WebFetch"]
. Both it and
WebFetch(domain:*)
cover every URL, but Claude Code applies them differently. Only the
domain:
form in your settings also adds its domain to the sandbox’s
allowed or denied domain list
.
Each row shows what a rule does in the
allow
list and in the
deny
list:
Rule
In
allow
In
deny
WebFetch
Claude fetches without a permission prompt. Doesn’t change which hosts sandboxed commands can reach.
Claude Code removes the
WebFetch
tool. Doesn’t change which hosts sandboxed commands can reach.
WebFetch(domain:*)
Claude fetches without a permission prompt, and sandboxed commands can reach any host that your
sandbox settings
don’t refuse.
Claude Code keeps the tool and refuses each fetch, and sandboxed commands can’t reach any host.
The two forms also differ on reads of
artifacts
, the pages the Artifact tool publishes on claude.ai. A bare
WebFetch
deny or ask rule doesn’t apply to Artifact tool reads. A
domain:
rule covering
claude.ai
or the
*.claudeusercontent.com
content host, such as
WebFetch(domain:claude.ai)
or
WebFetch(domain:*)
, denies each read or prompts before it.
When a rule blocks a read, the denial names the rule. Before v2.1.268, a bare
WebFetch
deny rule blocked every artifact read, and a bare ask rule prompted before each one.
To let Claude fetch freely while keeping the sandbox allowlist as it is, use the bare form. This
settings.json
does that:
{
"permissions"
: {
"allow"
: [
"WebFetch"
]
}
}
When you ask Claude to fetch a page, it fetches without a prompt. When you ask it to run a
sandboxed
curl
against a host outside the sandbox allowlist, Claude Code still prompts you for that host, because the bare rule didn’t add the host to the allowlist.
In
auto mode
, Claude instead names the host in the command’s
per-command allowed domains
for the classifier to review.
##### MCP
To match every tool from an MCP server, write
mcp__<server>__*
. To match one tool, write its full name,
mcp__<server>__<tool>
.
mcp__puppeteer
matches any tool provided by the
puppeteer
server
mcp__puppeteer__*
uses wildcard syntax and also matches all tools from the
puppeteer
server
mcp__puppeteer__puppeteer_navigate
matches the
puppeteer_navigate
tool provided by the
puppeteer
server
Write allow rules for MCP tools without a
specifier
, which a
permission update
calls
ruleContent
. If you add one to allow only some of a tool’s calls, the rule doesn’t match any call. To block some calls instead, see
Match by input parameter
.
For
<server>
, write the server’s name the way it appears in that server’s tool names. These examples show the rule to write for a name with special characters, a server from a plugin, and a name that contains
__
or ends in
_
:
Names with characters such as
.
or spaces
: those characters become
_
, so for a server you configured as
my.server
, write
mcp__my_server__*
Servers that a plugin provides
:
<server>
takes the
plugin-scoped form
, so for the
database-tools
server in a plugin named
my-plugin
, write
mcp__plugin_my-plugin_database-tools__*
A
<server>
that contains
__
or ends in
_
: write the wildcard form,
mcp__<server>__*
, with the whole name. For a server named
reports__v2
, write
mcp__reports__v2__*
. The bare
mcp__reports__v2
and the shorter
mcp__reports
don’t match its tools as allow rules, because Claude Code reads both as rules for a server named
reports
.
As a deny or ask rule, though, each of those two names also covers every tool of the
reports__v2
server. To cover a server named
reports
alone, write one rule per tool in the
mcp__reports__<tool>
form, or rename one of the servers.
If your organization has set a
claude.ai connector
tool to
ask
and that setting reaches Claude Code in your session, allow rules for that tool don’t take effect. Claude Code prompts each time Claude calls that tool, even in
auto
and
bypassPermissions
modes. In
dontAsk
mode, or a
-p
run with nothing to answer the prompt, Claude Code denies the call instead.
Tools from connectors Claude Code fetches itself appear as
mcp__claude_ai_<server>__<tool>
.
In a
Cowork
session in the Claude Desktop app, Claude runs shell commands through Cowork’s
mcp__workspace__bash
tool rather than the built-in
Bash
tool, and Cowork likewise provides
mcp__workspace__web_fetch
for web fetches. Claude Code also applies deny rules that name the whole
Bash
or
WebFetch
tool to these Cowork tools, so a managed
Bash
deny rule stops Claude from running shell commands in Cowork. When Claude Code blocks such a call, the message names the Cowork tool:
Permission to use mcp__workspace__bash has been denied.
Allow rules don’t carry over: Claude Code never applies a
Bash
allow rule to
mcp__workspace__bash
.
##### Agent (subagents)
Use
Agent(AgentName)
deny rules to control which
subagents
Claude can use:
Agent(Explore)
matches the Explore subagent
Agent(Plan)
matches the Plan subagent
Agent(my-custom-agent)
matches a custom subagent named
my-custom-agent
To stop Claude from starting a subagent with the
Agent tool
, add that subagent’s rule to the
deny
array in your settings or pass it with the
--disallowedTools
CLI flag.
This example denies the Explore subagent:
{
"permissions"
: {
"deny"
: [
"Agent(Explore)"
]
}
}
##### Cd
Cd
rules control which directories the
/cd
command
can move the session to.
Cd
is not a model-invocable tool: Claude can’t call it, and the rules apply only when you run
/cd
yourself.
A bare
Cd
deny rule disables
/cd
entirely. A
Cd(<path-pattern>)
deny rule blocks matching targets. Deny rules check every spelling of the target, including each symlink hop it resolves through, so a rule written for one path also blocks targets that resolve to it.
Adding any
Cd
allow rule switches
/cd
to allowlist mode: the resolved target directory must match one of your allow rules, or
/cd
refuses. With no
Cd
rules configured,
/cd
keeps its default behavior and prompts you to trust an unfamiliar directory.
Path patterns share the
//
,
~/
, and
/
anchors from
Read and Edit rules
, but matching is anchored to the whole directory path rather than gitignore-style.
*
matches exactly one path segment and
**
matches across segments. A trailing
/**
also matches its named root.
Rule
Matches
Does not match
Cd(~/code/*)
~/code/app
~/code/app/src
,
~/code
Cd(~/code/**)
~/code
and any directory under it
directories outside
~/code
Cd(**/node_modules)
any
node_modules
directory at any depth under the current directory
node_modules/pkg
#### Extend permissions with hooks
Claude Code hooks
let you register custom shell commands that evaluate permissions at runtime. PreToolUse hooks run before the permission prompt. The hook output can deny the tool call, force a prompt, or skip the prompt to let the call proceed.
EndConversation
calls skip PreToolUse hooks.
##### Precedence among rules, hooks, and mods
PreToolUse hook decisions don’t bypass permission rules. Claude Code evaluates deny and ask rules regardless of what a PreToolUse hook returns: a matching deny rule blocks the call, and a matching ask rule still prompts even when the hook returned
"allow"
or
"ask"
. This preserves the deny-first precedence described in
Manage permissions
, including deny rules set in managed settings.
That precedence covers hooks in settings files and in a plugin’s
hooks/hooks.json
. A
mod
you install that handles the
tool.check
event answers after the
PreToolUse
hooks have run. With
managed settings
or a
managed-mcp.json
file
, or a Team or Enterprise
/login
as the session’s credential, the
built-in guard
loads by default. These outcomes then hold by default when Claude’s call is approved by a mod that isn’t
your organization’s
:
A call that a deny rule refuses stays refused.
A call that an ask rule would prompt for still prompts you.
A call that a
PreToolUse
hook or
permissions.blockReadsOutsideWorkingDirectories
would prompt for still prompts you.
A call that a
PreToolUse
hook blocked stays blocked, whichever settings file the hook comes from.
A call that your
--permission-prompt-tool
or Agent SDK
canUseTool
callback
would be asked about is still put to that tool or callback.
Your setup might lack managed settings, a
managed-mcp.json
file, and a Team or Enterprise
/login
as the session’s credential. In that setup, the mod can approve a call that a
PreToolUse
hook blocked, and some calls that a deny rule refuses. A session that runs on an API key or a long-lived
CLAUDE_CODE_OAUTH_TOKEN
instead isn’t using that login, even when that login is stored.
In that setup, a call the mod approves can skip the prompt from an ask rule, a
PreToolUse
hook, or
permissions.blockReadsOutsideWorkingDirectories
. It can also skip your
--permission-prompt-tool
or
canUseTool
callback. Auto mode, plan mode, and
dontAsk
mode each add an outcome of their own in that setup:
Auto mode
: a call the mod approves can run without a classifier check.
Plan mode
: the mod can’t approve a call that isn’t read-only, such as a file edit or a shell command that writes.
dontAsk
mode
: the mod can approve a call that nothing but the mode would deny.
See
Decide whether to trust a mod
, or
Manage mods for your organization
if you deploy managed settings.
Don’t rely on a permission rule to stop a
tool call a mod makes itself
.
For a
tool that requires user interaction
, such as
AskUserQuestion
or an MCP tool marked
requiresUserInteraction
, a mod’s
tool.check
approval doesn’t skip the prompt. Requires Claude Code v2.1.292 or later. MCP tools marked
requiresUserInteraction
also still prompt when a hook returns
"allow"
, as do reads from
network paths
and connector tools
your organization set to
ask
in sessions where that setting reaches Claude Code.
A blocking hook also takes precedence over allow rules. A hook that exits with code 2 stops the tool call before permission rules are evaluated, so the block applies even when an allow rule would otherwise let the call proceed. To run all Bash commands without prompts except for a few you want blocked, add
"Bash"
to your allow list and register a PreToolUse hook that rejects those specific commands. See
Block edits to protected files
for a hook script you can adapt.
##### Hook approvals in plan mode
In
plan mode
, apart from
ExitPlanMode
, your
PreToolUse
hook’s
"allow"
has no effect on a file edit or another call that isn’t read-only. You get the same prompt, block, or approval the call would get with no hook, and Claude Code still applies any
updatedInput
the hook returns. If the hook answers
ExitPlanMode
with
"allow"
and
updatedInput
, that tool still runs without a prompt.
In plan mode, a mod that handles
tool.check
also can’t approve a file edit or another call that isn’t read-only, though it can still block such a call. To lift this limit on hook and mod approvals,
approve the plan
or switch to another permission mode.
##### Hook approvals in auto mode
In
auto mode
, Claude Code ignores an
"allow"
from a
PreToolUse
or
PermissionRequest
hook in a skill, command, or subagent. These hooks can still deny a call, and an
"allow"
with
updatedInput
still works for
AskUserQuestion
and
ExitPlanMode
. This limit requires Claude Code v2.1.345 or later.
To lift this limit for a hook you trust, move the hook to a
settings file
. If your organization blocks your own hooks, ask an administrator to add the hook to managed settings.
After the move, the hook runs on matching calls whether or not its skill, command, or subagent is active, and a call that it allows can skip the
classifier
.
#### Working directories
By default, Claude has access to files in the directory where you launched it. That directory is the session’s primary working directory until you
move the session with
/cd
. You can extend this access:
During startup
: use
--add-dir <path>
CLI argument
During session
: use
/add-dir
command
Persistent configuration
: add to
additionalDirectories
in
settings files
Files in additional directories follow the same permission rules as the original working directory: they become readable without prompts apart from the
network path
check, and file editing permissions follow the current permission mode.
You can’t add most
network paths
, such as the UNC share
\\server\share
, as working directories, because looking one up can contact the host it names. On Windows, map the share to a drive letter instead and pass the drive with
--add-dir
at launch.
If you use
claude --add-dir
or
/add-dir
in an interactive terminal session to add a folder your
workspace trust
doesn’t cover, Claude Code asks you to trust it first. Requires Claude Code v2.1.326 or later.
In background sessions on macOS, the session host requests access to protected folders such as
~/Desktop
,
~/Documents
, and
~/Downloads
separately from your terminal when Claude needs to read or write files there; if reads there fail with
Operation not permitted
, see
how to grant folder access to background sessions
.
##### Block file-tool reads and writes outside the working directories
To make Claude’s file tools refuse paths outside the working directories in every permission mode, including
bypassPermissions
, set one or both of these keys to
true
:
permissions.blockReadsOutsideWorkingDirectories
: the file tools refuse reads there, apart from files Claude Code itself needs. The key doesn’t limit which files
an MCP server opens
.
permissions.blockWritesOutsideWorkingDirectories
: the
Write
,
Edit
, and
NotebookEdit
tools refuse writes there, apart from some of Claude Code’s own files such as plan files. The key doesn’t limit shell commands, MCP tools, or the programs hooks run, so use
sandboxing
to limit where shell commands write. Requires Claude Code v2.1.314 or later.
To keep one outside directory reachable while either key is
true
,
add it as a working directory
.
##### Move the session to another directory
To move the session to a different primary working directory, rather than
adding a directory
alongside the current one, run
/cd <path>
. Claude Code keeps the conversation, loads the new directory’s
CLAUDE.md
, and prompts you to
trust the workspace
if you haven’t worked in it before. Afterward, Claude Code
finds the moved session
when you run
--resume
from the new directory.
As soon as you move, Claude Code applies the new directory’s project configuration:
Its project settings, including their permission rules and
hooks
Its
.mcp.json
servers
, subject to the same
server approval
as at startup, and the
local-scope
MCP servers you registered in it
The
plugins
its settings enable, apart from
ones that need an install
Its
skills
and
subagents
Its
env
values, applied on top of the environment variables from the previous directory’s settings, which stay in effect
Claude Code also disconnects the previous directory’s project and
local-scope
MCP servers, and the servers of
plugins
that are no longer enabled after the move. It replaces the previous directory’s
additional directories
with the new directory’s, and keeps the directories you added for this session with
--add-dir
or
/add-dir
.
When the new directory isn’t trusted yet, Claude Code lists in the trust prompt the allow rules, additional directories, hooks, and helper commands the directory’s settings would activate, so you can review them before you accept. If you decline, the session stays where it is. Before v2.1.246,
/cd
didn’t apply the new directory’s settings, hooks, MCP servers, or skills until you resumed the session, and its trust prompt didn’t list what the directory’s settings would activate.
Restrict or disable
/cd
targets with
Cd
permission rules
.
##### Additional directories grant file access, not configuration
Adding a directory extends where Claude can read and edit files. It doesn’t make that directory a full configuration root: most
.claude/
configuration is not discovered from additional directories, though a few types are loaded as exceptions.
These exceptions apply to directories added with the
--add-dir
flag or the
/add-dir
command, including directories the Agent SDK adds through the flag. To load skills, commands, and subagents from a
permissions.additionalDirectories
entry,
list the directory in
.claude/settings.local.json
on Claude Code v2.1.349 or later.
The Agent SDK’s
additionalDirectories
option in TypeScript and
add_dirs
option in Python receive the exceptions too, even though the TypeScript option shares its name with the settings key. The SDK passes each entry to Claude Code as
--add-dir
, so those directories behave like flag-added directories. Skills, commands, and subagents from any flag-added directory load through the
project
setting source
, so they don’t load when you exclude that source with
--setting-sources
on the CLI or
settingSources
in the SDK, and
bare mode
skips the commands and subagents among them.
The following configuration types are loaded from
--add-dir
directories:
Configuration
Loaded from
--add-dir
Skills
in
.claude/skills/
Yes, with live reload
Command files
in
.claude/commands/
Yes, without live reload. When the added directory and your project both define a command with the same name, Claude Code runs your project’s command
Subagents
in
.claude/agents/
Yes, without live reload
Settings
in
.claude/settings.json
and
.claude/settings.local.json
enabledPlugins
and
extraKnownMarketplaces
keys only. For when Claude Code skips them, see
Enabled in an
--add-dir
directory but not loaded
CLAUDE.md
files,
.claude/rules/
, and
CLAUDE.local.md
Only when
CLAUDE_CODE_ADDITIONAL_DIRECTORIES_CLAUDE_MD=1
is set.
CLAUDE.local.md
additionally requires the
local
setting source, which is enabled by default
To load the skills, commands, and subagents from a subdirectory of your
primary working directory
mid-session, run
/add-dir
with that subdirectory’s path. Claude Code loads them for the rest of the session without adding a working directory. This requires Claude Code v2.1.257 or later.
###### Load skills from a directory listed in settings.local.json
You can load skills, commands, and subagents from a directory you list in
.claude/settings.local.json
when the directory is outside your other
working directories
. You need Claude Code v2.1.349 or later.
If your project isn’t in a Git repository, or Git has ever tracked
.claude/settings.local.json
, pass the directory with the
--add-dir
flag. Otherwise, list the directory, then trust it and your project:
List the directory under
permissions.additionalDirectories
in your project’s
.claude/settings.local.json
file. Skip this step if you saved the directory in this project with
Yes, and remember this directory
in
/add-dir
.
Start Claude Code in the listed directory and accept the
trust dialog
if it appears.
Start Claude Code in your project. If the trust dialog appears, accept it, then restart Claude Code.
###### Where output styles, hooks, and local settings load from
Claude Code discovers output styles from the current working directory and its parents, your user directory at
~/.claude/
, and managed settings. Hooks and other
.claude/settings.json
keys load from the current working directory’s
.claude/
folder with no parent-directory fallback, alongside your user
~/.claude/settings.json
and managed settings.
.claude/settings.local.json
loads from the git repository root instead, even when you start Claude Code in a subdirectory, except where Claude Code
doesn’t use the repository root
, such as on Windows.
To share that configuration across projects, use one of these approaches:
User-level configuration
: place files in
~/.claude/agents/
,
~/.claude/output-styles/
, or
~/.claude/settings.json
to make them available in every project
Plugins
: package and distribute configuration as a
plugin
that teams can install
Launch from the config directory
: run Claude Code from the directory containing the
.claude/
configuration you want
#### How permissions interact with sandboxing
Permissions and
sandboxing
work together:
Permissions
control which tools Claude Code can use and which files or domains it can access. They apply to Bash, Read, Edit, WebFetch, MCP, and other tools. A deny or ask rule can’t block
EndConversation
while any other tool remains.
Sandboxing
provides OS-level enforcement that restricts shell commands’ filesystem and network access. It applies to Bash, PowerShell, and
Monitor
tool commands and their child processes, and it
isn’t a security boundary
.
Claude Code merges paths and domains from sandbox settings and from
permission rules in your settings
into the final sandbox configuration.
When you enable sandboxing and set
sandbox.autoAllowBashIfSandboxed
to
true
, sandboxed Bash commands run without prompting. That applies even with a bare
Bash
ask rule or the
equivalent
Bash(*)
form
: the sandbox substitutes for that whole-tool prompt.
In
plan mode
, Claude Code skips this substitution. Without an ask rule, the
built-in read-only commands
still run without prompting, and any other shell command goes through the regular permission flow while you are still planning; see
plan mode
for how Claude Code gates commands there. With a bare
Bash
ask rule, every Bash command prompts, including sandboxed read-only commands, the same as outside sandboxing.
These checks still apply:
Content-scoped ask rules like
Bash(git push *)
still force a prompt
Other sandboxed commands can go through the regular permission flow too, as
Auto-allow mode
describes
Commands that won’t run sandboxed, such as excluded commands, respect the bare
Bash
ask rule as usual. See
sandbox modes
to change this behavior.
In
auto mode
,
sandbox.autoAllowBashIfSandboxed
doesn’t approve commands, so a bare
Bash
ask rule applies to every Bash command. This requires Claude Code v2.1.345 or later. To let the
classifier
decide instead, remove the rule or narrow it to specific commands, such as
Bash(git push *)
.
#### Managed settings
For organizations that need centralized control, administrators deploy managed settings, which rank above user and project settings. A developer can still
change or add to some values
. Server-managed settings are a client-side control:
Security considerations
lists cases where a session doesn’t apply them.
Deploy managed settings
covers the delivery mechanisms, precedence within the managed tier, and the
keys that only managed settings can set
.
Administrators can set the managed-only
allowManagedPermissionRulesOnly
key to limit which permission rules from developers’ settings apply.
disableBypassPermissionsMode
is typically placed in managed settings to enforce organizational policy, but it works from any scope. A user can set it in their own settings to lock themselves out of bypass mode.
#### Settings precedence
By default, Claude Code
combines the permission rules
from every settings level and from command line arguments, apart from
allow rules that wait for workspace trust
. To see which rule decides, check the
evaluation order
.
If a tool is denied at any level, no other level can allow it. For example, a managed settings deny can’t be overridden by
--allowedTools
, and
--disallowedTools
can add restrictions beyond what managed settings define.
The same holds across settings scopes: if user settings allow a permission and project settings deny it, the deny rule blocks it. The reverse is also true: a user-level deny blocks a project-level allow, because deny rules from any scope are evaluated before allow rules.
This precedence is between settings files and command line arguments. For whether a deny rule holds over a
mod
you install, see
Extend permissions with hooks
.
Embedding hosts can supply additional managed policy via the SDK
managedSettings
option, including permission allow rules unless the admin sets the
allowManaged*Only
locks;
Deliver policy to Claude Desktop sessions
covers when embedder policy applies at all.
#### Project allow rules and workspace trust
permissions.allow
rules and
permissions.additionalDirectories
entries in a project’s
.claude/settings.json
grant capability, so Claude Code applies them only after you accept the
workspace trust dialog
for that folder.
deny
and
ask
rules aren’t affected, since they only restrict.
Once you trust a folder, its files can also run commands on your computer, such as through
hooks
and the
apiKeyHelper
setting. Before you trust a repository you didn’t write, read each
.claude/
folder and
.mcp.json
file in it, including those in subdirectories.
Claude Code keys and stores the trust you accept according to where you start it:
In a repository, Claude Code keys the trust on the git repository root, so the trust covers the whole repository apart from any git repository nested inside it, such as a submodule. In a
worktree
, it uses the main checkout’s root, as it does for
saved rules
.
Outside a repository, Claude Code keys the trust on the directory you started it from, and the trust covers any subdirectory of that directory apart from a git repository nested inside it, such as a clone. Each covered subdirectory then counts as a folder whose parent you trusted.
When you start in your home directory, Claude Code holds the trust for the current session only and doesn’t write it to disk; see the
additional safeguards
note.
The VS Code extension asks for the same trust, in a dialog titled
Trust this folder in Claude Code?
, before it starts a session. Claude Code shows the trust dialog in interactive terminal sessions, but not in
claude -p
or SDK sessions. Trusting a parent folder doesn’t count for allow rules or additional directories.
What runs before you trust a folder
lists what Claude Code still uses in each case.
Before it starts or restarts a
background session
, Claude Code also checks workspace trust for the directory the session runs in. If you run
claude --bg
from a terminal in a directory you haven’t trusted, the trust dialog appears first and the session starts once you accept it. Where no dialog can appear, such as in a script, the command exits with a
Workspace not trusted
error instead.
##### When your local settings file needs trust
.claude/settings.local.json
is normally your own file, so Claude Code applies its allow rules and additional directories without the trust step. When the file is tracked in git, or
.claude
is a symlink, Claude Code treats it as repository-supplied instead and holds its rules until you trust the folder.
Claude Code runs git to tell the two apart, and it runs git only once you’ve trusted the folder: you accepted the trust dialog for it or for a parent directory whose trust extends to it, or you’re in a
-p
or SDK session, which counts as accepted. Until then, where you started Claude Code decides what happens to the file’s rules:
In your configuration home:
Claude Code applies that folder’s
.claude/settings.local.json
right away without running git. Your configuration home is your home directory, or a directory whose
.claude
subdirectory you’ve set as
CLAUDE_CONFIG_DIR
. If that
CLAUDE_CONFIG_DIR
directory sits inside a git repository and Claude Code
keeps your local settings at the repository root
instead, it holds the rules like anywhere else.
Anywhere else:
Claude Code holds the file’s rules like project settings. Once the check has run, Claude Code applies the rules of an untracked file, or of a file in a directory outside any git repository, even though you haven’t trusted that exact folder.
The configuration-home exception skips only the trust step.
~/.claude/settings.local.json
is still
local scope
, so Claude Code reads it only in sessions you start in your home directory itself, not in every project. To apply permission rules across all your projects, add them to your user settings instead:
~/.claude/settings.json
, or
$CLAUDE_CONFIG_DIR/settings.json
when
CLAUDE_CONFIG_DIR
is set.
##### What runs before you trust a folder
Each row is one kind of content a repository can supply. The columns are the two situations in which you haven’t trusted the folder itself: you trusted only a parent folder, or you ran
claude -p
or the SDK there, which never shows the trust dialog. The parent-folder column doesn’t apply inside a
nested repository
: in an interactive session Claude Code shows the trust dialog for it, and a
claude -p
or SDK run there follows the
claude -p
column.
What the repository supplies
You trusted only a parent folder
claude -p
or the SDK, folder never trusted
Hooks
in settings files, the
env
block and helper commands such as
apiKeyHelper
, and a project skill’s
hooks
and
allowed-tools
Used
Used
permissions.allow
rules and
additionalDirectories
in
.claude/settings.json
Not used until you accept the trust dialog, which appears again
Not used. Claude Code prints a
this workspace has not been trusted
warning to stderr
Frontmatter hooks in a project
subagent
, a project
@skills-dir
plugin
, and
extraKnownMarketplaces
entries from the repository or an
--add-dir
directory
Not used, and no dialog is offered
Not used
Inline
mcpServers
in the frontmatter of a subagent from the repository or an
--add-dir
directory
Not used, and no dialog is offered
Not used
Servers in
.mcp.json
, including ones the repository
approves in its own settings
Claude Code asks you before connecting them. The repository’s own approvals don’t count
Connected without asking, approved or not. The SDK loads them only when
settingSources
includes project settings.
claude mcp list
in the same folder still reports such a server as pending
A
headersHelper
on a server in
.mcp.json
Not run until you accept the trust dialog, which appears again. Claude Code connects the server with its static
headers
alone until then
Not run. Claude Code connects the server with its static
headers
alone and prints a
headersHelper not run
line per server to stderr
If you start a
Remote Control
session in a subfolder of the directory
claude remote-control
serves, the
claude -p
column applies unless you trusted that subfolder or its repository.
For the rows that need this exact folder trusted, trust it by hand: set
projects["<path>"].hasTrustDialogAccepted
to
true
in
~/.claude.json
, where
<path>
is the repository root, or the folder itself outside a repository. Claude Code prints the exact key in the debug log line for a skipped subagent hook or inline MCP server, in the stderr warning for skipped allow rules, and in the
headersHelper not run
line for a skipped helper.
Before you run
claude -p
in a repository you didn’t write, decide what it may run on your machine:
Pass
--setting-sources user
, or set the SDK’s
settingSources
without project settings, so Claude Code reads neither the project’s settings files nor its
.mcp.json
Start with
--bare
so Claude Code skips hooks, skills, custom commands, subagents, and
.mcp.json
servers from the project. The project’s
env
block and helpers such as
awsAuthRefresh
in its settings files still apply, and Claude Code reads
apiKeyHelper
only from
--settings
Pass
--settings '{"disableAllHooks": true}'
to
turn hooks off
for that run. Setting it in your user settings alone isn’t enough, because the repository’s project settings take precedence over yours and can set it back to
false
Add a
disabledMcpjsonServers
entry to reject a
.mcp.json
server by name in every session type
#### Example configurations
This
repository
includes starter settings configurations for common deployment scenarios. Use these as starting points and adjust them to fit your needs.
#### See also
All settings
: every settings key, including the permission keys
Configure auto mode
: tell the auto mode classifier which infrastructure your organization trusts
Sandboxing
: OS-level filesystem and network isolation for Bash commands
Authentication
: set up user access to Claude Code
Security
: security safeguards and best practices
Hooks
: automate workflows and extend permission evaluation

## Source (agent-teams): https://docs.claude.com/en/docs/claude-code/agent-teams

Orchestrate teams of Claude Code sessions - Claude Code Docs
#### Documentation Index
Fetch the complete documentation index at:
/docs/llms.txt
Use this file to discover all available pages before exploring further.
Skip to main content
Assistant
Responses are generated using AI and may contain mistakes.
Agent teams are experimental and disabled by default. Enable them by setting
CLAUDE_CODE_EXPERIMENTAL_AGENT_TEAMS=1
in your
settings.json
or environment. Agent teams have
known limitations
around session resumption, task coordination, and shutdown behavior.
Agent teams let you coordinate multiple Claude Code instances working together. One session acts as the team lead, coordinating work, assigning tasks, and synthesizing results. Teammates work independently, each in its own context window, and communicate directly with each other. You can also talk to any teammate directly without going through the lead.
Before you set up a team, check whether a lighter option does the job.
Subagents
work within a single session, and with
cross-session messaging
Claude can pass findings between the sessions you run yourself.
#### When to use agent teams
Agent teams are most effective for tasks where parallel exploration adds real value. See
use case examples
for full scenarios. The strongest use cases are:
Research and review
: multiple teammates can investigate different aspects of a problem simultaneously, then share and challenge each other’s findings
New modules or features
: teammates can each own a separate piece without stepping on each other
Debugging with competing hypotheses
: teammates test different theories in parallel and converge on the answer faster
Cross-layer coordination
: changes that span frontend, backend, and tests, each owned by a different teammate
Agent teams add coordination overhead and use significantly more tokens than a single session. They work best when teammates can operate independently. For sequential tasks, same-file edits, or work with many dependencies, a single session or
subagents
are more effective.
##### Compare with subagents
Both agent teams and
subagents
let you parallelize work, but they operate differently. For separate sessions that pass messages to each other without a team, see
cross-session messaging
.
Subagents report results back to the main agent. In agent teams, teammates communicate directly with each other.
Subagents
Agent teams
Context
Own context window; results return to the caller
Own context window; fully independent
Communication
Return a result to the caller. Subagents that Claude
named
when it spawned them can also
message each other
Teammates message each other directly
Coordination
Main agent manages all work
Self-coordination through messages, plus a shared task list for
agents that have the Task tools
Best for
Focused tasks where only the result matters
Complex work requiring discussion and collaboration
Token cost
Lower: results summarized back to main context
Higher: each teammate is a separate Claude instance
Use subagents when you need quick, focused workers that report back. Use agent teams when teammates need to share findings, challenge each other, and coordinate on their own.
#### Enable agent teams
Agent teams are disabled by default. Enable them by setting the
CLAUDE_CODE_EXPERIMENTAL_AGENT_TEAMS
environment variable to
1
, either in your shell environment or through
settings.json
:
settings.json
{
"env"
: {
"CLAUDE_CODE_EXPERIMENTAL_AGENT_TEAMS"
:
"1"
}
}
Enabling agent teams also changes ordinary delegation. Claude may
name a subagent
on its own, and while agent teams are enabled, a subagent that Claude names launches as a teammate, so teams can form even when you didn’t ask for one. For more, see
How Claude starts agent teams
; to turn the behavior off, see
Claude spawns teammates instead of subagents
.
Spawning teammates also requires an interactive session. In
non-interactive mode
with the
-p
flag, including Agent SDK sessions, Claude doesn’t spawn teammates, and a subagent that Claude names runs as an ordinary
subagent
even with agent teams enabled.
#### Start your first agent team
After enabling agent teams, describe the task and the teammates you want in natural language. Claude spawns them and coordinates work based on your prompt.
This example works well because the three roles are independent and can explore the problem without waiting on each other:
I'm designing a CLI tool that helps developers track TODO comments across
their codebase. Spawn three teammates to explore this from different angles:
one on UX, one on technical architecture, one playing devil's advocate.
From there, Claude populates a
shared task list
in a
session that has the Task tools
, spawns teammates for each perspective, has them explore the problem, and synthesizes findings when finished.
Claude may sometimes use
subagents
instead of creating a team. Subagents appear in the same agent panel as teammates, so the panel alone doesn’t confirm a team formed. If Claude spawned subagents instead, ask again and explicitly request an agent team.
The lead’s terminal lists teammates in the agent panel below the prompt input. From the panel:
Up and down arrows
: select a teammate
Enter
: open the selected teammate’s transcript and message it directly
Escape
: clear the selection. While you’re viewing a teammate’s transcript, Escape interrupts that teammate’s current turn
An idle teammate’s row stays in the panel while any teammate or subagent is still working, so you can select it to review its transcript or send it more work. Once every agent in the panel is idle, idle rows hide after 30 seconds and reappear on the teammate’s next turn; the teammate stays running and addressable while hidden.
When more than three teammates are idle at once, the rows beyond the first three collapse into a single row. That row counts the collapsed teammates, such as
2 idle agents
when five are idle. Select it and press Enter to expand the collapsed rows, or press Esc to collapse them again. Working teammates and the teammate you’re viewing keep their own rows.
If you want each teammate in its own split pane, see
Choose a display mode
.
#### Control your agent team
Tell the lead what you want in natural language. It handles team coordination, task assignment, and delegation based on your instructions.
##### Choose a display mode
Agent teams support two display modes:
In-process
: all teammates run inside your main terminal. Use the up and down arrow keys in the agent panel to select a teammate, then press Enter to view it and type to message it directly. Works in any terminal.
Split panes
: each teammate gets its own pane. You can see everyone’s output at once and switch to a pane to interact directly. Requires tmux or iTerm2. On Windows, run Claude Code and tmux inside
WSL
.
tmux
has known limitations on certain operating systems and traditionally works best on macOS. Using
tmux -CC
in iTerm2 is the suggested entrypoint into
tmux
.
If you use split panes and set usage tags with
/tags
, use tmux, including
tmux -CC
in iTerm2. Usage from teammates in iTerm2 panes without tmux isn’t tagged.
With agent teams
enabled
, follow these steps to give each teammate its own pane:
1
Install tmux or set up iTerm2
Split-pane mode requires either
tmux
or iTerm2 with the
it2
CLI
. Set up the one you’ll run Claude Code in:
tmux
: install through your system’s package manager. See the
tmux wiki
for platform-specific instructions.
iTerm2
: install the
it2
CLI
, then enable the Python API in
iTerm2 > Settings > General > Magic > Enable Python API
.
2
Turn on split panes
Teammates run in-process until you change the
teammateMode
setting.
Set it to
"auto"
in
~/.claude/settings.json
:
{
"teammateMode"
:
"auto"
}
With
"auto"
, teammates open in split panes when you run Claude Code inside tmux or iTerm2, and run in-process in other terminals.
3
Start Claude Code and spawn teammates
Run
claude
inside tmux or in iTerm2, then ask Claude to spawn teammates.
If a setup prompt for
it2
appears in iTerm2, select
Install it2 now
to open the panes in your iTerm2 window.
If you run Claude Code on macOS, Linux, or WSL outside tmux and iTerm2, or the panes don’t open in your iTerm2 window, change the
teammateMode
setting again, then restart:
Outside tmux and iTerm2
: with tmux installed, set
teammateMode
to
"tmux"
. The panes open in a separate tmux session. To watch them, copy the command from the
View teammates
line at the Claude Code prompt and run that command in a second terminal.
Panes don’t open in your iTerm2 window
: set
teammateMode
to
"iterm2"
to use iTerm2’s own panes. Teammates then start only when you run Claude Code in iTerm2 with
it2
set up.
To set the mode for a single session, pass it as a flag:
claude
--teammate-mode
auto
The
--teammate-mode
flag is experimental and doesn’t appear in
claude --help
.
##### Specify teammates and models
Claude decides the number of teammates to spawn based on your task, or you can specify exactly what you want:
Spawn 4 teammates to refactor these modules in parallel. Use Sonnet for
each teammate.
Claude Code picks each teammate’s model from the first of these that applies:
The model your spawn prompt names for that teammate.
For a teammate spawned from a
subagent definition
, the definition’s
model
, where
inherit
selects the lead’s model.
CLAUDE_CODE_SUBAGENT_MODEL
, when it’s set to anything other than
inherit
.
The lead’s current model.
If an installed
mod
sets a model in its
agent.spawn
hook, Claude Code uses that model in place of the first source.
If you set
CLAUDE_CODE_SUBAGENT_MODEL_FORCE=1
, the first two sources don’t apply. Claude Code picks every teammate’s model from
CLAUDE_CODE_SUBAGENT_MODEL
when it’s set to anything other than
inherit
, and from the lead’s current model otherwise. Requires Claude Code v2.1.257 or later.
teammateDefaultModel
was removed in v2.1.234; Claude Code ignores a leftover value. Name the model in your prompt instead.
Claude Code checks the model it selects for a teammate against any
availableModels
allowlist. When the allowlist blocks a value, Claude Code substitutes another model:
Family alias such as
opus
: On the Anthropic API and Claude Platform on AWS, Claude Code runs the teammate on the newest version of that family the allowlist permits. On providers with provider-specific model IDs, where the
substitution doesn’t operate
, a blocked alias falls back like any other blocked value per the next bullet
Any other blocked value, including a family alias on providers where the substitution doesn’t operate, or one whose family has no permitted version
: Claude Code runs the teammate on the lead’s model instead. If you set
CLAUDE_CODE_SUBAGENT_MODEL
, Claude Code tries that model first, under these same rules
By default, a teammate on the lead’s model inherits the lead’s
effort level
. In split-pane mode this applies from v2.1.186; earlier versions did not pass the lead’s session effort to split-pane teammates. For a teammate on another model, see
Effort level of subagents and teammates
.
##### Have teammates plan before implementing
For complex or risky tasks, you can have teammates plan before implementing. A teammate that Claude spawns while the lead is in
plan mode
also works in plan mode until its plan is ready.
Start the lead with the
--permission-mode plan
flag, then ask for the teammate:
Spawn an architect teammate to refactor the authentication module.
When that teammate finishes planning, it sends a plan approval request to the lead. If you haven’t changed that teammate’s permission mode since it was spawned, Claude Code approves the plan as soon as the request arrives, without the lead reviewing it. Once approved, the teammate exits plan mode and begins implementation. Claude Code passes it the lead’s current
permission mode
, or Manual if that’s plan mode.
If you put a running in-process teammate in plan mode by pressing
Shift+Tab
while viewing its session, the lead reviews that run’s plan instead of Claude Code approving it. You aren’t asked to approve it; the lead approves it or sends it back for revision.
##### Talk to teammates directly
Each teammate is a full, independent Claude Code session. You can message any teammate directly to give additional instructions, ask follow-up questions, or redirect their approach.
In-process mode
: use the up and down arrow keys in the agent panel to select a teammate, then press Enter to view its session and type to send it a message. Press
x
on a selected teammate to stop it. Press Ctrl+T to toggle the task list.
Split-pane mode
: switch to a teammate’s pane to interact with their session directly.
While you’re viewing an in-process teammate, plain text and
skills
go to that teammate, and built-in commands go to the lead’s session, with these safeguards:
/compact
,
/clear
, and
/rewind
act on the lead’s conversation, so Claude Code asks you to confirm before running one of them from this view.
/model
and
/fast
set the lead’s model and
fast mode
, so they don’t run from this view.
##### Assign and claim tasks
A shared task list coordinates work among
agents that have the Task tools
. The lead creates tasks and teammates work through them. Tasks have three states: pending, in progress, and completed. A task can also depend on other tasks and shows as blocked in the task list until they’re completed. You or the lead can assign a blocked task.
Agents
without the Task tools
coordinate through messages instead of the shared task list.
The lead can assign tasks explicitly, or teammates can self-claim:
Lead assigns
: tell the lead which task to give to which teammate
Self-claim
: after finishing a task, a teammate picks up the next unassigned, unblocked task on its own
##### Shut down teammates
To gracefully end a teammate’s session, refer to it by name. For example, with a teammate named researcher:
Ask the researcher teammate to shut down
The lead sends a shutdown request. The teammate can approve, exiting gracefully, or reject with an explanation.
Claude Code removes the team config directory when the lead’s session exits normally. See
Architecture
for which directories are removed and which stay on disk.
##### Enforce quality gates with hooks
Use
hooks
to enforce rules when teammates finish work or tasks are created or completed:
TeammateIdle
: runs when a teammate is about to go idle. Exit with code 2 to send feedback and keep the teammate working.
TaskCreated
: runs when a task is being created. Exit with code 2 to prevent creation and send feedback.
TaskCompleted
: runs when a task is being marked complete. Exit with code 2 to prevent completion and send feedback.
#### How agent teams work
This section covers the architecture and mechanics behind agent teams. If you want to start using them, see
Control your agent team
above.
##### How Claude starts agent teams
To start a team, ask Claude for teammates. Claude launches a teammate when it calls the
Agent tool
with a
name
while agent teams are enabled, unless the call is a
fork
or passes
isolation
on the call itself. Claude Code doesn’t ask you to confirm the launch.
Claude also names ordinary subagents on its own so it can message them later. Those calls follow the same rule, so teams can form even when you didn’t ask for one. If you want subagents instead,
turn agent teams off
.
##### Architecture
An agent team consists of:
Component
Role
Team lead
The main Claude Code session that spawns teammates and coordinates work
Teammates
Separate Claude Code instances that each work on assigned tasks
Task list
Shared list of work items for
agents that have the Task tools
Mailbox
Messaging system for communication between agents
Each agent’s mailbox is a JSON file at
~/.claude/teams/{team-name}/inboxes/{agent-name}.json
. Claude Code validates every entry when it reads a mailbox file. Entries that don’t match the message format are reported as errors and removed from the file; the valid messages are still delivered.
Claude Code reports a message as sent only when the write to the recipient’s mailbox file succeeds, whether the message is plain text or a structured protocol message such as a plan approval or shutdown request. When the write fails, for example because the disk is full or the mailbox directory isn’t writable, the sending agent receives an error and nothing is sent. See
Failed to write to a teammate’s inbox
for the error messages and recovery steps.
Claude Code manages task dependencies automatically: when a teammate completes a task that other tasks depend on, it unblocks the dependent tasks without any action from you.
Teams and tasks are stored locally under a session-derived name. The name is
session-
followed by the first eight characters of the session ID:
Team config
:
~/.claude/teams/{team-name}/config.json
. Claude Code removes the team config directory when the lead’s session exits normally.
Task list
:
~/.claude/tasks/{team-name}/
. This directory stays on disk after the session ends. To change
how long Claude Code keeps it
, set
cleanupPeriodDays
.
Claude Code generates both of these automatically at session startup and updates them as teammates join, go idle, or leave.
The team config stores runtime state such as session IDs and tmux pane IDs, so don’t create or edit it yourself.
To define reusable teammate roles, use
subagent definitions
instead.
The team config contains a
members
array with each member’s name and agent ID. The lead’s entry always carries the agent type
team-lead
. A teammate’s entry carries whatever agent type the lead named when spawning it, whether a
built-in type
or a
subagent definition
, and omits the field when the lead named none. Teammates can read this file to discover other team members.
There is no project-level equivalent of the team config. A file like
.claude/teams/teams.json
in your project directory is not recognized as configuration; Claude treats it as an ordinary file.
##### Use subagent definitions for teammates
When spawning a teammate in either display mode, you can reference a
subagent
type from the project, user, managed, or plugin
subagent scope
. This lets you define a role once, such as a security-reviewer or test-runner, and reuse it both as a delegated subagent and as an agent team teammate.
To use a subagent definition, name it when you ask Claude to spawn the teammate:
Spawn a teammate using the security-reviewer agent type to audit the auth module.
Claude Code reads the subagent definition you named and applies these parts of it to the teammate. Where a part depends on the teammate’s
display mode
, the entry says so:
tools
: Claude Code limits the teammate to the tools in the definition’s
tools
list, plus Read, Write, and Edit when the definition has
persistent memory
enabled. For an in-process teammate, Claude Code adds
SendMessage
to that list, and in a
session that has the Task tools
it adds
TaskCreate
,
TaskGet
,
TaskList
, and
TaskUpdate
too.
model
: Claude Code uses the definition’s
model
in either display mode when your spawn prompt doesn’t name one. See
how Claude Code picks a teammate’s model
.
disallowedTools
: for an in-process teammate, Claude Code removes the tools in the definition’s
disallowedTools
from the teammate’s set.
SendMessage
and the Task tools it adds stay available even when the list names them.
effort
: for an in-process teammate, Claude Code applies the definition’s
effort
under the
frontmatter effort rules
.
autoCompactWindow
: for an in-process teammate, Claude Code applies the definition’s
autoCompactWindow
under
that field’s rules
. A split-pane teammate ignores the field. Requires Claude Code v2.1.296 or later.
Body
: for an in-process teammate, Claude Code appends the definition’s body to its default system prompt as additional instructions. For a split-pane teammate, Claude Code uses the body in place of its default system prompt.
skills
: Claude Code doesn’t apply the definition’s
skills
to a teammate in either display mode. The teammate loads skills from your project and user settings.
mcpServers
: for a split-pane teammate, Claude Code applies the definition’s
mcpServers
under the
rules for that field
, which cover a session started with
--agent
as well. An in-process teammate ignores the field and loads MCP servers from your project and user settings.
When Claude messages an in-process teammate that is no longer running, Claude Code brings it back in the same session. The teammate gets any conversation saved for it, with the message as its next prompt. For a session you exit and resume, see
Limitations
.
For a teammate it brings back, Claude Code re-applies a definition that came from a project’s
.claude/agents/
directory or an
--add-dir
directory only if you’ve
trusted the folder the agent file is in
. Trusting a parent folder doesn’t count. Until then, the teammate comes back with none of the definition’s tools or instructions, keeping only the tools Claude Code adds to every in-process teammate. See
the teammate’s agent definition was not restored
for the notice text.
##### Permissions
To cycle a running teammate’s permission mode, press
Shift+Tab
, though an in-process teammate can run in the lead’s mode instead. For a split-pane teammate, press it in its pane. For an
in-process
teammate, press it while
viewing its session
, and the teammate checks its mode when it starts its next turn.
An in-process teammate that isn’t in
plan mode
runs in the lead’s mode while the lead is in
acceptEdits
,
auto
, or
bypassPermissions
mode. Switching the teammate to Manual doesn’t change that, even if its status bar shows Manual.
To have it ask before it edits, press Enter on the
main
row in the agent panel and switch the lead to Manual mode too. The lead then asks too, as does any other teammate in Manual mode.
You can’t set per-teammate permission modes at spawn time. A new teammate starts with the lead’s mode, including
bypassPermissions
mode, which
--dangerously-skip-permissions
turns on. If the lead is in
dontAsk
mode
, the teammate starts in
Manual mode
instead. For a split-pane teammate of a lead in Manual or
dontAsk
mode, this requires Claude Code v2.1.317 or later.
An
in-process
teammate runs under the lead’s live allow and deny rules, so
--disallowedTools
,
--tools
, and
--allowedTools
all apply to it. For a split-pane teammate, check each flag:
--disallowedTools
and
--tools
: the teammate starts with the lead’s command-line deny rules and tool list. Requires Claude Code v2.1.309 or later.
--allowedTools
: Claude Code doesn’t pass this flag to a split-pane teammate, so an action you allowed with it alone isn’t pre-approved there. To approve those actions ahead of time, put the rules under
permissions.allow
in
--settings
when you start the lead. For example, run
claude --settings '{"permissions":{"allow":["Bash(npm *)"]}}'
in your shell. The rules apply to the lead and each split-pane teammate for that session.
Teammate permission prompts appear in the lead session, so approve them there yourself. You don’t need to approve
a teammate’s plan
.
###### Messages between agents
A message that a teammate or
one of your other Claude Code sessions
sends with
SendMessage
can’t answer a permission prompt on your behalf.
In
auto mode
, the classifier applies two checks to messages between agents:
It treats an approval claim relayed from another agent as untrusted input rather than confirmation from you.
It reviews
SendMessage
messages before Claude Code delivers them, including structured protocol messages such as a shutdown request. A message it blocks isn’t delivered. Before you rely on this review, check
which messages skip it
.
##### Context and communication
Each teammate has its own context window. When spawned, a teammate loads the same project context as a regular session: CLAUDE.md, MCP servers, and skills. If you start the lead with
--setting-sources
, teammates load from the same restricted list of sources. Before v2.1.281,
split-pane
teammates loaded every settings source.
A teammate also receives the spawn prompt from the lead. The lead’s conversation history does not carry over.
How teammates share information:
Automatic message delivery
: when teammates send messages, they’re delivered automatically to recipients.
Idle notifications
: when a teammate finishes and stops, it automatically notifies the lead and includes its final answer in the notification. A teammate whose turn ends on an API error notifies the lead that it failed and includes the error text.
Shared task list
:
agents that have the Task tools
can see task status and claim available work.
Teammate messaging
: send a message to one specific teammate by name. To reach everyone, send one message per recipient.
The lead assigns every teammate a name when it spawns them, and any teammate can message any other by that name. To get predictable names you can reference in later prompts, tell the lead what to call each teammate in your spawn instruction.
##### Token usage
Agent teams use significantly more tokens than a single session. Each teammate has its own context window, and token usage scales with the number of active teammates. For research, review, and new feature work, the extra tokens are usually worthwhile. For routine tasks, a single session is more cost-effective. See
agent team token costs
for usage guidance.
An in-process teammate’s requests fall outside the main conversation’s
cache TTL bucket
, so its cache holds for five minutes by default, including on a Claude subscription. To keep it for an hour, set
subagentPromptCacheTtl
to
1h
. The API bills 1-hour cache writes at a higher rate.
#### Use case examples
These examples show how agent teams handle tasks where parallel exploration adds value.
##### Run a parallel code review
A single reviewer tends to gravitate toward one type of issue at a time. Splitting review criteria into independent domains means security, performance, and test coverage all get thorough attention simultaneously. The prompt assigns each teammate a distinct lens so they don’t overlap:
Spawn three teammates to review PR #142:
- One focused on security implications
- One checking performance impact
- One validating test coverage
Have them each review and report findings.
Each reviewer works from the same PR but applies a different filter. The lead synthesizes findings across all three after they finish.
##### Investigate with competing hypotheses
When the root cause is unclear, a single agent tends to find one plausible explanation and stop looking. The prompt fights this by making teammates explicitly adversarial: each one’s job is not only to investigate its own theory but to challenge the others’.
Users report the app exits after one message instead of staying connected.
Spawn 5 agent teammates to investigate different hypotheses. Have them talk to
each other to try to disprove each other's theories, like a scientific
debate. Update the findings doc with whatever consensus emerges.
The debate structure is the key mechanism here. Sequential investigation suffers from anchoring: once one theory is explored, subsequent investigation is biased toward it.
With multiple independent investigators actively trying to disprove each other, the theory that survives is much more likely to be the actual root cause.
#### Best practices
##### Give teammates enough context
Teammates load project context automatically, including CLAUDE.md, MCP servers, and skills, but they don’t inherit the lead’s conversation history. See
Context and communication
for details. Include task-specific details in the spawn prompt:
Spawn a security reviewer teammate with the prompt: "Review the authentication module
at src/auth/ for security vulnerabilities. Focus on token handling, session
management, and input validation. The app uses JWT tokens stored in
httpOnly cookies. Report any issues with severity ratings."
##### Choose an appropriate team size
There’s no hard limit on the number of teammates, but practical constraints apply:
Token costs scale linearly
: each teammate has its own context window and consumes tokens independently. See
agent team token costs
for details.
Coordination overhead increases
: more teammates means more communication, task coordination, and potential for conflicts
Diminishing returns
: beyond a certain point, additional teammates don’t speed up work proportionally
Start with 3-5 teammates for most workflows. This balances parallel work with manageable coordination. If you have 15 independent tasks, 3 teammates is a good starting point.
Scale up only when the work benefits from having teammates work simultaneously. Three focused teammates often outperform five scattered ones.
##### Size tasks appropriately
Too small
: coordination overhead exceeds the benefit
Too large
: teammates work too long without check-ins, increasing risk of wasted effort
Just right
: self-contained units that produce a clear deliverable, such as a function, a test file, or a review
The lead breaks work into tasks and assigns them to teammates automatically. If it isn’t creating enough tasks, ask it to split the work into smaller pieces. Having 5-6 tasks per teammate keeps everyone productive and lets the lead reassign work if someone gets stuck.
##### Wait for teammates to finish
Sometimes the lead starts implementing tasks itself instead of waiting for teammates. If you notice this:
Wait for your teammates to complete their tasks before proceeding
##### Start with research and review
If you’re new to agent teams, start with tasks that have clear boundaries and don’t require writing code: reviewing a PR, researching a library, or investigating a bug. These tasks show the value of parallel exploration without the coordination challenges that come with parallel implementation.
##### Avoid file conflicts
Two teammates editing the same file leads to overwrites. Break the work so each teammate owns a different set of files.
##### Monitor and steer
Check in on teammates’ progress, redirect approaches that aren’t working, and synthesize findings as they come in. Letting a team run unattended for too long increases the risk of wasted effort.
#### Troubleshooting
##### Teammates not appearing
If teammates aren’t appearing after you ask Claude to spawn them:
In in-process mode, teammates appear in the agent panel below the prompt input. Use the up and down arrow keys to select one, then press Enter to view it.
A teammate row that disappeared after sitting idle has been hidden, not stopped. Idle rows hide 30 seconds after the whole panel goes idle and reappear on the teammate’s next turn. When more than three teammates are idle, their surplus rows collapse into a single
N idle agents
row that Enter expands. Send the teammate a message by name to bring a hidden row back.
Check that the task you gave Claude was complex enough to warrant a team. Claude decides whether to spawn teammates based on the task.
If you explicitly requested split panes, ensure tmux is installed and available in your PATH on macOS, Linux, or WSL:
which
tmux
For iTerm2, verify the
it2
CLI is installed and the Python API is enabled in iTerm2 preferences.
##### Claude spawns teammates instead of subagents
While agent teams are enabled, a subagent that Claude names in the lead’s session launches as a teammate. Claude
can name subagents on its own
, so this can happen during delegation you never framed as team work.
To make named subagents launch as subagents again, turn agent teams off by setting
CLAUDE_CODE_EXPERIMENTAL_AGENT_TEAMS
to
0
:
settings.json
{
"env"
: {
"CLAUDE_CODE_EXPERIMENTAL_AGENT_TEAMS"
:
"0"
}
}
You don’t need to start a new session: Claude Code reapplies settings-file
env
values to the running session when you save, and rereads the variable each time Claude spawns a subagent, so the next subagent Claude names launches as a subagent.
Setting the variable to
0
in your user
settings.json
overrides a shell export. Other settings sources can still enable agent teams:
Higher-precedence settings files
: project settings, local settings, and a
--settings
payload apply after user settings, so an
env
entry that sets the variable to
1
in any of them wins. See
Settings precedence
.
Managed settings
:
managed settings
apply after every other source. If your organization enables agent teams there, ask your administrator to change the managed value.
After the change, Claude may still name subagents, and the name keeps working as a
SendMessage
address
. Claude receives each subagent’s result when it completes.
##### Too many permission prompts
Teammate permission requests bubble up to the lead, which can create friction. Pre-approve common operations in your
permission settings
before spawning teammates to reduce interruptions.
##### Agents stopping early
Teammates may stop after encountering errors. Check their output by selecting the teammate in the agent panel and pressing Enter in in-process mode, or by switching to its pane in
split-pane mode
, then either:
Give them additional instructions directly
Spawn a replacement teammate to continue the work
A message from the lead or another teammate wakes an in-process teammate that is waiting to retry a failed API request, so it retries immediately instead of waiting for the full retry delay.
The lead can stop early too, deciding the team is finished before all tasks are actually complete. If that happens, tell it to keep going.
##### Orphaned tmux sessions
How you stop teammates still running in tmux after the lead’s session ends depends on where you started the lead:
Inside tmux
: close the teammate panes in your own tmux window
Outside tmux
: the panes are in a session named
claude-swarm
on a separate tmux server, which you reach with tmux’s
-L
flag
To end a leftover
claude-swarm
session, follow these steps in your shell:
1
Find the server's socket
List tmux’s sockets, and look for any named
claude-swarm-
followed by the lead’s process ID:
ls
"${
TMUX_TMPDIR
:-/
tmp
}/tmux-$(
id
-u
)/"
2
Check that the lead has exited
Replace
<lead-pid>
with the process ID from the socket name:
ps
-p
<
lead-pi
d
>
Continue if the output shows only a header line. If it lists a process, skip this socket so you don’t end a team that’s still running.
3
End the session
Use the same
<lead-pid>
value to end the
claude-swarm
session:
tmux
-L
claude-swarm-
<
lead-pi
d
>
kill-session
-t
claude-swarm
If you see
no server running
, the session has already ended.
#### Limitations
Agent teams are experimental. Current limitations to be aware of:
Exiting and resuming leaves in-process teammates stopped
: if the lead can’t reach a teammate afterward, tell it to spawn a new one.
Task status can lag
: teammates sometimes fail to mark tasks as completed, which blocks dependent tasks. If a task appears stuck, check whether the work is actually done and update the task status manually or tell the lead to nudge the teammate.
Shutdown can be slow
: teammates finish their current request or tool call before shutting down, which can take time.
One team per session
: a session has exactly one team, scoped to that session. You can’t create additional named teams or share a team across sessions.
No nested teams
: teammates cannot spawn their own teammates. Only the lead can manage the team.
No background subagents from in-process teammates
: an in-process teammate’s own subagents run in the foreground, because a teammate’s background work can’t outlive the lead’s process. Claude Code returns an error when a teammate spawns a subagent whose definition sets
background: true
. A teammate’s
run_in_background: true
request also fails, either with an error or by running silently in the foreground. Subagents launched from the main conversation follow the
background default
.
Lead is fixed
: the main session is the lead for its lifetime. You can’t promote a teammate to lead or transfer leadership.
No per-teammate permission modes at spawn
: teammates start with the permission mode described under
Permissions
.
Split panes require tmux or iTerm2
: the default in-process mode works in any terminal.
#### Next steps
Explore related approaches for parallel work and delegation:
Lightweight delegation
:
subagents
spawn helper agents for research or verification within your session, better for tasks that don’t need inter-agent coordination
Messaging between your own sessions
:
cross-session messaging
lets Claude pass findings between the sessions you run yourself
Manual parallel sessions
:
Git worktrees
let you run multiple Claude Code sessions yourself without automated team coordination

## Source (commands): https://docs.claude.com/en/docs/claude-code/commands

Commands - Claude Code Docs
#### Documentation Index
Fetch the complete documentation index at:
/docs/llms.txt
Use this file to discover all available pages before exploring further.
Skip to main content
Assistant
Responses are generated using AI and may contain mistakes.
Commands control Claude Code from inside a session. They provide a quick way to switch models, manage permissions, clear context, run a workflow, and more.
Type
/
to see the commands available to you, or type
/
followed by letters to filter.
How the command menu matches what you type
covers highlighting, typos, and the few commands Claude Code hides from the menu until you type their full name.
A command is only recognized at the start of your message. Text that follows the command name becomes its arguments. At the terminal prompt, you can start one message with several
skills
: typing
/skill-a /skill-b do XYZ
loads both skills and passes the trailing text to each as arguments. Up to six skills can be chained.
If you send a command while Claude is responding, Claude Code queues it and runs it after the current turn finishes. Claude Code runs some commands immediately without interrupting the response, such as
/status
,
/tasks
, and
/usage
. In
fullscreen rendering
, Claude Code also opens dialog commands such as
/theme
and
/help
immediately. Before v2.1.234, Claude Code queued those dialogs until the turn finished.
#### Commands across a typical workflow
Most commands are useful at a specific point in a session, from setting up a project to shipping a change.
##### First session in a repo
In your first session in a repository, run
/init
to generate a starter
CLAUDE.md
, then
/memory
to refine it, unless the repository already has an
AGENTS.md
. Use
/mcp
to set up any servers the project needs, ask Claude to create any
subagents
you want, and run
/permissions
to set your approval rules.
##### During a task
Before a large change in your task, run
/plan
to have Claude write a plan.
/model
and
/effort
adjust which model you’re using and how much reasoning it applies. When the conversation gets long,
/context
shows what’s filling the window and
/compact
summarizes it to free space. Use
/btw
for a side question that shouldn’t add to the conversation history.
##### Run work in parallel
Claude delegates side tasks to
subagents
, and
/tasks
lists the current session’s background work, including subagents that have finished.
/background
detaches the whole session to keep running as a
background agent
and frees your terminal. For a large change that spans the codebase,
/batch
decomposes it into independent units and runs each in its own
worktree
. See
Run agents in parallel
for how these approaches relate.
##### Before you ship
Before you ship, run
/diff
to see what changed.
/code-review
checks the current diff for correctness bugs and can apply the findings with
--fix
; pass a PR number, such as
/code-review high 1234
, to review a pull request instead.
/review
is an alias.
/code-review ultra
runs a multi-agent review in the cloud.
/security-review
checks the diff for security vulnerabilities.
##### Between sessions
To start fresh on a new task while keeping project memory, run
/clear
.
/resume
returns to an earlier conversation,
/branch
branches the current one to try a different direction, and
/fork
copies it into a new
background session
.
/teleport
pulls a cloud session into this terminal, and
/remote-control
lets you continue this local session from another device.
##### When something is wrong
When something goes wrong in a session,
/rewind
rolls code and conversation back to a checkpoint.
/doctor
runs a setup checkup that diagnoses installation and configuration issues and can fix them,
/debug
diagnoses runtime issues, and
/feedback
reports a bug with session context attached.
#### All commands
The table below lists all the commands included in Claude Code. Most are built-in commands whose behavior is coded into the CLI. Two kinds of entries are marked:
Skill
: a bundled skill. It works like skills you write yourself: a prompt handed to Claude.
Workflow
: a bundled
dynamic workflow
that fans work out across many subagents and runs in the background.
To add your own commands, see
skills
.
In the table below,
<arg>
indicates a required argument and
[arg]
indicates an optional one.
Not every command appears for every user. Availability depends on your platform, plan, and environment. For example,
/upgrade
doesn’t show on Enterprise plans.
Command
Purpose
/access
Open a read-only list of the verification programs your account is in, such as the
Cyber Verification Program
. Requires a Claude subscription and Claude Code v2.1.334 or later
/add-dir <path>
Add a working directory for file access. Type a partial path to see matching directory suggestions; press
Tab
to accept one. Most
.claude/
configuration
isn’t discovered
from the added directory. You can’t add most
network paths
, such as
\\server\share
. After a successful add, your
DirectoryAdded
hooks
run. If you run
/add-dir
while Claude is responding, Claude’s next tool call can access the directory once you confirm the add
/advisor [model|off]
The advisor is deprecated and turns off starting in January 2027. Enable or disable the
advisor tool
, which consults a second model for guidance at key moments during a task. Accepts
fable
,
opus
,
sonnet
, or a full model ID.
fable
requires
Fable access
/agents
Print a reminder to ask Claude to create or manage
subagents
, or to edit
.claude/agents/
or
~/.claude/agents/
directly. On v2.1.197 and earlier, opens an interactive interface for creating and managing subagent configurations
/artifact-capabilities
Skill
.
Load the reference for the runtime capabilities a published
artifact
can use, such as
calling your connectors
or
offering a file download
, including which ones your account has. Offered in some sessions that have
artifacts
/artifact-diagramming
Skill
.
Load diagramming guidance for Claude to follow in
artifacts
: when a diagram helps, what to draw, and how to write inline SVG that stays legible in light and dark themes. Offered in some sessions that have
artifacts
. Requires Claude Code v2.1.221 or later
/artifacts
List the
artifacts
you own or that are shared with you, then attach one to the session, open it in your browser, or copy its link. Available where
artifacts
are
/auto-mode-setup
Draft
autoMode.environment
entries
from your project and recent sessions, then review the draft and save it to your user settings. On a Pro, Max, Ultra, or Team plan, requires Claude Code v2.1.228 or later, or v2.1.233 or later on native Windows. On an Enterprise plan or with a Claude Console API key, requires v2.1.283 or later. If the command is missing, see
/auto-mode-setup
returns “Unknown command”
/autocompact [auto|<tokens>]
Set the auto-compact window: how full the context window gets before Claude Code compacts automatically. Pass a size such as
500k
, or
auto
to return to the window tuned for your model. Claude Code saves the value to user settings and applies it to the current session. See
Set the auto-compact window
for accepted values and what overrides it. Without an argument, opens a dialog that shows the current window. Requires Claude Code v2.1.221 or later
/autofix-pr [prompt]
Spawn a
cloud session
that watches the current branch’s PR and pushes fixes when CI fails or reviewers leave comments. Detects the open PR from your checked-out branch with
gh pr view
; to watch a different PR, check out its branch first. By default the cloud session is told to fix every CI failure and review comment; pass a prompt to give it different instructions, for example
/autofix-pr only fix lint and type errors
. Requires the
gh
CLI and access to
cloud sessions
/background [prompt]
Detach the current session to run as a
background agent
and free this terminal. Pass a prompt to send one more instruction before detaching. Monitor the session with
claude agents
. To copy the conversation into a new background session while this one keeps running, use
/fork
. While a
/ship
or
/steward
watch is on, see
Messages during a watch
. Alias:
/bg
/batch <instruction>
Skill
.
Orchestrate large-scale changes across a codebase in parallel. Researches the codebase, decomposes the work into 5 to 30 independent units, and presents a plan. Once approved, spawns one
background subagent
per unit in an isolated
worktree
. Each subagent implements its unit, runs tests, and opens a PR or reports what happened. Requires a git repository or a
WorktreeCreate
hook
that creates the worktrees. Outside a git repository,
/batch
requires Claude Code v2.1.281 or later. Example:
/batch migrate src/ from JavaScript to TypeScript
/big-bets [area or idea]
Start a cloud session to find the
work that could make or save you the most money
. Rolling out gradually, so check whether your
/
menu lists it. Requires Claude Code v2.1.354 or later
/branch [name]
Create a branch of the current conversation at this point, so you can try a different direction without losing the conversation as it stands. Switches you into the branch and preserves the original, which you can return to with
/resume
. To run a copy as a separate
background session
instead of switching into it, use
/fork
; to hand a side task to a
subagent
that reports back into this conversation, use
/subtask
/btw [question]
Ask a
side question
about the current session without adding to the conversation
/buddy
From December 15 through January 3 UTC, hatch or pick a
virtual pet
that sits beside the message box. Requires a Pro, Max, or Ultra plan. In the terminal, use Claude Code v2.1.347 or later and
fullscreen mode
/bug [report]
Report a bug or share your conversation. You choose how much session history to include and confirm on a consent screen before anything is sent. When you’re signed in to Anthropic on a first-party connection, the report goes to Anthropic; on a third-party provider, or without Anthropic credentials, Claude Code writes the report to a
local archive under
~/.claude/feedback-bundles/
that you forward yourself. In the
VS Code extension
,
/bug
opens the extension’s own feedback dialog instead; requires Claude Code v2.1.229 or later. When you run it while Claude is responding, Claude Code opens the dialog immediately. Before v2.1.232, Claude Code queued the command until the turn finished. Alias:
/share
. Before v2.1.212,
/bug
and
/share
were aliases of
/feedback
/cd <path>
Move this session to a new working directory, keeping the conversation. Type a partial path to see matching directory suggestions; press
Tab
to accept one. For what Claude Code applies from the new directory as soon as you move, and how
/cd
differs from
/add-dir
, see
Move the session to another directory
/changelog
Browse and search the release notes for each version. Requires Claude Code v2.1.345 or later. Alias:
/release-notes
/chrome
Configure
Claude in Chrome
settings
/claude-api [migrate|upgrade|api-version|managed-agents-onboard|managed-agents-secure|prompt-audit|harness-audit|cost-optimize|latency-optimize|build-eval|hillclimb|preserved-thinking-migration]
Skill
.
Load
Claude API
and
Managed Agents
reference material for your project’s language. For what each subcommand does and the version it requires, see
Work on Claude API projects
/claude-approvals [what to change or explain]
Skill
.
Edit, explain, or tune a
Claude Approvals
policy file or classifier. Requires Claude Code v2.1.331 or later and
feature-flag fetching
/claude-in-chrome [task]
Skill
.
Have Claude carry out a task in your browser, such as testing a page, filling a form, or reading console logs, through
Claude in Chrome
. Available when Chrome integration is enabled for the session, for example with
claude --chrome
, or when Claude Code can offer to
install the extension
/clear [name]
Start a new conversation with empty context. Pass a name to label the previous conversation in the
/resume
picker. To free up context while continuing the same conversation, use
/compact
instead. Resume the previous conversation with
/resume
, or, in the same Claude Code process, restore it from
the rewind menu’s previous-session entry
. Aliases:
/reset
,
/new
/code-review [low|medium|high|xhigh|max|ultra] [--fix] [--comment] [--include-nits] [--include-pre-existing] [--max-findings n|all|default] [pr#|branch|path]
Skill
.
Review the current diff, or a PR number, branch, or path you pass, for correctness bugs. Pass
--fix
to have Claude apply the findings,
--comment
to post them on the GitHub PR or GitLab merge request, or
ultra
to run a deep
cloud review
. See
Review locally with
/code-review
for the effort levels, the
--post
flag, version requirements, targeting, and how it relates to
/simplify
. Alias:
/review
/color [color|default]
Set the prompt bar color for the current session. Available colors:
red
,
blue
,
green
,
yellow
,
purple
,
orange
,
pink
,
cyan
. Use
default
to reset, or run with no argument to pick a random color. When
Remote Control
is connected, the color syncs to claude.ai/code. Also available in non-interactive mode (
-p
)
/compact [instructions]
Free up context by summarizing the conversation so far. Optionally pass focus instructions for the summary. See
how compaction handles rules, skills, and memory files
/config [key=value ...]
Open the
Settings
interface to adjust preferences. Pass
key=value
pairs to set a setting directly, for example
/config verbose=true
,
/config theme=dark
, or
/config model=sonnet
. That form also works in non-interactive mode (
-p
) and from the Claude mobile app via
Remote Control
. It can’t turn on a setting that needs your confirmation in the panel, such as
autoContinueAtUsageLimit
. Run
/config --help
to list the keys it accepts. Alias:
/settings
/context [all]
Visualize current context usage as a colored grid. Shows optimization suggestions for context-heavy tools, memory bloat, and capacity warnings. When the conversation exceeds the context window, the output includes a
warning
showing how far over the limit you are and which command frees space. In
fullscreen mode
,
/context
collapses the per-item breakdown to keep the grid visible. Pass
all
to expand it
/copy [N]
Copy the last assistant response to clipboard. Pass a number
N
to copy the Nth-latest response:
/copy 2
copies the second-to-last. When code blocks or blockquotes are present, shows an interactive picker to select individual blocks or the full response. Press
w
in the picker to write the selection to a file instead of the clipboard, which is useful over SSH
/cost
Alias for
/usage
/dataviz [request]
Skill
.
Design guidance for charts, graphs, and dashboards. Claude picks the chart form for the data, assigns color by role, validates the palette for colorblind safety and contrast with a bundled script, and applies mark, interaction, and accessibility rules. Uses a brand-neutral placeholder palette that you replace with your own
/debug [description]
Skill
.
Enable debug logging for the current session and troubleshoot issues by reading the session debug log. Debug logging is off by default unless you started with
claude --debug
, so running
/debug
mid-session starts capturing logs from that point forward. Optionally describe the issue to focus the analysis
/deep-research <question>
Workflow
.
Fan out web searches on a question, fetch and cross-check sources, and synthesize a cited report
/design [brief]
Skill
.
Draft UI mockups, screen flows, landing pages, or posters as artboards on one canvas, published as a Claude Design
artifact
, for example
/design a settings screen for a mobile banking app
. You edit the artboards in a desktop browser, and your edits save automatically. You can export each artboard as PNG or PDF. Requires Claude Code v2.1.265 or later, a session where
artifacts are available
, and an account where the
Design template is available
; if your organization has turned that template off,
/design
doesn’t draft designs. Available on the Anthropic API. On Amazon Bedrock, Google Cloud’s Agent Platform, Microsoft Foundry, and Claude Platform on AWS, artifacts aren’t available, so the command is unavailable there
/design consent
,
/design revoke
,
/design-login
Removed in v2.1.349, because standalone Claude Design at claude.ai/design has closed.
/design-sync
no longer needs them. On earlier versions, run
/design-login
if
/design-sync
asks for it
/design-sync [hint]
Skill
.
Publish your repo’s React design system to claude.ai as a
Design System artifact
. Optionally name the design system, for example
/design-sync Acme DS
. Publishing an artifact requires Claude Code v2.1.329 or later and a session that
meets the requirements
. Otherwise, the sync stops. The command is unavailable on
third-party providers
and through a
Claude apps gateway
/desktop
Continue the current session in the Claude Code Desktop app. See the
/desktop
requirements
for supported platforms, sign-ins, and their minimum versions. Alias:
/app
/diff
Review the changes in your working tree, including the edits Claude has made so far. See
Review changes with /diff
/doctor [prompt-audit [path]]
Skill
.
Run a setup checkup that diagnoses installation, settings, extension, and
CLAUDE.md
problems and proposes fixes that Claude applies after you confirm. For what the checkup covers, or to audit your instructions with
prompt-audit
instead, see
Check your setup with
/doctor
. The
prompt-audit
subcommand requires Claude Code v2.1.283 or later. Alias:
/checkup
/effort [level|auto|status|ultracode [on|off]]
Set the
effort level
:
low
to
xhigh
,
max
, or
auto
;
status
prints it.
ultracode
or
ultracode on
turns
ultracode
on for the session, and
ultracode off
turns it off; the
ultracode
key persists.
max
is session-only. The
on
and
off
arguments require Claude Code v2.1.284 or later. If you run
/effort
while Claude is working, see
when the new level starts
. Works in
-p
on v2.1.205 or later
/eval-builder [question]
Skill
.
Test
/code-review
on your repository’s past bugs and tune
REVIEW.md
from the results, or
test a Claude Approvals custom classifier
. Requires a Claude subscription sign-in, Claude Code v2.1.346 or later, and
feature-flag fetching
/exit
Exit the CLI. In an attached
background session
, this detaches and the session keeps running. Alias:
/quit
/export [filename]
Export the current conversation as plain text. With a filename, writes directly to that file, and on v2.1.327 or later refuses one that already exists. Without, opens a dialog to copy to clipboard or save to a file
/fast [on|off]
Toggle
fast mode
on or off, including
while Claude is working
. Availability in non-interactive mode with
-p
is limited; see
Toggle fast mode
/feedback [report]
Send product feedback about Claude Code. Opens the same dialog as
/bug
, with the same consent step, sending rules, and mid-turn behavior. For feedback drafts that Claude saved earlier, see
SendFeedback tool behavior
/fewer-permission-prompts
Skill
.
Scan your transcripts for common read-only Bash and MCP tool calls, then add a prioritized allowlist to project
.claude/settings.json
to reduce permission prompts
/focus
Toggle the focus view, which shows only your last prompt, a one-line tool-call summary with edit diffstats, and the final response. In the terminal,
/focus
requires
fullscreen rendering
and stays in effect across sessions; set
viewMode
in settings to override it. From a Remote Control client,
/focus
lasts for the current session only
and requires Claude Code v2.1.281 or later
/fork [prompt]
Copy the current conversation
into a new background session and keep working here. Pass a prompt and the copy starts working on it immediately; without one it waits in agent view for its first prompt. Except when the copy
edits in place
, Claude Code instructs it to create a worktree of its own before making code changes; the isolation instruction requires Claude Code v2.1.221 or later. To hand a side task to a subagent whose result comes back into this conversation, use
/subtask
; to switch into a copy yourself, use
/branch
. When
agent view is turned off
,
/fork
starts a
forked subagent
instead
/goal [condition|clear]
Set a
goal
: Claude keeps working across turns until the condition is met or the goal
clears for another reason
. With no argument, shows the current or most recently met goal.
clear
,
stop
,
off
,
reset
,
none
, or
cancel
removes an active goal early
/heapdump
Write a JavaScript heap snapshot and a memory breakdown to
~/Desktop
, or your home directory on Linux without a Desktop folder, for diagnosing high memory usage. Attach only the
-diagnostics.json
file when reporting a memory issue; the
.heapsnapshot
contains your full conversation and credentials, so don’t share it.
Hidden from the command menu
; type it in full. See
what to do with the output
/help
Show help and available commands
/hooks
View
hook
configurations
/ide
Manage IDE integrations and show status
/import [codex|gemini|cursor] [--dry-run] [--yes]
Bring configuration from OpenAI Codex, Google Gemini CLI, or Cursor on your machine into Claude Code, including instruction files, MCP servers, commands, subagents, and skills. In
non-interactive mode
with
-p
,
/import
lists what it found and gives you the command that confirms the import. Add
--dry-run
to preview without writing anything, or
--yes
to skip the interactive picker. Not available on Amazon Bedrock, Google Cloud’s Agent Platform, Microsoft Foundry, or Claude Platform on AWS, or through a
Claude apps gateway
. Also unavailable when you turn off
feature-flag fetching
. Importing from Cursor requires v2.1.265 or later
/init
Initialize project with a
CLAUDE.md
guide. Set
CLAUDE_CODE_NEW_INIT=1
for an interactive flow that also walks through skills, hooks, and personal memory files. If
/init
finds OpenAI Codex or Google Gemini CLI configuration, it offers to carry it over with
/import
/insights
Generate an HTML report analyzing your recent sessions on this machine: which projects you work in, how you use Claude Code, where things go wrong, and features to try. Not available in
cloud sessions
. See
Analyze your usage patterns
for the report location, retention, and cost
/install-github-app
Install the Claude GitHub App for a repository, with an optional step to set up
GitHub Actions
workflows and secrets. Walks you through selecting a repo and configuring the integration. Works only with github.com repositories. When your repository’s git remote is on gitlab.com or bitbucket.org, the command prints a notice and exits instead of starting setup. To run Claude Code from GitLab pipelines, see
GitLab CI/CD
/install-slack-app
Install the Claude Slack app. Opens a browser to complete the OAuth flow
/keybindings
Open your
keyboard shortcuts
file
/list-agents
List the subagents,
agent team
teammates, and other Claude Code sessions Claude can message, with the name to use for each. See
cross-session messaging
. Also available as
/peers
. Teammate rows and the first line showing this session’s own name require v2.1.239 or later. Available only in sessions where
cross-session messaging is enabled
/login
Sign in to your Anthropic account
/logout
Sign out from your Anthropic account
/loop [interval] [prompt]
Skill
.
Run a prompt repeatedly while the session stays open. Omit the interval and Claude
self-paces between iterations
. Omit the prompt and Claude runs the
built-in maintenance prompt
or your
loop.md
. Example:
/loop 5m check if the deploy finished
. See
Run prompts on a schedule
. Alias:
/proactive
/mcp [(reconnect|enable|disable) (<server>|all)]
Manage MCP server connections and OAuth authentication. Run with no argument to open the interactive list, or pass
reconnect
,
enable
, or
disable
with a server name or
all
to change connection state without opening it.
reconnect all
retries every server that failed or needs authentication
. In non-interactive mode (
-p
),
/mcp
with no argument prints a text summary of server status
/memory
Edit
CLAUDE.md
files, enable or disable
auto memory
, and view auto memory entries
/mobile
Show QR code to download the Claude mobile app. Aliases:
/ios
,
/android
/model [model]
Switch the AI model and save it as your default for new sessions. For models that support it, use left/right arrows to
adjust effort level
. With no argument, opens a picker; press
s
on a row to switch for the current session only. See
when the new model starts
. Before v2.1.242, it could wait. With
-p
, pass a model argument, which isn’t saved as your default; requires v2.1.205 or later
/motion [brief]
Skill
.
Make a new animation from your brief as a
Claude Motion
artifact, for example
/motion an explainer of how our deploy pipeline works
. Available in local sessions in the
Desktop app
and in Anthropic-hosted
cloud sessions
, not in the terminal or IDE extensions. Requires Claude Code v2.1.323 or later and a Team or Enterprise account where the
Motion template is available
/notifications
List this session’s notifications, such as an expiring login or an MCP server that needs sign-in. Rolling out gradually, so check whether your
/
menu lists it. Requires Claude Code v2.1.348 or later
/output-style [style]
List
output styles
or switch to one, for example
/output-style concise
. See
Change your output style
. Requires Claude Code v2.1.269 or later
/passes
Share a free week of Claude Code with friends. Only visible if your account is eligible
/permissions
Manage allow, ask, and deny rules for tool permissions. Opens an interactive dialog where you can view rules by scope, add or remove rules, manage working directories, and review
recent auto mode denials
. You can also view and edit
auto mode classifier rules
from the dialog’s
Auto mode
tab. In the desktop app, edit your
settings files
instead. Alias:
/allowed-tools
/plan [open|description]
Have Claude write a plan before it starts the work, in
plan mode
or
a sidebar
. Pass an optional description to start with that task, for example
/plan fix the auth bug
. To open the session’s plan in the sidebar or your editor, run
/plan open
in a local terminal session. When
/plan open
uses your editor, Claude Code also turns on plan mode
/plugin [subcommand]
Manage Claude Code
plugins
. Run with no argument to open the plugin menu, or pass a subcommand such as
list
,
install
,
enable
, or
disable
to act directly. Claude Code can activate a plugin during the install; the
install summary
tells you whether it did or whether to run
/reload-plugins
/plugin-authoring
Load the reference Claude works from to
write a mod
. Claude can load it on its own when you ask for a mod. This is a skill from a
built-in plugin
, which you can turn off in
/plugin
. Requires Claude Code v2.1.287 or later
/powerup
Discover Claude Code features through quick interactive lessons with animated demos
/pr-comments [PR]
Removed in v2.1.91. Ask Claude directly to view pull request comments instead. On earlier versions, fetches and displays comments from a GitHub pull request; automatically detects the PR for the current branch, or pass a PR URL or number. Requires the
gh
CLI
/privacy-settings
View and update your privacy settings or get a link to them on claude.ai. Only available for Pro, Max, and Ultra plan subscribers
/project [id|address|clear] [--save]
Set the claude.ai Project for this session’s usage reports. Requires Claude Code v2.1.345 or later and
feature-flag fetching
. Available on Enterprise plans, depending on your organization’s
data and compliance setup
. See
Set the claude.ai Project for a session
/radio
Open Claude FM lo-fi radio in your browser. Prints the stream URL when no browser is available
/rate-limit-options
Show ways to keep working when a claude.ai usage limit blocks a request: wait and
continue automatically when the limit resets
, add
usage credits
, or upgrade your plan. Claude Code can also open this menu on its own when you hit a limit at your own terminal. See
Turn automatic continue off
. Requires a claude.ai subscription. The wait-and-continue rows require Claude Code v2.1.234 or later
/recap
Generate a one-line summary of the current session on demand. See
Session recap
for the automatic recap that appears after you’ve been away
/reload-plugins [--force]
Reload all active
plugins
to apply pending changes without restarting. Reports counts for each reloaded component and flags any load errors. When the reload would change which MCP tools are loaded and invalidate the prompt cache, the command warns and skips unless you pass
--force
. Also available in non-interactive mode (
-p
), the Agent SDK, and the desktop app, where it runs only on input typed directly into the session and doesn’t apply plugin MCP server changes; requires Claude Code v2.1.260 or later. See
Apply plugin changes without restarting
/reload-skills
Re-scan
skill
and command directories so skills added or changed on disk during the session become available without restarting. Reports how many skills are available and how many were added or removed
/remote-control
Make this session available for
Remote Control
from claude.ai. Running it while signed out prints that Remote Control requires a claude.ai subscription and tells you how to sign in. Alias:
/rc
/remote-env
Choose the default
cloud environment
for cloud sessions you start from the CLI
/rename [name]
Rename the current session and show the name on the prompt bar. Without a name, auto-generates one from conversation history. Also available in non-interactive mode (
-p
). Claude Code caps the name at 200 characters and replaces its control characters and most invisible characters with spaces. If that leaves the name empty, you see
That name is empty once invisible characters are removed. Usage: /rename <name>
/restart
Restart Claude Code and resume this session, which applies an installed update. Run it when the footer offers it after an update installs. Requires a Pro, Max, or Ultra plan and a native install on macOS or Linux, not WSL. Requires Claude Code v2.1.288 or later. Alias:
/update
/resume [session]
Resume a conversation by ID or name, or open the session picker.
Background sessions
appear in the picker marked with
bg
. Resuming one that is still running, from the picker or by ID or name,
opens that session
: your current conversation moves to the background and this terminal attaches to the running one. Press
←
on an empty prompt to return to agent view, which also lists the conversation you left. Before v2.1.285, Claude Code refused and told you to open the session with
claude attach
or stop it first. Alias:
/continue
/review [low|medium|high|xhigh|max|ultra] [--fix] [--comment] [--include-nits] [--include-pre-existing] [--max-findings n|all|default] [pr#|branch|path]
Alias of
/code-review
: reviews the current diff, or a PR number, branch, or path you pass, such as
/review 1234
, and takes the same effort levels and flags. For a deep cloud review, use
/code-review ultra
/rewind
Rewind the conversation and/or code to a previous point, or summarize from a selected message. See
checkpointing
. Aliases:
/checkpoint
,
/undo
/run
Skill
.
Launch and drive your project’s app to see a change working, not only passing tests. See
Run and verify your app
/run-skill-generator
Skill
.
Teach
/run
and
/verify
how to build, launch, and drive your project’s app from a clean environment by writing a per-project
skill
/sandbox
Toggle
sandbox mode
. Available on supported platforms only
/schedule [description]
Create, update, list, or run
cloud scheduled tasks
, formerly routines. Claude walks you through the setup conversationally. You can also ask about a
scheduled task’s recent runs
. Alias:
/routines
/scroll-speed
Adjust mouse wheel
scroll speed
interactively. Available in
fullscreen rendering
only and not in the JetBrains IDE terminal
/security-review
Analyze the changes on your current branch for security vulnerabilities. Reviews the diff between your branch and origin’s default branch, identifying risks like injection, auth issues, and data exposure. Needs an
origin
remote; if the review fails with an
ambiguous argument
error, see the
error reference
/setup-bedrock
Configure
Amazon Bedrock
authentication, region, and model pins through an interactive wizard.
Hidden from the command menu
until
CLAUDE_CODE_USE_BEDROCK=1
is set; type it in full. First-time Amazon Bedrock users can also access this wizard from the login screen
/setup-vertex
Configure
Google Cloud’s Agent Platform
authentication, project, region, and model pins through an interactive wizard.
Hidden from the command menu
until
CLAUDE_CODE_USE_VERTEX=1
is set; type it in full. First-time Google Cloud’s Agent Platform users can also access this wizard from the login screen
/ship [level] [pr] [+bot]
Skill
.
Commit and push your work
where
/ship
can
, open a GitHub,
GitLab, Bitbucket, or Azure DevOps
pull request if your branch has none, then review the change. Claude then watches the pull request in this session and pushes fixes for review feedback and failing checks.
/ship stop
ends the watch. See
Get a pull request ready with
/ship
. If the command is missing, see
Troubleshooting
/ship:review
Alias for
/code-review
/simplify [target]
Skill
.
Review the changed code for cleanup opportunities and apply the fixes. Four review
agents
run in parallel, covering reuse of existing helpers, simplification, efficiency, and whether the change is at the right level of abstraction. The review doesn’t look for correctness bugs. Use
/code-review
to find bugs. Pass a path or PR reference to review a specific target
/skill-doctor
Show what each of your
skills
costs in context and how often it gets used, so you can
find skills to turn off
. Requires Claude Code v2.1.252 or later and
feature-flag fetching
/skills
List available
skills
. Type to filter the list by name, description, or source. Press
t
to sort by token count,
Space
or
Enter
to
cycle a skill’s visibility to Claude and the
/
menu
, and
Esc
to save and close. You can’t cycle plugin skills, skills whose frontmatter sets
disable-model-invocation: true
, or skills with a
skillOverrides
entry in managed settings or the
--settings
flag
/slides [brief]
Skill
.
Make a new presentation as a
Claude Slides
artifact filled from your brief, for example
/slides a quarterly review of the platform team
. Requires Claude Code v2.1.265 or later, a session where
artifacts are available
, and an account where the
Slides template is available
; otherwise the command doesn’t appear. Available on the Anthropic API. On Amazon Bedrock, Google Cloud’s Agent Platform, Microsoft Foundry, and Claude Platform on AWS, artifacts aren’t available, so the command is unavailable there
/stats
Alias for
/usage
. Opens on the Stats tab
/status
Open the Settings interface on the Status tab, showing version, model, account, and connectivity. A
Session kind
row reads
background job · attached
or
background job · unattended
in a
background session
, depending on whether a terminal is attached, and
interactive
in any other session. Works while Claude is responding
/statusline
Configure Claude Code’s
status line
. Describe what you want, or run without arguments to auto-configure from your shell prompt
/steward [pr] [+bot]
Skill
.
Watch your open pull request on GitHub, GitLab, Bitbucket, or Azure DevOps in this session and push fixes for review feedback and failing checks. Skips the review that
/ship
runs first.
/steward stop
ends the watch. See
Watch without a review using
/steward
. If the command is missing, see
Troubleshooting
. Alias:
/ship:steward
/stickers
Check Claude Code sticker availability
/stop
Stop the
background session
you’re attached to, or the one you send it to as a
peek reply
; the transcript and any worktree are kept. To detach without stopping, use
/exit
or press
←
/subtask <task>
Spawn a
forked subagent
: a background subagent that inherits the full conversation and works on the task while you keep working. Its result returns to this conversation when it finishes. To copy the conversation into a separate background session instead, use
/fork
. When
agent view is turned off
,
/subtask
isn’t available and
/fork
spawns the forked subagent instead
/tags [tag=value ...|clear]
Choose up to five of your admin’s tags for this session’s usage reports. Run
/tags
alone to pick from a list. Available on Enterprise plans, depending on your organization’s
data and compliance setup
. Requires Claude Code v2.1.345 or later, a claude.ai sign-in,
feature-flag fetching
, and a tag with predefined values that’s
Optional
or
Required
for
Chats and sessions
. Not available in
cloud sessions
/tasks
View and manage background work in the current session, including subagents that have finished. Also available as
/bashes
/team-onboarding
Generate a team onboarding guide from your Claude Code usage history. Claude analyzes your sessions, commands, and MCP server usage from the past 30 days. It produces a markdown guide a teammate can paste as a first message to get set up quickly. For claude.ai subscribers on Team and Enterprise plans, it can also return a share link teammates can open directly in Claude Code
/teleport
Pull a
cloud session
into this terminal. Opens a picker, then loads the conversation. Also available as
/tp
. Requires a claude.ai subscription
/terminal-setup
Install a Shift+Enter keybinding for newlines
in VS Code, Cursor, Devin Desktop, Alacritty, or Zed. In Apple Terminal,
turn off the audible bell
instead. In iTerm2,
turn on clipboard access so that
/copy
works
/theme
Change the color theme. Includes an
auto
option that matches your terminal’s light or dark background, light and dark variants, colorblind-accessible (daltonized) themes, ANSI themes that use your terminal’s color palette, and any
custom themes
from
~/.claude/themes/
or plugins. Select
New custom theme…
to create one
/tui [classic|fullscreen]
Set the terminal UI renderer and relaunch into it.
fullscreen
enables the
flicker-free alt-screen renderer
.
default
, or
classic
on v2.1.327 or later, selects the classic renderer. With no argument, prints the active renderer
/ultraplan <prompt>
Removed. Use
plan mode
instead. Previously sent a planning task to a
cloud session
for review in your browser
/ultrareview [PR or branch]
Run a deep, multi-agent code review in a cloud sandbox with
ultrareview
. Pass a PR reference to review that pull request, or a base branch or commit to change the comparison base. The preferred invocation is
/code-review ultra
, and
/ultrareview
is an alias. Includes 3 free runs on Pro, Max, and Ultra, then requires
usage credits
/update-config [request]
Skill
.
Describe a settings change, such as allowing a command, setting an environment variable, or adding a
hook
, and Claude edits the matching
settings.json
file. For options such as theme and model, use
/config
instead
/upgrade
Open the upgrade page in your browser to switch to a higher plan tier. When no browser can open the page, for example over SSH, the command prints the page’s URL above its sign-in prompt. Printing the URL requires Claude Code v2.1.323 or later
/usage
Show session cost, plan usage limits, and activity stats. On a Pro, Max, Ultra, Team, or Enterprise plan, includes a
breakdown of what counts against your plan limits
. Behind a Claude apps gateway that tracks spend, shows
your spend through the gateway
.
/cost
and
/stats
are aliases
/usage-credits
Configure usage credits, or request them from your admin, when you hit a limit. Opens your
usage-credits billing settings
in the browser. Team and Enterprise members without billing access instead send a usage-credits request to their admin from the CLI. At a terminal where no browser can open the page, for example over SSH, the command prints the URL. Printing it requires Claude Code v2.1.205 or later. Previously
/extra-usage
/verify
Skill
.
Confirm a code change does what it should by building your project’s app, running it, and observing the result, rather than relying on tests or type checks. See
Run and verify your app
/vim
Removed in v2.1.92. To toggle between Vim and Normal editing modes, use
/config
→ Editor mode
/voice [hold|tap|off]
Toggle
voice dictation
, or enable it in a specific mode. Requires a Claude.ai account
/web-setup
Connect your GitHub account for
cloud sessions
using your local
gh
CLI credentials
/whiteboard [brief]
Skill
.
Make a new whiteboard from your brief as a
Claude Whiteboards
artifact, for example
/whiteboard a service map of the checkout flow
. Requires Claude Code v2.1.323 or later, a session where
artifacts are available
, and an account where the
Whiteboards template is available
. When your organization has that template off, the command doesn’t appear, so ask an Owner to
turn it on
/workflow-authoring
Skill
.
Load the reference for writing
dynamic workflow
scripts: the script API, resume behavior, quality patterns, and worked examples. Claude normally loads it on its own before writing a script; run it yourself before
editing a saved script by hand
. Available when dynamic workflows are enabled, and requires Claude Code v2.1.248 or later
/workflows
Open the
workflow
progress view to watch, pause, resume, or save running and completed workflows
#### How the command menu matches what you type
Claude Code filters the
/
menu as you type. Each bullet below covers one thing you might notice while filtering:
Highlighting
: Claude Code highlights the top suggestion only when the letters after the
/
match a command’s name or alias, from the start of the name or from a word within it, ignoring the
:
,
_
, and
-
separators. Typing
/adddir
highlights
/add-dir
, and typing
/new
highlights
/clear
through its alias. Press
Enter
to run the highlighted suggestion. These highlighting rules require Claude Code v2.1.236 or later.
After a typo
: Claude Code highlights nothing. The close matches stay listed, and you can pick one with
Tab
or the arrow keys, but
Enter
submits your text as typed and reports
Unknown command
.
Commands that aren’t available to you
: Claude Code leaves most of them out of the menu. When nothing matches, Claude Code shows
No commands match "/name"
. If you submit an unavailable command, you see
Unknown command
or a message that says why the command is unavailable.
Hidden commands
: Claude Code keeps a few available commands, such as
/heapdump
, out of the menu by design. A partial name never brings a hidden command into the menu: if the partial matches nothing visible, Claude Code shows the same no-match message. Claude Code lists the command only once you’ve typed its full name, and submitting the full name runs it.
#### MCP prompts
MCP servers can expose prompts that appear as commands. See
MCP prompts
for details.
#### See also
Skills
: create your own commands
Interactive mode
: keyboard shortcuts, Vim mode, and command history
CLI reference
: launch-time flags

## Source (plugins): https://docs.claude.com/en/docs/claude-code/plugins

Plugins overview - Claude Code Docs
#### Documentation Index
Fetch the complete documentation index at:
/docs/llms.txt
Use this file to discover all available pages before exploring further.
Skip to main content
Assistant
Responses are generated using AI and may contain mistakes.
A Claude Code plugin is a directory of skills, agents, hooks, MCP servers, or other components that Claude Code installs and loads as one unit. Most plugins come from a marketplace, which is a catalog that lists plugins and where to fetch each one. You can also load a plugin from a folder someone gives you, or
build your own
.
These cases are covered on other pages:
You use claude.ai chat or Cowork and not Claude Code
: see
Plugins on claude.ai and in Cowork
You built an MCP server and want it in Anthropic’s directory
: see
Publish to the directory
You want Claude Code inside VS Code or a JetBrains IDE
: that’s the VS Code extension or the JetBrains plugin, not a Claude Code plugin. See
Use Claude Code in VS Code
or
JetBrains IDEs
To try a plugin now, run
/plugin
in a Claude Code terminal session and install one from the
Discover
tab, which lists the plugins from your marketplaces. From there:
Install and manage plugins
: the full install steps, scopes, and other surfaces
Create a plugin
: build your own
Decide whether you need a plugin
: whether a plugin is the right tool for what you want
#### Understand what a plugin is
A plugin is a directory of components, usually with a manifest. The manifest, a JSON file at
.claude-plugin/plugin.json
, gives the plugin its name and can add a version, a description, and other
metadata
. The components are what the plugin adds to Claude Code, such as:
Skills
:
SKILL.md
instructions Claude loads when relevant, and that you can also run as a command
Agents
: subagent definitions Claude can delegate to
Hooks
: commands Claude Code runs at points in its lifecycle, such as after every edit
A hooks module
: hooks written as JavaScript functions, which can also draw panes and add commands. A plugin that has one is called a mod. Some mods are
built into Claude Code
.
MCP servers
: tool servers Claude Code connects to while the plugin is enabled
This diagram shows a plugin named
my-plugin
that holds a skill, an agent, hooks, and an MCP server, and what you get from each file once the plugin loads.
For component types a plugin can hold, with an example of each, see
Plugin components
. To see where each piece is located in a plugin’s directory, use the
plugin explorer
on that page.
##### Decide whether you need a plugin
Skills, subagents, hooks, and MCP servers all work on their own, without a plugin. A skill you save in
~/.claude/skills/
, for example, is available in every project on your machine. To set one up on its own, see
Skills
,
Subagents
,
Hooks
, or
MCP
.
Use a plugin when you want several skills, subagents, hooks, or MCP servers packaged as one unit. Install one to get a setup someone else built, with one command and updates from its marketplace. Make one to share your own setup, install it in many projects, or publish versioned releases.
##### What an enabled plugin adds to your sessions
An enabled plugin is part of every session, not only the sessions where you use it. That has a few consequences worth knowing before you install one:
Context and usage
: for each skill, agent, and command that
Claude can invoke on its own
, the name and description are in Claude’s context on every turn so that Claude knows it exists. Those tokens count toward your usage and leave less room in the
context window
even in sessions where nothing from the plugin runs. The full text of a skill or agent loads only when it’s used. What the plugin’s MCP servers add per turn follows
MCP tool search
.
Processes
: MCP servers the plugin defines run alongside each session where it’s enabled, and its hooks fire at their events.
Permissions
: what the plugin runs, it runs as you. See
Plugin security and trust
for what to review first.
You can check a plugin’s footprint at each stage:
Before you install
: open the plugin from the
Marketplaces
tab in
/plugin
. Plugins in Anthropic’s official marketplace show a
Context cost
estimate there.
After you install
:
Measure what a plugin costs
shows how to read a plugin’s footprint, and the
Installed
tab’s
Not used recently
group lists plugins you could turn off.
To stop it without uninstalling
: disable the plugin with
/plugin
or, in your shell,
claude plugin disable
. See
Manage installed plugins
.
#### Get plugins from a marketplace
A marketplace is a repository or directory with a
.claude-plugin/marketplace.json
file that lists plugins and where to fetch each one. It’s a catalog, not a hosted store. You add a marketplace once, then install plugins from it by name, such as
commit-commands@claude-plugins-official
.
A plugin marketplace isn’t
Claude Marketplace
. Claude Marketplace is the website at claude.com/marketplace where you browse plugins, connectors, partner products, and service partners. It isn’t a marketplace you add with
/plugin marketplace add
.
Claude Code adds Anthropic’s official marketplace the first time you start an interactive terminal session, unless a
managed policy
blocks it. For topic-specific and deprecated marketplaces, see
Anthropic’s marketplaces
. To see what the official one lists, open the
Discover
tab of
/plugin
in a session or browse
Claude Marketplace
.
This diagram shows the path from a marketplace to your session. A marketplace lists a plugin, you install that plugin, and Claude Code loads its components.
Install and manage plugins
has the install steps for each place you run Claude Code. While you’re developing a plugin, load it straight from its folder with
--plugin-dir
, as
Develop without a marketplace
shows.
##### Make an installed plugin available in your session
Before a plugin you installed gives you a skill you can run, it has to be present at each of these layers:
Settings
: your settings list the marketplaces you’ve added and the plugins that are enabled.
Disk
:
~/.claude/plugins/
holds what Claude Code has fetched and installed.
Session
: plugins load at startup, or when you
reload plugins
.
Read
Plugin loading reference
for the rules at each layer, including which settings file takes precedence and where the files are on disk.
#### Tell Anthropic’s marketplaces from third-party ones
A marketplace’s name places it in one of three tiers. Claude Code accepts the official and community names for marketplaces sourced from
github.com/anthropics/
repositories:
Official
: marketplaces with one of Anthropic’s
official marketplace names
, including
claude-plugins-official
and
claude-code-plugins
.
Community
: marketplaces with one of Anthropic’s community names, such as
claude-community
.
Identify Anthropic’s marketplaces by name
lists them.
Third-party
: every other marketplace. A marketplace your coworker or your organization publishes is third-party.
Whatever the tier, a plugin you install can run code with your user privileges. Read
Plugin security and trust
for how to review a plugin before you install it.
Through
managed settings
, an organization can allowlist or block marketplaces, force-install plugins, and turn off session-only loading. Read
Manage plugins for your organization
for those controls.
#### Understand install scopes
You can enable a plugin for yourself, for everyone in a repository, or for yourself in one repository:
User scope
: enabled for you in every project on this computer
Project scope
: enabled for everyone who works in this repository, through the committed
.claude/settings.json
. Each collaborator still
installs it on their own machine
Local scope
: enabled for you in this repository only
A plugin you install at user scope in the terminal, the desktop app’s local sessions, or the VS Code extension is available in the other two on that computer, because all three read the same settings files. See
Choose an install scope
for how to pick one.
A cloud session, including one in the browser at claude.ai/code, doesn’t load the plugins in your local settings. For install steps in the terminal, VS Code, and the desktop app, and for what a cloud session loads, see
Install a plugin
.
The same plugin format also installs on claude.ai and in Cowork, where a different set of components loads. For those surfaces, see
Plugins on claude.ai and in Cowork
on claude.com and its
component support table
.
#### Next steps
Start by
installing a plugin
from Anthropic’s official marketplace, which Claude Code adds the first time you start an interactive terminal session. To see what’s available, run
/plugin
in a terminal session or browse
Claude Marketplace
on the web.
To build your own,
Create a plugin
starts with an empty directory and ends with a working plugin.
Once you’ve installed or built a plugin, these pages cover what comes next:
Share what you built
:
Publish and distribute a plugin
, through your own marketplace or
Anthropic’s directory
Check whether it works and is used
:
Test plugins with evals
and
Measure plugin cost and usage
Run a marketplace
:
Create a marketplace
, then
Host and maintain a marketplace
Set plugin policy for an organization
:
Manage plugins for your organization
Fix a problem
:
Troubleshoot plugins

## Source (plugins-reference): https://docs.claude.com/en/docs/claude-code/plugins-reference

Plugin manifest reference - Claude Code Docs
#### Documentation Index
Fetch the complete documentation index at:
/docs/llms.txt
Use this file to discover all available pages before exploring further.
Skip to main content
Assistant
Responses are generated using AI and may contain mistakes.
A plugin manifest is the
plugin.json
file in a plugin’s
.claude-plugin/
directory. It carries the plugin’s metadata and the
userConfig
values that Claude Code prompts the user for. It also declares any component that you define inline or keep outside its
default location
.
This reference is for plugin creators, and for marketplace owners who put component fields in a marketplace entry.
These cases are covered on other pages:
Learning to build a plugin
: start with
Create a plugin
What each component does at runtime
: see
Plugin components
Start at the section that matches what you’re looking up:
A field: the
Fields table
gives each field’s type, whether it’s required, its default, and what it accepts.
Path rules
covers the
./
prefix and containment for every component path
A
userConfig
option or a
channels
entry: the
User configuration
and
Channels
schemas
${CLAUDE_PLUGIN_ROOT}
or another variable a plugin can reference:
Environment variables
Where each component’s files go:
Standard layout
A message from the
claude plugin validate
command:
Troubleshoot plugins
#### Manifest file
The manifest is optional. Without it, Claude Code loads the components it finds in the
standard layout
. The plugin name then comes from the marketplace entry, or from the directory name when you load the plugin with
--plugin-dir
.
Write a manifest when you want metadata, a component outside its default directory,
userConfig
, or an inline component definition.
Save the manifest at
.claude-plugin/plugin.json
under the plugin root. Put every other plugin file at the plugin root, not inside
.claude-plugin/
. That includes
skills/
,
commands/
, and
hooks/
.
The following example sets most of the keys in the
Fields table
. It passes validation in a plugin directory that contains each referenced path.
{
"name"
:
"deploy-tools"
,
"displayName"
:
"Deploy Tools"
,
"version"
:
"1.2.0"
,
"description"
:
"Deployment commands, a review agent, and a status monitor"
,
"author"
: {
"name"
:
"Example Team"
,
"email"
:
"dev@example.com"
,
"url"
:
"https://example.com"
},
"homepage"
:
"https://example.com/docs/deploy-tools"
,
"repository"
:
"https://github.com/example/deploy-tools"
,
"license"
:
"MIT"
,
"keywords"
: [
"deployment"
,
"ci"
],
"defaultEnabled"
:
true
,
"dependencies"
: [
"secrets-vault"
],
"metadata"
: {
"catalogId"
:
"cat-123"
},
"skills"
: [
"./extra-skills/"
],
"commands"
: {
"status"
: {
"source"
:
"./commands/status.md"
,
"description"
:
"Show the current deployment status"
},
"about"
: {
"content"
:
"Explain what the deploy-tools plugin provides."
,
"description"
:
"Describe this plugin"
}
},
"agents"
: [
"./agents/reviewer.md"
],
"hooks"
:
"./config/extra-hooks.json"
,
"mcpServers"
: {
"deploy-api"
: {
"command"
:
"node"
,
"args"
: [
"${CLAUDE_PLUGIN_ROOT}/server.js"
]
}
},
"lspServers"
:
"./.lsp.json"
,
"outputStyles"
:
"./styles/"
,
"experimental"
: {
"themes"
:
"./themes/"
,
"monitors"
:
"./config/monitors.json"
},
"userConfig"
: {
"api_token"
: {
"type"
:
"string"
,
"title"
:
"API token"
,
"description"
:
"Token for the deployment API"
,
"sensitive"
:
true
}
}
}
##### Unrecognized fields
An unrecognized top-level key is stripped, and an unrecognized key inside a
userConfig
option,
channels
entry,
lspServers
config, or
monitors
entry is rejected:
Top-level fields
: the field is stripped and the plugin loads.
claude plugin validate
reports each unrecognized top-level field as a warning
Strict objects
:
userConfig
options,
channels
entries,
lspServers
configs, and
monitors
entries are strict. An unknown key inside one is an error, and the plugin doesn’t load
##### Validate the manifest
claude plugin validate
is the authoritative check for a manifest. Run it from your shell against the plugin directory:
claude
plugin
validate
./my-plugin
The command reports one of these results:
Validation passed
: the manifest loads
Validation passed with warnings
: the manifest loads, but the validator found something to fix, such as an unknown top-level field that Claude Code strips, a
name
that isn’t kebab-case, or a missing
version
,
description
, or
author
. Pass
--strict
to turn warnings into failures in CI
Validation failed
: the manifest has a type mismatch, a path that is missing or escapes the plugin root, or an unknown key inside a
userConfig
option,
channels
entry,
lspServers
config, or
monitors
entry. Claude Code reports the same problem when it loads the plugin
The command also checks each MCP server entry the plugin declares in
.mcp.json
, in a
.json
file that
mcpServers
names, or inline in
plugin.json
. These MCP checks require Claude Code v2.1.281 or later and include:
Errors
: an entry Claude Code would drop when it loads the plugin, a
${user_config.KEY}
reference to an option the manifest doesn’t declare, and a remote
url
that isn’t a valid absolute URL
Warnings
: an
http://
or
ws://
URL to a non-loopback host, and a header value that looks like a literal credential
#### Fields
The table lists top-level keys in
plugin.json
.
name
is the only required key. Where a field name is a link, the linked section has its full rules.
For component keys such as
commands
and
hooks
,
Component path forms
shows each accepted shape with an example, and every path follows the
path rules
for the
./
prefix, extensions, and containment.
Field
Type
Description
$schema
String
JSON Schema URL for editor autocomplete. Claude Code ignores it at load time
name
String
Plugin identifier, required. Use kebab-case. Every component is namespaced under it
displayName
String
Name shown in UI in place of
name
version
String
Version string. Setting it keeps users on that version until you change it
description
String
Short explanation of what the plugin provides
author
Object
name
, which is required, plus optional
email
and
url
homepage
String
Documentation URL. Must parse as a URL
repository
String
Source repository URL. Not validated
license
String
SPDX identifier such as
MIT
or
Apache-2.0
keywords
Array of strings
Discovery tags
metadata
Object
Free-form object for your own data. Claude Code doesn’t read it
icon
String
Icon for the plugin’s listing in Anthropic’s directory
documentationUrl
String
Documentation link for the plugin’s listing in Anthropic’s directory
supportUrl
String
Support link for the plugin’s listing in Anthropic’s directory
privacyPolicyUrl
String
Privacy policy link for the plugin’s listing in Anthropic’s directory
termsOfServiceUrl
String
Terms of service link for the plugin’s listing in Anthropic’s directory
defaultEnabled
Boolean
Whether the plugin starts enabled when the user hasn’t set it. Defaults to
true
engines
Object
The Claude Code versions that the plugin works on, as a
semver range
under the
claude-code
key, such as
"engines": { "claude-code": ">=2.1.400" }
. Requires Claude Code v2.1.323 or later. To keep the plugin working on v2.0.15 through v2.1.75, omit
engines
. Those versions reject the manifest with an
Unrecognized key
error when it has the field
dependencies
Array of strings or objects
Plugins that must be enabled for this one to work
network
Object
The hosts your plugin reaches, such as
"network": { "hosts": ["api.example.com"] }
, in
sandbox.network.allowedDomains
syntax.
claude plugin validate
lists them. The field doesn’t allow or block any host. Requires Claude Code v2.1.328 or later
userConfig
Object
Values Claude Code prompts the user for when the plugin is enabled
types
Path
A
.d.ts
file that declares the
$.state
values and
$
nouns of a
mod
channels
Array of objects
Message channels the plugin provides, each bound to one of its MCP servers
skills
Path, or array of paths
Directories to scan for skills, each a directory of
<name>/SKILL.md
folders or one folder holding
SKILL.md
directly.
"."
names the plugin root. Adds to the default
skills/
scan
commands
Path, array of paths, or object
Flat
.md
command files, directories of them, or an object map of command name to
source
or
content
. Replaces the default
commands/
scan
agents
Path, or array of paths
Agent
.md
files. Directories aren’t accepted. Replaces the default
agents/
scan
hooks
Path, object, or array of either
.json
hook files or inline hook config. Loaded together with
hooks/hooks.json
mcpServers
Path, object, or array of either
.json
MCP config files,
.mcpb
or
.dxt
bundles, or inline server configs keyed by name. Loaded together with
.mcp.json
; a server name declared later replaces an earlier one
lspServers
Path, object, or array of either
.json
LSP config files or inline server configs keyed by name. Loaded together with
.lsp.json
outputStyles
Path, or array of paths
Output style files or directories. Replaces the default
output-styles/
scan
workflows
Path, or array of paths
Workflow
.js
files or directories. Replaces the default
workflows/
scan
experimental
Object
Container for
themes
,
monitors
, and
evals
, whose manifest shape may still change
experimental.themes
Path, or array of paths
Theme files or directories. Replaces the default
themes/
scan. A top-level
themes
key still loads, with a
claude plugin validate
warning
experimental.monitors
Path, or inline array
A
.json
file holding the monitors array, or the array itself. Defaults to
monitors/monitors.json
. A top-level
monitors
key still loads, with a
claude plugin validate
warning. Monitors
don’t start with the
-p
flag
experimental.evals
Path, or array of paths
Directory that holds the plugin’s
eval cases
when it isn’t the default
evals/
.
claude plugin eval --eval-dir
overrides it
In the Type column, a path is a string relative to the plugin root, such as
"./custom/commands"
.
##### name
The plugin identifier. It must be non-empty, with no spaces,
@
,
:
, path separators, control characters, or bidirectional-formatting characters; use kebab-case.
Claude Code namespaces every component under it, so an agent
reviewer
in plugin
deploy-tools
appears as
deploy-tools:reviewer
.
claude plugin validate
also checks that the name doesn’t pass as one of Anthropic’s own plugins. The check ignores case and treats any run of separators as one:
Name
Result
Starts with
claude-
,
anthropic-
,
anthropics-
, or
cc-plugin-
Error
Is
claude
,
anthropic
,
anthropics
,
claude-code
, or
claude-mods
Error
Puts
official
beside
claude
or
anthropic
, such as
official-claude-tools
Error
Has
claude
,
anthropic
, or
anthropics
as a whole word anywhere else, such as
mcp-for-claude
Warning
The error reads
Plugin name "<name>" is reserved: it passes as one of Anthropic's own
, and the warning reads
Plugin name "<name>" reads as one of Anthropic's own
.
claude plugin init
and
claude plugin tag
refuse a name that draws the error. Claude Code still installs and loads a plugin whose name they refuse.
##### displayName
The name shown in UI in place of
name
. It may contain spaces and any casing, and it isn’t used for namespacing or lookup.
For a marketplace-installed plugin, a
displayName
on the
marketplace entry
takes precedence over this value.
##### version
A version string, not checked against semver. Setting it pins the plugin to that version until you change it; see
Versions and updates
. A plugin with a
command
source
, a plugin from a
marketplace hosted on claude.ai
, and a plugin
loaded in place
from a marketplace added from a local path aren’t pinned by this field.
##### metadata
A free-form object for your own data, such as catalog or entitlement fields. Claude Code doesn’t read it.
##### Directory listing fields
Anthropic’s directory reads the
icon
,
documentationUrl
,
supportUrl
,
privacyPolicyUrl
, and
termsOfServiceUrl
fields from
plugin.json
for your plugin’s listing when you
submit the plugin
. Claude Code ignores them at load time. Set them only in
plugin.json
. In a
marketplace entry
,
claude plugin validate
reports each one as an unknown field.
Set
icon
to the path of an image file inside the plugin, such as
./logo.png
, and each of the four URL fields to an
https://
URL.
claude plugin validate
doesn’t report these fields in
plugin.json
as unknown on Claude Code v2.1.281 or later. Earlier versions print an
Unknown field
warning for each one, so a
--strict
run fails on those versions.
##### defaultEnabled
Whether the plugin starts enabled when the user hasn’t set it in
enabledPlugins
. Defaults to
true
. The same field in the marketplace entry overrides this one. For a plugin synced from the user’s claude.ai account, see
Control which synced plugins load
.
When a user installs a marketplace plugin and it starts enabled, the marketplace plugins it depends on also start enabled, even when those plugins set this field to
false
.
Once a user’s
enabledPlugins
entry is written, it persists across plugin updates, so changing
defaultEnabled
in a later release doesn’t change the setting for an existing user.
##### dependencies
Plugins that must be enabled for this one to work. Each entry is
"name"
,
"name@marketplace"
, or
{ "name": "...", "marketplace": "...", "version": "..." }
. Bare names resolve against this plugin’s own marketplace. See
dependency constraints
.
#### Component path forms
Every component key accepts a path relative to the plugin root.
hooks
,
mcpServers
,
lspServers
, and
experimental.monitors
also accept inline configuration,
commands
also accepts an object map, and
mcpServers
also accepts MCP bundle paths and URLs. The examples that follow show each accepted shape once. For what each component does at runtime, see
Plugin components
.
##### Path-only fields
agents
,
skills
,
outputStyles
,
workflows
, and
experimental.themes
take one path or an array of paths.
agents
entries must be
.md
files, and
skills
entries must be directories. The other three accept a directory or a file.
{
"agents"
: [
"./custom-agents/reviewer.md"
,
"./custom-agents/tester.md"
],
"skills"
: [
"./extra-skills/"
,
"."
],
"outputStyles"
:
"./styles/"
}
##### commands
commands
takes a path, an array of paths, or an object map. A path names a flat
.md
command file or a directory. In the object map, each key becomes the command name after the plugin prefix. For example,
"about"
in plugin
deploy-tools
runs as
/deploy-tools:about
.
Each value sets exactly one of
source
or
content
, and an entry that sets both or neither fails validation. The other fields in this table are optional:
Field
Type
Description
source
string
Path to the command’s Markdown file, relative to the plugin root
content
string
Inline Markdown for the command body, instead of
source
description
string
Description shown for the command
argumentHint
string
Argument hint shown after the command name, such as
[file]
model
string
Default model for the command
allowedTools
array of strings
Tools the command may use without prompting
This map declares one command from a file and one from inline content:
{
"commands"
: {
"status"
: {
"source"
:
"./commands/status.md"
,
"argumentHint"
:
"[env]"
},
"about"
: {
"content"
:
"Explain what this plugin provides."
}
}
}
##### hooks
hooks
takes a
.json
file path, an inline hooks object in the same shape as
hooks
in
settings.json
, or an array mixing both. For hook events and handler fields, see the
hooks reference
.
A hooks file wraps the event map in a top-level
"hooks"
key, the shape
hooks/hooks.json
uses. A file that contains only the event map, without that wrapper, fails to load. An inline object is the event map itself, with no wrapper.
Claude Code merges whatever you declare with
hooks/hooks.json
when that file exists. This array loads one hooks file and declares one inline
PostToolUse
hook:
{
"hooks"
: [
"./config/extra-hooks.json"
,
{
"PostToolUse"
: [
{
"matcher"
:
"Write|Edit"
,
"hooks"
: [
{
"type"
:
"command"
,
"command"
:
"
\"
${CLAUDE_PLUGIN_ROOT}
\"
/scripts/format.sh"
}
]
}
]
}
]
}
The file that array names carries the
"hooks"
wrapper around its own event map:
config/extra-hooks.json
{
"hooks"
: {
"PreToolUse"
: [
{
"matcher"
:
"Bash"
,
"hooks"
: [
{
"type"
:
"command"
,
"command"
:
"
\"
${CLAUDE_PLUGIN_ROOT}
\"
/scripts/check-command.sh"
}
]
}
]
}
}
##### mcpServers
mcpServers
takes a
.json
file path, an MCP bundle path or URL, an inline map, or an array mixing them. For server config fields, see
plugin-provided MCP servers
.
Claude Code loads
.mcp.json
at the plugin root first, then each declared shape in order. A server name declared later replaces an earlier one.
An
mcpServers
value takes one of these shapes:
Shape
Example value
What Claude Code does
.json
file path
"./mcp/servers.json"
Reads the file as an
mcpServers
map
MCP bundle path
"./bundle.mcpb"
Extracts the
.mcpb
or
.dxt
bundle into
mcpb/
under the
plugins root
and reads its server config
MCP bundle URL
"https://example.com/server.mcpb"
Downloads the bundle, then extracts and reads it the same way
Inline map
{ "deploy-api": { "command": "node", "args": ["${CLAUDE_PLUGIN_ROOT}/server.js"] } }
Uses the map as server configs keyed by name
A bundle path or URL must end in
.mcpb
or
.dxt
. Any other extension fails validation.
##### lspServers
lspServers
takes a
.json
file path, an inline map of server name to config, or an array of either.
Claude Code loads
.lsp.json
at the plugin root first, then each declared config in order. A server name declared later replaces an earlier one.
Each server config is a strict object with these fields. An unknown key fails validation.
Field
Required
Description
command
Yes
Language server binary. No spaces unless the value starts with
/
; put arguments in
args
extensionToLanguage
Yes
Map of file extension to LSP language ID, at least one entry. Keys start with a dot, such as
".go"
args
No
Arguments passed to the server
transport
No
Communication transport:
stdio
(default) or
socket
. Claude Code accepts
socket
but runs every server over stdio, so the stdout protocol rules apply to all servers
env
No
Environment variables for the server process
initializationOptions
No
Options sent in the initialize request
settings
No
Settings sent by
workspace/didChangeConfiguration
workspaceFolder
No
Workspace folder path for the server
startupTimeout
No
Milliseconds to wait for the server to answer the initialize request, a positive integer. When set, Claude Code stops a server that exceeds it. When unset, Claude Code waits until the server answers. See
Configure a slow language server
shutdownTimeout
No
Milliseconds to wait for a graceful shutdown, a positive integer. When the timeout elapses, Claude Code terminates the server process. Defaults to
60000
on v2.1.333 or later
requestTimeout
No
Milliseconds to wait for the server to answer a request, a positive integer. Defaults to
60000
, so a request the server never answers fails after 60 seconds. Requires v2.1.288 or later
restartOnCrash
No
Whether to restart the server after it crashes. Defaults to
true
. Set to
false
to leave a crashed server stopped instead of restarting it. Also controls whether the server restarts after a
startup timeout
maxRestarts
No
Restart attempts before giving up, zero or more
diagnostics
No
Whether to push diagnostics into context after edits. Defaults to
true
This inline config runs
gopls
for
.go
files:
{
"lspServers"
: {
"go"
: {
"command"
:
"gopls"
,
"args"
: [
"serve"
],
"extensionToLanguage"
: {
".go"
:
"go"
}
}
}
}
For the language servers Anthropic publishes as plugins and how the servers behave at runtime, see
Code intelligence
.
##### monitors
experimental.monitors
takes a
.json
file path or the inline array. When you omit the key, Claude Code loads
monitors/monitors.json
if it exists.
Each entry is a strict object with these fields.
Field
Required
Description
name
Yes
Identifier unique within the plugin
command
Yes
Shell command Claude Code runs as a persistent background process in the session working directory
description
Yes
Short summary shown in the task panel and notification summaries
when
No
With
"always"
, the default, the monitor starts at session start and on plugin reload. With
"on-skill-invoke:<skill>"
, it starts the first time that skill runs
This inline array declares one monitor that starts the first time the
deploy
skill runs:
{
"experimental"
: {
"monitors"
: [
{
"name"
:
"deploy-status"
,
"command"
:
"
\"
${CLAUDE_PLUGIN_ROOT}
\"
/scripts/poll-deploy.sh"
,
"description"
:
"Deployment status changes"
,
"when"
:
"on-skill-invoke:deploy"
}
]
}
}
A monitor
command
can’t reference
${user_config.*}
. See
Fields that run through a shell
.
#### Path rules
Every component path in a manifest is relative to the plugin root and must start with
./
. A path such as
commands/foo.md
fails validation.
skills
and
mcpServers
each accept one form outside that rule:
skills
: also accepts
"."
. Both
"."
and
"./"
denote the plugin root
mcpServers
: also accepts an
https://
bundle URL
experimental.evals
isn’t a component path, so the rules in this section don’t cover it, and
claude plugin eval
checks the value when it runs instead. It names a directory below the plugin root, such as
"quality/evals"
, with or without the
./
prefix. With an array, only the first entry is used. For what the value accepts and what happens with an unusable one, see
Use a different eval directory
.
##### Containment and existence
Every component path must resolve inside the plugin root and must exist.
claude plugin validate
checks the paths under every component key:
Containment
: a path that resolves outside the plugin root doesn’t load, and the
/plugin
Errors
tab shows
<component> path escapes plugin directory: <path>
. A path containing
..
is the usual case, and
claude plugin validate
reports the error
Path contains ".." which could be a path traversal attempt
. For an
mcpServers
or
lspServers
file, a
path not read
message means the path is absolute or contains
..
Existence
: a path that doesn’t exist doesn’t load, and the
/plugin
Errors
tab shows
<component> path not found: <path>
.
claude plugin validate
reports the error
Path not found
For
outputStyles
,
lspServers
,
monitors
, and
themes
paths, the
claude plugin validate
check requires Claude Code v2.1.283 or later.
##### How each key combines with its default location
Each component key either replaces its default location, adds to it, or merges with it:
Replaces the default
:
commands
,
agents
,
outputStyles
,
workflows
,
experimental.themes
,
experimental.monitors
. When you set
commands
, the default
commands/
directory isn’t scanned. To keep the default and add more, list it explicitly:
"commands": ["./commands/", "./extras/"]
Adds to the default
:
skills
. The
skills/
directory is still scanned, and the listed directories load alongside it
Merges
:
hooks
,
mcpServers
,
lspServers
. The default file loads first, and what the manifest declares merges into it, as described under
Component path forms
If a plugin has a default folder such as
commands/
and also sets the manifest key that replaces it, Claude Code loads the manifest paths and not the folder.
claude plugin list
and the
/plugin
interface then show the warning
Default <folder>/ folder is ignored because the manifest sets "<key>"
.
To avoid the warning, set the key to a path inside that folder:
"commands": ["./commands/deploy.md"]
names a file in the default folder and produces no warning.
#### User configuration
userConfig
declares values Claude Code prompts the user for when the plugin is enabled, so users don’t edit
settings.json
themselves.
Keys are identifiers made of letters, digits, and underscores, and can’t start with a digit.
Each value is a strict object with these fields. An unknown key fails validation.
Field
Required
Description
type
Yes
One of
string
,
number
,
boolean
,
directory
, or
file
title
Yes
Label shown in the configuration dialog
description
Yes
Help text shown beneath the field
required
No
If
true
, the configuration dialog doesn’t accept an empty value
default
No
Value used when the user provides nothing: a string, number, boolean, or array of strings
options
No
For
string
, the values the field accepts, shown as a picker in
/config
. See
Limit a field to fixed options
. Requires Claude Code v2.1.271 or later
multiple
No
For
string
, allows an array of strings
sensitive
No
If
true
, masks input and stores the value in
Claude Code’s credential store
instead of
settings.json
min
/
max
No
Bounds for
number
Each option of each enabled plugin also appears as a row in the
/config
panel, except
sensitive
options and
multiple
lists. The
/config
rows require Claude Code v2.1.269 or later.
This
userConfig
declares an endpoint and a masked token:
{
"userConfig"
: {
"api_endpoint"
: {
"type"
:
"string"
,
"title"
:
"API endpoint"
,
"description"
:
"Your team's API endpoint"
},
"api_token"
: {
"type"
:
"string"
,
"title"
:
"API token"
,
"description"
:
"API authentication token"
,
"sensitive"
:
true
}
}
}
##### Limit a field to fixed options
Set
options
on a
userConfig
field to make users pick its value from a fixed list.
To limit a
tone
field to three options, list them in
options
and set
default
to one of them:
{
"userConfig"
: {
"tone"
: {
"type"
:
"string"
,
"title"
:
"Tone"
,
"description"
:
"Voice for generated replies"
,
"options"
: [
"neutral"
,
"warm"
,
"formal"
],
"default"
:
"neutral"
}
}
}
If you declare
options
on any field, users on Claude Code versions before v2.1.271 can’t load the plugin.
options
applies to a
string
field that isn’t
multiple
or
sensitive
. Set
default
to one of the listed values, or set
required: true
so the user must pick one. Each option is a plain label of 1 to 64 characters, and
claude plugin validate
, which you run in your shell, reports anything else it rejects. A plugin whose
options
break these rules fails to load.
##### Where values are stored
Non-sensitive values are saved under
pluginConfigs
in the user’s
settings.json
. Sensitive values go to
Claude Code’s credential store
instead.
##### Reference a saved value
Reference a saved value where the plugin needs it, in one of two forms:
${user_config.KEY}
: substituted in MCP server config, LSP server config,
exec-form
hook
args
, and skill and agent content. In skill and agent content, only non-sensitive values are substituted, and a sensitive value there becomes a placeholder
CLAUDE_PLUGIN_OPTION_<KEY>
: exported to hook processes for every option, with
<KEY>
uppercased. A shell-form hook reads
$CLAUDE_PLUGIN_OPTION_API_TOKEN
for
api_token
##### Fields that run through a shell
Shell-form hook commands, monitor commands, and MCP
headersHelper
reject
${user_config.*}
. A component that references it in one of these fields fails with an
error
instead of running, because the field’s value is passed to a shell that would re-parse the substituted value.
The table shows how the value can reach each of these fields instead.
Field
How the value can reach it
Shell-form hook commands
Use
exec form
with
args
, or read
CLAUDE_PLUGIN_OPTION_<KEY>
from the hook’s environment
Monitor commands
Not through Claude Code. Monitor processes don’t receive
CLAUDE_PLUGIN_OPTION_<KEY>
, so the monitor script has to obtain the value on its own
MCP
headersHelper
Not through Claude Code. The helper’s environment carries
CLAUDE_PLUGIN_ROOT
,
CLAUDE_CODE_MCP_SERVER_NAME
, and
CLAUDE_CODE_MCP_SERVER_URL
but no option values, so the helper script has to obtain the value on its own
#### Channels
channels
declares the message channels a plugin provides, such as a bridge to a chat app. When you declare one, Claude Code can prompt for the channel’s configuration when the plugin is enabled. For how the server injects messages, see the
channels reference
.
Each entry is a strict object bound to one of the plugin’s MCP servers, with these fields:
Field
Required
Description
server
Yes
Key of the MCP server in this plugin’s
mcpServers
that the channel binds to
displayName
No
Name shown in the configuration dialog title. Defaults to the server name
userConfig
No
Options to prompt for, in the same shape as
top-level
userConfig
. Saved values substitute into
${user_config.KEY}
references in the server’s
env
This manifest binds a channel to the plugin’s
telegram
MCP server and prompts for a bot token that substitutes into the server’s
env
:
{
"mcpServers"
: {
"telegram"
: {
"command"
:
"node"
,
"args"
: [
"${CLAUDE_PLUGIN_ROOT}/server.js"
],
"env"
: {
"BOT_TOKEN"
:
"${user_config.bot_token}"
}
}
},
"channels"
: [
{
"server"
:
"telegram"
,
"displayName"
:
"Telegram"
,
"userConfig"
: {
"bot_token"
: {
"type"
:
"string"
,
"title"
:
"Bot token"
,
"description"
:
"Telegram bot token"
,
"sensitive"
:
true
}
}
}
]
}
#### Environment variables
To refer to a plugin’s files, its data, or the project, use these path variables in the
fields that resolve them
:
Variable
Resolves to
Use it for
${CLAUDE_PLUGIN_ROOT}
Absolute path of the plugin’s installed version
Scripts, binaries, and config files bundled with the plugin
${CLAUDE_PLUGIN_DATA}
~/.claude/plugins/data/<id>/
, created on first reference and kept across plugin updates.
<id>
is the plugin identifier with every character other than a letter, digit,
_
, or
-
replaced by
-
Installed dependencies such as
node_modules
, generated code, and caches
${CLAUDE_PROJECT_DIR}
The project root
Project-local scripts and config files
To keep files across updates, write them to the
${CLAUDE_PLUGIN_DATA}
directory, because the
${CLAUDE_PLUGIN_ROOT}
path
changes when the plugin updates
.
By default, Claude Code deletes the
${CLAUDE_PLUGIN_DATA}
directory when you uninstall the plugin’s only remaining installation. For
--keep-data
and the other cases where it’s kept, see
plugin uninstall
.
##### Where each variable resolves
In each plugin component,
${...}
references resolve inline in specific fields, and some components also receive the variables in their process environment:
Plugin component
Fields where
${...}
resolves
Exported to the process
Hook commands
Anywhere in
command
and
args
CLAUDE_PLUGIN_ROOT
,
CLAUDE_PLUGIN_DATA
,
CLAUDE_PROJECT_DIR
, and
CLAUDE_PLUGIN_OPTION_<KEY>
Monitor commands
Anywhere in
command
Not exported
MCP
stdio
servers
command
,
args
,
env
CLAUDE_PLUGIN_ROOT
,
CLAUDE_PLUGIN_DATA
,
CLAUDE_PROJECT_DIR
MCP
http
,
sse
,
ws
servers
url
,
headers
,
headersHelper
Not applicable
LSP servers
command
,
args
,
env
,
workspaceFolder
CLAUDE_PLUGIN_ROOT
,
CLAUDE_PLUGIN_DATA
,
CLAUDE_PROJECT_DIR
Skill, command, and agent content
Anywhere in the Markdown body
Not applicable
The variables aren’t present in the environment of commands Claude runs through the Bash tool, in the main session or in a subagent. In skill, command, and agent content, write the
${...}
reference in the Markdown body instead, and Claude Code substitutes the path inline when it loads the content.
##### Quoting and path separators
Keep each substituted path a single argument:
Hook commands
: use
exec form
with
args
so each path is one argument with no quoting
Shell-form hooks and monitor commands
: wrap the variable in double quotes so a path with spaces stays one word
If you leave one of these variables outside quotes in a shell-form command in a hooks file,
claude plugin validate
warns about it unless the hook sets
shell
to
"powershell"
.
This shell-form hook runs a script bundled with the plugin:
{
"hooks"
: {
"PostToolUse"
: [
{
"hooks"
: [
{
"type"
:
"command"
,
"command"
:
"
\"
${CLAUDE_PLUGIN_ROOT}
\"
/scripts/process.sh"
}
]
}
]
}
}
On Windows, most substituted paths use forward slashes, as in
C:/Users/you/...
. They keep their native backslashes in an
exec-form hook
and in a hook that runs through PowerShell, which is the default shell on Windows when Git Bash isn’t installed.
#### Standard layout
Each component type has a default location under the plugin root, used when the manifest doesn’t point elsewhere.
Component
Default location
Contents
Manifest
.claude-plugin/plugin.json
Plugin metadata and configuration. Optional
Skills
skills/
One
<name>/SKILL.md
per skill. A plugin with
SKILL.md
at its root, no
skills/
, and no
skills
key loads as a single skill
Commands
commands/
Flat Markdown command files. Prefer
skills/
for new plugins
Agents
agents/
Agent Markdown files. Subfolders are part of the
agent name
Hooks
hooks/hooks.json
Hook configuration
MCP servers
.mcp.json
MCP server definitions
LSP servers
.lsp.json
LSP server configurations
Output styles
output-styles/
Output style Markdown files
Workflows
workflows/
Workflow
.js
files
Themes
themes/
Theme JSON files
Monitors
monitors/monitors.json
The monitors array
Executables
bin/
Files here are on the Bash tool’s
PATH
while the plugin is enabled, so Claude runs them as bare commands. claude.ai and Cowork don’t install a plugin that has this directory, including one you
distribute through claude.ai organization settings
A plugin that uses default locations, plus a
scripts/
folder that its hooks call, is laid out like this:
deploy-tools/
├── .claude-plugin/
│   └── plugin.json
├── skills/
│   └── deploy/
│       └── SKILL.md
├── commands/
│   └── status.md
├── agents/
│   └── reviewer.md
├── hooks/
│   └── hooks.json
├── monitors/
│   └── monitors.json
├── output-styles/
│   └── terse.md
├── themes/
│   └── dracula.json
├── workflows/
│   └── release-audit.js
├── bin/
│   └── deploy-tool
├── scripts/
│   └── format.sh
├── .mcp.json
└── .lsp.json
To click through this layout and read what each file does, open the
plugin explorer
.
A
CLAUDE.md
at the plugin root isn’t loaded as context, and
claude plugin validate
warns when it finds one. To include instructions that load into Claude’s context, put them in a skill.
#### Marketplace entries and the manifest
A
marketplace entry
accepts
its own fields
, including
strict
, and every field on this page except the
directory listing fields
.
The
strict
field decides whether the entry may add components to a plugin that has its own
plugin.json
. It defaults to
true
.
##### How entry fields combine with plugin.json
The entry either serves as the manifest, adds components to it, or conflicts with it:
No
plugin.json
: the entry is the manifest, regardless of the
strict
field. Write the entry’s
hooks
field as an inline object. If you write a file path or array instead, the
/plugin
Errors
tab shows an error such as
not yet supported in a marketplace entry
plugin.json
present,
strict
unset or
true
: Claude Code loads the manifest and appends the entry’s
commands
,
agents
,
skills
,
outputStyles
, and
themes
to it. For
hooks
, the entry’s matchers for an event replace the manifest’s matchers for that same event, and events only the manifest declares keep theirs
plugin.json
present,
strict: false
: an entry that declares any of
commands
,
agents
,
skills
,
hooks
,
outputStyles
, or
themes
is a conflict, and the plugin fails to load with
Plugin <name> has conflicting manifests
When a
marketplace entry whose
source
is the marketplace root
lists specific
skills
subdirectories, only those subdirectories load, and the plugin’s default
skills/
directory isn’t scanned. A
skills
key in the manifest instead
adds to the default
.
##### Metadata precedence
Some metadata fields have a fixed precedence regardless of
strict
:
defaultEnabled
and display fields
: the entry’s
defaultEnabled
and its
display fields
such as
displayName
override the manifest’s
version
: the manifest’s
version
overrides the entry’s
name
: when the entry lists the plugin under a different
name
than the manifest,
enabledPlugins
uses the entry name, and components are namespaced under the manifest name
For the full precedence table, see
Strict mode
.
#### Next steps
Add components to a plugin
: what each component does at runtime, with an example that validates
Marketplace reference
: the entry fields a marketplace can set for your plugin
Plugin commands reference
:
claude plugin validate
flags and output
Troubleshoot plugins
: validation messages with their fixes

## Source (output-styles): https://docs.claude.com/en/docs/claude-code/output-styles

Output styles - Claude Code Docs
#### Documentation Index
Fetch the complete documentation index at:
/docs/llms.txt
Use this file to discover all available pages before exploring further.
Skip to main content
Assistant
Responses are generated using AI and may contain mistakes.
An output style is a set of instructions that sets Claude’s role, tone, and response format for every response in a session. Claude Code includes four built-in styles besides its default, and you can write your own.
Use an output style to change the way Claude responds and works with you for a whole session, so you don’t repeat the request in each prompt. For example, a built-in style can make responses shorter, add an explanation of each change, or have Claude start work without asking routine questions. A custom style can also turn Claude into something other than a software engineer, such as a writing assistant or a data analyst.
To use a built-in style, pick one from the
built-in output styles
and
switch to it
.
To write your own instructions,
create a custom output style
.
An output style gives Claude instructions to follow. It doesn’t guarantee that something always happens or never happens. Some needs fit a different feature:
For what Claude should know about your project, use
CLAUDE.md
.
For something that has to happen every time, such as formatting after each edit or blocking a command, use a
hook
.
For skills, subagents, and the other options, see
Choose between an output style and other features
.
#### Built-in output styles
Claude Code starts in the
Default
style, its standard instructions for completing software engineering tasks. Each of the four other built-in styles keeps those instructions and adds its own.
This table shows what each style changes about a session and when it fits:
Style
What changes
Use it when
Proactive
Claude starts work right away and makes reasonable assumptions rather than asking about routine decisions
You want Claude to keep working through routine decisions, and you’ll correct course if an assumption is wrong
Concise
Responses lead with the result and leave out preamble, narration, and recaps
Default responses are longer than you want
Explanatory
Claude adds short
Insight
blocks that explain the choices behind the code it writes
You’re getting to know a codebase or want the reasoning along with the change
Learning
Claude explains its choices and leaves small pieces of code for you to write yourself
You want hands-on coding practice while the task still gets done
##### Default
Default means no output style is selected. Claude Code adds no style instructions, and Claude works from Claude Code’s standard system prompt, which is written for software engineering tasks.
default
appears in the
/output-style
list with the other styles, so you
select it the same way
.
##### Proactive
In the Proactive style, Claude starts implementing as soon as you send a task. It makes reasonable assumptions about routine decisions rather than stopping to ask, and it doesn’t switch to plan mode unless you ask for a plan. You can redirect it at any point.
The style’s instructions also tell Claude to check with you in the conversation before an action that deletes data or changes a shared or production system. That check is an instruction Claude follows and is separate from permission prompts.
Switching to the Proactive style doesn’t change your
permission mode
. Your permission mode still decides which tool calls run without asking you, so permission prompts appear the same way they did before you switched.
##### Concise
In the Concise style, the first sentence of a response states what happened or what the answer is. Claude leaves out the lead-in, the step-by-step narration, and the closing recap, and answers a simple question in one to three sentences. It does the engineering work as thoroughly as in the Default style.
Claude still writes at full length in these cases:
Anything you ask for
: when you ask for an explanation or more detail, Claude answers in full.
Anything you need in order to act safely
: error reports, failing test output, security warnings, and confirmations for destructive actions keep their complete content.
##### Explanatory
In the Explanatory style, Claude does the task the way it does in the Default style and adds short explanations of why it made the choices it made. Each explanation appears in the conversation, before or after the code it’s about, in a block labeled
Insight
.
An
Insight
block carries two or three points about your codebase or the code Claude wrote, such as this one after adding an API endpoint:
★ Insight ─────────────────────────────────────
- Every route in this repo goes through the withAuth wrapper, so the new endpoint gets session checks without its own middleware.
- Rate limits are set per route in limits.ts, which is why this change adds an entry there rather than a global default.
─────────────────────────────────────────────────
##### Learning
In the Learning style, Claude adds the same
Insight
blocks as the
Explanatory style
and also asks you to write some of the code. Claude handles routine implementation itself. When it reaches a piece with a real design decision, such as error handling, a data structure, or business logic with more than one valid approach, it leaves a few lines for you.
Claude marks the spot with a
TODO(human)
comment in the file, then sends a request that says what’s already built, what to write, and what to weigh:
● Learn by Doing
Context: The upload form is in place and calls validateFile() before accepting a file. Size and type checks work for images, but the switch statement has no handling for documents yet.
Your Task: In upload.js, implement the case "document" branch inside validateFile(). Look for TODO(human).
Guidance: Decide on a size limit for documents and whether the file extension has to match the MIME type. Return {valid: boolean, error?: string}.
Claude then stops and waits. Write your code at the
TODO(human)
comment and tell Claude when you’re done. Claude responds with one
Insight
about your code and continues the task.
#### Change your output style
Pick a style with the command, a menu, or a settings file. The command and both menus save your choice to
.claude/settings.local.json
at the
local project level
.
/output-style
command
: run
/output-style <style>
to switch, for example
/output-style concise
. With no argument, the command lists the styles you can pick and marks the current one.
The command also works in
non-interactive mode
and Agent SDK sessions, and from the mobile app or web via
Remote Control
, where you can list and select only
built-in styles
. Requires Claude Code v2.1.269 or later.
Terminal menu
: run
/config
and select
Output style
to pick a style from a menu.
VS Code extension
: open the
command menu
with
/
and select
Output styles
to pick a style, including your custom styles. Requires Claude Code v2.1.257 or later.
Desktop app
: set the
outputStyle
field in a settings file, for example
.claude/settings.local.json
, the file the terminal menu writes. When you run
/config
there, Claude Code
opens
Settings > Code
or
Settings > Claude Code
rather than a menu.
To set a style without the menu, edit the
outputStyle
field directly in a settings file:
{
"outputStyle"
:
"Explanatory"
}
In the
outputStyle
field, match the letter case of the style’s name, such as
Proactive
,
Concise
,
Explanatory
, or
Learning
. The
/output-style
command ignores case.
To make a style your default across projects, set
outputStyle
in
~/.claude/settings.json
. A project’s own settings files
take precedence
over that value.
When you switch styles mid-session, Claude uses the new style starting with your next message. For what that first message costs in prompt caching, see
Changing output style
. Before v2.1.251, the new style applied only after you ran
/clear
or started a new session.
#### Create a custom output style
A custom output style is a Markdown file: frontmatter for metadata, then the instructions for Claude.
In the VS Code extension, you can also create the file from the
Output styles
menu
rather than writing it yourself. This requires Claude Code v2.1.261 or later.
1
Create a Markdown file
Save it at one of three levels. The file name becomes the style name unless you set
name
in the frontmatter.
User:
~/.claude/output-styles
Project:
.claude/output-styles
Managed policy:
.claude/output-styles
inside the
managed settings directory
Project output styles load from every
.claude/output-styles/
between the working directory and the repository root. When more than one of these nested directories defines a style with the same name, Claude Code uses the one closest to the working directory.
2
Add frontmatter and instructions
Decide whether to keep Claude Code’s software engineering instructions. Set
keep-coding-instructions: true
if you’re changing how Claude communicates but still want it coding the same way. Leave it out if Claude won’t be doing software engineering.
This example leads every explanation with a diagram while keeping Claude’s coding behavior:
---
name
:
Diagrams first
description
:
Lead every explanation with a diagram
keep-coding-instructions
:
true
---
When explaining code, architecture, or data flow, start with a Mermaid diagram showing the structure, then explain in prose.
## Diagram conventions
Use
`flowchart TD`
for control flow and
`sequenceDiagram`
for request paths. Keep diagrams under 15 nodes.
3
Switch to your style
Run
/output-style <style>
in the terminal, or run
/config
and select your style under
Output style
. Claude uses the new style starting with your next message. In the terminal, Claude Code reads style files when it starts, so if you create or edit one during a running session, restart Claude Code to pick up the change.
Plugins
can also ship output styles in an
output-styles/
directory.
##### Frontmatter reference
Configure an output style with YAML
frontmatter
between
---
markers at the top of the file. All fields are optional, and field names use lowercase words separated by hyphens. A misspelled field is ignored without an error. If the YAML doesn’t parse, the style still loads under its file name with no fields set; run
claude --debug
to see the parse error.
Field
Required
Description
name
No
Name of the output style, shown in the
/config
picker. Default: the file name
description
No
Description of the output style, shown in the
/config
picker
keep-coding-instructions
No
Set to
true
to keep Claude Code’s section of built-in software engineering instructions, which only the full system prompt includes, alongside your style. See
How output styles work
. Default:
false
force-for-plugin
No
Plugin output styles only. Set to
true
to apply this style automatically whenever the plugin is enabled. Overrides the user’s
outputStyle
setting. If multiple enabled plugins set this, Claude Code uses the first one loaded. Default:
false
#### Choose between an output style and other features
An output style applies to every response in a session. It’s an instruction Claude follows, so nothing enforces it. When what you want is narrower than every response, or has to happen without fail, another feature fits better.
This table matches what you want to the feature that does it:
You want
Use
Why it fits
Every response in a certain voice, length, or format, or Claude in a different role
An output style
It applies to the whole session, and you switch styles with one command
Claude to know your project’s conventions, commands, and structure
CLAUDE.md
It holds what Claude should know about the codebase, and it stays loaded whichever style you pick
Instructions for one kind of task, such as a release checklist or a review procedure
A
skill
Claude loads it only when you invoke it or the task matches, so it doesn’t shape unrelated responses
Something to happen every time without exception, such as formatting after each edit or blocking a command
A
hook
Claude Code runs a hook itself at a lifecycle event, so it doesn’t depend on Claude following an instruction
A helper with its own instructions, model, and tools for a focused task
A
subagent
It runs in a separate context with its own system prompt and returns a summary to your conversation
An addition to Claude’s instructions that you pass when you start Claude Code
--append-system-prompt
It appends to the system prompt without removing anything
These features combine. For example, you can use CLAUDE.md for what Claude should know, an output style for how it responds, and a hook for anything that has to be guaranteed.
Extend Claude Code
compares the rest of the extension features.
#### How output styles work
An output style changes the instructions Claude Code gives Claude.
Claude Code sends the active style’s instructions with every request.
On the full system prompt, custom output styles leave out Claude Code’s section of built-in software engineering instructions, such as how to scope changes, write comments, and verify work, unless
keep-coding-instructions
is set to
true
. The shorter system prompt doesn’t include that section, so the field has no effect there. To rely on the field, set
CLAUDE_CODE_SIMPLE_SYSTEM_PROMPT
to
0
, which selects the full prompt on any model.
Output styles apply to the main conversation and to a
fork
, which inherits the parent’s whole conversation and system prompt. Other
subagents run their own system prompt
, so styles don’t change how they respond.
Token usage depends on the style. A style’s instructions add input tokens, though prompt caching reduces this cost after the first request in a session.
The built-in Explanatory and Learning styles produce longer responses than Default by design, which increases output tokens. The Concise style does the opposite by instructing Claude to keep responses short by default. For custom styles, output token usage depends on what your instructions tell Claude to produce.
#### Related resources
Settings
: where the
outputStyle
field lives and how settings precedence works
Permission modes
: how the Proactive style compares to auto mode
Plugins
: package and distribute output styles alongside skills, hooks, and agents
Debug your configuration
: diagnose why an output style isn’t taking effect

## Source (tools-reference): https://docs.claude.com/en/docs/claude-code/tools-reference

Tools reference - Claude Code Docs
#### Documentation Index
Fetch the complete documentation index at:
/docs/llms.txt
Use this file to discover all available pages before exploring further.
Skip to main content
Assistant
Responses are generated using AI and may contain mistakes.
Claude Code has access to a set of built-in tools that help it understand and modify your codebase. The tool names are the exact strings you use in
permission rules
,
subagent tool lists
, and
hook matchers
.
To control which tools Claude can use and when it asks first, configure
permission rules
in your settings,
hooks
, or a
subagent’s tool list
. See
Configure tools with permission rules and hooks
for each place that accepts a tool name.
To add custom tools, connect an
MCP server
. To extend Claude with reusable prompt-based workflows, write a
skill
, which runs through the existing
Skill
tool rather than adding a new tool entry.
The following table lists the built-in tools and what each one does:
Tool
Description
Agent
Spawns a
subagent
with its own context window to handle a task. With
agent teams
enabled, a call that carries a
name
can launch a
teammate
instead. See
Agent tool behavior
Artifact
Publishes an HTML file to claude.ai as an
artifact
: a private, interactive page. You can share it with a public link, or inside your organization on Team and Enterprise plans, where public sharing requires an Owner to
enable it
. Requires a Pro, Max, Ultra, Team, or Enterprise plan and
/login
authentication; see
Availability
AskUserQuestion
Asks multiple-choice questions to gather requirements or clarify ambiguity. Questions stay open until you answer them by default. See
AskUserQuestion tool behavior
Bash
Executes shell commands in your environment. See
Bash tool behavior
CodeHost
Posts a comment, resolves a thread, or re-runs a failed GitLab or Azure DevOps check, under your name. Available during a
/ship
or
/steward
watch
on GitLab, Bitbucket, or Azure DevOps, except a
limited watch
. Requires Claude Code v2.1.348 or later
CronCreate
Schedules a recurring or one-shot prompt within the current session. See
session-scoped scheduled tasks
CronDelete
Cancels a session-scoped scheduled task by ID
CronList
Lists all session-scoped scheduled tasks
Edit
Makes targeted edits to specific files. See
Edit tool behavior
EndConversation
Ends the session, in rare cases of sustained abusive input or when you ask Claude to end the session and then confirm. See
EndConversation tool behavior
EnterPlanMode
Has Claude design an approach before coding, in plan mode or
a sidebar
EnterWorktree
Creates an isolated
git worktree
and switches into it, or switches into an existing worktree. See
EnterWorktree tool behavior
ExitPlanMode
Presents a plan for approval and exits plan mode
ExitWorktree
Exits a worktree session, keeps or removes the worktree, and returns to the original directory. In
Manual mode
on v2.1.327 or later, asks before removing a worktree that has unpushed commits or files that
git status
lists. Not available to subagents that already run in their own working directory, such as with
isolation: worktree
Glob
Finds files based on pattern matching. Absent by default on macOS, Linux, and WSL. See
Glob tool behavior
Grep
Searches for patterns in file contents. Absent by default on macOS, Linux, and WSL. See
Grep tool behavior
ListAgents
Lists the agents and sessions Claude can message with
SendMessage
. Backs the
/list-agents
command. See
which sessions Claude can reach
. Appears only in sessions where
cross-session messaging is enabled
ListConnectors
Lists installed
claude.ai connectors
.
Cloud sessions
only
ListMcpResourcesTool
Lists resources exposed by connected
MCP servers
. Excludes
MCP Apps UI resources
, which are pages for a host application to render
ListPlugins
Lists the
plugins enabled for your claude.ai account
. Requires a
cloud session
or the
desktop app
. Not available on
third-party providers
ListSkills
Lists the
skills enabled for your claude.ai account
. Available in the same sessions as
ListPlugins
LSP
Code intelligence via language servers: jump to definitions, find references, report type errors and warnings. See
LSP tool behavior
McpEvents
Lists the events that connected MCP servers offer and subscribes to one. See
MCP events
Monitor
Runs a command in the background and feeds each output line back to Claude, so it can react to log entries, file changes, or polled status mid-conversation. Can also open a WebSocket and treat each incoming message as an event. See
Monitor tool
NotebookEdit
Modifies Jupyter notebook cells. See
NotebookEdit tool behavior
PowerShell
Executes PowerShell commands natively. See
PowerShell tool
for availability
propose_skills
Shows a card of proposed skills for you to review and save to your claude.ai account. Available in some
Projects
and cloud
Cowork
sessions
PushNotification
Sends a desktop notification from a local session, and a phone push with
Remote Control
or in a
cloud session
. Push delivery runs through Anthropic-hosted infrastructure, which is not accessible from Amazon Bedrock, Claude Platform on AWS, Google Cloud’s Agent Platform, or Microsoft Foundry
Read
Reads the contents of files. In Manual mode, asks before reading most files outside your
working directories
. See
Read tool behavior
ReadMcpResourceTool
Reads a specific MCP resource by URI
ReadNotifications
Reads
MCP events
and the notifications queued for a
cloud
or
Remote Control
session
RemoteTrigger
Creates, updates, runs, and lists
cloud scheduled tasks
, formerly routines, on claude.ai. Backs the
/schedule
command. Creating, changing, or running a task needs permission on Claude Code v2.1.317 or later. The
RemoteTrigger
input reference
documents its actions and the organization policies that remove the tool. Requires a Pro, Max, Ultra, Team, or Enterprise plan. Not available on Amazon Bedrock, Claude Platform on AWS, Google Cloud’s Agent Platform, or Microsoft Foundry
REPL
Runs the JavaScript that Claude writes in
Code Mode
. Available only when Code Mode is on. For how Claude Code checks the tool calls in that code, see
Permission checks
ReportFindings
Reports code-review findings as a structured list, with a file, summary, and failure scenario per finding, so Claude Code can render them. Claude calls it when active code-review instructions tell it to. Claude can also give a finding an optional
category
slug, such as
correctness
or
test-coverage
ScheduleWakeup
Reschedules the next iteration of a
self-paced
/loop
. Claude calls this at the end of each iteration to pick when the next one runs, between one minute and one hour out. To end the loop instead, Claude calls it with
stop: true
, which cancels the pending wakeup. The pending wakeup appears in
session_crons
in
Stop hook input
SearchMcpRegistry
Searches for claude.ai connectors by keyword. Cloud sessions only
SearchPlugins
Searches your claude.ai plugin catalog. Available in the same sessions as
ListPlugins
SearchSkills
Searches claude.ai skills. Available in the same sessions as
ListPlugins
SendFeedback
Removed on December 7, 2026. Previously drafted feedback reports for you to review and send. See
SendFeedback tool behavior
SendMessage
Sends a message to an
agent team
teammate, a
subagent that Claude resumes
by agent ID or name, or one of your other Claude Code sessions. See
cross-session messaging
for which sessions Claude can reach
SendUserFile
Delivers files from the session, such as a generated report, diagram, or screenshot, to the Claude app with an optional caption. Requires the
desktop app
,
Remote Control
, or a
cloud session
. With Remote Control or in a cloud session, files pass through Anthropic-hosted infrastructure. Off in most sessions on
third-party providers
ShareOnboardingGuide
Uploads
ONBOARDING.md
and returns a share link teammates can open in Claude Code. Called from
/team-onboarding
after the guide is written. Available to claude.ai subscribers on Team and Enterprise plans
Skill
Executes a
skill
. Can ask for your approval before running a skill that sets
allowed-tools
,
disallowed-tools
, or
hooks
, or a
skill from an MCP server
SubagentHandback
Delivers a subagent’s final report to whichever conversation receives that subagent’s result. Provided only in
auto mode
, to most subagents other than
forks
. The classifier reviews the report before it’s delivered. Requires Claude Code v2.1.271 or later
SuggestConnectors
Suggests connectors from
SearchMcpRegistry
results. Cloud sessions only
SuggestPluginInstall
Shows a
card of suggested plugins
you can add. Available in the same sessions as
ListPlugins
SuggestSkills
Shows a card of claude.ai skills you can add. Available in the same sessions as
ListPlugins
TaskCreate
Creates a new task in the task list. Provided by default only on the models listed under
Task tool availability
, and on other models when you opt in
TaskGet
Retrieves details for a specific task. Provided by default only on the models listed under
Task tool availability
, and on other models when you opt in
TaskList
Lists all tasks with their current status. Provided by default only on the models listed under
Task tool availability
, and on other models when you opt in
TaskOutput
Removed in v2.1.277. Previously retrieved output from a background task; Claude reads a background task’s
output file
with
Read
instead
TaskStop
Stops a running background task by ID. It also accepts an
agent-team teammate
or a named background agent by agent ID or name. When no task matches the ID, the error lists the running background agents by ID and description, including agents that another agent spawned
TaskUpdate
Updates task status, dependencies, details, or deletes tasks. Provided by default only on the models listed under
Task tool availability
, and on other models when you opt in
TodoWrite
Manages the session task checklist. Disabled by default in favor of
TaskCreate
,
TaskGet
,
TaskList
, and
TaskUpdate
. Set
CLAUDE_CODE_ENABLE_TASKS=0
to re-enable it in
sessions that have the task-tracking tools
ToolSearch
Searches for and loads deferred tools when
tool search
is enabled
WaitForMcpServers
Waits for one or more
MCP servers
that are still connecting in the background, so a request can use their tools without restarting the session. Only appears when
tool search
is disabled, since
ToolSearch
handles the wait when it’s enabled
WebFetch
Fetches content from a specified URL. See
WebFetch tool behavior
WebSearch
Performs web searches. See
WebSearch tool behavior
Workflow
Runs a
dynamic workflow
: a script that orchestrates many subagents in the background and returns one consolidated result
Write
Creates or overwrites files. See
Write tool behavior
#### Configure tools with permission rules and hooks
For the most part, Claude decides when to use these tools and you don’t need to name them yourself when interacting with Claude. You reference tool names directly when defining permissions and other configuration:
in
permissions.allow
and
permissions.deny
in settings, and the
/permissions
interface
in the
--allowedTools
and
--disallowedTools
CLI flags
. Use the
--allowedTools
flag to
pre-approve tools in a script
in the Agent SDK’s
allowedTools
and
disallowedTools
options
in a
skill’s
allowed-tools
frontmatter
All of these accept the same rule format,
ToolName(specifier)
. The specifier depends on the tool, and several tools share a format:
Rule format
Applies to
Details
Bash(npm run *)
Bash, Monitor
Command pattern matching
PowerShell(Get-ChildItem *)
PowerShell
Command pattern matching
Read(~/secrets/**)
Read, Grep, Glob, LSP
Path pattern matching
Edit(/src/**)
Edit, Write, NotebookEdit
Path pattern matching
Skill(deploy *)
Skill
Skill name matching
Agent(Explore)
Agent
Subagent type matching
WebFetch(domain:example.com)
WebFetch
Domain matching
WebSearch
WebSearch
No specifier; allow or deny the tool as a whole
To
match all uses
of another tool, such as
ExitPlanMode
or
ShareOnboardingGuide
, write its name without parentheses. For narrower deny and ask rules, see
Match by input parameter
. For a hook’s
if
condition, see
which tools accept a pattern
.
An
Edit(...)
allow rule also grants read access to the same path, so you don’t need a matching
Read(...)
rule. A
Read(...)
deny rule also blocks the Edit and Write tools on the same path, including creating a new file there, because both tools change content Claude has to be able to read back. For the Write tool, the
Read
deny check requires Claude Code v2.1.228 or later.
Hook
matcher
fields use bare tool names, not the parenthesized rule format. See
matcher patterns
for the matching rules. For the field names each tool passes to
tool_input
in hooks, see the
PreToolUse input reference
.
#### Agent tool behavior
The Agent tool spawns a subagent in a separate context window. The subagent works through its task autonomously, then returns its result to the parent conversation. The parent doesn’t see the subagent’s intermediate tool calls or outputs, only that final result. The same tool can also launch a teammate or a fork:
Teammate
: with
agent teams
enabled, a call that carries a
name
can launch a
teammate
instead, which reports back through team messages rather than by returning a result
Fork
: wherever
fork mode
is on, the tool can launch a
forked subagent
, which inherits the full parent conversation instead of starting fresh
To cap how many turns a subagent runs, set
maxTurns
in the
subagent definition
.
Which tools a non-fork subagent can use depends on the
tools
and
disallowedTools
fields in the
subagent definition
:
Neither field set
: the subagent inherits every
tool available to subagents
.
tools
only
: the subagent gets the listed tools. With
memory
enabled, it also gets Read, Write, and Edit.
disallowedTools
only
: the subagent can’t use the listed tools.
Both set
:
disallowedTools
takes precedence. A tool listed in both is removed.
In every case, the resolved set is limited to the
tools available to subagents
: a tool that isn’t available to subagents is never granted, even when listed in
tools
. Where the conditions in the
SubagentHandback
tools-table entry hold, Claude Code also gives the subagent that tool, even if you leave it out of
tools
or list it in
disallowedTools
.
If no entry in
tools
matches a usable tool, see
Agent would be spawned with zero tools
.
Launching the subagent doesn’t itself prompt for permission. Claude Code checks the subagent’s own tool calls against your permission rules as it runs.
Where you see a subagent’s permission prompts depends on whether it runs in the foreground or the background. Claude Code runs subagents in the background by default, apart from the
cases that run in the foreground
.
Foreground subagents
show the same permission prompts you would see in the main conversation, at the moment each tool call happens.
Background subagents
surface permission prompts in your main session. The prompt names which subagent is asking, and pressing Esc denies that one tool call without stopping the subagent.
To
limit what a subagent can reach
in the first place, narrow its
tools
field, for example by leaving Bash off the list, or set deny rules in your settings.
#### AskUserQuestion tool behavior
Claude uses
AskUserQuestion
to ask you multiple-choice questions when it needs a decision or a clarification. Answer by picking an option, or type your own text through the
Other
row.
##### Question auto-continue timeout
Questions stay open until you answer them. If you want a question you leave unanswered to eventually close and let Claude continue without you, set the
askUserQuestionTimeout
setting to
60s
,
5m
, or
10m
, either in your user
settings.json
or from the
Question auto-continue timeout
row in
/config
.
After a question sits that long with no input, the dialog closes on its own: it submits any options you’d already selected and tells Claude you may be away from your keyboard, so Claude proceeds on its own judgment and can re-ask later. You see a countdown for the last 20 seconds. Press any key to restart the timer. While your terminal reports that its window is focused, the timer doesn’t count down.
A question Claude asks in a
background session
, in
screen reader mode
, or while the session is connected to
Remote Control
waits until you answer it. The timeout applies only to
AskUserQuestion
’s multiple-choice questions.
#### Bash tool behavior
The Bash tool lets Claude run shell commands, such as builds, tests, and
git
commands. Separate commands don’t share a shell process, so only
some state persists between them
.
You can change the limits on commands and how they run:
If a command times out or its output is cut off, check the
timeout and output limits
For a long-running process such as a dev server, Claude can start a
background command
To cap the memory that commands can use, set a
memory limit on Linux and WSL
If you audit the processes that Claude Code starts, see how it runs
read-only commands on Windows
##### What persists between commands
In the main session, Claude’s
cd
carries over to later Bash commands only from a foreground command that exits 0. The command must also end inside the project directory or an
additional working directory
, such as one you added with
--add-dir
,
/add-dir
, or
additionalDirectories
in settings.
By default, if that command ends outside those directories, Claude Code resets to the project directory and appends
Shell cwd was reset to <dir>
to the tool result.
To disable this carry-over, set
CLAUDE_BASH_MAINTAIN_PROJECT_WORKING_DIR=1
.
Subagent sessions never carry over working directory changes.
Environment variables don’t persist. An
export
in one command won’t be available in the next.
Claude Code starts a non-interactive shell, sources
~/.zshrc
for Zsh or
~/.bashrc
for Bash, and applies the aliases, functions, and shell options it captures to Bash commands.
Activate your virtualenv or conda environment before launching Claude Code. To make environment variables persist across Bash commands, set
CLAUDE_ENV_FILE
to a shell script before launching Claude Code, or use a
SessionStart hook
to populate it dynamically.
##### Timeout and output limits
Each foreground command runs under a timeout. When Claude wants longer than the default for a command, it passes the
timeout
parameter with that call.
To change the foreground timeout, set these
environment variables
in milliseconds:
BASH_DEFAULT_TIMEOUT_MS
: the timeout when Claude passes none, two minutes by default
BASH_MAX_TIMEOUT_MS
: the ceiling that caps the timeout Claude requests, ten minutes by default. If
BASH_DEFAULT_TIMEOUT_MS
is larger, its value is the ceiling.
The
PowerShell tool
follows the same timeout rules and reads the same two variables. Background commands in unattended sessions have a separate
time limit
.
###### Output limits
Claude Code limits how much of a command’s output reaches Claude inline, with one limit for a valid result and another for a failure:
Result
What Claude gets
Valid
Inline up to roughly 30,000 characters by default. Past that, the path of a file saved to the session directory and truncated past 64 MiB, plus a preview of up to 2,000 characters. Claude can read or search the file for the rest
Failure
Inline up to roughly 10,000 characters. Past that, a head-and-tail excerpt of that size, with no file path
A command that exits 0 is a valid result. In the Bash tool, exit code 1 can count as valid only for these commands:
grep
,
rg
,
egrep
,
fgrep
, and
git grep
find
diff
and
git diff
test
and
[
To let Claude see further into long output, such as a verbose build or a full test-suite log, change one of these:
Valid result
: set the
bashOutputMaxChars
setting to the number of characters Claude receives inline, up to 128,000.
Failure
: outside
cloud sessions
, raise the
BASH_MAX_OUTPUT_LENGTH
variable, up to 150,000. The excerpt comes from that many characters at the start of the output, 30,000 by default.
If you set both,
bashOutputMaxChars
overrides the variable.
Claude Code stops a command whose output passes 5 GB.
##### Background commands
For long-running processes such as dev servers or watch builds, Claude can set
run_in_background: true
to start the command as a background task and continue working while it runs. List and stop background tasks with
/tasks
. After you stop one there, or from a connected client such as the desktop app, Claude moves on instead of waiting for it. If a subagent started the command, it’s that subagent that moves on.
###### When a background command stops
A command that a
foreground subagent
started stops when that subagent’s run ends, whether it finished, failed, or was interrupted. A command that the main conversation or a background subagent started keeps running after a final response, until it exits, is stopped, or reaches its
time limit
.
When you run Claude Code in non-interactive mode with the
-p
flag, it
can wait after the result
for a command that the main conversation started. When that
-p
run exits, Claude Code stops the commands that a background subagent started.
###### Time limit for background commands
In a session that runs unattended, such as a run with the
-p
flag, an Agent SDK application, a CI job, or a cloud session, background Bash and PowerShell commands have a time limit. A local session you work in from a terminal, the desktop app, or the VS Code extension has no time limit on background commands.
The time limit counts from the moment the command enters the background:
A command that Claude starts in the background gets 30 minutes, or the
timeout
Claude passes with
run_in_background
, up to a maximum of 2 hours
A command that starts in the foreground and then moves to the background at its timeout gets 30 minutes from the move. If Claude asked for a
timeout
past the
foreground ceiling
, the command gets the unused part when that’s longer, up to 2 hours
In a run with the
-p
flag whose prompt you pass as text rather than with
--input-format stream-json
, both defaults are 10 minutes instead of 30.
When a background command reaches its time limit, Claude Code stops it with the notice
Background command "<description>" was stopped after reaching its background time limit
. Claude can start the command again with a longer
timeout
.
###### Raise the time limit for background commands
Two
environment variables
raise these limits, for Bash and PowerShell commands alike. Both take milliseconds, and neither can shorten a limit: a lower value leaves the defaults and the 2-hour maximum in place.
Set
BASH_DEFAULT_TIMEOUT_MS
above
1800000
to replace the 30-minute default with that value, both for commands Claude starts without a
timeout
and for moved commands. In a
-p
run whose prompt you pass as text, any value above
600000
replaces its 10-minute default
Set
BASH_MAX_TIMEOUT_MS
above
7200000
to raise the 2-hour maximum to that value. Setting
BASH_DEFAULT_TIMEOUT_MS
above
7200000
raises the maximum the same way
###### Foreground commands that move to the background
When a foreground command reaches its timeout, Claude Code can move it to the background.
Setting
CLAUDE_CODE_DISABLE_BACKGROUND_TASKS=1
or running in
bare mode
disables auto-backgrounding, so a command that reaches its timeout stops instead.
The result of a command moved to the background states what happened:
When the timeout triggers the move, the result reports it explicitly:
Command did not complete within its 120s timeout and was moved to the background
, with the seconds matching the timeout that applied, followed by the task ID and the path of the file the output is being written to.
In an interactive session, a
background subagent’s
command can move after 3 minutes, before its timeout. The result then includes
Command was moved to the background (ID: <id>) after running for 180s
.
A
cd
,
pushd
,
popd
, or
chdir
inside a command that is moved to the background never carries over: the result states
Session cwd remains <dir>; directory changes made by the backgrounded command do not apply to subsequent commands.
, so Claude doesn’t act on a directory change that didn’t happen.
##### Memory limit on Linux and WSL
On Linux and WSL, set
CLAUDE_CODE_TOOL_MEMORY_LIMIT
to a size such as
4G
to cap the memory that Bash, PowerShell, and
Monitor
tool commands can use, so one runaway build can’t take the memory the rest of the session needs. Requires Claude Code v2.1.233 or later. Before v2.1.246, Monitor tool commands ran outside the cap.
Write the size as a number of bytes or with a
K
,
M
,
G
, or
T
suffix. Set
0
,
off
,
false
,
no
, or
none
to turn the cap off. Claude Code ignores any other value it can’t read as a size, such as
4e9
.
Claude Code counts all of a session’s Bash, PowerShell, and Monitor commands against the one cap, not each command on its own.
Claude Code applies the cap with a memory cgroup. When it can’t set the cgroup up, commands run without a cap, and the debug log from
claude --debug
says why.
After the first process Claude Code starts has turned the cap on, or has turned it off because of an off value or a failed cgroup setup, Claude Code holds that result until you relaunch. To apply a changed or removed value, or a fixed setup, launch
claude
again.
When commands can’t stay under the cap, the kernel kills a command.
Claude Code can also count other kinds of processes it starts against the same limit. Set
CLAUDE_CODE_TOOL_MEMORY_CGROUP_EXCLUDE
to a comma-separated list of the kinds to exempt from the cap; Claude Code applies the cap to every kind not on your list. Set it to
none
to cap every kind, or to
all-new
to cap only Bash, PowerShell, and Monitor tool commands. Requires Claude Code v2.1.246 or later. The kinds you can name:
mcp
: local
MCP servers
lsp
:
language servers
hooks
:
hook
commands
plugin
: commands that
plugins
run
helper
: Claude Code’s own helper commands, such as
git
agent
: child Claude Code processes, such as
agent teammates
Whatever you list, these rules apply:
Unknown names
: Claude Code ignores names it doesn’t recognize
Variable unset
: Claude Code takes the set of other capped kinds from configuration Anthropic delivers from the server, and that set can change over time, so set the variable when you need a set that doesn’t change
Permission-gating hooks
: even with every kind capped, Claude Code excludes from the cap a hook that can block or change the outcome of an action, and any MCP server that such a hook calls, so the kernel killing a permission-gating hook can’t allow the action it was blocking
##### Read-only commands on Windows
On Windows, some read-only Bash commands, such as
cat notes.txt | grep TODO
, can run inside Claude Code without starting the programs they name. If your security or audit tools need these commands to run in
Git Bash
, set the
CLAUDE_CODE_DISABLE_IN_PROCESS_SHELL_READS
environment variable to
1
.
#### Edit tool behavior
The Edit tool performs exact string replacement. It takes an
old_string
and a
new_string
and replaces the first with the second.
These checks must pass for an edit to apply. Before any of them, a path matched by a
Read
deny rule
is refused, including creating a new file there.
Read-before-edit
: Claude reads the file in the current conversation before editing it, and a read cut short with a
PARTIAL view
notice
doesn’t count. Claude Opus 4.6, Claude Haiku 4.5, and older models always require the read. Newer models can edit an unread file when reading it wouldn’t need a permission prompt and the Read tool is available.
Match
:
old_string
must appear in the file exactly as written. A single character of whitespace or indentation difference is enough to miss.
Uniqueness
:
old_string
must appear exactly once. When it appears more than once, Claude either supplies a longer string with enough surrounding context to pin down one occurrence, or sets
replace_all: true
to replace them all.
A file that changed on disk after Claude last read it can still be edited when
old_string
matches the current content exactly and unambiguously and Claude Code can read the file without prompting. Matching against the file’s current content keeps this safe, and the result notes that the file carries other changes so Claude re-reads it before edits that depend on surrounding content. In any other case, such as a stale
old_string
or one that matches more than once without
replace_all
, Claude reads the file again before editing.
Claude can also edit a file without a separate Read after viewing it with a Bash command such as
cat
or
grep
. Those commands are
cat
,
nl
,
bat
,
batcat
,
head
,
tail
,
sed -n 'X,Yp'
,
grep
,
egrep
,
fgrep
, and
rg
, each run on one file with no pipes or redirects. If the command printed none of the file’s text, as when a search matches nothing, the read-before-edit check still applies.
When Claude views a file this way, Claude Code also loads any
subdirectory
CLAUDE.md
and
path-scoped rules
that apply to that file. See
Read and Edit permission rules
for which Bash commands your
Read
and
Edit
deny rules cover.
##### Protect read-only files in Perforce
To keep Edit, Write, and NotebookEdit from overwriting read-only files in a Perforce workspace, set
CLAUDE_CODE_PERFORCE_MODE
to
1
. Those tools then refuse to change read-only files and tell Claude to run
p4 edit
first.
##### Non-UTF-8 files
The Edit, Write, and
NotebookEdit
tools refuse to change a file that isn’t valid UTF-8 and lacks a little-endian UTF-16 byte-order mark. Refused files include non-ASCII text saved in a legacy encoding such as Windows-1252 or Shift-JIS, binary files, and UTF-8 with an invalid byte sequence.
The
error message
tells Claude to make the change with a shell command that keeps the file’s encoding, or to ask you about converting the file to UTF-8 first. Claude can still replace a refused file by deleting it and creating it again with Write. The new file is UTF-8, so the original encoding is lost.
#### EndConversation tool behavior
The EndConversation tool ends the current session. Claude uses it only in two situations:
When you keep sending abusive messages after Claude gives a clear warning and fails to redirect the conversation
When you explicitly ask Claude to end the session, then confirm when Claude asks whether you still want to proceed
General frustration, profanity, or a task going badly don’t qualify, and neither do requests for harmful content, which Claude declines instead of ending the session. Claude Code follows the same approach as claude.ai, which can
end a rare subset of chats
.
After Claude ends an interactive session, the session locks. New prompts and most commands return
Claude ended this conversation. Start a new session (or /clear) to continue.
, and only
/clear
,
/resume
,
/help
,
/exit
, and
/feedback
still run. Claude Code records the end in the session’s transcript, so resuming an ended session restores the lock; the session’s history isn’t deleted.
Resuming an ended session in
non-interactive mode
with the
-p
flag errors and exits with code 1, so a script doesn’t read the ended run as a success.
The tool never prompts for permission, and
PreToolUse hooks
don’t run for it. While any other tool remains, you can’t block it either:
deny and ask rules
naming
EndConversation
have no effect, and neither
--disallowedTools
nor a
--tools
list can remove it. The exemption is deliberate: the tool does nothing except end the conversation, never reading or modifying files or data, and a safeguard of this kind holds only if the session it applies to can’t turn it off. When your deny rules remove every other tool and also match
EndConversation
, as
"*"
does, Claude Code removes it too rather than leaving it as the only tool, unless an allow rule names
EndConversation
explicitly. A deny list that removes every other tool without matching
EndConversation
leaves it in place.
Subagents
never get the tool. Background tasks that share the main conversation’s tool list see it, but calling it there ends nothing.
In the CLI, the tool appears only when all of the following are true:
Model
: the session’s model is Claude Opus 4.8, Claude Sonnet 5, Claude Fable 5, or a later version of one of those families.
Surface
: an interactive terminal session, including a
claude
session in an IDE’s integrated terminal, which is how the
JetBrains plugin
runs it. The tool isn’t available in sessions such as:
non-interactive
-p
runs
sessions through the
Agent SDK
TypeScript and Python packages
GitHub Actions
cloud sessions
Startup mode
: not a
--bare
session. Bare mode loads only shell and file tools, so the tool is never registered there.
Provider
: not available on
Amazon Bedrock
,
Claude Platform on AWS
,
Google Cloud’s Agent Platform
, or
Microsoft Foundry
, or on sessions signed in through a
cloud gateway
.
#### EnterWorktree tool behavior
The EnterWorktree tool creates an isolated
git worktree
and switches into it. Given a
path
, it switches into an existing worktree instead of creating a new one.
Which worktrees
path
can name
: on first entry the target may be a worktree of the current repository. In a repository that contains other repositories, it may also be a worktree of a repository nested inside it. On v2.1.352 or later, a
self-hosted environment
can refuse a nested repository.
Paths outside
.claude/worktrees/
: Claude Code asks for your approval before Claude enters a worktree there, since the session’s working directory and write access move to that location.
From inside a worktree
: from within a worktree session, only the
path
form is available and the target must be under
.claude/worktrees/
of the session’s repository. The same holds for a subagent with a pinned working directory, such as
isolation: worktree
.
When the tool is missing
: once
permissions.blockWritesOutsideWorkingDirectories
is on, Claude Code removes
EnterWorktree
and
ExitWorktree
or refuses calls to them. To keep working in worktrees, see
Claude has no
EnterWorktree
tool
.
#### Glob tool behavior
The Glob tool finds files by name pattern. On Windows, it’s part of the default tool set. On macOS, Linux, and WSL, Claude Code leaves Glob and
Grep
out of the default tool set, and Claude searches with
find
and
grep
through the Bash tool instead. In Claude’s shell those two commands run embedded versions of
bfs
and
ugrep
, and the searches reach your hooks and permission rules as
Bash
calls.
On macOS, Linux, and WSL, you get the Glob and Grep tools back in these cases:
You name
Glob
or
Grep
in
--tools
or
--allowedTools
when you start the session, or in the equivalent
Agent SDK
options. With
--tools
you get the ones you list, and naming either tool in
--allowedTools
restores both. An allow rule in a settings file doesn’t have this effect.
A permissions
deny rule
, the
--disallowedTools
flag, or
--restricted
removes
Bash
from the session.
A
subagent
lists
Glob
or
Grep
in its
tools
field and leaves out
Bash
. The listed tools come back for that subagent only, or for the whole session when it runs as the main session agent through
--agent
or the
agent
setting.
You use
Code Mode
, where the code that Claude writes can call both tools by default. If you check searches with
Bash
rules or hooks,
add checks for both tools
.
##### Glob patterns and results
Glob supports standard glob syntax including
**
for recursive directory matching:
**/*.js
matches all
.js
files at any depth
src/**/*.ts
matches all
.ts
files under
src/
*.{json,yaml}
matches
.json
and
.yaml
files in the current directory
Results are sorted by modification time and capped. If the cap is hit, Claude sees a truncation flag in the result and can narrow the pattern.
Glob doesn’t respect
.gitignore
by default, so it finds gitignored files alongside tracked ones. This differs from
Grep
, which skips gitignored files. To make Glob respect
.gitignore
, set
CLAUDE_CODE_GLOB_NO_IGNORE=false
before launching Claude Code.
##### Glob permission checks
Claude Code decides permission for a Glob call before it checks whether the search directory exists. It still runs the read-permission check for a missing
path
outside the
working directories
, so a permission prompt for a path doesn’t mean the path exists.
#### Grep tool behavior
The Grep tool searches file contents for patterns. On macOS, Linux, and WSL, Grep is absent by default under the same conditions as Glob. See
Glob tool behavior
for when both tools are available.
Grep is built on
ripgrep
and uses ripgrep’s regex syntax. Patterns that include regex metacharacters need escaping. For example, finding
interface{}
in Go code takes the pattern
interface\{\}
. A pattern, glob, or file type that ripgrep rejects returns an error that includes ripgrep’s diagnostic, so Claude can correct the input and search again.
Three output modes control what comes back:
files_with_matches
: file paths only, no line content. This is the default.
content
: matching lines with file and line number. When the tool’s
offset
parameter points past the last match for a pattern that has matches, Grep returns
No entries at this offset
, so Claude widens or resets the offset instead of concluding the pattern doesn’t match.
count
: number of matching lines per file, followed by a total across all matching files. For a
multiline
pattern that can match a line break, Grep counts matches.
Claude can scope results by file with the
glob
parameter, such as
**/*.tsx
, or by language with the
type
parameter, such as
py
or
rust
. By default, patterns match within a single line. Claude can set
multiline: true
to match across line boundaries.
Grep respects
.gitignore
, so gitignored files are skipped. To search a gitignored file, Claude passes its path directly.
Claude Code decides permission for a Grep call before it checks whether the search
path
exists. It still runs the read-permission check for a missing
path
outside the
working directories
, so a permission prompt for a path doesn’t mean the path exists.
If Claude’s
grep
in the Bash tool finds no matches for text you know is there, it may have skipped the file:
By default on macOS, Linux, and WSL,
grep
in Claude’s shell is the
embedded
ugrep
. It leaves binary and gitignored files out of a recursive search.
To search those files, ask Claude to use
command grep -ra
, which runs the system
grep
.
#### LSP tool behavior
The LSP tool gives Claude code intelligence from a running language server. After each file edit, it automatically reports type errors and warnings so Claude can fix issues without a separate build step. Claude can also call it directly to navigate code:
Jump to a symbol’s definition
Find all references to a symbol
Get type information at a position
List symbols in a file
Search for a symbol by name across the workspace
Find implementations of an interface
Trace call hierarchies
Claude Code keeps the tool inactive until you install a
code intelligence plugin
for your language. In
cloud sessions
, Claude Code doesn’t start plugin language servers, so the LSP tool stays inactive there. Claude Code takes the language server’s configuration from the plugin, and you install the server binary yourself.
Claude Code returns an error result for each LSP call on a file whose language server it can’t start.
#### Monitor tool
The Monitor tool lets Claude watch something in the background and react when it changes, without pausing the conversation. Ask Claude to:
Tail a log file and flag errors as they appear
Poll a PR or CI job and report when its status changes
Watch a directory for file changes
Track output from any long-running script you point it at
Connect to a WebSocket feed and report each message as it arrives
For most watches, Claude writes a small script, runs it in the background, and receives each output line as it arrives. For a server that already pushes events, Claude can open a
WebSocket
instead of running a script.
Every watch Claude starts has a deadline: 5 minutes by default, at most 30 minutes, and at most 10 minutes in a
non-interactive
run given a single prompt with
-p
.
At the deadline the watch ends. Claude gets one notice, so it can start the watch again if it’s still needed.
Stop a monitor by asking Claude to cancel it or by ending the session. When you stop a
subagent
that started monitors, for example from
/tasks
, those monitors stop with it.
When Monitor runs a command, it uses the same
permission rules as Bash
, so
allow
and
deny
patterns you have set for Bash apply here too. While
auto mode
is active, Claude Code sets aside allow rules that name
Monitor
itself, along with the other
broad allow rules it drops
, so the classifier reviews Monitor commands the same way it reviews Bash commands.
Monitor needs a minimum version or Git Bash in these cases:
Minimum version
: on Amazon Bedrock, Claude Platform on AWS, Google Cloud’s Agent Platform, or Microsoft Foundry, or with
DISABLE_TELEMETRY
or
CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC
set, Monitor requires Claude Code v2.1.310 or later. The requirement applies when
feature-flag fetching
is off
Windows
: the tool is available only when
Git Bash
is installed
Plugins can declare monitors that start automatically when the plugin is active, instead of asking Claude to start them. See
plugin monitors
.
##### WebSocket source
When a server already pushes events over a WebSocket, Claude can connect to it directly instead of writing a polling script. Each kind of socket activity either becomes an event or ends the watch:
Text messages
: each one becomes one event, even when the message spans multiple lines.
Binary messages
: not passed through. Claude receives a placeholder line such as
[binary frame, 512 bytes]
instead.
Messages larger than 1 MiB
: the watch ends, so subscribe to a filtered feed where one exists.
Socket close
: the watch ends and Claude receives the close code.
A WebSocket watch takes a
ws
input in place of
command
, and a single Monitor call can’t combine the two. The
ws
input has two fields:
Field
Required
Description
url
Yes
The endpoint to connect to. Must be a
ws://
or
wss://
URL with no embedded credentials or whitespace, using ASCII characters only
protocols
No
WebSocket subprotocol names to offer during the handshake. Each entry must be a valid subprotocol token, and the list can’t contain duplicates
The
timeout_ms
deadline applies to a WebSocket watch too: the watch ends at the deadline, and
TaskStop
cancels it early.
Without a
Monitor
allow rule, you’re prompted before Claude opens a WebSocket; in
auto mode
the classifier decides instead, unless an
ask rule
applies. The prompt doesn’t offer an option to skip future prompts for the same host.
###### Addresses and hosts denied to WebSocket watches
Claude Code denies URLs that point at a private, link-local, or cloud-metadata address, including hostnames that your machine resolves to one. Behind a
proxy
, a watch can reach a private, link-local, or cloud-metadata address unless the proxy blocks it, because Claude Code doesn’t check the address the proxy finds. Claude Code also denies hosts in
sandbox.network.deniedDomains
, and when
allowManagedDomainsOnly
is set in managed settings, any host outside the managed allowlist.
If a watch behind a proxy fails with
could not resolve <host>
, restart Claude Code v2.1.319 or later with
CLAUDE_CODE_PROXY_RESOLVES_HOSTS
set to
1
so the proxy looks up the hostname.
###### Bash rules that deny or prompt for WebSocket watches
If Claude Code refuses a
Monitor
call that opens a WebSocket, look for a
deny or ask rule
written
Bash
or
Bash(*)
. Do the same if it prompts for that call despite your
Monitor
allow rule. A rule on every Bash command also covers these WebSocket watches:
Deny rule
: if the rule is in place when the session starts, Claude doesn’t have the Monitor tool, so it can’t start the watch. If you add the rule during a session, Claude’s next
Monitor
call is refused. The refusal reads
Permission to use Monitor has been denied: it runs code as Bash does, and a rule denies Bash.
Ask rule
: you’re asked to approve the watch. You can’t have an allow rule, a
PreToolUse
hook,
bypassPermissions
mode, or the auto mode classifier approve it for you. You can approve it from a
PermissionRequest
hook
. Where nobody can answer, such as in
dontAsk
mode, Claude Code denies the watch.
To let these watches run, narrow the rule to the commands you mean, such as
Bash(rm *)
.
The ask rule, and a deny rule you add during a session, cover these watches in Claude Code v2.1.319 or later.
#### NotebookEdit tool behavior
NotebookEdit modifies a Jupyter notebook one cell at a time, targeting cells by their
cell_id
.
Three edit modes control what happens to the target cell:
replace
: overwrite the cell’s source. This is the default.
insert
: add a new cell after the target. With no
cell_id
, the new cell goes at the start of the notebook. Requires
cell_type
set to
code
or
markdown
.
delete
: remove the target cell.
NotebookEdit refuses to change some
non-UTF-8 files
, such as a Windows-1252 notebook.
Permission rules use the
Edit(...)
path format. A rule like
Edit(notebooks/**)
covers NotebookEdit calls on files in that directory.
##### Replacing a cell clears its saved outputs in the file
When NotebookEdit replaces a code cell, its execution count and saved outputs are cleared. To get the output back, re-run the cell and any cells that use the functions or variables it defines. See
Edit Jupyter notebooks
for the VS Code workflow.
#### PowerShell tool
The PowerShell tool lets Claude run PowerShell commands natively. On Windows, this means commands run in PowerShell instead of routing through Git Bash. How the tool becomes available depends on your platform:
Windows without Git Bash
: the tool is enabled automatically.
Windows with Git Bash installed
: the tool is on by default for claude.ai and Console accounts; set
CLAUDE_CODE_USE_POWERSHELL_TOOL=1
to enable it in Amazon Bedrock, Google Cloud’s Agent Platform, and Microsoft Foundry sessions, or
0
to turn it off.
Linux, macOS, and WSL
: the tool is opt-in.
Your
PreToolUse hooks
receive the tool’s command string in
tool_input.command
, with the same fields as the Bash tool.
Match
Bash|PowerShell
in hooks that inspect shell commands; the
PowerShell hook input section
explains why matching
Bash
alone is not enough.
##### Enable the PowerShell tool
Set
CLAUDE_CODE_USE_POWERSHELL_TOOL=1
in your environment or in
settings.json
:
{
"env"
: {
"CLAUDE_CODE_USE_POWERSHELL_TOOL"
:
"1"
}
}
On Linux, macOS, and WSL, the tool requires PowerShell 7 or later: install
pwsh
and ensure it is on your
PATH
.
On Windows, Claude Code auto-detects
pwsh.exe
for PowerShell 7+ with a fallback to
powershell.exe
for PowerShell 5.1. When the tool is enabled, Claude treats PowerShell as the primary shell. The Bash tool remains available for POSIX scripts when Git Bash is installed.
Claude Code spawns PowerShell with
-ExecutionPolicy Bypass
at process scope only, so
.ps1
scripts and module imports work on default Windows installs without changing the machine’s policy. Process-scope bypass doesn’t override Group Policy
MachinePolicy
or
UserPolicy
, so enterprise policies still apply. To respect the machine’s effective execution policy instead, set
CLAUDE_CODE_POWERSHELL_RESPECT_EXECUTION_POLICY=1
.
##### Bash deny rules also turn off the PowerShell tool
On Windows with Git Bash installed, denying Bash in one of your settings files or with
--disallowedTools
also turns the PowerShell tool off for the session.
A
Bash
rule doesn’t restrict the PowerShell tool, which has
its own permission rules
, so leaving it on could let Claude run what your rule denies in Bash.
To keep the PowerShell tool on alongside a Bash deny rule, do either of these:
Set
CLAUDE_CODE_USE_POWERSHELL_TOOL=1
in your environment or in the
env
block of a settings file, as shown in
Enable the PowerShell tool
.
Add a scoped
PowerShell
permission rule
to a settings file, such as a
PowerShell(git push *)
deny rule.
Without one of these, what a Bash deny rule turns off depends on the rule:
A scoped rule, such as
Bash(git push *)
: only PowerShell, without a warning.
A rule that removes the whole Bash tool, such as a bare
Bash
: both shell tools, leaving Claude none for the session.
##### Shell selection in settings, hooks, and skills
Three additional settings control where PowerShell is used:
"defaultShell": "powershell"
in
settings.json
: routes interactive
!
commands through PowerShell. Requires the PowerShell tool to be enabled.
"shell": "powershell"
on individual
command hooks
: runs that hook in PowerShell. Hooks spawn PowerShell directly, so this works regardless of
CLAUDE_CODE_USE_POWERSHELL_TOOL
.
shell: powershell
in
skill frontmatter
: runs
!`command`
blocks in PowerShell. Requires the PowerShell tool to be enabled.
##### Working directory and variables in PowerShell commands
By default, when a foreground PowerShell command in the main session ends outside your
working directories
, Claude Code resets to the project directory. To reset after each command, set
CLAUDE_BASH_MAINTAIN_PROJECT_WORKING_DIR=1
.
PowerShell commands receive the variables hooks persist through
CLAUDE_ENV_FILE
, under the conditions in
Persisted variables in PowerShell commands
. Requires Claude Code v2.1.296 or later.
##### Exit code 1 from searches and git diff in PowerShell
If a
grep
or
rg
search that matches nothing shows
Error: Exit code 1
when Claude runs it in the PowerShell tool, the search didn’t fail. You don’t need to do anything. The error can appear when the search is part of a longer command. For example, when
rg
exits with code 1,
rg foo | Out-Null
shows the error and
rg foo
doesn’t.
The PowerShell tool can count exit code 1 as a normal result from
grep
,
rg
,
egrep
,
fgrep
,
findstr
,
git grep
, and
git diff
. The searches use exit code 1 to report no matches. From
git diff
, exit code 1 means the files differ. A command that shows the error when Claude runs it
counts as failed
in a skill with
shell: powershell
.
##### Windows encoding and exit codes
When the PowerShell tool uses PowerShell 5.1, redirection with
>
and
>>
writes UTF-8 files.
If you see one of these errors in the PowerShell tool, the command didn’t fail:
where.exe
:
Error: Exit code 1
when it finds no match
fc.exe
and
diff.exe
:
Error: Exit code 1
when the files differ
robocopy
: an exit code from 1 through 7, which reports a result such as files copied. A failed copy exits with 8 or higher.
##### Preview limitations
The PowerShell tool has the following known limitations during the preview:
PowerShell profiles are not loaded
On Windows, sandboxing is not supported
#### Read tool behavior
The Read tool takes a file path and returns the contents with line numbers. It also reads images, PDFs, and Jupyter notebooks.
##### Read images
Read returns PNG, JPEG, GIF, and WebP files as visual content that Claude can see. Claude may see a downscaled version of a large screenshot. If Claude misses fine detail, ask it to crop the region you care about, such as with ImageMagick via Bash, and then read the crop.
Read refuses an image file larger than 128 MB. See
File is too large to read as an image
.
##### Read PDFs
Claude reads short
.pdf
files whole. For PDFs longer than 10 pages, it reads in ranges with a
pages
parameter, such as
"1-5"
, up to 20 pages at a time.
If a page-range read fails with
pdftoppm is not installed
, install poppler-utils for your platform:
macOS
:
brew install poppler
Debian and Ubuntu
:
apt-get install poppler-utils
Windows and other platforms
: a poppler build that puts
pdftoppm
on your
PATH
##### Read Jupyter notebooks
For
.ipynb
files, Read returns all cells with their outputs.
A notebook whose cells come to more than 256 KB, or more than the
token limit
, returns an error instead. On v2.1.346 or later, Claude can then read a range of its cells with
offset
and
limit
. Read refuses a notebook file over 100 MB.
##### Binary files that Read refuses
Read refuses a file whose extension it treats as binary, such as
.xlsx
,
.parquet
,
.heic
, or
.zip
. The error points Claude to a skill for that file type if one is available, or else to a shell command or script that reads the format.
If you
@
-mention
a file that Read refuses, Claude receives the file’s path but not its contents.
##### Large files
One Read call returns up to a token limit. To change the limit, set the
CLAUDE_CODE_FILE_READ_MAX_OUTPUT_TOKENS
variable. Claude reads a larger text file in pages with the
offset
and
limit
parameters.
On Claude Code v2.1.296 or later, Claude can instead set
allow_large: true
to read the whole file, or a long line range, in one call. It does this when it needs to, for example because you asked for the entire file. That read is sized against the room left in the session’s
context window
instead of the default limits. Images, PDFs, and notebooks keep their limits.
What Claude receives when a read goes over the default limits:
Whole file over the token limit
: the first page of the file, with a
PARTIAL view
notice saying how much of the file it received and how to read more with
offset
and
limit
Whole file over 256 KB, or an
offset
or
limit
read over the token limit
: an error telling it to read a portion with
offset
and
limit
, or to search for specific content with
Grep
instead
#### SendFeedback tool behavior
Claude-drafted feedback was removed on December 7, 2026, along with its SendFeedback tool, draft cards, and
/feedback
queue. To send feedback, run
/feedback
at the Claude Code prompt and write the report yourself.
Your unsent drafts stay in
~/.claude/feedback/drafts/
as JSON files.
Automatic cleanup
can delete a draft once 30 days have passed since it was last saved, or sooner if your
cleanupPeriodDays
setting is shorter.
#### Task tool availability
The task-tracking tools are these:
The four Task tools:
TaskCreate
,
TaskGet
,
TaskUpdate
, and
TaskList
TodoWrite
, which replaces the Task tools when you set
CLAUDE_CODE_ENABLE_TASKS=0
Claude Code provides them by default in these cases:
You use Opus 4.7, Sonnet 4.6, Haiku 4.5, or an earlier model
You work in a
background session
or a
cloud session
, on any model
In other cases, the tools are off until you opt in, and Claude adds nothing to the
task list
while it works. Those cases include a model ID that Claude Code doesn’t recognize, such as a custom model name served through an
LLM gateway
.
On later models, Claude keeps track of multi-step work without a written checklist, and the tools’ definitions and reminders take up context. To opt in, do one of the following:
Export
CLAUDE_CODE_ENABLE_TODO_TOOLS=1
before you start Claude Code, for example
CLAUDE_CODE_ENABLE_TODO_TOOLS=1 claude
Name one of the tools in
--allowedTools
, for example
claude --allowedTools TaskCreate
List the tools in
--tools
, which restricts the session’s built-in tools to the ones it names. Include the tools you want alongside the other built-in tools you use
In the Agent SDK, the
allowedTools
and
tools
options
work the same way as the two flags
##### Task-tracking tools in subagents and agent teams
A subagent has the task-tracking tools only when your session has them. An in-process
agent team
teammate has the task-tracking tools when your session does.
A
split-pane
teammate is a separate Claude Code process that
inherits
your
--tools
list and deny rules, not
--allowedTools
, so check what you set:
No
--tools
list or deny rule, and
CLAUDE_CODE_ENABLE_TODO_TOOLS
unset for the teammate
: the teammate has the task-tracking tools its own model has by default.
CLAUDE_CODE_ENABLE_TODO_TOOLS
exported in your shell
: Claude Code doesn’t pass the variable to the teammate. To set it for the teammate too, pass it in
--settings
when you start your session:
claude --settings '{"env":{"CLAUDE_CODE_ENABLE_TODO_TOOLS":"1"}}'
.
--tools
naming the task-tracking tools
: the teammate has them on any model.
A task-tracking tool missing from
--tools
or named in a deny rule
: the teammate lacks that tool.
#### WebFetch tool behavior
Claude uses WebFetch to look something up on a web page. The URL can come from you or from Claude, for example from a
WebSearch
result. For most pages, Claude doesn’t see the full text. It asks a question about the page, and a separate model call reads the page and returns an answer.
##### Allow a domain
Terminal and VS Code sessions
start in auto mode by default
. In auto mode, you don’t see a prompt before a fetch, except for a domain that an
ask
rule matches. The
classifier
reviews the fetch instead and can block it. In Manual and
acceptEdits
modes, Claude Code asks for your permission.
To approve a domain ahead of time, add an allow rule to a
settings file
, or select
Yes, and don’t ask again for
<domain>
when a prompt offers it. This example allows
example.com
:
{
"permissions"
: {
"allow"
: [
"WebFetch(domain:example.com)"
]
}
}
To confirm, run
/permissions
in a session. The dialog lists the rule. Select it to see which settings it comes from.
To allow
Use this rule
One domain
WebFetch(domain:example.com)
Its subdomains
WebFetch(domain:*.example.com)
Every site
WebFetch
or
WebFetch(domain:*)
. See
how the two differ
.
With a
domain:
allow rule,
sandboxed Bash commands
can also reach the domain, unless a setting such as the managed
allowManagedDomainsOnly
key makes sandboxing ignore the rule.
##### Block a site or turn WebFetch off
Goal
What to do
Block a domain
Add a
WebFetch(domain:...)
rule for it to
deny
Require a prompt for a domain
Add a
WebFetch(domain:...)
rule for it to
ask
Turn WebFetch off
Add
WebFetch
to
deny
, or set
CLAUDE_CODE_DISABLE_WEB_FETCH
to
1
Outside the sandbox, if Bash is allowed, Claude can still use
curl
,
wget
, or other tools to reach any URL. See
Tool-specific permission rules
.
To apply a
WebFetch
rule to your organization, put it in
managed settings
.
##### Fix unexpected WebFetch prompts and denials
The following table has fixes for a fetch that’s blocked or denied, and for a permission prompt you didn’t expect or didn’t get.
Symptom
Fix
A fetch fails for a domain you allowed
The URL also has to pass the
WebFetch domain safety check
, unless you turn the check off with
skipWebFetchPreflight
. See
WebFetch domain safety check failed
.
In auto mode, a fetch is blocked and you see no prompt
Add an allow rule for the domain. If the classifier blocked the fetch, you can also open
/permissions
in the terminal and
approve the fetch
under the
Recently blocked
tab so Claude can retry.
In
claude -p
or the Agent SDK, a fetch is denied
These runs
start in Manual mode
, and a call that needs approval is denied. Add an allow rule or start in auto mode.
A rule in your own settings file has no effect
If your organization sets
allowManagedPermissionRulesOnly
, Claude Code ignores the rule for
WebFetch
calls. Ask your administrator to add it to managed settings.
Permission prompts continue after you add the domain to the sandbox’s
allowedDomains
That list doesn’t approve fetches, so add a WebFetch allow rule
No prompt for a domain you didn’t allow
Claude Code skips the prompt for a built-in set of preapproved documentation domains, and in
auto
and
bypassPermissions
modes. To require the prompt anyway, add an
ask
rule for the domain. Sandboxed Bash commands don’t inherit the preapproved set.
A claude.ai artifact link brings another prompt
See
Read an artifact shared with you
##### Fix a failed WebFetch request
These fixes cover cases where Claude says it couldn’t fetch a page.
Symptom
Fix
In a cloud session, Claude says the network blocks the domain
An allow rule isn’t enough there. Also
add the domain
to the cloud environment’s network access.
Claude can’t fetch a local or intranet server
WebFetch
refuses
localhost
and any other hostname without a dot. Ask Claude to reach the server with
curl
through the Bash tool.
Claude reports a redirect and stops there
Ask Claude to fetch the new URL. When a redirect changes the host by more than adding or dropping
www.
, WebFetch returns the new URL and no page content.
Claude says the download ran out of time
A download fails after five minutes. To change the limit, set
CLAUDE_CODE_WEBFETCH_DEADLINE_MS
.
##### Fix missing or outdated page content
Claude’s reply can leave out anything on the page that Claude didn’t ask about. In the terminal, press
Ctrl+O
to see what Claude asked and the answer it received.
Symptom
Fix
Claude says a page doesn’t cover something you know is there
Ask Claude to fetch the page again and tell it what to look for. For the raw page, ask it to run
curl
on the URL through the Bash tool.
Claude leaves out the end of a long page, or says part of it wasn’t read
Ask Claude to fetch the next part of the page. This requires Claude Code v2.1.290 or later. The
web-fetch
subagent
reads pages of up to about 48,000 characters in full, and WebFetch reads the first 100,000 when Claude calls it.
Claude describes a page as it was before a recent change
WebFetch reuses its copy of a page for 15 minutes. To change how long, set
CLAUDE_CODE_WEBFETCH_CACHE_TTL_MS
.
##### Find out why WebFetch is unavailable
If Claude can’t fetch any page, run
/status
in a terminal or VS Code session and check the
Organization configuration
and
Organization policy
lines:
Organization configuration
lists
HIPAA
: WebFetch is off. See
What developers see in Claude Code
.
Organization policy
reports that the policy didn’t load and names web fetch
: follow any fix the line names. WebFetch becomes available again without a restart once a policy that allows it loads.
If
/status
shows neither, look for
WebFetch
under
deny
in a
settings file
, or for
CLAUDE_CODE_DISABLE_WEB_FETCH
set to
1
. To turn WebFetch back on, remove the rule, or unset the variable and start a new session. Ask your administrator to remove a rule that’s in
managed settings
.
##### The web-fetch subagent
web-fetch
is the
subagent
built into Claude Code that reads web pages for Claude. When Claude needs a page, it calls the
Agent tool
to pass
web-fetch
the URL and a question about the page. The subagent calls WebFetch, reads the page, and sends Claude the answer.
Your session can use the subagent when you’re signed in with a claude.ai account on Claude Code v2.1.287 or later. Without it, Claude calls WebFetch itself, and the model that Claude Code uses for
background tasks
reads the page. The subagent is off in setups such as these:
You
turned the subagent off
You connect through an
LLM gateway
on Claude Code v2.1.330 or later
Claude Code
doesn’t fetch feature flags
, such as on Amazon Bedrock or with
DISABLE_TELEMETRY
set
These signs mean the subagent fetched a page:
Terminal
: the permission prompt’s title is
Fetch · from the web-fetch agent
. The line that starts with
Received
shows only a size, such as
Received 87 bytes
.
VS Code
: the fetch appears as an
Agent
row
Desktop app or claude.ai/code
: the fetch appears as a row that opens a subagent pane
claude -p
or the Agent SDK
: in the
system/init
event
,
agents
lists
web-fetch
and
tools
doesn’t list
WebFetch
###### Which model the web-fetch subagent runs on
By default, the
web-fetch
subagent runs on the model that the
haiku
model alias
points to. If the subagent can’t use that model, such as when your
availableModels
allowlist leaves it out, it runs on the same model as the conversation that started it. To choose the model yourself,
run every subagent on one model
.
###### Rules, hooks, and CLAUDE.md with the web-fetch subagent
Your
WebFetch
permission rules
apply to the pages the
web-fetch
subagent fetches, and so do the
PreToolUse
and
PostToolUse
hooks
that match
WebFetch
.
Your configuration
What changes with the subagent
What to do
CLAUDE.md instructions about which pages to fetch
The subagent starts without your CLAUDE.md files, including your organization’s managed one
Restrict fetches with
WebFetch
permission rules
SubagentStart
or
SubagentStop
hooks
Only the hooks defined in
managed settings
run for this subagent
In any other settings file, use a
PreToolUse
or
PostToolUse
hook that matches
WebFetch
A
PostToolUse
hook that parses the
WebFetch
result
The result is the page text. When Claude calls WebFetch itself, the result is an answer to Claude’s question.
Handle both page text and answers in the hook
A
PreToolUse
hook that blocks
Agent
calls
Claude starts the subagent with the
Agent
tool, so the page isn’t fetched
Turn the subagent off
###### Turn off the web-fetch subagent
Turn the
web-fetch
subagent off when your setup depends on Claude calling WebFetch itself, for example when a
PreToolUse
hook blocks every
Agent
call. Add this
deny rule
to a
settings file
, or to managed settings to cover your organization:
{
"permissions"
: {
"deny"
: [
"Agent(web-fetch)"
]
}
}
To confirm, start a new session, ask Claude to fetch a page, and check that the
signs of the subagent
don’t appear. In the
system/init
event,
tools
lists
WebFetch
again and
agents
still lists
web-fetch
.
If your organization sets
allowManagedPermissionRulesOnly
, Claude Code ignores the deny rule in your own settings files, so ask your administrator to add it to managed settings.
##### Identify WebFetch requests to your site
WebFetch sets a
User-Agent
header beginning with
Claude-User
, and an
Accept
header that prefers Markdown over HTML so servers that support content negotiation can return Markdown directly.
#### WebSearch tool behavior
WebSearch runs a query against Anthropic’s
web search
backend and returns result titles and URLs. It doesn’t fetch the result pages. To read a page Claude finds in search results, it follows up with
WebFetch
.
The tool may issue up to eight backend searches per call. Claude can scope results with
allowed_domains
to include only certain hosts, or
blocked_domains
to exclude them. The two lists can’t be combined in a single call.
When the search request hits an overloaded API, Claude Code retries it with backoff; a call that still fails returns an error result.
WebSearch permission rules take no specifier. A bare
WebSearch
entry in
allow
or
deny
is the only form.
The search backend is not configurable. To search with a different provider, add an
MCP server
that exposes a search tool.
WebSearch is available on the Claude API,
Claude Platform on AWS
,
Claude Models on Google Cloud (Anthropic managed)
, and Microsoft Foundry. On Google Cloud’s Agent Platform it works with Opus 4, Sonnet 4, Haiku 4.5, and later models. WebSearch isn’t available on Amazon Bedrock.
##### Session search limit
An interactive terminal session has a limit of 200 WebSearch calls. Searches from the main conversation and from
subagents
, such as a parallel research fan-out, count against the same limit.
While a session is at the limit, searches appear in the conversation as calls that did nothing. Claude gets a notice telling it to continue with the information already gathered, say so in its answer, and, if it needs more searches, ask you to raise the limit.
To get more searches, raise the cap, wait for the limit to refill, or start a new conversation:
Raise the cap
: set the
CLAUDE_CODE_MAX_WEB_SEARCHES_PER_SESSION
environment variable to a positive whole number, such as
500
. The cap can be raised but not turned off.
Wait for the refill
: on Claude Code v2.1.290 or later, an interactive terminal session’s limit refills at about 100 calls per hour. To change the rate, set
CLAUDE_CODE_WEB_SEARCH_REFILLS_PER_HOUR
to a number of calls per hour, such as
50
.
Start a new conversation
: running
/clear
at the Claude Code prompt also resets the count. If work that can still spawn subagents survives the clear, such as a running workflow, the count carries over instead.
In
non-interactive mode
with
-p
and in the
Agent SDK
, the limit applies per turn, not per session. A turn lasts from a message you send until Claude finishes responding. The limit resets when you send the next message after that or start a new
claude -p
run, even with
--continue
or
--resume
. For more searches, raise
CLAUDE_CODE_MAX_WEB_SEARCHES_PER_SESSION
or set a refill rate with
CLAUDE_CODE_WEB_SEARCH_REFILLS_PER_HOUR
.
#### Write tool behavior
The Write tool creates a new file or overwrites an existing one with the full content provided. Write refuses to overwrite some
non-UTF-8 files
, such as Shift-JIS text.
With some models and files, Claude must read an existing file in the current conversation before overwriting it:
Claude Opus 4.6, Claude Haiku 4.5, and older models always require the read, so a Write to an unread existing file fails with an error.
Other models can overwrite an unread file when reading it wouldn’t need a permission prompt and the Read tool is available. Claude might still need to read a file outside your
working directories
first.
Some files require the read on every model, such as Jupyter notebooks and files Claude has read only partially with a
PARTIAL view
notice
.
Viewing the file with Bash can also satisfy this requirement under the same rules described in
Edit tool behavior
.
#### Check which tools are available
Your exact tool set depends on your provider, platform, and settings. To check what’s loaded in a running session, ask Claude directly:
What tools do you have access to?
Claude gives a conversational summary. For exact MCP tool names, run
/mcp
.
The
advisor tool
is a
server tool
that the API runs, rather than a tool that Claude Code implements. It has no name you can reference in permission rules or hook matchers.
#### See also
MCP servers
: add custom tools by connecting external servers
Permissions
: permission system, rule syntax, and tool-specific patterns
Subagents
: configure tool access for subagents
Hooks
: run custom commands before or after tool execution

## Source (changelog): https://raw.githubusercontent.com/anthropics/claude-code/main/CHANGELOG.md

### Changelog

#### 2.1.358

- Windows: Improved auto mode to check an `rm` in Git Bash whose target isn't written out, such as `cd out && rm -rf *`, instead of asking or refusing

#### 2.1.357

- Bug fixes and reliability improvements

#### 2.1.356

- Bug fixes and reliability improvements

#### 2.1.355

- Bug fixes and reliability improvements

#### 2.1.354

- Added Claude Opus 5.6 (`claude-opus-5-6`), now the default Opus model on most plans and providers — 1M context, $4/$20 per Mtok
- Added Claude Sonnet 5.6 (`claude-sonnet-5-6`), now the default Sonnet model on most plans and providers — 1M context, $2/$10 per Mtok
- Changed Opus 5.5 and Sonnet 5.5 picks saved to your account to move to 5.6 (on Enterprise, once an admin allows it); model IDs in settings stay. To go back, use `/model claude-opus-5-5`
- Changed effort to start at medium on Opus 5.6 and Sonnet 5.6: a level or auto-compact window you saved for Opus 5.5 or Sonnet 5.5 doesn't carry over. Set it again with `/effort` or `/autocompact`
- On Enterprise plans, Opus 5.6 and Sonnet 5.6 are off at first, and an admin can turn them on. `opus`, `sonnet` and saved 5.5 picks then use them; the default stays on Opus 5.5 for now
- Opus 5.6 and Sonnet 5.6 aren't available yet on Amazon Bedrock's Mantle endpoint (`bedrock-mantle`)
- Added fast mode for Opus 5.6 on Google Cloud's Agent Platform (Vertex) and Claude Models on Google Cloud (Anthropic managed)
- Changed new sessions with fast mode on, in the terminal and VS Code, to stay on Opus 5.5 where Opus 5.6 can't run fast; pick Opus 5.6 in the model menu to switch
- Changed the default Opus to one that requires data retention, unless your organization is confirmed for zero data retention with it; to stay on Opus 5.5, set `ANTHROPIC_DEFAULT_OPUS_MODEL`
- Changed the Claude apps gateway to stay on the 5.5 models: `auto_include_builtin_models` leaves out Opus 5.6 and Sonnet 5.6, which are refused until an admin lists them under `models`
- Changed the default model on Microsoft Foundry to Sonnet 5.6. Deploy `claude-sonnet-5-6`, or set `ANTHROPIC_DEFAULT_SONNET_MODEL` to a model you have deployed
- Changed Amazon Bedrock to stay on an older Opus and Sonnet in the EU, Japan and Australia while they have no 5.6 profile; `ANTHROPIC_BEDROCK_REGION_PREFIX=global` moves all models to global profiles
- Changed Opus and Sonnet to 5.6 on Google Cloud's Agent Platform and most Bedrock regions. With no quota, requests fail or hang: set `ANTHROPIC_DEFAULT_OPUS_MODEL` and `ANTHROPIC_DEFAULT_SONNET_MODEL`
- Changed `sonnet` and `opusplan` to Sonnet 5.6 in most Bedrock regions (was 4.5) and on Claude Platform on AWS (was 4.6), which turns the to-do list off; `CLAUDE_CODE_ENABLE_TODO_TOOLS=1` keeps it
- Changed terminal and VS Code sessions moved to Sonnet 5.6 on Amazon Bedrock to start in auto mode if no mode is set; set `disableAutoMode` to `"disable"` to stop it
- Added sending local files to connectors that support it (terminal, VS Code, desktop app; not `-p`). Claude asks before the first file to each. On Team and Enterprise, an owner turns on File transfers
- Added saving files that connectors offer, in `connector-downloads` under `~/.claude/projects` (terminal, VS Code, desktop app; not `-p`). On Team and Enterprise, an owner turns on File transfers
- Added Shift+Up/Down (Apple Terminal: Ctrl+X then = or -) to set effort (on clouds, newest models only); not on Claude apps gateway or Claude API with telemetry off (anthropics/claude-code#61904)
- Added `sandbox.filesystem.ask`: paths that sandboxed commands can't open until you allow them on a prompt
- Added a notice when you resume a conversation in a terminal while it's still open in the desktop app or another terminal, because the two can't see each other's work
- Added a start-up warning and a `/status` line when auto memory's `MEMORY.md` is over its 200-line or 25KB load limit
- Added horizontal scrolling with the mouse for wide tables and code blocks in fullscreen, except on third-party providers; set `CLAUDE_CODE_HORIZONTAL_SCROLL=0` to wrap them instead
- Added image thumbnails to the fullscreen transcript in iTerm2 3.7.9 and later, except in tmux and on third-party providers
- Fixed `claude -p --json-schema` and workflow agents with a schema reporting success when the content filter stopped the reply (regression in 2.1.353)
- Fixed updates through npm failing on Linux and macOS when the home folder's path has a backslash (regression in 2.1.353)
- Fixed `/code-review --base <branch>` often reviewing that branch instead of your own changes (regression in 2.1.349)
- Fixed subagents limited to Read, Grep and Glob receiving your recent messages in auto mode (regression in 2.1.347)
- Fixed deleting a background session removing its worktree along with the uncommitted changes of another stopped session that was started inside it
- Fixed a background subagent with its own worktree editing your main checkout if it had changed nothing yet and was resumed after a usage limit or its turn limit
- Fixed worktrees and branches of finished agents sometimes being left behind when several agents end at the same time
- Fixed saves over sshfs emptying or corrupting a file when the server could not store the new content; the save now fails and the old file is kept
- Fixed the late or missing warning in the terminal when a broken link or a file in `~/.claude/projects` stops a conversation from being saved: it now shows at the first failed save and names the folder
- Fixed pressing Up after you queued a slash command such as `/clear` and then a message: it joined the two, so the message was never sent
- Fixed `claude -p` sometimes exiting before a background subagent reported back, when its Monitor or background command ended or it got a message just as it finished
- Fixed `claude -p` stopping background subagents and workflows after 10 minutes while a scheduled wakeup still kept the run open
- Fixed `claude -p` sometimes staying open after background work had finished, and then ending on a second answer, because of a fallback timer that Claude had set
- Fixed `claude -p` sometimes printing no reply when it was stopped by SIGTERM or Ctrl+C while waiting for background work
- Fixed `claude -p` exiting 1 with "No messages returned from query" when a usage-limit update arrived after the result (anthropics/claude-code#103253)
- Fixed `claude -p --json-schema` returning no structured output when `--agent` names an agent with a `tools` list
- Fixed prompt cache misses after a restart in `claude -p` and Agent SDK sessions, caused by a hint about charts in the system prompt that came and went
- Fixed a subagent losing the result of its own subagent if that ran over two minutes, in cloud sessions
- Fixed Claude blindly repeating a tool call after a cloud session was shut down mid-reply: it's now told that the call had started and its outcome is unknown
- Fixed Claude stopping partway to ask what to do when you request more subagents than can run at once: it now starts the rest as others finish
- Fixed Claude sometimes launching the next batch of subagents right after you stop all agents with Ctrl+X Ctrl+K
- Fixed the web search limit not resetting for running subagents after you send a follow-up message in the desktop app, VS Code and cloud sessions
- Fixed `claude stop`, `attach`, `logs`, `respawn` and `rm` not accepting the full session ID that `/status` shows
- Fixed the reply box in `claude agents` closing when the list re-sorted, which sent the rest of the reply to a new or different session
- Fixed reminders and `/loop` running twice when a session is open in two windows: they now run once, in the window you last wrote in
- Fixed Claude sometimes starting again by itself while a `/goal` is active: within a minute after you press Esc, or at a check-in after a usage limit resets when you've turned off auto-continue
- Fixed `/goal` not setting a goal, or losing the file, when sent with a file attached in cloud and Remote Control sessions
- Fixed `claude --model default` failing on Amazon Bedrock, Google Cloud's Agent Platform and Microsoft Foundry when the default model isn't enabled
- Fixed turns failing on Foundry, Bedrock and Vertex when a model alias and its `--fallback-model` or `fallbackModel` list were all unavailable: an older version of the model now answers
- Fixed skills and commands with `model: opus` or `sonnet` using the session's model when `availableModels` or your organization allows only an older version
- Fixed the offer of a newer model on Bedrock and Vertex: a Yes could move a pinned model to another region, such as from `eu.` to `global.`, and the offer came back if project settings pin the model
- Fixed `/model` replacing a saved alias such as `sonnet` or `opus[1m]` with a fixed model ID when you pressed Enter on its row with a third-party provider, so it stopped following newer models
- Fixed picking Sonnet in `/model` on Microsoft Foundry or Bedrock Mantle making later sessions fail when the newest Sonnet isn't available
- Fixed requests failing when a Claude apps gateway lists a model only under a provider's ID, such as `eu.anthropic.claude-opus-5-5`, and `haiku` and background requests when it lists only Haiku 5.5
- Fixed conversations on the default model sometimes switching models when the login expired partway through and was renewed with `/login`
- Fixed a session staying on a skill's or command's `model`, meant for one turn, after you move it to the background or use `--continue` or `--resume`
- Fixed fast mode staying on for the rest of the turn and in subagents after it was switched off
- Fixed long replies on Microsoft Foundry and Google Vertex AI being cut off after 5 minutes while the server was still sending keep-alive pings
- Fixed long answers on Amazon Bedrock never arriving, or being given up after 5 minutes and requested again, with `CLAUDE_CODE_DISABLE_EXPERIMENTAL_BETAS` set or after a stream fails
- Fixed every message and `/compact` failing with "does not support image input" after an image reached a model that takes none; it now answers without images instead of using `--fallback-model`
- Fixed an API error when a damaged PNG was read or pasted, and good images being dropped from the conversation when the Claude API refused a damaged one beside them
- Fixed every later message failing behind some gateways after a command printed NUL bytes, as `find -print0` does
- Fixed sign-in failing for some MCP servers that use Microsoft Entra ID, because Claude Code added a slash to the server's address
- Fixed `claude mcp login` signing you out of the MCP server when run without a terminal, such as in CI or over `ssh` without `-t`
- Fixed `/mcp` and `claude mcp list`, `get` and `login` showing raw HTML when an MCP server answers client registration with an error page; they now say what to check, such as the API key
- Fixed `mcp_tool` hooks sometimes being skipped just after their MCP server's session expired, mainly in `claude -p` and the SDK, and staying off after a remote HTTPS server had refused connections; set `"onFailure": "block"` to block the action when the hook gives no answer
- Fixed SessionStart, Setup, CwdChanged and FileChanged hooks being skipped when the config folder is read-only
- Fixed prompt hooks giving no verdict behind a gateway that doesn't serve the default model yet: they now also try the older model that the conversation falls back to
- Fixed a plugin newly enabled in server-managed settings staying off in VS Code and the desktop app while older settings were cached
- Fixed a missing warning for MCP deny and ask rules with a `C:/` path and no parameter name, and Claude not being told when a rule it saves, such as a `Write(path)` deny rule, won't work
- Fixed auto mode blocking safe actions behind gateways that send the stop reason `END_TURN` in capitals
- Fixed auto mode asking for permission when `cp`, or `sed -n` with `$` or a pattern, only reads a file through a symlink that leads out of the working directories
- Fixed auto mode making parallel subagents repeat Claude in Chrome actions when they work on different sites
- Fixed memory growing with every tool call in auto mode in repositories with many tracked branches
- Fixed needless Bash permission prompts on Bedrock, Vertex, Foundry and gateways: for a `cd` and then only allowed reads when a `Read` deny rule is set, and for `$$(` that is only text
- Fixed `/permissions` sometimes showing none of a project's saved rules in an open session
- Fixed Claude asking you to approve entering a worktree, then failing with "Cannot enter an existing worktree", in sessions that started outside a git repository
- Fixed some healthy worktrees being refused, with advice to remove their `.git` entry, when `git` was briefly slow to answer, as on a busy Windows machine
- Fixed `grep` in the Bash tool hiding lines or keeping blank ones with filters such as `grep -vE '(^#|^\s*$)'`
- Fixed `module`, `ml` and `spack` not being found in Bash commands on accounts that have no `~/.bashrc` or `~/.zshrc`
- Fixed `fnm use` having no effect in Claude Desktop's Code tab on Macs with fnm set up in `~/.zshrc`
- Fixed Claude not being told that a command's long output was cut when it couldn't be saved, or that Grep and Glob results are partial when a message sent with "Send now" stopped the search
- Fixed sandboxed commands sometimes failing to start on Linux when several sessions run at once, and continuing to run on macOS after Claude Code was killed or crashed
- Fixed a cause of unexpected logouts: an idle session renewing its login while a sleeping laptop was briefly awake
- Fixed every prompt failing with a 401 once the sign-in expired, when a leftover `.oauth_refresh.lock` folder had a file in it
- Fixed your subscription plan not being saved after a brief server or network error during sign-in, which could make Sonnet the default model
- Fixed `/usage` Stats showing token totals two to three times too high: each response now counts once, so your totals drop; saved ones are corrected for days whose transcripts are still on disk
- Fixed `/usage` Stats leaving out Workflow agents and the start of sessions whose transcript is over 100 MB
- Fixed `/feedback` saving a file instead of sending your report, and the session survey not showing in VS Code, on a Console sign-in without an API key
- Fixed Macs failing to connect with `NODE_OPTIONS=--use-system-ca`: on every OS it now keeps the built-in certificates, unless `CLAUDE_CODE_CERT_STORE=system` is set (anthropics/claude-code#91426)
- Fixed push notification switches in `/config` overwriting each other's value across devices, and not saving after the sign-in expired; a failed save now shows a warning
- Fixed a queued message taking the lines you had selected in your IDE for your next message
- Fixed CLAUDE.md imports that go through a link to a file outside the project being left out without asking (anthropics/claude-code#113267)
- Fixed background command and monitor output staying in the temp folder after a normal exit with `--no-session-persistence` or `CLAUDE_CODE_SKIP_PROMPT_HISTORY`; background sessions keep theirs
- Fixed the end of a long prompt being cut off below the task list in fullscreen mode
- Fixed Claude Desktop's Code tab asking for permission to read a file that you attached while Claude was working
- Fixed Claude Desktop's Code tab showing no diff for files that a shell command edited when a `PostToolUse` hook runs for Bash, and sometimes ignoring a project's `alwaysThinkingEnabled` setting
- Fixed model switching failing, and auto mode blocking a command, in Claude Desktop after a third-party provider's token expired
- Linux: Fixed some copied text, such as certificates and Perl code, not pasting in other apps on Wayland when `wl-copy` is installed
- Remote Control: Fixed a failed start deleting a returning session's worktree and unpushed commits. Folders from a `WorktreeCreate` hook stay too; if that hook then fails, back up and remove the folder
- Remote Control: Fixed files sent from sessions served by `claude remote-control` not opening in the Claude mobile apps
- Remote Control: Fixed sessions looking idle in the Claude apps after an API error or usage limit, or appearing to keep working after Claude Code couldn't load your organization's required settings
- Remote Control: Fixed faults under `ALL_PROXY` alone: a bare domain in `NO_PROXY` not covering its requests, slow quitting behind a silent proxy, and a stray `%` in a proxy login stopping start-up
- Windows: Fixed long commands being refused or failing to start: Bash over about 30,000 characters, such as one that writes a long file, and PowerShell over about 32,000
- Windows: Fixed "EMFILE: too many open files" errors in auto mode in repositories with hundreds of git worktrees (regression in 2.1.348)
- Windows: Fixed some Grep and Glob searches, mostly in subagents, failing with "Refusing to search" when a relative `Read` deny rule is set
- Windows: Fixed Claude's reply briefly disappearing or showing late when a background task or queued prompt started the next turn
- Windows: Fixed `/desktop` and `claude --desktop` saying that Claude Desktop isn't installed on PCs where company policy blocks registry tools
- Reverted letting `SubagentStop` hooks block structured output or read it in `last_assistant_message` (added in 2.1.353); use a `PreToolUse` hook on `StructuredOutput`
- Improved `/goal`: it takes up to 8,000 characters, up from 4,000, Claude stops sooner once the goal is met, and it says when only a limit such as "or stop after 20 turns" ended the goal
- Improved subagents after you decline one of their tool calls: they're less likely to look for another way to do it
- Improved subagents resumed after your plan's usage limit: they're now told that files may have changed, so they're less likely to overwrite edits you made during the wait
- Improved sandbox permission prompts in fullscreen mode: you can now click a choice to answer, as well as press its keys
- Improved `/doctor prompt-audit` to check saved memories and find writing-style rules, such as "sacrifice grammar", that make Claude's writing worse
- Updated the `/claude-api` skill for Opus 5.6 and Sonnet 5.6, with migration and prompting guidance, and to offer a one-line install of the `ant` CLI on Linux, WSL and macOS
- On Amazon Bedrock, a full model ID such as `claude-opus-5-6` can go to the `global.` profile if your region has none; to stay in your region, map it to a regional profile in `modelOverrides`
- Changed Claude Platform on AWS, Claude Models on Google Cloud (Anthropic managed) and Amazon Bedrock (Mantle) to switch to an older Opus or Sonnet when your account lacks the new one
- Changed `enforceAvailableModels` to keep the previous default model when the list allows it but not the new one, instead of taking the first entry
- Changed skills and commands with `model: opus`, `sonnet` or `haiku` on Amazon Bedrock, Google Cloud's Agent Platform and Microsoft Foundry to use the session's version of that family
- Changed the 5.6 models on Google Cloud's Agent Platform to use the region set for 5.5 (5.5 stays if it lacks them), unless `VERTEX_REGION_CLAUDE_5_6_OPUS` or `VERTEX_REGION_CLAUDE_5_6_SONNET` is set
- Changed `/fast` in the terminal on Google Cloud's Agent Platform to switch to Opus 5.6 where it can run fast
- Changed `"fastMode": true` in `--settings`, which Opus 5.5 ignored on Google Cloud's Agent Platform, to run Opus 5.6 fast there at double the price (`global`, `us` and `eu` regions; no notice in `-p`)
- Changed (breaking) `sonnet`: Sonnet 5.6 gives an error if `CLAUDE_CODE_EXTRA_BODY` sets thinking to `disabled` or `between_tools`; drop that setting, or pin Sonnet 5.5, which accepts `between_tools`
- Changed MCP sign-ins that Claude starts to finish from your browser again, without the second question in Claude Code that 2.1.353 added
- Changed `mcp_tool` hooks to retry, so they may run twice, instead of blocking when their server restarts or its connection keeps dropping; set `"onFailure": "block"` to block if the retry fails
- Changed managed `PostToolUse` hooks: a failed tool call now stays an error when they rewrite its output, so they can't turn it into a success
- Changed Bedrock requests with betas off or after a failed stream to wait up to 15 minutes and retry less, unless `CLAUDE_CODE_RETRY_WATCHDOG` is set; `CLAUDE_STREAM_IDLE_TIMEOUT_MS=300000` undoes it
- Changed plugins installed from npm to need npm 7 or later; a wrapper around `npm` has to pass on `NODE_OPTIONS` and stay in the same folder
- Changed `forceLoginOrgUUID`: with `forceRemoteSettingsRefresh`, some sessions with a login from another organization no longer start; run `claude auth logout`, then `claude auth login`
- Changed `/rewind` to keep the current permission mode when you pick a prompt from before a resume or `/branch`; a plan mode prompt still turns plan mode on (anthropics/claude-code#104342)
- Changed @-mentions to leave out some symlinks that lead outside the project; to attach one, add a `Read` allow rule for the file that it leads to
- Changed status summaries and `--bg` names to send an `inference_geo` set in `CLAUDE_CODE_EXTRA_BODY`, using the session's model if the small model (`ANTHROPIC_DEFAULT_HAIKU_MODEL`) is Haiku 4.5
- Changed detailed beta tracing so that `OTEL_LOG_ASSISTANT_RESPONSES=0` also leaves `response.model_output` off request spans; unset it or set it to `1` to keep the attribute
- Changed most animations to hold still on Linux when GNOME is set to reduce motion. To bring them back, turn off "Reduce motion" in `/config`
- Changed cloud and Remote Control sessions to skip a connector with a reserved name, such as `workspace`, when the connector list updates, as they do at startup. Rename the connector to use it
- Windows: Changed project agents, commands and `.mcp.json` files that link to a network share to load once the folder is trusted
- Removed the "Sandbox blocked" line above the input: blocked sites show under the command that was blocked, and the notice that a background command ended gives their number
- Self-hosted runner: Fixed `git status`, `git diff` and other git reads failing without workspace trust on a split index, unless `index.sparse` is in use too (regression in 2.1.353)
- Self-hosted runner: Fixed start-up reporting `found <none>`, as if git were missing, when `git --version` fails or hangs, for example on a malformed git config file
- Self-hosted runner: Changed the error for a refused repository setting to name the file and the entry. Update alerts that match the old text: look for `[runner:session] repo-committed`
- Self-hosted runner: Changed the default Opus and Sonnet; without access or quota, sessions can fail, hang or switch model. Set both `ANTHROPIC_DEFAULT_OPUS_MODEL` and `ANTHROPIC_DEFAULT_SONNET_MODEL`
- Self-hosted runner: Those two variables don't cover a session sent `claude-opus-5-6` by name. If your gateway lacks it, add it, or set `"fallbackModel": ["claude-opus-5-5"]` in the runner's settings
- [VSCode] Added optional system notifications to the new look for when Claude needs you while you're in another window (turn on `claudeCode.systemNotifications`)
- [VSCode] Added a dismissible warning when `DISABLE_PROMPT_CACHING` or a per-model variable such as `DISABLE_PROMPT_CACHING_OPUS` turns prompt caching off
- [VSCode] Fixed number keys not answering permission prompts from the message box: type the number, then press Enter to confirm (anthropics/claude-code#117825, anthropics/claude-code#118211)
- [VSCode] Fixed a case where saving a terminal diff to accept it lost Claude's edit or unsaved text you had typed in the file
- [VSCode] Fixed an unsent prompt in the side bar sometimes being lost when VS Code crashes or is closed and reopened
- [VSCode] Fixed Claude finishing a rewound prompt, or redoing a rewound edit when a background task ended, in the original session that you had rewound from
- [VSCode] Fixed Rewind leaving out prompts from before a compaction after a window reload (see "Show older messages" in its list), and rewind or fork just after `/compact` losing skills and `/goal`
- [VSCode] Fixed plan mode being lost on a rewind or fork at a session's first prompt, or turning into auto mode when a new session with an unsent message is reloaded or moved to another window
- [VSCode] Fixed the chat jumping to the end when you answer a permission prompt or question after scrolling up, and the new look scrolling away from what you read when a command finished
- [VSCode] Fixed the panel giving no sign that a failed request is waiting to be retried when the new look is off
- [VSCode] Improved the sandbox question under a blocked command: text typed while it has focus goes to the message box, and isn't lost when the question closes
- [VSCode] Changed Session history in an editor tab to open the picked session in a new tab while Claude is working, so closing that tab no longer stops the work
- [VSCode] Changed chat text in the new look to use your theme's text color instead of a stronger one, with bold one step stronger (anthropics/claude-code#118341)
- [Remote Control] Fixed some sessions ending for good if you opened them while your computer had been asleep for several hours; they can now continue once it wakes up
- [Code Review] Added optional monthly spend limits per repository in Code Review admin settings: set a default for each repository, or a limit for just one, so a busy one doesn't use up your budget

#### 2.1.353

- Skills from MCP servers are now generally available
- Added `earlier_results` to `claude -p --output-format json`: the answers of earlier turns, when background work starts another turn
- Added `ctrl+x d` to deny a blocked site or command and go on to the next prompt
- Added image thumbnails to the fullscreen transcript in Ghostty and kitty, except on third-party providers; click to enlarge, or set `CLAUDE_CODE_IMAGE_THUMBNAILS=0` to turn them off
- Added tooltips that show a link's address on hover in fullscreen, except on third-party providers
- Added a hand pointer over buttons and links in fullscreen in Ghostty, kitty and foot, except on third-party providers
- Added retirement warnings for Claude Opus 4.1, which retires on Bedrock on January 8, 2027 and was retired on Vertex on September 14, 2026; use `/model` to switch
- Added a Claude in Chrome section to `claude doctor` that shows when your organization's policy disables it and names the policy key
- Added `claude doctor` warnings on macOS and Linux for Windows-style sandbox paths in your own settings, and for a managed `sandbox.enabled: false` that turns off your own sandbox setting
- Mods: Added an `{ asApp: true }` option to `$.mcp.call`, to call MCP tools marked app-only (`_meta.ui.visibility: ["app"]`), which stay hidden from the model
- Fixed an invalid managed `sandbox` value, such as `false`, turning the sandbox on and blocking all sites on macOS (regression in 2.1.352)
- Fixed a plugin's settings, secrets and data being deleted before managed `pluginRedirects` could move the plugin, when its old marketplace stopped listing it and `forceRemoveDeletedPlugins` was on
- Fixed subagents starting in an empty folder after the folder Claude Code was started in is renamed or removed (regression in 2.1.348)
- Fixed `--teleport` refusing to switch to a cloud session's branch after a push from elsewhere, such as GitHub's Update branch: it now takes the session's own last commit (regression in 2.1.348)
- Fixed `find` commands in the Bash tool that use both `-prune` and `-delete` deleting files in the pruned folder (macOS and Linux); such commands are now refused
- Fixed `/rewind` overwriting or deleting files that only the previous conversation edited, after `/resume` into a conversation with no checkpoints
- Fixed `/rewind` restoring the wrong text on macOS and Windows after resuming a compacted session without a restart, and, in resumed sessions, skipping files changed by a prompt you had taken back
- Fixed Claude overwriting your saved edits to a small file after you @-mentioned other lines of it, and to a Jupyter notebook that you saved while Claude was reading it
- Fixed `claude purge` deleting memory and other files shared with a similarly named project (it now leaves and lists them), and skipping some subfolders' sessions
- Fixed sandboxed commands losing the end of an HTTPS download when the server closes the connection first, as it does for Python's `urllib` (anthropics/claude-code#99650)
- Fixed a queued message, a background task's report or an active `/goal` restarting work you had stopped, on Bedrock, Vertex and Foundry, or with telemetry off
- Fixed background commands being stopped when the terminal is closed while a session is still moving to the background
- Fixed Claude missing finished background commands and agent results when you stop background agents with Ctrl+X Ctrl+K
- Fixed `claude -p` and the SDK returning an empty result when a reply switched to a fallback model partway through
- Fixed `structured_output` missing from `claude -p --output-format json --json-schema` when background work or another session's message started a later turn
- Fixed every later message in a conversation failing with an API error after Claude made a tool call with very deeply nested input
- Fixed every turn failing with a 400 error when the system prompt was only whitespace
- Fixed Claude writing made-up tool calls and test results when all tools are turned off with `--tools ""`
- Fixed Claude being told you refused every queued tool call when you said No to one, and, in the desktop app and VS Code, that you refused a running call when you denied another
- Fixed tool calls that Claude put after a short `sleep` or Playwright's `browser_wait_for` running before the wait ended, which could show Claude a stale page or file
- Fixed auto mode denying some actions because its safety check failed when it ran on Opus 5
- Fixed Claude not using an MCP web search or fetch tool in auto mode when settings deny the built-in `WebSearch` or `WebFetch`
- Fixed file reads and searches that Claude had lined up but not started still asking for approval after you switch to auto mode
- Fixed auto mode refusing a tool call once, so that Claude had to send it again, after a hook changed that call or an earlier one in the same reply
- Fixed permission prompts not showing why auto mode asked about a file, Chrome or a workflow
- Fixed `SubagentStop` hooks being unable to block a subagent that reports through `SubagentHandback` (up to `CLAUDE_CODE_STOP_HOOK_BLOCK_CAP` times); `last_assistant_message` now holds that report
- Fixed `FileChanged` hooks no longer firing for their `matcher` files after a Bash command ended in a folder outside the project
- Fixed attached images and files being dropped ahead of newer tool screenshots in long sessions on Bedrock, Vertex, Foundry and gateways, and Claude saying you never attached a dropped image or PDF
- Fixed idle compaction repeating after every pause, while freeing almost nothing, in sessions with many tools or large instruction files
- Fixed Claude Desktop's Code tab and cloud sessions saying nothing when automatic compaction keeps failing
- Fixed MCP tool calls failing with "transport dropped mid-call" or "connection closed" when only an HTTP server's notification stream had dropped, or while waiting for you to answer its question
- Fixed Claude Code not reconnecting to HTTP MCP servers that answer with errors such as "Invalid session ID" after a restart
- Fixed a case where an MCP tool call could run twice after an HTTP server rejected another request's credentials
- Fixed the debug log missing stderr from connected local (stdio) MCP servers
- Fixed MCP tool list changes being missed while a tool call started just after the server connected was running, and new tools disappearing when an older tool list arrived late
- Fixed Stop not ending an MCP tool call waiting for its server to restart, or, in cloud, SDK and Remote Control sessions, a Bash command still running after a message interrupted the turn
- Fixed marketplace and plugin installs and updates failing when git is set up for Git LFS but `git-lfs` is missing; installs now say when files came as LFS pointers
- Fixed holding Enter after `/plugin`, `/plugin enable`, `/plugin disable` or Uninstall accidentally installing plugins or turning the wrong one on or off
- Fixed `claude plugin install --config` saying only "already installed" after it saved new option values (anthropics/claude-code#102304)
- Fixed `claude plugin validate --strict` passing a `commands`, `outputStyles` or `workflows` file in `plugin.json` that never loads because of its extension (anthropics/claude-code#114158)
- Fixed sometimes being signed out after pressing Ctrl+C at startup, or holding it to quit on macOS, while Claude Code was renewing your login
- Fixed the saved login not being picked up at startup on macOS when `CLAUDE_CONFIG_DIR` is set in your own settings
- Fixed Claude Code staying on the Team plan until the next `/login` after an organization moved to Enterprise
- Fixed organization policy and managed settings not loading behind proxies that reset connections sent with `Proxy-Connection: close` or without ALPN
- Fixed Bash commands never running where a login file such as `~/.bash_profile` starts another shell with `exec`, and `module load` and `spack load` failing with "command not found" errors
- Fixed every Bash command in the desktop app's Code tab waiting again for slow login files such as `~/.zprofile`
- Fixed Grep and Glob answering "No files found" when the session's folder, or a network or WSL folder given as `path`, doesn't exist
- Fixed web searches failing when Claude wrote an allowed or blocked site as a URL or with a leading wildcard, such as `*.example.com`
- Fixed WebFetch not saying that it had switched an `http://` address to HTTPS when the site refused the connection (anthropics/claude-code#100990)
- Fixed `@` finding no files after running `/clear` while a large repository was being indexed, or when a folder in the project's `.claude` gives an I/O error
- Fixed background sessions being unable to edit files in a git repository with no commits; they now edit the folder directly until the first commit
- Fixed `ultrathink` being ignored when the prompt starts with a file path
- Fixed `claude install` reporting success when interrupted with Ctrl+C (it now exits with code 130), and `claude doctor` reporting search as OK when the bundled ripgrep fails
- Fixed Claude missing cloud scheduled tasks past the first 20 when listing them
- Fixed `/run-skill-generator` missing an app's existing run skill when started from the root of a monorepo (anthropics/claude-code#81842)
- Fixed the "bash output unavailable" notice blaming another Claude Code process for every failed read (anthropics/claude-code#89161)
- Fixed a subagent with `memory` and `isolation: worktree` leaving an empty memory folder in the parent session's directory (anthropics/claude-code#103308)
- Fixed the sandbox's network prompt going missing after a queued command or message, or a teammate's report, including when several sites were blocked
- Fixed a fullscreen crash when clicking the blocked command, resizing the window or opening a background session while a sandbox prompt was showing
- Fixed `claude agents` cutting long questions to one line, and a background session's second question disappearing after the first was answered
- Fixed instructions meant for Claude showing in the output of commands whose network access the sandbox blocked, and, in the Claude apps, in place of a nested subagent's report
- Fixed washed-out colors in WSL sessions started from Windows Terminal (anthropics/claude-code#96982)
- Fixed links such as `http://localhost:3000` breaking when Chinese, Japanese or Korean text follows the port, and non-English text that Claude copied with `pbcopy` in Claude Desktop pasting garbled
- Fixed vim mode treating a Latin word and the Japanese, Chinese or Korean text next to it as one word (anthropics/claude-code#103206)
- Fixed `/diff` counting an extra blank line for each file Claude created (anthropics/claude-code#93710), and cutting long repository names in its tabs so that they looked the same
- Fixed fullscreen mode scrolling on mouse moves in urxvt after the wheel was turned (anthropics/claude-code#110876), and a blank row under full-width tool summaries (anthropics/claude-code#105395)
- Fixed `/stats` bullets not matching the chart's colors (anthropics/claude-code#85473), and inline code in replies ignoring a custom theme's `permission` color (anthropics/claude-code#73837)
- Fixed VoiceOver skipping some short replies in screen reader mode in macOS Terminal
- Fixed VoiceOver reading only part of the first `/` or `@` suggestion you arrow to in screen reader mode in macOS Terminal
- Fixed VoiceOver not saying the new permission mode in screen reader mode in macOS Terminal, after Shift+Tab or approving a plan or all edits
- Fixed NVDA skipping parts of yes/no questions in screen reader mode on Windows
- Agent teams: Fixed `TaskUpdate` not warning when an agent claims a task that is still blocked (anthropics/claude-code#101029)
- Mods: Fixed a theme set with `$.config.set` not applying until restart, and not showing in the next `$.config.list()` (anthropics/claude-code#102379)
- Mods: Fixed `$.mcp.call` losing `structuredContent`, `_meta` and long results when no hook may redact them (anthropics/claude-code#115958)
- Remote Control: Fixed `/usage`, `/goal`, `/rename` and other commands sent to a terminal session while Claude is working showing their answer only after the turn ended
- Remote Control: Fixed replies appearing only once finished, not as Claude writes them, when telemetry is off (`DISABLE_TELEMETRY` or `DO_NOT_TRACK`)
- Remote Control: Fixed a prompt for a blocked site or command not reaching your other devices when Remote Control connected after it appeared, or staying there after you quit and resumed the session
- Windows: Fixed most cases of scripts failing to move files right after you stopped a command in a slow Git repository (regression in 2.1.348)
- Improved the Bash permission prompt: for an `rm -r` on its own with a relative path, such as `rm -rf build`, it shows the folder the command runs in
- Improved the prompt after auto mode blocks a command: it shows Claude's description of the command, and comes up only when auto mode gives a reason for the block
- Improved workflows: in cloud and Remote Control sessions they can continue by themselves after a restart, and a resumed one no longer reruns agents that had finished out of order
- Improved auto-compact on Bedrock, Vertex and Foundry, and with telemetry off: it no longer starts too late with code or non-English text, and Claude reads messages sent during it right after
- Improved `claude --resume` in sessions that you used in the desktop app: the app's notes to Claude are now one line, not shown as your own message
- Improved CPU usage during a turn, most of all with many permission rules
- Improved the `/claude-api` skill: guides for Managed Agents in C# and for batches and files in Ruby and Rust, and code that fits the current Anthropic SDKs and uses their built-in helpers
- Changed `x-api-key` on requests with `ANTHROPIC_AUTH_TOKEN` and a custom `ANTHROPIC_BASE_URL`: only `ANTHROPIC_API_KEY`, `apiKeyHelper` or a custom header sets it; set one if your proxy answers 401
- Changed auto mode to show Claude the block rules from your settings (`permissions.deny`, `autoMode.soft_deny`, `autoMode.hard_deny`), on every provider, so it runs into them less often
- Changed MCP sign-ins from a link that Claude gives you: after you finish in your browser, Claude Code asks you to confirm, with No selected; sessions that can't ask are sent to `/mcp`
- Changed the folder trust dialog at launch to show only the folder or repository being trusted, one warning and a docs link, in place of lists of its rules, hooks and settings files
- Changed the prompt about a site that the sandbox blocked to two short lines under the blocked call; a green line confirms a site that you allowed
- Changed a sandbox site's "always allow" to end as soon as you delete its rule in `/permissions`, with no restart, in foreground sessions
- Changed `/background` to ask first when a running sandboxed command would lose its network access
- Changed web fetches to show as a single tool call, without a subagent row under the prompt or a separate "Message from @web-fetch" line
- Changed most animations to hold still when your Mac's Reduce Motion setting is on. To bring them back, turn off "Reduce motion" in `/config`
- Changed dialogs such as `/model` to dim the transcript in fullscreen, except on third-party providers; set `CLAUDE_CODE_DIM_BEHIND_DIALOGS=0` to turn this off
- Changed invisible characters to show as `U+` codes, which copied text includes, except on third-party providers; set `CLAUDE_CODE_SHOW_HIDDEN_CHARACTERS=0` to turn this off
- Changed desktop notifications on most claude.ai accounts to show the session's name and the start of Claude's reply; to hide them, turn off "Show previews in local notifications" in `/config`
- Changed `disableAllHooks`, `disableSkillShellExecution` and `"skipWebFetchPreflight": false` in user settings to win over a project's `.claude/settings.json`, but not over `settings.local.json`
- Changed `mcp_tool` hooks to block the action they guard in some cases when their server's connection or session is lost; set `"onFailure": "continue"` on the hook to let the action go ahead
- Changed Claude Code to ask for approval when a gateway's managed settings turn on `sandbox.autoAllowBashIfSandboxed`
- Changed `claude plugin disable --all` to leave built-in plugins that are on by default alone; if an earlier run turned one off, run `claude plugin enable cc-plugin-<name>@builtin`
- Changed native installs, from January 6, 2027, to stay on their version when a release channel moves back to a release before 2.1.353; `claude install <version>` still installs it
- Removed the long notice shown in the terminal the first time you switch to auto mode
- Self-hosted runner: Added support for Claude Tag configurations on self-hosted environments through `claude self-hosted-agent-proxy` (public beta, Linux)
- Self-hosted runner: Added `--hide-token-from-sandbox` (not on Windows), which gives commands in the Bash sandbox a stand-in for the session token
- Self-hosted runner: Fixed auto mode sessions moving to an older model behind a gateway that answers their safety check with a 403 (regression in 2.1.352)
- Self-hosted runner: Changed (breaking) git reads without workspace trust to fail on a split index, which `git update-index --no-split-index` undoes, and to refuse to search submodules
- [VSCode] Added `/plugin install <plugin>@<marketplace>` and `/plugin install <plugin> --marketplace <source>`, which open that plugin's install step
- [VSCode] Fixed an open window starting your MCP servers and running SessionStart hooks as often as once a minute after your login expired
- [VSCode] Fixed Claude on models before Opus 4.8 sometimes repeating an edit because of an editor error that the edit had already fixed (regression in 2.1.337)
- [VSCode] Fixed a rejected change in a proposed edit being written to the file when the rest was accepted right after, while the editor was busy
- [VSCode] Fixed a proposed diff appearing to undo the edit you had just accepted over a slow remote connection, and the permission prompt staying open after you accepted each change with its checkmark
- [VSCode] Fixed Claude trying again to delete a file that you had taken out of an `rm` command in the permission prompt
- [VSCode] Fixed Claude not knowing that a file it reads has unsaved changes when they could not be saved or Autosave is off
- [VSCode] Fixed Manual sessions reopening in another mode during planning or when they hold only slash commands, and quick Shift+Tab presses changing the mode that new sessions start in
- [VSCode] Fixed selected lines you had removed from the message box coming back after a reload, and a prompt Claude had already received coming back when a hook blocked another one
- [VSCode] Fixed dictation asking you to sign in after you signed in from another tab or a terminal, and the sign-in screen staying up after you sign in to the same account again from a terminal
- [VSCode] Fixed the new look ignoring `foreground` and `textPreformat.foreground` from your `workbench.colorCustomizations` (anthropics/claude-code#118110)
- [VSCode] Changed the sandbox's question about a blocked site to show under the command that was blocked, with short answers, in place of a card above the message box
- [VSCode] Changed Claude's tools for listing your open tabs and reading recent terminal commands to also work with telemetry off, and the first one also on Bedrock, Vertex and Foundry
- [VSCode] Changed the "Anthropic Console" sign-in to no longer create an API key on most setups. To create one, choose "Anthropic Console (API key)"
- [Claude Code on the web] Added `with-network-secrets` for cloud environment setup scripts: put it before a command to use the environment's network secrets, such as for your company's own registry
- [Claude Code on the web] Fixed an automatic check often telling Claude to commit and push while it waited for a subagent that was still working
- [Claude Code on the web] Improved scheduled task notifications: you can now also be told when a run starts but then fails (usage limits aside), usually once until a run works again
- [Claude Code on the web] Deprecated connections from cloud sessions to servers that support only DSA or the original Diffie-Hellman: they end on or after January 4, 2027; update such servers by then
- [Code Review] Added a "Pull request" choice to the cost CSV in Code Review admin settings: one row for each pull request reviewed in the dates you choose, with its review count and cost
- [Code Review] Changed Code Review to stop looking for errors your compiler or type checker would catch, so its comments focus on bugs that show up when the code runs

#### 2.1.352

- Added `/code-review --stack` to review a branch and those it is stacked on in one run, with findings grouped by branch. With `--comment`, each finding goes to its own branch's pull request
- Added support in settings files for deny and ask rules on one parameter of an MCP tool, such as `mcp__github__create_pull_request(repo:acme*)`
- Added `pluginRedirects` managed setting: organizations can move users from a plugin to a vetted copy in a marketplace they manage, keeping its enabled state and non-secret options
- Added tabs to `/diff` for your session's repositories, such as one added with `/add-dir`, and `/diff` support for sessions started in a folder that holds several repositories
- Added `sandbox.network.allowLocalPorts` to let sandboxed commands on macOS connect to specific localhost ports
- Added fast mode (`/fast`) on Claude Models on Google Cloud (Anthropic managed), except in Claude Desktop, for Opus 5.5 and the newest Fable; it falls back to standard speed if refused
- Added `OTEL_LOG_TOOL_NAMES` to log MCP, skill and plugin names, without tool inputs, in OpenTelemetry's tool, `skill_activated` and `plugin_loaded` events
- Added Rust to the `/claude-api` skill: in Rust projects, Claude now uses the Anthropic SDK for Rust instead of suggesting cURL
- Added a warning at startup when `CLAUDE_CONFIG_DIR` starts with `~`: it isn't expanded, so each project gets its own config folder
- Added warnings to `/doctor` and `claude doctor` when macOS's file-watching service uses too much memory or your shell is slow to start even without its startup files
- Fixed Claude in Chrome replacing a page you were filling in more often than before when you asked for another website after `/compact` (regression in 2.1.349)
- Fixed git commands asking every time below a home folder that is a git repository: the prompt now names a command that lets you trust that repository and end the questions (regression in 2.1.349)
- Fixed `builtin: not found` lines in Bash output when `CLAUDE_CODE_SHELL` is a wrapper script that starts a plain `sh` (regression in 2.1.348)
- Fixed Bash commands that set a shell variable, such as `X=1; ls`, briefly asking for permission (or being refused with `-p`) early in a session (regression in 2.1.333)
- Fixed npm updates replacing a working Claude Code with one that doesn't start when the download was cut off
- Fixed headless, SDK and cloud sessions losing their earlier conversation on resume, for example after an empty message or a background job's report
- Fixed a message being lost when you sent it after `/clear` while Claude was working
- Fixed Claude being told that a command or edit was rejected when you pressed Esc after it had started, which could make it do the work twice
- Fixed workflow agents starting over from the beginning after a usage limit reset, or when you resumed the workflow; they can now continue from where they stopped
- Fixed `claude -p` results holding only the last part of Claude's answer, or nothing when the reply ends in thinking (anthropics/claude-code#117290, anthropics/claude-code#117229)
- Fixed removing a worktree deleting the files of a disk or folder mounted inside it (Linux and WSL)
- Fixed `claude purge` deleting the sessions of another project with a similar path, such as `my_app` when purging `my-app`; any memory that the two share is still deleted
- Fixed moving a session to the background, with `←`, `/background` or the exit dialog, losing a conversation that was never saved to disk; the session now stays open and says why
- Fixed a background copy made with `claude --bg --resume <id>` losing its conversation when restarted before its first turn
- Fixed one very long message making every later message fail with "Prompt is too long" on Bedrock, Vertex, Foundry and gateways, and with telemetry off
- Fixed very long sessions' transcripts growing by gigabytes, and resuming slowly, because every compaction saved another list of all tool calls
- Fixed Claude Desktop sessions overwriting the signed-in account in `~/.claude.json`, which could switch a terminal or VS Code session on the same machine to another account or organization
- Fixed being signed out when another program starts Claude Code and stops it right after its first answer, while your login is being renewed
- Fixed skills synced from claude.ai failing with "Unknown skill" after another session renewed the login, and synced plugins disappearing on a computer signed in to two accounts or organizations
- Fixed claude.ai connectors still showing as needing authentication in new sessions after you signed in to them again on claude.ai
- Fixed an expired claude.ai login showing "This session belongs to another account" when a Console key or `ant auth login` profile is also saved
- Fixed an ended subscription being reported as "Your organization has disabled Claude subscription access", or by `/model` as a raw "OAuth authentication is currently not allowed" error
- Fixed some subscription logins showing as "Claude API", and messages blaming your organization for a spend limit or a usage credits setting that is your own
- Fixed Claude apps gateway sessions defaulting to Opus 4.7 and Sonnet 4.6 instead of the newest Opus and Sonnet that the gateway offers
- Fixed the Default, `opus` and `sonnet` models failing every turn when an `ANTHROPIC_BASE_URL` gateway refuses the newest model; turns now move to the previous one
- Fixed `claude --agent` failing on the Claude API, Bedrock, Vertex and Foundry when the agent's `model: opus` (or another family) isn't available; it now steps down to an older model
- Fixed tool calls failing with a missing parameter behind gateways that send a call's whole input at once instead of in pieces (anthropics/claude-code#117301)
- Fixed `CLAUDE_CODE_EXTRA_BODY` failing all prompts when it turns thinking off on a model that allows it, and WebFetch and prompt hooks on one that refuses its `thinking` (anthropics/claude-code#99832)
- Fixed background subagents in the desktop app, VS Code, `claude -p` and the SDK not resuming, after their command or Monitor finished, until the main conversation's first turn ended
- Fixed a subagent refusing to continue after Claude stopped it, because it was told you had rejected its command
- Fixed programs started by a stopped subagent staying alive, and a subagent's result getting lost after another agent messaged it, on Bedrock, Vertex and Foundry, or with telemetry off
- Fixed a stopped teammate still running its queued tool calls
- Fixed sessions still showing as needing input after you answered Claude's question while a background agent was running
- Fixed cloud sessions starting a turn by themselves right after you press Stop because a notification was waiting; it is now read after your next turn
- Fixed Remote Control messages going unanswered while the `/remote-control` dialog was open, and file links in Claude's replies not opening over Remote Control after Claude changed into a subfolder
- Fixed wake-ups that Claude schedules for itself often running as a `/loop` that nobody started
- Fixed `/goal` running past a turn limit such as "or stop after 20 turns", or stopping short of it
- Fixed plan mode asking you to approve a blank plan when Claude hadn't saved the plan to its file, and losing a picture pasted into the approval prompt when you approved the plan
- Fixed a plan approved with "clear context" starting without Claude being told its working directory, model, tools, agents and skills
- Fixed the first turn after `/goal`, a `!` command or an MCP prompt starting without plan mode's instructions
- Fixed `/compact` and auto-compaction erasing the messages on screen in the classic renderer; they now stay in scrollback, except in screen reader mode
- Fixed the spinner and elapsed time freezing in fullscreen on macOS and Linux after a file edit or after scrolling away and back
- Fixed the `/` menu closing when typing a command or skill name with accented, Japanese, Chinese, Korean or Cyrillic letters
- Fixed letters going missing after some emoji, and background sessions redrawing the whole pane at every small change, in tmux 3.7
- Fixed an unknown-command error repeating in a loop after `source ~/.zshrc` or `source ~/.bashrc` when mise is set up
- Fixed Grep on macOS repeating a finished search, and sometimes losing its matches, when a file in the folder is stored only online
- Fixed built-in tool calls being refused when a `PreToolUse` hook in managed settings returned `updatedInput` with a field the tool doesn't have
- Fixed plugins enabled by server-managed settings loading without their MCP servers, skills or agents in VS Code and the desktop app when those settings weren't cached
- Fixed server-managed `autoCompactWindow` being ignored in sessions that start without cached managed settings; running sessions now also follow changes to a managed window
- Fixed `/reload-plugins` not restarting a plugin's local MCP server that had failed to start, and mouse clicks not moving the cursor in a plugin's input field (anthropics/claude-code#116701)
- Fixed `/sandbox exclude` being refused when `--settings` turns the sandbox on (anthropics/claude-code#98592), and `claude doctor` printing nothing when a macOS sandbox blocks the Keychain
- Fixed Claude repeating a connector's action, such as sending an email, when a new message from you cut it off
- Fixed Claude still saving memories in a conversation resumed with auto-memory turned off by `CLAUDE_CODE_DISABLE_AUTO_MEMORY` or `--safe-mode`
- Fixed Claude not seeing why a command was flagged after you answer No to a dangerous `rm`, or to auto mode's prompt after repeated blocks, on Opus 5.5 and later models
- Fixed `claude -p --input-format stream-json` failing with "This model does not support assistant message prefill" when a user message with empty `content` followed a reply
- Fixed `claude setup-token` printing its token with a line break in narrow terminals, which made a copied token fail to sign in
- Windows: Fixed conversation history losing messages when antivirus, backup or sync software briefly locked the transcript file
- Windows: Fixed programs such as `tail`, `grep` and dev servers running on after a Monitor or `npm run` was stopped
- Windows: Fixed Glob and Grep finding nothing for a pattern such as `src/*.ts` when searching a folder below the working directory
- Windows: Fixed rows shifting one column further left on each line after opening a background session, until the window was resized
- Improved reliability on recent macOS versions, where pasting text into the terminal could make the system end a session
- Improved `/model` behind a Claude apps gateway: it now shows the Opus, Sonnet and Haiku versions that the gateway offers
- Improved `/mcp` to list a project's `.mcp.json` servers that are pending approval or were rejected, with what to do about each
- Improved auto mode on Bedrock, Vertex, Foundry and gateways: the safety check of a subagent's actions now reads your recent messages
- Improved Node's `fetch` and `https` in the macOS and Linux sandbox: when they can't reach an allowed host, Claude is told to retry with `NODE_USE_ENV_PROXY=1`, which sandbox auto-allow now accepts
- Windows: Improved Grep and Glob speed by reusing one search process, including on Bedrock, Vertex and Foundry; to opt out, set `USE_BUILTIN_RIPGREP=0` with `rg` on `PATH`
- Updated Claude apps gateway defaults: to stay on an older Opus or Sonnet, set `ANTHROPIC_DEFAULT_OPUS_MODEL` or `ANTHROPIC_DEFAULT_SONNET_MODEL`
- Changed `/code-review` in `claude -p` and VS Code, on Opus 5.5 and Fable below max effort, to look for missed bugs and hide minor findings; `--include-nits` or `--include-pre-existing` shows them
- Changed auto mode to block a recursive delete that its safety check flags even if an ask rule covers it, where you can allow a blocked command; the rule's prompt opens once you allow a retry
- Changed fullscreen scroll acceleration to be off by default in Terminal.app, Ghostty and Rex; set `wheelScrollAccelerationEnabled` to `true` to turn it back on
- Changed commands over a minute old to move to the background when a subagent has a message, on Bedrock, Vertex and Foundry, or with telemetry off (not in `claude -p` or on self-hosted runners)
- Changed `PostToolUse` hooks to see an empty success, with no output, for a command moved this way; `CLAUDE_CODE_DISABLE_BACKGROUND_TASKS=1` avoids this but turns off all background tasks
- Changed Pro, Max and Ultra sessions with custom certificate or TLS settings: some model requests now use paths under `/v1/messages/`. Proxy rules should match the `/v1/messages` prefix
- Changed soon (January 5, 2027 or later): all paid subscriptions behind a proxy or custom CA will send some requests to paths under `/v1/messages/`. Proxy rules should match the `/v1/messages` prefix
- Changed subscriptions to events from MCP servers to no longer end after 30 minutes in Remote Control, VS Code and Claude Desktop sessions
- Changed the folder trust question in `claude remote-control` and `claude ultrareview` to a menu that starts on No
- Changed `claude plugin list --json` to show `${user_config.*}` placeholders for a plugin's `.mcpb` or `.dxt` server, as it does for other plugin servers
- Changed the Artifact tool to publish pages and files of up to 32 MiB, up from 23 MiB
- Changed auto-compact in Claude Desktop's Claude tab on third-party providers to a 500K window on Sonnet 5.5 and Haiku 5.5 (was 1M); admins can set `autoCompactWindow` to change it
- Removed the experimental `CLAUDE_CODE_ENABLE_XAA` sign-in for MCP servers (`claude mcp xaa`, `--xaa`, `oauth.xaa`, `xaaIdp`); these servers now use normal OAuth sign-in in `/mcp`
- Self-hosted runner: Added log warnings for a broken `managed-mcp.json`, invalid managed settings, `mcpServers` in `settings.json` (ignored there), and a host's MCP server that fails or needs a sign-in
- Self-hosted runner: Changed (breaking) log text, so update your alerts. `may be severed` and `NOT reaching the child` are gone; look for `WARNING` lines with `NOT delivered` or `never acked`
- Self-hosted runner: Changed (breaking) `EnterWorktree`, with workspace trust, to refuse a submodule or a repository the session didn't start with; use `cd`, or add `--add-dir <path>` in your wrapper
- [VSCode] Added a warning in the last 3 days before your sign-in expires, with a link to sign in again
- [VSCode] Fixed "string not found" after changing a proposed edit of text with direction marks, such as Hebrew or Arabic (regression in 2.1.349)
- [VSCode] Fixed a session leaving Manual mode when reloaded or reopened after another mode was picked in a different session
- [VSCode] Fixed code typed into a leftover tab of a proposed edit, such as one opened from Search, being lost when you saved it; that tab is now read-only
- [VSCode] Fixed a proposed edit being rejected and your own changes to it lost when you clicked Claude Code's terminal tab, then closed the diff tab and chose Save
- [VSCode] Fixed some prompts being lost when the window reloaded while Claude Code was starting, and the "stopped responding" notice hiding unsent text
- [VSCode] Fixed a chat that stopped at the usage limit starting a turn by itself after the window reloaded
- [VSCode] Fixed chats failing to start with "toUpperCase is not a function" when certain other extensions are installed (anthropics/claude-code#116393)
- [VSCode] Fixed a false "Diffs didn't load" warning, and a false plugin warning on tool calls, after a remote window was minimized
- [Claude Code on the web] Added a warning when the GitHub repository you pick for a cloud session is one your GitHub account may not be able to access or push to
- [Claude Code on the web] Added a "Skip for now" button to the GitHub step of cloud session setup for some Team and Enterprise members, who before couldn't continue without connecting GitHub
- [Claude Code on the web] Fixed editing a message, Rewind and side chats often failing in cloud sessions that had stopped while idle; they now usually start the session again
- [Claude Code on the web] Fixed some cloud sessions starting with repositories missing when the first clone was interrupted; the session now usually clones them again
- [Claude Code on the web] Fixed an MCP server's form, which asks for your input, disappearing when you reload a cloud session's page, or not showing if you open the session while it waits
- [Claude Code on the web] Fixed some cloud sessions looking idle in the sidebar while Claude waited for a build or test run it had started in the background
- [Claude Code on the web] Changed scheduled tasks whose model your organization turned off: a Sonnet task, for example, now usually runs on the newest allowed Sonnet instead of switching to Opus
- [Claude Tag] Added effort control in Slack: mention Claude with `!effort` and a level, such as `!effort xhigh`, to set how hard it works in that thread
- [Claude Tag] Added path patterns to allowed domains in access bundles, so admins can allow only some paths on a domain
- [Code Review] Fixed some new pull requests never getting a review when Claude didn't receive the notice that they opened; a label, reviewer or edit soon after can now start one

#### 2.1.351

- Bug fixes and reliability improvements

#### 2.1.350

- Bug fixes and reliability improvements

#### 2.1.349

- Added subscribing to events from MCP servers (opt-in beta on Pro, Max and Ultra). See https://code.claude.com/docs/en/mcp, and share feedback at https://github.com/anthropics/claude-code/issues
- Added Claude Platform, a built-in plugin that searches the Claude API docs as you build, on Pro, Max and Ultra in interactive terminal sessions; turn it off in `/plugin`
- Added a sign-in prompt when an MCP server or a claude.ai connector asks for authentication during a tool call
- Added `CLAUDE_CODE_WEB_SEARCH_MODEL` to choose the model that runs web searches and summarizes the results
- Fixed Bash commands over 10,000 characters being blocked or asked about because a quoted heredoc, such as a commit message, mentions a command in your `deny` or `ask` rules (regression in 2.1.347)
- Fixed messages failing on Amazon Bedrock and Google Cloud's Agent Platform when no Opus model was available and `deniedModels` blocked Sonnet (regression in 2.1.348)
- Fixed `$PWD` in double-quoted shell aliases expanding to `/` with the sandbox on (macOS and Linux). It's now an empty folder; for the current folder, use single quotes (regression in 2.1.348)
- Fixed auto mode and plan mode asking about ordinary shell commands when `permissions.blockReadsOutsideWorkingDirectories` is on. Auto mode's classifier now decides; `Read` still refuses outside files
- Fixed a resumed session sometimes running a command or edit again after Claude Code was killed or crashed in the middle of a reply: Claude is now told that it may have run already
- Fixed Claude Code turning written unicode escapes such as `\u00e9` into characters in files, edits and commands
- Fixed Claude replacing a long conversation with a summary on your return after you had turned idle compaction off (anthropics/claude-code#108089)
- Fixed Claude overwriting an edit that you had saved in a small file when you @-mentioned other lines of that file, in a resumed session or after a formatter hook ran
- Fixed sessions forked in VS Code or with the Agent SDK's `forkSession()` losing earlier messages after a very long message
- Fixed lines missing on screen outside fullscreen when a reply was retried after an API error, or arrived while `Ctrl+O` or a tall panel such as `/status` was open
- Fixed text typed while the rewind menu is open getting lost or moving the menu's selection: it now closes the menu and goes into the prompt
- Fixed several lines pasted into an answer to Claude's question showing as one line with `�` between them
- Fixed the IDE's open file or selected lines disappearing from the prompt when MCP servers reloaded in the background
- Fixed Claude sometimes applying a queued request to a file that you opened in the IDE after sending the request
- Fixed Claude sometimes ignoring a request typed right after a pasted email that ends in a quoted line, in the desktop app and VS Code (regression in 2.1.347)
- Fixed Ctrl+C at an idle prompt stopping background agents for good: Claude can now resume them when you ask, also after `claude --resume`
- Fixed subagents losing a very large starting prompt to auto-compaction, and a `/login` to another account resetting a 400K auto-compact window to 1M
- Fixed subagents being unable to stop the background agents they started
- Fixed subagents mixing up facts between web pages that they fetched at the same time
- Fixed cloud session restarts leaving background agents stopped if you had written to Claude since they started, and making nested agents and forked skills start over
- Fixed a skill with `context: fork` sometimes returning "Skill execution completed" or "Command completed" instead of its last text in `-p`, SDK, VS Code, desktop app and cloud sessions
- Fixed skills and agents not loading from trusted folders listed in `permissions.additionalDirectories` in `.claude/settings.local.json`
- Fixed `--fork-session` copies working on the original session's `/goal` while the original is still open; the goal now stays with the original, and you can set one in the copy
- Fixed an MCP server losing all its tools when one tool is malformed, on Bedrock, Vertex and Foundry, with API keys, and with servers on the newest MCP protocol
- Fixed MCP sign-in not asking for the scope that the server names, which could give a token that the server then refused
- Fixed a plugin's `.mcpb` or `.dxt` MCP server failing to start when its manifest leaves out `args`
- Fixed `claude plugin test` losing the end of a long report, which could hide the totals or show passing tests as failed (anthropics/claude-code#103055, anthropics/claude-code#109252)
- Fixed `claude plugin validate` not warning about marketplace entries whose `hooks` is a file path or array, which never load
- Fixed sandboxed Monitor tool commands always asking for permission when `sandbox.autoAllowBashIfSandboxed` is on. They now follow Bash's permission rules, and can still ask in a few cases
- Fixed `-p` and SDK sessions losing a tool call when a `PreToolUse` hook deferred several in one response; the first stays deferred, and Claude is told to retry the others
- Fixed `claude -p --resume` running a tool call that a hook had deferred but giving Claude an error instead of its result, when the same reply had made other tool calls
- Fixed `/web-setup` uploading an expiring GitHub CLI token that cloud sessions can't renew. It now opens the web page for connecting GitHub instead
- Fixed a scheduled task's cloud run being shown as failed after you cancelled it
- Fixed Team and Enterprise members with a payment past due, an ended plan or no Claude Code seat being told that their organization had disabled Claude Code
- Fixed `/code-review` saying nothing about a mistyped flag such as `--fixx`; it now names the flag and lists the valid ones
- Fixed background sessions and agent view suggesting a restart that doesn't apply an update; they now name the `claude respawn` command that does
- Fixed OpenTelemetry `api_request` events missing for stopped and retried replies, billed auto mode checks, background requests and startup checks; `request_status` marks a reply that ended early
- Fixed `cost_usd` on an OpenTelemetry `api_request` event including earlier tries; each try now has its own event, so add up every event for a total
- Fixed OpenTelemetry metrics leaving out background requests and replies cut off at a Claude apps gateway, and `llm_request` spans leaving out the tokens of retried, failed and stopped replies
- Fixed some Claude Desktop sessions sending telemetry without the `OTEL_RESOURCE_ATTRIBUTES` from managed settings
- macOS: Fixed a repeated permission dialog about `rm` on managed Macs that block programs in the home folder (regression in 2.1.347)
- macOS: Fixed a MacBook with its lid closed sending the same long request again at each short wake, which used up usage overnight and then failed the turn
- Linux: Fixed dev servers and other programs stopping with "No space left on device" because Claude Code had used up the system's file watches
- Linux: Fixed `pgrep -f X` loops never ending, and `kill $(pgrep -f X)` ending Claude Code, in `claude -p "Run X"`, on systems whose `pgrep` has `--ignore-ancestors`
- Remote Control: Fixed slash commands sent from the web or mobile app while Claude is working being read as plain text instead of running when the turn ends
- Improved auto mode, when connected to Anthropic directly, to also ask you about a command it blocked in a subagent, once the subagent has finished
- Improved cloud, `-p` and Agent SDK sessions: when a background command reaches its two-hour limit, Claude can now keep waiting for a long job, or resume it
- Improved background commands that are stopped because memory runs low: Claude can now restart one to keep waiting for something or to resume a job
- Windows: Improved how fast Claude Code starts after the computer restarts (x64)
- Changed the sandbox's network prompt: a command to a site you haven't allowed now fails at once; a card asks after the turn. `Ctrl+X O` allows it this session, `Ctrl+X Y` always, and Claude retries
- Changed the default limit on subagents running at once in a session from 20 to 64, or 32 with 4 GB of memory or less; set `CLAUDE_CODE_MAX_CONCURRENT_SUBAGENTS` to choose another
- Changed commands with a long `sleep` to run instead of being blocked, now on every provider; they move to the background at their timeout, or when you send a message
- Changed `PostToolUse` hooks to get little or no output from a command with `sleep` that moves to the background; `CLAUDE_CODE_DISABLE_BACKGROUND_TASKS=1` avoids this but turns off all background tasks
- Changed interactive sessions to stop loading uninstalled plugins from a project's `enabledPlugins` when its `extraKnownMarketplaces` are set up. Install them, or run `/reload-plugins`
- Changed startup to stop downloading a plugin from your own `enabledPlugins` when only the project declares its marketplace or the project sets custom environment variables; run `claude plugin install`
- Changed sandboxed sessions on macOS and Linux to run shell startup files in an empty folder: project-only aliases and functions don't load, nor variables in Claude Desktop (set `env` in settings)
- Changed sandboxed sessions to ask before a Bash command that sets a variable runs outside the sandbox, or refuse it in `claude -p`, if your shell reads a startup file like `.zshenv` for every command
- Changed sandbox paths that end in a space on macOS, Linux and WSL: `allowRead` and `allowWrite` open only that exact name, so remove stray spaces from them
- Changed prompt suggestions in cloud sessions, the desktop app and VS Code to appear less often after 8 turns in a row started by background tasks, saving usage until you're back
- Changed `/design-sync` to publish only to Design System artifacts, now that standalone Claude Design has closed
- Changed Claude's `git status`, `diff` and `log` to ask first, except in auto mode, where you trust only a folder inside the repository; trust its top folder, or use `--add-dir ~` if it's your home
- Windows: Changed auto mode to assume you have uncommitted work when `git` comes from Cygwin or MSYS2. To let it check, put Git for Windows first on `PATH`
- Removed `/design-login`, `/design consent` and `/design revoke`, now that standalone Claude Design has closed
- Self-hosted runner: Changed (breaking) sessions without workspace trust to ignore a repository's agent named like a built-in one, such as `Explore`, along with its tool and turn limits; rename it
- Self-hosted runner: Changed `--release-idle-session-min` to also release a session that waits at a nested subagent's permission prompt; save uncommitted changes in a `post-session` hook
- [VSCode] Added a `full` option to the `claudeCode.transcriptWidth` setting, which lets the chat fill the panel in the new look
- [VSCode] Added a one-time notice when `~/.claude/CLAUDE.md` no longer loads because `CLAUDE_CONFIG_DIR` is set
- [VSCode] Fixed text pasted after a click in the chat being lost behind a permission prompt, where pressing Enter then approved the request
- [VSCode] Fixed a side bar chat without Remote Control coming back blank, and its task stopping, when the window reloaded or extensions restarted over 10 minutes into a task that Claude was working on
- [VSCode] Fixed a session not being reopened, and losing its draft, after its tab or side bar was hidden while it loaded
- [VSCode] Fixed a subagent's work being lost when you answer No to its permission request
- [VSCode] Fixed the sign-in page coming back at every message after an Anthropic Console sign-in with several chats open in the side bar
- [VSCode] Fixed the sign-in screen sometimes opening no browser after your sign-in was revoked, when your company requires a specific organization
- [VSCode] Fixed claude.ai connectors missing from the session you sign in from
- [VSCode] Fixed the MCP servers dialog giving no reason when a server didn't load because of a mistake in its config, such as a missing `type` or invalid JSON in `.mcp.json`
- [VSCode] Fixed the first skill or command added to a project or home folder missing from the slash menu of new side bar sessions
- [VSCode] Fixed the @-mention list hiding nested folders such as `src/lib` when only the top-level `lib` is excluded, and ignoring a folder's own `files.exclude` in multi-root workspaces
- [VSCode] Fixed extra tabs and duplicate copies when you click a cloud session again while it loads or after it failed to open
- [VSCode] Fixed the Plugins dialog offering no Install button for a plugin that is installed only for another project
- [VSCode] Improved Autosave to also save a file before Claude reads it with simple shell commands such as `cat` or `head`, and before some `sed` edits
- [VSCode] Changed Claude in Chrome, when it's enabled by default, to follow the session's permission mode: auto and bypass mode no longer ask before browser actions
- [VSCode] Changed the plan tab to follow the `claudeCode.transcriptWidth` setting in the new look, so plans can be wider than before
- [Claude Code on the web] Fixed Claude missing the end of a failed command's output when the command printed more than 30 KB

#### 2.1.348

- Added `attachments` to the input of `UserPromptSubmit` hooks: the images and documents sent with the prompt, with a file path for each image
- Added keys to select text and open links in fullscreen mode: `Shift+Left` at an empty prompt shows a cursor to select from, and `Ctrl+]` opens the link under it
- Added `CLAUDE_CODE_RESTORE_CONFIG_FROM_BACKUP`: with it set, `claude -p` restores a damaged `~/.claude.json` from its newest good backup instead of exiting
- Added a warning on stderr when `claude -p` continues although a managed hook couldn't run, timed out or returned invalid JSON (on Windows, only with text output in a terminal)
- Added a note field to permission prompts in screen reader mode. Select an option, then press Tab
- Windows: Added a check that refuses an `rm` of your home folder typed directly in a Git Bash command, though not one in a script, `bash -c` or PowerShell
- Fixed some HTTP MCP servers losing their tools after a short network loss (regression in 2.1.347)
- Fixed every message failing on newer models behind a gateway or cloud proxy that refuses a new beta header with a 403 naming it (regression in 2.1.347)
- Fixed Claude restarting a background command, agent, monitor or MCP call that you had stopped, after the app restarts or you reopen the session
- Fixed the usage limit message repeating each time a background command, scheduled task, teammate or other notice woke Claude at the limit
- Fixed messages typed during `/compact` or a `!` command being sent as separate turns, one per message
- Fixed Claude removing passwords and codes from auto memory after you had asked it to remember them, in conversations started on 2.1.341 through 2.1.346
- Fixed auto mode blocking steps of a plan that you had just approved in the terminal, VS Code or Claude Desktop's Code tab
- Fixed auto mode refusing Claude's first edit to common project files, such as `package.json`, just because your `PreToolUse` or `PermissionRequest` hooks mention them (regression in 2.1.346)
- Fixed auto mode refusing some Bash commands that delete nothing as dangerous removals
- Fixed Claude waiting indefinitely when told to continue only after a background subagent completes
- Fixed auto mode behind a gateway sending a message up to 13 times when the gateway refuses it with an unexplained 400 or 422 later in a session (regression in 2.1.347)
- Fixed a slow commit or push being moved to the background when a subagent reported back, where a failing commit hook could erase Claude's next edits
- Fixed resumed sessions outside auto mode failing with a 400 at every message when a non-Claude model behind a gateway requires its earlier thinking (regression in 2.1.347)
- Fixed a session resumed right after a compaction overwriting its earlier file backups, so that rewinding code restored the wrong text
- Fixed rewinds in cloud and `claude remote-control` sessions: one to before a `/compact` came undone when the session restarted, and some were reported as done though the server hadn't saved them
- Fixed Claude being able to overwrite a notebook that it hadn't seen, or any file on older models, after you stopped it while it was reading that file
- Fixed Claude Code signing you out of the GitHub CLI (`gh` 2.103+) by stopping a `gh` call while it renewed your token; with `CLAUDE_CODE_SUBPROCESS_ENV_SCRUB` on Linux, also update to `gh` 2.104+
- Fixed a session rename or automatic title sometimes reverting to the old name, and background sessions being renamed after their first turn
- Fixed mouse movement interrupting Claude or typing text like `35;61;29M` into the prompt in fullscreen mode on a slow connection or busy container
- Fixed tall tables losing or repeating text in scrollback outside fullscreen when their column widths changed while streaming
- Fixed undo (`Ctrl+_`) removing typed text along with a paste, completion or history pick, and doing nothing after a dialog; it can now also restore a draft replaced by a recalled prompt that you sent
- Fixed a half-written prompt being lost when you pressed `↑` and then opened a dialog or `Ctrl+O`, and `↑` bringing back a stopped prompt without its image
- Fixed a stashed `!` or `/` command returning to the prompt by itself and running with the next line typed; it now waits for `Ctrl+S`
- Fixed a stray space being added to the prompt when a new line follows a pasted image (anthropics/claude-code#91929)
- Fixed plugin marketplace updates deleting your own unpushed changes in the marketplace's folder; they now go to `~/.claude/plugins/.trash` for a while
- Fixed automatic plugin updates replacing a working plugin with one whose npm packages couldn't be installed
- Fixed `git-subdir` plugins in private repositories failing to install on macOS when Apple's git keeps the HTTPS login in the keychain
- Fixed custom agents, commands, and output styles in `~/.claude` disappearing from a running session when reloading them took longer than 3 seconds
- Fixed "No transcript found for agent ID" when Claude messages an earlier subagent after `/branch` or after copying a session to another account
- Fixed some workflows failing immediately with the error "parallel() expects an array of functions, not promises"
- Fixed subagents not getting the new folder's `CLAUDE.md` after a `/cd`, and `InstructionsLoaded` hooks not firing for that folder's `CLAUDE.md`, `AGENTS.md` and rules
- Fixed Bash commands sometimes running in the wrong folder when a shell startup file, such as `.bash_profile`, changes directory
- Fixed a symlinked `.git/hooks` or settings file sometimes being deleted after a sandboxed command on macOS and Linux; it is now renamed, and Claude tells you
- Fixed stopping a status line, hook, or shell command on macOS and Linux sometimes terminating an unrelated process that had been given the same process ID
- Fixed connectors sometimes having no tools when their server refused a setup message
- Fixed a claude.ai connector being hidden in interactive sessions by a plugin's MCP server at the same address that you hadn't signed in to
- Fixed forms from MCP servers: some were cancelled after a sign-in or reconnect, the first stayed open after the server cancelled it, and HTTP tool calls timed out after 60 seconds while one was open
- Fixed dated model IDs such as `claude-haiku-4-5-20251001` failing on Microsoft Foundry when the deployment has its default name
- Fixed the `anthropic-user-profile-id` custom header having no effect on Amazon Bedrock, also through `claude gateway`: the ID now goes in the request body, for models that accept it
- Fixed OpenTelemetry export over gRPC with TLS to a collector set by IP address
- Fixed `CLAUDE_CODE_MAX_TOOL_USE_CONCURRENCY` not limiting how many of a reply's tool calls run at once
- Fixed the Read tool showing garbled text for many UTF-16 files that have no byte-order mark
- Fixed `/code-review <number>` reviewing the checked-out branch instead of that pull request in cloud sessions with a newer GitHub CLI
- Fixed `/permissions` and `/config` saying that a change was made when the settings file couldn't be written
- Fixed `claude purge` silently leaving the transcripts of git worktrees outside the project folder; it now warns about them
- Fixed Claude in Chrome setup waiting forever, and `/chrome` showing the installed extension as not detected, on macOS 27
- Fixed an unknown command starting shells until memory ran out on Fedora without `gettext` installed (anthropics/claude-code#115140)
- Fixed links in Claude's replies not showing their address in screen reader mode
- Fixed the folder trust prompt not showing the security guide's address in screen reader mode and in Terminal.app
- Fixed the timers on shell and agent pages in `/tasks` redrawing every second in screen reader mode
- Fixed Ctrl+Backspace, Option+Delete and Ctrl+W not deleting a word in menu text fields in screen reader mode
- Fixed screen magnifiers not following the selected row in `/diff` and other plugin panes. The cursor now moves to that row when `CLAUDE_CODE_ACCESSIBILITY=1` is set
- Linux: Fixed `pkill -f` ending the Bash command that ran it, and `pgrep -f` finding that command's own shell
- Linux: Fixed `~/.claude.json` not being saved, and first-run setup repeating, when the file is writable but its folder is read-only, as in a sandbox
- Remote Control: Fixed `claude remote-control` reopening an archived session at each start, and still refusing to run after an administrator had allowed it
- Remote Control: Fixed deleting a background session sometimes signing you out when your login had expired (regression in 2.1.347)
- Windows: Fixed most cases of editors and scripts failing to save large files, or to move or rewrite files in a slow Git repository, while Claude runs shell commands
- Improved the contrast of gray text, and of colored words in the light themes
- Improved the prompt after auto mode blocks a command: commands with pipes or `&&` can now be allowed for the session, not just once
- Improved `claude -p` and `dontAsk` mode: when a permission rule allows a program but not through `xargs`, Claude now runs the program directly instead of giving up
- Improved startup time of sessions with many plugin skills, most of all on slow disks
- Improved Remote Control and cloud sessions on desktop and web: they now show how far the branch is behind its base, and when its pull request has new commits to pull
- Windows: Improved Bash command speed on some slow PCs where Git Bash takes over 10 seconds to start; `ssh` there now needs an SSH agent for keys with a passphrase
- Changed `/code-review` in the terminal and cloud, on Opus 5.5 and Fable below max effort, to look for missed bugs and hide minor findings; `--include-nits` or `--include-pre-existing` shows them
- Changed auto memory so that `MEMORY.md` is no longer presented to Claude as instructions it must follow exactly; put strict rules in `CLAUDE.md`
- Changed VS Code and `claude -p` to stop before a Claude plan's chat continues on a Console API key. To go on, use `/fork` in VS Code, or `--fork-session` or `--allow-account-switch` with `claude -p`
- Changed OpenTelemetry cost, token and API request data, when you're signed in to Claude, to name third-party plugins and their skills; to keep those names out, set `OTEL_LOG_TOOL_DETAILS=0`
- Changed signing out in a container that mounts `.credentials.json` to also sign out the host and erase its saved plugin secrets
- Changed `claude -p` and piped runs: `!` shell lines in skills and commands that use piped arguments, beyond one plain word, are left for Claude to run; pass arguments you trust in the prompt instead
- Changed diff views in sandboxed, cloud and Remote Control sessions to show no content for files that the repository's own git filters change, such as notebooks under `nbstripout`
- Changed the Artifact tool to publish pages and files of up to 23 MiB, up from 16 MiB for pages and text files and 15 MiB for others
- Mods: Changed `ui.offer` to also fire before a prompt suggestion is generated, so that a mod can decline it; match `place: "toast"` to hear only toasts
- Self-hosted runner: Added orchestrator metrics that show when every `spawn-runner` hook slot is busy, and failures that could not be reported to Anthropic
- Self-hosted runner: Fixed failed repository downloads staying on the disk and filling it
- Self-hosted runner: Fixed `git fetch` being cut off after two minutes while Gerrit or an older git server prepares a large repository; it now waits up to ten minutes
- Self-hosted runner: Fixed auto mode turns failing with an authentication error behind a gateway that answers its safety check with a 403
- Self-hosted runner: Changed (breaking) `--nested-model-access` to work as in 2.1.346: no nested model access under server-managed settings or Anthropic-managed git
- Self-hosted runner: Changed (breaking) git reads without workspace trust to skip most of a clone's filters, not plain Git LFS: diffs can fail or show false edits. Partial clones may need a full fetch
- Self-hosted runner: Changed (breaking) those reads to fail on a symlinked `.git/index` or `.git/objects` entry, and to ask first for `git ls-remote`, after a prefix like `timeout` and on Windows
- Self-hosted runner: Changed (breaking) what those git reads need from your own `git` wrapper: it must allow `--exec-path`, `rev-parse` and `config`, and pass on `PATH` and `GIT_*` variables
- [VSCode] Added files that Claude changes with Bash commands in auto or bypass permissions mode to Review Session Changes (Git repositories only)
- [VSCode] Fixed permission prompts being answered by accident: by a number typed in the message box, by Enter after you click in the chat and type, or by Enter in Find (anthropics/claude-code#116867)
- [VSCode] Fixed sessions ignoring the Python environment selected from the status bar
- [VSCode] Fixed Claude's edit being lost when you typed in the same file on a mapped or `subst` drive on Windows, and rewinding a later message deleting unsaved text that you typed while Claude edited
- [VSCode] Fixed proposed edits: closing the diff with Save after clicking the chat lost your changes, and your keys went to a chat that the diff covered; the diff now opens behind that chat
- [VSCode] Fixed an unsent prompt in a Claude tab sometimes being lost when VS Code is closed and reopened
- [VSCode] Fixed file links in replies opening a same-named file of another folder after Claude moved into a subfolder, and links into that subfolder not opening over Remote Control
- [VSCode] Fixed Claude treating selected code as current after it had edited part of it, and a selection that you had removed from the message box coming back after you accept or reject an edit
- [VSCode] Fixed sessions being titled after browser automation when Claude in Chrome is connected
- [VSCode] Changed signing out to also turn off Remote Control in open chats; `/remote-control` turns it back on after you sign in
- [VSCode] Changed the new look: your messages are bubbles on the right, with selected code, terminal output and browser tabs as chips inside them
- [Claude Code on the web] Added a Copy conversation button to some cloud and Remote Control sessions, offered when copying a long one misses some messages
- [Claude Code on the web] Added `/memory` to some cloud sessions, where it shows the `CLAUDE.md` files that the session loaded
- [Claude Code on the web] Fixed sessions still showing as Active in a self-hosted environment's admin details after their runner stopped responding; they now read "Runner not responding"
- [Claude Code on the web] Improved a self-hosted environment's admin details: they now point out sessions queued with no runner connected, or waiting to retry after a failed start
- [Remote Control] Fixed a session often staying marked unread on your phone after you read Claude's reply in the desktop app
- [Claude Tag] Fixed people being notified when Claude posted in another Slack thread or channel on their behalf; the post now links to their profile instead of mentioning them
- [Claude Tag] Fixed pull request descriptions often not naming the person who tagged Claude in a Slack thread started by a bot

#### 2.1.347

- Added `/eval-builder` (beta on paid Claude plans) to test `/code-review` on your past pull requests and see if a `REVIEW.md` change helps
- Added a prompt to allow an action that auto mode blocked, shown when Claude stops without it. For a command in the terminal, press `ctrl+x y` to always allow it or `ctrl+x o` to allow it once
- Added a prompt in VS Code and background sessions before a conversation continues on a different account or organization than it started on (rolling out)
- Added a check on macOS, Linux and WSL that refuses to `rm` your home folder, the whole disk or a top-level system folder, even in a script; not on self-hosted runners or with a temporary config folder
- Added `/desktop` and `claude --desktop` for people signed in with an API key or a Console account; `/desktop` asks before it copies your session to Claude Desktop
- Added company sign-in through device management: set `inferenceIdpOidc` and `ANTHROPIC_BASE_URL` in managed settings, and people sign in through your identity provider with no `apiKeyHelper` script
- Added skills from MCP servers (beta) on Bedrock, Vertex, Foundry and other clouds, though not in `claude -p`, if an admin sets `disableDirectMcpSkills` to `false` in managed settings
- Added MCP tasks (long-running tool calls) in forks, in subagents in VS Code and Claude Desktop, and in both apps on Bedrock, Vertex and Foundry; `CLAUDE_CODE_DISABLE_MCP_TASKS=1` turns them off
- Added a warning in the last 7 days before an Enterprise Admin Console sign-in expires: at startup, on stderr in `claude -p`, and as a date in `claude auth status`
- Added retries to OpenTelemetry exports over HTTP when the collector can't be reached, and support for IPv6 addresses and `user:password@` in endpoints
- Added search to Claude's Artifact tool, so that it can find your artifacts by title
- Added a warning when removing a plugin marketplace or running `claude plugin prune` can't delete a plugin's saved options or secrets
- Added a warning to `/logout` and `claude auth logout` that names the MCP server logins that could not be revoked
- Fixed Claude being told to carry on with its last task and ask you nothing after `/compact`, or when a compaction runs just before your new prompt
- Fixed auto mode ignoring what you say when it decides what to allow: to a running subagent, in the terminal when you decline a prompt or plan, and, behind gateways, in answer to Claude's questions
- Fixed `WebFetch` allow rules not covering pages that Claude reads through a subagent: auto mode reviewed each one, and an `ask` rule for `Agent` made them ask, or fail in `claude -p`
- Fixed Claude Code telling you to run `/login` or sign in when a firewall, proxy or organization policy refuses a request (403)
- Fixed Re-authenticate in `/mcp` signing you out of some servers; to revoke the old token, choose Clear authentication first (anthropics/claude-code#113862)
- Fixed MCP tools missing or out of date for a whole session when an HTTP server's first list of them is cut off, or they change while Claude Code loads them
- Fixed messages from a channel (`--channels`) being lost in the terminal when it sent them before Claude Code had listed its tools
- Fixed `claude --continue` in a worktree opening an old copy of a Claude Desktop conversation, and `/resume` listing a stopped background conversation twice or giving Claude an old `CLAUDE.md`
- Fixed `/rewind` leaving agents running that the removed messages had started, and not saying when a file has no usable backup; `--rewind-files` now exits with status 1 if that left nothing restored
- Fixed Claude overwriting saved memories that it hadn't read, or lines that another session had added to `MEMORY.md`
- Fixed Claude deleting or overwriting the wrong cells in Jupyter notebooks whose cells have no IDs
- Fixed subagents restarting after you stop them if a late message arrives from the Claude app, and "Send now" sometimes stopping a subagent instead of moving it to the background
- Fixed subagents being unable to write `.md` files whose names start with report, summary, findings or analysis (anthropics/claude-code#44657, anthropics/claude-code#81475)
- Fixed subagents and tools being unable to open images that you send while Claude is working
- Fixed prices such as `$20` in skills and commands being overwritten by arguments; `$N` is now one digit, so use `$ARGUMENTS[10]` for later ones (anthropics/claude-code#87109)
- Fixed plugins in your own `enabledPlugins` settings not loading when they weren't on your computer yet (anthropics/claude-code#76759), and claude.ai plugins never loading in short `claude -p` runs
- Fixed sessions with `--plugin-dir`, `--mcp-config` or `--agents` still being refused after an admin removed `disableSideloadFlags` from server-managed settings
- Fixed `SessionStart` hooks that append to `CLAUDE_ENV_FILE` adding the same lines at every resume and compaction, which could make every Bash command fail
- Fixed `SessionStart` hook messages not showing after `/clear`, plain text from `mcp_tool` hooks on a prompt not reaching Claude, and plugin `InstructionsLoaded` hooks not running as `claude -p` starts
- Fixed typing freezing for seconds when a hook's `watchPaths` names a huge folder, or at startup when your keybindings file is very large
- Fixed Enter, pressed to send a message at startup, accepting the offer to try fullscreen instead, which restarted Claude Code and lost the message
- Fixed every turn failing after `/effort` or a compaction behind a gateway that drops or rewrites effort settings, and turns failing behind LiteLLM when it falls back to an older model
- Fixed Esc while `/ultrareview` starts saying "cancelled" when the review still ran and could bill you; it now stops it, or says that it couldn't
- Fixed `/cost` and the status line reporting a prompt cache miss that didn't happen after Claude asked the advisor (anthropics/claude-code#114031)
- Fixed the red "Auto-update failed" line staying until you quit, even after a later update check succeeds
- Fixed plan mode in `claude -p` spending turns looking for a tool that isn't there before it gives the plan
- Fixed `claude purge` saying that it deletes memory that it keeps, such as a worktree's; it now warns about what it leaves
- Fixed a repository's git hooks no longer running after Claude Code makes a worktree, if its `core.hooksPath` starts with `~`
- Fixed teammates in tmux and iTerm2 panes leaving their team when you press `←` there or run `/background`, `/tui`, `/setup-bedrock` or `/setup-vertex`
- Fixed path lists such as `@./`: Tab closed the list on Windows, and Enter or Tab could overwrite another word or pick a file with a similar name
- Fixed copied text in fullscreen mode holding extra lines from behind the `@` and `/` menus, or missing words under the "Jump to bottom" label
- Fixed narrow windows cutting off file names in `/memory` and the default model in `/model`, and hiding "don't ask again" for Web Search
- Fixed screen reader mode: prompts in background sessions took only Esc, and VoiceOver skipped new text in macOS Terminal
- Fixed `/design-sync` leaving out some fonts, components and docs, and cropping some toasts and dialogs
- Fixed failed commands being blamed on low inodes when the disk doesn't report how many are free (anthropics/claude-code#113387)
- Fixed connection failures behind company certificates that limit the IP addresses they cover
- Fixed for mods: messages that a compaction hook removed came back on resume, tool calls from some third-party models were lost, and claude.ai connectors asked for a second sign-in
- macOS: Fixed sandboxed commands taking minutes to start on network and cloud drives when a wildcard `Read` deny rule is set (regression in 2.1.346)
- Linux: Fixed Claude Code crashing at startup where a seccomp profile blocks the `personality` system call
- Remote Control: Fixed a message running though you pressed Stop before Claude started on it, and Claude Desktop and VS Code sessions showing as idle while an auto mode prompt waits
- Windows: Fixed a crash at startup when Astrill VPN is installed
- Windows: Fixed folders and file links opening in an Explorer window that you can't see
- Improved `/effort` and `ultrathink` on Bedrock, Google Cloud and the Claude apps gateway: with newer models, changing effort keeps the prompt cache, and `ultrathink` runs its turn at xhigh
- Improved reading on Bedrock, Vertex and Foundry, and with telemetry off: Claude opens short PDFs that you @-mention, reads the first 10 pages of long ones, and finds up to 500 files at once
- Improved compaction on Bedrock, Vertex and Foundry, and with telemetry off: Claude is told which skills were cut short, so that it can load them again
- Improved mouse use in fullscreen mode: scrollbars, panel close buttons and slider arrows are easier to click
- Improved screen reader mode: headings and quotes say what they are, `/` and `@` say how many suggestions there are, and VoiceOver in macOS Terminal reads each reply once it's finished
- Windows: Improved startup time for projects on mapped network drives
- Changed (breaking) `CLAUDE_CONFIG_DIR`: when it's set, `~/.claude` instructions stop loading. To keep them, add `@~/.claude/CLAUDE.md` to its `CLAUDE.md` and link its `rules` to `~/.claude/rules`
- Changed (breaking) TLS to refuse trusted root and intermediate certificates that aren't marked as a certificate authority, or that are limited to another use. Reissue them and remove old copies
- Changed (breaking) Bash allow rules such as `Bash(rm *)` and `Bash(sed *)` to no longer cover those commands when `xargs` runs them: they now ask, or are refused in `claude -p`
- Changed (breaking) Agent SDK apps and Claude Code GitHub Actions: read-only Bash commands with shell syntax, such as `$` or brackets, now need the app's permission or a `Bash` allow rule
- Changed plan mode to ask you more often before it plans, where what you want is unclear
- Changed `/remote-control <message>` to turn Remote Control on and send the message to Claude; to name the session, use `/rename`. `/remote-control off` now turns it off
- Changed `claude remote-control --only-plugins claude-science`: root can use it with `--dangerously-skip-sandbox`, it asks about GPUs where there's a job scheduler, and most updates don't make it ask
- Changed a `$N` written after one or two capitals, such as `ID$1`, to stay as written in skills and commands; use `$ARGUMENTS[1]` instead
- Changed `/logout` and `claude auth logout` to ask MCP servers to revoke recently used logins where possible; some servers also sign you out on your other computers
- Changed `/code-review` with no target to review only the current branch of a Graphite or git-town stack. For all of it: `/code-review origin/main...HEAD plus uncommitted changes`
- Changed `/code-review`'s findings: ones about security or your `REVIEW.md` are labeled, and "Important" is gone, because any finding with no label is important
- Changed recovery from unexplained 400 errors behind gateways and on Bedrock, Vertex and Foundry: Claude Code retries once, then turns off optional API features until `/clear`
- Changed Bedrock, Google Cloud and Claude apps gateway requests to carry one more beta header. If a proxy refuses it, let it through, or drop them all with `CLAUDE_CODE_DISABLE_EXPERIMENTAL_BETAS=1`
- Changed the wait for a first response on custom base URLs, gateways, Bedrock, Vertex and Foundry to end at 5 minutes instead of 5 to 6. To wait longer, raise `CLAUDE_STREAM_IDLE_TIMEOUT_MS`
- Changed files that Claude saves from connectors and the web, when you're signed in to Claude: only you can read them on macOS and Linux, and macOS and Windows mark them as downloaded
- Changed Claude's `PATH` for the new `rm` check: if Bazel 8 or earlier rebuilds as you and Claude take turns, set `--action_env=PATH=<your PATH>` and `--host_action_env=PATH=<your PATH>` in its config
- Changed OpenTelemetry `claude_code.llm_request` spans: `gen_ai.request.model` drops the `[1m]` tag, and `gen_ai.response.id` is now the message ID, absent on failed requests
- Changed gateway hint headers: teammates in tmux or iTerm2 panes now send `x-claude-code-request-class: subagent` instead of `main`
- Changed mods to keep routine lines, such as loads and reloads, out of the transcript; failures still show
- Self-hosted runner: Added secret rotation without a restart: the orchestrator picks up a new secret from `--environment-secret-file`
- Self-hosted runner: Added a log warning and two `/metrics` gauges for low memory on Linux, and `connected` and `last_error` in `GET /healthz`, which show why a runner isn't polling
- Self-hosted runner: Fixed the runner exiting, and stopping all its sessions, when reading one session's output failed
- Self-hosted runner: Changed (breaking) sessions with `--nested-model-access` and server-managed settings: an older Claude Code started inside one is refused. Update it, or turn the option off
- [VSCode] Added a "Show older messages" button that brings back earlier messages in reopened compacted sessions and in very long ones
- [VSCode] Added the `claudeCode.transcriptWidth` setting (narrow, medium or wide) for the new look, which now uses more of a wide tab by default
- [VSCode] Added to the new look: a Delete button in a chat's session history (anthropics/claude-code#91945), and the minutes left on the prompt cache (anthropics/claude-code#115157)
- [VSCode] Fixed Claude missing unsaved changes in a file that you @-mention
- [VSCode] Fixed rewinding code deleting text that you had typed, but not saved, before sending the message
- [VSCode] Fixed edits to a proposed diff being lost when you save it right away or the file changes before you accept it, and a slow format on save losing Claude's next edit
- [VSCode] Fixed reopened conversations missing their later turns after a question or permission prompt that you left unanswered
- [VSCode] Fixed turns made in a terminal going missing when you return to the session in the panel, or after Kill Terminal
- [VSCode] Fixed `/model` saying that it switched back to the session's first model while prompts kept going to another
- [VSCode] Fixed subagents losing their earlier work ("No transcript found") after you fork or rewind a session
- [VSCode] Fixed Claude being unable to use the Chrome tab that `@browser` opens or that you pick from its list; `/clear` closes that tab unless you picked a page
- [VSCode] Fixed @-mention suggestions following links with `search.followSymlinks` off and, in very large folders, missing files or ranking an exact name low
- [VSCode] Fixed code pasted at the start of a line losing its first line's indentation when you send it
- [VSCode] Fixed renamed sessions getting their old name back after a large message
- [VSCode] Fixed the microphone button looking ready before it was recording, so that your first words were lost
- [VSCode] Fixed sessions that are working, run a background task or use Remote Control still sending usage events after you turn off VS Code's telemetry setting
- [VSCode] Fixed in the new look: text typed under an open prompt vanished from the fifth line on, and Session history and New session were missing from Cursor's side bar
- [VSCode] Fixed the plan link doing nothing in the new look while the plan's tab is open (anthropics/claude-code#116606)
- [VSCode] Improved the new look's speed: opening and switching between long sessions, Find, and the file list after `@`, which now updates as you type
- [Claude Code on the web] Added an Owner setting on Team and Enterprise plans that turns off personal cloud environments, so members can start new sessions only in ones shared with the organization
- [Claude Code on the web] Added a "Download all" button for when Claude sends you several files at once in a cloud session
- [Claude Code on the web] Fixed an MCP server's form or link request not appearing in your sessions on self-hosted runners, which could leave Claude waiting until it timed out
- [Claude Code on the web] Fixed some cloud sessions offering to edit environment settings that couldn't be saved
- [Claude Code on the web] Fixed scheduled tasks showing a run as completed when it had ended with a question from Claude
- [Remote Control] Fixed a disconnected terminal session sometimes looking as if Claude was replying after you sent a message; the page now says messages wait until it reconnects

#### 2.1.346

- Added `sandbox.allowNewRepositories` for macOS: with it on, sandboxed commands can clone or create git repositories inside your project
- Added a warning to `claude plugin uninstall` and `/plugin` when a plugin's saved options or secrets may not have been deleted, with what to do next
- Added `OTEL_LOG_SYSTEM_PROMPTS`, which puts custom and appended system prompts on OpenTelemetry trace spans in terminal and SDK sessions; off by default
- Added `error.type`, request settings and tool names to OpenTelemetry spans. Failed turns now have the status error, so check dashboards and alerts that count it
- Added `cc_entrypoint`, the name of the Claude Code app in use, to `metadata.user_id` in requests through an LLM gateway; `CLAUDE_CODE_ATTRIBUTION_HEADER=0` leaves it out
- Fixed Claude often ignoring your next message after you press Esc on `/compact` or a `!` command, or `/rewind` to a command
- Fixed "Summarize from here" in `/rewind` losing part of the conversation when you pick a message that comes before an earlier summary
- Fixed long conversations failing with "Prompt is too long" after a large `CLAUDE.md` changes, and summaries being cut off at the end when the model reaches its output limit
- Fixed deleting a background session in `claude agents` also deleting a worktree that another session uses, with its uncommitted changes
- Fixed cloud and self-hosted sessions sometimes running an old message again after you press Stop, and Stop not ending a `/loop` that sets its own pace
- Fixed subagents ending early, without a result, after they start a Monitor, and sometimes losing their task when they're resumed
- Fixed commands with a `timeout` over 10 minutes being stopped early in `claude -p`, the Agent SDK and cloud sessions
- Fixed Claude sometimes undoing your edits to a file it wrote, after you mention only some lines of that file
- Fixed changes you make in VS Code's diff being dropped when you answer Yes in the terminal, and an edit that waits for your approval being rejected when another agent finishes
- Fixed the `@` list attaching the wrong file, or none, for some names with non-English letters, symbols or spaces
- Fixed Grep missing matches at the end of a line in files with Windows (CRLF) line endings
- Fixed Claude not being able to read part of a Jupyter notebook that's too large to read whole
- Fixed picking a built-in command such as `/login` in the `/` menu running a skill of the same name
- Fixed built-in commands such as `/plan` and `/goal` running twice when a new message interrupts a `UserPromptSubmit` hook
- Fixed Claude not getting a folder's `AGENTS.md` after you `/cd` into it, and `InstructionsLoaded` hooks not firing for a subfolder's `AGENTS.md` when Claude reads a file there
- Fixed skills with `context: fork` reporting only success when their agent hit `maxTurns`, or when `general-purpose` ran because their agent wasn't loaded
- Fixed Claude Code telling you to run `/login` when the API refuses a request for another reason, such as a blocked IP address
- Fixed earlier thinking and the prompt cache being lost when you resume a conversation behind a gateway that has its own names for models
- Fixed Claude not seeing changes to an MCP server's tools until it reconnects, when the server doesn't declare `tools.listChanged`
- Fixed an organization's effort cap of `low` or `medium` not applying when `CLAUDE_CODE_EFFORT_LEVEL` is `auto` or `unset`, or effort is a number
- Fixed Claude still starting workflows after you turn Ultracode off in a conversation that was compacted
- Fixed `/code-review` of a branch in a shallow clone reporting changes that the branch never made
- Fixed `claude plugin eval` in a terminal using an `ANTHROPIC_API_KEY` that you declined, instead of your claude.ai login
- Fixed an extra billed request at startup when `ANTHROPIC_AUTH_TOKEN` holds a Claude apps gateway token outside gateway mode; spend warnings in those sessions now wait for the first reply
- Fixed `/desktop` failing when you run it before your first message
- Fixed forking a `/btw` side question with `f` asking the question a second time
- Fixed `cp` and `sed` asking for permission to edit files in skill, agent, command and `--plugin-dir` folders when they only read them
- Fixed `claude agents` showing a resumed background session twice, and the error for an outdated session not giving the `claude respawn` command that restarts it
- Fixed `claude purge` reporting success when it can't read a transcript folder; it now lists the folder and exits with status 1
- Fixed copied text missing or repeating lines in fullscreen mode when you scroll or drag past the edge while selecting, or make the window shorter
- Fixed the cursor jumping out of the prompt while you type when an MCP server's form is waiting
- Fixed mods' floating boxes covering warnings and queued messages, and clicks landing on the wrong row in fullscreen in VS Code's terminal while a mod shows a clickable element
- Fixed web search failing with a 400 error on Vertex AI when Claude Code doesn't recognize the model ID
- Fixed requests with tools failing on Bedrock when the endpoint refuses the `eager_input_streaming` field
- Fixed plugin marketplaces on Bitbucket failing over SSH on a computer that trusts only one of `bitbucket.org` and `ssh.bitbucket.org`
- Fixed the error for adding an Anthropic web address as a plugin marketplace, which now names the official marketplace to add instead (anthropics/claude-code#64795)
- Fixed Git over SSH failing in the sandbox despite `allowRead` on your key, when `~/.ssh` or its files are symlinks or `allowRead` also lists `~`
- macOS: Fixed "Not logged in" at startup and remote MCP servers asking you to sign in again when the keychain is slow, and the keychain locking again after you enter its password
- macOS: Fixed `sysctl` failing in the sandbox for values that the sandbox allows, such as `hw.ncpu`; ones that it refuses are now left out of the output with no error
- Linux: Fixed sandboxed commands silently losing what they write to a hidden `~/.ssh`, `~/.aws` or `~/.okta`; most such writes now fail with an error
- Remote Control: Fixed messages that you type in a terminal being lost when the Claude app opens the same conversation again
- Remote Control: Fixed each notification starting a turn that fails after your stored sign-in expires, in terminal and `claude -p` sessions
- Windows: Fixed scripts that Claude pipes to another program in Windows PowerShell 5.1 losing their first command, and mouse hover in fullscreen in older versions of Windows Terminal
- Windows: Fixed MCP servers added in a terminal missing in VS Code for the same folder, and the other way round
- Improved npm 12 installs: when npm skips Claude Code's install script, the error now gives the command that fixes it, and `claude` exits with status 126
- Improved cloud sessions: when your network settings block a site, Claude can now use an allowed official source for the same thing, or ask you to allow the site
- macOS: Improved home-folder searches to cause fewer "access data from other apps" prompts: Claude's built-in `rg` now skips `~/Library/Containers` and `~/Library/Group Containers`
- Windows: Improved how soon PowerShell commands start on Bedrock, Vertex and Foundry, and with telemetry off; `CLAUDE_CODE_DISABLE_SHELL_HEAD_START=1` turns this off
- Changed auto mode to check Claude's edits to scripts that your `PreToolUse` and `PermissionRequest` hooks run
- Changed `claude -p` with text or JSON output to exit with status 1, not 0, when a skill or custom command can't build its prompt, such as when its shell command fails
- Changed `claude mcp get` to hide secret header and environment values, such as `Authorization` tokens; scripts that read them now get `[REDACTED]`
- Changed results of background MCP tools over 50,000 characters to be saved to a file, to use less context; a tool can raise this with `anthropic/maxResultSizeChars`
- Changed the sandbox on macOS and Linux to keep Claude Code's own program read-only; if your project installs Claude Code or the Agent SDK, run `npm ci` or update that package outside the sandbox
- Changed `OTEL_LOG_TOOL_DETAILS` to also put the names of the tools offered to the model on OpenTelemetry trace spans
- Changed `claude plugin validate` to report files in a plugin's `bin/` folder as a note, not a warning, so `--strict` no longer fails on them
- Changed Bedrock on AWS GovCloud, where `ANTHROPIC_BEDROCK_BASE_URL` names its host, to show long file writes as they're made; `CLAUDE_CODE_ENABLE_FINE_GRAINED_TOOL_STREAMING=0` turns it off
- Linux: Changed (breaking) the sandbox to start your system's `bwrap` and `socat` even if others come first on `PATH`; managed `sandbox.bwrapPath` and `sandbox.socatPath` pick others
- Self-hosted runner: Added a daily log warning, from 30 days before the environment secret expires, and a metric with its expiry time
- Self-hosted runner: Added `claude_code_self_hosted_runner_session_queue_wait_seconds`, how long sessions waited for a runner, to each runner's `/metrics`
- Self-hosted runner: Added a log line that says what to do when a session can't start because git has no credentials
- Self-hosted runner: Fixed most cases of a session resumed on a kept disk undoing a teammate's work: if a file its branch added differs or uses a git filter, it starts from its original branch again
- Self-hosted runner: Fixed a setup or Stop hook running twice at once when user settings list it in the background and project settings in the foreground
- [VSCode] Added support for MCP servers that ask you to open a link, such as a sign-in page, and for their forms in the panel's old look
- [VSCode] Fixed Claude's edit missing from an open file, or lost at your next save, when you type in the file at the same time
- [VSCode] Fixed unsent text in a Claude tab being lost when VS Code restarts its extensions
- [VSCode] Fixed chats missing from the session list, and blank after a reload, when their prompts begin with a tag such as `<task>` and no title was made
- [VSCode] Fixed a double-click on a collapsed permission prompt's arrow pressing one of its answers
- [VSCode] Fixed typing `/review` or `/new` running a built-in command instead of your own command of that name
- [VSCode] Fixed Rewind code deleting or reverting files that only the original session edited, in a session forked at a message sent while Claude was working
- [VSCode] Fixed session groups disappearing when you change groups in two windows of the same repository
- [VSCode] Fixed the extension being blocked as modified in Cursor when signature verification is on
- [VSCode] Fixed selected lines staying attached to your next message in Claude Code's terminal after you close their file (anthropics/claude-code#58886)
- [VSCode] Fixed voice dictation being off while `CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC` is set, and its shortcut not working on Hindi, Bengali, Tamil and similar keyboards
- [VSCode] Fixed session search not finding two-character Chinese, Japanese and Korean words in messages
- [VSCode] Fixed file links such as `__init__.py` in Claude's replies losing their underscores
- [VSCode] Improved how quickly chats open when git is slow to start
- [VSCode] Changed a turn that a window reload interrupts to go on in the mode you sent it in, instead of in Manual
- [VSCode] Changed the usage bars to warn at the same percentages as claude.ai

#### 2.1.345

- Added a way to resume workflows that failed or that you stopped: press `p` in `/workflows`. Agents that had finished don't run again
- Added Shift-click to select text in fullscreen mode without dragging. Click the start, then Shift-click the end. Works in terminals that pass Shift-clicks to Claude Code
- Added a notice for subscribers that fast mode draws from usage credits: at startup when it's on, and in `/fast`
- Added automatic model switching for messages that safeguards flag as cryptanalysis: Fable 5.2 switches to Fable 5.1, and Opus 5.5 to Opus 5
- Added Workforce Identity (Vertex AI) and Microsoft Entra ID (Foundry) sign-in to `/login`, for organizations managed in Anthropic's Enterprise Admin Console; it replaces gcloud or az
- Added `permissions.webFetchAllowRulesSkipAsk` to managed settings: Claude then fetches the sites that you allow without asking, even if a rule makes it ask about all others
- Added the managed setting `sandbox.allowManagedExcludedCommandsOnly`: with it, only admins can exclude commands from the sandbox
- Added `model` and `context_window.context_window_size` to what tool, permission and Stop hooks receive
- Added to OpenTelemetry: `canonical_model`, which names a model the same way on every provider, each request's cost and context window size, and an event for plugins that don't load
- Added warnings on Bedrock and Vertex when your region settings don't fit your model, or when only some of your model settings have `[1m]`
- Fixed `npm install` on Node.js 18 and 20 installing 2.1.197, a version from June: unless you pin a version, you now get the current one
- Fixed conversations staying stuck on "Prompt is too long" when your MCP tools are too large for one request (anthropics/claude-code#102389)
- Fixed MCP servers being skipped for up to 15 minutes after you correct their settings, and long calls to local MCP servers timing out when your computer wakes from sleep
- Fixed an unrelated program sometimes being ended when Claude Code stops a local MCP server, on macOS and Linux
- Fixed plugins being uninstalled after a rename when their marketplace can't be read, and no longer loading after a marketplace's update brought a bad `marketplace.json`
- Fixed `claude plugin install` failing for official plugins on a computer where you had never opened Claude Code
- Fixed plugin marketplaces on Bitbucket failing over SSH after Bitbucket's move from bitbucket.org to ssh.bitbucket.org
- Fixed `/model` on Bedrock, Vertex and Foundry leaving you on a model that your account can't use, and hiding other versions of the model you're on
- Fixed `/model` showing and running the wrong default model for Enterprise members who had saved a model, when their admin had set a default
- Fixed resumed conversations behind an `ANTHROPIC_BASE_URL` gateway switching to another model ID, which could make your next message fail
- Fixed rewind overwriting your own changes to a file after Claude's edit to it was refused
- Fixed pictures and documents being removed from the conversation without notice when the API refuses one
- Fixed background hooks failing silently: you now see when one fails, and Claude gets the message of an `async` hook that exits with code 2
- Fixed hooks in a project's settings getting the wrong `$CLAUDE_PROJECT_DIR` after `/cd`, and a CLAUDE.md that a `SessionStart` hook creates not being read
- Fixed rules in `~/.claude/rules` being ignored when that folder has a link that Claude Code can't read
- Fixed worktree sessions and subagents refusing ordinary Bash commands, such as loops and `source`
- Fixed Bash commands of parallel subagents waiting, sometimes for minutes, in repositories where `git status` is slow
- Fixed subagents in a scheduled task getting the whole task and sometimes doing all of it (anthropics/claude-code#115578)
- Fixed subagents' worktrees staying locked after their background work ended, or being deleted when a message arrived as the subagent finished
- Fixed Claude waiting for background agents that had already finished, after you rewind, retry or edit a message
- Fixed Stop and Esc not ending a command that the "Send now" button had moved to the background
- Fixed `/stop` typed in `claude agents` starting a new session; it now tells you to open the session you mean and run `/stop` there
- Fixed long background sessions stalling on the first turn after a restart
- Fixed `/code-review` asking for permission at every read when the branch or commit isn't checked out
- Fixed "Unknown skill" errors when Claude calls a skill it just saved with Write or Edit in an existing skills folder
- Fixed auto mode blocking ordinary work as if it were a way around tools that Claude Code itself had turned off, such as PowerShell on Windows
- Fixed Claude still saving memories in an open conversation after you turn auto-memory off
- Fixed `claude purge` reporting success while leaving data behind when `~/.claude/projects`, or a project's folder in it, is a symlink; it now exits with status 1 and lists what to delete by hand
- Fixed high memory use at each prompt in sessions where Claude edits very large files
- Fixed small or narrow windows hiding the selected option in questions and `/model`, "don't ask again" in prompts for MCP tools, and long setting names in `/config`
- Fixed copied text being repeated or out of order when you scroll while selecting in fullscreen mode
- Fixed macOS asking for access to your folders for no clear reason when you start Claude Code in your home folder
- Fixed sandboxed commands sometimes not starting on Linux when a folder they can't write to is inside one they can't read (anthropics/claude-code#111621)
- Fixed `CLAUDE_CODE_SUBPROCESS_ENV_SCRUB` on Linux stopping Bash from loading `~/.profile`
- Fixed `/voice on` being refused as an unknown mode (anthropics/claude-code#113361)
- Fixed an `opusplan` row from the `modelPicker` setting not showing in `/model` (anthropics/claude-code#89690)
- Fixed OpenTelemetry's active time counting the time that a computer slept during a reply (anthropics/claude-code#109242)
- Fixed cloud and Remote Control sessions sometimes waiting forever on a permission prompt, ignoring a model switch, or replacing the permission mode you picked
- Remote Control: Fixed sessions ending after one refused request on a computer whose clock is ahead, and `claude remote-control` writing screen codes into log files
- Remote Control: Fixed a session keeping its old name when you rename it while the terminal or VS Code is closed
- Windows: Fixed garbled command output in Japanese, Chinese and Korean, and slow downloads and zip commands in PowerShell
- Windows: Fixed subagents and workflows failing when your computer wakes from sleep
- Improved startup: the prompt can now appear up to 2 seconds sooner
- Improved screen reader mode: MCP questions and forms, tabs and `/diff` now say what's selected, and Ctrl+C clears the text field in prompts
- Improved screen reader mode: Up and Down move through the `/` and `@` suggestions, and Enter runs a command only if you arrow to it or type its full name
- Improved automatic session titles: they now name the goal of the work
- Improved costs behind an `ANTHROPIC_BASE_URL` proxy: status lines of subagents now use far fewer tokens
- Changed plan mode: Claude now decides whether to use Explore and Plan agents, and suggests plan mode only when the right approach is unclear
- Changed what happens after Claude asks you a question: other actions that it had planned in the same reply no longer run, and Claude decides again with your answer
- Changed auto memory: Claude can again act on a go-ahead that you asked it to remember, such as "always push after you commit", without asking each time
- Changed `/release-notes` to `/changelog`, which shows what's new since your last update and can be searched; the old name still works
- Changed `claude login` and `claude logout` to point you to `claude auth login` and `claude auth logout`, instead of starting a session
- Changed auto mode to ignore approvals from hooks of skills, commands and agents; hooks in your settings and plugins can still approve
- Changed auto mode to check sandboxed Bash commands like any other: `sandbox.autoAllowBashIfSandboxed` no longer approves them, and an ask rule on all of `Bash` asks for them too
- Changed `/model` on Bedrock and Vertex to also list versions older than one pinned with a setting such as `ANTHROPIC_DEFAULT_OPUS_MODEL`; use `modelPicker` to set your own list
- Changed macOS managed preferences profiles: `cleanupPeriodDays` and `desktopSessionCleanupPeriodDays` under `Settings` are ignored again, as before 2.1.341. Set them outside `Settings`
- Changed computer use on macOS: when you type a new prompt, Claude can again use the apps that you allowed in the last 24 hours
- Changed the sandbox to look for `@anthropic-ai/sandbox-runtime` on your PATH; if Java tools lose the network, reinstall it with `--prefix ~/.npm-global`
- Changed (breaking, since 2.1.283) managed `sandbox` settings that hold an invalid value: they're no longer ignored, and can restrict commands or stop startup. `claude doctor` lists most such values
- Changed for Workforce Identity admins: before people update, register the redirect address that ends in `/gateway-sign-in/callback` with your identity provider, or they can't sign in
- Changed for Claude Desktop admins: when only `allowedWorkspaceFolders` turns the sandbox on, sandboxed commands in the Code tab can again read saved SSH and cloud logins
- Windows: Changed `claude purge` to leave data in place and exit with status 1 in a few setups, such as `~/.claude` linked to a network share; its output lists what to delete by hand
- Self-hosted runner: Added log lines and metrics on how long each step of a session's start takes, and on tool calls that a failing `PreToolUse` hook didn't check
- Self-hosted runner: Added warnings when Anthropic stops trying to start a runner for a session, and when `--exec-path` names a file that can't be run
- Self-hosted runner: Fixed sessions with `--push-outcome-on-release` losing their commits after a slow push
- Self-hosted runner: Fixed runners exiting on output that they can't handle, and taking sessions with no usable temporary folder; those with a work order now keep trying to register
- Self-hosted runner: Changed resumed sessions on a kept disk with `--push-outcome-on-release`: old copies of files can undo a teammate's work when you commit. Use a new disk for each session
- Self-hosted runner: Changed (breaking) what Claude Code passes to git. If you put your own `git` script in git's place and it blocks what it doesn't know, sessions and plugin installs can fail
- Self-hosted runner: Changed (breaking) who can edit a runner's `--base-dir` on macOS and Linux: other sandboxed sessions must start in it, or allow it in user or managed settings
- Self-hosted runner: Changed (breaking) runners with `--hooks-dir`: the runner or a session can now fail to start if that folder hangs or errors for 60 seconds
- Self-hosted runner: Changed (breaking, in 2.1.283) a wrapper's `--system-prompt` or `--append-system-prompt` text to add to the server's prompt. To replace it, use the flag's `-file` form
- Self-hosted runner: Changed (breaking, since 2.1.283) Anthropic-managed git behind a proxy that inspects TLS: set `GIT_SSL_CAINFO` to its CA file, since `GIT_SSL_NO_VERIFY` may no longer be enough
- Self-hosted runner: Changed `--push-outcome-on-release`: a slow push can hold its session for up to 15 minutes. Give a runner at least 110 seconds to stop
- Self-hosted runner: Changed on-demand runners: they keep trying to register, and `/healthz` doesn't answer meanwhile. Give a liveness probe two minutes or more
- Self-hosted runner: Changed background hooks in the host's `settings.json` to run even if a project lists the same hook; list it in one place, or it can run twice
- Self-hosted runner: Changed log lines that your alerts may match: look for `account workload drained` when a runner exits, and for `RefreshToken call:` and `IssueSessionToken call:`
- [VSCode] Added tools that let Claude see your recent terminal commands with their output, and list your open tabs; permission rules can make each ask, or turn it off
- [VSCode] Fixed pressing Enter twice, after typing a message under a permission prompt, approving the request
- [VSCode] Fixed the session list starting your MCP servers and running your session hooks each time a window opens
- [VSCode] Fixed the window freezing when Claude reads part of a very large file
- [VSCode] Fixed `/model` typed in the Claude panel not saving the model for new chats
- [VSCode] Fixed the model picker on Bedrock, Vertex and Foundry leaving you on a model that your account can't use
- [VSCode] Fixed a chat taking the keyboard from the file or chat you type in when its permission prompt closes by itself
- [VSCode] Fixed sign-in to your company's organization being refused while you're signed in to another one, and an MCP server's "Reopen sign-in page" leading to a dead page
- [VSCode] Improved CPU use while Claude replies, and how fast long, compacted sessions open
- [VSCode] Improved permission prompts and questions in a short chat panel: No and Submit are less often out of view
- [Claude Code on the web] Added a message box to a running subagent's panel in most new cloud and Remote Control sessions (Remote Control needs Claude Code v2.1.339 or later)
- [Claude Code on the web] Added a "Retry on any runner" option for admins when a queued session in a self-hosted environment is being kept off runners that already failed it
- [Claude Code on the web] Fixed Add repository in a cloud session showing nothing in the side panel while Claude is working; the repository you pick now appears there right away
- [Claude Code on the web] Improved /autocompact: the size you set is now saved for most of your later cloud sessions on the same model (in a terminal or VS Code, this needs v2.1.340 or later)
- [Claude Code on the web] Improved one-time, Run now and API-triggered scheduled task runs: most that hit a temporary problem while starting are now retried instead of failing
- [Claude Code on the web] Improved the card shown when Claude can't access a repository you want in a cloud session: it can now name it, and "See how to fix" opens a check of your GitHub access
- [Claude Code on the web] Improved the message when repositories or branches can't load because your GitHub email is unverified: it now links to GitHub's email settings
- [Remote Control] Added the Fast mode switch to the model menu at claude.ai/code, shown in sessions where fast mode is available (requires Claude Code v2.1.340 or later)
- [Claude Tag] Changed Claude Tag in Slack from beta to generally available on Team and Enterprise plans

#### 2.1.341

- Added `customHeadersHelper`, a setting for a command that adds HTTP headers to model requests, for gateways that need a short-lived token
- Fixed sessions starting in auto mode when `"defaultMode": "default"` is at the top level of your managed or user settings; they now start in manual mode
- Fixed plugins and skills from your claude.ai account not syncing when `DISABLE_TELEMETRY` or `DO_NOT_TRACK` is set, or when your editor's telemetry is off in VS Code
- Fixed remote MCP servers asking you to sign in again after several sessions used them at once, and your answer to a server's question sometimes being lost
- Fixed images sometimes being dropped from the conversation
- Fixed compaction failing in conversations with many large images, and some turns that read many large files ending with "Autocompact is thrashing"
- Fixed scheduled tasks sometimes running in several sessions at once, or not running in a background session that was restarted
- Fixed background sessions sometimes repeating their first prompt or a tool call after a restart
- Fixed background sessions on macOS losing their sign-in and network access after you log out of your Mac; they now restart the next time you open `claude agents`
- Fixed auto mode denying some actions on models such as Sonnet 5.5 and Haiku 5.5; its notice about billed safety checks now waits for your answer
- Fixed "Always allow" rules being asked for again after you accept a plan in the desktop app or an IDE
- Fixed resumed sessions sometimes missing earlier messages in `claude -p`, and refusing edits to files that hadn't changed
- Fixed `claude -p` printing a blank line, instead of the error, when a built-in command such as `/compact` fails
- Fixed `/model` and `/fast` sometimes saying that fast mode is on when it isn't
- Fixed memory growing by a gigabyte or more when Claude edits large files many times in one turn, in the desktop app, VS Code and `claude -p`
- Fixed Claude working outside its worktree after you rewind or edit a message in the desktop app
- Fixed Claude's `pkill` commands on macOS sometimes ending other sessions in the desktop app
- Fixed `claude doctor`, `claude update`, `/status` and plugin installs hanging for up to 10 minutes when npm or git doesn't respond
- Fixed freezes when you expand a very large diff, import another agent's settings with thousands of MCP servers, or change thousands of files that a `FileChanged` hook watches
- Fixed finished subagents not getting your messages after you move a session to the background
- Fixed the agents view forgetting your `/model`, `/effort` and `/fast` choices for new sessions after an update
- Fixed failed Xcode, Swift and Android Gradle test runs not being marked as failed when their output was piped through another command
- Fixed Claude Code sometimes undoing another program's edit to `settings.json`, and deleting mistyped permission rules before it could warn you about them
- Fixed MDM and `managed-settings.json` rules, except `cleanupPeriodDays`, being ignored when server settings hold nothing valid; they can now stop startup (`sandbox.failIfUnavailable`)
- Fixed settings in a macOS managed preferences profile being ignored when they're under a `Settings` key; a `cleanupPeriodDays` there now deletes older conversations
- Fixed Vertex requests being refused since 2.1.340 when your credential file names your own token service; if they still are, set `CLAUDE_CODE_GOOGLE_CREDENTIAL_HOSTS` to its host in the environment
- Fixed Bedrock requests failing in the desktop app on networks that need a proxy, when your AWS profile assumes a role
- Fixed `claude --teleport` not accepting session links, and `/teleport` asking you to sign in again when it didn't need to
- Fixed `/code-review` not following a repository's REVIEW.md in cloud sessions
- Fixed cloud sessions sometimes leaving a message unanswered, ignoring Stop, or bringing back a message that a rewind had removed
- Fixed Claude in Chrome switching to another session's browser, and saying that no browser is connected when the connection had stopped answering
- Fixed the terminal being left unusable when `claude attach` is killed, and the keyboard staying stuck after another program exits; pressing Enter now brings it back
- Fixed words like "down" or "escape" acting as keys in menus and questions when you type quickly or dictate
- Fixed fullscreen mode sometimes not copying the text you selected, and not following new output after you scroll to the bottom
- Fixed missing items in very long lists, tables inside lists showing as plain text, and Hindi, Bengali and similar text being cut at the right edge of the window
- Remote Control: Fixed the connection ending after one refused request, and Claude starting again by itself after you press Stop all tasks
- Remote Control: Fixed session titles changing after a reconnect, and new names not reaching VS Code or the Claude apps
- Remote Control: Fixed phones and the web not telling you when a safeguard switched the conversation to another model
- Windows: Fixed commands that Claude runs continuing after you quit the app, and background commands after you rewind
- Windows: Fixed folders that you trusted in VS Code being asked about again in a terminal, and the other way round
- Improved compaction speed: `/compact`, auto-compact and `/rewind` now write the summary directly, without a draft first
- Improved how quickly plugins load when you have many, especially on Windows
- Improved the agents view: while it's open, agents that have finished usually stay ready for up to 4 hours instead of one
- Improved plan approval: if you start typing while "Yes" is selected, your words now go to Claude as feedback
- Improved Linux and WSL: Claude Code now says why when the sandbox can't start
- Improved cloud sessions: Claude can now tell when your network settings blocked a site, so it's less likely to try other sites
- Improved managed settings: turning auto mode off for your organization now also applies to running sessions, soon after they next enter auto mode
- Changed sandboxed commands to no longer read saved SSH, cloud and similar logins by default; allow one with `sandbox.filesystem.allowRead`, or all with `sandbox.credentials.preset` set to `"none"`
- Changed for Claude Desktop admins: hiding saved logins is paused in Desktop, except with telemetry off, or on third-party providers where Claude Code's own settings turn on the sandbox
- Changed for Claude Desktop admins: to keep access, set `sandbox.credentials.preset` to `"none"` in managed settings; without `parentSettingsBehavior: "merge"`, any setting there turns the sandbox off
- Changed demo mode (`IS_DEMO`) and background sessions to ask for folder trust; to skip it, set `projects["<path>"].hasTrustDialogAccepted` to `true` in `~/.claude.json` (use `/` in Windows paths)
- Changed Claude to ask before it uses a worktree of another repository, such as a submodule, that you haven't trusted
- Changed `claude -p` to stop before continuing another account's or API key's session (rolling out). `--allow-account-switch` or `CLAUDE_CODE_DISABLE_ACCOUNT_DIALOG=1` lets it continue
- Changed auto mode to tell Claude to stop only the programs it started, unless you ask it to stop another
- Changed claude.ai connectors that your organization limits: tools without a setting of their own now ask before every use
- Changed how MCP sign-in picks its local port: if your provider accepts only one port, set it with `--callback-port`
- Changed the "You should know" plugin to show notes less often
- Changed key hints in dialogs to lower case, such as `enter to confirm`; update any scripts that look for the old text
- Gateway: Changed the gateway to start with a warning, instead of not starting, when a `desktop` setting is one that Claude Desktop has removed
- Windows: Changed Bash to refuse most commands whose backslashes a `PreToolUse` hook doubled. Remove such a hook: since 2.1.340 it isn't needed, and it can make `rm` delete the wrong files
- Windows: Changed Bash commands to ask before they write, move or delete shortcuts (`.lnk`) and system files
- Self-hosted runner: Added `--health-host 127.0.0.1`, a `/readyz` page on the orchestrator, and metrics for refused model requests and for how sessions are released
- Self-hosted runner: Added startup warnings for hooks that can't run and host config that can't be read
- Self-hosted runner: Fixed sessions failing to start when Anthropic's API asked the runner to wait, when their tool lists were very long, and after some failed or leftover git fetches
- Self-hosted runner: Fixed all sessions ending when the runner ran out of open files, and sessions left running after the runner had an internal error
- Self-hosted runner: Fixed sessions' worktrees being deleted when the server or a proxy refused the session, and sessions picking up another conversation
- Self-hosted runner: Fixed the runner not exiting while a program that a post-session hook started still runs, and ignoring time limits and shutdowns when a hook prints without end
- Self-hosted runner: Changed the git commands that start a session; a `git` wrapper must allow new ones, such as `symbolic-ref`, `for-each-ref`, `version` and fetches into `refs/worktree/`
- Self-hosted runner: Changed how sessions with very long tool lists start: a wrapper script must pass on `--session-args-file`, `--sdk-url` and `CLAUDE_CONFIG_DIR`, and start this version or newer
- [VSCode] Fixed text in the message box being lost when a session reopens after a window reload, or when the Claude tab moves to another window
- [VSCode] Fixed chats and session history going missing when the open folder is the top of a Windows network share
- [VSCode] Fixed chats not starting on Amazon Bedrock when the AWS sign-in takes longer than a minute; its link and code now show while you wait
- [VSCode] Fixed pasted text over 50,000 characters being refused: up to about 150 KB is now attached
- [VSCode] Fixed "Something went wrong" errors when another extension or a page translator changes the chat's text
- [VSCode] Fixed new sessions starting at Extra high effort after you moved the effort slider up to Max
- [VSCode] Fixed `@terminal` mentions sending another terminal's output, or none
- [VSCode] Fixed links that open Claude Code cutting off or garbling their prompt
- [VSCode] Fixed Claude in the terminal not knowing which file is open until you click in it
- [VSCode] Fixed Claude continuing to run after you archive an idle chat from Session history
- [VSCode] Improved the speed of long chats, and of session history with many sessions
- [VSCode] Changed permission prompts and questions to leave the keyboard in the message box, so you can keep typing when one appears
- [VSCode] Changed chats to start only in folders that you trust, including your home folder
- [Claude Code on the web] Added automatic resuming of subagents after a cloud session restarts; you can still answer their permission prompts
- [Claude Code on the web] Fixed recurring scheduled tasks sometimes being skipped when their session couldn't start, and showing as finished while subagents were still working
- [Claude Code on the web] Fixed the working indicator and Stop button disappearing after you set a goal with `/goal`
- [Claude Code on the web] Improved the error when a session can't start in a self-hosted environment: it can now say that the repository couldn't be prepared or the branch or tag couldn't be found
- [Remote Control] Added "Compare against" to a session's Changes pane at claude.ai/code, to compare its pushed commits with another GitHub branch
- [Remote Control] Improved choosing where a new session starts at claude.ai/code: you now pick a computer first, then one of its folders
- [Claude Tag] Added a read-only level for github.com repositories in admin settings, so Claude can read a repository from Slack but can't push or comment
- [Code Review] Fixed placeholder names in angle brackets, such as an ID in a URL path, sometimes missing from review comments on GitHub

#### 2.1.340

- Added `lockedEffortLevel` to managed settings, so admins can lock the effort level for their organization
- Added Google sign-in in `/login` for organizations that use Vertex AI and are managed in Anthropic's Enterprise Admin Console; it's used instead of your own gcloud credentials
- Added warnings when a plugin that your organization set up can't be installed, and when `claude -p` can't save its transcript
- Gateway: Added `managed.require_loaded_settings`, which refuses requests from people whose Claude Code hasn't loaded your organization's settings
- Gateway: Added sign-ins, and each request's IP address and user agent, to the audit events
- Gateway: Added startup warnings for four settings that Claude Desktop stops accepting on December 17, 2026, such as `chatTabEnabled`
- Fixed Claude Code crashing in Intel (x64) Linux containers on Macs with Apple silicon
- Fixed messages sometimes missing from a resumed conversation after Claude Code was killed in the middle of a response
- Fixed Claude Code hanging when git doesn't respond, such as when you quit, resume a session or use a worktree
- Fixed pasted text being lost when you paste twice in quick succession, and some garbled non-English characters
- Fixed a message you type at startup being taken as your answer to the question about Remote Control
- Fixed computer use not being available after you sign in until you restart Claude Code
- Fixed Code Mode sometimes closing questions and permission prompts before you could answer, and holding back your messages while a background agent was busy
- Fixed Code Mode stopping when it took over 20 seconds to read or edit a file; it now waits up to 5 minutes
- Fixed long waits with nothing on screen after an API error when telemetry is turned off
- Fixed auto mode refusing many actions that one of your hooks had changed
- Fixed MCP tools staying unavailable after a slow reply from a remote server, calls hanging after a bad reply, and results with many images being cut short
- Fixed HTTP hooks at `localhost` being refused on some computers, and SessionStart hooks' output not reaching Claude after you edit an earlier message in the desktop app
- Fixed artifacts that couldn't be published after `/clear`, a rewind or a fork, couldn't be opened after switching accounts, or were wrongly reported as missing
- Fixed `pkill` and `kill` commands that Claude runs sometimes crashing the desktop app or ending their own session
- Fixed Claude being told, in side chats and forks in the desktop app, that running background commands had stopped
- Fixed `/goal clear` doing nothing in the desktop app while Claude is working
- Fixed a `grep` or `diff` that was killed being reported as "No matches found" or "Files differ"
- Fixed pressing Esc in a cloud session sometimes stopping background agents too
- Fixed messages to a running subagent being refused in organizations that turn on the security-guidance plugin
- Fixed some plugins being turned off by an update (regression in 2.1.339)
- Fixed `claude respawn --all` repeating shell commands that had already run, and leaving finished background sessions on the old version after an update
- Fixed Ctrl+C and Ctrl+D doing nothing at some prompts, such as the ones about Chrome and Remote Control
- Fixed a mistyped `maxEffortLevel` or `forceLoginMethod` in managed settings being ignored without a warning
- Fixed `/logout` not being available on Bedrock, Vertex and Foundry in organizations managed in Anthropic's Enterprise Admin Console
- Fixed Claude Code crashing when `~/.claude.json` contains an invalid value
- Fixed Claude Code not starting when `NODE_OPTIONS` has `--inspect` in it
- Fixed workflows sometimes stopping with a "bad file descriptor" error
- Fixed a freeze when a long file or notebook cell is shown in a very narrow window
- Fixed descriptions of running commands not showing in Hindi, Thai and some other languages
- Remote Control: Fixed messages being lost when Claude Code closed or restarted before Claude had read them
- Windows: Fixed tools of local Python MCP servers hanging when they start another program, such as Git
- Windows: Fixed commands that hang or keep running after you stop them, on an unreachable network drive or over SSH
- Improved the speed of diffs for small edits in very large files
- Improved cloud scheduled tasks: if nobody answers when Claude asks to open a web page, it now searches for the page instead
- Windows: Improved memory use, by about a quarter for each session, and how quickly hooks start on Bedrock, Vertex and Foundry
- Changed accept edits mode to ask before every `mv`; headless, background and scheduled runs in that mode now need an allow rule such as `Bash(mv *)`
- Changed auto mode to block browser and simulator actions from MCP servers, such as Playwright clicks, when its safety check flags them, even if a rule allows them
- Changed computer use on macOS 15 or later to work in the background, so you can keep using your Mac; to go back, change "How Claude uses the apps you allow" in `/config`
- Changed Claude Code to usually stop when a Team or Enterprise login expires, instead of continuing on a saved Console sign-in
- Changed Remote Control to stop when the computer signs in to a different account, and in the desktop app to start without earlier messages that belong to another account
- Changed plugins from third-party marketplaces: most edits to a plugin's marketplace listing now reach you only with a new version or a reinstall
- Changed plugin downloads to fail when git can't apply an address rewrite (`insteadOf`) from your git template
- Changed skills, commands, and agents from a project or plugin to not load if the frontmatter at the top of their file is over 64 KB; `/status` names the file
- Changed Esc to also cancel a workflow that you asked to resume while Claude was working
- Changed the "You should know" plugin to ask why you dismissed a note only about one time in five
- Windows: Changed how Bash commands treat backslashes, to match Git Bash; check skills and instructions for commands with two backslashes in a row
- Self-hosted runner: Changed (breaking) sessions to use the cloud provider and sign-in command in `managed-settings.json`, on your cloud bill; before you update, delete any there that you don't want
- Self-hosted runner: Changed the orchestrator to delete the files it wrote to `--debug-dir` when it exits
- [VSCode] Fixed typed text being lost and clicks being ignored in the chat panel, and keyboard shortcuts acting on the open file after you answer a prompt
- [VSCode] Fixed the session list showing deleted sessions, and sometimes failing to load Web sessions
- [VSCode] Fixed suggested tasks starting in your default mode instead of the one their session uses
- [VSCode] Improved memory use, mostly in long sessions, and fixed a short freeze when a very long session opens
- [VSCode] Improved how quickly Claude Code first starts after you install the extension, on macOS 14 or later
- [VSCode] Improved the start screen in the new look: recent sessions now show which one needs your input
- [Claude Code on the web] Added live output for more commands in some cloud sessions, so you can follow them while they run
- [Claude Code on the web] Fixed Claude sometimes starting again just after you press Stop in a cloud session
- [Claude Code on the web] Fixed scheduled tasks for draft pull requests often not running, and one-time tasks missing from the Scheduled tasks page while they run
- [Claude Code on the web] Fixed the full output of long commands, and files in sessions without a repository, often not opening
- [Claude Code on the web] Fixed `/output-style` being refused in cloud and Remote Control sessions
- [Claude Code on the web] Improved files you have open: they now usually update while Claude edits them, not only when it finishes
- [Claude Code on the web] Improved cloud sessions to accept more images in one message
- [Claude Code on the web] Improved scheduled tasks that can't run because GitHub isn't connected: their page now usually says so
- [Claude Code on the web] Changed archiving an idle cloud session to usually skip the confirmation when background tasks are running; archiving can stop them
- [Remote Control] Fixed sessions seeming stuck while they wait for an answer that you can only give on your computer; they now say so (requires Claude Code v2.1.326 or later)
- [Remote Control] Fixed Open in Terminal and `/teleport` sometimes giving you a command that opens an empty session
- [Remote Control] Fixed claude.ai/code showing a cost of $0.00 for terminal sessions, and hiding unchanged lines with no way to show them
- [Claude Tag] Added a record in the Compliance API, on Enterprise plans and with Slack IDs, when Claude is first added to or used in a Slack channel
- [Claude Tag] Fixed an environment's setup script running again for most new Slack threads, so Claude can often start sooner
- [Claude Tag] Fixed Claude sometimes being unable to use a channel's GitHub repositories when the environment has limited network access

#### 2.1.339

- Added Haiku 5.5 to `/model` on Bedrock, Vertex and Foundry
- Added a prompt in the terminal before a conversation continues on a different account or organization than it started on, with options to exit, change login or continue in a copy
- Added a "don't ask again" choice to the "This session belongs to another account" dialog, and `CLAUDE_CODE_DISABLE_ACCOUNT_DIALOG=1` to turn the dialog off (anthropics/claude-code#113656)
- Added Remote Control, `/background` and `/fork` to Code Mode
- Added View live output to running commands in Remote Control sessions
- Added a warning that auto mode's built-in safety check is ending, in sessions that connect to Anthropic directly or through a gateway and don't get the server-side check that replaces it
- Added a warning about what will change for hooks that edit tool input after auto mode's built-in safety check ends, for sessions that connect to Anthropic directly or through a gateway
- Mods: Added messages, tools and a `from` option to `$.model.complete` and `$.model.stream`; `from` continues a conversation from its cached prefix
- Self-hosted runner: Added a startup warning when the host config can't be copied; fix the cause before you next update
- Fixed worktrees being removed although work had just been saved in them, a workflow was running in them, or the session was launched in them
- Fixed Edit rewriting every line ending in files that mix CRLF and LF
- Fixed a partly shown reply disappearing when the connection drops and Claude can't finish it
- Fixed the first message after a pause, or after resuming a session, occasionally being sent twice and counted twice toward usage
- Fixed `/btw` after a break making your next message pay for the whole conversation again; it now follows `promptCacheTtl`, not `subagentPromptCacheTtl`
- Fixed recurring scheduled tasks skipping a run after a resume or restart, and firing extra times on `*/11` and `*/55` minute schedules
- Fixed conversations not being saved on encrypted Linux home folders when the project path is long
- Fixed text that you paste, dictate or type in Japanese, Chinese or Korean at a permission prompt being lost: it now goes to your message
- Fixed Ctrl+C and Ctrl+D doing nothing at permission prompts, in MCP server forms and in `claude setup-token`: pressed twice, they now cancel or exit
- Fixed more menus, lists and forms ignoring keys and clicks just after they open, and background sessions on Windows doing the same
- Fixed a multi-line paste being sent line by line when a slow connection interrupts it
- Fixed Page Up skipping messages in a fullscreen session reopened after a compaction
- Fixed the mouse wheel scrolling lists and panels that the pointer isn't over in fullscreen
- Fixed a middle click pasting twice in fullscreen in the VS Code and JetBrains terminals on Linux
- Fixed Ctrl+B not moving a command to the background when pressed in the command's first seconds
- Fixed usage limit warnings that came too early on phones, and that never came in the terminal for Team and Enterprise members whose usage credits won't cover them
- Fixed numeric environment variables dropping a unit: `64k` now means 64000, and durations like `60s` are ignored instead of read as 60
- Fixed `~` not being expanded in some flags written with `=`, such as `--settings=~/settings.json` and `--debug-file=~/debug.log`
- Fixed `/add-dir`, `/cd` and `/export` not accepting a quoted or dragged-in path
- Fixed `CLAUDE.md` imports of Markdown files not loading when a comma or period follows, and `@agent-name` mentions being ignored when a period follows
- Fixed the external editor not opening on macOS and Linux when `$EDITOR` or `$VISUAL` contains quotes
- Fixed MCP prompt commands splitting quoted arguments, and Claude not seeing images in failed MCP tool results
- Fixed artifact updates being refused when Claude sent edits to the page together with its other files
- Fixed `/code-review` showing "Invalid tool parameters" instead of accepting its findings when one had a label that was too long
- Fixed Stop hooks receiving an earlier turn's reply in `last_assistant_message` when a turn ended with no text
- Fixed Claude not being told when a message it sent to another session on the same computer was lost because that session ended before reading it
- Fixed the desktop app's automatic "continue" after a restart, sleep or a usage limit showing as your own message on phones and claude.ai with Remote Control on
- Fixed Claude starting a reply by itself after you press Stop all tasks in a cloud session
- Remote Control: Fixed Changes and Create PR using the default branch instead of the branch the session's worktree was made from
- Remote Control: Fixed answers picked on a question card being lost when you typed the last answer as a message
- Remote Control: Fixed the goal set with `/goal` not showing when you follow a session on claude.ai/code
- Windows: Fixed `.claude.json` being replaced with default settings when it was online-only in a cloud drive and could not be read
- Windows: Fixed worktrees being refused in VS Code; they now use the main checkout's trust, auto memory and MCP servers, so servers you added in a worktree must be added again
- Fixed `claude --bg` crashing on Windows when stdin is a named pipe that nothing has connected to; `-p` now warns there, and stream-json input exits with an error
- Self-hosted runner: Fixed running sessions ending when tokens couldn't be renewed for a few minutes, and sessions failing to start on SHA-256 git repositories
- Reverted the 2.1.337 fix for repeated refused requests in cloud sessions at a usage limit, because it could make Claude start again after you pressed Stop
- Improved subagent launches: Claude is now less likely to pick a costlier model than your session's without being asked
- Improved memory use, especially in folders with very many files, such as a home folder
- Improved Claude's multiple-choice questions: type on any option to answer in your own words, and Esc moves what you typed to the prompt
- Improved switching to auto mode during a reply when connected to Anthropic directly: fewer of its remaining edits and commands ask for approval
- Improved recovery on Vertex and Foundry when a server error cuts off a response: `claude -p` and subagents now wait between retries and retry up to the retry limit
- Changed the binaries for every platform to be compiled ahead of time; they ignore `BUN_INSPECT` and most `BUN_OPTIONS` flags, and on Linux and macOS need a stack limit of at least 540 KB
- Linux: Changed what Claude Code needs to start: it may fail to start with `vm.overcommit_memory=2`, at some `ulimit -d` values under 7 GB, or as x64 under Rosetta with its cache on
- Changed permission prompts and questions to wait while you have an unsent message: send, clear or stash it (Ctrl+S) to answer
- Changed Remote Control to ask in the terminal before it turns on by default; admins can still turn it on with `remoteControlAtStartup` in MDM or `managed-settings.json`
- Changed how `disableRemoteControl` is read: to get Remote Control back where it's now off, remove `disableRemoteControl: true` from your settings files
- Changed auto mode to ask you in more cases, instead of refusing, when its safety check can't run: about actions, and about new hosts that sandboxed commands try to reach
- Changed edits to a plugin loaded from a local marketplace folder to ask first in default and accept edits modes
- Changed `/plugin install <name>@<marketplace>` to install at user scope right away when you type it, instead of opening the details screen
- Changed open sessions to load newly installed plugins on their own, instead of asking or waiting for `/reload-plugins`
- Changed resuming a Code Mode session where Code Mode is off: it usually moves to the ordinary tools for good instead of being refused
- Changed how HTTP hooks are sent behind a company proxy with the Bash sandbox on; list each hook's host in `sandbox.network.allowedDomains`
- Changed the question about your organization's managed settings at startup to open on "No, exit Claude Code"
- macOS: Changed computer use to require macOS 14 or later, and to refuse apps on the Claude desktop app's denied apps list
- Windows: Changed Claude Code's temp paths to long names where `%TEMP%` has a short (8.3) name; hooks and permission rules that name the short path should name the long one too
- Mods: Changed a mod's own code to run without a JIT, so heavy computation takes longer
- Self-hosted runner: Changed (breaking) `--trust-workspace false`: before you update, put the allow rules, folders (full paths), sandbox hosts and model that sessions need in the host's `settings.json`
- Self-hosted runner: Changed (breaking) how config mounted read-only from a Kubernetes ConfigMap or Secret is read: review its settings, rules, hooks and `env` before you update
- Self-hosted runner: Changed Kubernetes-mounted config: hook scripts need `defaultMode: 0755`, and a step that links or copies the config into sessions should add only the files that are absent
- Self-hosted runner: Changed how HTTP hooks are sent with `--proxy-authorization-*` and the Bash sandbox on; list each hook's host in `sandbox.network.allowedDomains`
- Self-hosted runner: Changed which variables a wrapper script must pass on: a fixed list now needs `SESSION_INGRESS_URL`, `CLAUDE_RUNNER_API_BASE_URL` and `CLAUDE_CODE_RUNNER_FORWARDER_ORIGIN`
- Removed auto mode's one-time question before its first read outside the working directories; `permissions.blockReadsOutsideWorkingDirectories` still blocks such reads
- Removed option previews and the "Chat about this" row from Claude's questions in the terminal
- [VSCode] Changed new installs to start in the panel's new look; to go back, turn off `claudeCode.newLook` in the settings
- [VSCode] Added suggested tasks in the new look: Claude can suggest a follow-up, and one click starts it in a new session
- [VSCode] Added Find to the chat in the new look, with Ctrl+F (Cmd+F on macOS)
- [VSCode] Added a way for Claude to rename its session in the new look, when you ask or when the topic has clearly changed
- [VSCode] Added forms to the new look for answering MCP servers that ask for your input
- [VSCode] Added commands to the new look that switch to the next or previous session, and go to your next or previous prompt
- [VSCode] Fixed most cases of Claude's edit missing from an open file, or lost at the next save, when you type in the file while Claude asks to edit it
- [VSCode] Fixed both sides of a merge conflict being lost from the file when Claude reads it while VS Code's merge editor is open
- [VSCode] Fixed losing queued messages when the window reloads (they come back unsent), answers you'd begun when you switch sessions, and Claude's unfinished reply when you close its tab
- [VSCode] Fixed queued messages being lost when Claude Code stops unexpectedly, and messages staying unsent after you trust a folder
- [VSCode] Fixed a message being lost when you stopped it while a `UserPromptSubmit` hook was running
- [VSCode] Fixed chat tabs not coming back when the window reloads after a lost remote connection or a crash: a notification now offers to reopen them
- [VSCode] Fixed most cases of Claude Code not starting when another extension uses the same command names
- [VSCode] Fixed open chats failing after an update removed the version that the window was running
- [VSCode] Fixed an error in one permission prompt or dialog making the whole chat panel unusable until a reload
- [VSCode] Fixed typed text being lost or landing in the editor after picking a model or mode, closing the session history or opening Claude's side bar in a new window
- [VSCode] Fixed most cases of Claude's proposed edit taking the keyboard from the file you're typing in
- [VSCode] Fixed permission prompts ignoring clicks in their first half second, and losing words typed on them when you chose Yes or pressed Esc
- [VSCode] Fixed a permission request showing beside another session's diff or plan
- [VSCode] Fixed proposed diffs: accepting one change also marked others with the same text as accepted, and, in the new look, closing the tab declined the edit
- [VSCode] Fixed replies in remote windows (SSH, WSL, dev containers) appearing only once complete; they now show as Claude writes
- [VSCode] Fixed `localhost` links in remote windows opening the port of your own computer instead of the forwarded one
- [VSCode] Fixed sessions missing from the session list: those that Claude moved into a worktree, and those that only got messages from other sessions
- [VSCode] Fixed Rewind listing only the latest prompts in long sessions, and Fork and Rewind dropping a prompt's images and files
- [VSCode] Fixed cloud sessions having no Cancel button while they load, and not showing a question that waits for your answer when you open them
- [VSCode] Fixed Remote Control ending when the window reloads, and finished replies showing as still working for a few seconds while it's on
- [VSCode] Fixed file links in replies opening the same-named file of another workspace folder, or saying a file was moved or deleted when it's in an agent's worktree
- [VSCode] Fixed background agents that keep running after `/clear` filling the new chat with their steps and missing from the agent map
- [VSCode] Fixed spreadsheet cells pasting as a picture, attached `.jsonl`, `.tf` and other text files being refused, and attached CSV files from Excel on Windows losing accented letters
- [VSCode] Fixed the @ file menu missing files in other workspace folders, and missing files and folders when ripgrep is not installed
- [VSCode] Fixed voice dictation stopping right after a slow press of the microphone, and losing your words if you stopped while Claude Code was starting
- [VSCode] Fixed dictation tools and Shift+Insert inserting nothing into Claude Code in the integrated terminal on Windows
- [VSCode] Fixed Shift+Tab sticking when Bypass permissions can't be switched on, and allow rules that auto mode turns off missing from the Permission rules dialog
- [VSCode] Fixed long formulas and matrices in replies showing as typed code, and numbered lists showing other numbers than Claude wrote
- [VSCode] Improved the @ file list in the new look: it now lists files outside the workspace for paths such as `@~/` and `@../`, and finds names with spaces
- [VSCode] Improved the session list in the new look: search also finds text in messages, and the menus have Delete for sessions and Archive Sessions for groups
- [VSCode] Improved startup: the message box of a new or reopened session appears sooner while other extensions are starting
- [VSCode] Improved speed when Claude edits a file and then runs a command: the command often no longer waits for the editor to look for problems
- [VSCode] Changed rewinding a session in the new look to continue in the same tab, with the later messages in an archived copy
- [VSCode] Changed the Up key in the new look to keep your draft instead of replacing it with an earlier prompt
- [VSCode] Changed the shortcut that focuses Claude to work from the terminal too. On Windows, programs in the terminal no longer receive Alt+Y
- [VSCode] Changed `/effort` without a level to open the model picker, which has the Effort slider
- [Claude Code on the web] Added Copy session ID to the session menu for cloud and Remote Control sessions
- [Claude Code on the web] Fixed some cloud sessions failing to start on repositories that use Git's SHA-256 object format
- [Claude Code on the web] Fixed some cloud sessions failing to reopen when the branch they started from had been deleted; they now start on the session's own branch if it was pushed
- [Claude Code on the web] Fixed some scheduled task runs triggered by a new pull request failing to start when the pull request couldn't yet be fetched from GitHub; the fetch is now retried
- [Claude Code on the web] Fixed the scheduled task form offering Add cloud environment in organizations that hide Anthropic-hosted environments, where saving the new environment failed
- [Claude Code on the web] Fixed Claude being unable to add a repository named .github to most running cloud sessions
- [Claude Code on the web] Improved the error when a cloud session can't clone a GitHub repository: it can now name single sign-on, an IP allow list or a missing GitHub connection as the cause
- [Remote Control] Added a folder picker for new sessions at claude.ai/code, to start in a subfolder of the one `claude remote-control` runs in (requires Claude Code v2.1.334 or later)
- [Claude Tag] Fixed members with the Claude Tag Admin permission getting "Couldn't load scheduled work" on the Activity page; they can now see, pause, resume and delete channels' scheduled tasks

#### 2.1.337

- Added `overflowY="scroll"` for a mod's pane, unbound chords in `ui.key`, a spinner for a running `Progress`, and clickable file paths in a mod's Markdown
- Added `/plugin install <git address>` in the terminal: type or paste a `git@`, `https://` or `owner/repo` address to install a plugin and use it right away
- Added picture cards for mods: in the terminal, a `Button` can hold `Box` and `Image` elements as one control
- Added `built_in` to the MCP server details that hooks receive: Claude Desktop sets it on its own servers, some of which run commands or control the computer
- Added "Run in background" for a running skill in Desktop, cloud and Remote Control sessions, except on third-party providers; `background: false` in its frontmatter keeps it in the conversation
- Fixed more cases of Claude and artifact publish prompts calling an artifact private when other people can open it
- Fixed Claude losing the git branch and status after a compaction in folders where `git status` is slow
- Fixed multi-line commands copied from Claude's replies with their left margin not running correctly when pasted in shell mode
- Fixed a long pasted `!` command running twice after pasting it again to expand it
- Fixed a freeze when a long diff with tabs or thousands of small hunks was shown with syntax highlighting off
- Fixed background sessions being restarted with "Session not responding" when they were only slow to start
- Fixed worktree sessions and subagents refusing commands that name a path or branch such as `tests/eval` or `x/source`
- Fixed `/loop` and other session-only scheduled tasks running twice after forking a session that is still open
- Self-hosted runner: Fixed a resumed session getting no branch when git refuses its pushed branch under `--push-outcome-on-release`, unless the local branch has unpushed commits
- Fixed empty Remote Control sessions staying in the session list after Claude Code was killed before the first prompt
- Fixed session names splitting Persian, Urdu or Hindi words and joined emoji at a zero-width joiner or non-joiner
- Fixed cloud and self-hosted sessions telling Claude a workflow was lost after a restart, when it could be resumed without rerunning its finished agents
- Fixed an in-process teammate's spinner showing the lead's effort, and its compaction between turns running at the lead's effort, when the teammate has its own level
- Fixed `/diff` showing "No diff content" instead of file changes when git's `color.ui` or `color.diff` is `always`
- Fixed voice dictation staying on while the external editor (Ctrl+G) was open or Claude Code was suspended (Ctrl+Z)
- Fixed launches stopping when `--allowedTools` or `--tools` held an old tool name or a bare `*`, and the resume command printed at exit being refused for some lists (regression in 2.1.333)
- Fixed cloud sessions at a usage limit sending a refused request for every new notification
- Fixed background sessions attached from Terminal.app triggering a macOS prompt to control Terminal when they send a notification
- Fixed messages being refused after `/login` to the Amazon Bedrock proxy of an organization managed in Anthropic's Enterprise Admin Console: Claude Code can now restart into the conversation
- Fixed a case of `claude auth login` losing the new sign-in after a slow token renewal
- Fixed computer use on macOS failing to type multi-line text that ends in a newline
- Fixed `/feedback`, `/bug` and `/share` staying on "Submitting report…" and losing what you typed when the report couldn't be built
- Windows: Fixed long Bash commands being cut short in Git Bash, and improved error notes and `cd` into temp folders, on Bedrock, Vertex, Foundry, gateway sign-ins, and with telemetry off
- Fixed background subagents that had stopped to wait on a Monitor watch not waking in the terminal when the watch ended
- Fixed signing in to an MCP server from VS Code, Claude Desktop or Remote Control deleting a still-working sign-in that another session had stored
- Fixed Claude Code refusing to send emails, messages and calendar invites through MCP tools when they included your email address and a link to the SEC's website
- Fixed Claude not recognizing attached files by name in cloud sessions when the name has non-English letters, such as 報告.txt
- Fixed `/feedback` ignoring clicks on its answers, offering to send a transcript that is too large, and not saying when one you chose was left out
- Fixed read-only helper processes of the IDE extensions and the desktop app showing up as sessions in `/list-agents` and `claude agents` and accepting messages that nobody read
- Fixed commands on Windows sometimes outliving Claude Code when it exits on a heavily loaded machine
- Fixed some menus, dialogs and surveys ignoring keys pressed just after they open
- Fixed messages from before a compaction disappearing in fullscreen mode after returning from the agents view, using `/tui` or resuming a session
- Fixed `/code-review` skipping some REVIEW.md rules: past 150,000 bytes, in folders with brackets or parentheses in their name, and sometimes in every folder of a large repository
- Fixed `/plugin help` closing without leaving its list of commands on screen
- Fixed clicks in fullscreen mode being ignored just after a tab, link, suggestion or agent row appears, or after you press "N more" in a list
- Fixed `/plugin tag` hanging on "Preparing the tag…" after an unexpected error, and drawing parts of its report as Markdown
- Fixed Enable, Disable and Clear authentication in `/mcp` and `/plugin` going wrong when the MCP server had changed since the screen was drawn
- Fixed `/desktop` exiting and losing the conversation when transcript saving is off; it also names the launch flags that Claude Desktop won't use
- Fixed teleporting a Remote Control session opening an empty session instead of saying that there is nothing to copy
- Fixed conversations being lost at exit when `claude` ran in a terminal opened by another Claude Code session
- Fixed read-only side chats in the desktop app's Code tab telling Claude that CLAUDE.md and rules files were no longer present
- Fixed the `/plugin` usage page leaving out a plugin's skills: it now lists them and counts their context cost as the skill listing does
- Fixed skills from MCP servers (beta) disappearing when the server rate-limited a second request for them at startup
- Fixed a background session running a turn again after a restart when the turn had been cancelled before Claude's reply began
- Fixed the Artifact tool's login error behind an LLM gateway telling people to unset the credential their session needs
- Fixed computer use on a Mac selecting all the text instead of pasting, copying or saving when a Korean, Russian or similar keyboard is on
- Fixed Ctrl+R starting a prompt history search behind an open slash-command screen while Claude is working, outside fullscreen mode
- Fixed the "Claude is waiting for your input" notification firing while a background subagent waits on its own command or monitor (anthropics/claude-code#98373)
- Fixed cloud sessions losing the messages since the last compaction when an earlier message ran again after a restart
- Fixed conversations failing on every message when the API rejected the advisor's model; the request now retries without the advisor
- Fixed newly built artifact pages that log timed entries, such as doses or feeds, saving the time the page loaded instead of the time of the entry; pages built earlier still do
- Fixed `--model default` failing on Amazon Bedrock (Mantle) in headless runs when the newest Opus model is not enabled
- Fixed the diff of an edit in cloud and `claude remote-control` sessions showing another file's changes when the file name holds brackets or a star
- Fixed missing terminal titles with `CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC` set: each takes a model request, and `CLAUDE_CODE_DISABLE_TERMINAL_TITLE` stops them (anthropics/claude-code#106307)
- Fixed Claude Code in a VS Code terminal staying disconnected from the editor after a window reload, and no longer hearing of new editor errors after a reload or `/clear`
- Fixed Ctrl+C twice exiting Claude Code from the thinking mode picker instead of closing the picker
- Fixed auto mode refusing actions in VS Code, the desktop app's Code tab and background agents when its safety check can't run: Claude now asks you to approve most of them
- Fixed missing spend limit warnings, and the missing limit in `/usage`, for people who sign in to the Claude apps gateway of an Enterprise Admin Console organization
- Fixed voice dictation falling back to English when the language setting includes a region, such as "Português (Brasil)" or "Brazilian Portuguese"
- Fixed `/plugin` not telling you when turning off computer use could not be saved
- Fixed removing a marketplace in `/plugin` turning off its plugins when the removal was refused, or uninstalling a plugin that the confirmation didn't list
- Fixed a press, typed text or pick on a mod's button, link, field or list being lost when a hook was still running and the mod redrew
- Fixed clicking a file path in a reply showing "File could not be read" after Claude had changed folder
- Fixed many cases of later messages being blocked because an earlier one in the conversation was flagged
- Fixed a crash when giving up a search in the transcript view (`ctrl+o`) that began deep in a long message
- Fixed transcript search in fullscreen mode sometimes reporting a match without scrolling to it
- Improved memory use of terminal, desktop app and VS Code sessions and of `claude -p`
- Improved auto mode on gateways, cloud providers and self-hosted runners: when its safety check is refused or may be blocked, Claude or the session's error says so and who can fix it
- Improved detection of streamed replies damaged on the way, so fewer tool calls run on incomplete input
- Improved MCP tool calls after compaction on third-party providers or with telemetry or feature flags turned off: Claude now knows which tools it had loaded and can load them again
- Improved the file shown when you click a path: it scrolls to the end, ctrl+x tab lets you scroll and close it by keyboard, and paths in replies are underlined only where it can open
- Improved mod panes: tabs keep their scroll place, tabs that don't fit are counted (`+5 more`), and PgUp and PgDn scroll while a text field has focus
- Improved plugins installed by `claude plugin install` in another terminal or by a SessionStart hook: an open session can now load them without `/reload-plugins`
- Improved key hints in many dialogs: one order and wording, and the first Ctrl+C says what a second one does
- Improved auto mode to read a short reply such as "yes" together with Claude's question in more sessions, including Remote Control and Team and Enterprise cloud sessions
- Improved the spacing and wording of permission prompts: shorter for shell commands and plan mode, with the command set apart
- Improved memory use in long fullscreen sessions where Code Mode scripts make many MCP calls
- Self-hosted runner: Changed a session re-opened with nothing to run to be released at `--release-idle-session-min` if that is sooner; a `ready_idle_sessions` metric counts such sessions
- Changed most warnings, errors and notices in the conversation to start with a ∷ mark, so they are easier to tell apart from Claude's replies
- Changed `claude plugin configure`, `claude plugin install --config` and `/plugin install` to refuse options for a plugin that your organization blocks
- Changed ← and `/background` to refuse a session that uses `CLAUDE_CODE_OAUTH_TOKEN` from your shell when your saved login belongs to another organization
- Changed number shortcuts above the prompt, such as a survey's, to ignore a digit that was pasted or recalled from history; it stays in the prompt as text
- Changed sign-in to an Enterprise Admin Console organization to keep the computer's managed allow rules and default mode, and its status line and MCP server list unless the console has its own
- Changed `claude -p` and SDK runs to end with `is_error: true` and exit 1 when auto mode could not check an action; set `CLAUDE_CODE_DISABLE_UNCHECKED_ACTIONS_ERROR=1` to opt out
- Changed `allowedMcpServers` to no longer block Claude Code's own Artifacts server; `deniedMcpServers` and your organization's Artifacts setting still do
- Changed a click that brings the terminal window to the front to also act on the tab, agent row or suggestion under the pointer, in fullscreen mode
- Changed `←` to open agent view on the first press right after you empty the prompt or move through prompt history, instead of asking for a second press
- Changed self-hosted runners to tell Anthropic's service when their host asks for another model provider, defaults to plan or accept edits mode, or bans auto mode in managed settings
- Changed dialogs to take fewer lines: text fields have no border, and the output style and theme menus are more compact
- [VSCode] Added a View button to the notification for a session that waits behind another one in the same panel
- [VSCode] Fixed the session survey losing a typed note, and thanking you for it, when sending fails
- [VSCode] Fixed many cases of permission cards, the message box, diff icons and dialogs such as MCP servers and Manage plugins ignoring a key or a click
- [VSCode] Fixed ordinary text showing as codes or marked as unusual in command output, diffs and permission cards: colors, `wsl.exe` text, line breaks and, in the new look, tabs and curly quotes
- [VSCode] Fixed typing not reaching the message box after a tab switch in a remote window and, in the new look, after closing a menu while Claude works or a quick return from Open diff
- [VSCode] Fixed saved sessions being hidden in folders you chose not to trust, and crash errors leaving out the end of the log
- [VSCode] Fixed "Loading…" staying for seconds in some sessions after moving or reloading a busy chat panel, and made the session list load sooner while VS Code starts on a busy machine
- [VSCode] Fixed parts of the panel missing in some sessions, mostly in the new look: tool rows, link tooltips, a stopped command's output and background agents' steps
- [VSCode] Fixed voice dictation leaving the microphone on after a quick stop and restart with SoX or arecord, and its button missing from the first window on some Macs
- [VSCode] Fixed Escape doing nothing in a question's "Other" field, and edit cards not saying when you changed the edit in its diff tab
- [VSCode] Fixed errors about a missing sign-in to your organization's gateway suggesting `/login`, which doesn't start it in the panel, and added "Try again" when organization settings can't load
- [VSCode] Fixed the cursor jumping to the start of an unsent message after replying to a permission prompt, clicking in the conversation, using Find or closing a dialog
- [VSCode] Fixed a chat in an editor tab sending old line numbers for a selection after an edit had moved the selected lines
- [VSCode] Fixed most cases of being signed out on Windows after reloading or closing a window or tab while the login was being renewed
- [VSCode] Fixed screen readers missing a waiting prompt when you return to its session, or a reply sent while a saved session loads, and VoiceOver leaving the panel after some links are pressed
- [VSCode] Fixed a blank chat showing while a cloud session opened from the side bar loads
- [VSCode] Fixed file searches piling up and keeping the CPU busy after typing in the @ menu when ripgrep is missing or times out
- [VSCode] Fixed diagrams with code, addresses or brackets in a label showing their source in the new look
- [VSCode] Fixed the last character of a message being lost on Windows when Enter follows a dead key, such as the quote on the US International keyboard
- [VSCode] Fixed sessions jumping to the top of the session list when you click them
- [VSCode] Improved the new look: the sessions view follows VS Code's own lists with New session and New group in its title bar, and most tool text opens in an editor only from "Open in editor"
- [VSCode] Changed proposed diffs: saving one accepts the edit with no click in it first, and its Accept and Reject icons show at once beside a Claude tab
- [VSCode] Changed permission requests to show soon after you stop using an open menu, not up to 20 seconds later, unless a screen reader is in use
- [VSCode] Changed `vscode://anthropic.claude-code/open` links to accept prompts over 5,000 characters again
- [VSCode] Changed plugin installs to ask only for required options that have no default, with no restart banner after saving them
- [VSCode] Removed the warning about reading outside the project from permission cards for reads and searches in the new look

#### 2.1.336

- Added hooks and a status line to the settings that Claude Code applies from an organization managed in Anthropic's Enterprise Admin Console, including hooks already saved in the console
- Added support for a base URL on Amazon Bedrock, Mantle, Google Cloud's Agent Platform and Microsoft Foundry connections in organizations managed in Anthropic's Enterprise Admin Console
- Added identity provider sign-in for an Amazon Bedrock proxy in Enterprise Admin Console organizations: run `/login`, once an admin has registered the `/gateway-sign-in/callback` address
- Added rows to `/status` for organizations managed in Anthropic's Enterprise Admin Console: the AWS profile they chose, and how their sign-in relates to your own `ANTHROPIC_BASE_URL`
- Added answering an in-process agent teammate's permission prompt from Remote Control
- Added search to the command lists in `/help`, and changed search fields to one line instead of a box
- Added clickable file names and labelled links in Claude Code Desktop's terminal (macOS and Linux)
- Added for mods: `$.process.open` to hold a long-lived child process, and `view.isScrolledBack` to tell when the fullscreen transcript is scrolled away from the bottom
- Added a `claude plugin validate` warning for a plugin with files in its `bin/` folder, which claude.ai refuses; `--strict` now fails on such a plugin
- Added a line that says when automatic compaction gives up
- Added the time you last opened each artifact to the Artifact tool's list, so Claude can find what you opened recently
- Added `CLAUDE_CODE_RETRY_WATCHDOG_MAX_SUBAGENT_MODEL_LIMIT_WAIT_MS` so unattended retry mode can end a subagent's wait at some usage limits instead of sleeping until they reset
- Added `BASH_DEFAULT_BACKGROUND_TIMEOUT_MS` to lengthen the default time limit of background shell commands in Agent SDK and cloud sessions, leaving foreground timeouts alone
- Added the `allowedAdminConsoleOrgUUIDs` managed setting: it applies an Enterprise Admin Console organization's settings after sign-in and, unlike `forceLoginOrgUUID`, still allows API keys and tokens
- Fixed a freeze when an edit or overwrite changed thousands of lines; very long diffs now show their line counts, and ctrl+o shows the whole diff
- Fixed exiting a worktree session hanging on a blank prompt for up to 10 minutes when git was slow or stuck
- Fixed subagents and `/clear` each waiting 30 seconds before their first request in folders where `git status` is very slow
- Fixed a delay of up to 25 seconds before tools appear from HTTP MCP servers whose change-notification stream is never acknowledged (anthropics/claude-code#91414)
- Fixed a background session repeating work after a restart: a turn you stopped with Esc, a prompt you took back with Esc, or a turn that ended on purpose, such as a `/goal` at its Stop-hook limit
- Windows: Fixed a script and the programs it ran, such as a running `rm`, going on after a Bash command was stopped
- Fixed Remote Control on a slow connection never receiving a large message, such as one with pictures, or anything sent after it
- Fixed WebFetch reporting a domain as blocked when a proxy answered the domain safety check with its own page
- Fixed a freeze of several seconds when Claude saved hundreds of artifact database documents to files
- Fixed `/plugin` showing no error when a plugin's MCP servers file can't be loaded (for example, one saved with a byte-order mark) or one of its server entries is invalid
- Fixed `claude plugin update` failing for GitHub plugins where SSH isn't set up: it now falls back to HTTPS (anthropics/claude-code#103638)
- Fixed idle Remote Control sessions moving to the top of session lists as just used when Claude Code exited
- Fixed a message stopped right after sending sometimes being lost from cloud and SDK sessions
- Remote Control: Fixed `SessionStart` hook titles not showing on claude.ai and mobile for new `claude remote-control` sessions
- Fixed errors, `/voice`, the notice by the prompt and `claude agents` wrongly suggesting `/login` in organizations managed in Anthropic's Enterprise Admin Console
- Fixed `/setup-bedrock` failing to verify a profile or key pair when `AWS_BEARER_TOKEN_BEDROCK` is set but empty
- Fixed old tool results staying in memory after `/clear`, and after compaction outside fullscreen
- Fixed first-run setup asking for a sign-in again after `claude auth login` to an organization managed in Anthropic's Enterprise Admin Console
- Fixed managed settings' OpenTelemetry metric temporality being ignored when Anthropic's Enterprise Admin Console sets the telemetry collector
- Fixed a permission prompt from an in-process teammate staying open after the teammate was stopped
- Fixed a file that is attached again in Remote Control or a cloud session overwriting a copy that Claude had edited
- Fixed a resumed conversation sometimes missing its last messages after a crash or kill in Anthropic API sessions with no feature flags loaded, such as with telemetry off
- Windows: Fixed an endless loop in Claude Desktop's Code sessions that filled up memory within hours when `%LOCALAPPDATA%\Temp\claude` is a junction or symlink (anthropics/claude-code#95489)
- Remote Control: Fixed `/btw` side questions from a connected app getting no answer until a turn had finished, such as after `--resume` or `/clear`
- Fixed a certificate error during sign-in through your organization's identity provider being reported as a network problem
- Fixed `claude plugin eval` scoring a plugin that managed settings require without loading it; the plugin now loads, or the case fails with an error
- Fixed one cause of background sessions on macOS losing folder access after updates
- Fixed a forked subagent being unable to read web pages after it loaded the `claude-api` skill
- Fixed Team and Enterprise members not being warned in the terminal when they get close to their monthly spend limit
- Fixed the usage limit message repeating each time a background agent or workflow finished while the session was at its limit
- Fixed new cloud scheduled tasks made with `/schedule` moving an hour when daylight saving starts or ends
- Fixed cloud sessions with very long histories being restarted repeatedly while they resumed
- Fixed a case where a resumed session on macOS found its scratchpad files gone
- Fixed shortened command output sometimes ending in part of a color code, such as `[38;2;105;120`, shown as text
- Fixed vim mode's ciw and ciW doing nothing on an empty prompt, so the text typed next ran as vim commands
- Fixed opening a session from the agents view changing the terminal title when `CLAUDE_CODE_DISABLE_TERMINAL_TITLE` is set
- Fixed a rare case where a session stopped answering prompts without showing an error (regression in 2.1.335)
- Fixed the status line's `used_percentage` and `remaining_percentage` to count against the auto-compact window, like `/context`; for the full window, use `total_input_tokens / context_window_size`
- Fixed `/install-github-app` putting quotation marks around its commit messages
- Windows: Fixed shell commands being refused in a folder that is a junction onto a volume with no drive letter
- Fixed Stop not ending a turn while Claude was still loading some built-in skills
- Fixed Claude Code freezing while it removes a large worktree on Windows, or one with a very large folder on macOS
- Fixed most cases of cloud sessions being stopped mid-turn while a mod's tool made many short tool calls in a row
- Fixed `/passes` and the guest pass notice showing the wrong number of used and remaining passes, and the notice appearing with none left
- Fixed `claude plugin update` saying a plugin was at the latest version when its marketplace couldn't be refreshed
- Fixed one-shot `claude -p` runs started inside a Desktop, cloud or Remote Control session waiting on a background status request before finishing
- Fixed your own mods from a marketplace URL with a query not loading in untrusted VS Code folders
- Fixed `claude -p` waiting up to 30 seconds at exit when a plugin's npm registry refuses connections or can't be resolved
- Fixed managed `OTEL_RESOURCE_INCLUDE_HOST=0` being ignored in some sessions started by the Claude desktop app
- Fixed the one-time auto-compact prompt coming back at each launch when `~/.claude.json` is read-only or reset between runs, and needing an answer in every terminal when several start together
- Fixed computer use in the desktop app often taking an extra step before Claude could ask to use an app
- Fixed `claude -p --resume` and `--continue` failing when the session's saved name in its file isn't text
- Fixed a finished tool call running again when its permission answer was repeated in a session whose transcript is over 5 MB
- Fixed messages waiting several seconds to start when a file that Claude had edited was on a slow or network drive, or was large and changed outside Claude Code
- Fixed messages and tool results missing on claude.ai and mobile in Remote Control and cloud sessions when an upload was rejected: it is now sent again in smaller parts, leaving out oversized content
- Fixed typed `/mcp__server__prompt` commands going out as plain text in headless sessions while the server was still connecting
- Fixed `/status` listing a computer's managed settings as skipped when they partly apply beside an organization's settings from Anthropic's Enterprise Admin Console
- Fixed computer use asking people to install Claude in Chrome for websites when Claude has another browser
- Fixed CLAUDE.md edits being missed by the next message after a `/btw` asked right after resuming in VS Code or Desktop
- Fixed `/plugin install`, `/plugin list` and `claude plugin list` saying that a plugin couldn't load when only part of it didn't load
- Fixed fullscreen mode sometimes needing a second click on buttons and on links that mods draw
- Fixed the `/claude-api` skill to say that a request failing the history-editing check might or might not return a 400, instead of tying it to the account's creation date
- Fixed a command continuing to run in the background after being reported as stopped when Stop or Esc came right after Send now
- Fixed `claude -p` from the sandboxed Bash tool being refused or delayed for an organization managed in Anthropic's Enterprise Admin Console whose settings run commands
- Fixed skills with `disable-model-invocation: true` being refused in the terminal when you ask for them in a message sent while Claude is working
- Fixed a plugin's hooks sometimes being dropped after `/reload-plugins`
- Fixed Claude often asking you to approve commands such as `npm install` that could not work because managed settings give the sandbox no network access
- Improved memory use in resumed terminal sessions, sessions with many MCP servers or Remote Control on, longer `claude -p` and Agent SDK sessions, compacted conversations and `/usage`
- Improved Glob speed in large repositories: a pattern that names a folder, such as `src/**/*.ts`, now searches only that folder
- Improved `/plugin` to stop offering Configure options for plugin options whose one choice is already the default, unless the plugin has command hooks
- Improved WebFetch to give up after 30 seconds with no data from a site, instead of a minute or more. Set `CLAUDE_CODE_WEBFETCH_SILENCE_MS` to change the limit (0 turns it off)
- Updated the bundled dataviz skill to mark charts drawn from made-up values as simulated on the chart itself, and to keep a bar's end label to one number
- Updated computer use on macOS to newer safety rules, so more clicks are refused and some apps are view only
- Changed Amazon Bedrock connections in AWS GovCloud with no base URL to use the FIPS endpoints, in organizations managed in Anthropic's Enterprise Admin Console
- Changed managed hooks, managed MCP servers and credential helpers to no longer get an `ANTHROPIC_BASE_URL` that an Enterprise Admin Console organization sets
- Changed Claude-drafted feedback to be offered less often for mistakes that cost you nothing
- Changed answering No at the startup `--add-dir` trust prompt to start the session without that directory in most cases instead of exiting; Esc still exits
- Changed auto mode to review more Bash and PowerShell commands
- Changed `/model` to leave out retired models, except the one in use
- Windows: Changed 2.1.335's long-command, path-hint and working-folder Bash fixes to also apply on Team, Enterprise and API keys; `disableWindowsBashCommandSplit` turns off the command split
- [VSCode] Added a "Try again" button to the sign-in screen's error box, which checks again whether Claude Code starts and who is signed in
- [VSCode] Added a "Request" control to MCP tool rows in the new look that shows what Claude asked the server
- [VSCode] Added an "Open in editor" button to the image preview in the new look, to see a screenshot at full size in an editor tab
- [VSCode] Added a "Sign in again" link to the error shown after your organization's sign-in has ended
- [VSCode] Fixed many commands on Windows continuing to run, and sometimes running twice, after a reload, extension restart, quit or closed tab in the middle of a response
- [VSCode] Fixed the sign-in screen opening for most missing or refused credentials in Enterprise Admin Console organizations with your own `ANTHROPIC_BASE_URL`
- [VSCode] Fixed long URLs and paths cut off in the plan preview, Rewind's Cancel button in the new look, and the "Folder trusted" notification, which also promised lasting trust for the home folder
- [VSCode] Fixed the prompt that asks before Claude runs notebook code closing, and refusing the run, when you click elsewhere
- [VSCode] Fixed an earlier conversation losing its saved permission mode when `/clear` was the first message after a reload
- [VSCode] Fixed Alt+K and the focus shortcut attaching no file when several folders are open
- [VSCode] Fixed Manage plugins showing a newly added MCP server as not loaded after a plugin update
- [VSCode] Fixed waiting agents pointing at the wrong permission request: all of them at one request, or a card in the agent map at a prompt that held another request
- [VSCode] Fixed the Sandbox dialog saying that every command runs in the sandbox while it is off, and the Hooks dialog saying "Saved" after a hook was removed
- [VSCode] Fixed the plan tab still saying "Ready for review" and offering comments after the plan was turned down
- [VSCode] Fixed Focus view hiding a chart that Claude drew
- [VSCode] Fixed dialogs: text typed in `/feedback` comes back after Escape or the X, Export says that compacted turns are left out, and Status no longer counts the extension's own MCP server
- [VSCode] Fixed the open file or selection missing from the next message after one that was never sent, such as in an untrusted folder or after a failed start
- [VSCode] Fixed cloud session errors staying over other sessions, and cloud sessions opening a blank tab without an error
- [VSCode] Fixed a running command's output disappearing in most cases when you stop it in the new look
- [VSCode] Fixed a closed 5-hour or weekly limit warning coming back in every new session while usage credits are off
- [VSCode] Fixed Rewind saying the code had not changed after commands or agents changed it; its warning now says that files can be deleted, and its choices read more plainly
- [VSCode] Fixed the Consumer Terms notification coming back by itself after it was closed, and appearing over the choices in the terminal that asks about the terms
- [VSCode] Fixed a queued message looking sent, and missing status messages, in a session that was refused for folder trust
- [VSCode] Fixed `vscode://anthropic.claude-code/open` links to an unknown session opening an empty session without saying so
- [VSCode] Fixed the model button and menu naming the earlier model after `/model` switched to a model ID that is not in the list
- [VSCode] Fixed dictated messages: one was lost when its tab closed within a second of Send, and one could take a later editor selection while it waited for the last words, with Escape not stopping it
- [VSCode] Fixed the panel crashing in the new look when returning to a session that waits for a permission or an answer
- [VSCode] Fixed a Claude tab after an extension restart: messages and answers were lost for several seconds after picking it, and reopening it cut off typing in a file or terminal
- [VSCode] Fixed Claude tabs staying unresponsive after adding a folder to the workspace or saving the workspace; a tab with unsent text, a queued message or side questions still needs a reload
- [VSCode] Fixed the diff tab taking the keyboard when the chat is in a tab: keys went into a proposed edit after Quick Open or a terminal toggle, and the diff opened over the file you were typing in
- [VSCode] Fixed a word typed with an input method right after closing the mode or model menu changing the mode or model, or answering a permission request, in the new look
- [VSCode] Fixed a second chat's edit of the same file declining the first chat's request, and a new edit showing old text after a reload when you had typed in the earlier diff
- [VSCode] Fixed the panel crashing when reopening a session that ends on a question without options, or when Claude sends a malformed to-do list in Focus view
- [VSCode] Fixed Claude being told that you changed an edit that you approved as it was, on lines with Unicode direction marks
- [VSCode] Fixed voice dictation showing no error for some accounts when the speech service could not be reached before you stopped
- [VSCode] Fixed a chat in an editor tab keeping a selection after an edit had replaced the selected text
- [VSCode] Fixed many faults when VS Code runs in a browser, such as Safari copies taking hidden text and, in the new look, Safari freezing at a theme change and edits to a card's command going wrong
- [VSCode] Fixed the result of `/code-review` and other skills that run in a sub-agent disappearing after a reload, and in the new look the answers of other typed commands
- [VSCode] Fixed a session left through a tab's history opening blocked as "still open somewhere else"; an idle tab that still runs it now switches back to it
- [VSCode] Fixed a chat that had failed to start keeping its error after you signed in again
- [VSCode] Fixed an empty Claude Code side bar in the first window of a new profile when VS Code's AI features are turned off
- [VSCode] Fixed a reply disappearing from the chat when the message was sent while a reopened session was still loading
- [VSCode] Fixed `/btw` using usage credits before you agreed to it after a resume
- [VSCode] Fixed the auto-compact notice staying in other open sessions after it was closed or answered in one, and limited an ignored notice to three sessions
- [VSCode] Fixed typed text being lost when an edit's diff opened over the plan tab
- [VSCode] Fixed most cases of being signed out on macOS and Linux after reloading or closing a window or tab while the login was being renewed
- [VSCode] Fixed the command permission card asking "Run outside sandbox?" when no sandbox is turned on
- [VSCode] Fixed the panel staying on its sign-in screen for members of an organization managed in Anthropic's Enterprise Admin Console that connects through its own gateway
- [VSCode] Fixed a diff opened from an edit, and Quote and Side question, ignoring clicks just after they appear, in the new look
- [VSCode] Improved tool rows in the new look: Chrome and GitHub calls say what they act on, review findings show as a list, many long failed runs show their first failure, and edits show more counts
- [VSCode] Improved the new look: permission cards ask in plain words, question cards count answers, dialogs lead with what matters, and an empty session list offers Clear filter when a filter hides it
- [VSCode] Improved agents: the agent map keeps workflow and MCP task names if a plugin draws tool rows, clocks count hours, and in the new look cards read plainer and permission prompts name the agent
- [VSCode] Improved replies in the new look: bold and code marks flash less as the first paragraph arrives, a retry after a server error says so, and arrows cover fewer group names in diagrams
- [VSCode] Improved Manage plugins: a failed marketplace add shows the source, load errors say where to look, and in the new look installed plugins have a switch and one menu and say when a server fails
- [VSCode] Improved the message box's menus: the @browser list says when it's looking for tabs and points to `/chrome`, and in the new look menus show hints, matched names and tab titles
- [VSCode] Improved the MCP dialogs: a plain command line pasted into Command is split, a claude.ai connector's sign-in says how it ends, and in the new look a server's page shows its scope and address
- [VSCode] Improved the error banner of a failed start: Try again shows after more failures, the error names the fix for a missing program or wrapper, and the keyboard returns to the message box
- [VSCode] Improved dialogs in the new look: Rewind's list wraps, Memory says what its switch does, and Add server, Add hook and the hook form's buttons stay in view
- [VSCode] Improved the Learn Claude Code checklist: no outdated pictures and shorter rows in narrow panels in the new look, and the right message after an edit of a CLAUDE.md
- [VSCode] Improved several notices and error banners in the new look: they lead with the cause, a refused start offers Try again where it can help, and pressing Stop during a start is a plain warning
- [VSCode] Improved the Slash commands dialog in the new look: each command says what it does, `/skills` lists skills first, and `/help` opens it
- [VSCode] Improved screen reader support: "Ready for your input." no longer cuts off Claude's last reply in VoiceOver, and the new look stops saying an agent's state twice
- [VSCode] Improved chats opened from the session list: edits open in a diff tab again where there is room beside the chat
- [VSCode] Improved how fast chats with very long turns open, and how fast permission prompts for very long commands show, in the new look
- [VSCode] Improved how fast chats start and answer first on busy Windows machines and on slow or network folders, and the model name and command list wait less for Claude Code to start
- [VSCode] Improved CPU use of the panel while Claude works in long sessions and, in the old look, while a permission or question card waits for an answer
- [VSCode] Improved start-up on slower machines by starting a second Claude process less often, and, from the next update on, the first start after an extension update on macOS 14 and later
- [VSCode] Improved Grep and Glob rows in the new look: found files open as links under the row, and counts say what they count
- [VSCode] Improved permission prompts to warn before a worktree removal discards work
- [VSCode] Improved Open diff in the new look to show a finished edit in the diff editor with the whole file
- [VSCode] Improved streaming in the new look: finished list items now show while a long list arrives instead of all at once
- [VSCode] Improved narrow panels in the new look: long table cells show under their row, and permission prompts no longer flicker
- [VSCode] Changed open chats to restart after a sign-in to an Enterprise Admin Console organization without waiting for background tasks; a notice names the tasks that stopped
- [VSCode] Changed the panel to wait for Claude Code's sign-in check: with an API key the sign-in screen no longer shows first; signed out, the chat view shows until the check answers
- [VSCode] Changed archived local sessions to return to the session list when you send a message in them
- [VSCode] Changed the "allow all edits" answer on permission prompts to say that it also allows deletes
- [VSCode] Changed chat tabs: a diff's Accept and Reject icons and commands work after a click into the diff, and Ctrl/Cmd+W in the chat closes the chat
- [VSCode] Changed voice dictation to be unavailable while `CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC` is set
- [VSCode] Changed cloud sessions: with `CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC` set they can be refused once a chat has started; open them on claude.ai/code
- [VSCode] Changed the trash icon on each change in a proposed diff to a chevron that folds the bar, which the gutter icon unfolds again
- [VSCode] Changed a click on a thinking block in the new look to open only that block; Ctrl+O opens or closes all
- [VSCode] Changed the Claude button and status bar item to go back to your last session tab instead of opening another empty tab; the button on a Claude tab starts a new session
- [VSCode] Changed the plan title in the new look to bring back the plan tab, with comments while the plan waits for approval
- [Claude Code on the web] Fixed a cloud session's Changes pane showing only Claude's edits, or an error, when the branch name contains #; it now shows the changes pushed to the branch
- [Claude Code on the web] Fixed most cases of messages you rewound coming back after you reload a cloud session, when you had sent them while Claude was working
- [Claude Code on the web] Improved Outputs: a Show earlier files button looks for older files in long cloud and Remote Control sessions, and published artifacts appear above files
- [Claude Code on the web] Improved cloud and Remote Control sessions showing "Some messages may be missing": the page now usually keeps trying to load them without a click
- [Claude Code on the web] Improved editing a scheduled task's GitHub trigger: its repository menu now lists the task's own repositories first, replacing a second menu that could appear below it

#### 2.1.335

- Added `claude mcp add --web` to add a remote MCP server as a claude.ai connector from your terminal, on paid plans
- Added Tab completion for `/model`, `/effort`, `/mcp`, `/advisor`, `/tui` and `/color` arguments; in these and the `/plugin` and `/config` menus, Enter runs what you typed unless you arrow to a row
- Added click to view: in fullscreen outside VS Code, in a git repository and a window 110 columns or wider, click a file path in a reply or tool row to see the file beside the chat, at the line named
- Added support for cloud sessions loading the plugins and mods in a repository's `.claude/skills`; a hook that reaches out of its plugin's folder with `../` fails there and can block shell commands
- Added a way to finish signing in to your organization's gateway through its identity provider from `/login`, over SSH or on Linux with no display
- Linux: Added `/desktop` and `claude --desktop` on Linux desktops
- Added `/claude-api harness-audit` to find agent harness code written for older models (loop limits, sub-agents, context management, injected reminders, session-start code) and propose fixes as a diff
- Added support for mods calling `on()` inside their `session.start` hook, so hooks can be registered based on a fetch or MCP call
- Added `source` and `via` to the `session.stop` mod event, saying who sent the Stop and how it arrived
- Added `requiredByOrganization` to `claude plugin list --json` for plugins your organization requires
- Added an `Interrupt` hook event that fires when a turn is interrupted and says whether a person, another session or the system stopped it
- Added `/access` to view the verification programs your claude.ai account is in, such as the Cyber Verification Program
- Windows: Added the `disableWindowsBashCommandSplit` managed setting: on Pro and Max, `true` keeps Bash commands in one argument for tools matching command lines; long ones may fail (v2.1.319 or later)
- Fixed the model button in the Claude mobile apps keeping the old model after `/model` in a cloud session
- Fixed self-hosted runners reporting a session as failed after the service had archived it or taken it from them; post-session hooks now usually get `completed` or `interrupted` there
- Fixed `/schedule` not listing your organization's self-hosted environments, and creating a cloud environment where one of those could be used
- Fixed charts misreading some cells: `(7` drawn as a negative number, `$1.2bn` without its multiple, `1e-400` and malformed durations as zero, and a first row lost from a table with no header
- Fixed the result of a running command missing from the session transcript when `claude -p` is stopped with SIGTERM
- Fixed TaskUpdate reporting a dependency as added when the other task does not exist
- Fixed starting several worktree-isolated agents at once sometimes failing with "failed to read commondir"
- Fixed `forceLoginOrgUUID` in managed settings refusing its own organization when the ID is written in capital letters
- Fixed the Artifact tool blaming the owner's organization when Claude can't reach the stored data of an artifact shared from another organization
- Fixed the Artifact tool dropping your edits to most pages' built-in styles or body tag on the next publish, after it restored the page's missing source file
- Fixed code display: syntax highlighting breaking a line before `${` in some CSS template literals, and inline code losing its formatting or turning into a link after a `~` right before a backtick
- Fixed "nice(5) failed: operation not permitted" printed for each background job of a zsh command in the macOS sandbox
- Fixed a reply stopped at a permission prompt running again after a cloud, self-hosted runner or Remote Control session restarted
- Fixed `claude stop` and `claude rm` sometimes exiting with no output and no effect right after the background service died
- Fixed Claude in Chrome not connecting on Windows when the path to Claude Code contains non-ASCII characters
- Fixed the report URL from `/insights` not opening on Windows or when the path contains spaces
- Fixed the `/setup-vertex` wizard on Windows not finding a service account key given as `~\keys\key.json`
- Fixed `/terminal-setup` refusing to update a VS Code `settings.json` that has trailing commas
- Fixed `/import` destroying an existing `CLAUDE.md` that isn't saved as UTF-8
- Fixed dropping an image whose file name has an apostrophe pasting its path instead of attaching it, in terminals that quote dropped paths
- Fixed `/keybindings` and `/plan open` reporting a file as opened, and Ctrl+G doing nothing, when no editor is installed
- Fixed `~/.claude.json` being replaced with default settings at startup when the drive returned an I/O error or timed out
- Fixed `/model` listing no gateway models when the gateway returned `"display_name": null` for one of them
- Fixed `claude --resume <name>` and `/resume <name>` not finding a session whose name has zero-width characters, as in Persian and Hindi words and some emoji
- Fixed MCP forms that couldn't be accepted after an optional text field was filled in and emptied again
- Fixed `/config` not saying so when "Show tips" or "Reduce motion" could not be saved
- Fixed `claude plugin list` and VS Code's Manage plugins showing the wrong on or off state for a plugin that managed settings decide
- Fixed messages in IDE extensions and the Desktop app waiting up to a minute behind a plugin's unanswered question or a pane waiting for an answer
- Fixed a retried or edited message coming back into a cloud session's context after a failed request and a restart
- Fixed `/diff` leaving out blank lines and showing wrong line numbers when git's `diff.suppressBlankEmpty` is on
- Fixed terminal color codes in the git status Claude sees at the start of a conversation when git's `color.ui` is set to `always`
- Fixed added and removed line counts in cloud and Remote Control sessions leaving out changed lines that begin with `++` or `--`
- Fixed `/context` listing MCP tools as deferred after the API endpoint had refused tool search
- Fixed `/code-review` with no target printing "REVIEW.md wasn't followed" in repos where only folders untouched by the committed changes have a REVIEW.md
- Fixed `/rewind` leaving out the row of a stopped `context: fork` skill when a message was queued as you pressed Esc, so its edits counted under the prompt before
- Fixed a Haiku, Sonnet or Opus subagent model set in a project's settings not applying in Claude Desktop's Code tab
- Fixed Remote Control showing a session as waiting for input after Stop left an MCP form open, or after an MCP link was accepted
- Fixed `/design-sync` and artifact updates overwriting a teammate's newer edit after a compacted session was resumed
- Fixed `claude plugin marketplace add --claudeai` refusing right after a first sign-in, until two sessions had been started
- Fixed cloud and Remote Control sessions forgetting the focus view when they wake or restart
- Fixed resumed sessions, also in VS Code, showing "Background shell command didn't finish" for a Monitor that had expired or ended by itself
- Fixed MCP servers with five-minute OAuth access tokens getting a token refresh before every request; short-lived tokens are now used for half their lifetime
- Fixed sandboxed `git` on macOS failing on every HTTPS host when a certificate in `NODE_EXTRA_CA_CERTS` has blank lines in it
- Fixed Remove at the worktree exit question deleting files or commits made while it was open, when it had shown none
- Fixed computer use on macOS refusing "Try again" after you grant Accessibility, until Claude Code restarted
- Fixed pull requests opened or merged with `gh api` not being recognized as such in the transcript
- Fixed `/background` leaving its own command in the conversation that the background session continues
- Fixed a background agent losing its task when it was woken in a session that saves no transcript
- Mods: Fixed a toast pushing a warning off the notification line outside fullscreen, a `placement: "full"` pane docking after a long wait, and ctrl+x ctrl+a saying "plugin panel hidden" with no panel
- Fixed `/design-sync` stopping with "no design system" on a large design system that someone outside your organization can edit
- Fixed the one-time auto-compact prompt opening over a history search or menu
- Fixed computer use on macOS leaving your terminal behind the app Claude was using after a turn, if your terminal was in front when Claude started
- Fixed `/exit` in an idle terminal hiding turns made in another terminal when the session was resumed
- Fixed `/exit` in a new session leaving an empty conversation for `--continue` to open
- Windows: Fixed long Bash commands reaching Git Bash cut short: they now arrive whole, or are refused with a message (on Pro and Max plans)
- Improved `/claude-api prompt-audit`: it now flags broad ask-first rules, always-delegate instructions and "treat earlier answers as done" lines, and keeps stop-early guidance the model needs
- Improved the "Autocompact is thrashing" error to name instruction files such as CLAUDE.md when they take up more of the context than anything else
- Improved `/usage` for screen readers: each limit's percentage is now read once, not twice
- Improved sessions whose host app is disconnected: Claude is told that the app's tools can't run, so it moves on instead of retrying each one
- Windows: Improved what Claude is told about Git Bash paths and failed commands, and working-folder tracking (on Pro and Max plans)
- Updated computer use on macOS to newer safety rules, so more actions are refused and more apps have less access
- Updated the `/claude-api managed-agents-onboard` Bug hunter template to run at most 20 agents at once, matching the Claude Console
- Updated the `/claude-api` skill with the SDKs' error codes and stream errors, simplified its retry guidance, and fixed its rate limit header names and C# exception classes
- Changed Claude Code in an organization managed in Anthropic's Enterprise Admin Console to stop local MCP servers when "Allow local MCP servers" is off, unless an admin's allowlist names them
- Changed the managed settings approval dialog to stop showing when an organization only enables a plugin
- Changed computer use approvals to end after 2 hours without computer use (30 minutes for the clipboard and system shortcuts), and always 24 hours after you approve
- Changed turning on computer use in `/mcp` on macOS to ask first in a dialog with its warnings; people who already have it on aren't asked
- Changed Claude Code to treat ssh.bitbucket.org as Bitbucket Cloud: sessions name bitbucket.org as their source, `--teleport` matches them, and OpenTelemetry repository attributes report bitbucket.org
- Self-hosted runner: Changed `--git-ssh-rewrite ssh.bitbucket.org` to also cover bitbucket.org sources, so its key needs access to those repositories; update runners before users' CLIs update
- Changed subagent progress summaries in terminal sessions on Amazon Bedrock (Mantle) and Claude Platform on AWS to use far fewer tokens by writing them from short notes
- Changed Read's PDF page images: hooks and scripts should read them while the call and the `PostToolUse` hooks it waits for run, not later
- Changed the Telemetry row of `/status` to say what the session is set to send to your organization's collector, since it can't tell whether the data arrived
- Changed how `ssh.bitbucket.org` and `altssh.bitbucket.org` sources are sent: update self-hosted runners whose `--git-ssh-rewrite` lists only those hosts before users' CLIs do, or they clone over https
- Changed `/mcp enable` and `/mcp disable` with no server name in the terminal to open the MCP screen; type `all` to change every server
- Changed Bedrock and Mantle requests for a main model that is the small fast model under another spelling to use your main AWS region, not `ANTHROPIC_SMALL_FAST_MODEL_AWS_REGION`
- Changed plugins fetched during a headless first start (`-p`, Agent SDK): they may not load until a later start or an SDK reload
- [VSCode] Added a Switch model button in the new look under a reply that failed because the model is unavailable
- [VSCode] Added the `claudeCode.openSessionsInActiveGroup` setting to open sessions from the session list in the active editor group instead of a new one
- [VSCode] Added a Reload window button to the "Something went wrong" page
- [VSCode] Fixed `~/.claude/settings.json` being left empty on macOS and Windows when a save was interrupted in a folder that refuses renames
- [VSCode] Fixed plugin installs and updates saying the source couldn't be reached for a name with "network" or a package npm says doesn't exist, and showing a general error when git lost its connection
- [VSCode] Fixed rejecting a single proposed change leaving a broken character when the change swaps one emoji for another
- [VSCode] Fixed the chat showing only "Loading…" for about 7 seconds on Windows after moving the panel or running Reload Webviews while Claude was working
- [VSCode] Fixed plugins that redraw often: clicks on their buttons being ignored, and long conversations getting slower by the minute
- [VSCode] Fixed clicks on a permission prompt's Yes being ignored in some cases in the new look
- [VSCode] Fixed typing being lost after closing an agent's transcript or a background command's output in the new look, and the plan card's hint saying "Esc to cancel" when Escape sends your comments
- [VSCode] Fixed the panel crashing on a reply with very deeply nested quotes or lists
- [VSCode] Fixed the chat sometimes no longer following new output after a command finished
- [VSCode] Fixed the Cloud tab: sessions with several repositories missing when the open folder isn't their first repository, and archived sessions looking live; they now appear under Archived sessions
- [VSCode] Fixed the context usage indicator showing full after a session went back from the 400K auto-compact window to 1M
- [VSCode] Fixed a new session starting in an earlier permission mode after the mode was picked in another tab or window, or while Claude was not running
- [VSCode] Fixed voice dictation dropping the last words spoken just before you stopped it or pressed Send
- [VSCode] Fixed most background tasks, such as dev servers, running on in Windows after their chat was closed or the window reloaded between turns
- [VSCode] Fixed browser tabs being listed above files when typing `@t` or `@te` in the message box
- [VSCode] Fixed the warning about a broken settings file being replaced by usage and error banners, and added an Open file link to it
- [VSCode] Fixed `/memory` not leading to CLAUDE.md files: the Memory dialog now has an Instructions row, and Context usage no longer points to the removed `/agents`
- [VSCode] Fixed a garbled first Korean, Japanese or Chinese word after picking a model or mode in the new look, in each new tab or after a reload; click the message box to type there
- [VSCode] Fixed the Effort label breaking inside words in a narrow panel in the new look
- [VSCode] Fixed Manage plugins showing a running MCP server as not loaded when a plugin's own name differs from the name its marketplace lists
- [VSCode] Fixed the Account & usage dialog vanishing when a permission request arrived
- [VSCode] Improved the session list: you can drop a session anywhere on a group, not only on its header, and View details opens Account & usage there instead of in a chat
- [VSCode] Improved the new look: the sessions view puts sessions first with usage limits at the bottom, and the `/` menu, right-click menu, session history and Account and usage are easier to read
- [VSCode] Changed the "Remote Control is active" message to stop showing each time a session connects at startup, and the "Browser connected" banner in every session with Claude in Chrome on by default
- [VSCode] Changed sessions you put in plan mode to reopen in plan mode after a reload, a restart or from session history
- [VSCode] Changed edits to `.env` and similar files in the new look to show only the text Claude wrote, as in the old look
- [VSCode] Changed permission prompts that wait for an unfinished Japanese or Chinese word to take keys again once the wait of up to 20 seconds is over
- [VSCode] Changed the `claudeCode.newLook` setting to a checkbox
- [VSCode] Changed the mode menu: "Edit automatically" is now "Accept edits", as in Desktop and the terminal; the new look lists only modes, with Effort and Ultracode in the model and `/` menus
- [VSCode] Changed the prompt cache clock in the new look to show only once the cache has likely expired or after a compaction, without a countdown
- [VSCode] Changed sign-out: with no Claude view open, a failed sign-out now shows an error and you may stay signed in; behind a process wrapper, the notice says where the sign-out ran
- [VSCode] Changed the Windows shortcuts to Alt+Y (focus Claude) and Shift+Alt+Y (new tab), since Windows takes Ctrl+Esc and Ctrl+Shift+Esc
- [VSCode] Changed the working indicator and the in-progress to-do mark from a star to three dots

[truncated: kept 232547 of 1732313 chars at a heading boundary; newest-first changelog; only the latest entries are kept]
