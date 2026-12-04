<div align="center">

<img src="docs/icon.png" width="96" alt="">

# Agent Toolbox

**Everything that extends Claude and Codex on your Mac, in one window.**

Skills, plugins, commands, agents, hooks and MCP servers, from Claude Code, the Claude desktop app, claude.ai, Codex and your projects. See what you use, what you never use, and what is out of sync.

[Download](#download) · [What it shows](#what-it-shows) · [Privacy](#privacy) · [Build from source](#build-from-source)

</div>

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/screenshots/overview-dark.png">
  <img src="docs/screenshots/overview.png" alt="Overview: a table of items by type and source, and a To review list with never used, diverging copies, disabled and unknown state counts">
</picture>

## Why

Extensions pile up. A skill installed from claude.ai, the same one copied into `~/.claude`, a plugin enabled in one project and disabled in another, a command you wrote once and never ran. Each tool shows its own corner; none shows the whole picture.

Agent Toolbox scans every place they live and merges copies of the same item into one entry, so you can answer two questions at a glance:

- **What can I remove?** Never used, duplicated or disabled items are counted on the first screen.
- **What is actually running?** Each item shows where it is installed and whether it is enabled there.

## What it shows

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/screenshots/list-dark.png">
  <img src="docs/screenshots/list.png" alt="List of all items with a presence strip per source and usage counts, and a details pane for the selected skill showing two copies with different content">
</picture>

| | |
|---|---|
| **Presence per source** | One column per source: Claude Code, the desktop app, claude.ai, Codex, `~/.agents` and each project. A filled dot means enabled, a hollow dot disabled, a dashed dot unknown. |
| **Usage** | How many times each skill and command was run, and when last, read from your Claude Code history. |
| **Diverging copies** | When the same item exists in several places with different content, it is flagged and every copy is listed. |
| **Plugins** | Version, enabled state per surface, and everything the plugin ships. |
| **Actions** | Copy the slash command, open the file in your text editor, or show it in Finder. |

Search with <kbd>⌘</kbd><kbd>F</kbd> or <kbd>/</kbd>, scan again with <kbd>⌘</kbd><kbd>R</kbd>. The list works with the keyboard, and the app follows your light or dark mode and accent color.

## Download

1. Download `Agent-Toolbox.zip` from the [Releases](../../releases/latest) page, unzip it and move **Agent Toolbox** to your Applications folder.
2. Open it. The app is not signed with an Apple developer account, so macOS blocks it the first time.
3. Go to **System Settings → Privacy & Security**, scroll down and click **Open Anyway** next to Agent Toolbox. You only do this once.

Requires macOS 11 or later, on Apple Silicon or Intel. The scan runs with Python 3: if the Xcode command line tools are not installed, macOS offers to install them the first time.

## Privacy

Agent Toolbox only reads. It never writes, changes, deletes or sends anything, and it makes no network requests.

- For MCP servers it shows names only, never their configuration, which can contain secrets.
- Text from scanned files is always displayed as plain text, never run as HTML.
- **Open** uses `open -t`, which always opens the file in a text editor and never runs it.

It reads:

- `~/.claude`, `~/.claude.json`, `~/.agents` and `~/.codex/skills`
- the Claude desktop app's configuration and sessions
- the `.claude` folders and `.mcp.json` files of the projects Claude Code knows
- the Claude Code history, to count uses

## Build from source

You need macOS, Python 3 and the Xcode command line tools (`xcode-select --install`).

```sh
git clone https://github.com/Arnaud-M07/agent-toolbox.git
cd agent-toolbox
./build.sh
open "Agent Toolbox.app"
```

`build.sh` runs the scan's self-check, then builds `Agent Toolbox.app` for Apple Silicon and Intel. `./build.sh --zip` also writes `dist/Agent-Toolbox.zip` for a release.

Without the app, you can generate the page on its own and open it in a browser:

```sh
python3 scan.py > toolbox.html
```

### How it works

| File | Role |
|---|---|
| `scan.py` | Scans the folders and fills in the template. Plain Python, no dependencies. `--check` runs its self-tests. |
| `template.html` | The whole interface: one HTML file, no framework. |
| `app.swift` | The native window (WKWebView) and menus. No server, no files written. |
| `icon.swift` | Draws `AppIcon.icns`. |
| `docs/screenshots/demo.py` | Builds the README screenshots from a made-up inventory. |

## License

[MIT](LICENSE)
