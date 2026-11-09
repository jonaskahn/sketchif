# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 jonaskahn
<#
.SYNOPSIS
Puts the sketchif skill where your AI tools look for skills.

.DESCRIPTION
irm https://raw.githubusercontent.com/jonaskahn/sketchif/main/install.ps1 | iex

It changes only folders named "sketchif". Run it again to update. Without -Agent it
installs for every agent that it finds on this computer.

.PARAMETER Agent
Install for these agents only.
.PARAMETER Project
Install into this project, not for all projects.
.PARAMETER Target
The same, for the project in this folder.
.PARAMETER Edition
full: core and extras (this is the default), or core: only core.
.PARAMETER Branch
Take this branch from GitHub.
.PARAMETER Tag
Take this release from GitHub, like v0.1.0.
.PARAMETER ListAgents
Show the agents and their folders.
#>
param(
	[string[]]$Agent = @(),
	[switch]$Project,
	[string]$Target = '',
	[string]$Edition = 'full',
	[string]$Branch = '',
	[string]$Tag = '',
	[switch]$ListAgents
)

$ErrorActionPreference = 'Stop'
$Skill = 'sketchif'
$Site = "https://github.com/jonaskahn/$Skill"
$UserHome = if ($env:USERPROFILE) { $env:USERPROFILE } else { $HOME }

# Id, folder that shows the agent is here, skills for all projects, skills in a project.
function Get-Agents {
	$config = if ($env:XDG_CONFIG_HOME) { $env:XDG_CONFIG_HOME } else { Join-Path $UserHome '.config' }
	$claude = if ($env:CLAUDE_CONFIG_DIR) { $env:CLAUDE_CONFIG_DIR } else { Join-Path $UserHome '.claude' }
	$codex = if ($env:CODEX_HOME) { $env:CODEX_HOME } else { Join-Path $UserHome '.codex' }
	$rows = @(
		@('claude-code', $claude, "$claude/skills", '.claude/skills'),
		@('codex', $codex, "$UserHome/.agents/skills", '.agents/skills'),
		@('cursor', "$UserHome/.cursor", "$UserHome/.cursor/skills", '.agents/skills'),
		@('gemini-cli', "$UserHome/.gemini", "$UserHome/.gemini/skills", '.agents/skills'),
		@('github-copilot', "$UserHome/.copilot", "$UserHome/.copilot/skills", '.agents/skills'),
		@('opencode', "$config/opencode", "$config/opencode/skills", '.agents/skills'),
		@('windsurf', "$UserHome/.codeium/windsurf", "$UserHome/.codeium/windsurf/skills", '.windsurf/skills'),
		@('universal', '', "$config/agents/skills", '.agents/skills')
	)
	foreach ($row in $rows) {
		[pscustomobject]@{ Id = $row[0]; Sign = $row[1]; AllProjects = $row[2]; InProject = $row[3] }
	}
}

function Select-Agents($known) {
	if ($Agent.Count) {
		foreach ($id in $Agent) {
			$found = $known | Where-Object Id -EQ $id
			if (-not $found) { throw "Not installed: there is no agent $id. Try -ListAgents" }
			$found
		}
		return
	}
	$here = @($known | Where-Object { $_.Sign -and (Test-Path -LiteralPath $_.Sign) })
	if ($here.Count) { $here } else { $known | Where-Object Id -EQ 'universal' }
}

# This checkout when the script lies in one, and GitHub in every other case.
function Get-Source($work) {
	if ($Branch -and $Tag) { throw 'Not installed: choose -Branch or -Tag, not both' }
	foreach ($name in @($Branch, $Tag)) {
		if ($name -and ($name -notmatch '^[A-Za-z0-9._/][A-Za-z0-9._/-]*$' -or $name -match '\.\.')) {
			throw "Not installed: ""$name"" can't be the name of a branch or tag"
		}
	}
	if (-not ($Branch -or $Tag) -and $PSScriptRoot) {
		$near = Join-Path $PSScriptRoot "skills/$Skill"
		if (Test-Path -LiteralPath (Join-Path $near 'SKILL.md')) { return $near, (Join-Path $PSScriptRoot 'extras') }
	}
	$ref = if ($Tag) { "tags/$Tag" } elseif ($Branch) { "heads/$Branch" } else { 'heads/main' }
	$zip = Join-Path $work 'repo.zip'
	Invoke-WebRequest -UseBasicParsing -Uri "$Site/archive/refs/$ref.zip" -OutFile $zip
	Expand-Archive -LiteralPath $zip -DestinationPath (Join-Path $work 'repo')
	$top = Get-ChildItem -LiteralPath (Join-Path $work 'repo') -Directory | Select-Object -First 1
	$source = Join-Path $top.FullName "skills/$Skill"
	if (-not (Test-Path -LiteralPath (Join-Path $source 'SKILL.md'))) {
		throw "Not installed: there is no skill in $ref"
	}
	$source, (Join-Path $top.FullName 'extras')
}

# The old skill waits next to the new one until the copy is complete.
function Install-Skill($source, $extras, $place) {
	$dest = Join-Path $place $Skill
	$old = Join-Path $place ".$Skill-old"
	$new = Join-Path $place ".$Skill-new"
	if (Test-Path -LiteralPath $dest) {
		$start = Join-Path $dest 'SKILL.md'
		if (-not (Test-Path -LiteralPath $start) -or (Get-Content -LiteralPath $start) -notcontains "name: $Skill") {
			throw "Not installed: $dest isn't this skill, so it stays as it is"
		}
	}
	New-Item -ItemType Directory -Force -Path $place | Out-Null
	foreach ($left in @($old, $new)) {
		if (Test-Path -LiteralPath $left) { Remove-Item -LiteralPath $left -Recurse -Force }
	}
	Copy-Item -LiteralPath $source -Destination $new -Recurse
	if ($Edition -eq 'full') { Copy-Item -LiteralPath $extras -Destination (Join-Path $new 'extras') -Recurse }
	Get-ChildItem -LiteralPath $new -Recurse -Directory -Filter '__pycache__' | Remove-Item -Recurse -Force
	if (Test-Path -LiteralPath $dest) { Move-Item -LiteralPath $dest -Destination $old }
	try {
		Move-Item -LiteralPath $new -Destination $dest
	} catch {
		if (Test-Path -LiteralPath $old) { Move-Item -LiteralPath $old -Destination $dest }
		throw
	}
	if (Test-Path -LiteralPath $old) { Remove-Item -LiteralPath $old -Recurse -Force }
	Write-Output "Installed $dest ($Edition)"
}

$Agent = @($Agent | ForEach-Object { $_ -split ',' })
$known = @(Get-Agents)
if ($ListAgents) {
	$known | Select-Object Id, AllProjects, InProject | Format-Table -AutoSize
	return
}
if ($Edition -notin 'core', 'full') { throw "Not installed: there is no edition $Edition. Choose core or full" }
if ($Target -and -not (Test-Path -LiteralPath $Target)) { throw "Not installed: there is no folder $Target" }
$root = if ($Target) { (Resolve-Path -LiteralPath $Target).Path } else { (Get-Location).Path }
$inProject = $Project -or $Target
$places = Select-Agents $known |
	ForEach-Object { if ($inProject) { Join-Path $root $_.InProject } else { $_.AllProjects } } |
	Sort-Object -Unique

$work = Join-Path ([IO.Path]::GetTempPath()) "$Skill-$([guid]::NewGuid())"
New-Item -ItemType Directory -Path $work | Out-Null
try {
	$source, $extras = Get-Source $work
	if ($Edition -eq 'full' -and -not (Test-Path -LiteralPath (Join-Path $extras 'index.md'))) {
		$Edition = 'core'
		Write-Output 'This version has no extras yet, so you get core.'
	}
	foreach ($place in $places) { Install-Skill $source $extras $place }
} finally {
	Remove-Item -LiteralPath $work -Recurse -Force
}
Write-Output 'Ready. Ask your agent: draw how our system works. The skill needs Python 3.10 or newer.'
