/**
 * Somna.ai - Client Interaction & Event Controller
 * Mengatur interaksi tombol pill, slider durasi, dan navigasi floating.
 *
 * Catatan: form #sleepForm TIDAK di-intercept di sini. Submit langsung ke
 * POST /analyze supaya hasil dihitung oleh model JST di backend (result.html).
 */
document.addEventListener("DOMContentLoaded", () => {
  // ==========================================
  // 1. DUAL-BUTTON & SCALE TOGGLE (CLICK EVENTS)
  // ==========================================
  const toggleGroups = document.querySelectorAll(".btn-group-toggle");

  toggleGroups.forEach((group) => {
    const targetInputId = group.dataset.target;
    const hiddenInput = targetInputId ? document.getElementById(targetInputId) : null;
    const type = group.dataset.type;

    const buttons = group.querySelectorAll(".btn-toggle");

    buttons.forEach((btn) => {
      btn.addEventListener("click", () => {
        // Matikan tombol aktif sebelumnya dalam grup ini
        buttons.forEach((b) => {
          b.classList.remove("bg-teal-500", "text-white", "outline-teal-500", "shadow-sm");
          b.classList.add("bg-gray-100", "text-gray-900", "outline-slate-200", "hover:bg-slate-200");
        });

        // Aktifkan tombol yang diklik
        btn.classList.remove("bg-gray-100", "text-gray-900", "outline-slate-200", "hover:bg-slate-200");
        btn.classList.add("bg-teal-500", "text-white", "outline-teal-500", "shadow-sm");

        const val = btn.dataset.val;

        // Simpan nilai ke hidden input form
        if (hiddenInput) {
          hiddenInput.value = val;
        }

        // Update badge tampilan secara real-time
        if (type === "kualitas") {
          const num = parseInt(val, 10);
          let label = "Cukup";
          if (num <= 3) label = "Buruk";
          else if (num <= 6) label = "Cukup";
          else if (num <= 8) label = "Baik";
          else label = "Sangat Baik";

          const badge = document.getElementById("kualitasBadge");
          if (badge) badge.textContent = label;
        } else if (type === "stres") {
          const num = parseInt(val, 10);
          let label = "Sedang";
          if (num <= 3) label = "Rendah";
          else if (num <= 6) label = "Sedang";
          else if (num <= 8) label = "Tinggi";
          else label = "Sangat Tinggi";

          const badge = document.getElementById("stresBadge");
          if (badge) badge.textContent = label;
        } else if (targetInputId === "input_aktivitas_fisik") {
          const num = parseInt(val, 10);
          const labels = {
            1: "Sangat Jarang",
            2: "Jarang",
            3: "Cukup",
            4: "Rutin",
            5: "Sangat Rutin",
          };
          const badge = document.getElementById("aktivitasBadge");
          if (badge) badge.textContent = labels[num] || "Cukup";
        } else if (targetInputId === "input_layar_sebelum_tidur") {
          const badge = document.getElementById("layarBadge");
          if (badge) badge.textContent = val;
        } else if (targetInputId === "input_konsumsi_kafein") {
          const badge = document.getElementById("kafeinBadge");
          if (badge) badge.textContent = val;
        }
      });
    });
  });

  // ==========================================
  // 2. SLIDER DURASI TIDUR (INPUT EVENT)
  // ==========================================
  const durasiSlider = document.getElementById("durasi_tidur");
  const durasiDisplay = document.getElementById("durasiValueDisplay");

  if (durasiSlider && durasiDisplay) {
    durasiSlider.addEventListener("input", (e) => {
      const val = parseFloat(e.target.value).toFixed(1);
      durasiDisplay.textContent = `${val} jam`;
    });
  }

  // ==========================================
  // 3. SMOOTH SCROLL & ACTIVE NAVBAR STATE
  // ==========================================
  const navLinks = document.querySelectorAll("#navLinks a.nav-link");

  function setActiveNavLink(targetHref) {
    navLinks.forEach((link) => {
      if (link.getAttribute("href") === targetHref) {
        link.className =
          "nav-link text-teal-600 text-sm sm:text-base font-semibold font-['Inter'] border-b-2 border-teal-600 pb-0.5 transition-colors";
      } else {
        link.className =
          "nav-link text-slate-600 hover:text-teal-600 text-sm sm:text-base font-medium font-['Inter'] transition-colors";
      }
    });
  }

  const anchorLinks = document.querySelectorAll('a[href^="#"]');

  anchorLinks.forEach((link) => {
    link.addEventListener("click", (e) => {
      const targetId = link.getAttribute("href");
      if (targetId && targetId !== "#") {
        const targetElement = document.querySelector(targetId);
        if (targetElement) {
          e.preventDefault();

          // Jika link atau target sesuai dengan menu navbar, update highlight seketika
          const matchingNavLink = document.querySelector(`#navLinks a[href="${targetId}"]`);
          if (matchingNavLink) {
            setActiveNavLink(targetId);
          }

          const navOffset = 90; // offset untuk navbar floating
          const elementPosition = targetElement.getBoundingClientRect().top;
          const offsetPosition = elementPosition + window.pageYOffset - navOffset;

          window.scrollTo({
            top: offsetPosition,
            behavior: "smooth",
          });
        }
      }
    });
  });

  // ==========================================
  // 4. FLOATING NAVBAR SCROLLSPY
  // ==========================================
  const navSections = [
    { id: "hero", target: "#hero" },
    { id: "fitur", target: "#fitur" },
    { id: "caraKerja", target: "#caraKerja" },
    { id: "formAnalisis", target: "#formAnalisis" },
  ];

  function updateNavbarScrollSpy() {
    const scrollPosition = window.scrollY || window.pageYOffset;
    const windowHeight = window.innerHeight;
    const documentHeight = document.documentElement.scrollHeight;

    // Jika sudah mendekati bagian bawah halaman (form/hasil/tips), pastikan 'Analisis' aktif
    if (windowHeight + scrollPosition >= documentHeight - 100) {
      setActiveNavLink("#formAnalisis");
      return;
    }

    let currentTarget = "#hero";
    navSections.forEach(({ id, target }) => {
      const section = document.getElementById(id);
      if (section) {
        const sectionTop = section.offsetTop - 140;
        if (scrollPosition >= sectionTop) {
          currentTarget = target;
        }
      }
    });

    setActiveNavLink(currentTarget);
  }

  window.addEventListener("scroll", updateNavbarScrollSpy, { passive: true });
  updateNavbarScrollSpy();

  // ==========================================
  // 5. SUBMIT FORM -> TAMPILKAN HASIL INLINE
  //    (POST /api/analyze, render ke #hasilInferensi tanpa pindah halaman)
  // ==========================================
  const sleepForm = document.getElementById("sleepForm");
  const hasilSection = document.getElementById("hasilInferensi");
  const formErrors = document.getElementById("formErrors");

  function setChips(containerId, active) {
    document.querySelectorAll(`#${containerId} [data-chip]`).forEach((chip) => {
      const match = chip.dataset.chip === active;
      chip.className = match
        ? "px-2.5 py-1 rounded-full bg-teal-500 text-white text-xs font-semibold border border-teal-500"
        : "px-2.5 py-1 rounded-full bg-white text-slate-500 text-xs font-semibold border border-slate-200";
    });
  }

  function renderStats(items) {
    const box = document.getElementById("inlineStats");
    if (!box) return;
    box.innerHTML = "";
    (items || []).forEach((item) => {
      const card = document.createElement("div");
      card.className = "p-3.5 bg-white rounded-lg border border-slate-200 flex flex-col gap-1";
      const label = document.createElement("span");
      label.className = "text-slate-400 text-xs leading-4";
      label.textContent = item.label;
      const value = document.createElement("p");
      value.className = "text-xs leading-4 font-['JetBrains_Mono']";
      const number = document.createElement("span");
      number.className = "text-slate-800 font-semibold";
      number.textContent = `${item.nilai} `;
      const hint = document.createElement("span");
      hint.className = item.ok ? "text-teal-700 font-semibold" : "text-amber-700 font-semibold";
      hint.textContent = `(${item.catatan})`;
      value.append(number, hint);
      card.append(label, value);
      box.appendChild(card);
    });
  }

  function renderHasil(data) {
    document.getElementById("prodLabel").textContent = data.produktivitas_label;
    const prodConf = Number(data.produktivitas_confidence) || 0;
    document.getElementById("prodConfText").textContent = `${prodConf.toFixed(1)}%`;
    document.getElementById("prodBar").style.width = `${Math.min(100, prodConf)}%`;
    setChips("prodChips", data.produktivitas_label);

    document.getElementById("insomniaLabel").textContent = data.insomnia_label;
    const insConf = Number(data.insomnia_confidence) || 0;
    document.getElementById("insomniaConfText").textContent = `${insConf.toFixed(1)}%`;
    document.getElementById("insomniaBar").style.width = `${Math.min(100, insConf)}%`;
    setChips("insomniaChips", data.insomnia_label);

    document.getElementById("insomniaExplain").textContent = data.insomnia_penjelasan || "";
    document.getElementById("unifiedAnalysis").textContent = data.analisis_terpadu || "";
    renderStats(data.ringkasan_input);

    hasilSection.classList.remove("hidden");
    hasilSection.scrollIntoView({ behavior: "smooth", block: "start" });
  }

  if (sleepForm && hasilSection) {
    sleepForm.addEventListener("submit", async (e) => {
      e.preventDefault();
      const tombol = document.getElementById("btnSubmitAnalisis");

      if (formErrors) {
        formErrors.classList.add("hidden");
        formErrors.textContent = "";
      }
      if (tombol) {
        tombol.disabled = true;
        tombol.classList.add("opacity-60", "cursor-wait");
      }

      try {
        const resp = await fetch("/api/analyze", { method: "POST", body: new FormData(sleepForm) });
        const data = await resp.json();

        if (!data.ok) {
          if (formErrors) {
            const pesan = Object.values(data.errors || {}).join(" ");
            formErrors.textContent = pesan || "Input belum valid. Periksa kembali form.";
            formErrors.classList.remove("hidden");
            formErrors.scrollIntoView({ behavior: "smooth", block: "center" });
          }
          return;
        }

        renderHasil(data);
      } catch (err) {
        if (formErrors) {
          formErrors.textContent = "Gagal menghubungi server. Coba lagi.";
          formErrors.classList.remove("hidden");
        }
      } finally {
        if (tombol) {
          tombol.disabled = false;
          tombol.classList.remove("opacity-60", "cursor-wait");
        }
      }
    });
  }
});
