// PaperHarness dashboard: four views over one event stream.
//
// The run's events are the pack's `.paperharness/events.jsonl`, replayed and
// followed over SSE. Every event carries its own `seq`, which doubles as the
// SSE id, so a reload continues where it stopped instead of replaying from
// zero. Nothing here judges a figure: the gate's verdict is shown as recorded.

const $ = (id) => document.getElementById(id);
const el = (tag, className, text) => {
    const node = document.createElement(tag);
    if (className) node.className = className;
    if (text !== undefined) node.textContent = text;
    return node;
};

class Dashboard {
    constructor() {
        this.taskId = null;
        this.pack = null;             // the pack name being watched or shown
        this.stream = null;           // the EventSource of the current task
        this.view = "new-task";
        this.lastSeq = 0;
        this.revisions = [];
        this.gate = null;
        this.status = "idle";

        this.bindTabs();
        this.bindNewTask();
        this.bindLive();
        if (document.readyState === "loading") {
            document.addEventListener("DOMContentLoaded", () => this.restore());
        } else {
            this.restore();
        }
    }

    // ------------------------------------------------------------------
    // Views
    // ------------------------------------------------------------------

    bindTabs() {
        document.querySelectorAll(".tab").forEach((tab) => {
            tab.addEventListener("click", () => this.show(tab.dataset.view));
        });
    }

    show(name) {
        document.querySelectorAll(".view").forEach((v) => v.classList.remove("active"));
        document.querySelectorAll(".tab").forEach((t) => t.classList.remove("active"));
        const view = $(name);
        if (view) view.classList.add("active");
        const tab = document.querySelector(`.tab[data-view="${name}"]`);
        if (tab) tab.classList.add("active");
        this.view = name;
        if (name === "history") this.loadHistory();
        if (name === "library") window.libraryReview?.load();
    }

    // ------------------------------------------------------------------
    // New task
    // ------------------------------------------------------------------

    bindNewTask() {
        $("new-task-form").addEventListener("submit", (event) => {
            event.preventDefault();
            this.startTask();
        });
        this.loadStyles();
    }

    // The built-in styles fill the select; without the endpoint it keeps "None".
    async loadStyles() {
        try {
            const response = await fetch("/api/styles");
            for (const style of (await response.json()).styles || []) {
                const option = el("option", "", style.title);
                option.value = style.name;
                $("style-preset").append(option);
            }
        } catch (error) {
            // The form works without built-in styles.
        }
    }

    async favorite(candidate) {
        try {
            const response = await fetch(`/api/packs/${encodeURIComponent(this.pack)}/favorite`, {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({ candidate }),
            });
            const data = await response.json();
            if (!response.ok) throw new Error(data.error || "could not keep it");
            this.alert(`Kept ${candidate} in your favorites.`);
        } catch (error) {
            this.alert(error.message);
        }
    }

    async startTask() {
        const file = $("input-file").files[0];
        const arxiv = $("arxiv").value.trim();
        // Exactly one of the two; the server says so too, but the page can say it first.
        if (!file && !arxiv) return this.alert("Give an arXiv ID or choose a paper file.");
        if (file && arxiv) return this.alert("Give an arXiv ID or a file, not both.");
        const form = new FormData();
        if (file) form.append("input_file", file);
        if (arxiv) form.append("arxiv", arxiv);
        const sketch = $("sketch").files[0];
        if (sketch) form.append("sketch", sketch);
        for (const reference of $("references").files) form.append("references", reference);
        if ($("style-preset").value) form.append("style_preset", $("style-preset").value);
        form.append("stop_after_spec", $("stop-after-spec").checked);
        form.append("width_cm", $("width-cm").value || "17.5");
        if ($("aspect").value) form.append("aspect", $("aspect").value);
        if ($("style").value.trim()) form.append("style", $("style").value.trim());
        if ($("caption").value.trim()) form.append("caption", $("caption").value.trim());
        if ($("copy-to").value.trim()) form.append("copy_to", $("copy-to").value.trim());

        const button = $("start-btn");
        button.disabled = true;
        try {
            const response = await fetch("/api/tasks", { method: "POST", body: form });
            const data = await response.json();
            if (!response.ok) throw new Error(data.error || "the run did not start");
            this.resetLive();
            this.taskId = data.task.id;
            this.watchPhase();
            sessionStorage.setItem("paperharness.task", this.taskId);
            this.status = data.task.status;
            $("task-status").textContent = "starting";
            $("stop-btn").disabled = false;
            this.show("live-run");
            this.follow(this.taskId);
        } catch (error) {
            this.alert(error.message);
        } finally {
            button.disabled = false;
        }
    }

    // ------------------------------------------------------------------
    // Live run
    // ------------------------------------------------------------------

    bindLive() {
        $("stop-btn").addEventListener("click", () => this.stopTask());
        $("show-overlay").addEventListener("change", () => this.showLatestRender());
        $("show-thinking").addEventListener("change", () => {
            document.querySelectorAll(".log .thinking").forEach((node) => {
                node.classList.toggle("hidden", !$("show-thinking").checked);
            });
        });
        $("refresh-packs").addEventListener("click", () => this.loadHistory());
        $("blueprint-send").addEventListener("click", () => {
            const text = $("blueprint-feedback").value.trim();
            if (text) this.answer({ text });
        });
    }

    // The blueprint: the candidates the image models drew, and the choice.
    // Option labels start with the candidate's name ("c2: ..."), which links
    // each option to its image in the pack.
    async onQuestion(question) {
        this.question = question;
        $("blueprint-panel").classList.remove("hidden");
        $("blueprint-question").textContent = question.question;
        $("blueprint-feedback-row").classList.remove("hidden");
        const box = $("blueprint-candidates");
        box.replaceChildren();
        let candidates = [];
        try {
            const response = await fetch(`/api/packs/${encodeURIComponent(this.pack)}`);
            candidates = ((await response.json()).blueprint || {}).candidates || [];
        } catch (error) {
            candidates = [];
        }
        question.options.forEach((label, index) => {
            const name = label.split(":")[0];
            const candidate = candidates.find((item) => item.name === name);
            const card = el("div", "candidate");
            if (candidate && candidate.image) {
                const img = el("img", "figure");
                img.src = this.packFile(candidate.image);
                img.alt = name;
                card.append(img);
            }
            card.append(el("p", "meta", label + (index === question.recommended ? " (recommended)" : "")));
            // An option without a candidate image is an action, such as drawing again.
            const pick = el("button", "btn-primary", candidate ? `Use ${name}` : "Draw again");
            pick.addEventListener("click", () => this.answer({ option: index }));
            card.append(pick);
            if (candidate && candidate.image) {
                const keep = el("button", "btn-secondary", "Favorite");
                keep.addEventListener("click", () => this.favorite(name));
                card.append(keep);
            }
            box.append(card);
        });
    }

    async answer(reply) {
        if (!this.question) return;
        try {
            const response = await fetch(`/api/tasks/${this.taskId}/answer`, {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({ id: this.question.id, ...reply }),
            });
            const data = await response.json();
            if (!response.ok) throw new Error(data.error || "the answer was refused");
            $("blueprint-feedback").value = "";
            $("blueprint-question").textContent = reply.text ? "Editing; the new candidate follows." : "Chosen.";
            $("blueprint-feedback-row").classList.add("hidden");
            this.question = null;
        } catch (error) {
            this.alert(error.message);
        }
    }

    resetLive() {
        this.revisions = [];
        this.gate = null;
        this.lastSeq = 0;
        $("agent-log").replaceChildren(el("p", "empty", "Waiting for the agent."));
        $("render-preview").replaceChildren(el("p", "empty", "Waiting for the first render."));
        $("checks-list").replaceChildren(el("p", "empty", "No revision measured yet."));
        $("revision-timeline").replaceChildren(el("li", "empty", "No revisions yet."));
        $("render-meta").textContent = "";
        $("blueprint-panel").classList.add("hidden");
        $("blueprint-candidates").replaceChildren();
        this.question = null;
    }

    follow(taskId) {
        if (this.stream) this.stream.close();
        this.stream = new EventSource(`/api/tasks/${taskId}/events`);
        const types = [
            "stage", "log", "message", "tool", "revision", "gate",
            "session", "result", "status", "stopped", "failed", "heartbeat",
            "question", "answer", "blueprint",
        ];
        types.forEach((type) => {
            this.stream.addEventListener(type, (event) => this.onEvent(JSON.parse(event.data)));
        });
        this.stream.onerror = () => {
            // EventSource reconnects and sends Last-Event-ID itself; nothing to do.
        };
    }

    // Before the pack exists (an arXiv download, a first read of the paper) there
    // is no event log to follow; the task itself says what it is doing.
    async watchPhase() {
        const taskId = this.taskId;
        while (this.taskId === taskId && this.lastSeq === 0) {
            try {
                const response = await fetch(`/api/tasks/${taskId}`);
                const { task } = await response.json();
                if (task.phase) $("task-status").textContent = task.phase;
                if (["failed", "stopped"].includes(task.status)) {
                    this.setStatus(task.status);
                    if (task.error) this.appendLog(`— the run failed: ${task.error}`, "error");
                    return;
                }
            } catch (error) {
                return;  // the page is closing or the server is gone
            }
            await new Promise((resolve) => setTimeout(resolve, 1500));
        }
    }

    onEvent(event) {
        if (event.seq <= this.lastSeq) return;  // replay overlap after a reconnect
        this.lastSeq = event.seq;
        const data = event.data || {};
        switch (event.type) {
            case "stage":
                if (!data.done) this.status = data.stage;
                if (data.pack) this.pack = data.pack;
                break;
            case "message":
                this.onMessage(data);
                break;
            case "question":
                this.onQuestion(data);
                break;
            case "answer":
                this.appendLog(`— blueprint question answered: ${data.answer}`, "meta");
                break;
            case "blueprint":
                this.appendLog(`— blueprint: ${data.chosen}`, "meta");
                $("blueprint-question").textContent = `Blueprint: ${data.chosen}`;
                $("blueprint-feedback-row").classList.add("hidden");
                break;
            case "tool":
                this.onTool(data);
                break;
            case "revision":
                this.onRevision(event.revision, data);
                break;
            case "gate":
                this.onGate(event.revision, data);
                break;
            case "session":
                this.appendLog(`— ${data.phase} session ended: ${data.agent || "no finish"}` +
                    (data.gate_passed === null ? "" : `, gate ${data.gate_passed ? "passed" : "failed"}`) +
                    (data.cost_usd ? ` · $${data.cost_usd.toFixed(2)}` : ""), "session");
                break;
            case "result":
                this.appendLog(`— delivered: ${data.status}`);
                if (this.pack) this.loadPack(this.pack, false);
                break;
            case "status":
                this.setStatus(data.status);
                break;
            case "stopped":
                this.setStatus("stopped");
                this.appendLog("— the run was stopped; the pack keeps what it reached.");
                break;
            case "failed":
                this.setStatus("failed");
                this.appendLog(`— the run failed: ${data.error}`, "error");
                break;
            default:
                break;
        }
        this.setStatus(this.status);
    }

    onMessage(data) {
        if (data.kind === "text") {
            this.appendLog(data.text, "text");
        } else if (data.kind === "thinking") {
            const node = this.appendLog(data.text, "thinking hidden");
            node.classList.toggle("hidden", !$("show-thinking").checked);
        } else if (data.kind === "tool_use") {
            this.appendLog(`→ ${data.tool}${data.arguments ? ` ${data.arguments}` : ""}`, "tool-use");
        } else if (data.kind === "result") {
            const detail = [data.turns ? `${data.turns} turns` : null,
                data.cost_usd !== null && data.cost_usd !== undefined ? `$${Number(data.cost_usd).toFixed(2)}` : null]
                .filter(Boolean).join(" · ");
            if (detail) this.appendLog(`· response done (${detail})`, "meta");
        } else if (data.kind === "init" && data.model) {
            this.appendLog(`— agent: ${data.model}`, "meta");
        }
    }

    onTool(data) {
        const outcome = data.error ? ` ✗ ${data.error}` : (data.revision ? ` → r${data.revision}` : "");
        this.appendLog(`  ${data.tool}${outcome}${data.elapsed_s ? ` (${data.elapsed_s}s)` : ""}`, "tool");
    }

    onRevision(index, data) {
        if (index === undefined) return;
        this.revisions = this.revisions.filter((item) => item.index !== index);
        this.revisions.push({ index, ...data });
        this.revisions.sort((a, b) => a.index - b.index);
        this.renderTimeline();
        if (data.has_render) this.showRender(index);
    }

    onGate(index, verdict) {
        this.gate = { index, ...verdict };
        this.renderGate();
    }

    renderTimeline() {
        const list = $("revision-timeline");
        list.replaceChildren();
        this.revisions.forEach((item) => {
            const row = el("li", `timeline-item ${item.passed ? "passed" : "failed"}`);
            const button = el("button", "link", `r${item.index}`);
            button.title = `Show revision ${item.index} (${item.action})`;
            button.addEventListener("click", () => this.showRender(item.index));
            row.append(button, el("span", "meta",
                ` ${item.action}` +
                (item.counts ? ` · ${item.counts.error} error, ${item.counts.warning} warning` : "") +
                (item.error ? ` · ${item.error}` : "")));
            list.append(row);
        });
        if (!this.revisions.length) list.append(el("li", "empty", "No revisions yet."));
    }

    showRender(index) {
        if (!this.pack) return;
        const overlay = $("show-overlay").checked ? "?overlay=1" : "";
        const img = el("img", "figure");
        img.alt = `Revision ${index}`;
        img.src = `/api/packs/${encodeURIComponent(this.pack)}/revision/${index}/render${overlay}`;
        img.onerror = () => {
            $("render-preview").replaceChildren(el("p", "empty", "That revision has no render."));
        };
        $("render-preview").replaceChildren(img);
        $("render-meta").textContent = `revision ${index}${overlay ? " with object IDs" : ""}`;
        this.shownRevision = index;
    }

    showLatestRender() {
        if (this.revisions.length) this.showRender(this.revisions[this.revisions.length - 1].index);
    }

    renderGate() {
        const verdict = this.gate;
        const list = $("checks-list");
        if (!verdict) return;
        list.replaceChildren();
        const head = el("p", `gate-head ${verdict.passed ? "passed" : "failed"}`,
            verdict.passed
                ? `Passed at revision ${verdict.revision}.`
                : `Failed at revision ${verdict.revision}: ` +
                  `${verdict.counts?.error ?? 0} error(s), ${verdict.counts?.warning ?? 0} warning(s).`);
        list.append(head);
        const classes = Object.entries(verdict.classes || {});
        if (classes.length) {
            const table = el("table", "gate-table");
            const header = el("tr");
            ["Class", "Result", "Errors", "Warnings"].forEach((name) =>
                header.append(el("th", null, name)));
            table.append(header);
            classes.forEach(([name, entry]) => {
                const row = el("tr");
                row.append(
                    el("td", null, name),
                    el("td", entry.passed ? "passed" : "failed", entry.passed ? "pass" : "fail"),
                    el("td", null, String(entry.errors)),
                    el("td", null, String(entry.warnings)),
                );
                table.append(row);
            });
            list.append(table);
        }
        const findings = (verdict.findings || []).filter((f) => f.severity !== "info");
        if (findings.length) {
            const ul = el("ul", "findings");
            findings.slice(0, 40).forEach((finding) =>
                ul.append(el("li", `finding ${finding.severity}`,
                    `${finding.check}: ${finding.message}`)));
            list.append(ul);
        }
    }

    async stopTask() {
        if (!this.taskId) return;
        $("stop-btn").disabled = true;
        try {
            await fetch(`/api/tasks/${this.taskId}/stop`, { method: "POST" });
            this.setStatus("stopping");
        } catch (error) {
            this.alert(error.message);
        }
    }

    setStatus(status) {
        this.status = status;
        $("task-status").textContent = status;
        const done = ["complete", "passed", "needs_decision", "accepted", "rejected",
            "spec_ready", "stopped", "failed", "idle"];
        $("stop-btn").disabled = done.includes(status);
    }

    appendLog(text, kind = "") {
        const log = $("agent-log");
        const empty = log.querySelector(".empty");
        if (empty) empty.remove();
        const node = el("div", `log-line ${kind}`, text);
        log.append(node);
        log.scrollTop = log.scrollHeight;
        return node;
    }

    // ------------------------------------------------------------------
    // History and results
    // ------------------------------------------------------------------

    async loadHistory() {
        try {
            const response = await fetch("/api/packs");
            const data = await response.json();
            const list = $("pack-list");
            list.replaceChildren();
            if (!data.packs.length) {
                list.append(el("p", "empty", "No packs yet."));
                return;
            }
            data.packs.forEach((pack) => {
                const card = el("article", "pack-card");
                const head = el("div", "row space-between align-center");
                head.append(
                    el("h3", null, pack.title || pack.name),
                    el("span", `badge status-${pack.status}`, pack.status),
                );
                const meta = [
                    pack.name,
                    new Date(pack.modified * 1000).toLocaleString(),
                    pack.gate_passed === undefined || pack.gate_passed === null
                        ? null
                        : `gate ${pack.gate_passed ? "passed" : "failed"}`,
                ].filter(Boolean).join(" · ");
                card.append(head, el("p", "meta", meta));
                const open = el("button", "link", "Open");
                open.addEventListener("click", () => this.loadPack(pack.name, true));
                card.append(open);
                list.append(card);
            });
        } catch (error) {
            this.alert(`History could not load: ${error.message}`);
        }
    }

    async loadPack(name, navigate) {
        let data;
        try {
            const response = await fetch(`/api/packs/${encodeURIComponent(name)}`);
            data = await response.json();
            if (!response.ok) throw new Error(data.error || "the pack did not load");
        } catch (error) {
            this.alert(error.message);
            return;
        }
        this.pack = name;
        this.packData = data;
        if (navigate) this.show("results");
        this.renderResults(data);
    }

    renderResults(pack) {
        const body = $("results-body");
        body.replaceChildren();
        const head = el("div", "row gap align-center");
        head.append(
            el("h3", null, pack.title || pack.name),
            el("span", `badge status-${pack.status}`, pack.status),
        );
        body.append(head);

        const figures = el("div", "grid-2 figures");
        const panels = [
            ["Final figure", pack.files.render ? this.packFile(pack.files.render) : null],
            ["Blueprint", pack.files.blueprint ? this.packFile(pack.files.blueprint) : null],
        ];
        panels.forEach(([caption, src]) => {
            const panel = el("div", "panel");
            panel.append(el("h4", null, caption));
            if (src) {
                const img = el("img", "figure");
                img.src = src;
                img.alt = caption;
                panel.append(img);
            } else {
                panel.append(el("p", "empty", "Not produced."));
            }
            figures.append(panel);
        });
        body.append(figures);

        const actions = el("div", "row gap wrap");
        const add = (label, href, download) => {
            if (!href) return;
            const link = el("a", "btn-secondary", label);
            link.href = href;
            if (download) link.download = "";
            actions.append(link);
        };
        add("SVG", pack.files.source ? this.packFile(pack.files.source) : null, true);
        add("PDF", pack.files.pdf ? this.packFile(pack.files.pdf) : null, true);
        add("PNG", pack.files.render ? this.packFile(pack.files.render) : null, true);
        body.append(actions);

        if (pack.result) {
            const result = pack.result;
            const verdict = result.verdict || {};
            const decision = el("div", "panel");
            decision.append(el("h4", null, "Decision"));
            if (pack.decision) {
                decision.append(el("p", null,
                    `${pack.decision.choice === "accept" ? "Accepted" : "Rejected"}` +
                    (pack.decision.note ? `: ${pack.decision.note}` : "")));
            } else {
                const row = el("div", "row gap");
                const accept = el("button", "btn-primary", "Accept");
                const reject = el("button", "btn-secondary", "Reject");
                accept.addEventListener("click", () => this.decide("accept"));
                reject.addEventListener("click", () => this.decide("reject"));
                row.append(accept, reject);
                decision.append(
                    el("p", null, verdict.passed
                        ? "The gate passed. Accepting copies the figure into the paper project."
                        : "The gate failed. Read the report before deciding."),
                    row,
                );
            }
            body.append(decision);
        }

        if (pack.report) {
            const report = el("details", "panel");
            report.append(el("summary", null, "Report"));
            report.append(this.markdown(pack.report));
            body.append(report);
        }
    }

    packFile(relative) {
        return `/api/packs/${encodeURIComponent(this.pack)}/file/${relative.split("/").map(encodeURIComponent).join("/")}`;
    }

    async decide(choice) {
        try {
            const response = await fetch(`/api/packs/${encodeURIComponent(this.pack)}/decide`, {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({ choice }),
            });
            const data = await response.json();
            if (!response.ok) throw new Error(data.error || "the decision was not recorded");
            this.renderResults(data.pack);
            this.loadHistory();
        } catch (error) {
            this.alert(error.message);
        }
    }

    // A deliberately small Markdown renderer: the report is generated by us,
    // so it needs headings, lists, tables, code and bold — not a full parser.
    markdown(text) {
        const root = el("div", "report");
        let list = null;
        let table = null;
        const inline = (value) => value
            .replace(/&/g, "&amp;").replace(/</g, "&lt;")
            .replace(/`([^`]+)`/g, "<code>$1</code>")
            .replace(/\*\*([^*]+)\*\*/g, "<strong>$1</strong>")
            .replace(/\[([^\]]+)\]\(([^)]+)\)/g, '<a href="$2">$1</a>');
        text.split("\n").forEach((line) => {
            if (/^\s*$/.test(line)) { list = null; table = null; return; }
            if (/^\|/.test(line)) {
                const cells = line.replace(/^\||\|$/g, "").split("|").map((c) => c.trim());
                if (/^[-: ]+$/.test(cells.join(""))) return;  // separator row
                if (!table) { table = el("table"); root.append(table); }
                const row = el("tr");
                cells.forEach((cell) => {
                    const td = el("td");
                    td.innerHTML = inline(cell);
                    row.append(td);
                });
                table.append(row);
                return;
            }
            table = null;
            const heading = line.match(/^(#{1,4})\s+(.*)$/);
            if (heading) {
                list = null;
                root.append(el(`h${heading[1].length + 3}`, null, heading[2]));
                return;
            }
            const bullet = line.match(/^\s*[-*]\s+(.*)$/);
            if (bullet) {
                if (!list) { list = el("ul"); root.append(list); }
                const item = el("li");
                item.innerHTML = inline(bullet[1]);
                list.append(item);
                return;
            }
            const paragraph = el("p");
            paragraph.innerHTML = inline(line);
            root.append(paragraph);
        });
        return root;
    }

    // ------------------------------------------------------------------
    // Small helpers
    // ------------------------------------------------------------------

    restore() {
        // A reload of the dashboard keeps following the last task it started
        // in this tab; the events file replays what was missed.
        const saved = sessionStorage.getItem("paperharness.task");
        if (!saved) return;
        this.taskId = saved;
        this.follow(this.taskId);
        $("stop-btn").disabled = false;
        this.show("live-run");
    }

    alert(message) {
        window.alert(message);
    }
}

const dashboard = new Dashboard();
