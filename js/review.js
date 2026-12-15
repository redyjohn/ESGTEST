(function () {
  const state = {
    categoryId: null,
    sectionIndex: 0,
  };

  function showError(message) {
    const main = document.querySelector("main.page");
    if (!main) return;
    const box = document.createElement("div");
    box.className = "panel";
    box.style.marginTop = "1rem";
    box.style.borderColor = "#e2b6b6";
    box.style.background = "#fdf2f2";
    box.innerHTML = `<strong>頁面載入失敗</strong><p class="muted">${message}</p>
      <p class="muted">請用本機伺服器打開：在專案資料夾執行 <code>python -m http.server 8765</code>，再開啟 <code>http://127.0.0.1:8765/review.html</code></p>`;
    main.prepend(box);
  }

  function categories() {
    return window.ESG_REVIEW?.categories || [];
  }

  function activeCategory() {
    return categories().find((c) => String(c.id) === String(state.categoryId)) || categories()[0];
  }

  function starLabel(stars) {
    if (!stars) return "";
    return "★".repeat(stars);
  }

  function starClass(stars) {
    if (stars >= 3) return "star-3";
    if (stars === 2) return "star-2";
    if (stars === 1) return "star-1";
    return "";
  }

  function renderMarkdown(md) {
    try {
      if (window.marked && typeof window.marked.parse === "function") {
        return window.marked.parse(md || "", { breaks: true });
      }
    } catch (err) {
      console.error(err);
    }
    return `<pre>${String(md || "")
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")}</pre>`;
  }

  function renderGuide() {
    const root = document.getElementById("guide-content");
    if (!root) return;
    root.innerHTML = renderMarkdown(window.ESG_REVIEW.guideMarkdown || "");
  }

  function renderCategoryChips() {
    const root = document.getElementById("category-chips");
    if (!root) return;
    const list = categories();
    if (!state.categoryId && list.length) state.categoryId = list[0].id;

    root.innerHTML = list
      .map(
        (cat) => `
      <button class="chip ${String(cat.id) === String(state.categoryId) ? "active" : ""}" data-id="${cat.id}" type="button">
        ${cat.short}
      </button>`
      )
      .join("");

    root.querySelectorAll(".chip").forEach((chip) => {
      chip.addEventListener("click", () => {
        state.categoryId = chip.dataset.id;
        state.sectionIndex = 0;
        render();
      });
    });
  }

  function renderSectionNav() {
    const root = document.getElementById("section-nav");
    const cat = activeCategory();
    if (!root || !cat) return;

    root.innerHTML = cat.sections
      .map((section, index) => {
        const stars = starLabel(section.stars);
        return `
        <button class="section-link ${index === state.sectionIndex ? "active" : ""} ${starClass(section.stars)}" data-index="${index}" type="button">
          <span>${section.title}</span>
          ${stars ? `<em>${stars}</em>` : ""}
        </button>`;
      })
      .join("");

    root.querySelectorAll(".section-link").forEach((btn) => {
      btn.addEventListener("click", () => {
        state.sectionIndex = Number(btn.dataset.index);
        renderContent();
        renderSectionNav();
        const target = document.getElementById("review-content");
        if (target) {
          window.scrollTo({ top: target.offsetTop - 80, behavior: "smooth" });
        }
      });
    });
  }

  function renderContent() {
    const cat = activeCategory();
    const title = document.getElementById("category-title");
    const content = document.getElementById("review-content");
    if (!cat || !title || !content) return;

    const section = cat.sections[state.sectionIndex] || cat.sections[0];
    title.textContent = cat.title;
    content.innerHTML = `
      <div class="review-article md-body">
        ${
          section.stars
            ? `<div class="priority-pill ${starClass(section.stars)}">${starLabel(section.stars)} ${
                section.stars === 3 ? "必須熟記" : section.stars === 2 ? "重要理解" : "補充熟悉"
              }</div>`
            : ""
        }
        ${renderMarkdown(section.markdown)}
      </div>`;
  }

  function render() {
    renderCategoryChips();
    renderSectionNav();
    renderContent();
  }

  document.addEventListener("DOMContentLoaded", () => {
    try {
      if (!window.ESG_REVIEW) {
        showError("找不到複習資料（js/review-data.js 未載入）。");
        return;
      }
      if (window.marked?.setOptions) {
        window.marked.setOptions({ gfm: true, breaks: true });
      }
      renderGuide();
      render();
    } catch (err) {
      console.error(err);
      showError(String(err && err.message ? err.message : err));
    }
  });
})();
