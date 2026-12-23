/* =====================================================================
   ResearchLens AI — Client-side Interactivity
   ===================================================================== */

(function () {
  "use strict";

  function escapeHtml(str) {
    return String(str || "")
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;")
      .replace(/'/g, "&#39;");
  }

  function formatBytes(bytes) {
    if (bytes < 1024) return `${bytes} B`;
    if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
    return `${(bytes / (1024 * 1024)).toFixed(2)} MB`;
  }

  // -------------------------------------------------------------------
  // Toast Notifications & Loading Overlay
  // -------------------------------------------------------------------
  function showToast(message, type = "info") {
    const container = document.getElementById("toastContainer");
    if (!container) return;
    const el = document.createElement("div");
    el.className = `toast ${type}`;
    el.textContent = message;
    container.appendChild(el);
    setTimeout(() => {
      el.style.opacity = "0";
      el.style.transition = "opacity 0.2s ease";
      setTimeout(() => el.remove(), 220);
    }, 3600);
  }

  function showLoading(title, subtitle) {
    const overlay = document.getElementById("loadingOverlay");
    if (!overlay) return;
    document.getElementById("loadingTitle").textContent = title || "Processing...";
    document.getElementById("loadingSubtitle").textContent = subtitle || "Please wait...";
    overlay.classList.add("open");
    overlay.setAttribute("aria-hidden", "false");
  }

  function hideLoading() {
    const overlay = document.getElementById("loadingOverlay");
    if (!overlay) return;
    overlay.classList.remove("open");
    overlay.setAttribute("aria-hidden", "true");
  }

  // -------------------------------------------------------------------
  // Global API Actions (Demo Load, Delete Paper, Clear, Re-analyze)
  // -------------------------------------------------------------------
  async function loadSampleData() {
    showLoading("Loading Sample Data...", "Populating 4 research papers and 5 research gaps.");
    try {
      const res = await fetch("/api/load-demo", { method: "POST" });
      const data = await res.json();
      if (!res.ok) throw new Error(data.error || "Could not load sample data.");
      showToast(data.message || "Sample data loaded!", "success");
      setTimeout(() => window.location.reload(), 550);
    } catch (err) {
      hideLoading();
      showToast(err.message, "error");
    }
  }

  async function clearWorkspace() {
    if (!window.confirm("Remove all papers, uploaded PDFs, and generated gaps from this workspace?")) {
      return;
    }
    showLoading("Clearing Workspace...", "Removing saved papers and analysis results.");
    try {
      const res = await fetch("/api/clear", { method: "POST" });
      const data = await res.json();
      if (!res.ok) throw new Error(data.error || "Failed to clear workspace.");
      showToast("Workspace cleared.", "success");
      setTimeout(() => window.location.reload(), 450);
    } catch (err) {
      hideLoading();
      showToast(err.message, "error");
    }
  }

  async function deletePaper(paperId, title, redirectUrl) {
    const shortTitle = (title || "this paper").slice(0, 60);
    if (!window.confirm(`Remove "${shortTitle}" from your workspace?`)) return;
    showLoading("Removing Paper...", "Updating comparison table and gap references.");
    try {
      const res = await fetch(`/api/papers/${encodeURIComponent(paperId)}`, { method: "DELETE" });
      const data = await res.json();
      if (!res.ok) throw new Error(data.error || "Could not remove paper.");
      showToast("Paper removed.", "success");
      if (redirectUrl) {
        window.location.href = redirectUrl;
      } else {
        setTimeout(() => window.location.reload(), 350);
      }
    } catch (err) {
      hideLoading();
      showToast(err.message, "error");
    }
  }

  async function reanalyzeGaps() {
    showLoading("Analyzing Research Gaps...", "Synthesizing findings across all loaded papers.");
    try {
      const res = await fetch("/api/analyze-gaps", { method: "POST" });
      const data = await res.json();
      if (!res.ok) throw new Error(data.error || "Could not analyze gaps.");
      if (data.warning) {
        showToast(data.warning, "warning");
      } else {
        showToast(data.message || "Research gaps updated!", "success");
      }
      setTimeout(() => window.location.reload(), 600);
    } catch (err) {
      hideLoading();
      showToast(err.message, "error");
    }
  }

  function copyToClipboard(text, successMsg) {
    if (navigator.clipboard && navigator.clipboard.writeText) {
      navigator.clipboard.writeText(text).then(
        () => showToast(successMsg, "success"),
        () => showToast("Could not copy automatically.", "warning")
      );
    } else {
      const ta = document.createElement("textarea");
      ta.value = text;
      document.body.appendChild(ta);
      ta.select();
      document.execCommand("copy");
      ta.remove();
      showToast(successMsg, "success");
    }
  }

  // -------------------------------------------------------------------
  // Upload Page Logic (Multi-PDF Drag & Drop)
  // -------------------------------------------------------------------
  window.initUploadPage = function () {
    const form = document.getElementById("uploadForm");
    const dropzone = document.getElementById("dropzone");
    const fileInput = document.getElementById("pdfInput");
    const browseBtn = document.getElementById("browseFilesBtn");
    const selectedWrap = document.getElementById("selectedFilesWrap");
    const selectedList = document.getElementById("selectedFilesList");
    const selectedCount = document.getElementById("selectedCount");
    const clearSelectedBtn = document.getElementById("clearSelectedBtn");
    const submitBtn = document.getElementById("analyzeSubmitBtn");
    const resultBox = document.getElementById("uploadResultBox");
    const replaceSampleCheckbox = document.getElementById("replaceSampleCheckbox");

    if (!form || !dropzone || !fileInput) return;

    let selectedFiles = [];

    function renderSelected() {
      selectedCount.textContent = String(selectedFiles.length);
      selectedList.innerHTML = "";
      if (selectedFiles.length === 0) {
        selectedWrap.hidden = true;
        submitBtn.disabled = true;
        return;
      }
      selectedWrap.hidden = false;
      submitBtn.disabled = false;

      selectedFiles.forEach((file, idx) => {
        const li = document.createElement("li");
        li.className = "selected-file-row";
        li.innerHTML = `
          <div>
            <strong>${escapeHtml(file.name)}</strong>
            <small>${formatBytes(file.size)}</small>
          </div>
          <button type="button" class="icon-btn danger" data-remove-idx="${idx}" aria-label="Remove file">&times;</button>
        `;
        selectedList.appendChild(li);
      });

      selectedList.querySelectorAll("[data-remove-idx]").forEach((btn) => {
        btn.addEventListener("click", () => {
          const i = Number(btn.getAttribute("data-remove-idx"));
          selectedFiles.splice(i, 1);
          renderSelected();
        });
      });
    }

    function addFiles(fileList) {
      const incoming = Array.from(fileList || []);
      let rejected = 0;
      incoming.forEach((f) => {
        if (!f.name.toLowerCase().endsWith(".pdf")) {
          rejected += 1;
          return;
        }
        const exists = selectedFiles.some((x) => x.name === f.name && x.size === f.size);
        if (!exists) selectedFiles.push(f);
      });
      if (rejected > 0) {
        showToast(`${rejected} non-PDF file(s) skipped. Only .pdf files are supported.`, "warning");
      }
      renderSelected();
    }

    browseBtn.addEventListener("click", (e) => {
      e.stopPropagation();
      fileInput.click();
    });
    dropzone.addEventListener("click", () => fileInput.click());
    dropzone.addEventListener("keydown", (e) => {
      if (e.key === "Enter" || e.key === " ") {
        e.preventDefault();
        fileInput.click();
      }
    });

    fileInput.addEventListener("change", () => {
      addFiles(fileInput.files);
      fileInput.value = "";
    });

    ["dragenter", "dragover"].forEach((evt) => {
      dropzone.addEventListener(evt, (e) => {
        e.preventDefault();
        dropzone.classList.add("dragover");
      });
    });
    ["dragleave", "drop"].forEach((evt) => {
      dropzone.addEventListener(evt, (e) => {
        e.preventDefault();
        dropzone.classList.remove("dragover");
      });
    });
    dropzone.addEventListener("drop", (e) => {
      if (e.dataTransfer && e.dataTransfer.files) {
        addFiles(e.dataTransfer.files);
      }
    });

    clearSelectedBtn.addEventListener("click", () => {
      selectedFiles = [];
      renderSelected();
    });

    form.addEventListener("submit", async (e) => {
      e.preventDefault();
      if (selectedFiles.length === 0) {
        showToast("Please select at least one PDF file.", "warning");
        return;
      }

      const fd = new FormData();
      selectedFiles.forEach((f) => fd.append("files", f));
      fd.append("replace_sample", replaceSampleCheckbox.checked ? "true" : "false");

      resultBox.hidden = true;
      showLoading(
        `Analyzing ${selectedFiles.length} PDF${selectedFiles.length > 1 ? "s" : ""}...`,
        "Extracting text with PyMuPDF and running AI summarization & gap analysis."
      );

      try {
        const res = await fetch("/api/upload", { method: "POST", body: fd });
        const data = await res.json();
        hideLoading();

        if (!res.ok) {
          const details = Array.isArray(data.details)
            ? `<ul>${data.details.map((d) => `<li>${escapeHtml(d)}</li>`).join("")}</ul>`
            : "";
          resultBox.className = "result-box error";
          resultBox.innerHTML = `<strong>${escapeHtml(data.error || "Upload failed.")}</strong>${details}`;
          resultBox.hidden = false;
          showToast(data.error || "Upload failed.", "error");
          return;
        }

        const safeWarnings = (Array.isArray(data.warnings) ? data.warnings : []).filter((w) => {
          const low = String(w || "").toLowerCase();
          return low && !low.includes("gemini") && !low.includes("503") && !low.includes("unavailable") && !low.includes("heuristic");
        });
        const warningsHtml =
          safeWarnings.length
            ? `<ul>${safeWarnings.map((w) => `<li>⚠ ${escapeHtml(w)}</li>`).join("")}</ul>`
            : "";
        const errorsHtml =
          data.errors && data.errors.length
            ? `<ul>${data.errors.map((err) => `<li>${escapeHtml(err)}</li>`).join("")}</ul>`
            : "";

        resultBox.className = "result-box success";
        resultBox.innerHTML = `
          <strong>${escapeHtml(data.message)}</strong>
          <p style="margin:6px 0 10px;">Identified <strong>${data.gap_count}</strong> cross-paper research gap(s).</p>
          <div style="display:flex;gap:8px;flex-wrap:wrap;">
            <a href="/comparison" class="btn btn-sm btn-primary">Open Comparison Table</a>
            <a href="/gaps" class="btn btn-sm btn-secondary">View Research Gaps</a>
            <a href="/" class="btn btn-sm btn-outline">Go to Dashboard</a>
          </div>
          ${warningsHtml}
          ${errorsHtml}
        `;
        resultBox.hidden = false;
        selectedFiles = [];
        renderSelected();
        showToast(data.message, "success");

        // Update sidebar counts dynamically
        if (data.stats) {
          const pc = document.getElementById("sidebarPaperCount");
          const gc = document.getElementById("sidebarGapCount");
          if (pc) pc.textContent = data.stats.paper_count;
          if (gc) gc.textContent = data.stats.gap_count;
        }
      } catch (err) {
        hideLoading();
        resultBox.className = "result-box error";
        resultBox.textContent = `Network error: ${err.message}`;
        resultBox.hidden = false;
        showToast(`Error: ${err.message}`, "error");
      }
    });
  };

  // -------------------------------------------------------------------
  // Comparison Table Page Logic (Search, Filter, Sort, Column Toggle)
  // -------------------------------------------------------------------
  window.initComparisonPage = function () {
    const table = document.getElementById("comparisonTable");
    const searchInput = document.getElementById("compareSearch");
    const catSelect = document.getElementById("filterCategory");
    const yearSelect = document.getElementById("filterYear");
    const resultCount = document.getElementById("compareResultCount");
    const toggles = document.querySelectorAll("#colToggles input[data-col]");

    if (!table) return;
    const tbody = table.querySelector("tbody");
    const rows = Array.from(tbody.querySelectorAll("tr"));

    function applyFilters() {
      const q = (searchInput.value || "").trim().toLowerCase();
      const cat = catSelect.value;
      const yr = yearSelect.value;
      let visible = 0;

      rows.forEach((row) => {
        const text = row.innerText.toLowerCase();
        const matchQ = !q || text.includes(q);
        const matchCat = !cat || row.dataset.category === cat;
        const matchYr = !yr || row.dataset.year === yr;
        const show = matchQ && matchCat && matchYr;
        row.style.display = show ? "" : "none";
        if (show) visible += 1;
      });
      if (resultCount) {
        resultCount.textContent = `Showing ${visible} of ${rows.length} paper(s)`;
      }
    }

    searchInput?.addEventListener("input", applyFilters);
    catSelect?.addEventListener("change", applyFilters);
    yearSelect?.addEventListener("change", applyFilters);

    toggles.forEach((cb) => {
      cb.addEventListener("change", () => {
        const col = cb.dataset.col;
        table.querySelectorAll(`[data-col="${col}"]`).forEach((cell) => {
          cell.style.display = cb.checked ? "" : "none";
        });
      });
    });

    let sortAsc = true;
    table.querySelectorAll("th.sortable").forEach((th) => {
      th.addEventListener("click", () => {
        sortAsc = !sortAsc;
        const sorted = [...rows].sort((a, b) => {
          const ta = a.dataset.title || "";
          const tb = b.dataset.title || "";
          return sortAsc ? ta.localeCompare(tb) : tb.localeCompare(ta);
        });
        sorted.forEach((r) => tbody.appendChild(r));
      });
    });
  };

  // -------------------------------------------------------------------
  // Research Gaps Page Logic (Search & Filter)
  // -------------------------------------------------------------------
  window.initGapsPage = function () {
    const grid = document.getElementById("gapsGrid");
    const search = document.getElementById("gapSearch");
    const sevFilter = document.getElementById("gapSeverityFilter");
    const catFilter = document.getElementById("gapCategoryFilter");
    const countEl = document.getElementById("gapResultCount");
    const reanalyzeBtn = document.getElementById("reanalyzeGapsPageBtn");

    reanalyzeBtn?.addEventListener("click", reanalyzeGaps);

    if (!grid) return;
    const cards = Array.from(grid.querySelectorAll(".gap-card"));

    function applyFilters() {
      const q = (search.value || "").trim().toLowerCase();
      const sev = sevFilter.value;
      const cat = catFilter.value;
      let visible = 0;

      cards.forEach((card) => {
        const text = card.innerText.toLowerCase();
        const show =
          (!q || text.includes(q)) &&
          (!sev || card.dataset.severity === sev) &&
          (!cat || card.dataset.category === cat);
        card.style.display = show ? "" : "none";
        if (show) visible += 1;
      });
      if (countEl) {
        countEl.textContent = `Showing ${visible} of ${cards.length} research gap(s)`;
      }
    }

    search?.addEventListener("input", applyFilters);
    sevFilter?.addEventListener("change", applyFilters);
    catFilter?.addEventListener("change", applyFilters);
  };

  // -------------------------------------------------------------------
  // Global Shell Listeners (Sidebar, Dropdown, Modal, Shared Buttons)
  // -------------------------------------------------------------------
  document.addEventListener("DOMContentLoaded", () => {
    const sidebar = document.getElementById("sidebar");
    const backdrop = document.getElementById("sidebarBackdrop");
    const menuToggle = document.getElementById("menuToggle");
    const sidebarClose = document.getElementById("sidebarClose");

    function closeSidebar() {
      sidebar?.classList.remove("open");
      backdrop?.classList.remove("open");
    }
    menuToggle?.addEventListener("click", () => {
      sidebar?.classList.add("open");
      backdrop?.classList.add("open");
    });
    sidebarClose?.addEventListener("click", closeSidebar);
    backdrop?.addEventListener("click", closeSidebar);

    // Export dropdown
    const dropdown = document.getElementById("exportDropdown");
    const exportBtn = document.getElementById("exportMenuBtn");
    exportBtn?.addEventListener("click", (e) => {
      e.stopPropagation();
      const isOpen = dropdown.classList.toggle("open");
      exportBtn.setAttribute("aria-expanded", String(isOpen));
    });
    document.addEventListener("click", () => {
      dropdown?.classList.remove("open");
      exportBtn?.setAttribute("aria-expanded", "false");
    });

    // Mode info modal
    const modeModal = document.getElementById("modeModal");
    function openModal() {
      modeModal?.classList.add("open");
      modeModal?.setAttribute("aria-hidden", "false");
    }
    function closeModal() {
      modeModal?.classList.remove("open");
      modeModal?.setAttribute("aria-hidden", "true");
    }
    document.getElementById("openModeModalBtn")?.addEventListener("click", openModal);
    document.querySelectorAll("[data-open-mode-modal]").forEach((el) => {
      el.addEventListener("click", openModal);
    });
    document.querySelectorAll("[data-close-modal]").forEach((el) => {
      el.addEventListener("click", closeModal);
    });
    modeModal?.addEventListener("click", (e) => {
      if (e.target === modeModal) closeModal();
    });
    document.addEventListener("keydown", (e) => {
      if (e.key === "Escape") closeModal();
    });

    // Load sample data buttons
    document.getElementById("loadDemoBtn")?.addEventListener("click", loadSampleData);
    document.getElementById("loadDemoBtnSecondary")?.addEventListener("click", loadSampleData);
    document.getElementById("loadSampleFromModal")?.addEventListener("click", loadSampleData);
    document.querySelectorAll("[data-load-demo]").forEach((btn) => {
      btn.addEventListener("click", loadSampleData);
    });

    // Clear workspace buttons
    document.getElementById("clearWorkspaceBtn")?.addEventListener("click", clearWorkspace);
    document.getElementById("clearWorkspaceBtnUpload")?.addEventListener("click", clearWorkspace);

    // Re-analyze gaps button on dashboard
    document.getElementById("reanalyzeGapsBtn")?.addEventListener("click", reanalyzeGaps);

    // Delete individual paper buttons
    document.querySelectorAll("[data-delete-paper]").forEach((btn) => {
      btn.addEventListener("click", () => {
        deletePaper(
          btn.getAttribute("data-delete-paper"),
          btn.getAttribute("data-paper-title"),
          btn.getAttribute("data-redirect")
        );
      });
    });

    // Copy citation / copy gap idea
    const citationBtn = document.getElementById("copyCitationBtn");
    citationBtn?.addEventListener("click", () => {
      copyToClipboard(citationBtn.getAttribute("data-citation"), "Citation copied to clipboard!");
    });
    document.querySelectorAll("[data-copy-gap]").forEach((btn) => {
      btn.addEventListener("click", () => {
        copyToClipboard(btn.getAttribute("data-copy-gap"), "Research gap copied to clipboard!");
      });
    });
  });
})();
