// Controlador de la interfaz: renderiza vistas y deriva toda persistencia a KotoduoData.
(function () {
  const dataService = window.KotoduoData;
  const state = { user: null, page: "dashboard" };
  const statusProgress = { "En diseño": 25, "En producción": 60, "Listo para entrega": 90, "Entregado": 100 };
  const statusClass = { "En diseño": "design", "En producción": "production", "Listo para entrega": "ready", "Entregado": "done" };
  const $ = selector => document.querySelector(selector);

  function escapeHtml(value) {
    return String(value == null ? "" : value).replace(/[&<>"']/g, character => ({
      "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#039;"
    })[character]);
  }

  function dateLabel(value, includeTime) {
    const date = new Date(value);
    if (Number.isNaN(date.getTime())) return "—";
    return new Intl.DateTimeFormat("es-CL", includeTime
      ? { day: "2-digit", month: "short", hour: "2-digit", minute: "2-digit" }
      : { day: "2-digit", month: "short", year: "numeric" }).format(date);
  }

  function relativeDate(value) {
    const date = new Date(value);
    const diff = Math.max(0, Date.now() - date.getTime());
    const days = Math.floor(diff / 86400000);
    if (days === 0) return `Hoy, ${new Intl.DateTimeFormat("es-CL", { hour: "2-digit", minute: "2-digit" }).format(date)}`;
    if (days === 1) return "Ayer";
    return dateLabel(value, false);
  }

  function inventoryStats(items) {
    return items.filter(item => Number(item.stock) <= Number(item.minimum)).length;
  }

  function render() {
    const data = dataService.getAll();
    renderDashboard(data);
    renderInventory(data);
    renderProjects(data);
    renderAudit(data);
    renderUsers(data);
    $("#critical-count").textContent = inventoryStats(data.inventory);
  }

  function renderDashboard(data) {
    const activeProjects = data.projects.filter(project => project.status !== "Entregado").length;
    const criticalItems = inventoryStats(data.inventory);
    const activities = data.audit.slice(0, 5);
    const projects = data.projects.slice(0, 3);
    $("#dashboard-page").innerHTML = `
      <div class="page-heading">
        <div><span class="eyebrow">${new Intl.DateTimeFormat("es-CL", { weekday: "long" }).format(new Date()).toLocaleUpperCase("es-CL")} · OPERACIONES</span><h1>Hola, ${escapeHtml(state.user.name)} <span class="wave">✳</span></h1><p>Esto es lo que está pasando en Kotoduo.</p></div>
        <button class="button button-primary" data-action="new-project"><span>＋</span> Nuevo proyecto</button>
      </div>
      <div class="stat-grid">
        <article class="stat-card"><div class="stat-top"><span class="stat-icon lavender">◫</span><span class="stat-caption">EN CURSO</span></div><strong class="stat-value">${activeProjects}</strong><span class="stat-label">Proyectos activos</span><span class="stat-note"><span class="note-dot purple"></span>Proyectos en marcha</span></article>
        <article class="stat-card"><div class="stat-top"><span class="stat-icon peach">⌁</span><span class="stat-caption">ATENCIÓN</span></div><strong class="stat-value">${criticalItems.toString().padStart(2, "0")}</strong><span class="stat-label">Insumos críticos</span><span class="stat-note ${criticalItems ? "note-alert" : ""}"><span class="note-dot ${criticalItems ? "orange" : "green"}"></span>${criticalItems ? "Requieren reposición" : "Todo está abastecido"}</span></article>
        <article class="stat-card"><div class="stat-top"><span class="stat-icon mint">◷</span><span class="stat-caption">ACTIVIDAD</span></div><strong class="stat-value">${data.audit.length}</strong><span class="stat-label">Movimientos registrados</span><span class="stat-note"><span class="note-dot green"></span>Trazabilidad activa</span></article>
        <article class="stat-card stat-card-accent"><div class="stat-top"><span class="stat-icon dark-icon">✳</span><span class="stat-caption">TU TALLER</span></div><strong class="stat-phrase">Ideas en<br>movimiento.</strong><span class="stat-label">Todo comienza con una buena idea.</span><span class="accent-decoration">✳</span></article>
      </div>
      <div class="content-grid dashboard-grid">
        <section class="panel projects-panel"><div class="panel-heading"><div><span class="eyebrow">SEGUIMIENTO</span><h2>Proyectos en marcha</h2></div><button class="text-button" data-navigate="projects">Ver todos <span>→</span></button></div>
          ${projects.length ? `<div class="project-list">${projects.map(project => `
            <div class="project-row"><span class="project-symbol ${statusClass[project.status] || "design"}">${project.type === "Confección" ? "✳" : project.type === "Letrería" ? "▧" : "◈"}</span><div class="project-row-main"><div class="project-title-line"><strong>${escapeHtml(project.name)}</strong><span class="status-pill ${statusClass[project.status] || "design"}">${escapeHtml(project.status)}</span></div><span class="project-client">${escapeHtml(project.client)} · Entrega ${dateLabel(project.dueDate, false)}</span><div class="progress-track"><span style="width:${Number(project.progress) || 0}%"></span></div></div><span class="progress-number">${Number(project.progress) || 0}%</span></div>`).join("")}</div>` : emptyState("Aún no hay proyectos", "Crea un proyecto para comenzar el seguimiento.")}
        </section>
        <section class="panel activity-panel"><div class="panel-heading"><div><span class="eyebrow">TRAZABILIDAD</span><h2>Actividad reciente</h2></div><button class="icon-more" data-navigate="audit" aria-label="Ver auditoría">···</button></div>
          ${activities.length ? `<div class="activity-list">${activities.map(item => `<div class="activity-item"><span class="activity-mark ${item.action.toLowerCase().includes("elimin") ? "mark-red" : item.action.toLowerCase().includes("stock") ? "mark-orange" : "mark-purple"}">↗</span><div class="activity-copy"><strong>${escapeHtml(item.action)}</strong><span>${escapeHtml(item.detail)}</span></div><time>${escapeHtml(relativeDate(item.date))}</time></div>`).join("")}</div>` : emptyState("Sin movimientos", "Las acciones de tu equipo aparecerán aquí.")}
        </section>
      </div>
      <section class="tip-banner"><span class="tip-icon">✳</span><div><strong>Un buen trabajo empieza con orden.</strong><span>Revisa tus niveles de stock y mantén cada proyecto al día.</span></div><button data-navigate="inventory">Revisar inventario <span>→</span></button></section>`;
  }

  function renderInventory(data) {
    const critical = inventoryStats(data.inventory);
    $("#inventory-page").innerHTML = `
      <div class="page-heading"><div><span class="eyebrow">CONTROL DE INSUMOS</span><h1>Inventario</h1><p>Administra los materiales que hacen posible cada proyecto.</p></div><button class="button button-primary" data-action="new-inventory"><span>＋</span> Agregar insumo</button></div>
      <div class="inventory-summary"><div class="summary-block"><span class="summary-icon lavender">▤</span><span><strong>${data.inventory.length}</strong><small>Insumos registrados</small></span></div><div class="summary-separator"></div><div class="summary-block"><span class="summary-icon ${critical ? "peach" : "mint"}">⌁</span><span><strong>${critical}</strong><small>Necesitan reposición</small></span></div><div class="summary-note"><span class="note-dot ${critical ? "orange" : "green"}"></span>${critical ? "Revisa los insumos destacados" : "Niveles de stock saludables"}</div></div>
      <section class="panel table-panel"><div class="panel-heading"><div><span class="eyebrow">MATERIALES</span><h2>Todos los insumos</h2></div><label class="search-box"><span>⌕</span><input id="inventory-search" placeholder="Buscar insumo..." aria-label="Buscar insumo"></label></div>
        <div class="table-wrap"><table><thead><tr><th>INSUMO</th><th>CATEGORÍA</th><th>STOCK ACTUAL</th><th>NIVEL MÍNIMO</th><th>ESTADO</th><th></th></tr></thead><tbody>${data.inventory.length ? data.inventory.map(item => {
          const isCritical = Number(item.stock) <= Number(item.minimum);
          return `<tr data-inventory-name="${escapeHtml(item.name.toLowerCase())}"><td><div class="table-product"><span class="product-bullet ${isCritical ? "bullet-warn" : ""}">${item.name.toLowerCase().includes("tela") ? "✳" : item.name.toLowerCase().includes("tinta") ? "◉" : "▧"}</span><span><strong>${escapeHtml(item.name)}</strong><small>Actualizado ${escapeHtml(relativeDate(item.updatedAt))}</small></span></div></td><td><span class="category-tag">${escapeHtml(item.category)}</span></td><td><strong class="${isCritical ? "stock-low" : ""}">${escapeHtml(item.stock)} <small>${escapeHtml(item.unit)}</small></strong></td><td>${escapeHtml(item.minimum)} <small>${escapeHtml(item.unit)}</small></td><td><span class="stock-status ${isCritical ? "stock-status-low" : "stock-status-ok"}"><i></i>${isCritical ? "Stock bajo" : "En stock"}</span></td><td><div class="row-actions"><button data-action="edit-inventory" data-id="${escapeHtml(item.id)}" aria-label="Editar ${escapeHtml(item.name)}">✎</button><button data-action="delete-inventory" data-id="${escapeHtml(item.id)}" aria-label="Eliminar ${escapeHtml(item.name)}">⌫</button></div></td></tr>`;
        }).join("") : `<tr><td colspan="6">${emptyState("Inventario vacío", "Agrega el primer insumo para comenzar.")}</td></tr>`}</tbody></table></div>
        <div class="table-footer"><span>Mostrando <b>${data.inventory.length}</b> insumos</span><span><i class="footer-dot"></i>Los cambios quedan registrados en auditoría</span></div>
      </section>`;
  }

  function renderProjects(data) {
    const active = data.projects.filter(project => project.status !== "Entregado").length;
    $("#projects-page").innerHTML = `
      <div class="page-heading"><div><span class="eyebrow">PLANIFICACIÓN Y SEGUIMIENTO</span><h1>Proyectos</h1><p>Del primer boceto a la entrega final.</p></div><button class="button button-primary" data-action="new-project"><span>＋</span> Crear proyecto</button></div>
      <div class="project-summary-row"><div class="summary-chip"><span class="chip-icon lavender">◫</span><strong>${data.projects.length}</strong><span>Proyectos totales</span></div><div class="summary-chip"><span class="chip-icon mint">↗</span><strong>${active}</strong><span>En curso</span></div><div class="summary-chip"><span class="chip-icon peach">✓</span><strong>${data.projects.filter(project => project.status === "Entregado").length}</strong><span>Entregados</span></div></div>
      <div class="project-cards">${data.projects.length ? data.projects.map((project, index) => `<article class="project-card"><div class="project-card-top"><span class="project-card-icon project-icon-${index % 3}">${project.type === "Confección" ? "✳" : project.type === "Letrería" ? "▧" : "◈"}</span><button class="project-menu" data-action="project-status" data-id="${escapeHtml(project.id)}" aria-label="Cambiar estado">···</button></div><span class="eyebrow">${escapeHtml(project.type)}</span><h3>${escapeHtml(project.name)}</h3><span class="project-card-client">${escapeHtml(project.client)}</span><div class="project-card-meta"><span>FECHA DE ENTREGA</span><strong>${dateLabel(project.dueDate, false)}</strong></div><div class="project-progress-heading"><span>Progreso</span><strong>${Number(project.progress) || 0}%</strong></div><div class="progress-track"><span style="width:${Number(project.progress) || 0}%"></span></div><div class="project-card-bottom"><span class="status-pill ${statusClass[project.status] || "design"}">${escapeHtml(project.status)}</span><button data-action="project-status" data-id="${escapeHtml(project.id)}">Actualizar estado <span>→</span></button></div></article>`).join("") : `<div class="panel project-empty">${emptyState("Sin proyectos todavía", "Crea un proyecto para organizar el trabajo del equipo.")}</div>`}</div>`;
  }

  function renderAudit(data) {
    $("#audit-page").innerHTML = `
      <div class="page-heading"><div><span class="eyebrow">REGISTRO DE ACTIVIDAD</span><h1>Auditoría</h1><p>Un historial claro de los cambios en tu operación.</p></div><span class="audit-total"><span class="note-dot purple"></span>${data.audit.length} movimientos</span></div>
      <section class="panel table-panel audit-panel"><div class="panel-heading"><div><span class="eyebrow">TRAZABILIDAD</span><h2>Registro de movimientos</h2></div><span class="audit-lock">◈ Registro automático</span></div>
        <div class="table-wrap"><table><thead><tr><th>FECHA Y HORA</th><th>USUARIO</th><th>ACCIÓN</th><th>RECURSO AFECTADO</th><th>DETALLE</th></tr></thead><tbody>${data.audit.length ? data.audit.map(item => `<tr><td class="audit-date">${dateLabel(item.date, true)}</td><td><div class="audit-user"><span class="mini-avatar">${escapeHtml((item.user || "A").charAt(0))}</span>${escapeHtml(item.user)}</div></td><td><span class="audit-action"><i class="${item.action.toLowerCase().includes("elimin") ? "action-delete" : item.action.toLowerCase().includes("stock") ? "action-stock" : "action-edit"}"></i>${escapeHtml(item.action)}</span></td><td><strong>${escapeHtml(item.resource)}</strong></td><td class="audit-detail">${escapeHtml(item.detail)}</td></tr>`).join("") : `<tr><td colspan="5">${emptyState("Sin movimientos", "Las acciones de inventario y proyectos se guardarán aquí.")}</td></tr>`}</tbody></table></div>
        <div class="table-footer"><span>Historial ordenado del más reciente al más antiguo</span><span><i class="footer-dot"></i>Datos guardados en este navegador</span></div>
      </section>`;
  }

  function renderUsers(data) {
    const users = data.users || [];
    $("#users-page").innerHTML = `
      <div class="page-heading"><div><span class="eyebrow">EQUIPO Y ACCESOS</span><h1>Usuarios</h1><p>Administra las cuentas que pueden ingresar a Kotoduo.</p></div><button class="button button-primary" data-action="new-user"><span>＋</span> Agregar usuario</button></div>
      <div class="inventory-summary"><div class="summary-block"><span class="summary-icon lavender">♙</span><span><strong>${users.length}</strong><small>Usuarios registrados</small></span></div><div class="summary-separator"></div><div class="summary-block"><span class="summary-icon mint">◈</span><span><strong>${users.filter(user => user.role === "Administrador").length}</strong><small>Administradores</small></span></div><div class="summary-note"><span class="note-dot purple"></span>Acceso de demostración</div></div>
      <section class="panel table-panel"><div class="panel-heading"><div><span class="eyebrow">CUENTAS</span><h2>Equipo de trabajo</h2></div><label class="search-box"><span>⌕</span><input id="users-search" placeholder="Buscar usuario..." aria-label="Buscar usuario"></label></div>
        <div class="table-wrap"><table><thead><tr><th>USUARIO</th><th>NOMBRE DE ACCESO</th><th>ROL</th><th></th></tr></thead><tbody>${users.length ? users.map(user => `
          <tr data-user-search="${escapeHtml(`${user.name} ${user.username} ${user.role}`.toLowerCase())}"><td><div class="audit-user"><span class="mini-avatar">${escapeHtml(user.name.charAt(0).toUpperCase())}</span><strong>${escapeHtml(user.name)}</strong></div></td><td>${escapeHtml(user.username)}</td><td><span class="category-tag">${escapeHtml(user.role)}</span></td><td><div class="row-actions"><button data-action="edit-user" data-id="${escapeHtml(user.id)}" aria-label="Editar ${escapeHtml(user.name)}">✎</button><button data-action="delete-user" data-id="${escapeHtml(user.id)}" aria-label="Eliminar ${escapeHtml(user.name)}" ${user.id === state.user.id ? "disabled title='No puedes eliminar tu propia cuenta'" : ""}>⌫</button></div></td></tr>`).join("") : `<tr><td colspan="4">${emptyState("Sin usuarios", "Agrega una cuenta para que el equipo pueda ingresar.")}</td></tr>`}</tbody></table></div>
        <div class="table-footer"><span>Mostrando <b>${users.length}</b> usuario${users.length === 1 ? "" : "s"}</span><span><i class="footer-dot"></i>Los cambios quedan registrados en auditoría</span></div>
      </section>`;
  }

  function emptyState(title, message) {
    return `<div class="empty-state"><span>✳</span><strong>${title}</strong><p>${message}</p></div>`;
  }

  function showPage(page) {
    if (!["dashboard", "inventory", "projects", "audit", "users"].includes(page)) return;
    if (page === "users" && state.user.role !== "Administrador") page = "dashboard";
    state.page = page;
    document.querySelectorAll(".page-view").forEach(view => view.classList.add("is-hidden"));
    $(`#${page}-page`).classList.remove("is-hidden");
    document.querySelectorAll(".nav-link").forEach(link => link.classList.toggle("active", link.dataset.page === page));
    $("#breadcrumb-current").textContent = { dashboard: "Dashboard", inventory: "Inventario", projects: "Proyectos", audit: "Auditoría", users: "Usuarios" }[page];
    $("#sidebar").classList.remove("sidebar-open");
  }

  function openModal(title, content, submitLabel) {
    $("#modal").innerHTML = `<div class="modal-heading"><div><span class="eyebrow">KOTODUO · OPERACIONES</span><h2 id="modal-title">${title}</h2></div><button class="modal-close" data-action="close-modal" aria-label="Cerrar">×</button></div><form id="modal-form">${content}<div class="modal-actions"><button type="button" class="button button-quiet" data-action="close-modal">Cancelar</button><button type="submit" class="button button-primary">${submitLabel}<span>→</span></button></div></form>`;
    $("#modal-backdrop").classList.remove("is-hidden");
    const firstInput = $("#modal-form input");
    if (firstInput) firstInput.focus();
  }

  function openInventoryModal(item) {
    const editing = Boolean(item);
    openModal(editing ? "Editar insumo" : "Agregar insumo", `
      <label class="form-label">Nombre del insumo<input name="name" required maxlength="80" placeholder="Ej. Tela Algodón Blanca" value="${editing ? escapeHtml(item.name) : ""}"></label>
      <div class="form-two-col"><label class="form-label">Categoría<select name="category" required><option ${editing && item.category === "Textil" ? "selected" : ""}>Textil</option><option ${editing && item.category === "Impresión" ? "selected" : ""}>Impresión</option><option ${editing && item.category === "Confección" ? "selected" : ""}>Confección</option><option ${editing && item.category === "Otro" ? "selected" : ""}>Otro</option></select></label><label class="form-label">Unidad<select name="unit" required>${["unidades", "metros", "litros", "rollos", "kilogramos"].map(unit => `<option ${editing && item.unit === unit ? "selected" : ""}>${unit}</option>`).join("")}</select></label></div>
      <div class="form-two-col"><label class="form-label">Stock actual<input name="stock" type="number" min="0" step="any" required value="${editing ? escapeHtml(item.stock) : "0"}"></label><label class="form-label">Nivel mínimo<input name="minimum" type="number" min="0" step="any" required value="${editing ? escapeHtml(item.minimum) : "5"}"></label></div>
      <p class="modal-note"><span>ⓘ</span> ${editing ? "Los cambios de stock se registran automáticamente en auditoría." : "El insumo quedará disponible para el control de inventario."}</p>`, editing ? "Guardar cambios" : "Agregar insumo");
    $("#modal-form").dataset.formType = editing ? "edit-inventory" : "new-inventory";
    if (editing) $("#modal-form").dataset.id = item.id;
  }

  function openProjectModal() {
    const today = new Date().toISOString().slice(0, 10);
    openModal("Crear proyecto", `
      <label class="form-label">Nombre del proyecto<input name="name" required maxlength="100" placeholder="Ej. Letrero para oficina central"></label>
      <label class="form-label">Cliente<input name="client" required maxlength="80" placeholder="Nombre del cliente u organización"></label>
      <div class="form-two-col"><label class="form-label">Tipo de trabajo<select name="type"><option>Confección</option><option>Letrería</option><option>Publicidad</option><option>Personalizado</option></select></label><label class="form-label">Fecha de entrega<input name="dueDate" type="date" min="${today}" required value="${today}"></label></div>
      <p class="modal-note"><span>ⓘ</span> El proyecto comenzará en estado “En diseño”.</p>`, "Crear proyecto");
    $("#modal-form").dataset.formType = "new-project";
  }

  function openStatusModal(project) {
    openModal("Actualizar proyecto", `
      <div class="status-project-name"><span class="project-card-icon project-icon-0">✳</span><div><strong>${escapeHtml(project.name)}</strong><small>${escapeHtml(project.client)}</small></div></div>
      <label class="form-label">Estado del proyecto<select name="status">${Object.keys(statusProgress).map(status => `<option ${project.status === status ? "selected" : ""}>${status}</option>`).join("")}</select></label>
      <p class="modal-note"><span>ⓘ</span> El progreso se actualizará según el estado seleccionado y se registrará en auditoría.</p>`, "Guardar estado");
    $("#modal-form").dataset.formType = "project-status";
    $("#modal-form").dataset.id = project.id;
  }

  function openUserModal(user) {
    const editing = Boolean(user);
    openModal(editing ? "Editar usuario" : "Agregar usuario", `
      <label class="form-label">Nombre completo<input name="name" required maxlength="80" placeholder="Ej. Camila Pérez" value="${editing ? escapeHtml(user.name) : ""}"></label>
      <label class="form-label">Nombre de acceso<input name="username" required maxlength="40" autocomplete="off" placeholder="Ej. camila.perez" value="${editing ? escapeHtml(user.username) : ""}"></label>
      <label class="form-label">Contraseña<input name="password" type="password" autocomplete="new-password" ${editing ? "" : "required"} minlength="6" placeholder="${editing ? "Dejar en blanco para mantener la actual" : "Mínimo 6 caracteres"}"></label>
      <label class="form-label">Rol<select name="role" required ${editing && user.id === state.user.id ? "disabled" : ""}><option ${editing && user.role === "Administrador" ? "selected" : ""}>Administrador</option><option ${editing && user.role === "Colaborador" ? "selected" : ""}>Colaborador</option></select>${editing && user.id === state.user.id ? `<input type="hidden" name="role" value="${escapeHtml(user.role)}">` : ""}</label>
      <p class="modal-note"><span>ⓘ</span> ${editing ? "Si no deseas cambiar la contraseña, déjala en blanco." : "El usuario podrá iniciar sesión con estas credenciales."}</p>`, editing ? "Guardar cambios" : "Crear usuario");
    $("#modal-form").dataset.formType = editing ? "edit-user" : "new-user";
    if (editing) $("#modal-form").dataset.id = user.id;
  }

  function closeModal() {
    $("#modal-backdrop").classList.add("is-hidden");
  }

  let toastTimer;
  function toast(message, type) {
    const region = $("#toast-region");
    region.innerHTML = `<div class="toast ${type === "error" ? "toast-error" : ""}"><span>${type === "error" ? "!" : "✓"}</span>${escapeHtml(message)}</div>`;
    clearTimeout(toastTimer);
    toastTimer = setTimeout(() => { region.innerHTML = ""; }, 3200);
  }

  function handleFormSubmit(event) {
    event.preventDefault();
    const form = event.target;
    const values = Object.fromEntries(new FormData(form).entries());
    try {
      if (form.id === "login-form") {
        const user = dataService.getUser(values.username.trim(), values.password);
        if (!user) {
          $("#login-error").textContent = "Usuario o contraseña incorrectos.";
          return;
        }
        state.user = user;
        sessionStorage.setItem("kotoduo-user", JSON.stringify(user));
        enterApp();
        return;
      }
      if (form.dataset.formType === "new-inventory") {
        dataService.addInventory({ ...values, stock: Number(values.stock), minimum: Number(values.minimum) }, state.user.name);
        closeModal(); render(); toast("Insumo agregado y registrado en auditoría.");
      } else if (form.dataset.formType === "edit-inventory") {
        dataService.updateInventory(form.dataset.id, { ...values, stock: Number(values.stock), minimum: Number(values.minimum) }, state.user.name);
        closeModal(); render(); toast("Cambios guardados en el inventario.");
      } else if (form.dataset.formType === "new-project") {
        dataService.addProject({ ...values, status: "En diseño" }, state.user.name);
        closeModal(); render(); showPage("projects"); toast("Proyecto creado correctamente.");
      } else if (form.dataset.formType === "project-status") {
        const status = values.status;
        dataService.updateProject(form.dataset.id, { status, progress: statusProgress[status] }, state.user.name);
        closeModal(); render(); toast("Estado del proyecto actualizado.");
      } else if (form.dataset.formType === "new-user") {
        dataService.addUser(values, state.user.name);
        closeModal(); render(); toast("Usuario creado correctamente.");
      } else if (form.dataset.formType === "edit-user") {
        const updated = dataService.updateUser(form.dataset.id, values, state.user.id, state.user.name);
        if (updated.id === state.user.id) {
          state.user = updated;
          sessionStorage.setItem("kotoduo-user", JSON.stringify(updated));
          enterApp();
        } else {
          render();
        }
        closeModal(); toast("Datos del usuario actualizados.");
      }
    } catch (error) {
      console.error("No se pudo completar la operación.", error);
      toast(error.message || "No se pudo guardar el cambio.", "error");
    }
  }

  function enterApp() {
    $("#login-screen").classList.add("is-hidden");
    $("#app-shell").classList.remove("is-hidden");
    $("#user-name").textContent = state.user.name;
    $("#user-role").textContent = state.user.role;
    $("#user-avatar").textContent = state.user.name.charAt(0);
    $(".topbar-avatar").textContent = state.user.name.charAt(0);
    $("#users-nav-link").classList.toggle("is-hidden", state.user.role !== "Administrador");
    $("#today-label").textContent = new Intl.DateTimeFormat("es-CL", { weekday: "long", day: "numeric", month: "long" }).format(new Date());
    render();
    showPage(state.page);
  }

  document.addEventListener("click", event => {
    const navigate = event.target.closest("[data-navigate]");
    if (navigate) { showPage(navigate.dataset.navigate); return; }
    const nav = event.target.closest("[data-page]");
    if (nav) { showPage(nav.dataset.page); return; }
    const action = event.target.closest("[data-action]");
    if (!action) return;
    const id = action.dataset.id;
    if (action.dataset.action === "new-inventory") openInventoryModal(null);
    if (action.dataset.action === "edit-inventory") openInventoryModal(dataService.getAll().inventory.find(item => item.id === id));
    if (action.dataset.action === "delete-inventory") {
      const item = dataService.getAll().inventory.find(entry => entry.id === id);
      if (item && window.confirm(`¿Eliminar "${item.name}" del inventario? Esta acción quedará registrada en auditoría.`)) {
        try { dataService.deleteInventory(id, state.user.name); render(); toast("Insumo eliminado y registrado en auditoría."); }
        catch (error) { console.error(error); toast(error.message, "error"); }
      }
    }
    if (action.dataset.action === "new-project") openProjectModal();
    if (action.dataset.action === "project-status") {
      const project = dataService.getAll().projects.find(entry => entry.id === id);
      if (project) openStatusModal(project);
    }
    if (action.dataset.action === "new-user" && state.user.role === "Administrador") openUserModal(null);
    if (action.dataset.action === "edit-user" && state.user.role === "Administrador") {
      const user = dataService.getAll().users.find(entry => entry.id === id);
      if (user) openUserModal(user);
    }
    if (action.dataset.action === "delete-user" && state.user.role === "Administrador") {
      const user = dataService.getAll().users.find(entry => entry.id === id);
      if (user && window.confirm(`¿Eliminar la cuenta de "${user.name}"? Esta acción quedará registrada en auditoría.`)) {
        try {
          dataService.deleteUser(id, state.user.id, state.user.name);
          render(); toast("Usuario eliminado correctamente.");
        } catch (error) {
          console.error(error);
          toast(error.message, "error");
        }
      }
    }
    if (action.dataset.action === "close-modal") closeModal();
  });

  document.addEventListener("submit", event => {
    if (event.target.id === "login-form" || event.target.id === "modal-form") handleFormSubmit(event);
  });

  document.addEventListener("input", event => {
    if (event.target.id === "inventory-search") {
      const query = event.target.value.trim().toLowerCase();
      document.querySelectorAll("#inventory-page tbody tr[data-inventory-name]").forEach(row => {
        row.classList.toggle("is-hidden", !row.dataset.inventoryName.includes(query));
      });
    }
    if (event.target.id === "users-search") {
      const query = event.target.value.trim().toLowerCase();
      document.querySelectorAll("#users-page tbody tr[data-user-search]").forEach(row => {
        row.classList.toggle("is-hidden", !row.dataset.userSearch.includes(query));
      });
    }
  });

  $("#logout-button").addEventListener("click", () => {
    sessionStorage.removeItem("kotoduo-user");
    state.user = null;
    $("#app-shell").classList.add("is-hidden");
    $("#login-screen").classList.remove("is-hidden");
    $("#password").value = "";
  });
  $("#mobile-menu").addEventListener("click", () => $("#sidebar").classList.toggle("sidebar-open"));
  $("#modal-backdrop").addEventListener("click", event => {
    if (event.target === $("#modal-backdrop")) closeModal();
  });
  document.addEventListener("keydown", event => { if (event.key === "Escape") closeModal(); });

  const savedUser = sessionStorage.getItem("kotoduo-user");
  if (savedUser) {
    try {
      const user = JSON.parse(savedUser);
      const currentUser = dataService.getAll().users.find(entry => entry.id === user.id);
      if (!currentUser) throw new Error("La sesión guardada ya no corresponde a una cuenta activa.");
      state.user = { id: currentUser.id, username: currentUser.username, name: currentUser.name, role: currentUser.role };
      sessionStorage.setItem("kotoduo-user", JSON.stringify(state.user));
      enterApp();
    }
    catch (error) { console.error("Sesión local inválida.", error); sessionStorage.removeItem("kotoduo-user"); }
  }
})();
