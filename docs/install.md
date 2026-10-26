# Installation options

The skill is the folder `skills/sketchif/`. It works alone, wherever it is copied. It needs Python 3.10
or newer, and no packages.

## The installers

`install.sh` (macOS and Linux) and `install.ps1` (Windows) copy the skill to the folders where your
agents look. They install for every agent that they find. When they find none, they use the shared folder
`~/.config/agents/skills`.

| | `install.sh` | `install.ps1` |
| --- | --- | --- |
| Only some agents | `--agent cursor,codex` | `-Agent cursor,codex` |
| Only this project | `--project` | `-Project` |
| A project somewhere else | `--target PATH` | `-Target PATH` |
| A branch or a release | `--branch NAME`, `--tag v0.1.0` | `-Branch NAME`, `-Tag v0.1.0` |
| Show the agents | `--list-agents` | `-ListAgents` |

With options, on macOS and Linux:

```sh
curl -fsSL https://raw.githubusercontent.com/jonaskahn/sketchif/main/install.sh | sh -s -- --project
```

On Windows:

```powershell
& ([scriptblock]::Create((irm https://raw.githubusercontent.com/jonaskahn/sketchif/main/install.ps1))) -Project
```

Run the installer again to update. It replaces the whole `sketchif` folder, so no old file stays. It
touches no other folder, and it stops when a folder with this name isn't this skill.

## The Skills CLI

It knows many more agents than the installers:

```sh
npx skills add jonaskahn/sketchif -g
```

Leave out `-g` for this project only.

## A Claude Code plugin

```text
/plugin marketplace add jonaskahn/sketchif
/plugin install sketchif@sketchif
```

## An upload

Some apps take a skill as a ZIP. Download `sketchif.zip` from the
[latest release](https://github.com/jonaskahn/sketchif/releases/latest), or make it with `make package`. Don't
unpack it. The app must be able to run Python. Where it can't, the skill writes Mermaid and says that nothing was checked.

## Remove it

Delete the `sketchif` folder in your agent's skills folder. The pages that you made still work.
