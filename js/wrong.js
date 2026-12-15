(function () {
  const state = {
    mode: "quiz",
    queue: [],
    index: 0,
    correct: 0,
    answered: 0,
    revealed: false,
  };

  function setQuestions() {
    const set = window.ESG_WRONG?.sets?.[0];
    return set?.questions || [];
  }

  function startSession() {
    state.queue = window.ESG_APP.shuffle(setQuestions());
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

  function renderModes() {
    const modes = document.getElementById("mode-filters");
    if (!modes) return;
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

  function renderQuiz(question) {
    const shell = document.getElementById("quiz-shell");
    shell.innerHTML = `
      <div class="quiz-meta">
        <span class="badge">${escapeHtml(question.examLabel || "錯題")}</span>
        <span class="badge">原題第 ${question.number} 題</span>
        <span class="badge">${state.index + 1} / ${state.queue.length}</span>
      </div>
      <h2 class="prompt">${escapeHtml(question.stem)}</h2>
      <div class="options">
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
      note.innerHTML = `<strong>解析</strong><p>${escapeHtml(question.explanation)}</p>
        <p class="muted">${escapeHtml(question.source || "")}</p>`;
      document.getElementById("quiz-shell").appendChild(note);
    }

    const nextBtn = document.querySelector('[data-action="next"]');
    if (nextBtn) nextBtn.hidden = false;
    updateScores();
  }

  function renderFlash(question) {
    const shell = document.getElementById("quiz-shell");
    shell.innerHTML = `
      <div class="quiz-meta">
        <span class="badge">${escapeHtml(question.examLabel || "錯題")}</span>
        <span class="badge">原題第 ${question.number} 題</span>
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
        <p class="muted">${escapeHtml(question.source || "")}</p>
      </div>
      <div class="quiz-footer">
        <button class="btn btn-soft" data-action="reveal" type="button">顯示答案</button>
        <div style="display:flex;gap:0.5rem;flex-wrap:wrap">
          <button class="btn btn-ghost" data-action="miss" type="button" hidden>還要再背</button>
          <button class="btn btn-accent" data-action="know" type="button" hidden>記住了</button>
        </div>
      </div>`;
  }

  function goNext() {
    state.index += 1;
    state.revealed = false;
    render();
  }

  function render() {
    renderModes();
    updateScores();
    const meta = document.getElementById("set-desc");
    if (meta && window.ESG_WRONG?.sets?.[0]) {
      meta.textContent = window.ESG_WRONG.sets[0].description;
    }

    if (!state.queue.length) {
      document.getElementById("quiz-shell").innerHTML =
        '<div class="empty">目前沒有錯題。</div>';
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
    if (action === "restart") startSession();
  }

  document.addEventListener("DOMContentLoaded", () => {
    if (!window.ESG_WRONG?.sets?.[0]?.questions?.length) {
      document.getElementById("quiz-shell").innerHTML =
        '<div class="empty">錯題資料未載入。請用本機伺服器打開，或重新整理頁面。</div>';
      return;
    }
    document.getElementById("quiz-shell").addEventListener("click", onShellClick);
    document.getElementById("mode-filters").addEventListener("click", (event) => {
      const btn = event.target.closest("[data-mode]");
      if (!btn) return;
      state.mode = btn.dataset.mode;
      startSession();
    });
    document.getElementById("reshuffle-btn").addEventListener("click", startSession);
    startSession();
  });
})();
