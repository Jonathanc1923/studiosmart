const state = {
  publicInfo: null,
  user: null,
  files: [],
  selectedThemeId: "hoja-familiar-estudio",
  selectedQuality: "normal",
  landingCategory: "todos",
  studioCategory: "todos",
  isGenerating: false,
  timerHandle: null,
  myPhotos: [],
  currentPhoto: null,
};

const els = {
  brandHomeLink: document.getElementById("brandHomeLink"),
  publicNavLinks: document.getElementById("publicNavLinks"),
  navLoginBtn: document.getElementById("navLoginBtn"),
  navCreditsPill: document.getElementById("navCreditsPill"),
  navCreditsText: document.getElementById("navCreditsText"),
  navStudioBtn: document.getElementById("navStudioBtn"),
  navLogoutBtn: document.getElementById("navLogoutBtn"),
  landingView: document.getElementById("landingView"),
  studioView: document.getElementById("studioView"),
  heroStartBtn: document.getElementById("heroStartBtn"),
  landingCategoryTabs: document.getElementById("landingCategoryTabs"),
  landingThemeSearch: document.getElementById("landingThemeSearch"),
  landingThemesGrid: document.getElementById("landingThemesGrid"),
  loginForm: document.getElementById("loginForm"),
  loginUsername: document.getElementById("loginUsername"),
  loginPassword: document.getElementById("loginPassword"),
  loginSubmitBtn: document.getElementById("loginSubmitBtn"),
  loginError: document.getElementById("loginError"),
  landingWhatsappBtn: document.getElementById("landingWhatsappBtn"),
  footerWhatsappLink: document.getElementById("footerWhatsappLink"),

  welcomeUserTitle: document.getElementById("welcomeUserTitle"),
  welcomeCreditsSub: document.getElementById("welcomeCreditsSub"),
  myPhotosCount: document.getElementById("myPhotosCount"),
  trialBanner: document.getElementById("trialBanner"),
  trialWhatsappBtn: document.getElementById("trialWhatsappBtn"),
  outOfCreditsBanner: document.getElementById("outOfCreditsBanner"),
  outOfCreditsTitle: document.getElementById("outOfCreditsTitle"),
  outOfCreditsText: document.getElementById("outOfCreditsText"),
  studioWhatsappBtn: document.getElementById("studioWhatsappBtn"),
  tabCreate: document.getElementById("tabCreate"),
  tabPhotos: document.getElementById("tabPhotos"),

  dropzone: document.getElementById("dropzone"),
  selfieInput: document.getElementById("selfieInput"),
  selfieBar: document.getElementById("selfieBar"),
  selfieCountText: document.getElementById("selfieCountText"),
  addMoreSelfiesBtn: document.getElementById("addMoreSelfiesBtn"),
  clearSelfiesBtn: document.getElementById("clearSelfiesBtn"),
  selfieGrid: document.getElementById("selfieGrid"),

  selectedThemeImg: document.getElementById("selectedThemeImg"),
  selectedThemeName: document.getElementById("selectedThemeName"),
  selectedThemeDesc: document.getElementById("selectedThemeDesc"),
  studioCategoryTabs: document.getElementById("studioCategoryTabs"),
  studioThemeSearch: document.getElementById("studioThemeSearch"),
  studioThemesGrid: document.getElementById("studioThemesGrid"),

  qualityGrid: document.getElementById("qualityGrid"),
  highQualityOption: document.getElementById("highQualityOption"),
  highQualityBadge: document.getElementById("highQualityBadge"),
  highQualityDesc: document.getElementById("highQualityDesc"),
  highQualityTip: document.getElementById("highQualityTip"),
  switchToHighBtn: document.getElementById("switchToHighBtn"),
  aspectSelect: document.getElementById("aspectSelect"),
  generateError: document.getElementById("generateError"),
  generateBtn: document.getElementById("generateBtn"),

  resultSubtitle: document.getElementById("resultSubtitle"),
  resultActions: document.getElementById("resultActions"),
  zoomResultBtn: document.getElementById("zoomResultBtn"),
  downloadResultBtn: document.getElementById("downloadResultBtn"),
  upgradeResultWaBtn: document.getElementById("upgradeResultWaBtn"),
  sampleUpgradeCard: document.getElementById("sampleUpgradeCard"),
  sampleUpgradeWaBtn: document.getElementById("sampleUpgradeWaBtn"),
  emptyStage: document.getElementById("emptyStage"),
  loadingStage: document.getElementById("loadingStage"),
  loadingNote: document.getElementById("loadingNote"),
  loadingTimer: document.getElementById("loadingTimer"),
  progressTrack: document.getElementById("progressTrack"),
  progressFill: document.getElementById("progressFill"),
  progressPercent: document.getElementById("progressPercent"),
  resultImgWrap: document.getElementById("resultImgWrap"),
  resultImg: document.getElementById("resultImg"),
  resultMetaChips: document.getElementById("resultMetaChips"),

  myPhotosGrid: document.getElementById("myPhotosGrid"),
  refreshMyPhotosBtn: document.getElementById("refreshMyPhotosBtn"),

  lightbox: document.getElementById("lightbox"),
  lightboxClose: document.getElementById("lightboxClose"),
  lightboxMedia: document.getElementById("lightboxMedia"),
  lightboxImg: document.getElementById("lightboxImg"),
  lightboxCaption: document.getElementById("lightboxCaption"),
  lightboxDownload: document.getElementById("lightboxDownload"),
  lightboxWhatsappBtn: document.getElementById("lightboxWhatsappBtn"),
  lightboxSampleInvite: document.getElementById("lightboxSampleInvite"),
};

function buildWhatsappUrl(customMessage) {
  const contact = state.publicInfo?.contact || {};
  const digits = contact.whatsapp_digits || "";
  const msg = encodeURIComponent(
    customMessage || contact.whatsapp_message || "Hola StudioSmart, deseo adquirir más créditos."
  );
  if (digits) {
    return `https://wa.me/${digits}?text=${msg}`;
  }
  return `https://api.whatsapp.com/send?text=${msg}`;
}

function getTierCost(tierId) {
  const tiers = state.publicInfo?.quality_tiers || [];
  const found = tiers.find((t) => t.id === tierId);
  return found ? found.cost : tierId === "alta" ? 5 : 1;
}

function getThemeById(themeId) {
  const list = state.publicInfo?.themes || [];
  return list.find((t) => t.id === themeId) || list[0] || null;
}

function updateWhatsappLinks() {
  const url = buildWhatsappUrl();
  const upgradeUrl = buildWhatsappUrl(
    "Hola StudioSmart, acabo de ver mi muestra gratis y quiero adquirir el paquete completo de sesiones familiares sin marca de agua."
  );
  els.landingWhatsappBtn.href = url;
  els.studioWhatsappBtn.href = url;
  els.footerWhatsappLink.href = url;
  if (els.trialWhatsappBtn) els.trialWhatsappBtn.href = upgradeUrl;
  if (els.upgradeResultWaBtn) els.upgradeResultWaBtn.href = upgradeUrl;
  if (els.sampleUpgradeWaBtn) els.sampleUpgradeWaBtn.href = upgradeUrl;
  if (els.lightboxWhatsappBtn) els.lightboxWhatsappBtn.href = upgradeUrl;
}

function formatDate(iso) {
  try {
    return new Date(iso).toLocaleString("es-ES", {
      day: "2-digit",
      month: "short",
      year: "numeric",
      hour: "2-digit",
      minute: "2-digit",
    });
  } catch {
    return "";
  }
}

// ---------------------------------------------------------------------------
// Vistas y navegación
// ---------------------------------------------------------------------------

function showLandingView() {
  els.landingView.hidden = false;
  els.studioView.hidden = true;
  els.publicNavLinks.hidden = false;
  window.scrollTo({ top: 0, behavior: "smooth" });
}

function showStudioView(activeTab = "create") {
  if (!state.user) {
    showLandingView();
    return;
  }
  els.landingView.hidden = true;
  els.studioView.hidden = false;
  els.publicNavLinks.hidden = true;
  switchStudioTab(activeTab);
  window.scrollTo({ top: 0, behavior: "smooth" });
}

function switchStudioTab(tabName) {
  if (tabName === "landing") {
    showLandingView();
    return;
  }
  document.querySelectorAll(".studio-tab").forEach((btn) => {
    btn.classList.toggle("active", btn.dataset.tab === tabName);
  });
  els.tabCreate.hidden = tabName !== "create";
  els.tabPhotos.hidden = tabName !== "photos";
  if (tabName === "photos") {
    loadMyPhotos();
  }
}

function syncAuthUI() {
  const loggedIn = Boolean(state.user);
  els.navLoginBtn.hidden = loggedIn;
  els.navCreditsPill.hidden = !loggedIn;
  els.navStudioBtn.hidden = !loggedIn;
  els.navLogoutBtn.hidden = !loggedIn;

  if (loggedIn) {
    const isTrial = Boolean(state.user.is_trial);
    const credits = state.user.credits;
    const maxCredits = state.user.max_credits || 100;

    if (isTrial && state.selectedQuality !== "normal") {
      state.selectedQuality = "normal";
      els.qualityGrid.querySelectorAll(".quality-option").forEach((b) => {
        b.classList.toggle("selected", b.dataset.quality === "normal");
      });
    }

    if (els.highQualityOption) {
      els.highQualityOption.disabled = isTrial;
      els.highQualityOption.classList.toggle("locked", isTrial);
    }
    if (els.highQualityBadge) {
      els.highQualityBadge.textContent = isTrial ? "Solo cuenta completa" : "5 créditos";
    }
    if (els.highQualityDesc) {
      els.highQualityDesc.textContent = isTrial
        ? "Tu muestra gratis incluye 1 fotografía en Calidad Normal."
        : "Mayor nitidez y detalle superior para conservar o imprimir.";
    }
    if (els.trialBanner) {
      els.trialBanner.hidden = !(isTrial && credits > 0);
    }

    const cost = getTierCost(state.selectedQuality);

    els.navCreditsText.textContent = isTrial
      ? credits > 0
        ? "Muestra gratis (1 foto)"
        : "Muestra usada"
      : `${credits} ${credits === 1 ? "crédito" : "créditos"}`;
    els.navCreditsPill.classList.toggle("empty", credits <= 0);
    els.welcomeUserTitle.textContent = `Hola, ${state.user.full_name}`;
    els.welcomeCreditsSub.textContent = isTrial
      ? credits > 0
        ? "Muestra gratis activa: puedes crear 1 sesión familiar en Calidad Normal."
        : "Ya utilizaste tu muestra gratis. Escríbenos por WhatsApp para obtener tu paquete completo."
      : `Saldo actual: ${credits} de ${maxCredits} créditos disponibles.`;
    els.heroStartBtn.textContent = "Ir a Mi Estudio";
    els.heroStartBtn.href = "#";

    if (credits <= 0) {
      els.outOfCreditsBanner.hidden = false;
      els.outOfCreditsTitle.textContent = isTrial
        ? "¡Ya usaste tu muestra gratis!"
        : "Se agotaron tus créditos";
      els.outOfCreditsText.textContent = isTrial
        ? "¿Te gustó el resultado? Comunícate con nosotros por WhatsApp para activar tu paquete completo de fotos familiares."
        : "Comunícate con nosotros por WhatsApp para comprar más créditos y seguir creando tus sesiones fotográficas.";
    } else if (credits < cost) {
      els.outOfCreditsBanner.hidden = false;
      els.outOfCreditsTitle.textContent = `Te quedan ${credits} ${credits === 1 ? "crédito" : "créditos"}`;
      els.outOfCreditsText.textContent =
        `Calidad Alta requiere ${cost} créditos. Puedes elegir Calidad Normal (1 crédito) o comunicarte por WhatsApp para adquirir más créditos.`;
    } else {
      els.outOfCreditsBanner.hidden = true;
    }
  } else {
    els.heroStartBtn.textContent = "Entrar a mi cuenta";
    els.heroStartBtn.href = "#acceso";
  }

  updateGenerateButton();
}

// ---------------------------------------------------------------------------
// Catálogo de temáticas (Landing + Estudio)
// ---------------------------------------------------------------------------

function renderCategoryTabs(container, activeCat, onSelect) {
  container.innerHTML = "";
  const categories = state.publicInfo?.categories || [];
  for (const cat of categories) {
    const btn = document.createElement("button");
    btn.type = "button";
    btn.className = "cat-pill" + (cat.id === activeCat ? " active" : "");
    btn.textContent = cat.label;
    btn.addEventListener("click", () => onSelect(cat.id));
    container.appendChild(btn);
  }
}

function filterThemes(categoryId, query) {
  const themes = state.publicInfo?.themes || [];
  const q = (query || "").trim().toLowerCase();
  return themes.filter((t) => {
    const matchCat = categoryId === "todos" || t.category === categoryId;
    const matchText =
      !q ||
      t.name.toLowerCase().includes(q) ||
      t.description.toLowerCase().includes(q);
    return matchCat && matchText;
  });
}

function renderLandingThemes() {
  renderCategoryTabs(els.landingCategoryTabs, state.landingCategory, (catId) => {
    state.landingCategory = catId;
    renderLandingThemes();
  });

  const filtered = filterThemes(state.landingCategory, els.landingThemeSearch.value);
  els.landingThemesGrid.innerHTML = "";

  if (!filtered.length) {
    els.landingThemesGrid.innerHTML = `<p class="muted">No encontramos temáticas con ese criterio.</p>`;
    return;
  }

  for (const theme of filtered) {
    const card = document.createElement("button");
    card.type = "button";
    card.className = "theme-card";
    card.innerHTML = `
      <img src="${theme.preview}" alt="${theme.name}" loading="lazy" />
      <div class="theme-card-body">
        <div class="theme-card-name">${theme.name}</div>
        <div class="theme-card-desc">${theme.description}</div>
      </div>
    `;
    card.addEventListener("click", () => {
      selectTheme(theme.id);
      if (state.user) {
        showStudioView("create");
      } else {
        document.getElementById("acceso").scrollIntoView({ behavior: "smooth" });
      }
    });
    els.landingThemesGrid.appendChild(card);
  }
}

function selectTheme(themeId) {
  const theme = getThemeById(themeId);
  if (!theme) return;
  state.selectedThemeId = theme.id;
  els.selectedThemeImg.src = theme.preview;
  els.selectedThemeName.textContent = theme.name;
  els.selectedThemeDesc.textContent = theme.description;
  renderStudioThemes();
}

function renderStudioThemes() {
  renderCategoryTabs(els.studioCategoryTabs, state.studioCategory, (catId) => {
    state.studioCategory = catId;
    renderStudioThemes();
  });

  const filtered = filterThemes(state.studioCategory, els.studioThemeSearch.value);
  els.studioThemesGrid.innerHTML = "";

  if (!filtered.length) {
    els.studioThemesGrid.innerHTML = `<p class="muted">Sin coincidencias.</p>`;
    return;
  }

  for (const theme of filtered) {
    const card = document.createElement("button");
    card.type = "button";
    card.className = "theme-card" + (theme.id === state.selectedThemeId ? " selected" : "");
    card.innerHTML = `
      <img src="${theme.preview}" alt="${theme.name}" loading="lazy" />
      <div class="theme-card-body">
        <div class="theme-card-name">${theme.name}</div>
      </div>
    `;
    card.addEventListener("click", () => selectTheme(theme.id));
    els.studioThemesGrid.appendChild(card);
  }
}

// ---------------------------------------------------------------------------
// Gestión de selfies
// ---------------------------------------------------------------------------

function showGenError(msg) {
  els.generateError.textContent = msg;
  els.generateError.hidden = false;
}

function clearGenError() {
  els.generateError.hidden = true;
  els.generateError.textContent = "";
}

function renderSelfies() {
  els.selfieGrid.innerHTML = "";
  const count = state.files.length;
  els.selfieBar.hidden = count === 0;
  els.selfieCountText.textContent = `${count} ${count === 1 ? "integrante seleccionado" : "integrantes seleccionados"} (todos aparecerán juntos en cada foto)`;

  state.files.forEach((entry, idx) => {
    const box = document.createElement("div");
    box.className = "selfie-item";

    const img = document.createElement("img");
    img.src = entry.previewUrl;
    img.alt = entry.file.name;

    const badge = document.createElement("span");
    badge.className = "selfie-index";
    badge.textContent = `#${idx + 1}`;

    const rm = document.createElement("button");
    rm.type = "button";
    rm.className = "selfie-remove";
    rm.textContent = "✕";
    rm.addEventListener("click", () => {
      URL.revokeObjectURL(entry.previewUrl);
      state.files.splice(idx, 1);
      renderSelfies();
    });

    box.append(img, badge, rm);
    els.selfieGrid.appendChild(box);
  });

  updateGenerateButton();
}

function addSelfieFiles(fileList) {
  clearGenError();
  const maxFiles = state.publicInfo?.max_selfies || 7;
  const incoming = Array.from(fileList || []).filter((f) => f.type.startsWith("image/"));
  if (!incoming.length) {
    showGenError("Por favor selecciona archivos de imagen válidos (JPG, PNG o WEBP).");
    return;
  }

  for (const file of incoming) {
    if (state.files.length >= maxFiles) {
      showGenError(`Puedes subir un máximo de ${maxFiles} selfies por sesión.`);
      break;
    }
    state.files.push({
      file,
      previewUrl: URL.createObjectURL(file),
    });
  }
  renderSelfies();
}

function selectQualityTier(tierId) {
  if (state.user?.is_trial && tierId !== "normal") {
    return;
  }
  state.selectedQuality = tierId;
  els.qualityGrid.querySelectorAll(".quality-option").forEach((b) => {
    b.classList.toggle("selected", b.dataset.quality === tierId);
  });
  syncAuthUI();
}

function updateGenerateButton() {
  const cost = getTierCost(state.selectedQuality);
  const credits = state.user ? state.user.credits : 0;
  const notEnough = credits < cost;
  const isTrial = Boolean(state.user?.is_trial);

  if (els.highQualityTip) {
    els.highQualityTip.hidden = !(
      !isTrial && state.files.length >= 4 && state.selectedQuality === "normal"
    );
  }

  els.generateBtn.disabled = state.isGenerating || state.files.length === 0 || notEnough;

  if (state.isGenerating) {
    els.generateBtn.textContent = "Creando tu sesión fotográfica…";
  } else if (notEnough) {
    els.generateBtn.textContent = "Créditos insuficientes — Recargar por WhatsApp";
  } else if (state.files.length === 0) {
    els.generateBtn.textContent = "Sube las selfies para comenzar";
  } else {
    const label = state.selectedQuality === "alta" ? "Calidad Alta" : "Calidad Normal";
    els.generateBtn.textContent = `Crear sesión familiar · ${label} (${cost} ${cost === 1 ? "crédito" : "créditos"})`;
  }
}

// ---------------------------------------------------------------------------
// Generación y Galería Personal
// ---------------------------------------------------------------------------

function openLightbox(imageUrl, downloadUrl, caption, isWatermarked = false) {
  els.lightboxImg.src = imageUrl;
  els.lightboxCaption.textContent = caption;

  const canDownload = Boolean(downloadUrl) && !isWatermarked;
  els.lightboxDownload.hidden = !canDownload;
  if (canDownload) {
    els.lightboxDownload.href = downloadUrl;
  } else {
    els.lightboxDownload.removeAttribute("href");
  }

  if (els.lightboxWhatsappBtn) {
    els.lightboxWhatsappBtn.hidden = !isWatermarked;
  }
  if (els.lightboxSampleInvite) {
    els.lightboxSampleInvite.hidden = !isWatermarked;
  }
  if (els.lightboxMedia) {
    els.lightboxMedia.classList.toggle("protected-media", Boolean(isWatermarked));
  }

  els.lightbox.hidden = false;
}

function closeLightbox() {
  els.lightbox.hidden = true;
  els.lightboxImg.src = "";
}

function displayGeneratedPhoto(photo) {
  state.currentPhoto = photo;
  const isWm = Boolean(photo.is_watermarked || !photo.downloadable);

  els.emptyStage.hidden = true;
  els.loadingStage.hidden = true;
  els.resultImgWrap.hidden = false;
  els.resultActions.hidden = false;
  els.resultMetaChips.hidden = false;

  els.resultImgWrap.classList.toggle("protected-media", isWm);
  els.resultImg.src = photo.image_url;

  els.downloadResultBtn.hidden = isWm;
  if (!isWm && photo.download_url) {
    els.downloadResultBtn.href = photo.download_url;
  } else {
    els.downloadResultBtn.removeAttribute("href");
  }

  if (els.upgradeResultWaBtn) els.upgradeResultWaBtn.hidden = !isWm;
  if (els.sampleUpgradeCard) els.sampleUpgradeCard.hidden = !isWm;

  els.resultSubtitle.textContent = isWm
    ? `${photo.theme_name} · Vista previa de muestra con marca de agua`
    : `${photo.theme_name} · ${photo.quality_label}`;

  const chips = [
    `Temática: ${photo.theme_name}`,
    photo.quality_label,
    `${photo.selfie_count} ${photo.selfie_count === 1 ? "integrante" : "integrantes"} juntos`,
    isWm ? "Muestra con marca de agua (no descargable)" : `Créditos usados: ${photo.credits_spent}`,
  ];
  els.resultMetaChips.innerHTML = chips.map((c) => `<span class="chip">${c}</span>`).join("");
}

async function handleGenerate() {
  if (!state.user || state.isGenerating || !state.files.length) return;
  clearGenError();

  const cost = getTierCost(state.selectedQuality);
  if (state.user.credits < cost) {
    showGenError("No tienes créditos suficientes. Comunícate por WhatsApp para adquirir más créditos.");
    syncAuthUI();
    return;
  }

  state.isGenerating = true;
  updateGenerateButton();

  const theme = getThemeById(state.selectedThemeId);
  els.emptyStage.hidden = true;
  els.resultImgWrap.hidden = true;
  els.resultActions.hidden = true;
  els.resultMetaChips.hidden = true;
  els.loadingStage.hidden = false;
  els.loadingNote.textContent = `Creando tu sesión familiar "${theme?.name || ""}" con ${state.files.length} ${
    state.files.length === 1 ? "integrante" : "integrantes"
  } juntos en cada fotografía…`;

  const ESTIMATED_SECONDS = 60;
  const startedAt = performance.now();

  function setProgress(pct, label) {
    const clamped = Math.max(0, Math.min(100, Math.round(pct)));
    els.progressFill.style.width = `${clamped}%`;
    els.progressTrack.setAttribute("aria-valuenow", String(clamped));
    els.progressPercent.textContent = `${clamped}%`;
    els.loadingTimer.textContent = label;
  }

  setProgress(2, `Faltan aprox. ${ESTIMATED_SECONDS} s`);
  state.timerHandle = setInterval(() => {
    const elapsed = (performance.now() - startedAt) / 1000;
    const remaining = Math.max(0, Math.ceil(ESTIMATED_SECONDS - elapsed));
    if (elapsed < ESTIMATED_SECONDS) {
      const pct = 2 + (elapsed / ESTIMATED_SECONDS) * 93;
      setProgress(pct, `Faltan aprox. ${remaining} s`);
    } else {
      setProgress(96, "Finalizando últimos detalles…");
    }
  }, 150);

  const fd = new FormData();
  for (const entry of state.files) {
    fd.append("files", entry.file);
  }
  fd.append("theme_id", state.selectedThemeId);
  fd.append("quality_tier", state.selectedQuality);
  fd.append("aspect_ratio", els.aspectSelect.value);

  try {
    const resp = await fetch("/api/generate", {
      method: "POST",
      body: fd,
    });
    const data = await resp.json();

    if (resp.status === 401 || resp.status === 403) {
      state.user = null;
      syncAuthUI();
      showLandingView();
      els.loginError.textContent = data.detail || "Tu sesión expiró. Inicia sesión nuevamente.";
      els.loginError.hidden = false;
      return;
    }

    if (!resp.ok) {
      throw new Error(data.detail || "No pudimos completar tu sesión en este momento. (Código: ERR-GEN-05)");
    }

    clearInterval(state.timerHandle);
    setProgress(100, "¡Sesión lista!");
    await new Promise((r) => setTimeout(r, 220));

    state.user.credits = data.credits;
    syncAuthUI();
    displayGeneratedPhoto(data.photo);
    loadMyPhotos();
  } catch (err) {
    els.loadingStage.hidden = true;
    if (state.currentPhoto) {
      els.resultImgWrap.hidden = false;
      els.resultActions.hidden = false;
      els.resultMetaChips.hidden = false;
    } else {
      els.emptyStage.hidden = false;
    }
    showGenError(err.message || "Ocurrió un inconveniente al crear tu sesión. (Código: ERR-GEN-05)");
    await refreshSession();
  } finally {
    clearInterval(state.timerHandle);
    state.isGenerating = false;
    updateGenerateButton();
  }
}

async function loadMyPhotos() {
  if (!state.user) return;
  try {
    const resp = await fetch("/api/my/photos");
    if (resp.status === 401) {
      state.user = null;
      syncAuthUI();
      showLandingView();
      return;
    }
    const data = await resp.json();
    state.user.credits = data.credits;
    state.myPhotos = data.photos || [];
    els.myPhotosCount.textContent = String(state.myPhotos.length);
    syncAuthUI();

    els.myPhotosGrid.innerHTML = "";
    if (!state.myPhotos.length) {
      els.myPhotosGrid.innerHTML = `<p class="muted">Todavía no has creado ninguna sesión fotográfica. ¡Crea la primera en la pestaña "Crear Sesión"!</p>`;
      return;
    }

    for (const photo of state.myPhotos) {
      const isWm = Boolean(photo.is_watermarked || !photo.downloadable);
      const upgradeUrl = buildWhatsappUrl(
        "Hola StudioSmart, ya vi mi muestra gratis y quiero adquirir el paquete completo de sesiones familiares sin marca de agua."
      );
      const card = document.createElement("article");
      card.className = "photo-card";
      card.innerHTML = `
        <div class="photo-thumb ${isWm ? "protected-media" : ""}">
          <img src="${photo.image_url}" alt="${photo.theme_name}" loading="lazy" draggable="false" />
        </div>
        <div class="photo-body">
          <div class="photo-title">${photo.theme_name}</div>
          <div class="photo-meta">
            <span>${photo.quality_label} · ${photo.selfie_count} ${photo.selfie_count === 1 ? "integrante" : "integrantes"}</span>
            <span>${formatDate(photo.created_at)}</span>
          </div>
          ${
            isWm
              ? `<p class="muted" style="font-size:0.78rem; color:#7c4a00; background:var(--gold-soft); padding:7px 9px; border-radius:8px;">Vista previa con marca de agua (no descargable). Escríbenos por WhatsApp para obtener el paquete completo.</p>`
              : ""
          }
          <div class="photo-actions">
            <button type="button" class="btn btn-outline btn-sm" data-zoom>Ver grande</button>
            ${
              isWm
                ? `<a class="btn btn-whatsapp btn-sm" href="${upgradeUrl}" target="_blank" rel="noopener noreferrer">💬 Comprar paquete</a>`
                : `<a class="btn btn-primary btn-sm" href="${photo.download_url}" download>Descargar</a>`
            }
          </div>
        </div>
      `;
      const caption = `${photo.theme_name} · ${photo.quality_label} · ${formatDate(photo.created_at)}`;
      const thumbEl = card.querySelector(".photo-thumb");
      thumbEl.addEventListener("click", () => {
        openLightbox(photo.image_url, photo.download_url, caption, isWm);
      });
      if (isWm) {
        thumbEl.addEventListener("contextmenu", (e) => e.preventDefault());
      }
      card.querySelector("[data-zoom]").addEventListener("click", () => {
        openLightbox(photo.image_url, photo.download_url, caption, isWm);
      });
      els.myPhotosGrid.appendChild(card);
    }
  } catch {
    els.myPhotosGrid.innerHTML = `<p class="muted">No se pudo cargar tu galería.</p>`;
  }
}

// ---------------------------------------------------------------------------
// Autenticación
// ---------------------------------------------------------------------------

async function refreshSession() {
  try {
    const resp = await fetch("/api/auth/me");
    const data = await resp.json();
    state.user = data.authenticated ? data.user : null;
    syncAuthUI();
  } catch {
    state.user = null;
    syncAuthUI();
  }
}

async function handleLoginSubmit(e) {
  e.preventDefault();
  els.loginError.hidden = true;
  els.loginSubmitBtn.disabled = true;
  els.loginSubmitBtn.textContent = "Verificando…";

  try {
    const resp = await fetch("/api/auth/login", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        username: els.loginUsername.value.trim(),
        password: els.loginPassword.value,
      }),
    });
    const data = await resp.json();
    if (!resp.ok) {
      throw new Error(data.detail || "No se pudo iniciar sesión.");
    }

    state.user = data.user;
    els.loginPassword.value = "";
    syncAuthUI();
    await loadMyPhotos();
    showStudioView("create");
  } catch (err) {
    els.loginError.textContent = err.message;
    els.loginError.hidden = false;
  } finally {
    els.loginSubmitBtn.disabled = false;
    els.loginSubmitBtn.textContent = "Ingresar a StudioSmart";
  }
}

async function handleLogout() {
  await fetch("/api/auth/logout", { method: "POST" });
  state.user = null;
  state.myPhotos = [];
  state.currentPhoto = null;
  syncAuthUI();
  showLandingView();
}

// ---------------------------------------------------------------------------
// Inicialización y eventos
// ---------------------------------------------------------------------------

async function init() {
  const resp = await fetch("/api/public/info");
  state.publicInfo = await resp.json();
  state.selectedThemeId = state.publicInfo.default_theme_id || "hoja-familiar-estudio";

  updateWhatsappLinks();
  renderLandingThemes();
  selectTheme(state.selectedThemeId);

  await refreshSession();
  if (state.user) {
    await loadMyPhotos();
    showStudioView("create");
  } else {
    showLandingView();
  }
}

els.brandHomeLink.addEventListener("click", (e) => {
  e.preventDefault();
  showLandingView();
});

els.heroStartBtn.addEventListener("click", (e) => {
  if (state.user) {
    e.preventDefault();
    showStudioView("create");
  }
});

els.navStudioBtn.addEventListener("click", () => showStudioView("create"));
els.navLogoutBtn.addEventListener("click", handleLogout);
els.loginForm.addEventListener("submit", handleLoginSubmit);

document.querySelectorAll(".studio-tab").forEach((btn) => {
  btn.addEventListener("click", () => switchStudioTab(btn.dataset.tab));
});

els.landingThemeSearch.addEventListener("input", renderLandingThemes);
els.studioThemeSearch.addEventListener("input", renderStudioThemes);

els.dropzone.addEventListener("click", () => els.selfieInput.click());
els.dropzone.addEventListener("keydown", (e) => {
  if (e.key === "Enter" || e.key === " ") {
    e.preventDefault();
    els.selfieInput.click();
  }
});
els.addMoreSelfiesBtn.addEventListener("click", () => els.selfieInput.click());
els.selfieInput.addEventListener("change", (e) => {
  addSelfieFiles(e.target.files);
  els.selfieInput.value = "";
});

["dragenter", "dragover"].forEach((ev) => {
  els.dropzone.addEventListener(ev, (e) => {
    e.preventDefault();
    els.dropzone.classList.add("dragover");
  });
});
["dragleave", "drop"].forEach((ev) => {
  els.dropzone.addEventListener(ev, (e) => {
    e.preventDefault();
    els.dropzone.classList.remove("dragover");
  });
});
els.dropzone.addEventListener("drop", (e) => addSelfieFiles(e.dataTransfer.files));

els.clearSelfiesBtn.addEventListener("click", () => {
  state.files.forEach((f) => URL.revokeObjectURL(f.previewUrl));
  state.files = [];
  renderSelfies();
});

els.qualityGrid.querySelectorAll(".quality-option").forEach((btn) => {
  btn.addEventListener("click", () => selectQualityTier(btn.dataset.quality));
});

if (els.switchToHighBtn) {
  els.switchToHighBtn.addEventListener("click", () => selectQualityTier("alta"));
}

els.generateBtn.addEventListener("click", handleGenerate);
els.refreshMyPhotosBtn.addEventListener("click", loadMyPhotos);

els.resultImgWrap.addEventListener("click", () => {
  if (!state.currentPhoto) return;
  const isWm = Boolean(state.currentPhoto.is_watermarked || !state.currentPhoto.downloadable);
  openLightbox(
    state.currentPhoto.image_url,
    state.currentPhoto.download_url,
    `${state.currentPhoto.theme_name} · ${state.currentPhoto.quality_label}`,
    isWm
  );
});
els.resultImgWrap.addEventListener("contextmenu", (e) => {
  if (state.currentPhoto && (state.currentPhoto.is_watermarked || !state.currentPhoto.downloadable)) {
    e.preventDefault();
  }
});
if (els.lightboxMedia) {
  els.lightboxMedia.addEventListener("contextmenu", (e) => {
    if (els.lightboxMedia.classList.contains("protected-media")) {
      e.preventDefault();
    }
  });
}
els.zoomResultBtn.addEventListener("click", () => els.resultImgWrap.click());
els.lightboxClose.addEventListener("click", closeLightbox);
els.lightbox.addEventListener("click", (e) => {
  if (e.target === els.lightbox) closeLightbox();
});
document.addEventListener("keydown", (e) => {
  if (e.key === "Escape" && !els.lightbox.hidden) closeLightbox();
});

init();
