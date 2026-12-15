(function () {
  const state = {
    chapter: "all",
    mode: "quiz",
    queue: [],
    index: 0,
    correct: 0,
    answered: 0,
    revealed: false,
  };

  function filteredQuestions() {
    const all = window.ESG_DATA.questions;
    if (state.chapter === "all") return all.slice();
    return all.filter((q) => q.chapter === Number(state.chapter));
  }

  function startSession() {
    state.queue = window.ESG_APP.shuffle(filteredQuestions());
    state.index = 0;
    state.correct = 0;
    state.answered = 0;
    state.revealed = false;
    render();
  }

  function currentQuestion() {
    return state.queue[state.index];
  }

  function updateScores() {
    document.getElementById("score-total").textContent = String(state.queue.length);
    document.getElementById("score-done").textContent = String(state.answered);
    document.getElementById("score-correct").textContent = String(state.correct);
  }

  function renderFilters() {
    const root = document.getElementById("chapter-filters");
    const modes = document.getElementById("mode-filters");
    if (!root || !modes) return;

    const chapters = [
      { id: "all", label: "全部" },
      ...window.ESG_DATA.chapters.map((c) => ({ id: String(c.id), label: c.short })),
    ];

    root.innerHTML = chapters
      .map(
        (item) => `
      <button class="chip ${state.chapter === item.id ? "active" : ""}" data-chapter="${item.id}" type="button">
        ${item.label}
      </button>`
      )
      .join("");

    modes.innerHTML = [
      { id: "quiz", label: "選擇題" },
      { id: "flash", label: "翻卡複習" },
    ]
      .map(
        (item) => `
      <button class="chip ${state.mode === item.id ? "active" : ""}" data-mode="${item.id}" type="button">
        ${item.label}
      </button>`
      )
      .join("");
  }

  function renderFinished() {
    const shell = document.getElementById("quiz-shell");
    const rate = state.queue.length
      ? Math.round((state.correct / state.queue.length) * 100)
      : 0;

    shell.innerHTML = `
      <div class="result-panel">
        <h2>這一輪練完了</h2>
        <p class="muted">答對 ${state.correct} / ${state.queue.length}（${rate}%）</p>
        <div class="result-actions">
          <button class="btn btn-accent" data-action="restart" type="button">再練一次</button>
          <a class="btn btn-ghost" href="review.html">回去看重點</a>
        </div>
      </div>`;

    updateScores();
  }

  function escapeHtml(value) {
    return String(value)
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;");
  }

  function optionLabel(index) {
    return `(${index + 1})`;
  }

  function renderQuiz(question) {
    const shell = document.getElementById("quiz-shell");
    shell.innerHTML = `
      <div class="quiz-meta">
        <span class="badge">${window.ESG_APP.chapterShort(question.chapter)}</span>
        <span class="badge">${escapeHtml(question.source || "")}</span>
        <span class="badge ${question.times >= 3 ? "hot" : ""}">出現 ${question.times} 次</span>
        <span class="badge">${state.index + 1} / ${state.queue.length}</span>
      </div>
      <h2 class="prompt">${escapeHtml(question.stem)}</h2>
      <div class="options" id="options">
        ${question.options
          .map(
            (choice, index) => `
          <button class="option" data-action="answer" data-index="${index}" type="button">
            <strong>${optionLabel(index)}</strong> ${escapeHtml(choice)}
          </button>`
          )
          .join("")}
      </div>
      <div class="quiz-footer">
        <div class="feedback" id="feedback"></div>
        <button class="btn btn-accent" data-action="next" type="button" hidden>下一題</button>
      </div>`;
  }

  function onPick(btn, question) {
    if (state.revealed) return;
    state.revealed = true;
    state.answered += 1;

    const picked = Number(btn.dataset.index);
    const isCorrect = picked === question.answerIndex;
    if (isCorrect) state.correct += 1;

    document.querySelectorAll(".option").forEach((option) => {
      option.disabled = true;
      const idx = Number(option.dataset.index);
      if (idx === question.answerIndex) option.classList.add("correct");
      if (option === btn && !isCorrect) option.classList.add("wrong");
    });

    const feedback = document.getElementById("feedback");
    if (isCorrect) {
      feedback.textContent = "答對了";
      feedback.className = "feedback good";
    } else {
      feedback.textContent = `正解：(${question.answerIndex + 1}) ${question.answer}`;
      feedback.className = "feedback bad";
    }

    if (question.explanation) {
      const note = document.createElement("div");
      note.className = "panel";
      note.style.marginTop = "1rem";
      note.innerHTML = `<strong>解析</strong><p>${escapeHtml(question.explanation)}</p>`;
      document.getElementById("quiz-shell").appendChild(note);
    }

    const nextBtn = document.querySelector('[data-action="next"]');
    if (nextBtn) nextBtn.hidden = false;
    updateScores();
    persistProgress(question.id, isCorrect);
  }

  function renderFlash(question) {
    const shell = document.getElementById("quiz-shell");
    shell.innerHTML = `
      <div class="quiz-meta">
        <span class="badge">${window.ESG_APP.chapterShort(question.chapter)}</span>
        <span class="badge">${question.source || ""}</span>
        <span class="badge ${question.times >= 3 ? "hot" : ""}">出現 ${question.times} 次</span>
        <span class="badge">${state.index + 1} / ${state.queue.length}</span>
      </div>
      <h2 class="prompt">${escapeHtml(question.stem)}</h2>
      <div class="options">
        ${question.options
          .map(
            (choice, index) => `
          <div class="option" style="cursor:default">
            <strong>${optionLabel(index)}</strong> ${escapeHtml(choice)}
          </div>`
          )
          .join("")}
      </div>
      <div class="panel" id="flash-answer" hidden>
        <strong>正解 (${question.answerIndex + 1})</strong>
        <p>${escapeHtml(question.answer)}</p>
        ${question.explanation ? `<p class="muted">${escapeHtml(question.explanation)}</p>` : ""}
      </div>
      <div class="quiz-footer">
        <button class="btn btn-soft" data-action="reveal" type="button">顯示答案</button>
        <div style="display:flex;gap:0.5rem;flex-wrap:wrap">
          <button class="btn btn-ghost" data-action="miss" type="button" hidden>還要再背</button>
          <button class="btn btn-accent" data-action="know" type="button" hidden>記住了</button>
        </div>
      </div>`;
  }

  function persistProgress(id, correct) {
    const progress = window.ESG_APP.loadProgress();
    progress[id] = {
      correct: Boolean(correct),
      at: Date.now(),
    };
    window.ESG_APP.saveProgress(progress);
  }

  function goNext() {
    state.index += 1;
    state.revealed = false;
    render();
  }

  function render() {
    renderFilters();
    updateScores();

    if (!state.queue.length) {
      document.getElementById("quiz-shell").innerHTML =
        '<div class="empty">這個範圍目前沒有題目。</div>';
      return;
    }

    if (state.index >= state.queue.length) {
      renderFinished();
      return;
    }

    const question = currentQuestion();
    if (state.mode === "flash") renderFlash(question);
    else renderQuiz(question);
  }

  function onShellClick(event) {
    const target = event.target.closest("[data-action]");
    if (!target) return;

    const action = target.dataset.action;
    const question = currentQuestion();

    if (action === "answer" && question) {
      onPick(target, question);
      return;
    }
    if (action === "next" || action === "miss" || action === "know") {
      if (action === "miss" || action === "know") {
        state.answered += 1;
        if (action === "know") state.correct += 1;
        if (question) persistProgress(question.id, action === "know");
        updateScores();
      }
      goNext();
      return;
    }
    if (action === "reveal") {
      const answer = document.getElementById("flash-answer");
      if (answer) answer.hidden = false;
      target.hidden = true;
      const miss = document.querySelector('[data-action="miss"]');
      const know = document.querySelector('[data-action="know"]');
      if (miss) miss.hidden = false;
      if (know) know.hidden = false;
      return;
    }
    if (action === "restart") {
      startSession();
    }
  }

  function onFilterClick(event) {
    const chapterBtn = event.target.closest("[data-chapter]");
    const modeBtn = event.target.closest("[data-mode]");
    if (chapterBtn) {
      state.chapter = chapterBtn.dataset.chapter;
      startSession();
      return;
    }
    if (modeBtn) {
      state.mode = modeBtn.dataset.mode;
      startSession();
    }
  }

  document.addEventListener("DOMContentLoaded", () => {
    if (!window.ESG_DATA?.questions?.length) {
      const shell = document.getElementById("quiz-shell");
      if (shell) {
        shell.innerHTML =
          '<div class="empty">題庫資料未載入。請執行 <code>python -m http.server 8765</code> 後打開 <code>http://127.0.0.1:8765/practice.html</code></div>';
      }
      return;
    }
    document.getElementById("quiz-shell").addEventListener("click", onShellClick);
    document.getElementById("chapter-filters").addEventListener("click", onFilterClick);
    document.getElementById("mode-filters").addEventListener("click", onFilterClick);
    document.getElementById("reshuffle-btn").addEventListener("click", startSession);
    startSession();
  });
})();
