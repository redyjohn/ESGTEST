(function () {
  const STORAGE_KEY = "esg-mock-progress-v2";

  const state = {
    view: "select", // select | exam | result
    examId: null,
    index: 0,
    answers: {}, // number -> option index
    startedAt: null,
    finishedAt: null,
    timerId: null,
    remainingSec: 60 * 60,
    showExplanation: false,
  };

  function exams() {
    return window.ESG_MOCK?.exams || {};
  }

  function currentExam() {
    return exams()[state.examId] || null;
  }

  function questions() {
    return currentExam()?.questions || [];
  }

  function currentQuestion() {
    return questions()[state.index] || null;
  }

  function escapeHtml(value) {
    return String(value)
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;");
  }

  function loadSaved() {
    try {
      return JSON.parse(localStorage.getItem(STORAGE_KEY) || "{}");
    } catch {
      return {};
    }
  }

  function persist() {
    const all = loadSaved();
    if (!state.examId) return;
    all[state.examId] = {
      answers: state.answers,
      index: state.index,
      startedAt: state.startedAt,
      remainingSec: state.remainingSec,
      view: state.view,
      finishedAt: state.finishedAt,
    };
    localStorage.setItem(STORAGE_KEY, JSON.stringify(all));
  }

  function clearSaved(examId) {
    const all = loadSaved();
    delete all[examId];
    localStorage.setItem(STORAGE_KEY, JSON.stringify(all));
  }

  function formatTime(sec) {
    const m = Math.floor(sec / 60);
    const s = sec % 60;
    return `${String(m).padStart(2, "0")}:${String(s).padStart(2, "0")}`;
  }

  function scoreInfo() {
    const qs = questions();
    let correct = 0;
    let answered = 0;
    qs.forEach((q) => {
      if (state.answers[q.number] == null) return;
      answered += 1;
      if (state.answers[q.number] === q.answerIndex) correct += 1;
    });
    const points = Math.round(correct * 1.25 * 100) / 100;
    return { correct, answered, total: qs.length, points };
  }

  function stopTimer() {
    if (state.timerId) {
      clearInterval(state.timerId);
      state.timerId = null;
    }
  }

  function startTimer() {
    stopTimer();
    state.timerId = setInterval(() => {
      if (state.view !== "exam") return;
      state.remainingSec = Math.max(0, state.remainingSec - 1);
      const el = document.getElementById("timer");
      if (el) {
        el.textContent = formatTime(state.remainingSec);
        el.classList.toggle("hot", state.remainingSec <= 300);
      }
      if (state.remainingSec === 0) {
        finishExam(true);
      } else if (state.remainingSec % 15 === 0) {
        persist();
      }
    }, 1000);
  }

  function startExam(examId, resume) {
    const exam = exams()[examId];
    if (!exam) return;
    state.examId = examId;
    state.view = "exam";
    state.showExplanation = false;

    if (resume) {
      const saved = loadSaved()[examId];
      state.answers = saved?.answers || {};
      state.index = Math.min(saved?.index || 0, exam.questions.length - 1);
      state.startedAt = saved?.startedAt || Date.now();
      state.remainingSec = saved?.remainingSec ?? 60 * 60;
      state.finishedAt = null;
    } else {
      state.answers = {};
      state.index = 0;
      state.startedAt = Date.now();
      state.finishedAt = null;
      state.remainingSec = 60 * 60;
      clearSaved(examId);
    }

    persist();
    startTimer();
    render();
  }

  function finishExam(fromTimer) {
    stopTimer();
    state.view = "result";
    state.finishedAt = Date.now();
    persist();
    render();
    if (fromTimer) {
      const banner = document.getElementById("result-note");
      if (banner) banner.textContent = "時間到，已自動交卷。";
    }
  }

  function renderSelect() {
    const root = document.getElementById("mock-root");
    const saved = loadSaved();
    const cards = Object.values(exams())
      .map((exam) => {
        const hasProgress = saved[exam.id] && Object.keys(saved[exam.id].answers || {}).length > 0;
        const answered = Object.keys(saved[exam.id]?.answers || {}).length;
        return `
        <article class="card mode-card">
          <span class="tag">模擬考卷 ${exam.id}</span>
          <h2>${escapeHtml(exam.title)}</h2>
          <p>${escapeHtml(exam.note || "預測型模擬試卷，共 80 題。")}</p>
          <p class="muted">建議 ${exam.suggestedMinutes} 分鐘・每題 ${exam.pointsPerQuestion} 分</p>
          ${hasProgress ? `<p class="muted">進度：已作答 ${answered} / 80</p>` : ""}
          <div style="display:flex;gap:0.6rem;flex-wrap:wrap;margin-top:auto">
            <button class="btn btn-accent" data-action="start" data-id="${exam.id}" type="button">重新開始</button>
            ${
              hasProgress
                ? `<button class="btn btn-ghost" data-action="resume" data-id="${exam.id}" type="button">繼續作答</button>`
                : ""
            }
          </div>
        </article>`;
      })
      .join("");

    root.innerHTML = `
      <section class="section" style="margin-top:1rem">
        <div class="section-head">
          <div>
            <h2>模擬練習</h2>
            <p class="lead muted">考古邏輯抽題模擬考卷 A／B，各 80 題。作答後可看分數與解析。</p>
          </div>
        </div>
        <div class="mode-grid">${cards}</div>
      </section>`;
  }

  function renderExam() {
    const exam = currentExam();
    const q = currentQuestion();
    const root = document.getElementById("mock-root");
    if (!exam || !q) return;

    const answeredCount = Object.keys(state.answers).length;
    const selected = state.answers[q.number];

    const grid = exam.questions
      .map((item) => {
        const picked = state.answers[item.number];
        const cls = [
          "num-btn",
          item.number - 1 === state.index ? "active" : "",
          picked != null ? "done" : "",
        ]
          .filter(Boolean)
          .join(" ");
        return `<button class="${cls}" data-action="jump" data-index="${item.number - 1}" type="button">${item.number}</button>`;
      })
      .join("");

    root.innerHTML = `
      <section class="section" style="margin-top:1rem">
        <div class="section-head">
          <div>
            <h2>模擬考卷 ${exam.id}</h2>
            <p class="lead muted">第 ${q.number} / ${exam.questionCount} 題・已作答 ${answeredCount}</p>
          </div>
          <div style="display:flex;gap:0.6rem;flex-wrap:wrap;align-items:center">
            <div class="progress-pill" id="timer">${formatTime(state.remainingSec)}</div>
            <button class="btn btn-ghost" data-action="exit" type="button">回選卷</button>
            <button class="btn btn-accent" data-action="submit" type="button">交卷</button>
          </div>
        </div>

        <div class="scoreboard" style="grid-template-columns:repeat(3,minmax(0,1fr))">
          <div class="panel"><div class="muted">剩餘時間</div><div class="value" id="timer-big">${formatTime(state.remainingSec)}</div></div>
          <div class="panel"><div class="muted">已作答</div><div class="value">${answeredCount}</div></div>
          <div class="panel"><div class="muted">未作答</div><div class="value">${exam.questionCount - answeredCount}</div></div>
        </div>

        <div class="num-grid panel">${grid}</div>

        <div class="quiz-shell" style="margin-top:1rem">
          <div class="quiz-meta">
            <span class="badge">第 ${q.number} 題</span>
            <span class="badge">1.25 分</span>
          </div>
          <h2 class="prompt">${escapeHtml(q.stem)}</h2>
          <div class="options">
            ${q.options
              .map(
                (opt, i) => `
              <button class="option ${selected === i ? "selected" : ""}" data-action="pick" data-index="${i}" type="button">
                <strong>(${i + 1})</strong> ${escapeHtml(opt)}
              </button>`
              )
              .join("")}
          </div>
          <div class="quiz-footer">
            <button class="btn btn-ghost" data-action="prev" type="button" ${state.index === 0 ? "disabled" : ""}>上一題</button>
            <button class="btn btn-accent" data-action="next" type="button">
              ${state.index >= exam.questionCount - 1 ? "前往交卷" : "下一題"}
            </button>
          </div>
        </div>
      </section>`;
  }

  function renderResult() {
    const exam = currentExam();
    const root = document.getElementById("mock-root");
    if (!exam) return;
    const info = scoreInfo();
    const wrong = exam.questions.filter(
      (q) => state.answers[q.number] != null && state.answers[q.number] !== q.answerIndex
    );
    const blank = exam.questions.filter((q) => state.answers[q.number] == null);

    root.innerHTML = `
      <section class="section" style="margin-top:1rem">
        <div class="section-head">
          <div>
            <h2>模擬考卷 ${exam.id}・成績</h2>
            <p class="lead muted" id="result-note">答對 ${info.correct} / ${info.total}，得分 ${info.points}</p>
          </div>
          <div style="display:flex;gap:0.6rem;flex-wrap:wrap">
            <button class="btn btn-ghost" data-action="exit" type="button">回選卷</button>
            <button class="btn btn-accent" data-action="retry" data-id="${exam.id}" type="button">再考一次</button>
          </div>
        </div>

        <div class="scoreboard">
          <div class="panel"><div class="muted">得分</div><div class="value">${info.points}</div></div>
          <div class="panel"><div class="muted">答對</div><div class="value">${info.correct}</div></div>
          <div class="panel"><div class="muted">錯／未答</div><div class="value">${wrong.length}／${blank.length}</div></div>
        </div>

        <div class="panel" style="margin-top:1rem">
          <h2 style="margin-bottom:0.75rem">逐題檢討</h2>
          <div class="review-list">
            ${exam.questions
              .map((q) => {
                const picked = state.answers[q.number];
                const ok = picked === q.answerIndex;
                const status =
                  picked == null ? "未作答" : ok ? "答對" : "答錯";
                const statusClass = picked == null ? "" : ok ? "good" : "bad";
                return `
                <article class="point-card">
                  <div class="num">${q.number}</div>
                  <div>
                    <div class="feedback ${statusClass}" style="min-height:auto;margin-bottom:0.35rem">${status}</div>
                    <p><strong>${escapeHtml(q.stem)}</strong></p>
                    <p class="muted">你的答案：${
                      picked == null ? "—" : `(${picked + 1}) ${escapeHtml(q.options[picked])}`
                    }</p>
                    <p>正解：(${q.answerLetter}) ${escapeHtml(q.answer)}</p>
                    ${q.explanation ? `<p class="muted" style="white-space:pre-wrap">${escapeHtml(q.explanation)}</p>` : ""}
                  </div>
                </article>`;
              })
              .join("")}
          </div>
        </div>
      </section>`;
  }

  function render() {
    if (state.view === "select") {
      stopTimer();
      renderSelect();
      return;
    }
    if (state.view === "result") {
      renderResult();
      return;
    }
    renderExam();
  }

  function onClick(event) {
    const btn = event.target.closest("[data-action]");
    if (!btn) return;
    const action = btn.dataset.action;

    if (action === "start") {
      if (!confirm("確定重新開始？既有進度會清除。")) return;
      startExam(btn.dataset.id, false);
      return;
    }
    if (action === "resume") {
      startExam(btn.dataset.id, true);
      return;
    }
    if (action === "retry") {
      startExam(btn.dataset.id, false);
      return;
    }
    if (action === "exit") {
      persist();
      state.view = "select";
      stopTimer();
      render();
      return;
    }
    if (action === "pick") {
      const q = currentQuestion();
      if (!q) return;
      state.answers[q.number] = Number(btn.dataset.index);
      persist();
      renderExam();
      return;
    }
    if (action === "prev") {
      state.index = Math.max(0, state.index - 1);
      persist();
      renderExam();
      return;
    }
    if (action === "next") {
      if (state.index >= questions().length - 1) {
        if (confirm("已到最後一題，要交卷嗎？")) finishExam(false);
        return;
      }
      state.index += 1;
      persist();
      renderExam();
      return;
    }
    if (action === "jump") {
      state.index = Number(btn.dataset.index);
      persist();
      renderExam();
      return;
    }
    if (action === "submit") {
      const blank = questions().length - Object.keys(state.answers).length;
      const msg =
        blank > 0
          ? `還有 ${blank} 題未作答，確定交卷？`
          : "確定交卷並查看成績？";
      if (confirm(msg)) finishExam(false);
    }
  }

  document.addEventListener("DOMContentLoaded", () => {
    const root = document.getElementById("mock-root");
    if (!window.ESG_MOCK?.exams) {
      root.innerHTML =
        '<div class="panel" style="margin-top:1rem;border-color:#e2b6b6;background:#fdf2f2"><strong>模擬考資料未載入</strong><p class="muted">請執行 <code>python -m http.server 8765</code> 後打開本頁。</p></div>';
      return;
    }
    root.addEventListener("click", onClick);
    render();
  });
})();
