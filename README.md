# Sistema de Tienda Tecnológica

## Configuración inicial
1. Crear el entorno virtual:
   `powershell
   python -m venv venv
   .\venv\Scripts\activate
   `
2. Instalar dependencias:
   `powershell
   pip install -r requirements.txt
   `
3. Crear la base de datos MySQL y ejecutar el script `db_init.sql` (el puerto es 3306, usuario `root` y sin contraseña).
4. Copiar `env.example` a `.env` (opcional) y ajustar los valores si hay que cambiar el host o el nombre de la base de datos.
5. Si solo quieres abrir el dashboard sin autenticación, fija `SKIP_LOGIN=true` en el `.env`.

---

## Ejecutar la aplicación
`powershell
flask --app app --debug run
`

La interfaz pública incluye páginas independientes en `/`, `/productos`, `/sobre-nosotros` y `/contacto`. El panel de administración disponible en `/dashboard` requiere iniciar sesión (o `SKIP_LOGIN=true`) y permite CRUD de productos, clientes y usuarios. En el CRUD de usuarios solo se gestiona username/email/rol; nunca se muestra la contraseña.
