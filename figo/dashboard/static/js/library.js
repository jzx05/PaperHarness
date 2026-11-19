// Library review: a person marks each exemplar figure kept or dropped.
//
// Runs use only kept figures. A page shows the doubtful figures first (the
// server sorts by the measured quality flags); clicking a figure flips its
// verdict, and Save writes the page's verdicts in one request. On a page of
// unreviewed figures every figure starts as kept, so a person only clicks
// the bad ones.

class LibraryReview {
    constructor() {
        this.items = [];
        this.verdicts = new Map();      // id -> "keep" | "drop", this page only
        this.review = "";
        this.offset = 0;                // first figure of the page shown
        $("library-review").addEventListener("change", () => { this.offset = 0; this.load(); });
        $("library-source").addEventListener("change", () => { this.offset = 0; this.load(); });
        $("library-save").addEventListener("click", () => this.save());
        document.addEventListener("keydown", (event) => {
            if (this.viewing) { if (event.key === "Escape") history.back(); return; }
            const typing = ["INPUT", "SELECT", "TEXTAREA"].includes(document.activeElement?.tagName);
            if (event.key === "s" && !typing && $("library").classList.contains("active")) this.save();
        });
        // The full-size view is a history entry: the browser's back button,
        // the Back button, and Esc all close it and leave the grid as it was.
        this.viewing = null;
        window.addEventListener("popstate", () => { if (this.viewing) this.closeViewer(); });
        $("library-back").addEventListener("click", () => history.back());
        $("library-fit").addEventListener("click", () => this.fit(!this.fitted));
        $("library-viewer-drop").addEventListener("click", () => {
            this.viewing.card.click();  // the card's own toggle, one rule for both
            this.labelViewer();
        });
    }

    async load() {
        this.review = $("library-review").value;
        const query = new URLSearchParams({
            review: this.review, source: $("library-source").value, offset: this.offset,
        });
        const response = await fetch(`/api/library?${query}`);
        if (!response.ok) { $("library-grid").replaceChildren(el("p", "empty", "The library could not be read.")); return; }
        const data = await response.json();
        this.fillSources(data.sources);
        this.showCounts(data.counts);
        this.items = data.items;
        // Unreviewed figures start as kept; reviewed ones start as they are.
        this.verdicts = new Map(this.items.map((item) => [item.id, this.review || "keep"]));
        this.render(data.total);
    }

    fillSources(sources) {
        const select = $("library-source");
        if (select.options.length > 1) return;
        sources.forEach((source) => select.append(new Option(source, source)));
    }

    showCounts(counts) {
        $("library-counts").textContent =
            `${counts.keep} kept · ${counts.drop} dropped · ${counts[""]} not reviewed`;
    }

    render(total) {
        const grid = $("library-grid");
        if (!this.items.length) { grid.replaceChildren(el("p", "empty", "Nothing here.")); return; }
        const cards = this.items.map((item) => this.card(item));
        const pager = el("div", "row library-pager");
        const prev = el("button", "btn-secondary", "Previous page");
        const next = el("button", "btn-secondary", "Next page");
        prev.disabled = this.offset === 0;
        next.disabled = this.offset + this.items.length >= total;
        prev.addEventListener("click", () => this.page(-this.items.length || -48));
        next.addEventListener("click", () => this.page(this.items.length));
        const first = total ? this.offset + 1 : 0;
        pager.append(prev, el("span", "hint", `${first}–${this.offset + this.items.length} of ${total}`), next);
        grid.replaceChildren(...cards, pager);
    }

    page(step) {
        this.offset = Math.max(0, this.offset + step);
        window.scrollTo(0, 0);
        this.load();
    }

    card(item) {
        const card = el("button", "library-card");
        card.type = "button";
        const image = el("img");
        image.loading = "lazy";
        image.alt = item.caption || item.id;
        image.src = `/api/library/image/${encodeURI(item.id)}`;
        const caption = el("p", "library-caption", item.caption || "(no caption)");
        const meta = el("p", "library-meta",
            `${item.id} · ${Math.round(item.quality.short_side || 0)} px · edge ${Math.round(item.quality.edge || 0)}`);
        const tags = el("div", "library-flags");
        item.flags.forEach((flag) => tags.append(el("span", "flag", flag)));
        const open = el("a", "library-open", "Full size");
        open.href = image.src;
        open.addEventListener("click", (event) => {
            event.preventDefault();
            event.stopPropagation();
            this.view(item, card);
        });
        card.append(image, tags, caption, meta, open);
        card.addEventListener("click", () => {
            const next = this.verdicts.get(item.id) === "drop" ? "keep" : "drop";
            this.verdicts.set(item.id, next);
            this.paint(card, next);
        });
        this.paint(card, this.verdicts.get(item.id));
        return card;
    }

    view(item, card) {
        this.viewing = { item, card };
        $("library-viewer-img").src = `/api/library/image/${encodeURI(item.id)}`;
        $("library-viewer-img").alt = item.caption || item.id;
        $("library-viewer-caption").textContent = `${item.id} · ${item.caption || "(no caption)"}`;
        const analysis = $("library-analysis");
        analysis.hidden = !item.analysis;
        analysis.replaceChildren(...(item.analysis || "").split(/\n\s*\n/).map((block) => {
            // "**Point**: text" paragraphs, the analysis's own shape.
            const [, name, text] = block.match(/^\*\*(.+?)\*\*:?\s*([\s\S]*)$/) || [, "", block];
            const paragraph = el("p");
            if (name) paragraph.append(el("b", "", `${name}: `));
            paragraph.append(text);
            return paragraph;
        }));
        this.fit(true);
        this.labelViewer();
        $("library-viewer").hidden = false;
        history.pushState({ libraryViewer: item.id }, "");
    }

    closeViewer() {
        $("library-viewer").hidden = true;
        this.viewing = null;
    }

    fit(on) {
        this.fitted = on;
        $("library-viewer-img").style.maxWidth = on ? "100%" : "none";
        $("library-fit").textContent = on ? "Actual size" : "Fit to window";
    }

    labelViewer() {
        const dropped = this.verdicts.get(this.viewing.item.id) === "drop";
        $("library-viewer-drop").textContent = dropped ? "Keep this figure" : "Drop this figure";
    }

    paint(card, verdict) {
        card.classList.toggle("dropped", verdict === "drop");
        card.setAttribute("aria-pressed", verdict === "drop" ? "true" : "false");
    }

    async save() {
        if (!this.items.length) return;
        const response = await fetch("/api/library/review", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ reviews: Object.fromEntries(this.verdicts) }),
        });
        if (!response.ok) { window.alert("Saving the review failed."); return; }
        window.scrollTo(0, 0);
        this.load();
    }
}

window.libraryReview = new LibraryReview();
