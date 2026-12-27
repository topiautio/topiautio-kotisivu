document.querySelectorAll(".mobile-nav").forEach((menu) => {
    const summary = menu.querySelector("summary");

    menu.querySelectorAll("a").forEach((link) => {
        link.addEventListener("click", () => menu.removeAttribute("open"));
    });

    document.addEventListener("click", (event) => {
        if (menu.open && !menu.contains(event.target)) {
            menu.removeAttribute("open");
        }
    });

    document.addEventListener("keydown", (event) => {
        if (event.key === "Escape" && menu.open) {
            menu.removeAttribute("open");
            summary.focus();
        }
    });
});

document.querySelectorAll("[data-copy-email]").forEach((button) => {
    let resetTimer = null;
    const defaultLabel = button.textContent.trim();

    button.addEventListener("click", async () => {
        const email = button.getAttribute("data-copy-email");
        if (!email || !navigator.clipboard) return;
        try {
            await navigator.clipboard.writeText(email);
            button.textContent = "Kopioitu";
            button.dataset.copied = "true";
            clearTimeout(resetTimer);
            resetTimer = window.setTimeout(() => {
                button.textContent = defaultLabel;
                delete button.dataset.copied;
            }, 2000);
        } catch {
            // Selain esti leikepöydän käytön; mailto-linkki jää käyttöön.
        }
    });
});
