/**
 * main.js
 * -------
 * All frontend behavior for APIForge AI:
 *  - form submission -> calls Flask backend -> renders results
 *  - tab-based results display with copy / download per section
 *  - dark/light theme toggle (persisted in localStorage)
 *  - prompt history drawer (recent projects)
 *  - character counter + example prompt chips
 *
 * Kept as a single vanilla-JS file, organized into small focused functions,
 * to stay dependency-free and easy for beginners to follow.
 */

(function () {
  "use strict";

  /* ---------------------------------------------------------------------
   * Section keys must match backend/services/prompt_builder.py exactly.
   * ------------------------------------------------------------------- */
  const SECTION_KEYS = [
    "folder_structure",
    "database_schema",
    "sql_statements",
    "models",
    "endpoints",
    "example_request",
    "example_response",
    "server_code",
    "api_documentation",
    "readme",
    "test_cases",
    "security_recommendations",
    "future_improvements",
  ];

  const SECTION_LABELS = {
    folder_structure: "Folder Structure",
    database_schema: "Database Schema",
    sql_statements: "SQL Statements",
    models: "Models",
    endpoints: "Endpoints",
    example_request: "Example Request",
    example_response: "Example Response",
    server_code: "Server Code",
    api_documentation: "API Documentation",
    readme: "README",
    test_cases: "Test Cases",
    security_recommendations: "Security Recommendations",
    future_improvements: "Future Improvements",
  };

  let currentResult = null; // holds the last successful generation result
  let currentProjectName = "";

  /* =======================================================================
     ELEMENT REFERENCES
     ======================================================================= */
  const form = document.getElementById("generateForm");
  const generateBtn = document.getElementById("generateBtn");
  const formError = document.getElementById("formError");
  const descriptionInput = document.getElementById("description");
  const charCount = document.getElementById("charCount");
  const loadingOverlay = document.getElementById("loadingOverlay");
  const resultsSection = document.getElementById("resultsSection");
  const resultProjectName = document.getElementById("resultProjectName");
  const resultMeta = document.getElementById("resultMeta");
  const pipeline = document.getElementById("pipeline");
  const toast = document.getElementById("toast");

  const themeToggleBtn = document.getElementById("themeToggleBtn");
  const themeIcon = document.getElementById("themeIcon");

  const historyToggleBtn = document.getElementById("historyToggleBtn");
  const historyCloseBtn = document.getElementById("historyCloseBtn");
  const historyDrawer = document.getElementById("historyDrawer");
  const drawerBackdrop = document.getElementById("drawerBackdrop");
  const historyList = document.getElementById("historyList");

  /* =======================================================================
     TOAST NOTIFICATIONS
     ======================================================================= */
  let toastTimer = null;
  function showToast(message, icon = "bi-check-circle-fill") {
    toast.innerHTML = `<i class="bi ${icon}"></i> ${message}`;
    toast.classList.add("show");
    clearTimeout(toastTimer);
    toastTimer = setTimeout(() => toast.classList.remove("show"), 2400);
  }

  /* =======================================================================
     THEME TOGGLE (dark default, persisted)
     ======================================================================= */
  function applyTheme(theme) {
    document.documentElement.setAttribute("data-theme", theme);
    themeIcon.className = theme === "dark" ? "bi bi-sun-fill" : "bi bi-moon-stars-fill";
    localStorage.setItem("apiforge-theme", theme);
  }

  function initTheme() {
    const saved = localStorage.getItem("apiforge-theme");
    applyTheme(saved === "light" ? "light" : "dark");
  }

  themeToggleBtn.addEventListener("click", () => {
    const current = document.documentElement.getAttribute("data-theme");
    applyTheme(current === "dark" ? "light" : "dark");
  });

  /* =======================================================================
     CHARACTER COUNTER
     ======================================================================= */
  descriptionInput.addEventListener("input", () => {
    charCount.textContent = descriptionInput.value.length;
  });

  /* =======================================================================
     EXAMPLE PROMPT CHIPS
     ======================================================================= */
  document.querySelectorAll(".af-chip").forEach((chip) => {
    chip.addEventListener("click", () => {
      descriptionInput.value = chip.dataset.example;
      charCount.textContent = descriptionInput.value.length;
      descriptionInput.focus();
    });
  });

  /* =======================================================================
     FORM SUBMISSION -> GENERATE
     ======================================================================= */
  function getFormPayload() {
    return {
      project_name: document.getElementById("projectName").value.trim(),
      description: descriptionInput.value.trim(),
      language: document.getElementById("language").value,
      framework: document.getElementById("framework").value,
      database: document.getElementById("database").value,
      auth: document.getElementById("auth").value,
    };
  }

  function validateClientSide(payload) {
    if (!payload.project_name) return "Please enter a project name.";
    if (!payload.description) return "Please describe your project.";
    if (payload.description.length > 2000) return "Description is too long (max 2000 characters).";
    return null;
  }

  async function handleGenerate(event) {
    event.preventDefault();
    formError.textContent = "";

    const payload = getFormPayload();
    const clientError = validateClientSide(payload);
    if (clientError) {
      formError.textContent = clientError;
      return;
    }

    setLoading(true);

    try {
      const response = await fetch("/api/generate", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      });

      const data = await response.json();

      if (!response.ok || !data.success) {
        throw new Error(data.error || "Generation failed. Please try again.");
      }

      currentResult = data.result;
      currentProjectName = data.project_name;
      renderResults(payload, data);
      refreshHistory();
      showToast("Your API blueprint is ready.");
    } catch (error) {
      formError.textContent = error.message;
      showToast(error.message, "bi-exclamation-triangle-fill");
    } finally {
      setLoading(false);
    }
  }

  function setLoading(isLoading) {
    generateBtn.disabled = isLoading;
    loadingOverlay.classList.toggle("show", isLoading);
    pipeline.classList.toggle("is-active", isLoading);
    generateBtn.innerHTML = isLoading
      ? '<i class="bi bi-hourglass-split"></i> Generating...'
      : '<i class="bi bi-magic"></i> Generate API';
  }

  form.addEventListener("submit", handleGenerate);

  /* =======================================================================
     RENDER RESULTS INTO TABS
     ======================================================================= */
  function renderResults(payload, data) {
    SECTION_KEYS.forEach((key) => {
      const el = document.getElementById(`out-${key}`);
      if (el) {
        el.textContent = data.result[key] || "";
        // Re-highlight this block now that content changed.
        if (window.hljs) {
          el.removeAttribute("data-highlighted");
          window.hljs.highlightElement(el);
        }
      }
    });

    resultProjectName.textContent = `${payload.project_name} — generated backend`;
    resultMeta.textContent = `${payload.language} · ${payload.framework} · ${payload.database} · Auth: ${payload.auth}`;

    resultsSection.classList.add("show");
    resultsSection.scrollIntoView({ behavior: "smooth", block: "start" });
  }

  /* =======================================================================
     COPY BUTTONS (per-section + copy all)
     ======================================================================= */
  async function copyText(text) {
    try {
      await navigator.clipboard.writeText(text);
      return true;
    } catch (error) {
      // Fallback for browsers/contexts without Clipboard API access.
      const textarea = document.createElement("textarea");
      textarea.value = text;
      textarea.style.position = "fixed";
      textarea.style.opacity = "0";
      document.body.appendChild(textarea);
      textarea.select();
      document.execCommand("copy");
      document.body.removeChild(textarea);
      return true;
    }
  }

  document.addEventListener("click", async (event) => {
    const copyBtn = event.target.closest("[data-copy-target]");
    if (copyBtn && currentResult) {
      const key = copyBtn.dataset.copyTarget;
      await copyText(currentResult[key] || "");
      showToast(`${SECTION_LABELS[key] || "Section"} copied to clipboard.`);
      return;
    }

    const downloadBtn = event.target.closest("[data-download-target]");
    if (downloadBtn && currentResult) {
      const key = downloadBtn.dataset.downloadTarget;
      const filename = downloadBtn.dataset.filename || `${key}.txt`;
      downloadTextFile(filename, currentResult[key] || "");
      showToast(`${SECTION_LABELS[key] || "File"} downloaded.`);
    }
  });

  document.getElementById("copyAllBtn").addEventListener("click", async () => {
    if (!currentResult) return;
    await copyText(buildFullBundle());
    showToast("Everything copied to clipboard.");
  });

  document.getElementById("downloadAllBtn").addEventListener("click", () => {
    if (!currentResult) return;
    const safeName = (currentProjectName || "apiforge-project").toLowerCase().replace(/[^a-z0-9]+/g, "-");
    downloadTextFile(`${safeName}-full-documentation.txt`, buildFullBundle());
    showToast("Full documentation downloaded.");
  });

  function buildFullBundle() {
    return SECTION_KEYS.map((key) => {
      const heading = SECTION_LABELS[key] || key;
      const divider = "=".repeat(heading.length + 4);
      return `${divider}\n  ${heading}\n${divider}\n\n${currentResult[key] || ""}\n`;
    }).join("\n\n");
  }

  function downloadTextFile(filename, content) {
    const blob = new Blob([content], { type: "text/plain;charset=utf-8" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = filename;
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
    URL.revokeObjectURL(url);
  }

  /* =======================================================================
     HISTORY DRAWER (recent projects)
     ======================================================================= */
  function openDrawer() {
    historyDrawer.classList.add("open");
    drawerBackdrop.classList.add("open");
    refreshHistory();
  }
  function closeDrawer() {
    historyDrawer.classList.remove("open");
    drawerBackdrop.classList.remove("open");
  }

  historyToggleBtn.addEventListener("click", openDrawer);
  historyCloseBtn.addEventListener("click", closeDrawer);
  drawerBackdrop.addEventListener("click", closeDrawer);

  async function refreshHistory() {
    try {
      const response = await fetch("/api/history");
      const data = await response.json();
      if (!data.success) return;
      renderHistoryList(data.history);
    } catch (error) {
      // History is a nice-to-have; fail silently in the UI.
      console.warn("Could not load history:", error);
    }
  }

  function renderHistoryList(entries) {
    if (!entries || entries.length === 0) {
      historyList.innerHTML = '<p class="af-muted af-drawer__empty">Your generated projects will show up here.</p>';
      return;
    }

    historyList.innerHTML = entries
      .map((entry) => {
        const date = new Date(entry.created_at);
        const dateLabel = isNaN(date) ? "" : date.toLocaleString();
        return `
          <div class="af-history-item" data-history-id="${entry.id}">
            <button class="af-history-item__delete" data-delete-id="${entry.id}" title="Delete" aria-label="Delete entry">
              <i class="bi bi-trash3"></i>
            </button>
            <h6>${escapeHtml(entry.project_name)}</h6>
            <p>${escapeHtml(truncate(entry.description, 90))}</p>
            <span class="af-history-tag">${escapeHtml(entry.language)}</span>
            <span class="af-history-tag">${escapeHtml(entry.framework)}</span>
            <span class="af-history-tag">${escapeHtml(entry.database_type)}</span>
            <p class="af-muted" style="margin-top:0.35rem;font-size:0.7rem;">${dateLabel}</p>
          </div>`;
      })
      .join("");
  }

  historyList.addEventListener("click", async (event) => {
    const deleteBtn = event.target.closest("[data-delete-id]");
    if (deleteBtn) {
      event.stopPropagation();
      const id = deleteBtn.dataset.deleteId;
      await fetch(`/api/history/${id}`, { method: "DELETE" });
      refreshHistory();
      return;
    }

    const item = event.target.closest("[data-history-id]");
    if (item) {
      const id = item.dataset.historyId;
      loadHistoryEntry(id);
    }
  });

  async function loadHistoryEntry(id) {
    try {
      const response = await fetch(`/api/history/${id}`);
      const data = await response.json();
      if (!data.success) throw new Error(data.error || "Could not load this project.");

      const entry = data.entry;
      currentResult = entry.result;
      currentProjectName = entry.project_name;

      // Repopulate the form so it reflects what was loaded.
      document.getElementById("projectName").value = entry.project_name;
      descriptionInput.value = entry.description;
      charCount.textContent = entry.description.length;
      document.getElementById("language").value = entry.language;
      document.getElementById("framework").value = entry.framework;
      document.getElementById("database").value = entry.database_type;
      document.getElementById("auth").value = entry.auth_type;

      renderResults(
        {
          project_name: entry.project_name,
          language: entry.language,
          framework: entry.framework,
          database: entry.database_type,
          auth: entry.auth_type,
        },
        { result: entry.result }
      );

      closeDrawer();
      showToast("Loaded from history.");
    } catch (error) {
      showToast(error.message, "bi-exclamation-triangle-fill");
    }
  }

  /* =======================================================================
     SMALL HELPERS
     ======================================================================= */
  function escapeHtml(str) {
    const div = document.createElement("div");
    div.textContent = str || "";
    return div.innerHTML;
  }

  function truncate(str, max) {
    if (!str) return "";
    return str.length > max ? str.slice(0, max) + "…" : str;
  }

  /* =======================================================================
     INIT
     ======================================================================= */
  initTheme();
  refreshHistory();
})();
