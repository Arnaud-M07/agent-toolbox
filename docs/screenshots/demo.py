"""Demo pages for the README screenshots, with a made-up inventory (no real data).
Usage: python3 docs/screenshots/demo.py <out_dir>, then screenshot each page at 1100x640, 2x:
  "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome" --headless=new --hide-scrollbars \
    --force-device-scale-factor=2 --window-size=1100,640 --screenshot=overview.png file://<out_dir>/overview.html
"""
import json, sys, hashlib
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import scan

S = {"code": "Claude Code", "mach": "Machine (~/.claude)", "app": "Claude app (desktop)", "web": "Synced from claude.ai",
     "codex": "Codex (~/.codex)", "shared": "Shared (~/.agents)", "proj": "Project webshop"}
H = lambda s: hashlib.sha1(s.encode()).hexdigest()
items = []
def it(type, name, desc, srcs, plugin="", uses=None, last="", states=(), differs=False):
    copies = []
    for n, s in enumerate(srcs):
        base = {"mach": "~/.claude", "code": "~/.claude/plugins/cache/" + (plugin or name), "app": "~/Library/Application Support/Claude/skills/" + name,
                "web": "~/.claude/skills/synced/" + name, "codex": "~/.codex/skills/" + name, "shared": "~/.agents/skills/" + name,
                "proj": "~/Projects/webshop/.claude"}[s]
        path = base + ("/skills/" + name + "/SKILL.md" if s in ("mach", "proj") and type == "skill" else "/SKILL.md" if type == "skill" else "/" + type + "s/" + name + ".md" if type in ("commande", "agent") else "")
        copies.append(dict(path=path, source=S[s], desc=desc if not (differs and n) else desc + " (older copy)", file=type in ("skill", "commande", "agent"), hash=H(name + (str(n) if differs else ""))))
    d = dict(type=type, name=name, desc=desc, plugin=plugin, sources=[S[s] for s in srcs], copies=copies, differs=differs,
             states=[dict(where=S[w], on=on, version=v) for w, on, v in states])
    if type in ("skill", "commande"):
        d.update(uses=uses or 0, last=last)
    items.append(d)

it("skill", "pdf-tools", "Read, merge, split and fill PDF files.", ["mach", "app"], uses=42, last="2026-12-06")
it("skill", "release-notes", "Write release notes from the commits since the last tag.", ["mach"], uses=17, last="2026-12-03")
it("skill", "sql-explain", "Explain a slow query and suggest indexes.", ["mach", "codex"], uses=9, last="2026-11-28", differs=True)
it("skill", "brand-voice", "Rewrite copy in the house style guide.", ["web"], states=[("web", None, "")])
it("skill", "meeting-notes", "Turn a transcript into decisions and action items.", ["web", "app"], uses=3, last="2026-11-19")
it("skill", "changelog", "Keep CHANGELOG.md in step with merged pull requests.", ["shared", "mach"], uses=0)
it("skill", "api-docs", "Generate reference docs from an OpenAPI file.", ["proj"], uses=5, last="2026-12-01")
it("skill", "translate-ui", "Translate interface strings and keep placeholders intact.", ["codex"])
it("skill", "spreadsheet", "Build and clean up spreadsheets.", ["app"], states=[("app", False, "")])
it("skill", "test-writer", "Write focused unit tests for a change.", ["code"], plugin="dev-kit", uses=24, last="2026-12-05")
it("skill", "code-tour", "Walk through a codebase and explain its structure.", ["code"], plugin="dev-kit", uses=0)
it("commande", "deploy", "Build, tag and deploy the current branch.", ["mach"], uses=31, last="2026-12-06")
it("commande", "standup", "Summarize yesterday's commits for the daily standup.", ["mach"], uses=0)
it("commande", "review", "Review the current diff.", ["code"], plugin="dev-kit", uses=12, last="2026-12-04")
it("agent", "researcher", "Searches the web and the codebase, returns sources.", ["mach"])
it("agent", "reviewer", "Second opinion on a pull request.", ["code"], plugin="dev-kit")
it("hook", "PreToolUse", "Hook triggered on the PreToolUse event", ["code"], plugin="dev-kit")
it("hook", "Stop", "Hook triggered on the Stop event", ["mach"])
it("plugin", "dev-kit", "Tests, reviews and hooks for everyday coding.", ["code"], states=[("code", True, "2.3.0")])
it("plugin", "design-tools", "Mockups and design critiques.", ["code"], states=[("code", False, "1.1.4")])
it("plugin", "office-docs", "Word, Excel and PowerPoint files.", ["app"], states=[("app", None, "")])
it("mcp", "github", "MCP server configured outside a plugin", ["mach"])
it("mcp", "postgres", "MCP server configured outside a plugin", ["proj"])
items.sort(key=lambda i: (i["type"], i["name"].lower()))

html = scan.render(items, "2026-10-01")
i = html.index('"date": "') + 9
html = html[:i] + "2026-12-07 09:30" + html[i + 16:]  # fixed scan date, same length as %Y-%m-%d %H:%M
out = sys.argv[1]
# dark shots force the dark palette; the state picks the view and selection, as after a refresh in the app
def write(name, state, dark):
    h = html.replace("/*STATE*/null", json.dumps(state), 1)
    h = h.replace("@media(prefers-color-scheme:dark){", "@media all{" if dark else "@media not all{", 1)
    open(out + "/" + name + ".html", "w").write(h)
k = lambda t, n, p="": t + "\n" + n + "\n" + p
for dark in (False, True):
    sfx = "-dark" if dark else ""
    write("overview" + sfx, {"view": {"k": "overview"}}, dark)
    write("list" + sfx, {"view": {"k": "all"}, "sel": [k("skill", "sql-explain")], "focusKey": k("skill", "sql-explain"), "focus": "list"}, dark)
