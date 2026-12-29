const adminState = {
  authenticated: false,
  users: [],
  maxCredits: 100,
};

const els = {
  adminLogoutBtn: document.getElementById("adminLogoutBtn"),
  adminLoginView: document.getElementById("adminLoginView"),
  adminDashboardView: document.getElementById("adminDashboardView"),
  adminLoginForm: document.getElementById("adminLoginForm"),
  adminPasswordInput: document.getElementById("adminPasswordInput"),
  adminLoginSubmit: document.getElementById("adminLoginSubmit"),
  adminLoginError: document.getElementById("adminLoginError"),
  refreshDashboardBtn: document.getElementById("refreshDashboardBtn"),
  adminToast: document.getElementById("adminToast"),
  adminError: document.getElementById("adminError"),

  kpiUsers: document.getElementById("kpiUsers"),
  kpiActive: document.getElementById("kpiActive"),
  kpiCredits: document.getElementById("kpiCredits"),
  kpiPhotos: document.getElementById("kpiPhotos"),
  kpiKeys: document.getElementById("kpiKeys"),
  kpiErrors: document.getElementById("kpiErrors"),

  createTrialForm: document.getElementById("createTrialForm"),
  trialFullName: document.getElementById("trialFullName"),
  createTrialBtn: document.getElementById("createTrialBtn"),
  trialResultBox: document.getElementById("trialResultBox"),
  trialOutUser: document.getElementById("trialOutUser"),
  trialOutCode: document.getElementById("trialOutCode"),
  trialWaPreview: document.getElementById("trialWaPreview"),
  copyTrialWaBtn: document.getElementById("copyTrialWaBtn"),
  copyTrialShortBtn: document.getElementById("copyTrialShortBtn"),

  createUserForm: document.getElementById("createUserForm"),
  newFullName: document.getElementById("newFullName"),
  newUsername: document.getElementById("newUsername"),
  newPassword: document.getElementById("newPassword"),
  newCredits: document.getElementById("newCredits"),
  newActive: document.getElementById("newActive"),

  settingsForm: document.getElementById("settingsForm"),
  whatsappNumberInput: document.getElementById("whatsappNumberInput"),
  whatsappMsgInput: document.getElementById("whatsappMsgInput"),
  providerKeysInput: document.getElementById("providerKeysInput"),
  providerKeyStatus: document.getElementById("providerKeyStatus"),

  userSearchInput: document.getElementById("userSearchInput"),
  usersTableBody: document.getElementById("usersTableBody"),

  keyPoolSummary: document.getElementById("keyPoolSummary"),
  keyPoolTableBody: document.getElementById("keyPoolTableBody"),
  resetKeysBtn: document.getElementById("resetKeysBtn"),

  errorReportsTableBody: document.getElementById("errorReportsTableBody"),
  clearResolvedErrorsBtn: document.getElementById("clearResolvedErrorsBtn"),

  photosModal: document.getElementById("photosModal"),
  photosModalTitle: document.getElementById("photosModalTitle"),
  photosModalSub: document.getElementById("photosModalSub"),
  closePhotosModalBtn: document.getElementById("closePhotosModalBtn"),
  modalPhotosGrid: document.getElementById("modalPhotosGrid"),

  ledgerModal: document.getElementById("ledgerModal"),
  ledgerModalTitle: document.getElementById("ledgerModalTitle"),
  ledgerModalSub: document.getElementById("ledgerModalSub"),
  closeLedgerModalBtn: document.getElementById("closeLedgerModalBtn"),
  ledgerTableBody: document.getElementById("ledgerTableBody"),

  lightbox: document.getElementById("lightbox"),
  lightboxClose: document.getElementById("lightboxClose"),
  lightboxImg: document.getElementById("lightboxImg"),
  lightboxCaption: document.getElementById("lightboxCaption"),
  lightboxDownload: document.getElementById("lightboxDownload"),
};

function notify(msg, isError = false) {
  els.adminToast.hidden = true;
  els.adminError.hidden = true;
  if (isError) {
    els.adminError.textContent = msg;
    els.adminError.hidden = false;
  } else {
    els.adminToast.textContent = msg;
    els.adminToast.hidden = false;
    setTimeout(() => {
      els.adminToast.hidden = true;
    }, 4500);
  }
}

function formatDate(iso) {
  if (!iso) return "Nunca";
  try {
    return new Date(iso).toLocaleString("es-ES", {
      day: "2-digit",
      month: "short",
      year: "numeric",
      hour: "2-digit",
      minute: "2-digit",
    });
  } catch {
    return iso;
  }
}

function escapeHtml(str) {
  return String(str || "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
}

function setAdminView(isAuth) {
  adminState.authenticated = isAuth;
  els.adminLoginView.hidden = isAuth;
  els.adminDashboardView.hidden = !isAuth;
  els.adminLogoutBtn.hidden = !isAuth;
}

async function apiJson(url, options = {}) {
  const resp = await fetch(url, {
    headers: { "Content-Type": "application/json", ...(options.headers || {}) },
    ...options,
  });
  const data = await resp.json().catch(() => ({}));
  if (resp.status === 401 && url !== "/api/admin/login") {
    setAdminView(false);
    throw new Error("Sesión de administrador expirada.");
  }
  if (!resp.ok) {
    throw new Error(data.detail || `Error (${resp.status})`);
  }
  return data;
}

async function loadDashboard() {
  try {
    const data = await apiJson("/api/admin/dashboard");
    adminState.users = data.users || [];
    adminState.maxCredits = data.max_credits || 100;

    els.kpiUsers.textContent = data.stats?.total_users ?? 0;
    els.kpiActive.textContent = data.stats?.active_users ?? 0;
    els.kpiCredits.textContent = data.stats?.total_credits ?? 0;
    els.kpiPhotos.textContent = data.stats?.total_photos ?? 0;
    els.kpiKeys.textContent = data.key_pool?.total ?? 0;
    els.kpiErrors.textContent = data.stats?.unresolved_errors ?? 0;

    els.whatsappNumberInput.value = data.contact?.whatsapp_number || "";
    els.whatsappMsgInput.value = data.contact?.whatsapp_message || "";
    const totalKeys = data.key_pool?.total ?? 0;
    const healthy = (data.key_pool?.counts?.idle ?? 0) + (data.key_pool?.counts?.busy ?? 0);
    els.providerKeyStatus.textContent = totalKeys > 0
      ? `Claves cargadas: ${totalKeys} (${healthy} operativas, ${data.key_pool?.counts?.exhausted ?? 0} sin créditos).`
      : "No hay claves configuradas aún. Agrégalas aquí o en variables de entorno.";

    renderUsersTable();
    renderKeyPool(data.key_pool);
    renderErrorReports(data.error_reports || []);
  } catch (err) {
    notify(err.message, true);
  }
}

function renderUsersTable() {
  const q = (els.userSearchInput.value || "").trim().toLowerCase();
  const filtered = adminState.users.filter(
    (u) =>
      !q ||
      u.username.toLowerCase().includes(q) ||
      u.full_name.toLowerCase().includes(q)
  );

  els.usersTableBody.innerHTML = "";
  if (!filtered.length) {
    els.usersTableBody.innerHTML = `<tr><td colspan="6" class="muted">No hay clientes que coincidan.</td></tr>`;
    return;
  }

  for (const user of filtered) {
    const tr = document.createElement("tr");
    const trialBadge = user.is_trial
      ? `<span class="badge badge-warn" style="margin-left:6px;">Muestra gratis</span>`
      : "";
    const convertBtn = user.is_trial
      ? `<button type="button" class="btn btn-cyan btn-sm" data-convert-full>Pasar a completa</button>`
      : "";
    tr.innerHTML = `
      <td>
        <strong>${escapeHtml(user.full_name)}</strong>${trialBadge}<br/>
        <span class="muted" style="font-size:0.8rem;">@${escapeHtml(user.username)} · Último ingreso: ${formatDate(user.last_login_at)}</span>
      </td>
      <td>
        <span class="badge ${user.is_active ? "badge-active" : "badge-inactive"}">
          ${user.is_active ? "Activo" : "Sin acceso"}
        </span>
      </td>
      <td>
        <strong style="font-size:1.05rem;">${user.credits}</strong>
        <span class="muted">/ ${adminState.maxCredits}</span>
      </td>
      <td>
        <div class="row-actions">
          <button type="button" class="btn btn-outline btn-sm" data-delta="1">+1</button>
          <button type="button" class="btn btn-outline btn-sm" data-delta="5">+5</button>
          <button type="button" class="btn btn-outline btn-sm" data-delta="10">+10</button>
          <button type="button" class="btn btn-cyan btn-sm" data-set-credits>Fijar</button>
        </div>
      </td>
      <td>
        <button type="button" class="btn btn-outline btn-sm" data-view-photos>
          Ver fotos (${user.photo_count || 0})
        </button>
      </td>
      <td>
        <div class="row-actions">
          ${convertBtn}
          <button type="button" class="btn ${user.is_active ? "btn-danger" : "btn-primary"} btn-sm" data-toggle-access>
            ${user.is_active ? "Quitar acceso" : "Dar acceso"}
          </button>
          <button type="button" class="btn btn-outline btn-sm" data-view-ledger>Historial</button>
          <button type="button" class="btn btn-outline btn-sm" data-reset-pass>Clave</button>
          <button type="button" class="btn btn-danger btn-sm" data-delete-user>Eliminar</button>
        </div>
      </td>
    `;

    const convEl = tr.querySelector("[data-convert-full]");
    if (convEl) {
      convEl.addEventListener("click", async () => {
        try {
          await apiJson(`/api/admin/users/${user.id}/trial`, {
            method: "PATCH",
            body: JSON.stringify({ is_trial: false }),
          });
          notify(`@${user.username} ahora tiene cuenta completa (puede usar Calidad Normal y Alta).`);
          loadDashboard();
        } catch (err) {
          notify(err.message, true);
        }
      });
    }

    tr.querySelectorAll("[data-delta]").forEach((btn) => {
      btn.addEventListener("click", async () => {
        const delta = parseInt(btn.dataset.delta, 10);
        try {
          await apiJson(`/api/admin/users/${user.id}/credits`, {
            method: "PATCH",
            body: JSON.stringify({ delta, reason: `Recarga rápida (+${delta})` }),
          });
          notify(`Se sumaron +${delta} créditos a @${user.username}.`);
          loadDashboard();
        } catch (err) {
          notify(err.message, true);
        }
      });
    });

    tr.querySelector("[data-set-credits]").addEventListener("click", async () => {
      const raw = prompt(
        `Establecer saldo exacto de créditos para @${user.username} (0 a ${adminState.maxCredits}):`,
        String(user.credits)
      );
      if (raw === null) return;
      const val = parseInt(raw, 10);
      if (Number.isNaN(val) || val < 0 || val > adminState.maxCredits) {
        notify(`Ingresa un número entre 0 y ${adminState.maxCredits}.`, true);
        return;
      }
      try {
        await apiJson(`/api/admin/users/${user.id}/credits`, {
          method: "PATCH",
          body: JSON.stringify({ set_to: val, reason: `Saldo ajustado a ${val}` }),
        });
        notify(`Saldo de @${user.username} actualizado a ${val} créditos.`);
        loadDashboard();
      } catch (err) {
        notify(err.message, true);
      }
    });

    tr.querySelector("[data-toggle-access]").addEventListener("click", async () => {
      const next = !user.is_active;
      try {
        await apiJson(`/api/admin/users/${user.id}/access`, {
          method: "PATCH",
          body: JSON.stringify({ is_active: next }),
        });
        notify(
          next
            ? `Acceso habilitado para @${user.username}.`
            : `Acceso revocado inmediatamente para @${user.username}.`
        );
        loadDashboard();
      } catch (err) {
        notify(err.message, true);
      }
    });

    tr.querySelector("[data-view-photos]").addEventListener("click", () => openUserPhotosModal(user));
    tr.querySelector("[data-view-ledger]").addEventListener("click", () => openUserLedgerModal(user));

    tr.querySelector("[data-reset-pass]").addEventListener("click", async () => {
      const newPw = prompt(`Nueva contraseña para @${user.username} (mínimo 4 caracteres):`);
      if (!newPw) return;
      try {
        await apiJson(`/api/admin/users/${user.id}/password`, {
          method: "PATCH",
          body: JSON.stringify({ password: newPw }),
        });
        notify(`Contraseña actualizada para @${user.username}.`);
      } catch (err) {
        notify(err.message, true);
      }
    });

    tr.querySelector("[data-delete-user]").addEventListener("click", async () => {
      if (!confirm(`¿Eliminar permanentemente a @${user.username} y todas sus fotos creadas?`)) return;
      try {
        await apiJson(`/api/admin/users/${user.id}`, { method: "DELETE" });
        notify(`Cliente @${user.username} eliminado.`);
        loadDashboard();
      } catch (err) {
        notify(err.message, true);
      }
    });

    els.usersTableBody.appendChild(tr);
  }
}

function renderKeyPool(pool) {
  if (!pool) return;
  const c = pool.counts || {};
  els.keyPoolSummary.textContent =
    `Total: ${pool.total} claves · Libres: ${c.idle || 0} · Ocupadas: ${c.busy || 0} · En cola: ${pool.queued || 0} · Sin créditos: ${c.exhausted || 0} · Inválidas: ${c.invalid || 0}`;

  const keys = pool.keys || [];
  els.keyPoolTableBody.innerHTML = "";
  if (!keys.length) {
    els.keyPoolTableBody.innerHTML = `<tr><td colspan="6" class="muted">No hay claves API cargadas. Configura REPLICATE_API_TOKENS en Render o añádelas arriba.</td></tr>`;
    return;
  }

  const statusMap = {
    idle: ["Disponible", "badge-active"],
    busy: ["En uso", "badge-busy"],
    cooldown: ["Pausa breve", "badge-warn"],
    exhausted: ["Sin créditos", "badge-inactive"],
    invalid: ["Inválida", "badge-inactive"],
  };

  for (const k of keys) {
    const [label, cls] = statusMap[k.status] || [k.status, "badge-warn"];
    const tr = document.createElement("tr");
    tr.innerHTML = `
      <td><strong>${escapeHtml(k.label)}</strong></td>
      <td><span class="muted" style="font-size:0.8rem;">${escapeHtml(k.source)}</span></td>
      <td><span class="badge ${cls}">${label}</span></td>
      <td>${k.total_runs}</td>
      <td>${k.total_errors}</td>
      <td style="max-width:300px; font-size:0.8rem;" class="muted">${escapeHtml(k.last_error || "—")}</td>
    `;
    els.keyPoolTableBody.appendChild(tr);
  }
}

function renderErrorReports(reports) {
  els.errorReportsTableBody.innerHTML = "";
  if (!reports.length) {
    els.errorReportsTableBody.innerHTML = `<tr><td colspan="6" class="muted">No hay errores registrados. ¡Todo opera con normalidad!</td></tr>`;
    return;
  }

  for (const rep of reports) {
    const tr = document.createElement("tr");
    if (rep.resolved) tr.style.opacity = "0.58";
    tr.innerHTML = `
      <td><span class="code-pill">${escapeHtml(rep.code)}</span></td>
      <td style="white-space:nowrap; font-size:0.8rem;">${formatDate(rep.created_at)}</td>
      <td>${rep.username ? "@" + escapeHtml(rep.username) : "—"}</td>
      <td style="font-size:0.8rem;">${escapeHtml(rep.key_label || "—")}</td>
      <td style="max-width:360px; font-size:0.8rem; word-break:break-word;">${escapeHtml(rep.technical_detail)}</td>
      <td>
        <button type="button" class="btn btn-outline btn-sm" data-toggle-resolve>
          ${rep.resolved ? "Reabrir" : "Marcar resuelto"}
        </button>
      </td>
    `;
    tr.querySelector("[data-toggle-resolve]").addEventListener("click", async () => {
      try {
        await apiJson(`/api/admin/errors/${rep.id}`, {
          method: "PATCH",
          body: JSON.stringify({ resolved: !rep.resolved }),
        });
        loadDashboard();
      } catch (err) {
        notify(err.message, true);
      }
    });
    els.errorReportsTableBody.appendChild(tr);
  }
}

async function openUserPhotosModal(user) {
  els.photosModalTitle.textContent = `Fotos de ${user.full_name} (@${user.username})`;
  els.photosModalSub.textContent = `Saldo actual: ${user.credits} / ${adminState.maxCredits} créditos`;
  els.modalPhotosGrid.innerHTML = `<p class="muted">Cargando fotografías…</p>`;
  els.photosModal.hidden = false;

  try {
    const data = await apiJson(`/api/admin/users/${user.id}/photos`);
    const photos = data.photos || [];
    els.modalPhotosGrid.innerHTML = "";
    if (!photos.length) {
      els.modalPhotosGrid.innerHTML = `<p class="muted">Este cliente aún no ha creado sesiones fotográficas.</p>`;
      return;
    }

    for (const photo of photos) {
      const card = document.createElement("article");
      card.className = "photo-card";
      card.innerHTML = `
        <div class="photo-thumb">
          <img src="${photo.image_url}" alt="${escapeHtml(photo.theme_name)}" loading="lazy" />
        </div>
        <div class="photo-body">
          <div class="photo-title">${escapeHtml(photo.theme_name)}</div>
          <div class="photo-meta">
            <span>${escapeHtml(photo.quality_label)} (${photo.credits_spent} cr.) · ${photo.selfie_count} pers.</span>
            <span>${formatDate(photo.created_at)}</span>
          </div>
          <div class="photo-actions">
            <a class="btn btn-primary btn-sm" href="${photo.download_url}" download>Descargar</a>
            <button type="button" class="btn btn-danger btn-sm" data-del-photo>Borrar</button>
          </div>
        </div>
      `;
      card.querySelector(".photo-thumb").addEventListener("click", () => {
        openLightbox(
          photo.image_url,
          photo.download_url,
          `${user.full_name} · ${photo.theme_name} · ${photo.quality_label}`
        );
      });
      card.querySelector("[data-del-photo]").addEventListener("click", async () => {
        if (!confirm("¿Eliminar esta fotografía?")) return;
        try {
          await apiJson(`/api/admin/photos/${encodeURIComponent(photo.id)}`, { method: "DELETE" });
          openUserPhotosModal(user);
          loadDashboard();
        } catch (err) {
          notify(err.message, true);
        }
      });
      els.modalPhotosGrid.appendChild(card);
    }
  } catch (err) {
    els.modalPhotosGrid.innerHTML = `<p class="muted">${escapeHtml(err.message)}</p>`;
  }
}

async function openUserLedgerModal(user) {
  els.ledgerModalTitle.textContent = `Historial de créditos · @${user.username}`;
  els.ledgerModalSub.textContent = `Saldo actual: ${user.credits} créditos`;
  els.ledgerTableBody.innerHTML = `<tr><td colspan="4" class="muted">Cargando…</td></tr>`;
  els.ledgerModal.hidden = false;

  try {
    const data = await apiJson(`/api/admin/users/${user.id}/ledger`);
    const rows = data.ledger || [];
    els.ledgerTableBody.innerHTML = "";
    if (!rows.length) {
      els.ledgerTableBody.innerHTML = `<tr><td colspan="4" class="muted">Sin movimientos registrados.</td></tr>`;
      return;
    }
    for (const r of rows) {
      const tr = document.createElement("tr");
      const sign = r.delta > 0 ? `+${r.delta}` : String(r.delta);
      const color = r.delta > 0 ? "var(--success)" : "var(--danger)";
      tr.innerHTML = `
        <td>${formatDate(r.created_at)}</td>
        <td style="font-weight:800; color:${color};">${sign}</td>
        <td><strong>${r.balance_after}</strong></td>
        <td>${escapeHtml(r.reason)}</td>
      `;
      els.ledgerTableBody.appendChild(tr);
    }
  } catch (err) {
    els.ledgerTableBody.innerHTML = `<tr><td colspan="4" class="muted">${escapeHtml(err.message)}</td></tr>`;
  }
}

function openLightbox(imageUrl, downloadUrl, caption) {
  els.lightboxImg.src = imageUrl;
  els.lightboxCaption.textContent = caption;
  els.lightboxDownload.href = downloadUrl;
  els.lightbox.hidden = false;
}

function closeLightbox() {
  els.lightbox.hidden = true;
  els.lightboxImg.src = "";
}

// Eventos
els.adminLoginForm.addEventListener("submit", async (e) => {
  e.preventDefault();
  els.adminLoginError.hidden = true;
  els.adminLoginSubmit.disabled = true;
  try {
    await apiJson("/api/admin/login", {
      method: "POST",
      body: JSON.stringify({ password: els.adminPasswordInput.value }),
    });
    els.adminPasswordInput.value = "";
    setAdminView(true);
    await loadDashboard();
  } catch (err) {
    els.adminLoginError.textContent = err.message;
    els.adminLoginError.hidden = false;
  } finally {
    els.adminLoginSubmit.disabled = false;
  }
});

els.adminLogoutBtn.addEventListener("click", async () => {
  await fetch("/api/admin/logout", { method: "POST" });
  setAdminView(false);
});

els.refreshDashboardBtn.addEventListener("click", loadDashboard);
els.userSearchInput.addEventListener("input", renderUsersTable);

let lastTrialInfo = null;

function buildTrialWhatsappMessage(username, code) {
  const siteUrl = window.location.origin;
  return (
    `¡Hola! 😊 Aquí tienes tu *muestra gratis* de *StudioSmart* 📸✨\n\n` +
    `🌐 *Ingresa aquí:* ${siteUrl}\n` +
    `👤 *Usuario:* ${username}\n` +
    `🔑 *Código:* ${code}\n\n` +
    `Incluye *1 vista previa de sesión familiar en Calidad Normal*.\n` +
    `📌 *Tip:* sube selfies con el rostro completo, de frente, sin filtros y sin lentes ni gorras.\n\n` +
    `¡Cuando veas tu resultado me escribes por aquí para activar el paquete completo sin marca de agua! 💛`
  );
}

async function copyText(text, okMsg) {
  try {
    await navigator.clipboard.writeText(text);
    notify(okMsg);
  } catch {
    prompt("Copia este texto:", text);
  }
}

els.createTrialForm.addEventListener("submit", async (e) => {
  e.preventDefault();
  els.createTrialBtn.disabled = true;
  try {
    const res = await apiJson("/api/admin/users/trial", {
      method: "POST",
      body: JSON.stringify({ full_name: els.trialFullName.value.trim() }),
    });
    lastTrialInfo = { username: res.username, code: res.code };
    els.trialOutUser.textContent = res.username;
    els.trialOutCode.textContent = res.code;
    els.trialWaPreview.textContent = buildTrialWhatsappMessage(res.username, res.code);
    els.trialResultBox.hidden = false;
    els.trialFullName.value = "";
    notify(`Muestra gratis creada: usuario "${res.username}" · código "${res.code}" (1 foto Calidad Normal).`);
    loadDashboard();
  } catch (err) {
    notify(err.message, true);
  } finally {
    els.createTrialBtn.disabled = false;
  }
});

els.copyTrialWaBtn.addEventListener("click", () => {
  if (!lastTrialInfo) return;
  copyText(
    buildTrialWhatsappMessage(lastTrialInfo.username, lastTrialInfo.code),
    "Mensaje de WhatsApp copiado al portapapeles."
  );
});

els.copyTrialShortBtn.addEventListener("click", () => {
  if (!lastTrialInfo) return;
  copyText(
    `Usuario: ${lastTrialInfo.username}\nCódigo: ${lastTrialInfo.code}`,
    "Usuario y código copiados al portapapeles."
  );
});

els.createUserForm.addEventListener("submit", async (e) => {
  e.preventDefault();
  try {
    const credits = parseInt(els.newCredits.value, 10);
    await apiJson("/api/admin/users", {
      method: "POST",
      body: JSON.stringify({
        full_name: els.newFullName.value.trim(),
        username: els.newUsername.value.trim(),
        password: els.newPassword.value,
        credits,
        is_active: els.newActive.value === "true",
      }),
    });
    notify(`Cliente @${els.newUsername.value.trim().toLowerCase()} creado correctamente.`);
    els.createUserForm.reset();
    els.newCredits.value = "10";
    loadDashboard();
  } catch (err) {
    notify(err.message, true);
  }
});

els.settingsForm.addEventListener("submit", async (e) => {
  e.preventDefault();
  try {
    const payload = {
      whatsapp_number: els.whatsappNumberInput.value.trim(),
      whatsapp_message: els.whatsappMsgInput.value.trim(),
    };
    const keyVal = els.providerKeysInput.value.trim();
    if (keyVal) payload.provider_api_keys = keyVal;

    await apiJson("/api/admin/settings", {
      method: "PUT",
      body: JSON.stringify(payload),
    });
    els.providerKeysInput.value = "";
    notify("Configuración y claves actualizadas correctamente.");
    loadDashboard();
  } catch (err) {
    notify(err.message, true);
  }
});

els.resetKeysBtn.addEventListener("click", async () => {
  try {
    const res = await apiJson("/api/admin/keys/reset", { method: "POST" });
    notify(`Se reactivaron ${res.reactivated} clave(s) en el balanceador.`);
    loadDashboard();
  } catch (err) {
    notify(err.message, true);
  }
});

els.clearResolvedErrorsBtn.addEventListener("click", async () => {
  try {
    const res = await apiJson("/api/admin/errors/resolved", { method: "DELETE" });
    notify(`Se limpiaron ${res.deleted} reporte(s) resueltos.`);
    loadDashboard();
  } catch (err) {
    notify(err.message, true);
  }
});

els.closePhotosModalBtn.addEventListener("click", () => (els.photosModal.hidden = true));
els.photosModal.addEventListener("click", (e) => {
  if (e.target === els.photosModal) els.photosModal.hidden = true;
});

els.closeLedgerModalBtn.addEventListener("click", () => (els.ledgerModal.hidden = true));
els.ledgerModal.addEventListener("click", (e) => {
  if (e.target === els.ledgerModal) els.ledgerModal.hidden = true;
});

els.lightboxClose.addEventListener("click", closeLightbox);
els.lightbox.addEventListener("click", (e) => {
  if (e.target === els.lightbox) closeLightbox();
});
document.addEventListener("keydown", (e) => {
  if (e.key === "Escape") {
    els.lightbox.hidden = true;
    els.photosModal.hidden = true;
    els.ledgerModal.hidden = true;
  }
});

// Init
(async function initAdmin() {
  try {
    const me = await apiJson("/api/admin/me");
    setAdminView(Boolean(me.authenticated));
    if (me.authenticated) {
      await loadDashboard();
    }
  } catch {
    setAdminView(false);
  }
})();
