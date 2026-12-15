(function () {
  const STORAGE_KEY = "esg-review-progress-v1";

  function loadProgress() {
    try {
      return JSON.parse(localStorage.getItem(STORAGE_KEY) || "{}");
    } catch {
      return {};
    }
  }

  function saveProgress(data) {
    localStorage.setItem(STORAGE_KEY, JSON.stringify(data));
  }

  function shuffle(list) {
    const arr = list.slice();
    for (let i = arr.length - 1; i > 0; i -= 1) {
      const j = Math.floor(Math.random() * (i + 1));
      [arr[i], arr[j]] = [arr[j], arr[i]];
    }
    return arr;
  }

  function chapterTitle(id) {
    const found = window.ESG_DATA.chapters.find((c) => c.id === id);
    return found ? found.title : `第${id}章`;
  }

  function chapterShort(id) {
    const found = window.ESG_DATA.chapters.find((c) => c.id === id);
    return found ? found.short : `第${id}章`;
  }

  function setActiveNav() {
    const page = document.body.dataset.page;
    document.querySelectorAll(".nav a").forEach((link) => {
      link.classList.toggle("active", link.dataset.page === page);
    });
  }

  window.ESG_APP = {
    loadProgress,
    saveProgress,
    shuffle,
    chapterTitle,
    chapterShort,
    setActiveNav,
  };

  document.addEventListener("DOMContentLoaded", setActiveNav);
})();
