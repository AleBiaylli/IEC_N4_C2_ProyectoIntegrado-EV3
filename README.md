# Sistema de Gestión Operativa, Inventario y Trazabilidad — Kotoduo

Proyecto desarrollado para la asignatura **Proyecto Integrado (Evaluación N°3)** de la carrera de **Ingeniería en Ciberseguridad** (Sección `IEC-N4-C2`, INACAP Sede Temuco).

La aplicación está diseñada para digitalizar la operación diaria del taller **Kotoduo** (confección, letrería y publicidad), reemplazando el control manual en planillas por una plataforma web y API REST con persistencia en PostgreSQL, control de acceso por roles y trazabilidad auditable.

---

## Integrantes del Equipo

* **Alexander Lagos** — Arquitectura Backend, Base de Datos PostgreSQL, Seguridad y API REST.
* **Benjamín Baraona** — Desarrollo Frontend (Bootstrap 5), Flujos Operativos Web y Pruebas QA.
* **Docente:** Manuel Sánchez Cárcamo

---

## Tecnologías Utilizadas

* **Lenguaje:** Python 3.14.5
* **Framework Web & API:** Django 6.1 + Django REST Framework (DRF)
* **Autenticación y Documentación API:** `djangorestframework-simplejwt` (JWT) + `drf-spectacular` (Swagger UI)
* **Base de Datos:** PostgreSQL (`kotoduo_db`) con `psycopg2-binary`
* **Criptografía:** `bcrypt` (`BCryptSHA256PasswordHasher`) + `hashlib` / `secrets` (`SHA-256 + salt`)
* **Frontend:** Django Templates + Bootstrap 5.3 + Bootstrap Icons
* **Automatización de Respaldos:** PowerShell (`pg_dump` + `manage.py dumpdata`)

---

## Controles de Seguridad Implementados

Dado el enfoque de la carrera, se incorporaron medidas defensivas alineadas con el **OWASP Top 10**:

1. **Almacenamiento seguro de contraseñas:** Hashing mediante `BCryptSHA256PasswordHasher` (factor de costo 12 + *salt* aleatorio único por usuario), evitando el límite de truncamiento de 72 bytes de BCrypt puro.
2. **Control de Acceso Basado en Roles (RBAC):** Segregación de privilegios entre **Administrador** (gestión total, eliminación de registros, exportación CSV y administración de usuarios) y **Colaborador** (operación de inventario, avance de proyectos y consulta de auditoría).
3. **Protección contra fuerza bruta:** Bloqueo automático de la cuenta (`bloqueado_por_intentos = True`) tras **5 intentos fallidos** consecutivos de inicio de sesión.
4. **Bitácora de auditoría con verificación de integridad:** Cada acción crítica genera un registro en `AuditoriaLog` firmado con `SHA-256 + salt` aleatorio en sus metadatos, además de bloquear su edición o eliminación desde el panel administrativo.
5. **Control de concurrencia e inyección:** Consultas parametrizadas mediante el ORM de Django, protección CSRF en formularios web, tokens JWT en la API y transacciones atómicas (`transaction.atomic()` + `select_for_update()`) al actualizar stock.

---

## Estructura del Proyecto

```text
IEC_N4_C2_ProyectoIntegrado-EV3/
├── IEC_N4_C2_ProyectoIntegrado/   # Configuración central de Django (settings, urls, wsgi)
├── api/                           # Modelos ORM, seguridad BCrypt/SHA-256, API REST y Admin
├── apicore/                       # Vistas web, decoradores RBAC y plantillas HTML Bootstrap 5
├── backup_kotoduo.example.ps1     # Plantilla para script automatizado de respaldos PostgreSQL
├── crear_usuarios.py              # Script auxiliar de creación de cuentas iniciales
├── poblar_datos.py                # Script de carga inicial (usuarios, insumos, proyectos y logs)
├── manage.py                      # Utilidad CLI de Django
└── requirements.txt               # Dependencias del proyecto
```

---

## Instalación y Puesta en Marcha (Windows / PowerShell)

### 1. Clonar el repositorio y entrar a la carpeta

```powershell
git clone https://github.com/AleBiaylli/IEC_N4_C2_ProyectoIntegrado-EV3.git
cd IEC_N4_C2_ProyectoIntegrado-EV3
```

### 2. Crear/activar entorno virtual e instalar dependencias

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

### 3. Configurar la base de datos en PostgreSQL

Asegúrate de tener el servicio de PostgreSQL activo en `127.0.0.1:5432` y crea la base de datos desde **pgAdmin 4** o `psql`:

```sql
CREATE DATABASE kotoduo_db WITH ENCODING 'UTF8';
```

*(Verifica que las credenciales de conexión en `IEC_N4_C2_ProyectoIntegrado/settings.py` coincidan con tu instancia local de PostgreSQL).*

### 4. Ejecutar migraciones y poblar datos de prueba

```powershell
python manage.py makemigrations
python manage.py migrate
python poblar_datos.py
```

### 5. Iniciar el servidor de desarrollo

```powershell
python manage.py runserver
```

---

## Rutas Principales y Credenciales de Prueba

Una vez iniciado el servidor, puedes acceder a los siguientes módulos:

* **Portal Web (Login):** `http://127.0.0.1:8000/login/`
* **Dashboard Operativo:** `http://127.0.0.1:8000/dashboard/`
* **Documentación API (Swagger UI):** `http://127.0.0.1:8000/api/docs/`
* **Panel Administrativo Django:** `http://127.0.0.1:8000/admin/`

### Cuentas precargadas (`poblar_datos.py`)

| Usuario | Contraseña | Rol | Permisos principales |
| :--- | :--- | :--- | :--- |
| `alexander.lagos` | `Kotoduo2026!` | **Administrador** | Acceso total, gestión de usuarios, eliminación y exportación CSV. |
| `benjamin.baraona` | `Kotoduo2026!` | **Administrador** | Acceso total, gestión de usuarios, eliminación y exportación CSV. |
| `camila.perez` | `Kotoduo2026!` | **Colaborador** | Gestión de insumos y proyectos; sin acceso a usuarios ni borrado. |

---

## Respaldo Automatizado de Base de Datos

Para habilitar los respaldos locales de PostgreSQL (`.backup`, `.sql` y `.json` en UTF-8):

```powershell
Copy-Item backup_kotoduo.example.ps1 backup_kotoduo.ps1
# Edita backup_kotoduo.ps1 con tu contraseña local de PostgreSQL y ejecútalo:
.\backup_kotoduo.ps1
```

*(Nota: Tanto `backup_kotoduo.ps1` como la carpeta `backups/` están excluidos en `.gitignore` para no exponer credenciales ni volcados de datos en el repositorio).*