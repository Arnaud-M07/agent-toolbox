// Native window around scan.py: no server, no file written.
import Cocoa
import WebKit

final class App: NSObject, NSApplicationDelegate, WKScriptMessageHandler {
    // without tabFocusesLinks, Tab skips the page's buttons (Safari's default behavior)
    let web: WKWebView = {
        let c = WKWebViewConfiguration()
        c.preferences.tabFocusesLinks = true
        return WKWebView(frame: .zero, configuration: c)
    }()
    var window: NSWindow!

    func applicationDidFinishLaunching(_ n: Notification) {
        window = NSWindow(contentRect: NSRect(x: 0, y: 0, width: 1100, height: 780),
                          styleMask: [.titled, .closable, .miniaturizable, .resizable], backing: .buffered, defer: false)
        window.title = "Agent Toolbox"
        window.contentView = web
        window.center()
        window.setFrameAutosaveName("main")
        window.minSize = NSSize(width: 720, height: 480)
        window.makeKeyAndOrderFront(nil)
        NSApp.activate(ignoringOtherApps: true)
        web.configuration.userContentController.add(self, name: "act")
        web.loadHTMLString(page("Scanning…", ""), baseURL: nil)
        refresh()
    }

    // item actions; "open -t" always opens in a text editor and never runs the file
    func userContentController(_ c: WKUserContentController, didReceive message: WKScriptMessage) {
        guard let body = message.body as? [String: String], let what = body["do"], let value = body["value"] else { return }
        let path = (value as NSString).expandingTildeInPath
        switch what {
        case "copy":
            NSPasteboard.general.clearContents()
            NSPasteboard.general.setString(value, forType: .string)
        case "reveal":
            NSWorkspace.shared.activateFileViewerSelecting([URL(fileURLWithPath: path)])
        case "open":
            _ = try? Process.run(URL(fileURLWithPath: "/usr/bin/open"), arguments: ["-t", path])
        default:
            break
        }
    }

    // search, view, selection and scroll position survive a refresh
    @objc func refresh() {
        web.evaluateJavaScript("window.snapshot ? (busy(), snapshot()) : null") { result, _ in
            let state = result as? String ?? "null"
            DispatchQueue.global(qos: .userInitiated).async { self.scan(state) }
        }
    }

    @objc func focusSearch() {
        web.evaluateJavaScript("window.focusSearch && focusSearch()")
    }

    func scan(_ state: String) {
        let p = Process(), out = Pipe(), err = Pipe()
        p.executableURL = URL(fileURLWithPath: "/usr/bin/python3")
        p.arguments = [Bundle.main.path(forResource: "scan", ofType: "py")!]
        p.environment = ProcessInfo.processInfo.environment.merging(["PYTHONDONTWRITEBYTECODE": "1"]) { $1 }
        p.standardOutput = out
        p.standardError = err
        do { try p.run() } catch { return fail(error.localizedDescription) }
        let html = out.fileHandleForReading.readDataToEndOfFile()
        let log = err.fileHandleForReading.readDataToEndOfFile()
        p.waitUntilExit()
        if p.terminationStatus != 0 { return fail(String(decoding: log, as: UTF8.self)) }
        // the state marker comes before the data in the template: only its first occurrence is replaced
        var doc = String(decoding: html, as: UTF8.self)
        if let r = doc.range(of: "/*STATE*/null") { doc.replaceSubrange(r, with: state) }
        DispatchQueue.main.async { self.web.loadHTMLString(doc, baseURL: nil) }
    }

    func fail(_ message: String) {
        let log = String(message.suffix(4000)).replacingOccurrences(of: "&", with: "&amp;").replacingOccurrences(of: "<", with: "&lt;")
        let body = "<p>Agent Toolbox could not read your folders. Press ⌘R to try again.</p>"
            + "<details><summary>Technical details</summary><pre style='white-space:pre-wrap;font-size:11px'>\(log)</pre></details>"
        DispatchQueue.main.async { self.web.loadHTMLString(self.page("The scan failed", body), baseURL: nil) }
    }

    func page(_ title: String, _ body: String) -> String {
        "<!doctype html><html lang=en><meta charset=utf-8><meta name=color-scheme content='light dark'>"
            + "<body style='font:13px/1.5 -apple-system,system-ui;margin:0 auto;padding:64px 24px;max-width:560px'>"
            + "<h1 style='font-size:17px;font-weight:600'>\(title)</h1>\(body)"
    }

    func applicationShouldTerminateAfterLastWindowClosed(_ app: NSApplication) -> Bool { true }
}

let app = NSApplication.shared
let delegate = App()
app.delegate = delegate
app.setActivationPolicy(.regular)

// without a menu, ⌘Q, ⌘C and ⌘V do not work
let bar = NSMenu()
func menu(_ title: String, _ entries: [(String, Selector, String)]) {
    let item = NSMenuItem(), sub = NSMenu(title: title)
    for (name, action, key) in entries { sub.addItem(withTitle: name, action: action, keyEquivalent: key) }
    item.submenu = sub
    bar.addItem(item)
}
menu("Agent Toolbox", [("Refresh", #selector(App.refresh), "r"),
                    ("Close", #selector(NSWindow.performClose(_:)), "w"),
                    ("Quit Agent Toolbox", #selector(NSApplication.terminate(_:)), "q")])
menu("Edit", [("Cut", #selector(NSText.cut(_:)), "x"), ("Copy", #selector(NSText.copy(_:)), "c"),
                 ("Paste", #selector(NSText.paste(_:)), "v"), ("Select All", #selector(NSText.selectAll(_:)), "a"),
                 ("Find", #selector(App.focusSearch), "f")])
app.mainMenu = bar
app.run()
