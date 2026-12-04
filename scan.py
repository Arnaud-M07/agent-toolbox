#!/usr/bin/env python3
"""Inventory of Claude (and Codex) skills and plugins: writes the HTML page to standard output.
Usage: python3 scan.py [project_folder ...] | --check
"""
import hashlib, json, re, sys, time
from pathlib import Path

HOME = Path.home()
CLAUDE = HOME / ".claude"
APP = HOME / "Library/Application Support/Claude/local-agent-mode-sessions"
HERE = Path(__file__).resolve().parent


def frontmatter(text):
    """Simple keys of the --- block; handles multi-line values (>, |, indented)."""
    m = re.match(r"﻿?---\s*\n(.*?)\n---", text, re.S)
    out, key = {}, None
    for line in (m.group(1).splitlines() if m else []):
        kv = re.match(r"([\w-]+):\s*(.*)$", line)
        if kv:
            key, val = kv.group(1), kv.group(2).strip()
            out[key] = "" if re.fullmatch(r"[>|][+-]?", val) else val
        elif key and line[:1] in (" ", "\t"):
            out[key] = (out[key] + " " + line.strip()).strip()
    return {k: v[1:-1] if len(v) > 1 and v[0] == v[-1] and v[0] in "\"'" else v for k, v in out.items()}


def load_json(path):
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


items = {}  # (type, name, plugin) -> item; copies of the same item are merged


def short(path):
    return str(path).replace(str(HOME), "~", 1)


def add(kind, name, desc, source, path, plugin=""):
    it = items.setdefault((kind, name, plugin), dict(type=kind, name=name, desc=desc, plugin=plugin, sources=[], copies=[]))
    it["desc"] = it["desc"] or desc
    if source not in it["sources"]:
        it["sources"].append(source)
    real = Path(path).resolve()
    if all(c["path"] != short(real) for c in it["copies"]):
        # hash only files that belong to the item alone: a hooks.json or a folder is shared
        own = kind in ("skill", "commande", "agent") and real.is_file()
        digest = hashlib.sha1(real.read_bytes()).hexdigest() if own else ""
        it["copies"].append(dict(path=short(real), source=source, desc=desc, file=real.is_file(), hash=digest))
        it["differs"] = len({c["hash"] for c in it["copies"] if c["hash"]}) > 1
    return it


def add_state(it, where, on, version=""):
    """on: True, False, or None when no file says."""
    state = dict(where=where, on=on, version=version)
    if state not in it.setdefault("states", []):
        it["states"].append(state)


def add_mcp(config, source, path):
    # names only: the MCP configuration can contain secrets
    servers = config.get("mcpServers")
    for server in servers if isinstance(servers, dict) else {}:
        add("mcp", server, "MCP server configured outside a plugin", source, path)


def md(kind, path, default, source, plugin=""):
    try:
        fm = frontmatter(path.read_text(encoding="utf-8", errors="replace"))
    except OSError:
        return
    add(kind, fm.get("name") or default, fm.get("description", ""), source, path, plugin)


def scan_dir(root, source, plugin=""):
    """root contains skills/, commands/, agents/ (a .claude folder or a plugin)."""
    # shortcut: two skill levels (e.g. synced/<id>/<name>), switch to rglob if a deeper tree appears
    for pattern in ("skills/*/SKILL.md", "skills/synced/*/*/SKILL.md"):
        for p in sorted(root.glob(pattern)):
            if ".trash" not in p.parts:
                md("skill", p, p.parent.name, "Synced from claude.ai" if "synced" in p.relative_to(root).parts else source, plugin)
    for folder, kind in (("commands", "commande"), ("agents", "agent")):
        for p in sorted((root / folder).rglob("*.md")):
            md(kind, p, p.stem, source, plugin)
        for p in sorted((root / folder).rglob("*.toml")):
            d = re.search(r'^description\s*=\s*"(.*)"\s*$', p.read_text(encoding="utf-8", errors="replace"), re.M)
            add(kind, p.stem, d.group(1) if d else "", source, p, plugin)


def scan_plugin(root, source, on=None, version="", name=""):
    manifest = load_json(root / ".claude-plugin/plugin.json")
    name = name or manifest.get("name") or root.name
    it = add("plugin", name, manifest.get("description", ""), source, root)
    add_state(it, source, on, version or manifest.get("version", ""))
    scan_dir(root, source, name)
    declared = manifest.get("hooks", [])
    for ref in ["hooks/hooks.json"] + (declared if isinstance(declared, list) else [declared]):
        hooks = (load_json(root / ref) if isinstance(ref, str) else ref).get("hooks", {})
        for event in hooks:
            path = root / ref if isinstance(ref, str) else root
            add("hook", event, "Hook triggered on the " + event + " event", source, path, name)
    # names only: the MCP configuration can contain secrets
    mcp = load_json(root / ".mcp.json")
    inline = manifest.get("mcpServers")
    for server in {**mcp.get("mcpServers", mcp), **(inline if isinstance(inline, dict) else {})}:
        add("mcp", server, "MCP server", source, root, name)


def scan(extra_projects):
    scan_dir(CLAUDE, "Machine (~/.claude)")
    scan_dir(HOME / ".agents", "Shared (~/.agents)")
    for p in sorted((HOME / ".codex/skills").rglob("SKILL.md")):
        md("skill", p, p.parent.name, "Codex (~/.codex)")

    claude_json = load_json(HOME / ".claude.json")
    known = claude_json.get("projects", {})
    add_mcp(claude_json, "Machine (~/.claude.json)", HOME / ".claude.json")
    desktop = HOME / "Library/Application Support/Claude/claude_desktop_config.json"
    add_mcp(load_json(desktop), "Claude app (desktop)", desktop)

    projects = [Path(p) for p in known] + [Path(p).resolve() for p in extra_projects]
    user = load_json(CLAUDE / "settings.json").get("enabledPlugins", {})
    overrides = {}  # project -> its own enabledPlugins settings
    for proj in dict.fromkeys(projects):
        add_mcp(known.get(str(proj), {}), "Project " + proj.name + " (private)", HOME / ".claude.json")
        if proj == HOME or not proj.is_dir():
            continue
        scan_dir(proj / ".claude", "Project " + proj.name)
        add_mcp(load_json(proj / ".mcp.json"), "Project " + proj.name, proj / ".mcp.json")
        own = {}
        for f in ("settings.json", "settings.local.json"):
            own.update(load_json(proj / ".claude" / f).get("enabledPlugins", {}))
        if own:
            overrides[proj] = own

    for pid, installs in load_json(CLAUDE / "plugins/installed_plugins.json").get("plugins", {}).items():
        name = pid.split("@")[0]
        for i in installs:
            proj = Path(i["projectPath"]) if i.get("projectPath") else None
            where = "Project " + proj.name if proj else "Claude Code"
            on = {**user, **overrides.get(proj, {})}.get(pid)
            scan_plugin(Path(i["installPath"]), where, on, i.get("version", ""), name)
        for proj, own in overrides.items():
            if pid in own and own[pid] != user.get(pid) and ("plugin", name, "") in items:
                add_state(items[("plugin", name, "")], "Project " + proj.name, own[pid])

    for p in sorted((CLAUDE / "plugins/synced").glob("*/*/.claude-plugin")):
        name = load_json(p / "plugin.json").get("name") or p.parent.name
        scan_plugin(p.parent, "Synced from claude.ai", user.get(name + "@synced"), name=name)
    for p in sorted(APP.glob("*/*/rpm/plugin_*")):
        scan_plugin(p, "Claude app (desktop)")
    for root in sorted(APP.glob("skills-plugin/*/*")):
        switches = {x.get("name"): x.get("enabled") for x in load_json(root / "manifest.json").get("skills", [])}
        for p in sorted(root.glob("skills/*/SKILL.md")):
            md("skill", p, p.parent.name, "Claude app (desktop)")
            key = ("skill", frontmatter(p.read_text(encoding="utf-8", errors="replace")).get("name") or p.parent.name, "")
            if switches.get(p.parent.name) is not None:
                add_state(items[key], "Claude app (desktop)", switches[p.parent.name])
    return sorted(items.values(), key=lambda i: (i["type"], i["name"].lower()))


def invocations(line, seen):
    """Names of skills or commands run in a history line, with the date."""
    if '"Skill"' not in line and "<command-name>" not in line:
        return []
    try:
        d = json.loads(line)
        content = d["message"]["content"]
        found = []
        if d.get("type") == "assistant":
            found = [(b.get("id"), b["input"]["skill"]) for b in content
                     if b.get("type") == "tool_use" and b.get("name") == "Skill"]
        elif d.get("type") == "user" and isinstance(content, str) and content.lstrip().startswith(("<command-name>", "<command-message>")):
            m = re.search(r"<command-name>/?([^<]+)</command-name>", content)
            found = [(d.get("uuid"), m.group(1))] if m else []
        out = []
        for uid, name in found:
            if uid not in seen:  # a resumed or forked session copies its history
                seen.add(uid)
                out.append((name, d.get("timestamp", "")[:10]))
        return out
    except (ValueError, KeyError, TypeError, AttributeError):
        return []


def matching(invocation, data):
    prefix, _, name = invocation.rpartition(":")
    found = [i for i in data if i["type"] in ("skill", "commande") and i["name"] == name]
    if prefix and prefix != "anthropic-skills":
        return [i for i in found if i["plugin"] == prefix]
    solo = [i for i in found if not i["plugin"]]
    return solo or (found if len({i["plugin"] for i in found}) == 1 else [])


def count_usage(data, history):
    """Adds uses and last to skills and commands; returns the date of the oldest history."""
    for i in data:
        if i["type"] in ("skill", "commande"):
            i.update(uses=0, last="")
    seen, since = set(), ""
    # shortcut: rereads the whole history on every scan, add a per-file cache if the scan takes more than a few seconds
    for path in history.rglob("*.jsonl"):
        dated = False
        with path.open(encoding="utf-8", errors="replace") as f:
            for line in f:
                if not dated:
                    m = re.search(r'"timestamp":"(\d{4}-\d\d-\d\d)', line)
                    if m:
                        dated, since = True, min(since or m.group(1), m.group(1))
                for invocation, day in invocations(line, seen):
                    for i in matching(invocation, data):
                        i["uses"] += 1
                        i["last"] = max(i["last"], day)
    return since


def render(data, since=""):
    # "<" escaped: a description must not be able to close the <script> tag
    blob = json.dumps({"date": time.strftime("%Y-%m-%d %H:%M"), "since": since, "items": data}, ensure_ascii=False).replace("<", "\\u003c")
    return (HERE / "template.html").read_text(encoding="utf-8").replace("/*DATA*/null", blob)


def check():
    fm = frontmatter('---\nname: "a"\ndescription: >\n  line 1\n  line 2\n---\nbody')
    assert fm == {"name": "a", "description": "line 1 line 2"}, fm
    assert frontmatter("no block") == {}
    assert "</script><b>" not in render([{"desc": "</script><b>"}])
    tool = json.dumps({"type": "assistant", "timestamp": "2026-01-02T00:00:00Z", "message": {"content": [
        {"type": "tool_use", "name": "Skill", "id": "t1", "input": {"skill": "p:s"}}]}})
    typed = json.dumps({"type": "user", "uuid": "u1", "message": {"content": "<command-name>/s</command-name>"}})
    quoted = json.dumps({"type": "user", "uuid": "u2", "message": {"content": "here is <command-name>/s</command-name>"}})
    seen = set()
    assert invocations(tool, seen) == [("p:s", "2026-01-02")]
    assert invocations(tool, seen) == [], "duplicate"
    assert invocations(typed, seen) == [("s", "")]
    assert invocations(quoted, seen) == [] and invocations('"Skill" broken', seen) == []
    data = [dict(type="skill", name="s", plugin="p"), dict(type="skill", name="s", plugin="")]
    assert matching("p:s", data) == [data[0]] and matching("s", data) == [data[1]]
    assert matching("anthropic-skills:s", data) == [data[1]] and matching("x:s", data) == []
    print("OK")


if __name__ == "__main__":
    if "--check" in sys.argv:
        check()
    else:
        # explicit UTF-8 bytes: launched by an app, Python has no locale
        data = scan(sys.argv[1:])
        since = count_usage(data, CLAUDE / "projects")
        sys.stdout.buffer.write(render(data, since).encode("utf-8"))
