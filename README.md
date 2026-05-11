# NutriRecord — Sistema Nutricional

Sistema web de recolección de datos nutricionales con login multiusuario,
base de datos compartida y exportación a Excel.

---

## Cómo publicarlo en Railway (gratis, sin saber programar)

### Paso 1 — Crear cuenta en GitHub
1. Ir a https://github.com
2. Crear cuenta gratuita

### Paso 2 — Subir el proyecto
1. En GitHub, hacer clic en "＋ New repository"
2. Nombre: `nutrirecord`
3. Clic en "Create repository"
4. Subir todos estos archivos (arrastrar a la página)

### Paso 3 — Publicar en Railway
1. Ir a https://railway.app
2. Iniciar sesión con la cuenta de GitHub
3. Clic en "New Project"
4. Seleccionar "Deploy from GitHub repo"
5. Elegir el repositorio `nutrirecord`
6. Railway detecta Python automáticamente y despliega

### Paso 4 — Configurar variables de entorno (opcional pero recomendado)
En Railway → tu proyecto → Variables, agregar:
- `SECRET_KEY` = cualquier texto largo (ej: `mi-clave-secreta-2024-nutrirecord`)

### Paso 5 — Acceder
Railway genera una URL tipo: `https://nutrirecord-production.up.railway.app`
¡Esa URL se puede usar desde cualquier computadora o celular!

---

## Credenciales iniciales

- **Usuario:** `admin`
- **Contraseña:** `admin123`

⚠️ **IMPORTANTE:** Cambiar la contraseña del admin inmediatamente después del primer acceso.

---

## Crear usuarios adicionales

1. Ingresar como admin
2. Ir a la pestaña "⚙ Admin"
3. Clic en "＋ Nuevo usuario"
4. Asignar rol:
   - **nutricionista** — puede crear y ver registros, borrar los propios
   - **admin** — puede hacer todo, incluyendo borrar cualquier registro y gestionar usuarios

---

## Roles y permisos

| Acción                        | Nutricionista | Admin |
|-------------------------------|:---:|:---:|
| Crear registros               | ✓   | ✓   |
| Ver todos los registros       | ✓   | ✓   |
| Borrar sus propios registros  | ✓   | ✓   |
| Borrar registros de otros     |     | ✓   |
| Borrar todos los registros    |     | ✓   |
| Exportar Excel                | ✓   | ✓   |
| Gestionar usuarios            |     | ✓   |
| Cambiar propia contraseña     | ✓   | ✓   |

---

## Archivos del proyecto

```
nutrirecord-app/
├── app.py              ← Servidor principal (Python/Flask)
├── requirements.txt    ← Librerías necesarias
├── Procfile            ← Instrucciones para Railway
├── railway.toml        ← Configuración Railway
├── README.md           ← Este archivo
└── templates/
    ├── login.html      ← Página de inicio de sesión
    └── app.html        ← Aplicación principal
```

---

## Soporte técnico

El archivo `nutrirecord.db` se crea automáticamente al iniciar el servidor
y contiene todos los datos. Railway incluye almacenamiento persistente.
