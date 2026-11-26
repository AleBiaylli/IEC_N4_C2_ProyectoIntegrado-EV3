# Kotoduo · Gestión de operaciones

Prototipo académico para apoyar el control de inventario, el seguimiento de proyectos y la trazabilidad de movimientos en una empresa de publicidad, confección y fabricación de letreros. **No es una tienda ni un ecommerce.**

## Arquitectura

La aplicación separa la interfaz, las reglas de presentación y el acceso a los datos. En esta demo los datos viven en el navegador; Express entrega los archivos web y ofrece una ruta de estado. Esta separación permite reemplazar el almacenamiento local por una API y una base de datos en una etapa posterior.

```text
kotoduo/
├── package.json
├── server.js
├── README.md
└── public/
    ├── index.html
    ├── styles.css
    └── js/
        ├── app.js
        └── data.js
```

### Frontend

- `public/index.html`: estructura de la aplicación y pantallas de login, dashboard, inventario, proyectos, auditoría y usuarios.
- `public/styles.css`: diseño adaptable para escritorio y dispositivos móviles.
- `public/js/app.js`: navegación, renderizado, formularios, validación de acceso y eventos de la interfaz.
- `public/js/data.js`: repositorio de datos del navegador. `app.js` usa exclusivamente sus métodos en vez de leer y escribir `localStorage` directamente.

### Backend

- `server.js`: servidor Node.js + Express que sirve `public/` y expone `GET /api/health`.
- El inicio de sesión de esta demo es simulado en el frontend. Para producción, la autenticación, las autorizaciones y las operaciones deben validarse en el servidor. No se deben guardar contraseñas en texto plano ni confiar en roles enviados por el cliente.
- Próximo paso: agregar rutas REST (por ejemplo, `/api/inventory`, `/api/projects`, `/api/audit`) y hacer que el repositorio del frontend consuma esas rutas en lugar de `localStorage`.

### Base de datos

- En esta demo, `localStorage` conserva inventario, proyectos y auditoría después de actualizar el navegador. `sessionStorage` mantiene la sesión de demostración hasta cerrar sesión o cerrar la pestaña.
- Para migrar a PostgreSQL se pueden crear tablas `users`, `inventory_items`, `projects` y `audit_logs`, con claves primarias, fechas y relaciones. `audit_logs` debe conservar usuario, acción, recurso afectado, detalle y fecha.
- La capa `KotoduoData` en `public/js/data.js` es el punto de sustitución: en el siguiente paso se implementaría el mismo conjunto de operaciones contra una API respaldada por PostgreSQL. La base de datos real y la autorización quedarían en el backend, nunca en el navegador.

## Funcionalidades

- Dashboard con proyectos activos, insumos bajo el nivel mínimo y movimientos recientes.
- Inventario con alta, edición, ajuste de stock, búsqueda y eliminación.
- Cada alta, edición, cambio de stock o eliminación de inventario agrega automáticamente una entrada a auditoría.
- Proyectos con creación, estados y progreso asociado.
- Cambios de estado de proyectos también quedan registrados.
- Usuarios con creación, edición, eliminación y roles de administrador/colaborador. Solo administradores ven el apartado de gestión.
- Persistencia local para la demostración.

## Requisitos

- Node.js 18 o superior
- npm

## Ejecutar

Desde la carpeta del proyecto:

```bash
npm install
npm start
```

Abre [http://localhost:3000](http://localhost:3000). La ruta de estado del servidor está disponible en [http://localhost:3000/api/health](http://localhost:3000/api/health).

### Credenciales de demostración

- Usuario: `admin`
- Contraseña: `kotoduo123`

Los datos iniciales se crean automáticamente al abrir la aplicación por primera vez y se mantienen en el navegador. Para reiniciar la demo, borra la clave `kotoduo-demo-data-v1` del almacenamiento local del sitio; también puedes cerrar la sesión con el botón de perfil.

> **Alcance de seguridad:** es un prototipo local para exposición académica, no un sistema listo para producción. La autenticación y los datos de sesión son simulados en el cliente.
> Las cuentas creadas y sus contraseñas se guardan en `localStorage` de este navegador para la demo; no uses contraseñas reales. Para producción, usa autenticación en el servidor y almacenamiento seguro de credenciales.
