(function () {
  function renderStats() {
    const root = document.getElementById("stat-grid");
    if (!root) return;
    const { needCorrect, canMiss, targetScore } = window.ESG_DATA.meta;
    const items = [
      { label: `${targetScore} 分需要答對`, value: needCorrect },
      { label: "可以錯的題數", value: canMiss },
      { label: "必背題數", value: window.ESG_DATA.questions.length },
      { label: "每次約同題分數", value: "≈30" },
    ];
    root.innerHTML = items
      .map(
        (item) => `
      <article class="stat-card">
        <div class="label">${item.label}</div>
        <div class="value">${item.value}</div>
      </article>`
      )
      .join("");
  }

  function renderMix() {
    const root = document.getElementById("mix-grid");
    if (!root) return;
    root.innerHTML = window.ESG_DATA.examMix
      .map(
        (item) => `
      <article class="mix-card">
        <div class="slot">${item.slot}</div>
        <h3>${item.label}</h3>
        <p>${item.focus}</p>
        <div class="mix-meta"><span>約 ${item.questions} 題</span><span>${item.points} 分</span></div>
      </article>`
      )
      .join("");
  }

  function renderOrder() {
    const root = document.getElementById("order-list");
    if (!root) return;
    root.innerHTML = window.ESG_DATA.readingOrder
      .map(
        (item) => `
      <li>
        <div class="order-step">${item.step}</div>
        <div>
          <strong>${item.where}</strong>
          <div class="muted">${item.goal}</div>
        </div>
        <div class="order-points">約 ${item.points} 分</div>
      </li>`
      )
      .join("");
  }

  function renderTraps() {
    const root = document.getElementById("trap-grid");
    if (!root) return;
    root.innerHTML = window.ESG_DATA.traps
      .map(
        (item) => `
      <article class="trap-card">
        <h3>${item.title}</h3>
        <p>${item.body}</p>
      </article>`
      )
      .join("");
  }

  document.addEventListener("DOMContentLoaded", () => {
    if (!window.ESG_DATA) {
      const main = document.querySelector("main.page");
      if (main) {
        main.insertAdjacentHTML(
          "afterbegin",
          `<div class="panel" style="margin-top:1rem;border-color:#e2b6b6;background:#fdf2f2">
            <strong>資料未載入</strong>
            <p class="muted">請用本機伺服器開啟：<code>python -m http.server 8765</code>，再打開 <code>http://127.0.0.1:8765/</code></p>
          </div>`
        );
      }
      return;
    }
    renderStats();
    renderMix();
    renderOrder();
    renderTraps();
  });
})();
