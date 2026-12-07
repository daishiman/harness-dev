# YAML Spec Cache

last_fetched: 2026-12-07T06:08:18Z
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
read-only commands that you frequently deny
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
. The
permissions.additionalDirectories
setting in
settings.json
grants file access only and loads none of these.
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
In a local terminal session, your skill replaces the built-in command, but not its aliases. A project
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
Any of the above and the short name of a skill
synced from your claude.ai account
The other skill or command. The synced skill is then listed and runs only under its full name. See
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
In a Cowork or cloud session, Claude Code loads the skills enabled for your claude.ai account, and
Skills in Cowork and cloud sessions
says how to choose which skills those sessions get.
In your terminal, Claude Code syncs those skills in sessions where you sign in with your claude.ai account. When the session starts, Claude Code downloads your account’s skills into
~/.claude/skills/synced/
in the background, then checks claude.ai for changes while the session runs. When a check finds that a skill was added, edited, or turned off on claude.ai, Claude Code adds, updates, or removes it in the running session without a restart. Syncing in terminal sessions requires Claude Code v2.1.273 or later.
The checks run less often while the session is idle:
While you or Claude work in the session
: a check runs about every 10 minutes.
While the session is idle
: a check runs about every 40 minutes. When you type in the session again, Claude Code checks within a few minutes if the last check was more than 10 minutes ago.
The sync never delays startup, because Claude waits for a skill’s download only when it invokes that skill. A short
non-interactive
run can therefore finish before a newly added skill downloads, in which case a later session downloads it. To make a non-interactive run download your skills and wait for the list before it answers the prompt, set
CLAUDE_CODE_SYNC_SKILLS
to
1
. Before v2.1.273, terminal sessions downloaded them only in a
-p
run with this variable set.
To sync without
CLAUDE_CODE_SYNC_SKILLS
, a terminal session must
fetch feature flags
and have a claude.ai
/login
. That automatic sync is off when a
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
Skills that an earlier session synced stay on disk. Claude Code loads them in later sessions signed in to the same account, even when it can’t reach claude.ai.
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
To stop syncing on a machine, set
syncClaudeAiSkills
to
false
in your user settings. Claude Code stops downloading, and the next time it starts it moves the skills it already synced to
~/.claude/skills/.trash/
and no longer loads them. Your organization can turn syncing off for everyone by turning off Skills on claude.ai. To stop syncing while leaving Skills on, it can set the same key in
managed settings
.
If your organization turns Skills off on claude.ai, Claude Code removes the downloaded skills and they stop loading. The removed skills move to
~/.claude/skills/.trash/
, where you can recover the files until Claude Code
deletes them
. Once your organization turns Skills back on, Claude Code downloads the skills you enabled at the next sync.
###### When a synced skill name matches another command
You can invoke a synced skill by its short name,
/<name>
, or by its full name,
/anthropic-skills:<name>
. When another command uses the short name,
/<name>
runs the other command, and the synced skill runs only as
/anthropic-skills:<name>
. With a local
deploy
skill and a synced
deploy
,
/deploy
runs the local skill and
/anthropic-skills:deploy
runs the synced one. Before v2.1.269, a synced skill had only its short name.
In the
/
menu,
/skills
, and
/context
, a synced skill appears under its short name, or under its full name while another command uses the short name. Run
/skills
in your session. A note under the list explains each synced skill that lost its short name. If one of your personal skills or command files in
~/.claude/
uses the name, the note also says what to rename or delete to free it.
From v2.1.269 through v2.1.280, these lists showed every synced skill under its full name, and
/skills
had no such note; both changed in v2.1.281.
The command that uses the short name can be any of these:
A built-in command or a
bundled skill
, including one that’s unavailable in your session, for example after you turn bundled skills off
A skill at any
local level
or a file in
.claude/commands/
A plugin skill
An
MCP prompt
Claude Code labels synced skills so you can tell where they came from. The
/skills
menu and
/context
group synced skills under
claude.ai sync
, and the
/
command menu marks them as coming from claude.ai.
When it compares names, Claude Code ignores case, spacing, and invisible characters, and treats compatibility forms such as fullwidth letters and dash variants as their plain equivalents. For example, a synced skill named
Commit
and a local skill named
commit
count as the same name, so
/commit
keeps running your local skill.
A name that differs only by a look-alike letter from another alphabet counts as a different name, and the
claude.ai sync
label is how you tell the two apart. These checks and labels require Claude Code v2.1.228 or later.
###### Names reserved for synced skills
Claude Code reserves the name
anthropic-skills
, and every name inside that namespace such as
anthropic-skills:pdf
, for skills synced from claude.ai. The name is reserved in every session.
A skill folder, a frontmatter
name
, a file or subfolder in
.claude/commands/
, or a
saved workflow
: it doesn’t load. A
startup notice
names the first item to rename or edit.
A plugin named
anthropic-skills
: it loads. When one of its skills and a synced skill are both named
<name>
,
/anthropic-skills:<name>
runs the synced skill.
An MCP server named
anthropic-skills
: it connects and its tools work, but
its prompts don’t appear as commands
. Rename the server in your MCP configuration to list them.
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
. Using them requires Claude Code v2.1.331 or later. Claude reads a skill’s supporting files from the server as
MCP resources
. For prompts and rules, see
Approvals for MCP skills
.
###### Skill features that don’t apply
Because the server supplies the content, you can’t use these features of
local skills
in an MCP skill:
Frontmatter fields
: Claude Code ignores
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
: they don’t run
@
references
: the files aren’t attached
${CLAUDE_PROJECT_DIR}
and
${CLAUDE_SESSION_ID}
: they aren’t substituted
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
. Claude Code removes it from
~/.claude/skills/synced/
the next time it
syncs your skills
. If you delete the directory by hand instead, the next sync downloads it again while the skill stays enabled on claude.ai.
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
Tools removed from Claude’s available pool while this skill is active, such as the
AskUserQuestion
tool for a background loop. Accepts a space- or comma-separated string, or a YAML list. In the main conversation, the restriction clears when you send a message after the turn that invokes the skill ends. Like deny rules, the field can’t remove the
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
The skill’s name on your claude.ai account, prefixed with
anthropic-skills:
Account skill
deploy
→
/anthropic-skills:deploy
, or
/deploy
while no other command uses that name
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
The project root directory. This is the same path
hooks
and MCP servers receive as
CLAUDE_PROJECT_DIR
. Use this to reference project-local scripts or files, such as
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
To remove tools from Claude’s available pool while a skill is active, list them in the skill’s
disallowed-tools
field. In the main conversation, the restriction clears when you send a message after the turn that invokes the skill ends. Like deny rules, the field can’t remove the
EndConversation
tool while any other tool remains. To block tools across all skills and prompts, add deny rules in your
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
, within these limits:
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
In non-interactive mode, with the
-p
flag or the Agent SDK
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
without a prompt, name it inside its
reserved namespace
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
Plugin skills are not affected by
skillOverrides
. Manage those through
/plugin
instead.
##### Find unused skills
Every skill in the
skill listing
adds to your context on every turn, whether or not Claude ever uses it. Run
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
:
skillOverrides
doesn’t apply to plugin skills. Use
claude plugin eval
instead, which repeats each run with no plugin loaded.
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
. When Claude Code
syncs skills from claude.ai
, it downloads them into the separate
synced
subfolder and doesn’t move or delete the folders you create.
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
Before v2.1.211, Claude Code kept the file in the starting directory. It still reads a file an earlier version left there alongside the root file; where both set the same key, the root’s value applies, and permission rules from both files apply. The Agent SDK’s
resolveSettings()
helper always reads the file from the starting directory.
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
line names the managed source that applies to you. Managed settings apply wherever Claude Code runs on this machine;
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
across scopes, unless your organization sets
allowManagedPermissionRulesOnly
.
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
is ignored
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
for a file you leave out at launch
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
): read in a session with one repository outside a project’s threads, because the file is part of the clone and the session starts inside it. Commit a setting there to apply it in those sessions.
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
instead of changing a value. To change a setting for a cloud session, set an
environment variable
on the environment. In a session with one repository outside a project’s threads, you can instead commit the key to that repository’s
.claude/settings.json
.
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
Those descriptions take up context, so keep them short. When the combined descriptions of your subagents, except the built-in ones, exceed 15,000 tokens, Claude Code shows a
warning at startup with the total token count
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
to run exploration on a lower-cost model. To force one model onto every subagent, Explore included, see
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
A research agent used during
plan mode
to gather context before presenting a plan.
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
: codebase research for planning
When you’re in plan mode and Claude needs to understand your codebase, it delegates research to the Plan subagent so that exploration output stays in a separate context window while the main conversation remains read-only.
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
Haiku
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
You now have a subagent you can use in any project on your machine to analyze codebases and suggest improvements.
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
For Bash commands, Claude Code also checks the command itself:
It blocks a command that redirects git into the main checkout.
It refuses a command when it can’t verify from the command text that any git the command runs stays inside the worktree, for example when the command name is computed at runtime.
The redirect vectors and the shape rules are listed under
How Claude Code enforces isolation
. PowerShell commands get only the working-directory check.
Monitor
commands go through the same working-directory and command-content checks as Bash commands.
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
To find a misspelled field in a subagent that loaded, run
claude --debug
in your shell and search the debug log at
~/.claude/debug/<session-id>.txt
for
does not recognize or apply
. The debug log names up to five top-level fields in the subagent’s file that Claude Code doesn’t recognize, with the likely intended name when a supported field is close. Requires Claude Code v2.1.296 or later.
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
or doesn’t parse still loads, under its filename.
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
instead; Claude Code connects it when Claude first calls one of its tools.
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
Plan mode (read-only exploration)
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
Ask the subagent to consult its memory before starting work: “Review this PR, and check your memory for patterns you’ve seen before.”
Ask the subagent to update its memory after completing a task: “Now that you’re done, save what you learned to your memory.”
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
COMMAND
=
$(
echo
"
$INPUT
"
|
jq
-r
'.tool_input.command // empty'
)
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
When a subagent finishes successfully, Claude Code removes its row immediately and, except in
screen reader mode
, shows
/tasks to see subagents
in the footer for 30 seconds. During those 30 seconds, run
/tasks
and press
Enter
on the subagent to open its transcript. Before v2.1.232, Claude Code kept the row for 30 seconds after the subagent finished, the same as a failed one, and showed no footer hint.
When a subagent fails or you stop it, Claude Code keeps its row for 30 seconds. To clear the row sooner, select it and press
x
.
A background subagent that completes stays listed in
/tasks
, marked done and sorted below running work, for 30 seconds, or longer if you messaged it. Its detail view stays open when the subagent finishes. Subagents that fail or that you stop leave the list. Before v2.1.208, a completed subagent left the list the moment it finished and its detail view closed.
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
: the subagent is marked failed, and the message Claude receives when it ends names the API error and includes the subagent’s last output.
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
By default, at least 20 subagents can run at once in a session. At the limit, spawning another with the Agent tool fails with
Concurrent subagent limit reached
, and the error tells Claude not to retry. Spawning succeeds again when the running count drops below the limit.
To change the limit, set
CLAUDE_CODE_MAX_CONCURRENT_SUBAGENTS
to any positive whole number. Requires Claude Code v2.1.217 or later. Sessions with
ultracode
active are exempt from the limit.
The limit blocks only subagents Claude spawns with the Agent tool, but other runs occupy the same slots:
An in-session fork you start with
/subtask
takes a slot while it runs and is never blocked by the limit.
Resuming a subagent
that already finished takes a fresh slot without checking the limit, so resumes can push the running count past it.
Agents that other features run, such as
workflow
agents and
agent team
teammates, follow their own limits instead.
There’s no limit on the total number of subagents Claude can spawn over a session.
##### Manage subagent context
###### What loads at startup
Each subagent starts with a fresh, isolated context window. It doesn’t see your conversation history, the skills you’ve already invoked, or the files Claude has already read. Claude composes a delegation message that summarizes the task, and the subagent works from there. The exception is a
fork
, which inherits the parent conversation instead of starting fresh.
A non-fork subagent’s initial context contains:
System prompt
: the agent’s own prompt plus environment details that Claude Code appends, not the Claude Code system prompt. Custom subagents define theirs in the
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
You can’t change which subagents receive git status.
Some main-conversation state never reaches a non-fork subagent:
Output style
: a subagent runs its own system prompt, so your
output style
doesn’t shape its responses, except in a
fork
.
Auto memory
: the main conversation’s
auto memory
isn’t loaded. To give a subagent persistent memory of its own, use the
memory
field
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
To resume a subagent, ask Claude to continue the previous work:
Use the code-reviewer subagent to review the authentication module
[Agent completes]
Continue that code review and now analyze the authorization logic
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
, because in frontmatter Claude Code reads
200k
as 200, which is below the minimum. The subagent still loads and compacts as if the field were absent. To check whether Claude Code ignored your value, run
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
. Before v2.1.232, Claude Code kept a finished fork’s row for 30 seconds as well.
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
set the main conversation’s model and fast mode, not the viewed agent’s, so they don’t run from this view. A notice tells you why.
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
COMMAND
=
$(
echo
"
$INPUT
"
|
jq
-r
'.tool_input.command // empty'
)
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
See
Hooks
for details on exit codes and
Hook input
for the complete input schema.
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
Hooks are user-defined shell commands, HTTP endpoints, MCP tool calls, LLM prompts, or subagents that execute automatically at specific points in Claude Code’s lifecycle. Claude Code fires the same hook events wherever it runs: sessions in the terminal, IDE extensions, the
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
, and
StopFailure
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
The
matcher
narrows to Bash tool calls and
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
The script reads the JSON input from stdin, extracts the command, and returns a
permissionDecision
of
"deny"
if it contains
rm -rf
. Save it to
.claude/hooks/block-rm.sh
in your project and make it executable with
chmod +x .claude/hooks/block-rm.sh
so Claude Code can run it:
#!/bin/bash
# .claude/hooks/block-rm.sh
COMMAND
=
$(
jq
-r
'.tool_input.command'
)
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
This script, like the other Bash examples on this page that parse JSON input, uses
jq
, so install
jq
and make sure it is on your
PATH
before trying them.
The matcher
Bash|PowerShell
covers the
PowerShell tool
as well as Bash. A single
if
rule names one tool, so each tool gets its own handler: the first narrows to Bash subcommands matching
rm *
, the second to PowerShell commands matching
Remove-Item *
. Both run the same script through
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
The script reads the JSON input from stdin, extracts the command, and returns a
permissionDecision
of
"deny"
if it contains
rm -rf
or
Remove-Item
followed by
-Recurse
. Save it to
.claude/hooks/block-rm.ps1
in your project:
# .claude/hooks/block-rm.ps1
$callInput
=
[
Console
]::
In
.ReadToEnd()
|
ConvertFrom-Json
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
Example
"*"
,
""
, or omitted
Match all
fires on every occurrence of the event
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
Bash
matches the Bash tool, and on
PreToolUse
and
PermissionRequest
also
Monitor commands
;
Edit|Write
and
Edit, Write
each match either tool exactly;
code-reviewer
matches only that agent type
Contains any other character
JavaScript regular expression, unanchored
^Notebook
matches any tool whose name starts with
Notebook
;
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
Matching
StopFailure
on
cloud_credential_error
requires Claude Code v2.1.267 or later, the first version that reports credential-load failures under that value rather than
server_error
or
unknown
.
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
server tools appear as regular tools in tool events (
PreToolUse
,
PostToolUse
,
PostToolUseFailure
,
PermissionRequest
,
PermissionDenied
), so you can match them the same way you match any other tool name.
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
Matcher that includes Monitor
: with a matcher such as
Bash|Monitor
or
.*
, or with no matcher, the hook gets the Monitor call’s own input, and
allow
and
updatedInput
apply. In
if
, name Monitor, as in
Monitor(tail *)
, which matches by
the rules
Bash(tail *)
follows
. If its
if
names Bash, the hook still gets the Monitor call’s input, but
allow
and
updatedInput
have no effect
Bash
matcher
: the hook gets a Bash call. In
if
, name Bash, as in
Bash(tail *)
. The hook doesn’t run if its
if
names Monitor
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
Seconds before canceling. Claude Code doesn’t enforce it on a command hook you run with
async: true
. Defaults: 600 for
command
,
http
, and
mcp_tool
; 30 for
prompt
; 60 for
agent
. Claude Code lowers the default to 30 on
UserPromptSubmit
,
PreModelSwitch
, and
PostModelSwitch
, and to 10 on
MessageDisplay
.
SessionEnd
hooks share a 1.5-second budget; if your settings set a longer per-hook
timeout
, Claude Code raises the budget to match, up to 60 seconds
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
When Claude Code can’t split the Bash input into subcommands, it runs your hook regardless of the pattern. Because the
if
filter is best-effort, use the
permission system
rather than a hook to enforce a hard allow or deny.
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
, runs in the background without blocking. See
Run hooks in the background
asyncRewake
no
If
true
, runs in the background and wakes Claude on exit code 2. The hook’s stderr, or stdout if stderr is empty, is shown to Claude as a
system reminder
so it can react to a long-running background failure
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
element as plain strings. Special characters such as apostrophes,
$
, and backticks pass through verbatim because there is no shell to interpret them. No shell tokenization happens on any platform.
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
Both forms support the same
path placeholders
, and both export them as the environment variables
CLAUDE_PROJECT_DIR
,
CLAUDE_PLUGIN_ROOT
, and
CLAUDE_PLUGIN_DATA
on the spawned process, so a script can read
process.env.CLAUDE_PLUGIN_ROOT
regardless of how it was launched.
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
URL to send the POST request to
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
MCP server after each
Write
or
Edit
, passing the edited file’s path:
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
Claude Code reads the tool’s text content the same way it reads command-hook stdout, following the
parsing rule under exit code 0
. If the tool returns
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
: the project root where the session started. Claude Code also sets this variable in the environment of
stdio MCP servers
and plugin LSP servers.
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
stays put
: it still points at the project root where the session started, so a command such as
${CLAUDE_PROJECT_DIR}/.claude/hooks/check-style.sh
still runs the script in the main checkout.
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
directory after any
Write
or
Edit
tool call:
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
in Claude Code to open a read-only browser for your configured hooks. The list labels each hook with where it comes from, such as user settings, project settings, local settings, a plugin, or the current session.
Select a hook to see the full text of what it runs and where it’s defined, such as the path of its settings file or the name of its plugin.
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
or send escape sequences directly to the Claude Code interface. Windows has no
/dev/tty
.
To surface a message to the user on any platform, return
systemMessage
in JSON output. Some events discard it or deliver it elsewhere, and each
event’s section
says so. To trigger a desktop notification, set a window title, or ring the bell, return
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
, so you can correlate hook output with telemetry for a single prompt. Absent until the first user input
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
Only
SessionStart
hooks can receive a
model
field, and Claude Code doesn’t always include it.
PreModelSwitch
and
PostModelSwitch
hooks receive
from_model
and
to_model
instead, so use a PostModelSwitch hook to follow the model as it changes during a session.
There is no
$CLAUDE_MODEL
environment variable. The hook can read
$ANTHROPIC_MODEL
if you set it in your shell, but that value doesn’t change when you switch models with
/model
during a session.
A hook process inherits the parent environment, apart from the
OTEL_*
exporter variables that Claude Code
removes from every subprocess it spawns
and, when
CLAUDE_CODE_SUBPROCESS_ENV_SCRUB
is set to
1
, the variables it strips. In a session that
gets the HIPAA configuration
, Claude Code also
removes Anthropic credentials
from the hook’s environment.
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
Output that doesn’t start with
{
, or that starts with
{
and doesn’t end with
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
This script blocks
rm
commands by exiting 2 and leaves every other command to the normal permission flow:
#!/bin/bash
# Reads JSON input from stdin, checks the command
input
=
$(
cat
)
command
=
$(
jq
-r
'.tool_input.command'
<<<
"
$input
"
)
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
With this script registered as a
PreToolUse
hook on
Bash
, a command that starts with
rm
is blocked, and Claude receives the hook’s stderr as the tool’s error, prefixed with the event name, the tool name, and the hook’s command:
PreToolUse:Bash hook error: [${CLAUDE_PROJECT_DIR}/.claude/hooks/no-rm.sh]: Blocked: rm commands are not allowed
###### Other exit codes
If you see a
PreToolUse:<tool> hook failed
notice with your hook’s stderr under it, your hook didn’t stop the call.
For example, a
PreToolUse
hook on
Bash
that prints
something broke
to stderr and exits with code 1 leaves this line under the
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
Apart from a command hook you run with
async: true
, Claude Code cancels a
command
,
http
, or
mcp_tool
hook that reaches its
timeout
, discarding the hook’s output, so on most events a timed-out hook renders no decision. On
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
: set
"shell": "powershell"
and put
&
before the quoted path. Leave
$HOME
as written, and spell environment variables as the
check.ps1
example
spells
$env:CLAUDE_PROJECT_DIR
To run one
.exe
at a path without
$
: remove the inner quotes from
command
, then apply the
fix for a hook that runs one
.exe
, writing
"args": []
if the program takes no arguments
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
, Claude Code saves the output to a file in the session directory. It replaces the output with the file path and a preview of up to the first 2,000 characters. The 10,000-character cap has no setting or environment variable to raise it.
Reading the file
: Claude Code doesn’t ask Claude to read the file, so keep anything Claude must always see within the cap.
The JSON object supports three kinds of fields:
Universal fields
like
continue
are listed in the table below. Every event accepts them, but some events discard them or deliver
systemMessage
somewhere other than the transcript. Each event’s section says so.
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
, Claude stops processing entirely after the hook runs. It doesn’t block a
PreToolUse
tool call, so to do that, also return
permissionDecision: "deny"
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
To stop Claude entirely:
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
The
{ "terminalSequence": "..." }
shape is the same from any shell or language.
###### Get terminal notifications inside tmux or GNU screen
When Claude Code runs inside tmux or GNU screen, OSC sequences need the following to reach your terminal application:
tmux 3.3 or later
: add
set -g allow-passthrough on
to
~/.tmux.conf
, then run
tmux source-file ~/.tmux.conf
from a shell. The option applies to every program in those panes, not only Claude Code. With
on
, only panes tmux is showing can send them. To let other panes in a session you’re attached to send them too, use
all
in place of
on
, on tmux 3.4 or later.
GNU screen
: keep Claude Code’s window showing in screen, because sequences from a background window don’t reach your terminal application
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
If your string contains a
<system-reminder>
or
</system-reminder>
tag, Claude receives the string with that tag’s
<
replaced by
&lt;
.
If a value exceeds 10,000 characters, Claude Code writes the text to a file in the session directory and passes Claude the file path with a preview of up to the first 2,000 characters instead. Claude can read the file, but Claude Code doesn’t ask it to.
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
Setup, Notification, SessionEnd, PostCompact, InstructionsLoaded, StopFailure, CwdChanged, DirectoryAdded, FileChanged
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
How the session started:
"startup"
for new sessions,
"resume"
for resumed sessions,
"clear"
after
/clear
,
"compact"
after compaction, or
"fork"
for a new session forked from an existing one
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
String used as the first user message of the session, in
non-interactive mode
with the
-p
flag. It becomes the first turn even if you pass no prompt. A prompt you do pass follows as the next turn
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
Fires only when you launch Claude Code with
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
This event doesn’t fire when Claude
reads
AGENTS.md
directly
through the
Project instructions
setting. It does fire when a
CLAUDE.md
imports your
AGENTS.md
, with
load_reason
set to
include
as for any other imported file, and when
CLAUDE.md
is a symlink to it, as a normal
CLAUDE.md
load.
The matcher runs against
load_reason
. For example, use
"matcher": "session_start"
to fire only for files loaded at session start, or
"matcher": "path_glob_match|nested_traversal"
to fire only for lazy loads.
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
, the hook receives that line as you typed it rather than the expanded skill content. If the hook blocks the prompt, the command doesn’t run, so shell commands the skill
injects with
!`<command>`
don’t run either. To match on the command’s name or arguments instead, use
UserPromptExpansion
.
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
To give a reason for a block, write it to stderr when you exit 2. In JSON, put it in
permissionDecisionReason
, or in
reason
beside a top-level
decision
. While
Remote Control
is connected, the hook still blocks, and neither you nor Claude sees the reason. Find it in the
debug log
.
##### MessageDisplay
Runs while an assistant message streams to the screen. Claude Code displays the message in increments: each time a batch of newly completed lines is ready to render, the hook runs once with those lines and Claude Code renders the hook’s replacement text in their place. A long message produces several calls; a short message may produce only one.
Use MessageDisplay to:
strip markdown for a minimal display
transform the text an Agent SDK application shows its users
Claude Code holds each batch until your hook returns, so keep the hook fast. If the hook fails or times out, Claude Code displays the original text. The default timeout for this event is 10 seconds; if your hook needs more time, set the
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
Optional. Maps question text to the selected option label. Multi-select answers join labels with commas. Claude doesn’t set this field; supply it via
updatedInput
to answer programmatically
###### ExitPlanMode
Presents a plan and asks the user to approve it before Claude leaves
plan mode
. Claude writes the plan to a file on disk before calling the tool, so the literal
tool_input
from the model is typically empty. Claude Code injects the plan content and file path before passing the input to hooks.
Field
Type
Example
Description
plan
string
"## Refactor auth\n1. Extract..."
Plan content in Markdown. Injected from the plan file on disk
planFilePath
string
"/Users/.../plans/refactor-auth.md"
Path to the plan file. Injected
allowedPrompts
array
[{"tool": "Bash", "prompt": "run tests"}]
Deprecated. Claude Code accepts the field but ignores it. Before v2.1.205, it carried prompt-based permissions Claude requested to implement the plan
In
PostToolUse
,
tool_response
is an object with
plan
and
filePath
fields holding the approved plan, plus internal status flags. Read
tool_response.plan
for the plan content rather than re-reading the file from disk.
###### PreToolUse decision control
PreToolUse
hooks can control whether a tool call proceeds. Unlike other hooks that use a top-level
decision
field, PreToolUse returns its decision inside a
hookSpecificOutput
object. This gives it richer control: four outcomes (allow, deny, ask, or defer) plus the ability to modify tool input before execution. To allow or rewrite a Monitor command, see
Match Monitor commands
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
, shown to the user in the permission prompt. When Claude Code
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
Modifies the tool’s input parameters before execution. Replaces the entire input object, so include unchanged fields alongside modified ones. Claude Code evaluates permission rules and a Bash command’s
auto-background eligibility
against the input your hook returns, not the input Claude sent. Combine with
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
PreToolUse previously used top-level
decision
and
reason
fields, but these are deprecated for this event. Use
hookSpecificOutput.permissionDecision
and
hookSpecificOutput.permissionDecisionReason
instead. The deprecated values
"approve"
and
"block"
map to
"allow"
and
"deny"
respectively. Other events like PostToolUse and Stop continue to use top-level
decision
and
reason
as their current format.
###### PreToolUse updatedInput in auto mode
When your hook returns
updatedInput
with no
permissionDecision
in
auto mode
, Claude Code can deny the changed call.
The server reviewed
the input Claude wrote, not the input your hook returned. In interactive terminal sessions and VS Code sessions on a direct connection to the Anthropic API, the denial includes this text:
a hook changed this call's input after auto mode reviewed it
After a denial with this text, Claude can issue the changed call again so that the server reviews it. If Claude repeats the changed input exactly in its next response, your hook still runs:
It can deny the call or send it to the permission prompt
Any
updatedInput
it returns is dropped, so what runs is what the server reviewed
You don’t need to change your hook for this denial unless
Claude tells you in its reply that auto mode couldn’t check the call
.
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
A
PreToolUse
hook satisfies that requirement when it does the following:
Reads the tool’s input from stdin
Collects the answer through your own UI
Returns
permissionDecision: "allow"
together with
updatedInput
that holds the answer, so the tool runs without prompting
Returning
"allow"
alone is not sufficient for these tools.
For
AskUserQuestion
, echo back the original
questions
array and add an
answers
object mapping each question’s text to the chosen answer. This output answers one question with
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
An MCP tool whose server marks it with
_meta["anthropic/requiresUserInteraction"]
is stricter: a hook can’t skip its approval prompt with
"allow"
, with or without
updatedInput
, because Claude Code can’t confirm the hook collected the interaction the tool needs.
###### Defer a tool call for later
"defer"
is for integrations that run
claude -p
as a subprocess and read its JSON output, such as an Agent SDK app or a custom UI built on top of Claude Code. It lets that calling process pause Claude at a tool call, collect input through its own interface, and resume where it left off.
Claude Code honors
"defer"
only in
non-interactive mode
with the
-p
flag, and only when Claude makes a single tool call in the turn:
In interactive sessions
: it logs a warning and ignores the hook result
Several tool calls at once
:
"defer"
is ignored with a warning and the tool proceeds through the normal permission flow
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
with neither a
--permission-prompt-tool
nor a
canUseTool
callback, nobody can answer a prompt. A call that would prompt you is denied there unless something approves it, such as a PermissionRequest hook.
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
The
updatedPermissions
output field and the
permission_suggestions
input field
both use the same array of entry objects. Each entry has a
type
that determines its other fields, and a
destination
that controls where the change is written.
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
rules
is an array of
{toolName, ruleContent?}
objects. Omit
ruleContent
to match the whole tool.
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
In
rules
, for a
permission rule
written
Tool(specifier)
,
toolName
is the tool’s name and
ruleContent
is the specifier:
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
Leave
ruleContent
out of an allow rule for an
MCP tool
. If you add it, the rule doesn’t match any call.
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
The
destination
field on every entry determines whether the change stays in memory or persists to a settings file.
destination
Writes to
session
in-memory only, discarded when the session ends
localSettings
.claude/settings.local.json
projectSettings
.claude/settings.json
userSettings
~/.claude/settings.json
A hook can echo one of the
permission_suggestions
it received as its own
updatedPermissions
output.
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
. Your hook can then discover what changed itself, for example by running
git status --porcelain
, which also lists untracked files that
git diff
misses. For tool calls that fail, add the same hook under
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
while a tool is running and the tool finishes, your
PostToolUse
hooks run on its result and have 10 seconds to finish. The key acts as
Esc
if you queued a
!
command ahead of your messages or background tasks are disabled, for example with
CLAUDE_CODE_DISABLE_BACKGROUND_TASKS
.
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
Claude finished responding about 60 seconds ago and you haven’t typed since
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
the stoppage occurred due to a user interrupt. API errors fire
StopFailure
instead.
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
. Each label identifies which Claude Code feature created the task. Falls back to the raw discriminant for unrecognized types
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
Required when
decision
is
"block"
. Tells Claude why it should continue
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
"Must be provided when Claude is blocked from stopping"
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
Claude Code runs ConfigChange hooks when a settings file, a managed policy file, or a skill file changes. For managed policy, it runs them only when
managed-settings.json
or a file in
managed-settings.d/
changes.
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
A skill file in
.claude/skills/
changes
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
Because the hook replaces the default behavior entirely,
.worktreeinclude
is not processed. If you need to copy local configuration files like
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
Claude Code uses git to look for changed or untracked files, so it finds none in a worktree that isn’t a git checkout or inside one, even when the directory holds uncommitted work. Check for that work in your WorktreeRemove hook before it deletes anything.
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
Claude Code passes the path returned by WorktreeCreate as
worktree_path
in the hook input. This example reads that path and removes the directory:
{
"hooks"
: {
"WorktreeRemove"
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
"bash -c 'p=$(jq -er .worktree_path) && rm -rf --
\"
$p
\"
'"
}
]
}
]
}
}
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
Write the matcher as an exact name, a
|
-separated list such as
claude-opus-4-6|claude-opus-5
, or a regular expression such as
.*opus.*
. This example uses an exact-name matcher and also checks
to_model
from the hook input, so it refuses a switch to Opus 4.6 by exiting with code 2 and lets any other target through:
macOS/Linux
Windows (PowerShell)
The command checks
to_model
with
jq
:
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
"jq -e '.to_model | test(
\"
opus-4-6
\"
)' > /dev/null && { echo 'Opus 4.6 is retired for this project. Use a newer model.' >&2; exit 2; }; exit 0"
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
$hookInput
=
[
Console
]::
In
.ReadToEnd()
|
ConvertFrom-Json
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
Where the request came from:
"command"
for
/model <name>
, the Model setting in
/config
, or turning on fast mode;
"picker"
for a model picker;
"sdk"
for a
set_model
request, or a model change in an
apply_flag_settings
request, from an Agent SDK host or Remote Control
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
to the prompt cache on
to_model
at the
cache_ttl
rate, excluding the next response. The server may not need to re-cache the whole context, so treat it as an estimate
pricing
string
How Claude Code priced
estimated_cache_write_usd
:
"configured"
at your organization’s own rates when it has configured them,
"catalog"
at list price, or
"default"
when
to_model
has no known price and Claude Code assumed a default rate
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
This script declines URL-mode requests and leaves form requests to the dialog:
#!/bin/bash
if
[
"$(
jq
-r
'.mode')"
=
"url"
];
then
exit
2
fi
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
replaces the user’s whole
content
object, so include the fields you aren’t changing. Return
action
along with it, because Claude Code ignores a
hookSpecificOutput
that has no
action
.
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
hooks but not
agent
hooks. If you configure an agent hook on this event, Claude Code skips it and the permission flow proceeds unchanged. To allow or deny from a hook, return the
decision object
from a command or HTTP hook.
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
supports only
command
hooks.
SessionStart
supports only
command
and
mcp_tool
hooks, and
MCP tool hook fields
describes when its
mcp_tool
hooks run.
##### How prompt-based hooks work
Instead of executing a Bash command, prompt-based hooks:
Send the hook input and your prompt to a Claude model, by default the one Claude Code uses for
background functionality
The LLM responds with structured JSON containing a decision
Claude Code processes the decision automatically
##### Prompt hook configuration
Set
type
to
"prompt"
and provide a
prompt
string instead of a
command
. Use the
$ARGUMENTS
placeholder to inject the hook’s JSON input data into your prompt text.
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
, which prompt and agent hooks can’t set. They run on this event, but their output is discarded. Use a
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
Agent hooks are useful when verification requires inspecting actual files or test output, not just evaluating the hook input data alone.
##### Agent hook configuration
Set
type
to
"agent"
and provide a
prompt
string, using
$ARGUMENTS
as a placeholder for the hook input JSON. The configuration fields are the same as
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
"Verify that all unit tests pass. Run the test suite and check the results. $ARGUMENTS"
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
#### Run hooks in the background
By default, hooks block Claude’s execution until they complete. For long-running tasks like deployments, test suites, or external API calls, set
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
executes. When the script finishes, its output is delivered on the next conversation turn:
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
Hook output is delivered on the next conversation turn. If the session is idle, the response waits until the next user interaction. Exception: an
asyncRewake
hook that exits with code 2 wakes Claude immediately even when the session is idle.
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
For example, a
PostToolUse
hook on
Write
whose command prints
hook-ran
produces entries like:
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
Claude Code supports fine-grained permissions so that you can specify exactly what the agent is allowed to do and what it can’t. You can check permission settings into version control to share them with every developer in your organization, and each developer can customize their own.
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
Claude reads files and runs read-only shell commands to explore but doesn’t edit your source files; with
auto mode
available, classifier-approved commands also run. Labeled Plan in the CLI and the VS Code extension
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
Matches all file reads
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
Deny and ask rules can match a top-level input parameter on any built-in tool with
Tool(param:value)
.
To match a parameter on an MCP tool, pass a deny rule with
--disallowedTools
. When Claude Code loads a settings file, it skips any
mcp__
rule that has parentheses. Claude Code lists the skipped rule in the invalid-settings dialog when an interactive session starts, and in
claude doctor
output.
A parameter rule matches when Claude calls the tool with that parameter set to that exact value. An allow rule for one parameter value wouldn’t establish that the call is safe overall, so allow rules continue to use each tool’s own specifier syntax. This works for any scalar parameter the tool accepts:
Rule
Matches
Agent(model:opus)
Agent calls that request the Opus model tier
Agent(isolation:worktree)
Agent calls that request a git worktree
Bash(run_in_background:true)
Bash calls that run in the background
Parameter matching follows these rules:
The parameter name must be a direct field of the tool’s input, such as
model
on the Agent tool. Fields nested inside an object or array are not matchable
Each rule names one parameter. To gate on both
model
and
isolation
, write two rules,
Agent(model:opus)
and
Agent(isolation:worktree)
, rather than combining them in one rule
The value supports
*
as a wildcard that matches any sequence of characters, so
Agent(isolation:*)
matches any explicit isolation value. Without
*
the match is exact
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
Bash rules match the whole command text, with
*
standing in for any text.
Wildcard patterns
shows which commands each rule shape matches and where to put the
*
. The rest of this section covers how Claude Code matches compound commands and wrappers, which wrappers and
find
actions a prefix rule can’t approve, what a rule doesn’t match, read-only commands, and redirections.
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
Claude Code also strips a leading assignment of certain known-safe environment variables, so
Bash(npm test *)
matches
NODE_ENV=test npm test
. An allow rule won’t match past an assignment of any other variable. A deny or ask rule matches past any leading assignment, so
Bash(rm *)
in deny still matches
FOO=bar rm -rf tmp/
.
Bare
xargs
is also stripped, so
Bash(grep *)
matches
xargs grep pattern
. Stripping applies only when
xargs
has no flags: an invocation like
xargs -n1 grep pattern
is matched as an
xargs
command, so rules written for the inner command do not cover it.
This wrapper list is built in and is not configurable. Development environment runners such as
direnv exec
,
devbox run
,
mise exec
,
npx
, and
docker exec
are not in the list. Because these tools execute their arguments as a command, a rule like
Bash(devbox run *)
matches whatever comes after
run
, including
devbox run rm -rf .
. To approve work inside an environment runner, write a specific rule that includes both the runner and the inner command, such as
Bash(devbox run npm test)
. Add one rule per inner command you want to allow.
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
Your other rules and the permission mode decide the commands in the last column.
For filesystem and network enforcement that doesn’t depend on the command text, use
sandboxing
. To inspect the full command text with your own logic before it runs, use a
PreToolUse hook
.
###### Read-only commands
Claude Code recognizes a built-in set of Bash commands as read-only and runs them without a permission prompt in every mode, except as
permissions.blockReadsOutsideWorkingDirectories
changes for paths outside your working directories. The set includes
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
. The set is not configurable; to require a prompt for one of these commands, add an
ask
or
deny
rule for it. In auto mode, these commands can also wait for the classifier’s review; see
how the classifier evaluates actions
.
A redirect such as
ls > out.txt
adds a check on the target. See
Redirections
.
In Manual mode, commands from this set still prompt in cases such as these:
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
in a new directory can execute that directory’s hooks. A
cd
whose target resolves to the current working directory is a no-op and doesn’t trigger the prompt.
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
Bash permission patterns that try to constrain command arguments are fragile. For example,
Bash(curl http://github.com/ *)
intends to restrict curl to GitHub URLs, but won’t match variations like:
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
when the restriction must hold; see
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
When a command that Claude Code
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
Claude Code also checks the files a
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
deny rule also applies to image paths you paste into a prompt and directories you @-mention:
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
, they also apply to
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
Read and Edit rules both use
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
at or under the current directory
.env
in a parent directory or another project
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
matches across directories.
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
and cross a dot. This keeps a trailing wildcard from matching domains an attacker could register.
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
cover every URL, but Claude Code applies them differently, and only the
domain:
form also adds its domain to the sandbox’s
allowed or denied domain list
. That section lists the wildcard forms the sandbox honors and the version that added bare
*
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
Claude fetches without prompting you. Doesn’t change which hosts sandboxed commands can reach.
Claude Code removes the
WebFetch
tool, so Claude can’t fetch at all. Doesn’t change which hosts sandboxed commands can reach.
WebFetch(domain:*)
Claude fetches without prompting you, and sandboxed commands can reach any host.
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
rules to control which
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
: the file tools refuse reads there, apart from files Claude Code itself needs. In auto mode, Claude Code can offer to turn it on the first time Claude
reads outside the working directories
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
its settings enable, its
skills
, and its
subagents
Its
env
values, applied on top of the environment variables from the previous directory’s settings, which stay in effect
Claude Code also disconnects the previous directory’s project and
local-scope
MCP servers, and the servers of
plugins
that are no longer enabled after the move. It takes
additional directories
from the new directory’s settings instead of the previous one’s, and keeps the directories you added with
--add-dir
or
/add-dir
. Hooks the move activates still receive
${CLAUDE_PROJECT_DIR}
set to the project root where the session started.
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
These exceptions apply only to directories added with the
--add-dir
flag or the
/add-dir
command, including directories the Agent SDK adds through the flag. Directories listed in
permissions.additionalDirectories
in a settings file grant file access only and don’t load any of the configuration below.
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
are complementary security layers:
Permissions
control which tools Claude Code can use and which files or domains it can access. They apply to Bash, Read, Edit, WebFetch, MCP, and other tools. A deny or ask rule can’t block
EndConversation
while any other tool remains.
Sandboxing
provides OS-level enforcement that restricts shell commands’ filesystem and network access. It applies to Bash, PowerShell, and
Monitor
tool commands and their child processes.
Use both for defense-in-depth, since sandbox restrictions still apply even if a prompt injection bypasses Claude’s decision-making. Paths and domains from both sandbox settings and permission rules are
merged into the final sandbox configuration
.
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
: the sandbox boundary substitutes for that whole-tool prompt.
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
#### Managed settings
For organizations that need centralized control, administrators deploy managed settings that user and project settings can’t override, apart from a few
security-sensitive keys
.
Deploy managed settings
covers the delivery mechanisms, precedence within the managed tier, and the
keys that only managed settings can set
.
One of those keys,
allowManagedPermissionRulesOnly
, makes managed settings the only settings source of permission rules. Its entry lists every source Claude Code then ignores.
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
for that folder. The dialog lists the rules and directories the folder would grant so you can review them first.
deny
and
ask
rules aren’t affected, since they only restrict.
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
or SDK sessions. Trusting a parent folder doesn’t count for these rules.
What runs before you trust a folder
says which repository content Claude Code still uses in each case.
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
Not used until you accept the trust dialog, which appears again listing them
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
Not run until you accept the trust dialog, which appears again naming where the helper is declared. Claude Code connects the server with its static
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
Subagents report results back to the main agent. In agent teams, teammates share a task list, claim work, and communicate directly with each other.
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
When more than three teammates are idle at once, the rows beyond the first three collapse into a single row that counts the collapsed teammates, such as
2 idle agents
when five are idle. Select it and press Enter to expand the collapsed rows, or press Esc to collapse them again. Working teammates, failed teammates, and the teammate you’re viewing always keep their own rows.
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
: each teammate gets its own pane. You can see everyone’s output at once and click into a pane to interact directly. Requires tmux, or iTerm2.
tmux
has known limitations on certain operating systems and traditionally works best on macOS. Using
tmux -CC
in iTerm2 is the suggested entrypoint into
tmux
.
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
If you run Claude Code outside tmux and iTerm2, or the panes don’t open in your iTerm2 window, change
teammateMode
again:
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
Before v2.1.251,
CLAUDE_CODE_SUBAGENT_MODEL
came first in this order.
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
also works in plan mode until its plan is ready. Switch the lead into plan mode first, then ask for the teammate:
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
: click into a teammate’s pane to interact with their session directly. Each teammate has a full view of their own terminal.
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
set the lead’s model and fast mode, not the teammate’s, so they don’t run from this view. A notice tells you why.
A teammate’s model and fast mode are fixed when it spawns.
##### Assign and claim tasks
The shared task list coordinates work across the team. The lead creates tasks and teammates work through them. Tasks have three states: pending, in progress, and completed. A task can also depend on other tasks and shows as blocked in the task list until they’re completed. Teammates don’t self-claim a blocked task, but you or the lead can still assign it.
Agents
without the Task tools
coordinate through messages instead of the shared task list.
The lead can assign tasks explicitly, or teammates can self-claim:
Lead assigns
: tell the lead which task to give to which teammate
Self-claim
: after finishing a task, a teammate picks up the next unassigned, unblocked task on its own
Task claiming uses file locking to prevent race conditions when multiple teammates try to claim the same task simultaneously.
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
Shared list of work items that teammates claim and complete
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
The team config holds runtime state such as session IDs and tmux pane IDs, so don’t edit it by hand or pre-author it: your changes are overwritten on the next state update.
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
When Claude messages an in-process teammate that is no longer running, Claude Code brings it back in the same session, restores any conversation saved for it, and gives it the message as its next prompt. After you resume a session, teammates aren’t brought back this way, per
the resume limitation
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
If you explicitly requested split panes, ensure tmux is installed and available in your PATH:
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
Teammates may stop after encountering errors instead of recovering. Check their output by selecting the teammate in the agent panel and pressing Enter in in-process mode, or by clicking the pane in split mode, then either:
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
No session resumption with in-process teammates
:
/resume
and
/rewind
do not restore in-process teammates. After resuming a session, the lead may attempt to message teammates that no longer exist. If this happens, tell the lead to spawn new teammates.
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
First session in a repo.
Run
/init
to generate a starter
CLAUDE.md
, then
/memory
to refine it. Use
/mcp
to set up any servers the project needs, ask Claude to create any
subagents
you want, and run
/permissions
to set your approval rules.
During a task.
/plan
switches into plan mode before a large change.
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
Run work in parallel.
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
Before you ship.
/diff
shows what changed.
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
Between sessions.
/clear
starts fresh on a new task while keeping project memory.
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
When something is wrong.
/rewind
rolls code and conversation back to a checkpoint, or summarizes part of the conversation.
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
Enable or disable the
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
. Without an argument, opens a picker. In a session without an interactive terminal, or over
Remote Control
, pass the model or
off
as an argument; with no argument there, the command prints the current advisor as text. These forms require Claude Code v2.1.260 or later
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
about the current session without adding to the conversation. If you run
/btw
without a question, Claude Code shows your most recent side question so you can browse earlier answers; if you haven’t asked one yet, Claude Code prints a usage line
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
/code-review [low|medium|high|xhigh|max|ultra] [--fix] [--comment] [--max-findings n|all|default] [pr#|branch|path]
Skill
.
Review the current diff, or a PR number, branch, or path you pass, for correctness bugs. Depending on your model and effort level, the review also covers cleanup opportunities. Pass
--fix
to have Claude apply the findings,
--comment
to post them on the GitHub PR or GitLab merge request, or
ultra
to run a deep
cloud review
. Posting to a GitLab merge request requires Claude Code v2.1.257 or later. With
ultra
on a
github.com
PR target, pass
--post
to preselect
posting the finished findings to the PR
in the launch dialog;
--post
requires Claude Code v2.1.227 or later. See
Review locally with
/code-review
for the effort levels, targeting, and how it relates to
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
Grant Claude access to
Claude Design
, or withdraw it. When a reply from Claude asks you to run
/design consent
, type it at the Claude Code prompt yourself
/design-login
Authorize design-system access for
/design-sync
with your claude.ai account. Sign in with
/design-login
whenever
/design-sync
or
/design consent
tells you to. This sign-in is for the standalone Claude Design site at claude.ai/design, which closes by December 14, 2026; see
Move from standalone Claude Design to Claude
/design-sync [hint]
Skill
.
Publish your repo’s React design system to claude.ai as a
Design System artifact
. Optionally name the design system, for example
/design-sync Acme DS
. Publishing an artifact requires Claude Code v2.1.329 or later and a session that
meets the requirements
. Otherwise, the sync stops or uploads to standalone claude.ai/design. The command is unavailable on
third-party providers
and through a
Claude apps gateway
/desktop
Continue the current session in the Claude Code Desktop app. Requires a Claude subscription. See the
/desktop
requirements
for supported platforms and their minimum versions. Alias:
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
on or off. Run it while Claude is responding and Claude Code toggles fast mode without waiting for the turn to end, though the running turn finishes at its original speed. Before v2.1.242, Claude Code decided from a feature flag it fetched from Anthropic whether to run the command mid-turn or queue it until the turn finished, and always queued it in a session that doesn’t
fetch feature flags
. Availability in non-interactive mode with
-p
is limited; see
Toggle fast mode
/feedback [report]
Send product feedback about Claude Code. Opens the same dialog as
/bug
, with the same consent step, sending rules, and mid-turn behavior. In sessions with
Claude-drafted feedback
,
/feedback
with no argument opens the drafts queue instead, where you review, edit, send, or discard the drafts Claude queued; the queue includes an option to write a new report in the dialog. With an argument, and for
/bug
always, the dialog opens directly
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
. With no argument, shows the current or most recently achieved goal.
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
/plan [description]
Enter plan mode directly from the prompt. Pass an optional description to enter plan mode and immediately start with that task, for example
/plan fix the auth bug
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
/release-notes
View the changelog in an interactive version picker. Select a specific version to see its release notes, or choose to show all versions. The notes appear in your transcript without entering the conversation Claude sees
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
). From every rename surface, including claude.ai and the desktop app, Claude Code replaces control and invisible characters in the new name with spaces and caps the name at 200 characters. If the name is empty once invisible characters are removed, Claude Code rejects it and shows
That name is empty once invisible characters are removed. Usage: /rename <name>
. The character replacement and length cap require Claude Code v2.1.221 or later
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
/review [low|medium|high|xhigh|max|ultra] [--fix] [--comment] [--max-findings n|all|default] [pr#|branch|path]
Alias of
/code-review
: reviews the current diff, or a PR number, branch, or path you pass, such as
/review 1234
, and takes the same effort levels and flags. With no level given, the review reuses the last
low
through
max
level you typed; see
Review locally with
/code-review
for the exact rules. For a deep cloud review, use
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
, open a GitHub pull request for your branch if it has none, then review the change. Claude then watches the pull request in this session and pushes fixes for review feedback and failing checks.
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
Watch your open GitHub pull request in this session and push fixes for review feedback and failing checks, without the review that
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
/tasks
View and manage background work in the current session, including subagents that have finished. Also available as
/bashes
/team-onboarding
Generate a team onboarding guide from your Claude Code usage history. Claude analyzes your sessions, commands, and MCP server usage from the past 30 days. It produces a markdown guide a teammate can paste as a first message to get set up quickly. For claude.ai subscribers on Team and Enterprise plans, also returns a share link teammates can open directly in Claude Code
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
blocks it. Claude Code doesn’t add Anthropic’s community marketplace on its own. To distinguish Anthropic’s marketplaces, read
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
When you install a plugin, you pick a scope, and the scope decides who the plugin is enabled for:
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
Most people start by installing a plugin from Anthropic’s official marketplace, which Claude Code adds the first time you start an interactive terminal session. Run
/plugin
in a terminal session to browse it, or follow
Install and manage plugins
, which also covers the desktop app and VS Code. To see what’s in that marketplace before you open Claude Code, browse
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
Icon for the plugin’s listing in Anthropic’s directory. Claude Code doesn’t read it
documentationUrl
String
Documentation link for the plugin’s listing in Anthropic’s directory. Claude Code doesn’t read it
supportUrl
String
Support link for the plugin’s listing in Anthropic’s directory. Claude Code doesn’t read it
privacyPolicyUrl
String
Privacy policy link for the plugin’s listing in Anthropic’s directory. Claude Code doesn’t read it
termsOfServiceUrl
String
Terms of service link for the plugin’s listing in Anthropic’s directory. Claude Code doesn’t read it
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
Milliseconds to wait for startup, a positive integer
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
to leave a crashed server stopped instead of restarting it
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
, masks input and stores the value in secure storage instead of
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
. Sensitive values go to the platform’s secure credential store instead. The
settings page
lists which settings files
pluginConfigs
is read from.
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
Claude Code provides three path variables to plugin components. Reference them as
${NAME}
in the fields listed under
Where each variable resolves
, and read them as environment variables in the processes that receive them.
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
${CLAUDE_PLUGIN_ROOT}
changes when the plugin updates, so don’t write state there. For where the root moves and when the old directory is cleaned up, see the
loading page
.
By default, Claude Code deletes the
${CLAUDE_PLUGIN_DATA}
directory when you uninstall the plugin from the last place it’s installed. For
--keep-data
and the other cases where it stays, see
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
The value is case-sensitive, so write the built-in names as
Proactive
,
Concise
,
Explanatory
, and
Learning
. A value that doesn’t match a style name exactly, such as
explanatory
, gives you the Default style. The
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
rather than writing it by hand. This requires Claude Code v2.1.261 or later.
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
In
auto mode
, a classifier decides most permission prompts instead of you. The
Permission required
column shows whether the tool prompts in
Manual mode
for paths inside the working directory. File-access tools marked No, including
Read
,
Grep
, and
Glob
, still prompt for paths outside the
working directory and additional directories
, apart from files Claude Code itself needs.
Bash
is marked Yes but runs a built-in set of
read-only commands
without prompting.
Tool
Description
Permission required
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
No
Artifact
Publishes an HTML or Markdown file to claude.ai as an
artifact
: a private, interactive page. You can share it with a public link, or inside your organization on Team and Enterprise plans, where public sharing requires an Owner to
enable it
. Requires a Pro, Max, Ultra, Team, or Enterprise plan and
/login
authentication; see
Availability
Yes
AskUserQuestion
Asks multiple-choice questions to gather requirements or clarify ambiguity. Questions stay open until you answer them by default. See
AskUserQuestion tool behavior
No
Bash
Executes shell commands in your environment. See
Bash tool behavior
Yes
CronCreate
Schedules a recurring or one-shot prompt within the current session. See
session-scoped scheduled tasks
No
CronDelete
Cancels a session-scoped scheduled task by ID
No
CronList
Lists all session-scoped scheduled tasks
No
Edit
Makes targeted edits to specific files. See
Edit tool behavior
Yes
EndConversation
Ends the session, in rare cases of sustained abusive input or when you ask Claude to end the session and then confirm. See
EndConversation tool behavior
No
EnterPlanMode
Switches to plan mode to design an approach before coding
No
EnterWorktree
Creates an isolated
git worktree
and switches into it, or switches into an existing worktree. See
EnterWorktree tool behavior
Some worktrees
ExitPlanMode
Presents a plan for approval and exits plan mode
Yes
ExitWorktree
Exits a worktree session and returns to the original directory. Not available to subagents that already run in their own working directory, such as with
isolation: worktree
. Removed or refused once
permissions.blockWritesOutsideWorkingDirectories
is on
Yes on v2.1.327 or later, to remove a worktree when Claude Code can’t check it or finds work at risk, such as unpushed commits or files that
git status
lists
Glob
Finds files based on pattern matching. Absent by default on macOS, Linux, and WSL. See
Glob tool behavior
No
Grep
Searches for patterns in file contents. Absent by default on macOS, Linux, and WSL. See
Grep tool behavior
No
ListAgents
Lists the agents Claude can message with
SendMessage
: subagents in the session,
agent team
teammates, your other local Claude Code sessions, and, while this session is connected to
Remote Control
, your
cloud sessions
and your Remote Control sessions on other machines. Backs the
/list-agents
command. See
cross-session messaging
. Requires Claude Code v2.1.224 or later, and appears only in sessions where
cross-session messaging is enabled
. Teammate rows and the first line showing this session’s own name require v2.1.239 or later
No
ListMcpResourcesTool
Lists resources exposed by connected
MCP servers
, leaving out
MCP Apps UI resources
, which are pages for a host application to render
No
ListPlugins
Lists the
plugins enabled for your claude.ai account
. Requires a
cloud session
or the
desktop app
. Not available on
third-party providers
No
ListSkills
Lists the
skills enabled for your claude.ai account
. Available in the same sessions as
ListPlugins
No
LSP
Code intelligence via language servers: jump to definitions, find references, report type errors and warnings. See
LSP tool behavior
No
Monitor
Runs a command in the background and feeds each output line back to Claude, so it can react to log entries, file changes, or polled status mid-conversation. Can also open a WebSocket and treat each incoming message as an event. See
Monitor tool
Yes
NotebookEdit
Modifies Jupyter notebook cells. See
NotebookEdit tool behavior
Yes
PowerShell
Executes PowerShell commands natively. See
PowerShell tool
for availability
Yes
propose_skills
Shows a card of proposed skills for you to review and save to your claude.ai account. Available in some cloud sessions, such as cloud
Cowork
sessions
No
PushNotification
Sends a desktop notification from a local session, and a phone push with
Remote Control
or in a
cloud session
. Push delivery runs through Anthropic-hosted infrastructure, which is not accessible from Amazon Bedrock, Claude Platform on AWS, Google Cloud’s Agent Platform, or Microsoft Foundry
No
Read
Reads the contents of files. See
Read tool behavior
No
ReadMcpResourceTool
Reads a specific MCP resource by URI
No
RemoteTrigger
Creates, updates, runs, and lists
cloud scheduled tasks
, formerly routines, on claude.ai. Backs the
/schedule
command. Creating, changing, or running a task needs permission on Claude Code v2.1.317 or later. The
RemoteTrigger
input reference
documents its actions and the organization policies that remove the tool. Requires a Pro, Max, Ultra, Team, or Enterprise plan. Not available on Amazon Bedrock, Claude Platform on AWS, Google Cloud’s Agent Platform, or Microsoft Foundry
Some actions
REPL
Runs the JavaScript that Claude writes in
Code Mode
. Available only when Code Mode is on. For how Claude Code checks the tool calls in that code, see
Permission checks
No
ReportFindings
Reports code-review findings as a structured list, with a file, summary, and failure scenario per finding, so Claude Code can render them instead of printing them as text. Claude calls it when active code-review instructions tell it to. A finding can also carry an optional
category
slug, such as
correctness
or
test-coverage
, shown next to the file location in the rendered list
No
ScheduleWakeup
Reschedules the next iteration of a
self-paced
/loop
. Claude calls this at the end of each iteration to pick when the next one runs, between one minute and one hour out; you don’t call it directly. To end the loop instead, Claude calls it with
stop: true
, which cancels the pending wakeup. The pending wakeup appears in
session_crons
in
Stop hook input
No
SearchPlugins
Searches your claude.ai plugin catalog. Available in the same sessions as
ListPlugins
No
SearchSkills
Searches claude.ai skills. Available in the same sessions as
ListPlugins
No
SendFeedback
Drafts a feedback report about Claude Code, covering a product problem or Claude’s own behavior in the session, and queues it on your machine for you to review. Claude Code sends nothing until you choose to send the draft. See
SendFeedback tool behavior
. Requires Claude Code v2.1.238 or later
No
SendMessage
Sends a message to another agent: an
agent team
teammate, a
subagent it resumes
by agent ID or name, or one of your other Claude Code sessions, on this machine or beyond it. Messaging other sessions requires Claude Code v2.1.224 or later.
Cross-session messaging
covers which sessions Claude can reach,
what a message looks like when it arrives
, and
how Claude gets a notice when another session goes idle
. Claude can include an optional
summary
input, typically 5-10 words, that Claude Code shows as a one-line preview. When Claude omits it on a
plain-text message
, Claude Code uses the first line of the message as the summary. Claude Code truncates a summary longer than 200 characters with an ellipsis
No
SendUserFile
Sends files from the session to you with an optional caption, so a generated report, diagram, screenshot, or built artifact reaches your device instead of only being mentioned in the transcript. The optional
display
input controls presentation:
render
opens the file inline in the client,
attach
shows a download card only, and when unset the client decides by file type. Available when a
Remote Control
client is connected or in a
cloud session
. Delivery runs through Anthropic-hosted infrastructure, so the tool is not available on Amazon Bedrock, Google Cloud’s Agent Platform, or Microsoft Foundry
No
ShareOnboardingGuide
Uploads
ONBOARDING.md
and returns a share link teammates can open in Claude Code. Called from
/team-onboarding
after the guide is written. Available to claude.ai subscribers on Team and Enterprise plans
No
Skill
Executes a
skill
within the main conversation. Can prompt for skills that set
allowed-tools
,
disallowed-tools
, or
hooks
, and for
skills from MCP servers
Some skills
SubagentHandback
Delivers a subagent’s final report to whichever conversation receives that subagent’s result. Provided only in
auto mode
, to subagents that the Agent tool runs locally other than
forks
, and available in the terminal CLI, IDE extensions, cloud sessions, and the Agent SDK; the classifier reviews the report before it’s delivered. Requires Claude Code v2.1.271 or later
No
SuggestPluginInstall
Shows a
card of suggested plugins
you can add. Available in the same sessions as
ListPlugins
No
SuggestSkills
Shows a card of claude.ai skills you can add. Available in the same sessions as
ListPlugins
No
TaskCreate
Creates a new task in the task list. Provided by default only on the models listed under
Task tool availability
, and on other models when you opt in
No
TaskGet
Retrieves full details for a specific task. Provided by default only on the models listed under
Task tool availability
, and on other models when you opt in
No
TaskList
Lists all tasks with their current status. Provided by default only on the models listed under
Task tool availability
, and on other models when you opt in
No
TaskOutput
Removed in v2.1.277. Previously retrieved output from a background task; Claude reads a background task’s
output file
with
Read
instead
No
TaskStop
Stops a running background task by ID. It also accepts an
agent-team teammate
or a named background agent by agent ID or name. When no task matches the ID, the error lists the running background agents by ID and description, including agents that another agent spawned
No
TaskUpdate
Updates task status, dependencies, details, or deletes tasks. Provided by default only on the models listed under
Task tool availability
, and on other models when you opt in
No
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
No
ToolSearch
Searches for and loads deferred tools when
tool search
is enabled
No
WaitForMcpServers
Waits for one or more
MCP servers
that are still connecting in the background, so a request can use their tools without restarting the session. Claude calls it when a needed server isn’t connected yet. Only appears when
tool search
is disabled, since
ToolSearch
handles the wait when it’s enabled
No
WebFetch
Fetches content from a specified URL. See
WebFetch tool behavior
Yes
WebSearch
Performs web searches. See
WebSearch tool behavior
Yes
Workflow
Runs a
dynamic workflow
: a script that orchestrates many subagents in the background and returns one consolidated result
Yes
Write
Creates or overwrites files. See
Write tool behavior
Yes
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
row or the notes field.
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
The Bash tool runs each command in a separate process.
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
Each command runs under a timeout, and Claude manages it: when it wants longer than the default for a command, it passes the
timeout
parameter with that call.
Two
environment variables
control what Claude gets for a command that runs in the foreground:
BASH_DEFAULT_TIMEOUT_MS
— the default when Claude passes no timeout; two minutes out of the box
BASH_MAX_TIMEOUT_MS
— with the default, sets the ceiling that caps whatever Claude requests: the effective ceiling is the larger of the two, ten minutes out of the box
In a session that has a
time limit for background commands
,
timeout
on a command that Claude starts in the background instead sets how long the command may run there, with that limit’s separate default and maximum. The
PowerShell tool
follows the same timeout rules and reads the same two variables.
###### Output limits
Claude Code streams a command’s output to a working file as the command runs; a command whose output passes 5 GB is killed. When the command finishes, Claude Code reads the output back from that file, up to the read-back window described below. How much of the output reaches Claude inline depends on whether Claude Code treats the result as a failure:
Result
What Claude gets
Valid
Inline up to roughly 30,000 characters by default. Past that, the path of a file saved to the session directory and truncated past 64 MiB, plus a preview of up to 2,000 characters. The preview shows the start of the output, or its start and end in some
cloud sessions
. Claude reads or searches the file when it needs the rest
Failure
Inline up to roughly 10,000 characters; past that, a head-and-tail excerpt of that size cut from the read-back window, with no file path
A command that exits 1 counts as a valid result for the Bash tool only when Claude Code recognizes exit code 1 as a benign outcome for that command:
grep
,
rg
,
egrep
,
fgrep
,
find
,
diff
,
test
, and
[
, plus
git diff
and
git grep
. Every other command that exits 1 counts as a failure, even when exit 1 is a benign informational outcome: no matches for
pgrep
and
jq -e
, files that differ for
cmp
.
BASH_MAX_OUTPUT_LENGTH
sets how many characters of output Claude Code reads back from the working file into a command’s result: 30,000 by default, up to a hard ceiling of 150,000. Raise it when your commands routinely overflow that window, such as a verbose build or a full test-suite log. Raising it enlarges the read-back window, which is also the window a failing command’s excerpt is cut from. It doesn’t raise the inline ceilings: a valid result over the inline ceiling arrives as a file path plus preview regardless of this variable.
To change how much of a valid result Claude receives inline, set the
bashOutputMaxChars
setting instead, up to 128,000 characters. It sizes the inline ceiling and the read-back window together, and Claude Code then ignores
BASH_MAX_OUTPUT_LENGTH
. Requires Claude Code v2.1.261 or later.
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
The time limit requires Claude Code v2.1.285 or later. Before v2.1.288, it applied in every session.
The time limit counts from the moment the command enters the background:
A command that Claude starts in the background gets 30 minutes, or the
timeout
Claude passes with
run_in_background
, up to a maximum of 2 hours
A command that starts in the foreground and then moves to the background at its timeout gets 30 minutes from the move
In a run with the
-p
flag whose prompt you pass as text rather than with
--input-format stream-json
, both defaults are 10 minutes instead of 30.
When a background command reaches its time limit, Claude Code stops it and tells Claude why, and Claude can start the command again with a longer
timeout
if the work still needs it. The stop notice reads
Background command "<description>" was stopped after reaching its background time limit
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
When a foreground command reaches its timeout without finishing, Claude Code moves it to the background instead of stopping it, unless the command starts with
sleep
.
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
When commands can’t stay under the cap, the kernel kills a command, and nothing in its result names the cap.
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
The tool appears only when all of the following are true:
Model
: the session’s model is Claude Opus 4.8, Claude Sonnet 5, Claude Fable 5, or a later version of one of those families.
Surface
: an interactive terminal session, including a
claude
session in an IDE’s integrated terminal, which is how the
JetBrains plugin
runs it. Other surfaces don’t include the tool, such as:
non-interactive
-p
runs
sessions through the
Agent SDK
TypeScript and Python packages
the
VS Code extension
panel, which bundles its own CLI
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
: on first entry the target may be a worktree of the current repository. In a repository that holds other repositories, it may also be a worktree of a repository nested inside it.
When you’re prompted
: a
path
outside
.claude/worktrees/
prompts for your approval before entering, since it moves the session’s working directory and write access to that location. New-worktree creation and paths under
.claude/worktrees/
don’t prompt. Before v2.1.206, Claude entered paths outside
.claude/worktrees/
without a prompt.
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
Results are sorted by modification time and capped at 100 files. If the cap is hit, Claude sees a truncation flag in the result and can narrow the pattern.
Glob doesn’t respect
.gitignore
by default, so it finds gitignored files alongside tracked ones. This differs from
Grep
, which skips gitignored files. To make Glob respect
.gitignore
, set
CLAUDE_CODE_GLOB_NO_IGNORE=false
before launching Claude Code.
##### Glob permission and input checks
Claude Code decides permission for a Glob call before it checks whether the search directory exists. It still runs the read-permission check for a missing
path
outside the
working directories
, so a permission prompt for a path doesn’t mean the path exists.
A
pattern
or
path
value that contains a null byte returns an error asking Claude to remove it.
#### Grep tool behavior
The Grep tool searches file contents for patterns. On macOS, Linux, and WSL, Grep is absent by default under the same conditions as Glob. See
Glob tool behavior
for when both tools are available.
Grep is built on
ripgrep
and uses ripgrep’s regex syntax, not POSIX grep. Patterns that include regex metacharacters need escaping. For example, finding
interface{}
in Go code takes the pattern
interface\{\}
.
A pattern, glob, or file type that ripgrep rejects returns an error that includes ripgrep’s diagnostic, so Claude can correct the input and search again. Before v2.1.208, Claude Code reported a rejected input as
No files found
instead of an error, even when the searched-for text existed in the target files.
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
: match count per file, followed by a total across all matching files. The total covers every match even when the tool’s
head_limit
or
offset
parameters truncate the listed per-file entries.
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
Work with Jupyter notebooks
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
On Windows, set the variable to
0
to turn the tool off. On Linux, macOS, and WSL, the tool requires PowerShell 7 or later: install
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
On Windows with Git Bash installed, denying Bash also turns the PowerShell tool off for the session. This applies to scoped rules such as
Bash(git push *)
as well as a bare
Bash
, and to rules from one of your settings files or
--disallowedTools
. Claude Code does this because a
Bash
rule doesn’t restrict the PowerShell tool, which has
its own permission rules
. With PowerShell left on, Claude could run there what your rule denies in Bash.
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
Without one of these, a scoped Bash deny rule leaves the Bash tool available, and Claude Code turns PowerShell off without a warning. A rule that removes the whole Bash tool leaves Claude with no shell tool for the session.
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
Redirection with
>
and
>>
writes UTF-8 files on PowerShell 5.1
Claude Code encodes text piped to a native command’s standard input as UTF-8
Claude Code captures error output without ANSI escape sequences
A command whose child process waits on standard input receives end-of-file instead of hanging
If
where.exe
finds no match, or
fc.exe
or
diff.exe
finds that the files differ, the result can show
Error: Exit code 1
though the command didn’t fail. You don’t need to do anything.
If a
robocopy
exit code from 1 through 7 shows as an error, the copy didn’t fail and you don’t need to do anything.
robocopy
exits with code 0 through 7 to report a result, such as files copied, and with 8 or higher when it fails.
##### Preview limitations
The PowerShell tool has the following known limitations during the preview:
PowerShell profiles are not loaded
On Windows, sandboxing is not supported
#### Read tool behavior
The Read tool takes a file path and returns the contents with line numbers.
Reading an empty file returns a notice that the file exists but its contents are empty, and an
offset
past the last line returns a notice giving the file’s line count.
Read handles several file types beyond plain text:
Images
: PNG, JPEG, GIF, and WebP files are returned as visual content that Claude can see, not as raw bytes. Claude Code resizes and recompresses large images to fit the model’s image size limits before sending them, so Claude may see a downscaled version of a large screenshot.
If Claude misses fine pixel-level detail in a large image, ask it to crop the region you care about, such as with ImageMagick via Bash, and then read the crop.
Read refuses an image file larger than 128 MB with an error that tells Claude to resize the image or export a smaller copy, then read that copy. If Claude stops at the error instead of doing so, see
File is too large to read as an image
.
PDFs
: Claude reads short
.pdf
files whole. For PDFs longer than 10 pages, it reads in ranges with a
pages
parameter, such as
"1-5"
, up to 20 pages at a time. Page-range reads render pages with
pdftoppm
from poppler-utils, so install it with
brew install poppler
on macOS or
apt-get install poppler-utils
on Debian and Ubuntu. On Windows and other platforms, install a poppler build that puts
pdftoppm
on your
PATH
. Without it, a page-range read fails with
pdftoppm is not installed
.
Jupyter notebooks
:
.ipynb
files return all cells with their outputs, including code, markdown, and visualizations. A notebook whose cells come to more than 256 KB, or more than the
token limit
, returns an error instead. Claude Code refuses to read a notebook file over 100 MB; the error tells Claude how to read a portion of the notebook instead, such as a slice of cells, with a shell command.
Read only reads files, not directories. Claude lists directory contents with a shell command such as
ls
.
Read refuses a file whose extension it treats as binary, such as
.xlsx
,
.parquet
,
.heic
, or
.zip
. Claude keeps working after a refusal: the error suggests a skill for that file type if one is available, or else a shell command or script that reads the format. If you
@
-mention
a file that Read refuses, Claude receives the file’s path but not its contents.
##### Large files
Claude can read a text file larger than a single Read call returns. By default one call returns at most 25,000 tokens, or the value you set in
CLAUDE_CODE_FILE_READ_MAX_OUTPUT_TOKENS
, and refuses a whole file over 256 KB, so Claude reads a larger file in pages with
offset
and
limit
. On Claude Code v2.1.296 or later it can instead read the whole file, or a long line range, in one call by setting
allow_large: true
when it needs to, for example because you asked for the entire file. That read is sized against the room left in the session’s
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
Claude-drafted feedback is a feedback report about Claude Code that Claude writes for you. It requires Claude Code v2.1.238 or later. Claude Code saves each draft on your machine under
~/.claude/feedback/drafts/
, and nothing reaches Anthropic until you send it. Claude drafts one with the SendFeedback tool when:
A tool or command keeps failing
It can’t help with something you asked for
You point out a mistake it made, or it notices one
You ask it to file feedback
##### What you see when Claude drafts
After Claude queues a draft, you see a card above your prompt with the draft’s title. Press
1
to review the draft, press
2
twice to send it as written, or press
0
to dismiss it. A dismissed draft stays in your queue. After you dismiss a card, Claude Code asks whether to turn Claude-drafted feedback off. It stops asking once you’ve declined twice.
By default, you see at most three cards in a session; Anthropic can adjust that limit from the server without a release. After the limit, and whenever you set
feedbackDrafts
to
quiet
, you see only a count of queued drafts in the prompt footer.
##### Review and edit a draft
Run
/feedback
with no argument to open your queue. It lists every queued draft from all your sessions, including drafts whose cards you dismissed or never saw. Select a draft to open it for review, where you can:
Edit the title, area, and details
Set
Send transcript
to
yes
or
no
. When the transcript from the session where Claude queued the draft is still available, it starts at
yes
, which sends that conversation to Anthropic;
no
sends the report only
Send the draft, discard it, or leave it in the queue for later
To write a report yourself instead, press
w
for the standard feedback dialog.
/feedback
with text after it, and
/bug
, open that dialog directly.
##### Send a draft
When you send a draft, Claude Code submits it the same way as a
/feedback
report, with the same
retention
, and deletes the draft from your machine. When you send from the card, it shows
✓ Sent
; when you send from the queue, it closes with a receipt ID.
The report carries:
Your title, area, and details
Environment info, such as your Claude Code version, operating system, and model
The IDs of recent API requests
The conversation transcript, when you left
Send transcript
at
yes
in the review screen. Sending from the card never includes the transcript
Claude Code keeps your working directory in the local draft so it can find the transcript, and doesn’t send the directory.
In
organizations with Zero Data Retention
, and in organizations with the
HIPAA configuration
applied, Claude Code leaves the SendFeedback tool out of your sessions. If a session in an organization with Zero Data Retention still offers the tool, drafts stay on your machine, and sending fails with
Feedback collection is not available for organizations with custom data retention policies.
##### Discard or keep a draft
When you discard a draft, Claude Code deletes it from your machine. A draft you leave in the queue expires after 30 days, or after
cleanupPeriodDays
when that’s shorter. The queue holds 10 drafts across all your sessions, and when Claude queues an eleventh, Claude Code deletes the oldest. When you run
/exit
with drafts from the session still in the queue, Claude Code asks whether to review them or discard them before exiting.
##### Turn Claude-drafted feedback off
Set
Claude-drafted feedback
to
off
in
/config
, which writes the
feedbackDrafts
setting, or set
CLAUDE_CODE_SEND_FEEDBACK=0
for one session. With either, Claude can’t queue drafts. To keep drafting on without cards, set
feedbackDrafts
to
quiet
instead. Administrators can set
feedbackDrafts
in
managed settings
, which takes precedence over your own setting.
##### Sessions without Claude-drafted feedback
Claude Code includes the tool in interactive terminal sessions on your own machine that use the Claude API rather than a cloud provider. It leaves the tool out of:
Non-interactive
-p
runs and
Agent SDK
sessions, which have no screen to review the queue on
Cloud sessions
, which can’t write to the queue on your machine
Sessions on
Amazon Bedrock
,
Claude Platform on AWS
,
Google Cloud’s Agent Platform
, or
Microsoft Foundry
Sessions that reach Claude through an
LLM gateway
with the gateway’s own key or token
Sessions where you set
CLAUDE_CODE_SEND_FEEDBACK=0
or
DISABLE_FEEDBACK_COMMAND=1
, set
CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC
to any non-empty value, or turned off
feature-flag fetching
Organizations that have turned off product feedback,
organizations with Zero Data Retention
, and organizations with the
HIPAA configuration
applied
Sessions where Claude Code has
stopped offering feedback after a refused report
#### Task tool availability
The task-tracking tools,
TaskCreate
,
TaskGet
,
TaskUpdate
,
TaskList
, and
TodoWrite
, are available by default only on Opus 4.7, Sonnet 4.6, Haiku 4.5, and earlier models. Wherever the tools are available, you get the four Task tools, or
TodoWrite
instead when you set
CLAUDE_CODE_ENABLE_TASKS=0
.
On every other model, Claude Code leaves the tools out unless you opt in. The same applies to a model ID Claude Code doesn’t recognize, such as a custom model name served through an
LLM gateway
. On newer models, Claude keeps track of multi-step work without a written checklist, and the tools’ definitions and reminders take up context. Without the tools, Claude adds nothing to the
task list
while it works.
If you’d like to use these tools on a model that doesn’t have them by default, do one of the following:
Export
CLAUDE_CODE_ENABLE_TODO_TOOLS=1
before you start Claude Code, for example
CLAUDE_CODE_ENABLE_TODO_TOOLS=1 claude
. Claude Code then provides the same tools on every model and every provider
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
In
background sessions
and in
cloud sessions
, Claude Code provides the same tools on every model, listed or not.
The default set described here applies in Claude Code v2.1.268 and later.
##### Task-tracking tools in subagents and agent teams
A subagent has the task-tracking tools only when your session has them, whatever model the subagent runs. An in-process
agent team
teammate has the task-tracking tools when your session does. A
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
: Claude Code passes the teammate a fixed set of environment variables that doesn’t include the one you exported. To set it for the teammate too, start your session by running
claude --settings '{"env":{"CLAUDE_CODE_ENABLE_TODO_TOOLS":"1"}}'
in your shell. The teammate also gets your
--settings
value.
--tools
naming the task-tracking tools
: the teammate has them on any model.
A task-tracking tool missing from
--tools
or named in a deny rule
: the teammate lacks that tool.
Without the Task tools, an agent coordinates with its team through messages instead of the
shared task list
.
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
can also reach the domain, unless a
sandbox lock
makes the sandbox ignore the rule.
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
, Claude Code ignores the rule. Ask your administrator to add it to managed settings.
Prompts continue after you add the domain to the sandbox’s
allowedDomains
WebFetch doesn’t read that list, so add a WebFetch allow rule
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
in the session and check the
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
, and Microsoft Foundry. On Google Cloud’s Agent Platform it works with Opus 4, Sonnet 4, Haiku 4.5, and later models. Amazon Bedrock doesn’t expose the server-side web search tool.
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
Whether Claude must read an existing file in the current conversation before overwriting it depends on the model and the file:
Claude Opus 4.6, Claude Haiku 4.5, and older models always require the read, so a Write to an unread existing file fails with an error.
Newer models can overwrite a file they never read this session under the same conditions as
read-before-edit
: reading it wouldn’t need a permission prompt and the Read tool is available.
Jupyter notebooks, and files Claude has read only partially with a
PARTIAL view
notice
, require the read on every model.
This constraint doesn’t apply to new files.
Viewing the file with Bash also satisfies this requirement under the same rules described in
Edit tool behavior
.
For partial changes to an existing file, Claude uses Edit instead of Write.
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

#### 2.1.334

- Added a search box to `/model` when the list has more than 25 models, matching names and model IDs; press ↓ for `s` and number keys (anthropics/claude-code#99239) (anthropics/claude-code#107237)
- Windows: Added `/desktop` and `claude --desktop` on Arm computers
- Added an Auto-compact window row to `/config` to see and change the size that `/autocompact` sets
- Self-hosted runner: Added `--health-host 127.0.0.1` to the orchestrator, for its health and metrics pages
- Added `placement: "full"` and `Client` `autoFocus` so a mod's pane can fill the terminal in fullscreen mode until you press Esc, with its `Client` taking keys from the start
- Added `cacheWrite5m`, `cacheWrite1h` and, for Haiku 5.5, `longPrompt` to `modelPricing`, and `cache_write_5m`, `cache_write_1h`, `long_prompt` to gateway `pricing.overrides`; old keys still work
- Added folder-level REVIEW.md support to `/code-review`: local reviews also follow REVIEW.md files in folders above a committed change
- Gateway: Added `claude gateway --config <file> --check config` to check a config file without starting, and a start now reports a bad managed policy before it connects to Postgres
- Fixed requests failing with thinking turned off on models that don't accept turning it off: Claude Code now resends without that setting, so the model may think on those requests
- Fixed sessions with an mTLS client certificate switching to expired or unusable certificate files on disk after a single temporary HTTP 400 certificate error
- Fixed worktrees starting from the wrong branch or local HEAD after Claude moved into another repository, and with `--worktree` in some bare repositories whose default branch isn't `main`
- Fixed resuming an unchanged worktree dropping an unpushed commit that only its branch still had
- Fixed a plugin's SessionStart hook being skipped in terminal and background sessions when the plugin finished loading after the session started; a mod on that event can now hear it twice
- Fixed plugins enabled through `--settings` or user settings not loading on the second start of a new machine, including resumed and background sessions
- Fixed sessions stuck behind a gateway that rewrites API errors: an unknown 400 or 422 is silently resent, then without earlier thinking; `CLAUDE_CODE_DISABLE_REPLAYED_THINKING_PROBE=1` turns it off
- Fixed needless auto-compaction, or a false "Prompt is too long" error, after a response hit the output token limit before it wrote any text
- Fixed a session failing on every request after Claude called a tool with an input that is not an object
- Fixed most cases of Claude Code exiting when a session holds a message it can't display: that message now shows a placeholder
- Fixed `/context` drawing the compact buffer as used space when auto-compact is off
- Fixed `/ide` and auto-connect not finding the editor on Linux hosts with no `ps` installed
- Fixed the computer use permissions panel: it now updates as you grant each permission, names your terminal, and opens one window for Accessibility
- Fixed Claude asking which design system to use for every deck or design after you turned your organization's default design system off for yourself
- macOS: Fixed `git` failing certificate checks in sandboxed commands when a corporate CA is trusted through the keychain or `NODE_EXTRA_CA_CERTS`
- Fixed /compact and auto-compact sometimes keeping the model's draft notes in front of the conversation summary
- Self-hosted runner: Fixed a runner or orchestrator hanging forever on a call that never finishes, and a stopped runner staying alive: each call now ends after 60 seconds by default
- Fixed `prompt.attachment` hooks not being asked again on resume after their plugin was updated
- Fixed a failing telemetry collector or signal on the Claude apps gateway dropping exports to other collectors and signals and repeatedly delaying model requests
- Fixed `claude plugin update` not saying that a plugin's npm or bun packages could not be installed when the plugin is a folder of its marketplace's repository
- Fixed OTLP/HTTP exports in Claude Desktop sessions still sending an expired sign-in token after the token was renewed
- Fixed `/design-sync` showing no component previews for Storybooks that use CSF factories (`preview.meta`, `meta.story`)
- Remote Control: Fixed it turning back on by itself after you switched it off in `/config` while it showed a sign-in failure
- Fixed the PowerShell permission prompt showing thousands of characters of encoded text when PowerShell couldn't be started
- Fixed `/design-sync` refusing to run in a signed-in session after a Claude Code process of this version or later ran on the same machine with an API key
- Fixed Remote Control and self-hosted runner sessions exiting when a message from their host arrived in two parts
- Fixed @-mentions picked from the menu finding no agent when the agent's name contains "agent-"
- Fixed `/cd` not loading the new folder's CLAUDE.md after entering and leaving a worktree
- Fixed `claude -p --resume` failing with no message for a session title that contains a colon
- Fixed `claude purge` reporting success when the history file is a symlink: it now reports that item as not deleted and says where to remove the prompts
- Fixed `/export` never finishing after a subagent ran when a mod draws assistant messages
- Fixed Stop being ignored for up to a minute in cloud sessions waiting for refreshed credentials
- Fixed a running workflow's progress not being saved after the session moved to another folder or worktree
- Fixed `--continue` not restoring the permission mode and worktree of a session that held only slash commands
- Fixed a branch made with `/branch` under `--agent` losing the agent when resumed
- Fixed `/model` not naming the effort level in screen reader mode
- Fixed saving a plugin's options turning an untouched list option into one string
- Fixed plugin install records: a failed read of the list during an install no longer drops other plugins' records, and project or local installs are recorded for the launch folder after a shell `cd`
- Fixed hold-to-talk voice dictation losing the last words when Space was pressed or held again while "Transcribing…" was showing
- Fixed `/design-sync` stopping with "still connecting" when run as the first prompt (`claude /design-sync`): it now waits up to 10 seconds for the connection
- Fixed `/design-sync` refusing to publish large design systems to Claude: it now takes up to 4,080 files, up from 1,024
- Fixed `.worktreeinclude` skipping files whose names are not ASCII
- Fixed Code Mode drawing tool calls as empty rows, hiding a script's error, and calling a finished script lost after a resume, when a mod adds to or rewrites tool results
- Fixed Code Mode counting a script's tool calls toward the context size, which caused early compaction, and sending an image or PDF again after the API rejected it
- Fixed Code Mode freezing the terminal while checking a script's `rm` of many files, refusing a hook-allowed MCP skill, and showing an MCP call as called after you pressed Esc at its permission prompt
- Fixed subagents in Code Mode failing again in 2.1.333 with "Agent stalled" and losing their command when a script ran for more than 10 minutes
- Fixed some cases of Code Mode scripts overwriting an outside edit of a file after `/compact`
- Fixed settings changes going unnoticed when the file was replaced just as Claude Code began watching it
- Fixed MCP servers causing high CPU use when they ask for a zero retry delay and keep closing their event stream, and memory growing each time a connection drops and reconnects
- Windows: Fixed official plugin marketplace updates failing when another program briefly held one of its files
- Fixed one-line JSON tool output not expanding on click in fullscreen mode
- Fixed several Skill calls in one reply each re-sending the agent list and MCP server instructions
- Fixed Vim mode's `p`, `x`, `s`, `r`, `~`, text objects and Visual-mode edits breaking an image or pasted-text placeholder, which dropped its content from the prompt
- Fixed Vim mode keys acting unlike Vim: `b` skipping empty lines, `db` joining lines, `dF` taking an extra character, `ci"` at escaped quotes, `;` after `t`, and arrow keys after `r` or `f`
- Fixed Markdown table borders out of line when a cell holds a tab, an ideographic space or a no-break space, and MCP tool results out of line when their keys have wide characters
- Fixed the cursor landing one character off on wrapped prompt lines that start with a full-width space
- Fixed MCP forms blocking Accept after a valid pick, a pasted date such as “tomorrow” staying marked invalid, and a typed date being replaced by an older answer
- Fixed the reason being left out when an Agent SDK `PreCompact` callback hook blocks a compaction
- Fixed the git commands printed by `claude plugin tag` failing when the repository path has a space
- Fixed `claude plugin details` not listing agents that `plugin.json` names by file (anthropics/claude-code#99999)
- Fixed `/memory` naming `~/.claude/CLAUDE.md` when `CLAUDE_CONFIG_DIR` points elsewhere (anthropics/claude-code#113013)
- Fixed missing checkboxes on task list items that start with a heading, quote, list or code block
- Fixed the Grep tool's description naming an `include` parameter that doesn't exist (anthropics/claude-code#112938)
- Fixed the LSP tool showing results from git-ignored files with non-ASCII names, and wrong paths on Windows for servers that encode the drive colon as `%3A`; ignored files are now left out there too
- Fixed `/stats` leaving out today where daylight saving time skips midnight, and showing no models after switching date range while scrolled
- Fixed files that start with a UTF-8 byte-order mark being misread: `.mcp.json` in `/team-onboarding`, custom themes, a plugin's `.lsp.json` and `claude gateway`'s managed settings
- Fixed colors being lost in command output (some 256-color and true colors, or any sent with underline) and, for colors written with colons, on the later lines of a multi-line status line
- Fixed `/plugin list` marking a working plugin as "couldn't load" when a namesake from another marketplace failed, and a disabled favorite being listed twice in the Installed tab
- Fixed `/hooks` showing no hooks for an event whose plugin hooks have a matcher it does not take
- Fixed a stray icon and misaligned row in the `/` menu for commands named `agent-*`, `file-*`, `mcp-resource-*` or `mcp-template*` (anthropics/claude-code#73911)
- Fixed `/remote-env` reporting success when the setting couldn't be saved
- Fixed path suggestions, in the prompt and the `/add-dir` dialog, showing results for older text over what you typed since
- Fixed stream-json input: a user message whose `uuid` is null is handled as one without a uuid
- Fixed scheduled tasks with a cron step over 59 minutes or 23 hours being listed with an interval they do not run at
- Fixed sign-in waiting forever when its sign-in page could not be shown
- Fixed voice dictation falling back to English when the language is Norwegian Bokmål or Nynorsk
- Fixed full-width digits not choosing an option in questions with previews
- Fixed importing MCP servers from Claude Desktop giving two servers the same name
- Fixed WebFetch not converting pages whose content type is written in capitals, and reporting "Command failed with no output" when it could not connect to a host with several addresses
- Fixed `claude auth status` reversing Hebrew and Arabic folder names, which left the VS Code session history empty (anthropics/claude-code#99816)
- Fixed `claude -p --continue` exiting with no message when the previous conversation could not be loaded
- Fixed Bash reporting a failure when a grep, rg, diff or git diff with a variable set before it, such as `LC_ALL=C grep`, finds no match, except after `&&`
- Fixed `CwdChanged` and `FileChanged` hooks: `watchPaths` from HTTP hooks being ignored, and a slower hook from an earlier `cd` replacing the paths of a later one
- Fixed agent team messages showing "[invalid id]" as the pane ID under cmux (anthropics/claude-code#112605)
- Fixed `/insights` failing when a saved session contains a tool call with no name (anthropics/claude-code#101933)
- Fixed Read numbering a file's lines from 0 when it is called with offset 0
- Fixed the Agent SDK blaming a libc mismatch when `cwd` does not exist (anthropics/claude-code#97275)
- Fixed Glob and Grep finding nothing for a pattern that starts with `./`, and Grep for a list with a brace pattern, such as `*.{ts,tsx},*.js`
- Fixed wrong line numbers after the first change in the snippet Claude is given when a file it read changes on disk
- Fixed a user's shell alias named `hash` or `typeset` running in every Bash command (anthropics/claude-code#101498)
- Fixed a plugin from a claude.ai-hosted marketplace refusing to update or download again in another project where it was enabled
- Fixed the Bedrock setup's profile picker listing `[services …]` and other sections of `~/.aws/config` that are not profiles
- Fixed nested braces in a rule's or skill's `paths` (such as `src/{a,b/{c,d}}/*.ts`) expanding wrongly, so some of the files they name never matched
- Fixed NotebookEdit reporting a markdown cell as a code cell to hooks and SDK hosts
- Fixed Read sending a notebook's output image with the wrong format when its bytes don't match its saved type
- Fixed `${user_config.KEY}` in plugin skills and agents not using the option's declared default
- Fixed an agents view row going back to "needs input" when a suggested reply was saved while its question was being answered
- Fixed Claude Code hanging after the worktree exit question when a later step failed
- Fixed the LSP tool giving the line of an annotation or comment instead of the symbol's name
- Fixed /resume renaming or previewing the wrong session after collapsing and reopening its group
- Fixed `--tmux` and `--worktree` after `--`, or as another flag's value, being read as flags (anthropics/claude-code#111498)
- Fixed a background session's status being undone by a `/clear` or `/cd` saved at the same moment
- Fixed teammates and TaskCompleted hooks getting a task's old subject or description when the same update changes it
- Fixed pasted text being swallowed when a key chord such as Ctrl+X was waiting for its second key
- Fixed a false "matches no known tool" warning for `Cd(...)` deny rules (anthropics/claude-code#104546)
- Fixed IDE diagnostics being lost for a whole turn when the IDE's reply contained a malformed entry
- Fixed an agent team teammate no longer showing that it waits for its lead's approval when an earlier tool call of the same turn was answered first
- Fixed LSP tool calls wrongly reporting no server for a file during a plugin reload, and plugin language servers that list an upper-case extension such as `.R` getting documents as plain text
- Fixed Edit writing curly quotes into code when the text it replaced was given with a `\u2019`-style escape
- Fixed a freeze when opening the transcript after tool output with very deeply nested JSON
- Fixed skills not reloading when their folder is located under a `.git` directory
- Fixed /teleport, /autofix-pr and cloud agents asking you to log in right after your login was refreshed
- Fixed a cloud session's worker skipping SessionEnd hooks when its session was archived
- Fixed files attached to the message Claude was working on, other than images, going missing when a cloud session moved to a new container mid-turn
- Fixed sessions with more than 4,096 skills resending the skill list and losing prompt cache on every resume
- Fixed some plugin installs using far more disk space than the plugin needs: past a limit, the plugin is now refused with an error
- Fixed macOS's dialog for installing the developer tools opening when a mod runs git on a Mac that doesn't have them
- Improved Claude apps gateway logs: fewer warnings when Postgres or an upstream is down, none when a client disconnects before the reply starts, and the model in some refused requests' audit rows
- Improved the account email check: it now also refuses your git email as a client's identity, and runs with an API key, Bedrock or Google Cloud's Agent Platform; disable the Privacy plugin to stop it
- Improved the Claude apps gateway to warn at startup when a managed MCP server holds a `${...}` placeholder that Claude Code would send as written
- Improved adding a GitHub event to a cloud scheduled task: Claude now knows the request's fields and events, so fewer attempts fail
- Changed auto-compact's per-model auto setting to near 400K on most current 1M models, `-p` and SDK runs too (rolling out; on now with third-party providers or telemetry off); see `/autocompact`
- Changed Grep to apply fewer ignore files in some sessions, so it can show files that they used to hide
- Changed managed `PostToolUse` hooks so that when a tool can't use a rewrite, Claude gets an error that says so; return the tool's own output shape to keep the rewrite
- Changed `--system-prompt` with a `__SYSTEM_PROMPT_DYNAMIC_BOUNDARY__` line on Bedrock, Agent Platform, Foundry, gateways or with experimental betas off: the text above it gets its own cache breakpoint
- Changed the survey's question on sharing the session transcript: Yes is now y then Tab
- Changed `/design-sync` to say why when a session can't publish your design system to Claude, and to publish with telemetry off too
- [VSCode] Added an "Open diff" link to edit and write permission cards in chats opened from the session list, except in the new look
- [VSCode] Added Remove, Edit and Send now for queued messages in the new look
- [VSCode] Added a Try again button under replies that failed on a server error, overload or lost connection, in the new look
- [VSCode] Added Quote and Side question for text selected in a reply, as buttons, in the right-click menu and in the Command Palette, in the new look
- [VSCode] Added a button in the new look that jumps back to the bottom of the conversation after scrolling up
- [VSCode] Added a count of changed lines in the chat header and a "Review Session Changes" command that open the files Claude edited in a session in one diff tab
- [VSCode] Added Mermaid diagrams in Claude's replies in the new look, with Show source to read their text and a button that opens them in an editor tab
- [VSCode] Added a box at the start of each scheduled task round in the new look, with its time and prompt
- [VSCode] Added "Turn off new look…" to the command menu of the new look
- [VSCode] Added Ctrl+Shift+Enter (Cmd+Shift+Enter on macOS) for the "allow more" answer of a permission prompt where it asked for a click, and made its ignored-key notices reach VoiceOver sooner
- [VSCode] Added a row in the new look that shows when Claude is still writing a file, an edit or a command
- [VSCode] Added a dot on the Session history button and a "Needs input" label in the history, in the new look, for a session you switched away from that is waiting for you
- [VSCode] Fixed the sign-in screen briefly appearing over a working sign-in after a settings change
- [VSCode] Fixed display in the new look: plugin bars and pictures cut off in short panels and wide tabs, the chat jumping under plugin rows, and long chats looking empty while they open
- [VSCode] Fixed the diff tab for a proposed edit opening over a chat in an editor tab
- [VSCode] Fixed a session's automatic title replacing the name being typed while renaming it in the session list
- [VSCode] Fixed an agent's transcript showing text meant for Claude around its subagent's report in auto mode
- [VSCode] Fixed plugin drawings: links lost keyboard focus and clicks at each redraw, and drawings did not show on `/compact` output or a canceled compaction in the new look
- [VSCode] Fixed messages looking sent while they waited behind a plugin's question in the new look; they now show as queued and can be edited or removed
- [VSCode] Fixed the extension's background helper process counting as a session in the `claude_code.session.count` metric and admins' usage analytics
- [VSCode] Fixed "Open Claude in Terminal" missing screen reader mode when showing the updated terms, and screen readers stopping on the separator dots of banners in the new look
- [VSCode] Fixed "Edit prompt and retry" on a paused response replacing the text in the message box
- [VSCode] Fixed Accept and Reject Proposed Changes doing nothing from the command palette with more than one window
- [VSCode] Fixed raw `<pasted_content>` tags showing in prompts after forking or rewinding a session
- [VSCode] Fixed the mode button in the new look saying "Manual" during a slow start when the session then ran in another mode
- [VSCode] Fixed charts staying hidden for a minute when a long session opens on a slow computer, and Shift+click or drag selection failing after Select All just after a chart was drawn
- [VSCode] Fixed Yes on a permission request ignoring clicks until the mouse moved in the new look
- [VSCode] Fixed Cmd/Ctrl+Esc doing nothing on the Welcome page, in an empty window, or while signed out
- [VSCode] Fixed typing being interrupted when a request for more usage is answered late
- [VSCode] Fixed Windows paths in replies and plans losing the backslash before folders such as `.claude` or `__tests__` in the new look
- [VSCode] Fixed the session list closing after a window reload
- [VSCode] Fixed the extension not starting when a floating editor window was slow to reopen
- [VSCode] Fixed diffs in the new look: blank at first and closed by a second click, removed lines faint in some themes, string colors below a docstring, and code wrapping inside `->` or `--force`
- [VSCode] Fixed `chat.editor.fontSize` values of 12 and 14 in the user settings.json being ignored in the new look
- [VSCode] Fixed the limit-reached banner in the panel calling the weekly limit "weekly Sonnet limit" on Pro and Enterprise plans
- [VSCode] Fixed Yes on a file edit in the new look dropping changes made in a read-only diff tab by Replace All or by another extension
- [VSCode] Fixed failed tests, builds, type checks and linters piped through commands such as `head` or `tail` showing as passed in the new look
- [VSCode] Fixed chats losing your shell's `OTEL_EXPORTER_OTLP_ENDPOINT` when a window reopens on a Claude Code chat with GitHub Copilot Chat on and its OpenTelemetry export off
- [VSCode] Fixed unanswered Consumer Terms showing as a crash: the panel now says what to do and how to answer them
- [VSCode] Fixed the Learn Claude Code checklist asking people in Auto mode to switch to Edit automatically, and renamed that step
- [VSCode] Fixed the usage limit banner in the new look still saying the limit was hit after it had reset, and added a note to its warning when usage credits are on
- [VSCode] Improved how failures show in the new look: failed slash commands, edits, reads and MCP calls, blocked tool calls and crashes now say plainly what went wrong, and steps that never ran say so
- [VSCode] Improved the working line in the new look: it shows the elapsed time and says when Claude is thinking, Claude Code is starting, a slow Stop hook runs or the server is overloaded or silent
- [VSCode] Improved agents in the new look: rows name the agent and its task, the agent map shows each working one's latest step and folds earlier ones, and a finished agent's card shows its report
- [VSCode] Improved permission cards for commands in the new look: many now say why a command can't be checked or needs care
- [VSCode] Improved the model menu in the new look on Bedrock: application inference profile ARNs show as a model family or a short ID, with the full ARN in the tooltip
- [VSCode] Improved how fast long conversations finish loading in remote windows (SSH, WSL, containers) on Pro and Max plans with no mods installed
- [VSCode] Improved the permission card in the new look: the row above it takes less room, so more of Claude's reason shows
- [VSCode] Improved reading in the new look: the `/` menu shows what each command does, links show where they lead, and code in your messages and in Claude's questions shows as code
- [VSCode] Improved MCP results in the new look: one or two pictures now show first instead of behind a long text
- [VSCode] Improved tool rows in the new look: JSON lists of records show as tables, plans show their titles, Claude in Chrome steps take one line, and `git diff` wraps changed lines
- [VSCode] Improved the speed of opening chats with very long turns, of replies with many code blocks, tables or formulas, and of copying long chats with a dark theme in the new look
- [VSCode] Improved your messages in the new look: deeply nested @-mentioned files show by name, and prompts from plugins, `/loop` or a scheduled task name their sender
- [VSCode] Improved command rows in the new look: changed files in `git status`, the failing line of a Python traceback, file names in PowerShell lists and commands after an inline script stay in view
- [VSCode] Improved command answers in the new look: `/code-review` findings get a row each with a file link, plain confirmations read as notes, and `/skill-doctor` columns stay lined up
- [VSCode] Improved lists in the new look: older models fold under "More models", claude.ai connectors you never connected fold behind one row, and low, wide panels and questions show more rows
- [VSCode] Improved the mode menu's descriptions of Manual, Edit automatically and Auto
- [VSCode] Improved background work in the new look: a Show output link opens live output and Stop, rows name the command, and monitor events show the line caught
- [VSCode] Changed the limit on grouped sessions from 1,000 to 10,000 per project, and added a notice when adding to a group would exceed it
- [VSCode] Changed diffs to open beside the conversation when Claude is alone in a local window of its own that is 800 px or wider, so that they no longer hide the request
- [VSCode] Changed usage reset times to follow VS Code's display language when the time format setting is left at its default
- [VSCode] Changed the MCP servers dialog to offer Reconnect before Authenticate for a server that failed to connect
- [VSCode] Changed the panel to say "session" instead of "conversation" or "chat" in menus, dialogs and notices, and the "New Conversation" command to "New Session"
- [VSCode] Changed the open file's path to go with your next message right after VS Code starts or reloads, not only after a click in it; `claudeCode.attachOpenFile` turns it off
- [Claude Code on the web] Added a Git providers setting, off by default, that lets Team and Enterprise Owners limit which GitHub organizations and personal accounts can be linked to their organization
- [Claude Code on the web] Added One-time and Custom to the frequency menu in the New scheduled task dialog, so a cloud Claude Code task can run once or on a cron schedule
- [Claude Code on the web] Added a confirmation before Rewind in a cloud session, where there's no Undo, with a "Don't show again" option
- [Claude Code on the web] Added the environment and machine names and IDs to `/status` in your sessions on self-hosted environments, with a copy button for each ID
- [Claude Code on the web] Added a confirmation before regenerating or deleting a scheduled task's API token
- [Claude Code on the web] Added a warning in a self-hosted environment's admin details when some runners are too old for a model; it names the model and the minimum Claude Code version
- [Claude Code on the web] Fixed the Files pane saying "No matching files" when a running cloud session didn't answer the search in time; it now says the search failed and offers Try again
- [Claude Code on the web] Fixed a new cloud session sometimes starting without environment variables or a setup script you saved after you began typing your first message
- [Claude Code on the web] Fixed typing a new date for a one-time scheduled task clearing the whole date as soon as you started on the year
- [Claude Code on the web] Fixed scheduled tasks sometimes skipping a run when a saved GitHub token expired just as the run was due; the token is now renewed and checked again
- [Claude Code on the web] Fixed API calls that use a network secret failing with a 502 error when the API took over 30 seconds to start responding; it now has up to 5 minutes
- [Claude Code on the web] Fixed cloud environment variable values that run into an unquoted #, such as COLOR=#fff, being silently cut on save; Save now stops and tells you which line to fix
- [Claude Code on the web] Fixed the branch list for a new cloud session: Enter now picks what you typed or the only match, and your pick stays across Anthropic-hosted environments on one repository
- [Claude Code on the web] Fixed the Archived tab of your sessions sometimes listing only the cloud session you had just archived, with your older archived sessions missing
- [Claude Code on the web] Fixed the browser's Back button opening a not-found page after you delete a scheduled task from its own page
- [Claude Code on the web] Fixed the browser's Back button dropping unsaved changes in the scheduled task dialog without asking; for Claude Code tasks it now asks first
- [Claude Code on the web] Fixed most cases of an open cloud or Remote Control session switching back to the model picked there after the model was changed on another device
- [Claude Code on the web] Fixed images, very large diffs and files only renamed sometimes missing from a cloud session's Changes pane; they are now listed without a diff
- [Claude Code on the web] Fixed paused self-hosted sessions left open in the browser not resuming when you click or type in the message box, and Rewind to here failing in some of them
- [Claude Code on the web] Fixed choosing Private for a session showing an error when you had already stopped sharing it, such as in another tab
- [Claude Code on the web] Fixed scheduled tasks: Save grayed out while typing GitHub filter names, a one-time task's name or instructions not saving after it ran, and some notifications opening Home
- [Claude Code on the web] Fixed a message to a cloud session being sent without an attached file when its upload failed; the message and file now stay in the box so you can try again
- [Claude Code on the web] Fixed `gh api --paginate` failing after the first page of a github.com repository's list, such as its issues, in cloud sessions
- [Claude Code on the web] Fixed the new session page switching to an Anthropic-hosted environment after your organization's default self-hosted one was deleted; it now asks you to choose
- [Claude Code on the web] Fixed some crashes and failed starts in a self-hosted environment showing as an API or sign-in error; the card now says Claude Code stopped or couldn't start
- [Claude Code on the web] Fixed the settings button on a cloud environment's row in the environment menu being hidden from screen readers
- [Claude Code on the web] Fixed a one-time scheduled task's time resetting to 9:00 AM when you edit it to repeat daily or weekly; the form now starts from the task's saved time
- [Claude Code on the web] Fixed an open cloud session sometimes looking idle with no Stop button after a message from another device, or being marked read while you were away
- [Claude Code on the web] Fixed Add repository in a cloud session saying no repositories were found when GitHub isn't connected; it now asks you to connect GitHub
- [Claude Code on the web] Fixed some cloud sessions started from an uploaded local repository resuming outside it after another repository was added; they now resume in the uploaded one
- [Claude Code on the web] Fixed cloud sessions watching a GitHub pull request often getting a second update with nothing new in it after a reviewer left inline comments without a summary
- [Claude Code on the web] Fixed connectors failing to connect in some older cloud sessions when you reopen them
- [Claude Code on the web] Fixed a false HTTP 403 error sometimes appearing in cloud sessions when git rejected a push because the remote branch had newer commits
- [Claude Code on the web] Fixed the Enable notifications prompt opening while you type in a session, which could lose some of your words; it now waits until you pause with the message box empty
- [Claude Code on the web] Fixed a scheduled task losing the GitHub trigger you had just added when saved with a blank filter condition; Save now stops at the blank condition
- [Claude Code on the web] Fixed some cloud sessions not offering Create PR for commits pushed after their pull request merged
- [Claude Code on the web] Fixed some background tasks in a self-hosted session still counting as running after the session lost its runner; most now show "Not connected"
- [Claude Code on the web] Fixed some new cloud sessions failing to start because the branch you last picked had since been deleted on GitHub; they now start from the repository's default branch
- [Claude Code on the web] Fixed clicking the X or Edit on a waiting message in a cloud session being refused when the message box already had a draft; the message's text now usually joins the draft
- [Claude Code on the web] Fixed Free accounts being sent to the plans page on the web when opening a session someone shared by link; they can now usually read it
- [Claude Code on the web] Fixed archiving a cloud session sometimes stopping its background tasks without asking; Archive now usually asks first when one is still running
- [Claude Code on the web] Improved scheduled task status: the list can say a cloud task's last run failed, didn't run or needs input, and History can say why a run failed
- [Claude Code on the web] Improved the Allowed domains box in cloud environment settings: it grows to show more of your list instead of scrolling after a few lines
- [Claude Code on the web] Improved a self-hosted environment's admin details: any session's row opens to show its ID and any runner, and runner IDs now wrap instead of being cut off
- [Claude Code on the web] Improved revoking a self-hosted session's or runner's token in admin settings: a message now says that the token was revoked
- [Claude Code on the web] Improved the Default environment list in admin settings: environments are grouped under Anthropic-hosted and Self-hosted headings
- [Claude Code on the web] Improved cloud sessions with several repositories: the Changes pane names the repository and can switch it, and diff comments now usually tell Claude which one
- [Claude Code on the web] Improved the scheduled task dialog: templates on the Scheduled tasks page usually open it filled in, and the repository usually sits below Trigger, not in Advanced settings
- [Claude Code on the web] Improved scheduled tasks: most cloud runs link back to their task, and a task's page labels a connector that needs connecting or was removed
- [Claude Code on the web] Improved asking Claude in a cloud session which repositories you can add: the list can now include GitHub Enterprise Server ones once you've connected your account there
- [Claude Code on the web] Improved opening files in a cloud session that isn't running: file links in the chat and Open file in the Changes pane can now start the session, then open the file
- [Claude Code on the web] Changed unlinking a GitHub account to no longer turn off members' own scheduled tasks on its repositories; those run under Claude's agent identity are still turned off
- [Claude Code on the web] Changed renaming a cloud run of a scheduled task to rename only that run; before, it could rename the scheduled task too
- [Claude Code on the web] Changed cloud scheduled tasks you set up manually on claude.ai/code without a repository: most new ones are now Claude Code tasks that open there, not Chat tasks
- [Claude Code on the web] Changed new cloud sessions on a repository to start without waiting for a descriptive branch name; if none is ready, the branch gets a random-word name
- [Remote Control] Fixed Send now on a waiting message ending background subagents in sessions started with `claude remote-control` (v2.1.321 or later); they now keep running
- [Remote Control] Fixed the Stop button coming back in some sessions, with nothing running, after you press Stop at claude.ai/code while Claude is replying
- [Remote Control] Fixed some files in a session's Changes pane failing to open, or opening the wrong file, when Claude Code was started in a subfolder; requires Claude Code v2.1.292 or later
- [Remote Control] Fixed some sessions on a default branch other than main being compared with main, which could list changes the session never made and offer Create PR
- [Remote Control] Changed archiving a working, connected session from its menu to ask first; the question says the session may keep running on your computer
- [Claude Tag] Added a read-only list of GitHub repositories to a Slack channel's Configure page for people who can't edit the list there
- [Claude Tag] Added a Connected apps section at the top of Claude Tag admin settings that shows your Slack connection, with a button to manage it
- [Claude Tag] Added "Copy settings to…" to the menu on Slack workspace and channel pages in Claude Tag admin settings, to share access bundles attached there with other workspaces and channels
- [Claude Tag] Fixed a channel's or workspace's Environment setting naming your organization's default when the workspace or Slack page sets another; it now says where it's inherited from
- [Claude Tag] Fixed the Configure page not offering channel managers a way to create the channel's own access bundle when another bundle was already attached to the channel
- [Claude Tag] Fixed `MCP_TOOL_TIMEOUT` set in a cloud environment's variables being ignored in nearly all sessions Anthropic hosts
- [Claude Tag] Fixed a custom connector's page in Claude Tag admin settings showing "This connector isn't connected any more" after you changed its hosts; it now opens at its new host
- [Claude Tag] Fixed bundle summaries in Add a channel rule and Auto-join channels leaving out connectors and domains; they now count a bundle's connectors, repositories and allowed domains
- [Claude Tag] Fixed typing a date in the Hour field on the Network events tab of Claude Tag's Activity page; each keystroke was rewritten and could leave the wrong date
- [Claude Tag] Fixed limit boxes on Claude Tag's spend limits page dropping a typed comma, so 62,50 became 6250; 62,50 now shows an error and can't be saved
- [Claude Tag] Fixed headings in a Slack message from Claude sometimes turning into plain text when Claude edited that message later
- [Claude Tag] Fixed Stop in a Slack channel thread sometimes stopping Claude's other work in the channel when pressed while Claude was still starting
- [Claude Tag] Fixed lost edits: leaving the spend limits page with an unsaved organization-wide or default limit asks first, and holding Backspace to clear text keeps saved Blocked channel patterns
- [Claude Tag] Fixed a Slack thread sometimes staying silent when Claude starts a task there from the channel and fails right at the start; Claude now posts a failure notice
- [Claude Tag] Fixed untagged replies in a channel thread sometimes never reaching Claude while its session was restarting after a self-hosted runner failed; they now reach the next runner
- [Claude Tag] Fixed Claude's Slack notice that its environment isn't available linking to a page without that setting; it now links Claude Tag settings
- [Claude Tag] Fixed Slack still showing "Working…" and Stop after a thread's first message was deleted, and the Home tab's model menu listing some models by raw ID
- [Claude Tag] Fixed OAuth client-credentials and JWT-bearer connections failing when the provider's token response gives the token's lifetime as text instead of a number
- [Claude Tag] Improved adding plugins and skills to a Slack channel or workspace in admin settings: Owners and some admins can now search the rest of the organization's library there
- [Claude Tag] Improved Claude's "Your Claude connection expired" message in Slack: pressing Reconnect Claude account after its link expired can now also get you a private reply with a new link
- [Claude Tag] Changed Personal connectors in Claude Tag admin settings from a row with an Edit dialog to a tab of their own under Claude's access
- [Claude Tag] Removed the earlier Claude in Slack app's remaining answers in workspaces not connected to Claude Tag, Pro and Max accounts included; most people now get a notice instead
- [Code Review] Fixed Code Review's Add a repository dialog letting you select a repository already on your list when its GitHub name has capital letters; it's now checked and grayed out
- [Code Review] Improved the Repositories table in Code Review settings: it shows the review level for repositories reviewed through their GitHub organization, and opens to repositories you add

#### 2.1.333

- Added REVIEW.md support to `/code-review`: local reviews now follow the root REVIEW.md on your repository's default branch
- Added the ability for Claude to stop one running agent of a workflow while the others continue
- Gateway: Added `error.details.error_code: spend_limit_reached` to the 429 for a user's reached spend limit
- Added `CLAUDE_CODE_DISABLE_POWERSHELL_PARSER_OVERLAP=1` to stop a slow PowerShell parser before its retry starts, so the two don't run together
- Added a notice when a held message from another session expires unanswered
- Self-hosted runner: Added a one-time notice to a subagent resumed by a new Claude Code process, on any runner, that earlier unpushed file changes may be gone
- Added a `Runs` list to `claude plugin validate` for the commands and servers that a plugin's or marketplace's own files name
- Added a Built-in tab to `/plugin` that lists built-in plugins by group with plain names, and shows the ones your organization's settings lock on or off
- Added the ability for any mod to send its own records to your OpenTelemetry collector, as `claude_code.plugin_event`
- Added the names a mod registers to `claude plugin validate --json`, with a mark on calls that may register other names
- Added `consent` to `$.prompt.submit` and `next.origin.isByPerson` for mods: a prompt sent in answer to your press, typed command or answer counts as a turn you started
- Added `wait: false` to `$.prompt.submit` for mods: the prompt enters the running turn at its next step instead of waiting for the turn to end
- Added `CommandRow` so mods can draw a command's slash menu label
- Added `session.end` for mods when Claude Code restarts itself (as on /tui) and, with the new reason `unload`, when the mod's plugin is turned off or uninstalled
- Added `lasts: "transcript"` to `$.state.set`, so a mod's value comes back on resume and fork, follows a rewind and survives compaction
- Added drawing for the rows a mod names: the terminal raises `ui.render` at the row's name and shows one dim line of its text where no mod draws it
- Added `name` and `data` to the rows a mod appends with `$.session.append`, read back with `$.session.messages({ name })`; a named row may have no content
- Added `$.ui.render` so a mod can draw a component that other mods wrap, restyle or replace
- Added `terminal` and `sandbox` options to `$.process` for mods
- Added `$.http.stream` for mods to read a response body as it arrives, `{ base64 }` request bodies on `$.http.fetch`, and `timeoutMs` (up to ten minutes) and `redirect: "manual"` on `$.http.fetch`
- Added `dispose()` to what a mod's `$.command.register`, `$.tool.register` and `$.agent.register` calls return
- Added reading another saved session of the project with `$.session.messages({ id })`, for mods in terminal sessions
- Added `$.session.messages({ id })` for mods to read the running session's rows since its last compaction, each with a handle
- Added an `Ask` render site so a mod can explain a tool's permission prompt by drawing above it, and `tool_use_id` in the `AskUserQuestion` render props
- Added `$.session.load` for mods to resume, clear, branch or rewind the conversation between turns
- Added a `session.load` event for `/resume`, `/clear`, `/branch` and `/rewind` that a mod can veto; hooks on `*` or `session.*` now hear it
- Added a `session.state` event for mods (busy, waiting, idle), with `state` on `$.session.info()`; existing `*` and `session.*` hooks start hearing it
- Added punctuation characters such as "/" or "?" as a mod Button's hotkey
- Added the `ui.key` mod event: in the terminal, a hook that names it can pass on or take a key pressed at the prompt, in a pane or above the prompt, or swap it for an editing or moving action
- Added compare-and-set for files in mods: `$.fs.stat` returns a `version`, and `$.fs.write` and `$.fs.remove` accept `ifVersion`
- Added `$.fs.remove`, `$.fs.rename`, `$.fs.copy` and byte writes on `$.fs.write` for mods
- Added compare-and-set to a mod's `$.store`: read a key with its version, then `set` or `delete` with `ifVersion` to act only while the key stands at that version
- Added traits for tools a mod registers with `$.tool.register`: read-only, concurrency-safe, destructive, runs code, a search hint, a when-to-use line and a display title
- Added `content` and `isEnd` to a mod's `tool.run` answer, to give Claude text and image blocks for a tool call and to end the turn after it
- Added a `Placeholder` render site so a mod can set the empty prompt's dim example line, and an "Example prompts" switch in `/plugin` to turn the "Try …" examples off
- Added `promptCache` to a mod's `$.session.usage()` and `session.measure`: whether the prompt cache is warm, when it expires and why it last missed
- Added `$.model.stream` for mods: a model completion read piece by piece as it is written
- Added `schema` and `thinking` to a mod's `$.model.complete` call, for JSON replies and extended thinking; results now name the model that answered
- Added `$.session.waitUntil` for mods, so `claude -p` and SDK runs wait up to 30 seconds at exit for work a mod registers
- Added `pluginId`, and `isOfficial` where it applies, to `next.origin` on a mod's own `$` calls; mod tests that compare that origin exactly need the new fields
- Added read-only `$.state` values for mods under `plugin: "engine"`: the permission mode and rules, MCP servers and terminal focus
- Added a read-only `$.state` value for mods under `plugin: "engine"`: the loaded plugins
- Added `place`, `key` and `priority` options to `$.ui.toast`, so a mod can keep, replace and remove one line on the notification bar
- Added `wait` to `$.ui.open` for mods: the call resolves when the pane closes, with the `value` passed to `$.ui.close`
- Added streaming methods to the nouns mods provide: write one as `async function*`; a second parameter with no default is handed `{ signal }`
- Added `agentId` and `tool_use_id` to `next.origin` on a mod noun's events, so a hook can tell which subagent or tool call asked
- Added a `Used by` row to `/plugin`, listing the mods that call a noun a mod provides
- Fixed `claude -p` on macOS and Linux losing the end of a successful run's piped output when the reader lagged; it now waits up to 30 seconds and warns if any is unread
- Fixed the first prompt, subagents and `-p` waiting up to 10 minutes when `git status` is very slow or stalls; Claude now continues after 30 seconds
- Fixed reading a larger file, large MCP results, `@` mentions and `/context` hanging for 10 minutes or more when the token count request got no answer
- Fixed tool calls to HTTP MCP servers that offer no GET stream hanging for up to 5 minutes after the server or a proxy closed the response stream without an answer
- Fixed memory growing by gigabytes and CPU staying at 100% on Linux while a build or other command creates and removes many files in the repository
- Fixed background sessions failing with a model error after `/background` or a wake, when `--model default` or a blocked `--model sonnet` had resolved to a model the account lacks
- Fixed a turn hanging on a plugin's language server that exits or stays silent while starting: an exit now fails the call at once, and a silent server's call gives up after 60 seconds by default
- Fixed `!` commands in cloud and headless sessions hanging for ten minutes when the command reads standard input
- Fixed an `asyncRewake` hook that keeps exiting quickly with code 2 waking Claude in an endless loop; wakes now stop after 8 in a row (`CLAUDE_CODE_STOP_HOOK_BLOCK_CAP` changes it)
- Fixed Claude Code exiting with no message in fullscreen mode, and background sessions showing no reason, when `sandbox.failIfUnavailable` is set and the sandbox can't start
- Fixed a stopped reply sometimes running again when a remote session restarted with a background notice queued after the Stop, and Claude not seeing a message you stopped during a restart
- Fixed pull requests opened with `gh api` being left out of the pull request count and session link when the command was multi-line, quoted its path, or used `--input`
- Fixed subagents reporting the main conversation's effort level to hooks and shell commands after a model fallback
- Fixed a subagent's own MCP server getting the tool descriptions of another MCP server with the same name
- Fixed a renewed or newly added mTLS client certificate not reaching model requests when a server answers with an HTTP 400 certificate page; certificate errors now say what to check
- Fixed `/model` and SDK model switches failing at the first "overloaded" answer from the API: the model check now retries for up to 2.5 seconds
- Fixed `CLAUDE_CODE_RESUME_INTERRUPTED_TURN` sending Claude a request that nobody asked for in a session with no stored prompt or reply
- Fixed an `awsAuthRefresh` or `gcpAuthRefresh` login that was stopped at its time limit, on cancel or at exit sometimes being treated as a completed sign-in
- Fixed `/rewind` deleting a file that was missing when an edit of it failed and was later put back
- Fixed a Code tab session going back to a worktree it had been moved out of after a restart
- Fixed SessionEnd hooks of plugins loaded from a zip file failing at exit with "Plugin directory does not exist"
- Fixed a queued message being sent without the interrupted tool's result when pressing Esc while a tool was running
- Fixed plugin marketplace adds and updates failing, removing the marketplace or leaving it incomplete when two sessions download it at once
- Fixed the prompt staying on "Pasting…" and ignoring Enter on WSL and Windows when the clipboard never answered
- Windows: Fixed an idle session using a full CPU core after a folder it watched was deleted
- Windows: Fixed tool calls being refused at the root of some network and virtual drives
- Fixed Claude Desktop's read-only side chats (for example in WSL sessions) ignoring the language setting
- Remote Control: Fixed high CPU use when the event stream kept rejecting fresh credentials, and a Stop from another device applying a second time after a running session reconnected
- Fixed lines going missing from terminal scrollback outside fullscreen mode in long sessions, and above a tall permission prompt on Windows or with reduced motion
- Fixed subagents in Claude Desktop's Code tab being offered task list and wrap-up tools that the app refuses
- Fixed @-mentions in the desktop app's Code tab attaching the wrong file, or none, after Claude changed folder in a command
- Fixed the plan going missing after Rewind in plan mode in the desktop app's Code tab
- Fixed `FileChanged` hooks firing for only one file when several watched files in the same folder did not exist at startup
- Fixed slow typing in the agents view when listed sessions were started with very long prompts
- Fixed high CPU use from file watching: an idle session when files could not be looked at, and `FileChanged` hooks on a folder created after startup or a missing path in a busy folder
- Fixed voice dictation in the agents view redrawing the input line continuously in screen reader mode
- Fixed high CPU use when a `--plugin-dir` mod's folder held many build files that aren't code or JSON
- Fixed memory growing without bound while a hook in `claude -p`, an MCP server or a language server keeps printing large output or notifications without pause
- Fixed agent team inboxes that can't be read or written: messages being lost during a write, and a teammate repeating turns without end
- Fixed `claude mcp add-from-claude-desktop` on WSL finding no servers, or outdated ones, with the packaged Claude Desktop for Windows
- Fixed a workflow script that logs in a tight loop using gigabytes of memory
- Fixed memory growing by gigabytes in long sessions with OpenTelemetry content logging on, most of all while the collector is slow or down
- Fixed memory growth and a freeze at the next turn when a language server republishes diagnostics while the session is idle or running a long command
- Fixed a freeze and high memory use when opening the transcript with Ctrl+O after edits to a file with thousands of IDE diagnostics
- Fixed dictation sometimes not starting, sending the prompt or losing your words when the CLI paused briefly or Space was pressed during transcription
- Fixed tap-mode and auto-submit dictation in `!` mode running your words as a shell command as soon as they were transcribed
- Fixed the model retirement warning being cut off in narrow terminals, and the top of the fullscreen view staying blank after repeated Ctrl+O on tall terminals
- Fixed `claude remote-control` crashing and leaving the computer shown as online when its terminal or output pipe went away while it ran in the background
- Fixed cloud sessions losing their last status and one-line summary after `/compact`
- Fixed rules, skills, commands, agents and output styles with Windows line endings ignoring their header (paths, name) when it held an unquoted colon or glob (anthropics/claude-code#80890)
- Fixed Edit silently dropping the last byte of a UTF-16LE file with an odd byte count: Edit and NotebookEdit now refuse such a file (anthropics/claude-code#105747)
- Fixed the spinner staying on "Running SessionStart hooks…" until the turn ended after a mod's `session.compact` hook replaced an auto-compaction (anthropics/claude-code#106462)
- Fixed a teammate's view going blank while it ran a long command or MCP call
- Fixed deleted tasks coming back when many linked tasks were deleted at once
- Fixed a remote MCP tool running twice when you move a session to the background while a background subagent waits for its task, on servers without custom headers
- Fixed the desktop app and other SDK hosts not being told when some "Always allow" rules could not be saved to their settings file
- Fixed macOS asking to find devices on local networks when a Claude Desktop session on Google Cloud's Agent Platform has no credentials; a server named in `GCE_METADATA_HOST` is still used
- Fixed Claude reporting that a read-only MCP tool returned nothing when its call was skipped after a late permission answer in cloud sessions
- Fixed high memory use when several very large images were read at the same time
- Fixed most prompts typed while Claude was working being lost from history when Claude Code exited before sending them
- Fixed messaging a running workflow agent starting a second copy of it outside the workflow
- Windows: Fixed `/desktop` and `claude --desktop` sometimes starting Claude Desktop without showing its window
- Fixed SendMessage misleading Claude about agent teams: a busy teammate or lead reads a message when its turn ends, and a lead with no teammate needs it sent to `main`
- Fixed some cloud sessions being listed as offline Remote Control sessions when messaging between sessions
- Fixed some messages sent to a cloud or Remote Control session failing during a short service pause: Claude Code now waits up to a minute and tries again
- Fixed streamed responses ending in a decompression error behind some proxies
- Fixed a crash on Windows on machines running some security software
- Fixed requests on Google Cloud's Agent Platform hanging when a Google Cloud credential's executable is missing or is killed
- Fixed Claude asking more questions, like which design system to use, after you answered questions for a new artifact
- Fixed cloud sessions warning that a plugin marketplace couldn't be fetched when no plugin you have enabled from it is missing
- Fixed a freeze when Grep matched many files while Read deny rules were set
- Fixed a freeze when a gateway's 400 error about an image or PDF quoted the whole request back
- Fixed the desktop app's Code tab looking idle after `/goal` in local, SSH and WSL sessions
- Fixed Claude Desktop's Code tab showing no notice until a reload when a background command or agent finished while Claude was idle
- Fixed git summaries naming a flag value or punctuation as the merged branch, and reporting a pull request as merged or closed when it already was
- Fixed background requests such as prompt suggestions, `/btw` and `/recap` sometimes consulting the advisor on Opus 4.8, Sonnet 5.5 and later models
- Fixed cloud Cowork sessions reporting a saved file when Write, Edit or NotebookEdit named a connected folder by its mount path
- Fixed Bash edit diffs on Linux missing changes in a folder that a command removed and re-created
- Fixed `/autofix-pr` messages that said to stop a cloud session: they now say to archive it, and Esc while one starts says it may have started anyway
- Fixed the terminal freezing on Linux when a command removed, moved or created many folders in a large git repository
- Fixed a doubled pause after sandboxed commands on Linux in large git repositories
- Fixed `/reload-plugins`, `plugin marketplace add` and most background updates installing only one of a plugin's optional dependencies in the first session on a new machine
- Fixed a plugin skill name running a different skill from one session to the next when two skill folders get the same name, and added a `/plugin` warning that names the folders
- Fixed tool descriptions sent to the model (like Bash's auto mode wording) staying stale after a mode or settings change; they now refresh when the main conversation compacts and on `/clear`
- Fixed high memory use in Code Mode when its code made many calls with large MCP results or command output, while it ran and after it ended
- Fixed internal text showing in apps after a restart with several background commands, after a failed turn, and when a skill starts over Remote Control
- Fixed Bedrock sessions signed in with `aws login` running `awsAuthRefresh` again or reporting an expired session after a token refresh
- Self-hosted runner: Fixed `git fetch` and `git push` in a long-running process failing after a session token refresh; a wrapper must expose the token file's folder, not a copy or single-file mount
- Fixed a bare `@` hiding file suggestions after `/code-review` or another named subagent had run; type a first letter to complete a subagent's name
- Fixed ctrl+r history search missing text with decomposed accents, kana or Hangul, such as macOS file names
- Fixed a crash in fullscreen mode when many long tool results collapsed at once, such as after turning verbose output off
- Fixed ctrl+x tab switching to a hidden panel instead of focusing the one on screen when several panels are open
- Fixed `claude remote-control` showing nothing in its terminal when a session holds, releases or drops a message from another session or a script
- Fixed an SDK host's settings save overwriting a fresh edit of the same settings file when the host's own ConfigChange hook allowed that edit
- Fixed high CPU use in idle sessions when a settings file links into a very large, busy folder, such as `/nix/store` under Nix or home-manager
- Fixed a shell stuck in your start-up files staying behind on macOS and Linux after Claude Code exited, often on a full CPU core
- Fixed idle background sessions woken by a finished task never being retired, which left their processes running for days
- Fixed `claude remote-control` writing its whole status block every second to a log file or the systemd journal when nothing had changed
- Fixed a crash or freeze when a mod drew a `Code` block in a row beside long text or another `Code` block
- Fixed flashes when a mod draws and answers in time (100 ms; 16 ms for prompt text): blank rows, spinner or turn summary, a finished tool row shown as running, and prompt text shown without its colors
- Fixed a `$BROWSER` that stays in the foreground being closed after ten minutes or when Claude Code exits
- Fixed a mod's `CodeBlock` drawing being lost to scrollback, or a sent prompt staying hidden, when a reply has more blocks after the code fence
- Fixed `cwd` on a mod's `$.agent.spawn` being ignored: the subagent now runs in that folder, or the spawn is refused with a reason
- Improved how long Bash commands wait for the Bash edit diff in very large git repositories; after 8 failed tries with no quick success it stops trying there for the session
- Improved the error when macOS refuses to start Claude Code's sandbox with `sandbox_apply: Operation not permitted`: it now names the likely cause, another sandbox
- Improved memory use in terminal sessions, in sessions that load a mod, and in `/usage` on machines with many recent sessions
- Improved showing very long diffs in screen reader mode and with syntax highlighting off, which could freeze for seconds and use a lot of memory
- Windows: Improved the wait before a PowerShell command runs on slow machines, and how fast most command hooks start under Git Bash
- Improved input responsiveness during tool calls in long sessions with many hooks configured
- Windows: Improved the speed of image paste
- Improved background session start-up failures: `daemon.log` now shows the start of the error on macOS and Linux, and a macOS folder refusal points to Privacy & Security
- Improved how fast keys, Esc and Ctrl+C respond on slow disks while a Bash command that writes many files is checked for permission, in auto mode too
- Improved the speed of computing file diffs, most of all for large rewrites
- Improved recovery when the API refuses images for their size and lists them: only those images are removed, and they stay removed on later turns
- Windows: Improved adding and updating git plugin marketplaces: they now retry when another program is using the freshly downloaded files
- Improved Artifact tool asset uploads to accept files of up to 32 MiB, up from 20 MiB
- Improved the Amazon Bedrock "model identifier is invalid" error: when Claude Code can't confirm a region prefix such as `eu.`, it now says so and how to fix it
- Improved `claude plugin validate` to list the names a mod spells at its `$.command.register`, `$.tool.register` and `$.agent.register` calls
- Improved `/diff` to say when its ask button doesn't attach a file
- Improved speed with mods loaded: a hook whose matcher doesn't match no longer slows down the calls, rows and requests it doesn't apply to
- Improved typing speed with mods loaded: a `prompt.edit` or `prompt.autocomplete` hook whose matcher doesn't match no longer slows down the keys it doesn't apply to
- Improved how quickly mods load at start-up and in `claude plugin validate`
- Improved type-check speed for mods with many `tool.call` matchers, in `claude plugin validate` and in editors
- Improved `claude plugin validate`: it now lists mods whose `ui.key` hook may take Enter in the prompt box
- Improved `$.session.authorize()` in mods: a handle for a saved claude.ai sign-in now keeps working after the sign-in refreshes
- Improved `ui.offer`: a mod can now also decline the "Your issue has been closed" notice
- Changed SDK sessions to end background commands, monitors and wakeups once the host is gone and no subagent runs; `CLAUDE_CODE_PRINT_BG_WAIT_CEILING_MS=0` opts out; stream-json adds `keep_alive` lines
- Changed `--allowedTools` and `--tools` to stop the launch on some lists given as several values; put the list in one value, such as `--allowedTools "Read,Edit,Write"`
- Changed compaction so that uploaded files, downloads and saved tool results are no longer re-attached afterwards; Claude can read them again when it needs them
- Changed Code Mode to be available in sessions that have OpenTelemetry tracing on; each tool call that its code makes now gets its own spans
- Changed `/team-onboarding` on Team and Enterprise plans to offer team sharing only in a session on your claude.ai login
- Changed the You should know plugin: a topic from an earlier session can come up again in different words, though exact repeats are still dropped
- Self-hosted runner: Changed a `SessionEnd` hook that passes its time limit on some Linux hosts to also end background programs it started; finish in time, or use the post-session hook
- macOS: Changed Claude's `find` and `grep`, and Grep and Glob in the desktop app's Code tab, to skip `~/Library/Containers` and `~/Library/Group Containers` when searching from above them
- Changed `claude mcp add-from-claude-desktop` on WSL to skip and name servers with values that look like Windows paths or use unset variables, and to say which config file it imports from
- Changed the terminal progress bar, now following the tab's busy status, `/radio`, spinner tips and the tab title's busy mark into built-in plugins you can turn off in `/plugin`
- Changed `/stickers`, `/radio`, shipped spinner tips and words, example prompts and the tab title's mark to need their built-in plugins running; `spinnerTipsOverride` tips and `spinnerVerbs` still show
- Changed the message for a command whose built-in plugin is off or not running to name the plugin as `/plugin` lists it
- Changed what `/compact` prints to reach `session.append` by door `compaction`; this breaks mods that match `/compact`'s output on door `command`
- Changed `prompt.attachment` hooks so a resume reuses a hook's rewrite or leave-out of an attachment without asking again, unless a new mod hooks it or `$.ui.invalidate('prompt.attachment')` is called
- Changed the spinner and turn-end words into a built-in mod you can turn off in `/plugin`
- Changed the built-in verbs mod to also run in `-p`, the SDK, Desktop and IDE extensions; turning it off now applies to conversations exported from VS Code
- Changed command answers to name only the plugin that wrote them
- [VSCode] Added the `claudeCode.newLook` setting to try a new look for the panel; it applies after a reload
- [VSCode] Added a note in the conversation when a fallback model answers
- [VSCode] Added a note to the diff tab and the permission prompt when Claude writes over a file that the editor can't show
- [VSCode] Added a notice when an MCP server asks for input that the panel cannot show, which was declined silently
- [VSCode] Added Deny, Deliver and Always deliver buttons for held messages from other sessions
- [VSCode] Added a Sign in link to the error shown when the Claude apps gateway no longer accepts your session
- [VSCode] Fixed "Resolve in Terminal": for screen reader users it opens Claude Code in screen reader mode with the keyboard in the terminal, and open notifications no longer cover its choices
- [VSCode] Fixed "Sign in again" opening the sign-in screen while the logout was still running, which could remove a new sign-in
- [VSCode] Fixed an agent's transcript showing nothing when its file is gone, and losing tool calls and results when the agent made several calls in one reply
- [VSCode] Fixed the panel staying unstyled after the editor was closed while the panel was first loading
- [VSCode] Fixed a click beside a dialog dropping typed text, Escape in a diff dialog's Find box or menu closing it all, and paste, or undo before typing, changing the message draft behind most dialogs
- [VSCode] Fixed "rule not found" when removing a hand-written permission rule such as `Bash(*)`
- [VSCode] Fixed the MCP servers dialog missing claude.ai connectors when opened right as Claude starts, and taking the keyboard from the editor after a slow load
- [VSCode] Fixed command rows giving no sign when you, a hook or a plugin changed the call before it ran
- [VSCode] Fixed Account & Usage showing "Anthropic Console" for an auth token
- [VSCode] Fixed the plan card asking "Accept this plan?" when Claude wrote no plan
- [VSCode] Fixed bookmarks being lost when you rewind or fork a session
- [VSCode] Fixed `@terminal` mentions of a background terminal sending no output in remote windows
- [VSCode] Fixed the browser banner saying "Browser connected" after turning on Claude in Chrome with no browser open
- [VSCode] Fixed the conversation moving or stopping short of its end, behind the message box or a permission prompt, after zooming, opening a menu, answering No or opening folded tool calls
- [VSCode] Fixed a feedback report being lost when sending fails, and the sandbox pattern being cleared when saving fails
- [VSCode] Fixed the sign-in screen's start error blinking, showing twice and staying after the sign-in, and made its errors announced to screen readers
- [VSCode] Fixed `/focus` answering that it isn't available, and the slash command list showing an internal command and ranking `/usage-credits` before `/usage`
- [VSCode] Fixed the diff tab of a pending edit staying as an error page after reloading the window
- [VSCode] Fixed tool calls with a wrong-typed input showing "Something went wrong" in place of a failed row, and crashing the panel from an agent's card
- [VSCode] Fixed plugin panes and pop-ups: status lines changing places at each update, a new pane opening behind one whose pressed control went away, and tall pop-ups opening past their title
- [VSCode] Fixed the message box: the microphone button ignoring Enter and Space, a command's argument hint going away after Tab, and empty files being left out without a notice
- [VSCode] Fixed the Orca screen reader on Linux staying silent for replies and errors longer than 1,000 characters
- [VSCode] Fixed the agent map: cards showing an earlier run's report as a stop reason, raw JSON or a raw tag, and rows reordering while open; added Claude Code's notes on a sub-agent's report
- [VSCode] Fixed a cloud session opened in VS Code repeating earlier API errors to Claude as its own replies
- [VSCode] Fixed the message box not taking keyboard focus after switching back to a Claude tab in a remote window
- [VSCode] Fixed one cause of being signed out after opening a window on a slow connection: the login renewal now gets up to 25 seconds to finish
- [VSCode] Fixed a background agent's message in auto mode opening with text meant for Claude instead of its report
- [VSCode] Fixed Yes on an edit's permission prompt dropping changes made in the diff tab when the editor took between 10 and 30 seconds to respond
- [VSCode] Fixed a `/loop` with no interval ending silently when its session stopped or restarted with the window open: the chat now says so, and how to start it again
- [VSCode] Fixed copying an svn or diff -u patch from a code block with no language dropping its last newline, which made git apply refuse it
- [VSCode] Fixed the banner that suggests switching to the terminal showing while the Use Terminal setting is already on
- [VSCode] Fixed key bindings for Accept and Reject Proposed Changes doing nothing when they have an empty `args` field
- [VSCode] Fixed chat rows showing wrong words: Grep and Glob counts, "Thinking..." after a stop, "No response requested." on reopening, whole paths on Windows, and color codes in slash command output
- [VSCode] Fixed the panel showing "Something went wrong" when `model` in settings.json is not a string
- [VSCode] Fixed the MCP servers dialog staying on "Connecting…" until reopened when a server connected or failed within about a minute
- [VSCode] Fixed `/plugin` running the `/plugin-authoring` skill instead of opening Manage plugins
- [VSCode] Fixed the Modes menu and the auto mode card being cut off in a narrow or short panel, and long questions from Claude opening scrolled past their first lines
- [VSCode] Fixed chat links opening a similarly named file when the exact name exists, and multi-line edit links opening at the top of files with CRLF line endings
- [VSCode] Fixed the chat panel freezing for about 5 seconds on each large edit, in most chats; a very large diff can now show whole lines as changed
- [VSCode] Fixed the first message running on the first model when two were picked in a row while Claude was still starting
- [VSCode] Fixed replies that finish while the VS Code window is in the background getting no unread mark
- [VSCode] Fixed the session list missing sessions started in Claude Desktop or a terminal until the window was reloaded
- [VSCode] Fixed Claude tabs that share a chat title not reopening after Restart Extensions; this works from the next update on
- [VSCode] Fixed the Learn Claude Code checklist missing after signing in from the panel, its pop-up being cut off in a narrow side bar, and some of its steps only ticking after a window reload
- [VSCode] Fixed Option+Enter (Alt+Enter) sending your message instead of adding a new line
- [VSCode] Fixed teleported sessions: a cancelled teleport offering no branch, the branch notice returning after a checkout or a manual switch, lost titles, and file links not opening the local file
- [VSCode] Fixed a message with `@browser` being lost when Claude in Chrome could not connect or its install notice was left unanswered
- [VSCode] Fixed the restart notice disappearing after closing Manage plugins when plugin options were saved
- [VSCode] Fixed Claude Code restarting and re-running SessionStart hooks in a new chat with GitHub Copilot Chat on and OpenTelemetry export off, or when an extension sets a variable to the same value
- [VSCode] Fixed some newly opened panels ignoring early clicks on permission prompts and updating only once a second
- [VSCode] Fixed `/model` closing the model picker without a word while Claude is working
- [VSCode] Fixed a repeat click replacing or removing something: a second plugin uninstalled, an MCP server disabled, a code rewind or removal confirmed, or a style file replaced
- [VSCode] Fixed the model button showing the old model again after switching models during a reply
- [VSCode] Fixed the last letter or paste at four or more cursors being lost when saving a proposed diff right away
- [VSCode] Fixed Select All and Copy in the chat copying nothing
- [VSCode] Fixed typing being lost, or stopping the running turn, after a click on the Send or Stop button
- [VSCode] Fixed a voice dictation error staying above the message box after typing or sending, and not being announced to screen readers
- [VSCode] Fixed shell output and tool errors spelling out the invisible characters that Persian, Urdu, Hindi, Bengali, Sinhala, Khmer, Lao and other languages need to shape or separate words
- [VSCode] Fixed a prompt disappearing from the chat when it was sent while the chat was still loading
- [VSCode] Fixed part of a reply missing from the chat after moving the panel, moving its tab to a new window, or running Reload Webviews while Claude was still replying
- [VSCode] Improved typing speed in the Slash commands filter when many skills and commands are installed
- [VSCode] Improved the speed of opening and searching Manage plugins when many plugins are available
- [VSCode] Improved performance of long conversations while a plugin redraws
- [VSCode] Improved the speed of copying a long conversation that contains math
- [VSCode] Improved screen reader support across the panel: permission cards, session lists, attachments, plugins, the agent map, dialogs and menus now have names, headings and announcements
- [VSCode] Improved opening sessions from the Cloud tab: Remote Control sessions are labelled, a refused open says why, and a failed open links to claude.ai
- [VSCode] Improved the time to open the first chat where a slow shell profile held up a recent chat: the profile now runs at window start, even if you don't open Claude
- [VSCode] Improved speed and memory use: a session reopened in a git repository answers sooner, typing and selecting stay smooth with several chats open, and closed diffs are freed
- [VSCode] Improved memory use when restoring very long sessions with many compactions, which could run the extension host out of memory
- [VSCode] Changed the Cloud session list to keep hiding a newly teleported session for as long as its local copy exists
- [VSCode] Changed `vscode://anthropic.claude-code/open` links to refuse prompts over 5,000 characters
- [VSCode] Changed the output log to show Claude Code's debug lines after start-up only at log level Debug

#### 2.1.332

- Added skills from MCP servers (beta). They show as `server:skill` in the `/` menu; other skills keep their names
- Added a `PreSkillShellCommand` hook event that can refuse a skill or command's inline shell commands as it loads; on 2.1.331 and older, a settings file naming it opens a dialog at start
- Added "Always deliver" to the prompt for held messages from other sessions
- Added a footer line that stays while a flagged message has your session on a different model, until you pick one with `/model`
- Added an OpenTelemetry `assistant_response` event for text Claude sends through SendUserMessage or Cowork's message tool, when response logging is on
- Added a warning in VS Code and Desktop's Code tab when part of a session couldn't be saved, saying how to save it with `/compact`
- Added a notice in VS Code and Desktop's Code tab when a resumed session's earlier messages weren't loaded, as the terminal already shows
- Added your Cyber Verification Program access tier to the startup header, beside the model name when your tier applies to that model and you're signed in with a claude.ai account
- Fixed `claude auth login` reporting `Login successful.` when a claude.ai login could not be saved: it now exits 1 and says what to check, such as a leftover lock file or a full disk
- Fixed Read, @-mentions and compaction hanging on a named pipe that nothing writes to, such as a `.env` mounted by a locked secrets manager; the read now fails after 20 seconds
- Fixed turns ending in "Prompt is too long" after repeated auto-compaction failures when one more compaction at the context limit could have kept them going
- Fixed compaction failing when a summary kept running past the output limit: after three cut-off replies, the last try now asks for a shorter summary
- Fixed a freeze when a permission rule or hook condition with several wildcards was checked against a long command
- Fixed freezes and runaway memory use in most cases while a hook prints output without end
- Fixed a freeze and context overflow when a hook blocks or fails during a turn, or after `/compact`, with a very large log; text over about 50,000 characters is now shortened
- Fixed the terminal freezing, and ignoring Ctrl+C, while a local MCP server floods its standard output
- Fixed a freeze when a prompt or piped input holds an `@` followed by a very long unbroken string, such as minified CSS with an embedded font
- Fixed a long freeze when opening a rewind point after a large tracked file was rewritten
- Fixed SSE MCP servers hanging or refusing every tool call after their event stream was cut and came back on a new endpoint or not at all, until reconnected by hand
- Fixed Remote Control showing a session in the desktop app, VS Code or the Agent SDK as running while it waited there on a dialog or an MCP server's question
- Fixed a usage limit being reported as reached to Remote Control, IDE and SDK clients after it had already reset
- Fixed CLAUDE.md and rules files being sent to the model a second time, in most cases, after a session moves into a worktree under `.claude/worktrees` with EnterWorktree or is resumed there
- Fixed tool calls that never ran being counted as done in a claude.ai chat's summary line after you declined a permission prompt in a session that had restarted
- Linux: Fixed the Bash edit diff showing an unchanged symlink as edited after Claude had read the file through it
- Fixed resuming a session and `/stats` freezing for seconds when a transcript holds many damaged lines
- Fixed a family name such as `sonnet` in `--fallback-model` being dropped when `availableModels` allows only an older version of it
- Fixed keys lagging for seconds while `/stats` reads large session transcripts, also after the dialog is closed, and with debug logging on while a language server floods its stderr
- Fixed a session failing when the cloud refused its default model and an `availableModels` list that isn't enforced named neither it nor an older model of that family
- Fixed an enforced list of older models failing on Google Cloud's Agent Platform and Foundry when the first is refused: it now steps down to the next in that family, if listed newest first
- Fixed `opus` failing on Bedrock, Google Cloud's Agent Platform and Foundry behind a gateway that refuses a model in its own words: it now steps down to an older model that answers
- Fixed the start-up model upgrade offer on Bedrock and Google Cloud's Agent Platform naming a model that your `availableModels` list leaves out
- Fixed Bedrock sub-agents failing when your account lists no profile for their model in the parent's region: they now use the model's own profile, which can be outside that region
- Fixed Foundry sessions leaving a model family when an admin's list blocks the version `sonnet`, `opus` or `haiku` points to: they now use its newest allowed version under a built-in or mapped name
- Fixed the `sonnet` alias on Bedrock Mantle resolving to Haiku 4.5: it now means Sonnet 5, not Sonnet 5.5, and an account without Sonnet 5 gets an error, so enable it first
- Fixed Ctrl+C at the prompt starting a new turn, and a double Ctrl+C not exiting, when a background agent it stopped had an unread subagent report
- Fixed `/install-github-app` ticking a workflow again after going back with Esc
- Fixed dictated text past 10,000 characters being lost
- Fixed raw "JSON Parse error" and "The operation was aborted." API errors when the non-streaming retry got a broken response or was interrupted
- Fixed Esc not stopping computer use between actions on macOS when Claude Code's window or an app you allowed is in front; an Esc meant for that app's popup now stops computer use instead
- Fixed a rare hang when a helper command, such as an API key helper, ran past its time limit
- Fixed selecting text in fullscreen pushing the footer's right-hand label onto a second row, which moved the text under the mouse and could copy the wrong line
- Fixed a PreToolUse hook's reason for asking not showing on terminal Read, Grep, Glob, Edit and Write prompts (anthropics/claude-code#102892, anthropics/claude-code#105343)
- Fixed `temp_*` folders piling up in `~/.claude/plugins/cache` when a downloaded plugin couldn't be copied into place
- Fixed `--effort` being ignored when starting an interactive session with `--environment` while `CLAUDE_CODE_EFFORT_LEVEL` is set to the same level
- Fixed headless and cloud sessions reporting a foreground fork's Agent call as finished the moment the fork started
- Fixed local MCP servers seeing a new session ID after a Remote Control session's process restarts
- Fixed idle compaction being skipped for subscribers still well under their weekly limit
- Fixed an @-mentioned text file with an extension being silently dropped when even its first 2,000 lines exceed the read limit; Claude is now told its size and how to read it
- Fixed the plugin "not cached" error pointing to `/plugin` instead of `/reload-plugins`, the command that reloads plugins
- Fixed self-hosted runner sessions failing their first clone under Anthropic-managed git when the machine's git config has an `includeIf "gitdir:"` or (git 2.44 to 2.46) `"onbranch:"` section
- Fixed replies that start with phrases like "You've used" or "You've hit your" showing as a red usage limit error
- Fixed a resumed conversation sometimes missing its last messages after a crash or kill on Bedrock, Google Cloud's Agent Platform, Foundry and other third-party providers
- Fixed NotebookEdit saving an invalid notebook when an edit changes a cell's type; turning a cell with attachments into code is now refused
- Fixed a long README in a design system moved from standalone Claude Design losing its list of files to load when Claude starts a deck or design
- Fixed MCP tool calls failing with "malformed task handle" when the server's task ID is longer than 128 characters; IDs of up to 1,024 characters now work
- Self-hosted runner: Fixed `--configure-git` sometimes reporting a hung `git --version` as a git that isn't on PATH
- Fixed task ids being reused and deleted tasks coming back when several tasks were deleted or updated at once, and TaskGet listing completed tasks as blockers
- Fixed stale and repeated rows in the fullscreen Ctrl+R history picker when prompts share a timestamp
- Fixed Code Mode silently skipping a tool call whose input has a list of over 4,096 items, and freezing on a very large typed array in a tool's input, which is now refused
- Fixed Code Mode leaving a message unanswered when it was typed during a command and Esc was pressed before Claude replied; the message now starts a new turn, which a second Esc stops
- Fixed Code Mode not telling Claude when a slow command moved to the background and left its script with empty output, or of the time limit on background commands in `claude -p` and the Agent SDK
- Fixed Code Mode sometimes waiting for minutes on a command that had already been stopped
- Fixed a typed slash command's inline shell commands not running in Code Mode after a background script's output arrived
- Fixed Code Mode sessions in the Agent SDK and `claude -p` sometimes losing Claude's last reply on resume after being stopped while a script was running
- Remote Control: Fixed sessions hosted by the desktop app or VS Code showing as idle while /compact runs
- Fixed a session sometimes losing its "needs input" status after a background task's report in Claude Desktop
- Fixed Grep: -o missing an empty match at the end of a file with no last newline, -o with multiline adding an empty line or misnumbering lines in non-UTF-8 files, and -A and -B ignored beside a zero -C
- Fixed unbinding a chord in `keybindings.json` still leaving its first key waiting for a second when it was spelled `meta` and bound as `alt`, or the reverse
- Fixed moving an empty session to the background sometimes failing with "Couldn't load transcript from file"
- Fixed OpenTelemetry reporting a failed `mcp_server_connection` event at each start for a built-in server that isn't turned on for the account
- Fixed Esc not stopping a Bash command while it waited for its file diff in large or slow git repositories, which held the next message
- Fixed pasted links and relative paths ending in an image file name appearing late and swallowing an Enter pressed right after
- Fixed `/mcp reconnect all` and `/mcp disable all` counting a built-in server that isn't turned on for the account
- Fixed interrupting a turn while a mod's `turn.step` hook was waiting showing "user-cancel" as an error instead of "Interrupted"
- Fixed `~/.claude.json` being reported as corrupted when another session was in the middle of saving it
- Fixed web searches failing with an API error when Claude's list of allowed or blocked domains was empty or had duplicates
- Fixed resuming a paused workflow in Code Mode waiting for minutes while other background work was running
- Fixed subagents in Code Mode failing with "Agent stalled" and losing their command when a script ran for more than 10 minutes
- Improved `claude plugin marketplace add` on Windows to wait and try again in some cases when another program, such as a virus scanner, briefly holds the downloaded files
- Windows: Improved stability on some company PCs, where Claude Code could exit with no output shortly after start
- Improved computer use setup: the Screen Recording permission prompt can now restart Claude Code and resume the chat
- Improved computer use to take less context until Claude uses it
- Improved the error when a proxy or gateway cuts or damages a compressed response: a turn now ends in plain words instead of raw "ZlibError fetching" text
- Improved `/context`: shorter output in fullscreen, so the total is less likely to scroll off in a short window, and the legend names its unit once
- Improved peak memory use and speed of `/usage` on machines with many recent sessions
- Improved `/permissions` to refuse a rule that would be skipped at the next start, such as `rm -rf` with no tool name, and to show the reason
- Improved resuming a session in Code Mode: Claude is now told up front that its earlier script variables are gone
- Improved Claude in Code Mode to confirm before discarding worktree changes, to read artifact files before publishing them, and to update an existing artifact instead of creating a second one
- Improved Code Mode's tool search to show long MCP tool descriptions whole where they fit, as a cut description could lead to wrong calls
- Linux: Improved the Ctrl+V message to name the package to install (`wl-clipboard` or `xclip`) when images can't be read from the clipboard
- Improved recovery for long conversations behind a proxy or gateway with a request size limit, where every message and `/compact` failed with a 413
- Improved Glob speed in large local folders on Windows machines with 6 or more CPUs: folders are walked in parallel, and a search stopped at its time limit now lists what it found
- Improved memory use when resuming a long conversation
- Improved memory use at startup with MCP servers that list many tools
- Improved memory use of `claude -p` and SDK-hosted sessions at the start of a conversation
- Updated computer use on macOS to newer safety rules, so some actions are refused and typing can be slower
- Changed terminal and VS Code sessions moved to Sonnet 5 or 5.5 on Bedrock Mantle, Agent Platform and Foundry to start in auto mode if no mode is set; set `disableAutoMode` to `"disable"` to stop it
- Changed the `sonnet` model alias on Google Cloud's Agent Platform and Microsoft Foundry to Sonnet 5.5, and Foundry's `opus` alias to Opus 5.5; `sonnet` on Amazon Bedrock stays at Sonnet 4.5
- Changed the default model on Microsoft Foundry to Sonnet 5.5: deploy `claude-sonnet-5-5`, or set `ANTHROPIC_DEFAULT_SONNET_MODEL` to a model you have deployed
- Changed `sonnet` and background requests on Google Cloud's Agent Platform to read `VERTEX_REGION_CLAUDE_5_5_SONNET`; with only the `4_5` variable set they go to `CLOUD_ML_REGION` or `us-east5`
- Changed `--model default` and a Default pick to move to an older model when that model isn't available, instead of stopping with an error; in auto mode, only to a model auto mode accepts
- Changed Microsoft Foundry: Claude Sonnet 4, Opus 4 and Opus 4.1 now count as retired, so step-downs stop above them and a pin to one warns that it was retired
- Changed the Claude apps gateway's built-in model list: Sonnet 5.5 replaces Sonnet 4.5 as its second model, and Claude Desktop starts on it where a policy allows no Opus 4.6
- Changed SDK and `claude -p` mid-turn messages to count as the user's where feature flags aren't fetched, as on clouds or with telemetry off, from Opus 4.8 on; mark relayed text `isSynthetic: true`
- Changed `computer-use` to a reserved skill name on Macs with computer use on: your own skill or command of that name stops loading, and a start-up notice says to rename it
- Changed the default OpenTelemetry `service.name` of desktop Code tab sessions to `claude-code-desktop`; update filters keyed on `claude-code`, or set `OTEL_SERVICE_NAME` to keep the old name
- Changed OpenTelemetry `tool_input` to show only the length of text sent through SendUserMessage or Cowork's message tool, unless response logging is on (`OTEL_LOG_ASSISTANT_RESPONSES=1`)
- Self-hosted runner: Changed `CLAUDE_CODE_OAUTH_TOKEN`: its prefix can now end in `oat02-` as well as `oat01-`. Update proxy rules and log scrubbers that match `oat01-`, and mask the whole value
- Changed `claude self-hosted-runner setup` with no arguments on macOS and Linux to ask for the environment key in the terminal before Claude starts, and to hide it as you paste
- Changed Claude Desktop's Code tab on Anthropic's API to ignore default, side-request, alias and subagent model ids not starting with `claude` in your own settings beside a gateway address
- Changed Claude Desktop's Code tab on Anthropic's API to ignore a `CLAUDE_CODE_AUTO_COMPACT_WINDOW` under 200K in your own settings beside a gateway address; use `/autocompact` instead
- Changed plan mode in the desktop app's Code tab and VS Code to ask for approval instead of refusing when no auto mode safety check can judge a command, for plans entered from Manual or Accept edits
- Changed PgUp and Home to go to No on destructive questions, such as `/clear` from an agent's view
- Changed `/feedback` drafts in the terminal to open on Not now, above separate rows to send the report alone or with the transcript
- Changed tap-mode voice dictation to keep the microphone on until 60 seconds without new words or 10 minutes, up from 15 seconds and 2 minutes, then keep the text unsent; the next tap adds to it
- Changed tap-mode voice dictation to stop when you send the prompt, and to stop and say why when you edit it, a panel covers it, or the connection or a separate recorder program is lost
- Changed `/schedule`, permission prompts and `/loop`'s cloud offer to say "cloud scheduled task" instead of "routine" or "cloud schedule"; `/routines` still works
- Changed model switches from the Claude mobile app or claude.ai to keep the effort level you saved for the previous model when none is saved for the new one
- Changed the `hint` a mod's `PromptHint` hook receives to leave out the hint for selected text when the fullscreen footer has a label on its right
- Changed `awsCredentialExport` to time out after 10 minutes instead of waiting forever
- [VSCode] Added a notification in more cases when closing a proposed diff leaves the edit unapplied, and stopped the diff notifications on a split copy of an answered diff
- [VSCode] Added a warning when restoring a conversation with `/rewind` in the side bar stops a self-paced `/loop`
- [VSCode] Added the installed version to the rows of Manage plugins
- [VSCode] Fixed Rewind staying on "Checking code changes…" while Claude's process hung at its start
- [VSCode] Fixed the model picker's arrow keys starting from the wrong row right after it opens, and screen readers not announcing its highlighted model when opened with `/model` or the command menu
- [VSCode] Fixed the diff view's "Copy deleted line" and "Copy changed line" copying a different line than they name, and a double-click near the bottom copying unasked
- [VSCode] Fixed the blocked microphone's tooltip being cut off, long addresses running out of Web Fetch rows, usage bars looking full in High Contrast, and a Thinking row jumping away when clicked
- [VSCode] Fixed a second Logout in the same window reporting success while the first was still running, and added a Show logs button to the error when logout fails
- [VSCode] Fixed the chat showing no notice when a background command, agent, workflow or monitor finished while Claude was idle
- [VSCode] Fixed forking a conversation, opening and saving memories, and creating project output styles failing on NTFS drives in VS Code 1.101 and 1.102 on Windows 11 24H2 and later
- [VSCode] Fixed Web Fetch showing "Fetched from" with a success dot when the site returned an error or a redirect that wasn't followed
- [VSCode] Fixed the compaction summary showing as your own prompt, and in Rewind and prompt history, after reloading, resuming or forking a compacted conversation
- [VSCode] Fixed `spinnerVerbs` from Claude Code user and managed settings being ignored
- [VSCode] Fixed right-to-left text from mods showing its punctuation on the wrong side, and a mod's band or pane filling only part of its width when the panel font has no box-drawing characters
- [VSCode] Fixed an empty, locked editor pane staying beside the next file or Claude tab after the last Claude tab was closed
- [VSCode] Fixed a session rename that cannot be saved reverting silently, and screen readers not hearing a session's status, which session is open or which groups are collapsed
- [VSCode] Fixed a hidden panel's notice not naming the waiting session, Hebrew and Arabic questions reading out of order, and a question cut off when Claude's process ended showing only a red dot
- [VSCode] Fixed a sign-in that failed with no error message returning to the sign-in screen with nothing shown, and an authentication error still looking current after you signed in again in that tab
- [VSCode] Fixed the chat moving when a menu opened over some banners, and an agent's tool call count shrinking in long sessions; it now shows how many of the calls are listed
- [VSCode] Fixed most links to files without an extension, to folders, and with a line and column doing nothing
- [VSCode] Fixed queued messages and attached files showing in reverse order after a conversation was reopened
- [VSCode] Fixed a question that ended in an error showing "Something went wrong" when its stored result had no text
- [VSCode] Fixed redacted thinking showing as "Unsupported content type"
- [VSCode] Fixed the message box not underlining the word that an input method (IME) is composing
- [VSCode] Fixed a held Up key replacing an unsent message with an earlier prompt, and Down not bringing the message back after the recalled prompt got a new line or was cleared
- [VSCode] Fixed `/model` completed with Tab sometimes switching the model, and closing the model picker right away when nothing is running
- [VSCode] Improved the time it takes to open the Claude panel and long sessions, performance while long replies stream, and the speed of reading diagnostics in very large workspaces
- [VSCode] Improved commands and one-line output opened in a plain text tab: they now wrap
- [VSCode] Changed voice dictation to stop by itself after 60 seconds without recognized speech or 10 minutes, up from 15 seconds and 2 minutes, so the microphone can stay on longer
- [VSCode] Changed voice dictation to stop, and say why, when the microphone stops sending audio or the panel stays hidden

#### 2.1.331

- Added Code Mode support in terminal sessions on Amazon Bedrock, Google Cloud's Agent Platform, Microsoft Foundry and Claude Platform on AWS
- Added `oidc.groups_jsonpath` to the Claude apps gateway, to read groups from the matching entries of a list of objects with a small subset of JSONPath (RFC 9535)
- Added an API connectivity section to `claude doctor` that reports whether the API can be reached, with the HTTP status or the error, or says why it wasn't tested
- Added a notice when tap-mode voice dictation stops by itself, after 15 seconds without recognized speech or at its 2-minute limit
- Added `CLAUDE_CODE_DISABLE_RESPONSE_COMPRESSION` to ask for uncompressed model responses behind a proxy that cuts compressed ones off; not advised yet for self-hosted runners or Remote Control
- Added `CLAUDE_GATEWAY_IDP_CONNECT_BY_HOSTNAME=1` for Claude apps gateways: with `oidc.use_proxy: true`, sign-in requests hand the proxy an `https` IdP's hostname even with `NO_PROXY` set
- Added `gen_ai.usage.*`, `gen_ai.response.model` and `gen_ai.operation.name` to `claude_code.llm_request` trace spans; `gen_ai.usage.input_tokens` includes prompt cache tokens
- Added `optionalDependencies` to plugin manifests: plugins that install with the plugin listing them and can be disabled or uninstalled on their own
- Fixed MCP tool calls hanging for up to 30 minutes on some malformed replies from a local or WebSocket server
- Fixed PushNotification telling a headless run, such as a scheduled one, that the terminal was active in its first minute, instead of saying whether a mobile push was requested
- Fixed `/install-github-app` skipping the repository step after setup warnings when no repository was found, and Esc not going back from its workflow list and sign-in steps
- Fixed one-line tool results cut with no ellipsis in narrow windows, Markdown stars in the Auto mode tab of /permissions, and a hook's reason to stop a forked skill showing twice
- Fixed `/diff` hiding its key hints and not selecting files in windows of 24 to 26 rows, and leaving out files added with `git add -N` in a repository with no commits
- Fixed the first-run theme list showing too few themes in short windows, and /usage and other tall screens coming out garbled there
- Fixed `/bug` in fullscreen hiding its Yes and No answers behind a long report, and Yes staying out of view in very short windows
- Fixed /compact and auto-compact sometimes losing part of the conversation summary when the summary quoted certain XML tags
- Fixed Claude not being told when permission rules on the Agent tool dropped its queued message to a subagent that had already ended
- Fixed a Remote Control message sometimes showing above the reply that was finishing when it was sent
- Fixed Stop hooks that read the transcript missing the last reply in Claude Desktop; SubagentStop hooks now wait for it too
- Fixed turns and subagents failing in cloud sessions, or timing out on long replies elsewhere, when a reply went silent while Claude was still thinking; Claude Code now tries the request once more
- Fixed Esc and Stop waiting about a minute or more when the contents of a cloud or network file that Claude is reading stall
- Fixed Code Mode sessions resumed with `--resume` or `--continue` in another permission mode losing thinking and the prompt cache; one begun in a mode that asks keeps that mode's limits on scripts
- Fixed Code Mode sending a request about every second when a `!` or slash command was typed while a script was running
- Fixed an interrupted or failed plugin update leaving a partial plugin folder that later loaded with skills or other components missing (anthropics/claude-code#102186)
- Windows: Fixed file writes on FAT32 and exFAT drives asking for permission every time in some plugin sessions
- Fixed Claude failing to read a notebook that has a null output or an error output with no traceback
- Fixed a rewind deleting files after a restore had failed
- Fixed auto mode sometimes refusing Claude's call to stop a /loop, which left the next wake-up to fire
- Fixed a Workflow agent's background shells and MCP servers sometimes being left running after it handed back its report
- Windows: Fixed `/desktop` downloading the older Claude Desktop installer, and asking for an update when an older install's folder was left behind
- Fixed `claude plugin install`, `marketplace add` and similar commands hanging with no output when managed settings needed an approval that could not be asked for
- Fixed a permission rule on a subagent's model, such as `Agent(model:*)`, blocking Claude's follow-up message to a subagent started on this version with no model named
- Fixed PermissionRequest hooks not saving `Skill(name:*)` allow rules outside local settings
- Fixed "Ask your admin" asking to raise your own limit when your team's pooled group budget blocked you, and saying "Request sent" when an admin had approved your request in the last few minutes
- Fixed Code Mode losing the middle of a long script output; Claude now gets a path to the uncut text (anthropics/claude-code#111373)
- Fixed hold-to-talk dictation stopping early and losing words when Claude Code was busy
- Fixed Code Mode with `--bare` not telling Claude what its scripts can call
- Fixed a crash when a custom API endpoint returned a tool call with no tool name; the call now fails with an error and the session continues
- Windows: Fixed a possible crash when the machine is almost out of memory
- Fixed the CLI freezing on some replies, and quoted text sometimes going missing or showing twice
- Windows: Fixed Claude Code refusing to start when managed settings in the registry contain non-ASCII characters such as Japanese (anthropics/claude-code#93280)
- Windows: Fixed Remote Control clients showing no steps for a new subagent
- Fixed @-mentions written as `@file#10-12` attaching the whole file instead of those lines
- Fixed Claude misreading a pasted artifact invitation link; it now asks you to accept the invitation and paste the artifact's own link
- Fixed sandboxed Bash commands sometimes failing to start on a full temp disk, for sandboxes whose file rules keep commands out of the temp directory
- Improved typing speed in screen reader mode, most of all in long sessions
- Improved start-up time: a session started soon after another no longer waits for the model list, and one outside a git repository without `.claude/settings.local.json` no longer waits on git
- Windows: Improved the speed of the first Bash command in a session on machines with no custom shell start-up files
- Improved the plugin auto-update notice to name plugins it newly installs as dependencies, separately from updated plugins
- Improved Code Mode tool search to show more of an MCP tool's description, with its limits, formats and defaults
- Improved the Console sign-in link shown by /login and `claude auth login --console`: it is now much shorter
- Improved Claude's list of your artifacts: it now marks web pages, so Claude is less likely to try opening one with the Claude Docs connector
- Improved the folder trust prompts in short terminals: fullscreen `/cd` and `/add-dir` show their choices in fewer rows, and the prompt at launch keeps the folder path in view when it has many warnings
- Changed the questions for stopping auto-connect in `/ide` and for `/clear`, `/compact` or `/rewind` in a subagent's view to list Yes first; they still start on No, so Down then Enter now answers No
- Changed what a `PermissionDenied` hook's `retry: true` tells Claude: make the refused call again only if you asked for that call
- Changed in a future release, on or after November 30, 2026: plugin marketplaces in managed `extraKnownMarketplaces` will auto-update by default. To opt one out, set `"autoUpdate": false` on its entry
- Windows: Changed start-up with managed settings in the registry: check them before upgrading, as an `HKLM` policy outranks `managed-settings.json` and a broken value can stop the start
- [VSCode] Added a warning and a link to the revoke page when you log out and the request to revoke your claude.ai login isn't confirmed
- [VSCode] Added a notice before sending a very large selection or attached text file, and advice under "Prompt is too long" that names the large part and what to do next
- [VSCode] Added "Add Cell to Chat" to the notebook cell menu, which attaches a cell with its outputs or error
- [VSCode] Added "Fix with Claude Code" as a quick fix for errors and warnings and to failed tests in the test peek and the Test Results view, which puts the problem into the chat box
- [VSCode] Added "Add to Chat" to the right-click menu of changed files in the Source Control view
- [VSCode] Added "Resolve Merge Conflicts" to the editor title of a file with merge conflicts and to the Merge Changes group in Source Control
- [VSCode] Fixed raw tags for selected code under a reworded prompt, the mode button flashing Manual, the slash menu hiding its highlighted row, a broken sign-in image, and a blinking Accept/Reject bar
- [VSCode] Fixed a forked conversation overwriting the original conversation's plan file; a fork or rewind that can't copy the plan now shows a warning
- [VSCode] Fixed voice dictation saying no speech was recognized when its connection closed or never opened; it now says the connection was lost or couldn't connect
- [VSCode] Fixed an unsent side question being lost when its panel closes
- [VSCode] Fixed Escape stopping Claude after renaming a session, and typing going nowhere after closing the session history with Escape
- [VSCode] Fixed Rename, Mark as Unread and Add to Group saying "still connecting" on a tab that resumed a session from its history
- [VSCode] Fixed wide tables and long paths cut off, long errors hiding their close button, errors out of view in the Add MCP server form and Chrome dialog, and plugin pictures ignoring the editor theme
- [VSCode] Fixed later prompts and the message box covering the Rewind code dialog, and focus jumping from "Never mind" to "Rewind" when it finishes checking files
- [VSCode] Fixed the command menu keeping an earlier match highlighted while you type more in its filter, so Enter could run the wrong row
- [VSCode] Fixed the @ menu showing "No files found" before its first search results arrived, or when it couldn't search all files of a very large workspace, which it now says
- [VSCode] Fixed Escape stopping Claude at a Remove or Delete confirmation in MCP, Hooks and Memory dialogs, on a side question panel's button or link, and on the Bookmarks button with its panel open
- [VSCode] Fixed empty boxes showing instead of the + and − signs in diffs (anthropics/claude-code#73069)
- [VSCode] Fixed the chat no longer following Claude's reply after the panel was resized, or hidden and shown again
- [VSCode] Fixed a chat left in bypass permissions mode reopening in Auto mode instead of your initial permission mode when settings disable bypass
- [VSCode] Fixed the chat panel freezing on some CSS code blocks and diffs
- [VSCode] Fixed the context usage indicator disappearing after an API error, "Prompt is too long", or a slash command
- [VSCode] Fixed a message queued behind a queued /clear being lost
- [VSCode] Fixed Manage Plugins losing its search box or showing no message when a search has no match, and not saying that the list of available plugins failed to load
- [VSCode] Fixed proposed changes to notebooks and files with a custom editor opening in a tab with no Accept or Reject that stayed open after the answer
- [VSCode] Fixed the spend limit message telling Team and Enterprise members to run `/usage-credits`, which can't send a request to their admin from the panel
- [VSCode] Fixed a written message being wiped by Tab on a command in the "/" button's menu or by a click on an onboarding suggestion
- [VSCode] Fixed Claude continuing to edit files after you rewind code while it is working
- [VSCode] Fixed typed text being lost after /tasks, /copy, /export, a skipped /feedback, or /plan while already in plan mode
- [VSCode] Fixed the question card dropping a typed "Other" answer on Ctrl/Cmd+Enter, and sending the word "Other" when nothing was typed
- [VSCode] Fixed the panel showing "Something went wrong" for a conversation in which a gateway sent a tool call with no name
- [VSCode] Fixed unsaved changes being missed, and Claude's edit being overwritten by the next save, in a folder opened through a symlink
- [VSCode] Fixed @-mentions attaching nothing, or another file of the same name, after Claude changed folders with `cd`
- [VSCode] Fixed the arrow keys replacing typed text with an old prompt while selecting, and dropping edits to a recalled prompt
- [VSCode] Fixed an @-mention added while a permission prompt was open being lost
- [VSCode] Fixed shortcuts such as Ctrl+1, Alt+1 or Ctrl+Space answering an open dialog, which could restore files in the rewind confirmation or switch the git branch
- [VSCode] Fixed prompts that start with a file path or code comment being sent without the selected code and having no fork or rewind menu
- [VSCode] Fixed file links in the chat ignoring your editor associations for files in the workspace, except notebooks (anthropics/claude-code#81482)
- [VSCode] Fixed selected lines staying attached to your next message after their file's tab was closed
- [VSCode] Fixed new sessions starting in Edit automatically after pressing Shift+Tab through it to reach Plan mode
- [VSCode] Fixed an edited command on the permission prompt running without the line breaks that were typed or pasted into it
- [VSCode] Fixed a newly opened Claude tab not focusing its message box, or taking the keyboard late from the terminal or command palette and sending the typed text as a prompt
- [VSCode] Fixed Alt+K line ranges such as `@app.ts#5-10` sending the whole file, or its first 2,000 lines, instead of the selected lines
- [VSCode] Fixed diff tabs opening out of order when several subagents wait for approval, and a later edit to the same file cancelling an earlier one
- [VSCode] Fixed Enter rewriting a message or running a menu action when a `/word` such as the path `/api` stands beside other text, and running a typed slash command without its arguments
- [VSCode] Fixed Electron apps and extension tests failing to start from Claude, a hook or an MCP server; a wrapper, hook or server that runs VS Code as Node must now set `ELECTRON_RUN_AS_NODE=1`
- [VSCode] Fixed Claude not being told when you reject part of a proposed edit or change it in the diff view before accepting
- [VSCode] Fixed Escape on a permission prompt sending a half-typed instruction to Claude instead of cancelling
- [VSCode] Fixed Ctrl+J and Ctrl+O in the chat also opening VS Code's terminal or Open File dialog on Windows and Linux
- [VSCode] Fixed the @ menu inserting the wrong file on a quick Tab or Enter, and Enter not sending a prompt that ends in an @word with no matching file
- [VSCode] Fixed new Claude tabs staying blank and the side bar failing to load after closing a tab while Claude was still starting
- [VSCode] Fixed a quick double click in the panel pressing a button or row that appeared after the first click, or starting a second compaction from the context usage circle
- [VSCode] Fixed switching models failing with "Settings file is not valid JSON" when settings.json is empty or starts with a byte order mark
- [VSCode] Fixed memory growing with each fork or rewind of a long conversation until the window was reloaded
- [VSCode] Fixed plan comments not showing on the plan approval card in Focus view
- [VSCode] Fixed file links without a line number moving the cursor of an open file to line 1
- [VSCode] Fixed a missing notification when a conversation running behind another one in the same panel needs a permission or an answer
- [VSCode] Fixed Manage Plugins not loading when Claude Code is slow to start or fails to start, so a plugin that blocks startup can be turned off
- [VSCode] Fixed proposed diffs showing and saving garbled non-ASCII text when `files.encoding` is not UTF-8
- [VSCode] Fixed approved edits and writes saving right-to-left marks as literal `\u200F` escapes on lines with Hebrew, Arabic or Persian text
- [VSCode] Fixed a model pick being ignored for the next message when Claude's process had ended or was still starting
- [VSCode] Fixed Rewind showing "No active session" after Claude's process had ended
- [VSCode] Fixed typing @ leaving a helper process running per tab when no browser is connected, except when Claude in Chrome's service can't be reached
- [VSCode] Fixed the session list opening every transcript at once, which stalled the editor's extensions and could leave sessions out in projects with many sessions
- [VSCode] Improved the time to the first reply in a new folder when the Python extension is installed and the folder has no Python
- [VSCode] Improved the sign-in screen to say when it opened because a request was refused
- [VSCode] Improved the speed of opening, restoring and switching back to long conversations, most of all with many file edits or where git is slow
- [VSCode] Improved responsiveness in long chats: smooth typing and large file writes while a reply streams, faster permission prompts, and far less freezing on send with accessibility support on
- [VSCode] Improved startup and memory use: the panel and new chat tabs open faster, a first message in a new tab is answered sooner, and on Pro and Max plans the folder trust dialog comes up sooner
- [VSCode] Improved speed in remote windows (SSH, WSL, containers): the panel starts, replies appear and sessions reopen faster
- [VSCode] Improved the time to a response for the first message after a chat has been idle for a few minutes on a machine that is low on memory
- [VSCode] Improved how fast chats start, open from history and come back after a restart on slow or antivirus-scanned disks
- [VSCode] Improved how fast diffs appear in reopened conversations, and removed diff menu entries that did not work
- [VSCode] Improved the @ file menu to list the files of open editor tabs first, the most recently used on top
- [VSCode] Changed saving a proposed diff to accept it only after you click or type in its proposed (right) side; a notification says when a save is refused or a close with Save applies nothing
- [VSCode] Changed diffs from a terminal session to open without moving keyboard focus, and beside a file with unsaved changes; to answer, click Accept or use the terminal
- [VSCode] Changed permission cards to show only Yes and No when `allowManagedPermissionRulesOnly` is set and the card would offer an allow rule; key 2 on those cards now answers No
- [VSCode] Changed a Claude tab to ignore Enter and show a notice when its Find box has lost the keyboard

#### 2.1.330

- Added sign-in to organizations managed in Anthropic's Enterprise Admin Console: after `claude auth login`, Claude Code applies the organization's settings and uses its cloud provider or gateway
- Added easel, a built-in mod that draws charts when asked and under MCP metrics results, on Pro, Max and, where available, Team and Enterprise on macOS and Linux; turn automatic charts off in `/config`
- Added `CLAUDE_CODE_FULL_SIGN_IN_LINK=1` to print the full sign-in link, if the short one shows an error or a script reads values from it
- Self-hosted runner: Added `--start-dir` / `SELF_HOSTED_RUNNER_START_DIR` to have Claude start its work in a folder of a repository, while settings and hooks load as without it
- Added a notice in cloud and self-hosted runner sessions when a plugin marketplace can't be fetched because its repository isn't one of the session's
- Self-hosted runner: Added a notice when Anthropic-managed git refuses a plugin's own repository, naming the plugin and what to do
- Added `commandPrinted` to `claude plugin install --json` results, true when the plugin's install command wrote to stderr, and `commandFailed` when it exited with an error, was killed or timed out
- Added `claude_code_self_hosted_runner_order_to_registered_seconds` to the self-hosted runner's `/metrics`: seconds from work order issued to registration accepted, on orchestrator-spawned runners
- Added `claude_code_self_hosted_runner_order_to_first_session_seconds` to the self-hosted runner's `/metrics`: seconds from work order to first session handed over, on runners started for a session
- Fixed Claude Code freezing for up to several minutes right after compacting a very long conversation
- Fixed WebFetch freezing the session for minutes on some pages, and returning an empty result for some others
- Fixed `ExitWorktree` and the worktree exit dialog deleting a worktree that another running Claude Code session was working in
- Fixed changes to user settings being lost when several Claude Code processes saved them at the same time
- Fixed `--continue` and `--resume` opening an empty session or failing when the last saved message had a missing or invalid timestamp
- Fixed the first prompt after a sleep of two minutes or more waiting three minutes on a connection that had died, on Linux and WSL
- Fixed turns failing with "JSON schema is invalid", and session files growing by many megabytes, when many MCP tools have an input schema that the API refuses
- Linux: Fixed Bash commands waiting seconds and showing no file diff for the rest of a session in slow repositories with large ignored folders such as `node_modules`
- Windows: Fixed Bash commands running slower for the rest of a session after Git Bash took 10 to 60 seconds to start, on machines with no custom start-up files
- Fixed `/rewind` sometimes restoring an older version of a file when two queued prompts, or stacked skills, ran together right after a turn that changed it
- Fixed text and images added when approving a permission prompt being dropped when the approved command or tool then failed
- Fixed MCP resources from claude.ai connectors and plugin servers not being attached when @-mentioned in the terminal's prompt box
- Fixed an MCP server that subagents declare being shut down when one of them finished, while other subagents or the session were still using it
- Fixed Claude in Chrome staying "not connected" after a brief connection problem, even though Chrome was open and signed in
- Fixed terminal sessions on Amazon Bedrock (Mantle) started with no model selected ignoring a pinned Opus model, and still calling an unavailable default model after announcing a fallback
- Fixed the rest of what you were typing being lost when a plan arrived in fullscreen mode
- Fixed claude.ai connectors with different names being dropped when they share a server URL (anthropics/claude-code#101856)
- Fixed plugins going missing from the installed list when several `claude plugin` commands ran at the same time
- Fixed task dependencies and metadata being lost when several task updates ran at the same time
- Fixed incomplete backups of `~/.claude.json` being kept, and displacing good ones, when the disk was full
- Fixed a long pause in Code Mode after code that read hundreds of files in projects with path-scoped rules or Read deny rules
- Fixed the built-in chart tool failing when Claude called it in Code Mode
- Fixed Code Mode ignoring an MCP tool's request to end the turn from a script in auto and bypass permissions modes
- Fixed Code Mode in auto mode dropping earlier thinking and rewriting the prompt cache when a mod added a note after a script loaded a skill
- Fixed Code Mode not restoring a file that a script had read after Esc and `/compact`
- Fixed `/context` undercounting system tools in Code Mode before Claude's first reply
- Fixed a stopped background subagent sometimes not staying stopped
- Fixed Claude still waiting for a background agent that was stopped just as it finished, in sessions run by an app or the SDK
- Fixed background sessions sometimes waking in their previous permission mode after approving a plan
- Remote Control: Fixed the note about background agents ended by a Stop from a phone or the web showing in the terminal as if you had typed it
- Remote Control: Fixed the mobile apps hiding the Diff and pull request buttons, or showing a stopped session as working, after turning it on mid-conversation
- Fixed environment variables written by a SessionStart hook being lost with `claude -p --continue`
- Fixed `claude -p` exiting 0 with no message when its output went to a file on a full disk: it now prints an error and exits 1, though a full NFS export may go unnoticed
- Fixed the system prompt keeping the earlier model's instructions when the model was changed after `/context` but before the first message
- Fixed Claude sometimes replying to its commit attribution reminder and ending the turn early after the model changed mid-turn; it can still happen where managed settings set the PR attribution line
- Fixed Esc not ending an LSP tool call that was waiting for a slow or stuck language server
- Fixed LSP tool calls and diagnostics failing when several calls or edits arrived while a language server was still starting
- Fixed `/mcp` listing plugin servers as built-in: they now stand under "Plugin MCPs", `--mcp-config` and built-in servers under "Other MCPs", and a server's page names its plugin
- Fixed an "MCP server blocked by enterprise policy: easel" warning showing at every start when an MCP allowlist or denylist excludes the built-in chart tool, which stays blocked
- Fixed `/stats` counting new activity in UTC days instead of your local time zone
- Fixed `/ultrareview` failing or reviewing the wrong code after the shell moved into another repository: it now stops and names both folders
- Fixed Grep reporting no matches when the pattern held a line break without multiline mode; it now reports the rejected pattern
- Fixed Jupyter notebooks saved with a byte order mark being reported as invalid JSON by the Read and NotebookEdit tools
- Fixed link reference definitions being dropped from CLAUDE.md and memory files that contain an HTML comment
- Fixed running Monitors keeping the earlier conversation in memory until they end
- Fixed some Claude Desktop sessions on third-party providers, other than scheduled tasks, ending a turn with "Prompt is too long" when a PDF larger than the context window followed a long conversation
- Fixed the choice between two user or project agent files declaring the same name depending on the order the file search listed them
- Fixed `claude daemon logs` never exiting inside a git repository when there is no log file
- Fixed markdown hiding a character or two after bold or italic text when a backslash came before an emoji later in the paragraph
- Fixed Edit refusing some valid hook commands in Claude settings files
- Fixed `Read` with a page range showing both halves of a scanned two-page spread on each of its pages
- Fixed line breaks and class stereotypes missing from Mermaid diagrams in HTML artifacts
- Fixed the Project instructions picker in `/config` showing only one of its four choices in a 24-row fullscreen window
- Fixed a subagent's own subagents and forks running on the plan-mode model in plan mode under `opusplan` or `haiku`
- Fixed WebFetch page summaries ignoring the `/effort` level when a gateway refuses the small fast model
- Fixed `claude -p` on Google Cloud's Agent Platform ignoring `--settings '{"fastMode":true}'` when the model comes from `ANTHROPIC_MODEL` or a settings file; such runs now bill at the fast mode price
- Fixed startup under `forceLoginOrgUUID` being refused after one temporary server error or dropped connection
- Fixed `claude mcp remove` giving no way forward for a claude.ai connector: it now says to turn it off in /mcp or remove it on claude.ai
- Fixed the /mcp "Connect on claude.ai" check saying "not connected" when claude.ai has a connector at the server's URL without its query
- Fixed `/install-github-app` and `/design-login` showing a generic failure for an account on hold instead of the on-hold notice and appeal link
- Fixed a running MCP task being reported as stopped when you move a session to the background; the background session can now follow the task, but not if its server uses stdio or sets headers
- Fixed self-hosted runners ignoring a session until they exited, after its failure report was lost or the session was given back to the same runner
- Fixed self-hosted sessions losing the prompt cache and earlier thinking when the list of repositories a restart couldn't prepare changed
- Self-hosted runner: Fixed tool calls behind a permission prompt vanishing with no result when a new runner took over the prompt, in sessions with telemetry off
- Fixed resumed self-hosted runner sessions starting without their pushed work in large repositories when `--push-outcome-on-release` is set
- Fixed self-hosted runner sessions being shown as working when Claude Code hangs at every start and `--startup-timeout-min` is from 2 to about 6
- Fixed `pkill -f` in self-hosted runner sessions on Linux ending its own shell with exit code 144, or the runner (needs a `pkill` with `--ignore-ancestors`)
- Fixed scheduled tasks on self-hosted runners having no tool to notify their owner when telemetry is off or a third-party provider is used
- Self-hosted runner: Fixed one slow `spawn-runner` hook keeping the orchestrator from claiming sessions for its free slots; it now polls every 4 to 6 seconds while a slot is free
- Self-hosted runner: Fixed a 403, such as an IP allowlist's, logged as a bad secret or token: most such lines now lead with the server's reason, so update log alerts that match the old words
- Fixed self-hosted runners' warn mode for repository settings stopping at the first finding of most kinds: it now goes on, up to 50 for a session, and says if it stops early
- Self-hosted runner: Fixed runners that start on a full disk taking sessions and failing them; they now wait for room and exit 1 after a minute with no session, unless started from a work order
- Self-hosted runner: Fixed a failed start suggesting a retry when the runner's machine had no git credentials; the error now says whom to ask and what to do if the repository is wrong
- Fixed the self-hosted runner's `last_poll_age_seconds` reading 0 while the runner had never polled successfully
- Fixed the notice about a skipped scheduled task that names no organization: it now says to start Claude Code with `--resume`, because `/resume` inside a running session doesn't run the task
- Fixed `claude plugin validate` wrongly warning that a mod's `AbovePrompt` or `AbovePromptList` hook never runs in VS Code
- Fixed `/design-sync` deleting a file it had just uploaded when Claude Design stored that file under a changed name
- Reverted 2.1.329's removal of the automatic retry when `max_tokens` exceeds a model's or gateway's limit
- Improved the claude.ai sign-in link shown by /login, `claude auth login` and `claude setup-token`: it is now much shorter
- Windows: Improved Grep and Glob speed by no longer starting a console host for each built-in ripgrep search on a local path
- Improved the speed of file diffs
- Improved `/config` search: most settings whose name starts with what you type come first, "effort" finds Model, and "dark" or "light" finds Theme
- Improved `/resume`: sessions where you only opened a screen such as `/model` and left are no longer listed
- Improved Reconnect in `/mcp` and `/plugin`: a server's page now stays open, with the cause in view, when the server still fails or needs sign-in
- Improved the error on macOS when sandbox deny lists are too long: it now names the long lists and how to shorten them
- Improved `/plugin` in fullscreen mode: the page of a plugin with errors now starts with those errors
- Improved `/ultrareview`'s cost confirmation on Team and Enterprise plans: it now says how much of your monthly spend limit is left when that is less than a review usually costs
- Improved self-hosted runner sessions on Amazon Bedrock or Google Cloud's Agent Platform to say so when they start on another default model because your account refused the first
- Windows: Improved the error when a session's folder is on a drive Claude Code can't verify: it says why, and whether retrying can help
- Improved Code Mode: Claude is now told how to look at images and PDFs
- Improved Code Mode: after Esc, "Interrupted" now shows under the stopped command in place of a red error
- Improved Code Mode: the terminal freezes for far less time after a subagent's script makes thousands of tool calls
- Changed recurring scheduled tasks and `/loop` to run up to 30 days instead of 7 while their session keeps running, and say when they end; tasks made before this release still end at 7 days
- Changed more `rm` commands aimed at the root, home, a top-level folder or the working folder to ask for approval; where nobody can answer, they're refused
- Changed `deniedMcpServers` name entries to hide only the named claude.ai connector, not others at its URL; to block them all, deny its exact URL
- Changed `claude --teleport` in some setups to print the git commands for switching branch instead of running them; with `-p` it exits 1 until you switch
- Changed unrecognized model names containing "sonnet" or "haiku" to use the shorter system prompt, like other unrecognized names; `CLAUDE_CODE_SIMPLE_SYSTEM_PROMPT=0` gives every model the full one
- Changed skills that Claude runs with a `model` setting, other than `context: fork` skills, to leave subagents, forks, compaction and `/recap` on the session's model
- Changed a subagent's model fallback to carry over: agents with no model and forks it then starts run on the fallback, and the agents they start use its Bedrock region
- Self-hosted runner: Changed `spawn-runner` hooks to start while earlier ones still run, up to `--hook-concurrency` per orchestrator (4 by default); set it to 1 if yours can't run beside another
- Self-hosted runner: Changed Bash commands to skip the file diff when nothing needs it, so transcripts can lack it; set `bashEditDiffEnabled` to true in managed settings to get every diff
- Changed self-hosted runners to stop a session's start at once, without trying other runners, when a checkout hook exits with status 108
- Changed prompt hooks to accept model aliases such as `haiku` or `sonnet` in their `model` field
- Changed `/design-sync`'s fallback build of the reference Storybook to use only a Storybook installed in the project
- Changed subagent progress summaries in terminal sessions signed in to a Claude apps gateway to be written from short notes instead of the whole conversation, using far fewer tokens
- [VSCode] Added `/fork` to fork a conversation after its last reply (anthropics/claude-code#69272)
- [VSCode] Added `/workflows`, which opens the agent map with running workflows
- [VSCode] Added the `claudeCode.escapeStopsClaude` setting; turn it off so Escape does not stop Claude (anthropics/claude-code#91536)
- [VSCode] Added the `claudeCode.pinPrompt` setting to let your message scroll away instead of staying pinned
- [VSCode] Added the `claudeCode.contextUsageThreshold` setting for when the context indicator shows (anthropics/claude-code#93036)
- [VSCode] Added a `prompt` argument to the "Open in Side Bar" command for keybindings and extensions
- [VSCode] Added Move up and Move down to a session group's menu (anthropics/claude-code#98654)
- [VSCode] Fixed VS Code opening and focusing its terminal on every prompt of a connected terminal session
- [VSCode] Fixed copying a code block adding a trailing newline that ran the command on paste (anthropics/claude-code#96976)
- [VSCode] Fixed holding Enter on `/rewind` restoring files, and a double click on Remove or Delete removing a memory, MCP server or plugin marketplace, without confirmation
- [VSCode] Fixed Enter on a question card sending your earlier answer instead of picking the focused one, and arrow keys not working after an "Other" answer; answered questions reopen on your pick
- [VSCode] Fixed a held-down Enter key sending a half-written message or running a typed slash command
- [VSCode] Fixed Cmd+A, C, V, X and Z not working in the rename box and dialogs on macOS
- [VSCode] Fixed Ctrl+F and Ctrl+P not moving the caret in the message box on macOS
- [VSCode] Fixed the Accept and Reject buttons doing nothing on a proposed diff moved to a new window
- [VSCode] Fixed Accept and Reject Proposed Changes showing over the chat, the terminal tab and other files; they now show only on the proposed diff
- [VSCode] Fixed a slow-starting Claude tab taking the keyboard away from the file you had gone on typing in
- [VSCode] Fixed unsaved changes and new problems being missed on macOS and Linux for files whose path contains `#`, `?` or `%20`, such as a `C#` folder
- [VSCode] Fixed whole-line selections counting one line too many in the selection chip, in @-mentions and in what Claude is told, and file links leaving out the last line of a range
- [VSCode] Fixed a conversation forked in the panel re-running an old, unanswered prompt by itself after a window reload
- [VSCode] Fixed a forked conversation running the original conversation's `/loop` schedules a second time
- [VSCode] Fixed /clear giving no sign that the session still runs without a newly trusted folder's CLAUDE.md and settings
- [VSCode] Fixed dialogs closing, and losing typed text, when a text selection was dragged past their edge
- [VSCode] Fixed advisor calls showing as "Unsupported content type" (anthropics/claude-code#73499, anthropics/claude-code#64158, anthropics/claude-code#90471, anthropics/claude-code#73637)
- [VSCode] Fixed the session list showing no status for the sidebar chat's session (anthropics/claude-code#93898)
- [VSCode] Fixed the plan preview's Add Comment button vanishing after a fast double click on a word
- [VSCode] Fixed long lines cut off in the Edit Notebook Cell row, permission rules squeezed in a narrow panel, hard-to-see question card marks, and menus moving the chat after a declined trust prompt
- [VSCode] Fixed signing in to an account on hold showing a generic failure instead of the on-hold notice and appeal link

#### 2.1.329

- Added a trust dialog warning that says where a folder's hooks are declared
- Added a warning in the conversation, in Claude Desktop and other non-interactive hosts, when hooks in managed settings fail to load
- Added this session's scheduled tasks, `/loop` wakeups, the goal and this conversation's forks to `/tasks`; x stops one after asking
- Added a "Server message" row to a server's page in `/mcp` that shows the JSON-RPC error message of a remote HTTP MCP server that refuses the connection
- Added a "Marketplace auto-update" row to `/status` that names managed marketplaces that get no automatic updates, and why
- Added support for turning on Code Mode while OpenTelemetry events and metrics are enabled; each tool call the code makes sends its events; tracing still keeps it off
- Fixed `~/.claude.json` sometimes being reset to defaults when a network stall or file lock made it unreadable and cleared during a save
- Fixed repeated sign-outs on macOS when Claude Code could read the Keychain but not save to it. That session now stops at expiry and says why, and other sessions stay signed in
- Fixed `/terminal-setup` corrupting VS Code settings or keybindings files around block comments, and reporting success while losing the Shift+Enter binding where keybindings.json has an unclosed string
- Fixed files accepted through the IDE diff being saved without their last newline, and losing their byte order mark (BOM) when an edit was accepted by saving the diff in VS Code
- Fixed picking a cloud session in `/teleport` replacing your open conversation: the pick now starts a new session, as `/clear` does, and `/resume` brings the old one back
- Fixed `/usage-credits` asking Pro and Max users to log in again after opening the browser, and the link disappearing after 8 seconds if the browser doesn't open and a task stops for usage credits
- Fixed `/usage` saying usage credits are off when they had run out or reached the monthly limit, and `/model` not telling Pro and Max users when that limit blocks a model that runs on usage credits
- Fixed the spend limit menu showing your spend as your monthly limit and wrapping its rows under the pointer in narrow windows
- Fixed a status line script that prints without end freezing the prompt and using gigabytes of memory
- Fixed an empty, frozen screen after approving managed settings while the --resume picker, the trust dialog or another set-up screen was waiting
- Fixed choosing Default in `/model` replacing your saved model with your organization's default when the Default row already showed your saved model
- Fixed an MCP server being signed in again after you cleared its authentication while a token refresh was running
- Fixed background MCP tasks that stalled after a slow reconnect: Claude Code now reconnects most HTTP MCP servers by itself when one is left on an older protocol version
- Fixed PDFs, images and `.docx`, `.xlsx` or `.pptx` files that MCP servers or websites send as `application/octet-stream` being saved as .bin, which kept Claude from reading the PDFs and images
- Fixed `/code-review <pr number>` sometimes reviewing the checked-out branch instead of the pull request without saying so: it now reads the pull request with `gh pr diff`, or says when it can't
- Fixed `/code-review` stopping at a permission prompt, on most models, to look for a `~/.claude/CLAUDE.md` that doesn't exist
- Self-hosted runner: Fixed `--push-outcome-on-release` sometimes deleting a session's branch on the git host
- Fixed Code Mode hiding a script's finished edits and the stopped command after Esc, and losing them on exit
- Fixed a runaway loop in Code Mode filling the machine's memory; it is now stopped at a limit
- Fixed a background agent running on when it was stopped while it was being resumed
- Fixed background shell commands using memory for the earlier conversation until they exit
- Fixed Remote Control using memory for the earlier conversation after a compaction or `/clear` in sessions run by Claude Desktop, IDEs or the SDK
- Fixed Stop not ending a request in Claude Desktop sessions on Bedrock while it waits on a hung AWS credential_process or sign-in call
- Fixed Claude sometimes failing to send you a file on its first try on Opus 4.8 and Opus 5
- Fixed Claude not being told that a connected MCP server's tools could not be loaded, and taking it for a server with no tools, in sessions with tool search
- Fixed `claude mcp login` and `/mcp` saying a service doesn't accept sign-ins from Claude Code when the service's client registration had been retired (HTTP 410 Gone)
- Fixed another case of claude.ai-synced plugin hooks failing with "Plugin directory does not exist" while a session was still running on macOS
- Fixed auto mode asking for manual approval to `rm` a symlink that points outside the working directory or at itself
- Fixed `/sandbox` on Linux listing `allowUnixSockets` entries as allowed: they don't open those sockets there, and `/sandbox` now says so
- Fixed pressing Esc twice to clear a mistyped code ending the sign-in in `/install-github-app`
- Remote Control: Fixed sessions going back to their first effort level after a restart while the app still showed the level you picked (not yet for sessions that start in Ultracode)
- Fixed a removed plugin's MCP server staying connected in headless sessions after `reload_plugins` or when the account's plugin list drops it
- Fixed the Claude Docs connector's tools going missing when a plugin or MCP server at the same address failed to connect, and its error wrongly suggesting `/login`
- Fixed a new skills, commands or agents folder being missed when `--add-dir` names the working directory or Claude Code starts in the home folder
- Fixed sessions started from a pre-warmed process ignoring the `autoCompactWindow` setting in the project's `.claude/settings.json`
- Fixed `CLAUDE_AUTOCOMPACT_PCT_OVERRIDE` staying in effect in a running session after it is removed from settings.json
- Fixed the Agent tool's `effort` parameter being ignored for named teammates in agent teams
- Fixed `/auto-mode-setup` ignoring recent auto mode denials when it scans a project for rules to suggest; it may now offer allow rules from them, and you review each before it's saved
- Fixed a false "Couldn't save this change" warning after adding a permission rule or directory in a subfolder or worktree whose own `.claude/settings.local.json` is unreadable or malformed
- Fixed cloud sessions telling Claude to run a network proxy check after a failed request, which auto mode then blocked
- Fixed headless rewind and fork going ahead while a message sent right after a model change still waited on it
- Fixed Claude not being told when a background task was stopped while a cloud session was restarting
- Fixed `/team-onboarding` reporting a guide as shared on Team and Enterprise plans when the server refused the upload
- Fixed panels and questions being cut off at the prompt in fullscreen, `/help`, history search and the background tasks list losing rows or titles in short windows, and tables wrapping in dialogs
- Fixed resumed sessions showing "Rejected" or "Declined" for edits, questions and plans that were cut off when the session ended
- Fixed `/passes` showing the wrong number of passes after a server error, and offering usage credits for sharing when no guest passes are left
- Fixed `claude --help` output being cut short when piped to another program
- Fixed `/terminal-setup` turning on "Use Option as Meta key" in Terminal.app on macOS 27, and tips there suggesting Option+Enter instead of Shift+Enter
- Self-hosted runner: Fixed setup failing on Git LFS repositories cloned through Anthropic-managed git; sessions now start on pointer files, and `git lfs pull` fetches the content
- Fixed sessions on self-hosted environments not starting from a git remote with an SSH host alias, GitHub SSH certificates or a GHE.com SSH user; an unresolved alias's error gives two git commands
- Fixed remote MCP servers in self-hosted runner sessions staying without tools, or (over https) disconnected, after a timeout or network error
- Fixed self-hosted runner sessions being shown as having stopped responding while Claude Code was still starting
- Fixed Code Mode keeping in memory every large text file that code read, and memory growing each time a background subagent was woken
- Fixed Code Mode stopping a script at its ten-minute limit while an MCP form, an MCP link prompt or a prompt that always asks was waiting for an answer
- Fixed Code Mode scripts receiving a "moved to the background" message as data from most MCP calls over two minutes: the script now waits up to ten minutes, then gets an error
- Fixed mods that list only some tools silently turning Code Mode off; such a mod no longer keeps it off, so use managed settings for that
- Fixed Code Mode ignoring an MCP tool's request to end the turn when the tool was called from a script that Claude waits for
- Fixed a Code Mode script's `let x;` keeping the value that an earlier script gave `x`
- Fixed a Code Mode script's call with no argument failing with a missing-parameter error on tools that need none
- Fixed Code Mode scripts losing access to tools through `tools` in sessions with more than 4,096 tools
- Fixed the `/code-review` findings card often showing "high" for a review that ran at medium, on most models
- Fixed key hints in permission prompts, questions, `/model` and `/rewind` ignoring `keybindings.json`
- Fixed auto-scroll, the PR status badge, the auto-compact warning and the ultracode tag not following the `/config` switches that control them in a running session
- Fixed a custom cancel key not working in `/add-dir`, `/tui` feedback and the save-workflow form
- Fixed arrow keys in the save-workflow form moving the selection in the workflow view behind it
- Fixed `/config` saying nothing, or "dismissed", after changing many settings
- Fixed Read and @-mentions showing one line too many for files that end in a newline
- Fixed `/status` not naming the model that opusplan and haiku use in plan mode
- Fixed `claude doctor` advising a Keychain unlock inside a macOS sandbox, where unlocking can't help
- Fixed the "Jump to bottom" pill staying hidden after copying text and scrolling away, the row under it going blank when its label changed, and quick PageUp presses scrolling too far in fullscreen
- Fixed a screen update sometimes being skipped when memory is low
- Fixed long code blocks losing a blank line and repeating another in scrollback
- Fixed prompt suggestions sometimes showing placeholder text such as `_(no suggestion)_`
- Fixed the line about earlier messages on resume blaming a damaged file when the file was intact
- Fixed characters disappearing from the prompt when its text held a color code that sets several styles and a keyword or command was highlighted
- Fixed `/rename` and `UserPromptSubmit` hook titles in `claude remote-control` sessions not showing on claude.ai and mobile
- Fixed the Remote Control diff listing a file twice when the branch renamed it and it was then edited
- Improved the automatic clean-up of old sessions on computers with managed settings
- Improved `/tui` and other in-place restarts to wait briefly for a login refresh, so they are less likely to sign you out
- Improved memory use in long sessions that edit many files, and in long Claude Desktop sessions on macOS and Linux with many large MCP tool results
- Windows: Improved start-up and the first search on PCs where Claude Code's search program starts slowly
- Improved auto mode's handling of a short reply such as "yes" to Claude's question when telemetry is off, behind a gateway to the Anthropic API, or on Microsoft Foundry
- Improved memory use of idle Claude Desktop and SDK sessions after a long turn, and after `--resume` or `--continue` of a session that holds screenshots or large tool results
- Improved how fast a Claude Desktop Code session with Remote Control on is ready for the next message after an answer
- Improved cloud sessions to retry plugins that failed to download at startup
- Improved Code Mode: the terminal freezes for far less time after a script makes thousands of tool calls
- Improved Code Mode: after starting a subagent, Claude now gets the same guidance on waiting as outside Code Mode
- Updated computer use on macOS to newer safety rules, so some actions are refused and some apps have less access
- Changed saved scheduled tasks: in new signed-in sessions, most saved by earlier versions need scheduling again, though `--resume` of their own session still runs them
- Changed `/code-review` with no target on most models to review the whole branch against the default branch, and fixed it losing the diff on multi-commit branches
- Changed auto mode to run `git status` less often so most requests wait less in large repositories; a git command that discards changes may be blocked until the working tree is checked
- Changed `/code-review <pr number> --fix`, and `/code-review` given a pull request URL, to stop without reviewing when `gh pr diff` is refused or fails
- Changed 'Exit and stop tasks' to end this session's scheduled tasks so they don't run again on resume, unless you exit while Claude is responding
- Changed some teammate panes to start through /bin/sh, so they may not read shell start-up files
- Changed computer use on macOS to give up on an app launch that has not finished after 30 seconds
- Gateway: Changed the start-up warning shown while `access_control.allow_cidrs` is empty to a notice at every start, boxed in text logs: never expose the gateway to the public internet
- Self-hosted runner: Changed a second host name's clone of the same owner/name to go under `_repos/clones/<host>/` in the base folder; no clone moves
- Self-hosted runner: Changed repositories with unusual characters in their address path to clone anew in a new folder; rules and volumes naming the old one stop applying, and the old clone stays put
- Self-hosted runner: Changed `--repository-folder` to take most folders in the base folder at `--capacity 1` (above 1, one there stops start-up); another repository's session overlapping one is refused
- Changed Code Mode so a PreToolUse hook that errors no longer refuses a script's tool call, as outside Code Mode; set `"onFailure": "block"` on a command, HTTP or MCP tool hook that must refuse
- Changed Code Mode to refuse a script's read of a line range over 256 MiB, which could use gigabytes of memory, and fixed reads of very long lines timing out
- Changed Code Mode to also start when telemetry, nonessential traffic or feature flags are turned off; an administrator can keep it off in managed settings
- Changed Code Mode to run a script that declares its own `log`, `preview` or `sleep`, which it used to refuse
- Changed macOS login renewal to test the Keychain with a `Claude Code-write-check` item
- Changed the `/tasks` header and the footer's background count to one number covering shells, monitors, MCP calls, agents, workflows and scheduled tasks
- Changed Stop and SubagentStop hooks to list a Monitor's script as `monitor`, not `shell`, in `background_tasks`
- Removed 2.1.326's automatic retry at the limit named in a `max_tokens` error; behind a gateway whose model takes fewer output tokens, set `CLAUDE_CODE_MAX_OUTPUT_TOKENS` to that limit
- [VSCode] Added a line above the message box after you decline the trust prompt, with Review trust to bring the prompt back without reloading the window
- [VSCode] Fixed being signed out of Claude Code in every window and terminal when the sign-in server took 10 to 30 seconds to answer the extension's token refresh
- [VSCode] Fixed keys pressed while an input method (IME) is composing moving focus on or declining a permission prompt, running menu rows and closing dialogs (anthropics/claude-code#106358)
- [VSCode] Fixed the permission prompt for Bash, Edit, Write and other built-in tools not showing why a safety check asks
- [VSCode] Fixed a half-written plan comment being lost or moved to another passage, and an input method's Enter sending the comment, ending a session rename or picking an @-mentioned file
- [VSCode] Fixed the limit banner not saying when usage credits are in use, and the session survey covering that banner and the usage credits card
- [VSCode] Fixed screen readers not announcing a permission request that arrived while the Account & Usage dialog was open until that dialog was closed
- [VSCode] Fixed a proposed-edit diff tab staying open, with an Accept button that did nothing, after its terminal Claude Code session disconnected
- [VSCode] Fixed short tool inputs and outputs cut off at the panel's edge with no way to read the rest (they now open in an editor tab), and dragging to select text also opening one
- [VSCode] Fixed the Up key putting an earlier message over text that an input method (IME) is composing in the message box (anthropics/claude-code#101294)
- [VSCode] Fixed dropping an Explorer folder onto the chat inserting nothing on VS Code 1.103 to 1.139 or in a floating chat window, and the drop highlight vanishing with a false "Hold Shift" hint
- [VSCode] Fixed a permission prompt moving keyboard focus away from the details you were scrolling as its buttons switched on
- [VSCode] Fixed file links in a Claude tab opening in another editor group when `claudeCode.lockEditorGroups` is off (anthropics/claude-code#108884)
- [VSCode] Fixed ranges written with a single tilde (`3~5 … 7~10`) losing their tildes and showing struck-through text between them; only `~~text~~` is struck through now
- [VSCode] Fixed dictation errors wrapping into a narrow column, the spinner turning while a question card waits, and a NUL symbol after each letter in the output of a failed UTF-16 command
- [VSCode] Changed Down to stop at the last item of a permission prompt instead of wrapping to Yes
- [VSCode] Changed command output to show hidden characters and control sequences other than plain colors as symbols, so Persian, Khmer, Lao, Sinhala and Malayalam text can look broken or out of order

#### 2.1.328

- Added auto mode for Claude Opus 4.6 and Sonnet 4.6 on Amazon Bedrock, Google Cloud's Agent Platform, Microsoft Foundry and Claude apps gateway; interactive sessions with no permission mode start in it
- Added `"onFailure": "block"` for `mcp_tool` hooks, as for command and HTTP hooks: a hook whose call fails blocks the action
- Added a warning when a message from a session that skips permission prompts may be held and dropped by a cloud session
- Added a notice in `/status` and `claude doctor` when an OpenTelemetry exporter has no endpoint and its data would likely be lost
- Added `CLAUDE_CODE_DISABLE_DEFERRED_TOOL_RESUME`, which lets a host stop `claude -p --resume` and `--continue` from running a tool call that a hook deferred
- Added support for apps that embed Claude Code to switch on the policy plugin's `allowManagedModsOnly` option; an admin's managed settings still win
- Added a startup warning to the Claude apps gateway when a policy's `maxEffortLevel` is not a valid effort level
- Self-hosted runner: Added `--repository-folder` to name the folder that sessions use for a repository at `--capacity 1`, in place of its path under the base folder, which can't be a symbolic link
- Self-hosted runner: Added a start-up warning when the host's settings.json sets a default permission mode that sessions ignore
- Self-hosted runner: Added `--hook-label` to `claude self-hosted-runner orchestrator`, to hand chosen session labels to the `spawn-runner` hook
- Self-hosted runner: Added `--metadata key=value` to `claude --environment`, to label a session for the `spawn-runner` hook
- Self-hosted runner: Added `claude_code_self_hosted_orchestrator_session_queue_wait_by_reason_seconds` to the orchestrator's `/metrics`, so a re-opened session's wait can be told from a new one's
- Self-hosted runner: Added an orchestrator metric, `claude_code_self_hosted_orchestrator_sessions_given_up_total`, that counts by cause how often Anthropic gave up starting a runner for a session
- Fixed Bash commands in zsh stopping with a "not found" error at a word that starts with `=`, such as `echo ====` or `[ a == b ]`; `=cmd` no longer expands to a command's path
- Fixed automatic compaction reusing the session's earlier system prompt instead of rebuilding it the way `/compact` does
- Fixed markdown rendering freezing on some very long or malformed input
- Fixed rare screen freezes
- Fixed Esc often being lost at a permission prompt or question when you typed straight after it; in terminals that send Alt as Esc and a key, an unused Alt or Option key now declines there
- Fixed a paste or a terminal's reply being typed into the prompt when a slow connection cut it in two
- Fixed saving a scheduled task erasing the project's other saved tasks when the scheduled tasks file can't be read, on third-party providers or with telemetry or feature flags turned off
- Fixed a scheduled task with a typo in the project's scheduled tasks file being deleted the next time that file was saved
- Fixed a case where a resumed cloud session could lose its compaction summary or recent messages when a message was saved late
- Fixed the token counts on the spinner and for subagents counting a retried reply twice, missing replies that were not streamed, and standing still while Claude thinks
- Fixed the error shown when usage credits run out mid-response, which named a rate limit
- Fixed auto mode failing every turn outside Claude Desktop with `CLAUDE_CODE_DISABLE_EXPERIMENTAL_BETAS` set behind a gateway rejecting betas, on Bedrock, Agent Platform, Foundry or Claude apps gateway
- Fixed `CLAUDE_STREAM_IDLE_TIMEOUT_MS` not lengthening the 5-minute connection limit on gateways, custom base URLs and cloud providers
- Fixed some Claude Desktop sessions on third-party providers, other than scheduled tasks, ending for good with "Prompt is too long" after large tool results; the largest are now left out
- Fixed MCP tools whose input schema starts with `anyOf`, `oneOf` or `allOf` going missing on third-party providers or with telemetry or feature flags turned off
- Fixed an MCP tool with an invalid input schema failing requests on third-party providers or with telemetry or feature flags turned off; the tool is now left out and Claude is told why
- Fixed effort being turned off for a subagent's model for the session if Bedrock, Google Cloud's Agent Platform or Foundry refused its progress summary's effort setting (regression in 2.1.327)
- Fixed Code Mode stopping a script when a permission prompt outside auto or bypass mode, a plan approval or a question stayed open for ten minutes
- Fixed Code Mode scripts in auto and bypass-permissions modes failing to call an MCP server that had connected while the previous script was running
- Fixed Code Mode scripts not running in the background in auto or bypass permissions mode in a session chosen in the `claude --resume` picker
- Fixed Code Mode losing a loaded skill, hook context or a note typed with a permission approval when resuming a session in which one reply ran several scripts
- Fixed Claude not being told that a Code Mode script was cut off when the session was resumed from the picker or in a mode that asks for permission
- Fixed Code Mode silently using `undefined` for top-level variables that an earlier failed script never set
- Fixed Code Mode scripts not being told when a failing command's long output was cut
- Fixed Code Mode refusing valid scripts that start with a `{` block
- Fixed Code Mode refusing scripts that use both a top-level `await` and a top-level `return`
- Fixed an @-mentioned small file not being attached in Code Mode after a script had read or written it
- Fixed Code Mode offering `write()` and `edit()` to read-only subagents that can't call them
- Fixed Claude starting a turn by itself in Code Mode when Esc was followed by a command such as `/model`
- Fixed Claude in Code Mode not being told to run workflows only when you ask, or the workflow size you set in `/config`
- Fixed Remote Control repeating the same disconnect message, and telling you to retry a session that can't reconnect
- Fixed a waiting permission prompt being lost, and its answer ignored, when a remote session restarted while the service was slow
- Fixed cloud sessions resuming a cleared conversation after a rewind followed by `/clear`
- Fixed a remote session losing a turn's tool calls and results when its runner or worker was lost after a dropped model stream had been retried
- Fixed cloud and Remote Control sessions that just started, or have an @ in their title, being unreachable in cross-session messaging from a session with Remote Control on
- Fixed Claude being told that cloud sessions can never reply; it now learns when a reply can come and how else to get the result
- Fixed `/diff`, the Changes pane of Remote Control sessions and the diff beside an edit leaving out committed work after a command moved into another repository
- Fixed Remote Control not showing a running workflow's agents when a session run by an IDE extension or other SDK app is opened over an hour after the workflow last made progress
- Remote Control: Fixed an idle Desktop or VS Code session showing as running after Remote Control is turned on
- Fixed the model saying background agents were still running after an SDK interrupt had stopped them
- Fixed Send now in the desktop app and SDK hosts telling Claude that a stopped web search found no results
- Fixed Cmd+letter being typed into the prompt in terminals that report Cmd
- Fixed Ctrl+click opening a link twice in GNOME Terminal, side mouse buttons acting as clicks, and the first wheel notch in the other direction being ignored after a pause, in fullscreen mode
- Fixed Shift+Enter in Konsole outside tmux and ssh, and Alt shortcuts on non-Latin keyboard layouts in terminals that speak the kitty keyboard protocol
- Linux: Fixed pasting in other apps freezing while Claude Code is suspended with Ctrl+Z, when `xclip` or `wl-copy` is installed
- Linux: Fixed Ctrl+V missing the clipboard image, pasting an old one or hanging
- Fixed text copied in fullscreen mode including the quote bar, losing spaces at line wraps when a drag scrolled upward, or missing words under the "Jump to bottom" pill
- Fixed an image path pasted into a `!` command becoming an attachment
- Fixed Ctrl+C showing no exit warning while the `?` shortcuts list is open
- Fixed Ctrl+R search in fullscreen mode and the `/theme` color editor picking the wrong row when keys arrive together, and keys being dropped there and in the search of `/config` and `/plugin`
- Fixed wrong or missing colors inside GNU screen
- Fixed many background notifications cutting into the top border of open dialogs in fullscreen mode
- Fixed a message to a background agent showing a long file path in place of a pasted image
- Fixed `/goal` removing a skill's Stop hook, or ending early on another hook's result, when both had the same wording
- Fixed `/bug` saying cancelled after the report was sent
- Fixed Esc not dismissing the transcript share question for Pro and Max users
- Fixed `/hooks` losing your place when going back
- Fixed `/export` writing a file named `.txt` when the name was left empty
- Fixed `/terminal-setup` in Zed replacing a symlinked `keymap.json` with a plain file
- Fixed `/install-github-app` adding a code review workflow when asked to update the existing workflow file
- Fixed `/plugin` reopening a skill, or closing the open page, when a slow save or removal finished after you went back
- Fixed `/plugin` asking to uninstall the wrong plugin, or ignoring Esc, after leaving a plugin while a change was still running
- Fixed typing and arrow keys not working on the `/plugin` Installed tab after a search with no results or a click on the tab row
- Fixed holding Enter in `/plugin` turning off several installed plugins
- Fixed the `/usage` plugin total stopping at 2,000 tokens on 1M context models, and low token estimates in `/usage` and `/plugin` when no model is picked
- Fixed Esc on the Bedrock access keys step closing `/login` instead of going back
- Fixed `/exit` and Ctrl+D describing running work differently, and `/exit` warning about a workflow that had stopped
- Fixed Claude calling an artifact private after reading one in a shared folder or publishing to another organization's, and saying only named people can open one when its folder's people can too
- Fixed a plugin's toast sometimes showing another plugin's text
- Fixed a mod saved just after a turn began sometimes reloading mid-turn instead of at the turn's end
- Fixed one malformed `OTEL_RESOURCE_ATTRIBUTES` entry dropping the variable's other labels from metric points, events, and spans. Now only that entry is left off
- Fixed agent hooks running past their timeout while compacting after a request was refused as too large
- Fixed a crash at startup when `FORCE_COLOR` is set to a negative number
- Fixed a crash in secret masking when the machine is almost out of memory
- Fixed the Bash sandbox on Linux renaming `.git/HEAD` after each command when the branch name is not valid UTF-8
- Self-hosted runner: Fixed all running sessions being stopped when a proxy or web filter answered a poll with HTTP 200 and a body such as `{}`; the runner now retries such a poll
- Self-hosted runner: Fixed deletion of a kept clone's objects or refs, and of commits that existed only there, after a temporary disk error; that start now fails instead
- Fixed self-hosted runners stopping when their token ran out on a host whose clock is slow or was set back
- Self-hosted runner: Fixed sessions with Anthropic-managed git losing git access to GitHub after a script or hook in the session ran `claude` again
- Fixed self-hosted runners with Anthropic-managed git being unable to fetch or push where the machine's git config sets `http.proactiveAuth`
- Self-hosted runner: Fixed a runner that exited without telling the server when setup failed after it had registered; it now deregisters with a reason, and an on-demand runner reports the failed start
- Self-hosted runner: Fixed archiving or requeueing a session not taking effect while it waited for another session to prepare the same repository (`--capacity` above 1)
- Self-hosted runner: Fixed a session with a damaged `.claude.json` failing every later start under `--trust-workspace false`; it now starts on defaults, with MCP servers turned off there on again
- Self-hosted runner: Fixed a failed start's message losing the words that say what failed when a checkout hook or git printed a lot
- Fixed the self-hosted runner skipping its post-session hook when a disk stalled for a few seconds; on a dead disk a session's end can take 25 seconds longer by default
- Fixed self-hosted runners: a session that resumes in a new Claude config directory no longer loses its task list
- Fixed Claude not being told when a self-hosted session starts without one of its repositories, and why
- Self-hosted runner: Fixed `--correlation-id` of `claude --environment` not reaching the `spawn-runner` hook
- Fixed the self-hosted runner setup wizard's key rotation advice, which now warns that revoking a key stops the sessions running under it
- Improved `claude -p` and SDK sessions to fetch managed-settings plugins that have their own git repository, in the background, for a later session
- Improved how soon managed-settings plugins from a git marketplace load on a fresh machine in `claude -p`, SDK and Claude Desktop sessions; a short run may exit up to 30 seconds later
- Improved the time to resume large sessions
- Improved memory use when resuming a session with many images
- Improved memory use and response time in long SDK and desktop sessions that run slow commands or tools
- Improved Code Mode's speed in auto and bypass-permissions modes by removing a 0.75 second pause after most scripts
- Improved prompt caching for new Code Mode sessions that have MCP servers, and Claude is now told when a server is still connecting and when the list of servers changes
- Improved Code Mode's token use with shorter tool descriptions
- Improved Code Mode to show the command a script is running, and its output, while it runs
- Improved Code Mode edits: an edit that changes nothing no longer stops a script, and Claude is told where a failed edit matches or comes closest
- Improved Code Mode: Claude is now told which tool calls were still running when a script failed
- Improved how Claude starts dev servers in Code Mode's auto and bypass modes: Claude is told to run them as background tasks that show in `/tasks`
- Windows: Improved Code Mode by telling Claude that scripts' shell commands run in Git Bash and that PowerShell aliases run instead of functions with the same name
- Improved starting several in-process teammates at once: far fewer now fail with "Lock file is already being held"
- Improved the computer use approval dialog: it now shows each app's level of access and plainer warnings
- Improved cross-session messaging: Claude now explains that Remote Control is off when a cloud session or another computer is not listed
- Improved `claude -p` text output to say on stderr when a message from another session is held or dropped, and how to allow it
- Improved Claude's answers on who can open an artifact it published: Claude is now told to check the artifact again instead of repeating the last publish's answer
- Improved resumed self-hosted runner sessions: Claude now checks whether its earlier work is still there, and says what is missing
- Changed plan mode and Bash prompts for Opus 4.6 and Sonnet 4.6 on third-party providers to use and offer auto mode, as on newer models; `disableAutoMode` turns both off
- Changed Code Mode to no longer run UserPromptSubmit hooks, managed ones included, on scripts' output; to redact that output, use a PostToolUse hook with `updatedToolOutput`
- Changed `/code-review` on most models to report only bugs and CLAUDE.md violations; run `/simplify` for reuse, simplification and efficiency cleanups
- Changed `/code-review` to mark each finding Important, Pre-existing or Nit on most models, and to end each summary with a suggested fix; a clean review's list now reads "Code review found no issues."
- Changed `deniedMcpServers` entries of the form `claude.ai <name>` to apply to that connector in cloud and self-hosted runner sessions too
- Changed managed `PostToolUse` hooks to no longer fire for calls refused before they ran: no log entry, rewrite, block or stop there; `PostToolBatch` gets most, not marked as refused
- Changed `/bug` to ask Yes or No before sending, so repeated Enters no longer send a report or open GitHub
- Changed subagents in `claude -p`, the Agent SDK, desktop and VS Code to wait for their own subagents by default when `CLAUDE_CODE_FORK_SUBAGENT=0` is set
- Changed `claude -p` with `CLAUDE_CODE_FORK_SUBAGENT=0` to count a background subagent and those it waits for against one 10-minute wait; raise `CLAUDE_CODE_PRINT_BG_WAIT_CEILING_MS` for longer chains
- Changed a shell command rewritten by a PermissionRequest hook to a sandbox-excluded command to run outside the sandbox
- Changed the Claude in Chrome welcome screen and `/chrome` to say that Claude Code asks before Claude acts on a site, unless your permission mode or a rule in `/permissions` answers
- Changed Claude Desktop and Agent SDK sessions on third-party providers or with telemetry or feature flags off to end the turn when closed with a question open, instead of continuing without an answer
- Changed pasted text to be marked for Claude as pasted, on third-party providers or with telemetry or feature flags turned off
- Changed subagent progress summaries in terminal sessions on the Anthropic API to be written by the default small fast model from short notes, also with telemetry off, using far fewer tokens
- Changed how a sandbox that can't start is reported, unless `sandbox.failIfUnavailable` is set: the next sandboxed Bash command is refused and says that the sandbox is off for the session
- Changed `/list-agents` to show its list to you alone; Claude lists sessions itself when needed
- Self-hosted runner: Changed the built-in `gh api` to be off by default where settings guard Claude's GitHub tools by name; `--use-anthropic-gh true` turns it on
- Self-hosted runner: Changed a `claude` that a wrapper script runs before the session's own `claude` is up, or after it has ended, to have no Anthropic-managed git
- Self-hosted runner: Changed `CLAUDE_RUNNER_SESSION_UUID` and `CLAUDE_CODE_REMOTE_SESSION_UUID` to both be set for the session and its `checkout`, `post-session` and `spawn-runner` hooks
- Changed self-hosted runners at `--capacity 1` to refuse a session earlier when the path of a repository it pushes to is a symbolic link
- [VSCode] Added a notice when a message from another session is held, with a link to the settings file that can allow it
- [VSCode] Fixed the permission prompt cutting off its No button, reply field or title when the panel is low or a command, URL or description is long
- [VSCode] Fixed failed or blocked tool calls showing no reason or a reason cut short, and Glob and Grep counting an error as results

[truncated: kept 233758 of 1559356 chars at a heading boundary; newest-first changelog; only the latest entries are kept]
