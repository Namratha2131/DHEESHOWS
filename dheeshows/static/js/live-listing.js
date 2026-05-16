function liveListing(kind) {
    return {
        kind,
        items: [],
        visibleCount: 12,
        isLoading: false,
        selected: {
            tags: [],
            languages: [],
            more: [],
            date: "",
            maxPrice: null,
        },
        init() {
            this.items = JSON.parse(document.getElementById("live-data").textContent);
            this.selected.maxPrice = Math.max(...this.items.map((item) => Number(item.price_number || 0)), 0);
            window.addEventListener("scroll", () => this.loadOnScroll(), { passive: true });
        },
        resetRows() {
            this.visibleCount = 12;
            this.isLoading = false;
        },
        clearAll() {
            this.selected.tags = [];
            this.selected.languages = [];
            this.selected.more = [];
            this.selected.date = "";
            this.selected.maxPrice = Math.max(...this.items.map((item) => Number(item.price_number || 0)), 0);
            this.resetRows();
        },
        clearGroup(group) {
            this.selected[group] = [];
            this.resetRows();
        },
        toggle(group, value) {
            const values = this.selected[group];
            this.selected[group] = values.includes(value)
                ? values.filter((item) => item !== value)
                : [...values, value];
            this.resetRows();
        },
        matchesList(item, key, selectedKey = key) {
            const selected = this.selected[selectedKey];
            const values = item[key] || [];
            return selected.length === 0 || selected.some((value) => values.includes(value));
        },
        isWeekend(item) {
            if (!item.date_iso) return false;
            const day = new Date(`${item.date_iso}T00:00:00`).getDay();
            return day === 0 || day === 6;
        },
        isToday(item) {
            return item.date_iso === new Date().toISOString().slice(0, 10);
        },
        isThisWeek(item) {
            if (!item.date_iso) return false;
            const today = new Date();
            today.setHours(0, 0, 0, 0);
            const eventDate = new Date(`${item.date_iso}T00:00:00`);
            const diffDays = Math.floor((eventDate - today) / 86400000);
            return diffDays >= 0 && diffDays <= 7;
        },
        filteredItems() {
            return this.items.filter((item) => {
                const matchesTags = this.matchesList(item, "tags");
                const matchesLanguages = this.matchesList(item, "languages");
                const matchesDate = !this.selected.date || item.date_iso === this.selected.date;
                const matchesPrice = this.selected.maxPrice === null || Number(item.price_number || 0) <= Number(this.selected.maxPrice);
                const matchesPromoted = !this.selected.more.includes("promoted") || Boolean(item.badge);
                const matchesWeekend = !this.selected.more.includes("weekend") || this.isWeekend(item);
                const matchesToday = !this.selected.more.includes("today") || this.isToday(item);
                const matchesWeek = !this.selected.more.includes("week") || this.isThisWeek(item);
                const matchesUnder500 = !this.selected.more.includes("under500") || Number(item.price_number || 0) <= 500;
                return matchesTags && matchesLanguages && matchesDate && matchesPrice && matchesPromoted && matchesWeekend && matchesToday && matchesWeek && matchesUnder500;
            });
        },
        visibleItems() {
            return this.filteredItems().slice(0, this.visibleCount);
        },
        loadOnScroll() {
            if (this.isLoading || this.visibleCount >= this.filteredItems().length) return;
            const nearBottom = window.innerHeight + window.scrollY >= document.documentElement.scrollHeight - 520;
            if (!nearBottom) return;
            this.isLoading = true;
            window.setTimeout(() => {
                this.visibleCount = Math.min(this.visibleCount + 4, this.filteredItems().length);
                this.isLoading = false;
            }, 1200);
        },
        posterStyle(item) {
            if (!item.image_url) {
                return {
                    background: "linear-gradient(145deg, rgba(255, 45, 40, 0.25), rgba(8, 12, 20, 0.98))",
                };
            }
            return {
                backgroundImage: `linear-gradient(180deg, rgba(0, 0, 0, 0.05), rgba(0, 0, 0, 0.82)), url(${item.image_url})`,
                backgroundSize: "cover",
                backgroundPosition: "center",
            };
        },
    };
}
