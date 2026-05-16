(() => {
    const forms = document.querySelectorAll("[data-nav-search]");
    if (!forms.length) {
        return;
    }

    const iconMap = {
        Movie: "M",
        Event: "E",
        Sport: "S",
        Theatre: "T",
        Recent: "R",
        trending: "^",
    };

    forms.forEach((form) => {
        const input = form.querySelector('input[name="q"]');
        const panel = form.querySelector("[data-search-panel]");
        const clearButton = form.querySelector(".nav-search-clear");
        const suggestUrl = form.dataset.suggestUrl;
        let lastCommittedQuery = "";
        let latestPayload = null;

        const fetchSuggestions = async (query = "", commit = false, clear = false) => {
            const url = new URL(suggestUrl, window.location.origin);
            if (query) {
                url.searchParams.set("q", query);
            }
            if (commit) {
                url.searchParams.set("commit", "1");
            }
            if (clear) {
                url.searchParams.set("clear", "1");
            }
            const response = await fetch(url, { headers: { "X-Requested-With": "XMLHttpRequest" } });
            latestPayload = await response.json();
            return latestPayload;
        };

        const showPanel = () => {
            form.classList.add("is-searching");
            input.setAttribute("aria-expanded", "true");
            panel.hidden = false;
        };

        const hidePanel = () => {
            form.classList.remove("is-searching");
            input.setAttribute("aria-expanded", "false");
            panel.hidden = true;
        };

        const escapeHtml = (value) => String(value || "").replace(/[&<>"']/g, (char) => ({
            "&": "&amp;",
            "<": "&lt;",
            ">": "&gt;",
            '"': "&quot;",
            "'": "&#039;",
        })[char]);

        const row = (item, tone = "") => {
            const type = item.type || tone || "Search";
            return `
                <button class="nav-search-row ${tone}" type="button" data-url="${escapeHtml(item.url || "")}" data-title="${escapeHtml(item.title)}">
                    <span class="nav-search-row-icon">${escapeHtml(iconMap[type] || iconMap[tone] || type[0] || "?")}</span>
                    <span class="nav-search-row-copy">
                        <strong>${escapeHtml(item.title)}</strong>
                        ${item.meta ? `<small>${escapeHtml(item.meta)}</small>` : ""}
                    </span>
                    <em>${escapeHtml(type)}</em>
                </button>
            `;
        };

        const section = (title, items, options = {}) => {
            if (!items || !items.length) {
                return "";
            }
            const clear = options.clear ? '<button class="nav-search-clear-all" type="button" data-clear-recent>Clear all</button>' : "";
            return `
                <section class="nav-search-section">
                    <header>
                        <h2>${escapeHtml(title)}</h2>
                        ${clear}
                    </header>
                    <div>${items.map((item) => row(item, options.tone || "")).join("")}</div>
                </section>
            `;
        };

        const renderDefault = (payload) => {
            const recent = (payload.recent_searches || []).map((title) => ({
                title,
                type: "Recent",
                meta: "Recent",
                url: "",
            }));
            panel.innerHTML = `
                ${section("Recent Searches", recent, { tone: "recent", clear: recent.length > 0 })}
                ${section("Trending Searches", payload.trending_searches || [], { tone: "trending" })}
            `;
        };

        const renderResults = (payload) => {
            const query = payload.query || input.value.trim();
            const results = payload.results || [];
            if (!results.length) {
                panel.innerHTML = `
                    <section class="nav-search-section">
                        <header><h2>Search Results</h2></header>
                        <p class="nav-search-empty">No results found for "${escapeHtml(query)}".</p>
                    </section>
                `;
                return;
            }
            panel.innerHTML = `${section(`Results for "${query}"`, results)}`;
        };

        const loadDefault = async () => {
            showPanel();
            panel.innerHTML = '<div class="nav-search-loading">Loading searches...</div>';
            try {
                renderDefault(await fetchSuggestions(""));
            } catch (error) {
                panel.innerHTML = '<p class="nav-search-empty">Search is taking a moment. Please try again.</p>';
            }
        };

        const commitSearch = async () => {
            const query = input.value.trim();
            if (!query) {
                lastCommittedQuery = "";
                await loadDefault();
                return;
            }
            lastCommittedQuery = query;
            showPanel();
            panel.innerHTML = '<div class="nav-search-loading">Searching...</div>';
            try {
                renderResults(await fetchSuggestions(query, true));
            } catch (error) {
                panel.innerHTML = '<p class="nav-search-empty">Search is taking a moment. Please try again.</p>';
            }
        };

        input.addEventListener("focus", () => {
            if (lastCommittedQuery && input.value.trim() === lastCommittedQuery && latestPayload) {
                showPanel();
                renderResults(latestPayload);
            } else {
                loadDefault();
            }
        });

        input.addEventListener("input", () => {
            clearButton.hidden = input.value.length === 0;
            if (lastCommittedQuery && input.value.trim() !== lastCommittedQuery) {
                lastCommittedQuery = "";
                renderDefault(latestPayload || { recent_searches: [], trending_searches: [] });
            }
        });

        form.addEventListener("submit", (event) => {
            event.preventDefault();
            commitSearch();
        });

        clearButton.addEventListener("click", () => {
            input.value = "";
            clearButton.hidden = true;
            lastCommittedQuery = "";
            input.focus();
            loadDefault();
        });

        panel.addEventListener("click", async (event) => {
            const clearRecent = event.target.closest("[data-clear-recent]");
            if (clearRecent) {
                renderDefault(await fetchSuggestions("", false, true));
                return;
            }

            const selected = event.target.closest(".nav-search-row");
            if (!selected) {
                return;
            }
            const title = selected.dataset.title || "";
            const url = selected.dataset.url || "";
            if (url) {
                await fetchSuggestions(title, true);
                window.location.href = url;
            } else {
                input.value = title;
                clearButton.hidden = false;
                commitSearch();
            }
        });

        document.addEventListener("click", (event) => {
            if (!form.contains(event.target)) {
                hidePanel();
            }
        });

        document.addEventListener("keydown", (event) => {
            if (event.key === "Escape" && !panel.hidden) {
                hidePanel();
                input.blur();
            }
        });
    });
})();
