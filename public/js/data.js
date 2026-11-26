// Repositorio de datos: esta capa aísla la persistencia para reemplazar localStorage por una API.
(function () {
  const STORAGE_KEY = "kotoduo-demo-data-v1";
  const DEMO_USER = { id: "user-admin", username: "admin", password: "kotoduo123", name: "Administrador", role: "Administrador" };

  function initialData() {
    const now = new Date();
    const date = (daysAgo, hour) => {
      const value = new Date(now);
      value.setDate(value.getDate() - daysAgo);
      value.setHours(hour || 10, 0, 0, 0);
      return value.toISOString();
    };
    return {
      users: [{ ...DEMO_USER }],
      inventory: [
        { id: "inv-1", name: "Tela Azul", category: "Textil", unit: "metros", stock: 48, minimum: 20, updatedAt: date(0, 9) },
        { id: "inv-2", name: "Tinta Plotter Negra", category: "Impresión", unit: "litros", stock: 4, minimum: 8, updatedAt: date(0, 9) },
        { id: "inv-3", name: "Vinilo Adhesivo", category: "Impresión", unit: "rollos", stock: 16, minimum: 10, updatedAt: date(1, 15) },
        { id: "inv-4", name: "Lienzo PVC", category: "Impresión", unit: "metros", stock: 7, minimum: 12, updatedAt: date(2, 11) }
      ],
      projects: [
        { id: "pro-1", name: "Uniformes Colegio San José", client: "Colegio San José", type: "Confección", status: "En producción", dueDate: date(-18, 12).slice(0, 10), progress: 65, createdAt: date(9, 10) },
        { id: "pro-2", name: "Letrero Municipalidad de Temuco", client: "Municipalidad de Temuco", type: "Letrería", status: "En diseño", dueDate: date(-26, 12).slice(0, 10), progress: 30, createdAt: date(5, 14) },
        { id: "pro-3", name: "Pendón Empresa ABC", client: "Empresa ABC", type: "Publicidad", status: "Listo para entrega", dueDate: date(-4, 12).slice(0, 10), progress: 90, createdAt: date(12, 9) }
      ],
      audit: [
        { id: "aud-1", date: date(0, 9), user: "Administrador", action: "Actualizó stock", resource: "Tela Azul", detail: "Stock actualizado a 48 metros" },
        { id: "aud-2", date: date(1, 15), user: "Administrador", action: "Agregó insumo", resource: "Vinilo Adhesivo", detail: "Se registraron 16 rollos" },
        { id: "aud-3", date: date(2, 11), user: "Administrador", action: "Actualizó stock", resource: "Lienzo PVC", detail: "Stock actualizado a 7 metros" },
        { id: "aud-4", date: date(3, 10), user: "Administrador", action: "Creó proyecto", resource: "Uniformes Colegio San José", detail: "Proyecto creado · Confección" }
      ]
    };
  }

  function read() {
    const saved = localStorage.getItem(STORAGE_KEY);
    if (!saved) {
      const data = initialData();
      write(data);
      return data;
    }
    try {
      const data = JSON.parse(saved);
      if (!Array.isArray(data.users)) {
        data.users = [{ ...DEMO_USER }];
        write(data);
      }
      return data;
    } catch (error) {
      console.error("No se pudieron leer los datos guardados de Kotoduo.", error);
      const data = initialData();
      write(data);
      return data;
    }
  }

  function write(data) {
    localStorage.setItem(STORAGE_KEY, JSON.stringify(data));
  }

  function makeId(prefix) {
    return `${prefix}-${Date.now()}-${Math.random().toString(36).slice(2, 7)}`;
  }

  function record(data, action, resource, detail, user) {
    data.audit.unshift({
      id: makeId("aud"),
      date: new Date().toISOString(),
      user: user || "Administrador",
      action,
      resource,
      detail
    });
  }

  function publicUser(user) {
    return { id: user.id, username: user.username, name: user.name, role: user.role };
  }

  // Interfaz deliberadamente pequeña: la UI no accede directamente al almacenamiento.
  window.KotoduoData = {
    getUser(username, password) {
      const data = read();
      const user = data.users.find(entry =>
        entry.username.toLowerCase() === String(username).trim().toLowerCase() && entry.password === password
      );
      return user ? publicUser(user) : null;
    },
    getAll() {
      return read();
    },
    addUser(user, actor) {
      const data = read();
      const username = String(user.username || "").trim();
      if (data.users.some(entry => entry.username.toLowerCase() === username.toLowerCase())) {
        throw new Error("Ya existe un usuario con ese nombre de acceso.");
      }
      if (!username || !String(user.name || "").trim() || !user.password) throw new Error("Completa todos los campos del usuario.");
      if (String(user.password).length < 6) throw new Error("La contraseña debe tener al menos 6 caracteres.");
      if (!["Administrador", "Colaborador"].includes(user.role)) throw new Error("Selecciona un rol válido.");
      const created = { ...user, id: makeId("user"), username, name: String(user.name).trim() };
      data.users.unshift(created);
      record(data, "Creó usuario", created.name, `Usuario ${created.username} · ${created.role}`, actor);
      write(data);
      return publicUser(created);
    },
    updateUser(id, changes, actorId, actor) {
      const data = read();
      const user = data.users.find(entry => entry.id === id);
      if (!user) throw new Error("No se encontró el usuario que intentas modificar.");
      if (user.id === actorId && changes.role !== user.role) {
        throw new Error("No puedes cambiar el rol de tu propia cuenta.");
      }
      const username = String(changes.username || "").trim();
      if (data.users.some(entry => entry.id !== id && entry.username.toLowerCase() === username.toLowerCase())) {
        throw new Error("Ya existe un usuario con ese nombre de acceso.");
      }
      if (!username || !String(changes.name || "").trim()) throw new Error("Completa el nombre y el usuario.");
      if (!["Administrador", "Colaborador"].includes(changes.role)) throw new Error("Selecciona un rol válido.");
      if (changes.password && String(changes.password).length < 6) throw new Error("La contraseña debe tener al menos 6 caracteres.");
      Object.assign(user, { username, name: String(changes.name).trim(), role: changes.role });
      if (changes.password) user.password = changes.password;
      record(data, "Editó usuario", user.name, `Datos de usuario actualizados · ${user.role}`, actor);
      write(data);
      return publicUser(user);
    },
    deleteUser(id, actorId, actor) {
      const data = read();
      const index = data.users.findIndex(entry => entry.id === id);
      if (index < 0) throw new Error("No se encontró el usuario que intentas eliminar.");
      if (data.users[index].id === actorId) throw new Error("No puedes eliminar tu propia cuenta.");
      const admins = data.users.filter(entry => entry.role === "Administrador").length;
      if (data.users[index].role === "Administrador" && admins <= 1) {
        throw new Error("Debe quedar al menos un usuario administrador.");
      }
      const [removed] = data.users.splice(index, 1);
      record(data, "Eliminó usuario", removed.name, `Usuario ${removed.username} eliminado`, actor);
      write(data);
    },
    addInventory(item, user) {
      const data = read();
      const created = { ...item, id: makeId("inv"), updatedAt: new Date().toISOString() };
      data.inventory.unshift(created);
      record(data, "Agregó insumo", created.name, `Se registraron ${created.stock} ${created.unit}`, user);
      write(data);
      return created;
    },
    updateInventory(id, changes, user) {
      const data = read();
      const item = data.inventory.find(entry => entry.id === id);
      if (!item) throw new Error("No se encontró el insumo que intentas modificar.");
      const previousStock = item.stock;
      Object.assign(item, changes, { updatedAt: new Date().toISOString() });
      const stockChanged = Object.prototype.hasOwnProperty.call(changes, "stock") && Number(changes.stock) !== Number(previousStock);
      const detail = stockChanged
        ? `Stock modificado de ${previousStock} a ${item.stock} ${item.unit}`
        : "Se actualizaron los datos del insumo";
      record(data, stockChanged ? "Modificó stock" : "Editó insumo", item.name, detail, user);
      write(data);
      return item;
    },
    deleteInventory(id, user) {
      const data = read();
      const index = data.inventory.findIndex(entry => entry.id === id);
      if (index < 0) throw new Error("No se encontró el insumo que intentas eliminar.");
      const [item] = data.inventory.splice(index, 1);
      record(data, "Eliminó insumo", item.name, `Insumo eliminado · stock previo ${item.stock} ${item.unit}`, user);
      write(data);
    },
    addProject(project, user) {
      const data = read();
      const created = { ...project, id: makeId("pro"), progress: 0, createdAt: new Date().toISOString() };
      data.projects.unshift(created);
      record(data, "Creó proyecto", created.name, `Proyecto creado · ${created.type}`, user);
      write(data);
      return created;
    },
    updateProject(id, changes, user) {
      const data = read();
      const project = data.projects.find(entry => entry.id === id);
      if (!project) throw new Error("No se encontró el proyecto que intentas modificar.");
      Object.assign(project, changes);
      record(data, "Cambió estado", project.name, `Estado actualizado a ${project.status}`, user);
      write(data);
      return project;
    }
  };
})();
