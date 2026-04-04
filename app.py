import hashlib
import hmac
import os
from datetime import datetime
from functools import wraps
from typing import Optional

from flask import Flask, flash, redirect, render_template, request, url_for
from flask_login import LoginManager, UserMixin, current_user, login_required, login_user, logout_user
import pymysql.cursors

from config import Config

app = Flask(__name__)
app.config.from_object(Config)

login_manager = LoginManager(app)
login_manager.login_view = "login"
login_manager.login_message_category = "info"


def maybe_login_required(func):
    """Decora las vistas con login solo si no se ignoró el login por config."""
    if app.config.get("SKIP_LOGIN"):
        @wraps(func)
        def allow(*args, **kwargs):
            return func(*args, **kwargs)

        return allow

    return login_required(func)


class User(UserMixin):
    def __init__(self, record: dict):
        self.id = record["id"]
        self.username = record["username"]
        self.email = record.get("email")


def get_db_connection():
    return pymysql.connect(
        host=app.config["DATABASE_HOST"],
        port=app.config["DATABASE_PORT"],
        user=app.config["DATABASE_USER"],
        password=app.config["DATABASE_PASSWORD"],
        db=app.config["DATABASE_NAME"],
        cursorclass=pymysql.cursors.DictCursor,
        autocommit=True,
    )


@login_manager.user_loader
def load_user(user_id):
    with get_db_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute("SELECT id, username, email FROM users WHERE id=%s", (user_id,))
            record = cursor.fetchone()
            if record:
                return User(record)
    return None


@app.context_processor
def inject_defaults():
    return {"current_year": datetime.utcnow().year}


def hash_password(password: str) -> str:
    salt = os.urandom(16)
    iterations = 200_000
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, iterations)
    return f"{iterations}${salt.hex()}${digest.hex()}"


def verify_password(stored_hash: str, provided_password: str) -> bool:
    try:
        iterations, salt_hex, digest_hex = stored_hash.split("$")
    except ValueError:
        return False
    computed = hashlib.pbkdf2_hmac(
        "sha256", provided_password.encode("utf-8"), bytes.fromhex(salt_hex), int(iterations)
    )
    return hmac.compare_digest(computed.hex(), digest_hex)


def parse_decimal(value: str | None, default: float = 0.0) -> float:
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


def parse_int(value: str | None, default: int = 0) -> int:
    try:
        return int(value)
    except (TypeError, ValueError):
        return default


def get_user_by_username(username: str) -> Optional[dict]:
    with get_db_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute("SELECT * FROM users WHERE username=%s", (username,))
            return cursor.fetchone()


def ensure_default_admin():
    with get_db_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute("SELECT COUNT(*) AS total FROM users")
            total = cursor.fetchone()["total"]
            if total == 0:
                cursor.execute(
                    "INSERT INTO users (username, password_hash, email, role) VALUES (%s, %s, %s, %s)",
                    ("admin", hash_password("Admin123!"), "admin@tienda.ec", "admin"),
                )


@app.before_request
def prepare_user():
    ensure_default_admin()


def fetch_products(limit: int | None = None) -> list[dict]:
    with get_db_connection() as connection:
        with connection.cursor() as cursor:
            query = "SELECT id, nombre, descripcion, categoria, precio, stock, imagen_url FROM products ORDER BY id DESC"
            if limit:
                query = f"{query} LIMIT %s"
                cursor.execute(query, (limit,))
            else:
                cursor.execute(query)
            return cursor.fetchall()


def get_product(product_id: int) -> Optional[dict]:
    with get_db_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute("SELECT * FROM products WHERE id=%s", (product_id,))
            return cursor.fetchone()


def fetch_clients() -> list[dict]:
    with get_db_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute("SELECT id, nombre, email, telefono, direccion FROM clients ORDER BY id DESC")
            return cursor.fetchall()


def fetch_users() -> list[dict]:
    with get_db_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute("SELECT id, username, email, role, created_at FROM users ORDER BY id DESC")
            return cursor.fetchall()


def get_user(user_id: int) -> Optional[dict]:
    with get_db_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute("SELECT id, username, email, role FROM users WHERE id=%s", (user_id,))
            return cursor.fetchone()


def get_client(client_id: int) -> Optional[dict]:
    with get_db_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute("SELECT * FROM clients WHERE id=%s", (client_id,))
            return cursor.fetchone()


def save_contact_message(nombre: str, correo: str, mensaje: str) -> None:
    with get_db_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                """INSERT INTO contact_messages (nombre, correo, mensaje)
                VALUES (%s, %s, %s)""",
                (nombre, correo, mensaje),
            )


@app.before_request
def protect_private_routes():
    if app.config.get("SKIP_LOGIN"):
        return None

    endpoint = request.endpoint or ""
    private_endpoints = endpoint.startswith("dashboard") or endpoint == "logout"
    if private_endpoints and not current_user.is_authenticated:
        return redirect(url_for("login", next=request.url))

    return None


@app.route("/")
def home():
    productos = fetch_products(limit=4)
    return render_template("home.html", products=productos)


@app.route("/productos")
def page_productos():
    productos = fetch_products()
    return render_template("product_list.html", products=productos)


@app.route("/sobre-nosotros")
def page_about():
    return render_template("about.html")


@app.route("/contacto", methods=["GET", "POST"])
def page_contact():
    form_data = {"nombre": "", "correo": "", "mensaje": ""}

    if request.method == "POST":
        nombre = request.form.get("nombre", "").strip()
        correo = request.form.get("correo", "").strip()
        mensaje = request.form.get("mensaje", "").strip()
        form_data = {"nombre": nombre, "correo": correo, "mensaje": mensaje}

        if not nombre or not correo or not mensaje:
            flash("Completa nombre, correo y mensaje para enviar el formulario.", "warning")
            return render_template("contact.html", form_data=form_data)

        save_contact_message(nombre, correo, mensaje)
        flash("Mensaje enviado correctamente. Te responderemos pronto.", "success")
        return redirect(url_for("page_contact"))

    return render_template("contact.html", form_data=form_data)


@app.route("/login", methods=["GET", "POST"])
def login():
    if app.config.get("SKIP_LOGIN"):
        return redirect(url_for("dashboard"))

    if current_user.is_authenticated:
        return redirect(url_for("dashboard"))

    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        user_record = get_user_by_username(username)
        if user_record and verify_password(user_record["password_hash"], password):
            login_user(User(user_record))
            next_page = request.args.get("next") or url_for("dashboard")
            return redirect(next_page)
        flash("Usuario o contraseña inválidos", "warning")

    return render_template("login.html")


@app.route("/logout")
@maybe_login_required
def logout():
    logout_user()
    flash("Sesión cerrada correctamente", "info")
    return redirect(url_for("home"))


@app.route("/dashboard")
@maybe_login_required
def dashboard():
    summary = {}
    with get_db_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute("SELECT COUNT(*) AS total FROM products")
            summary["productos"] = cursor.fetchone()["total"]
            cursor.execute("SELECT COUNT(*) AS total FROM clients")
            summary["clientes"] = cursor.fetchone()["total"]
            cursor.execute("SELECT username, created_at FROM users ORDER BY created_at DESC LIMIT 1")
            summary["ultimo_usuario"] = cursor.fetchone()

    return render_template("dashboard_home.html", summary=summary)


@app.route("/dashboard/products", methods=["GET", "POST"])
@maybe_login_required
def dashboard_products():
    edit_item = None
    if request.method == "POST":
        action = request.form.get("action")
        nombre = request.form.get("nombre", "").strip()
        descripcion = request.form.get("descripcion", "").strip()
        categoria = request.form.get("categoria", "").strip()
        precio = parse_decimal(request.form.get("precio"))
        stock = parse_int(request.form.get("stock"))
        imagen_url = request.form.get("imagen_url", "").strip()

        with get_db_connection() as connection:
            with connection.cursor() as cursor:
                if action == "create":
                    cursor.execute(
                        """INSERT INTO products (nombre, descripcion, categoria, precio, stock, imagen_url)
                        VALUES (%s, %s, %s, %s, %s, %s)""",
                        (nombre, descripcion, categoria, precio, stock, imagen_url),
                    )
                    flash("Producto creado correctamente", "success")
                elif action == "update":
                    product_id = request.form.get("product_id")
                    if not product_id:
                        flash("Debe seleccionar un producto para editar", "warning")
                    else:
                        cursor.execute(
                            """UPDATE products SET nombre=%s, descripcion=%s, categoria=%s,
                            precio=%s, stock=%s, imagen_url=%s WHERE id=%s""",
                            (nombre, descripcion, categoria, precio, stock, imagen_url, product_id),
                        )
                        flash("Producto actualizado", "success")
                elif action == "delete":
                    product_id = request.form.get("product_id")
                    if not product_id:
                        flash("No se encontró el producto para eliminar", "warning")
                    else:
                        cursor.execute("DELETE FROM products WHERE id=%s", (product_id,))
                        flash("Producto eliminado", "info")

        return redirect(url_for("dashboard_products"))

    edit_id = request.args.get("edit")
    if edit_id:
        edit_item = get_product(int(edit_id))

    return render_template(
        "dashboard_products.html",
        products=fetch_products(),
        edit_product=edit_item,
    )


@app.route("/dashboard/clients", methods=["GET", "POST"])
@maybe_login_required
def dashboard_clients():
    edit_item = None
    if request.method == "POST":
        action = request.form.get("action")
        nombre = request.form.get("nombre", "").strip()
        email = request.form.get("email", "").strip()
        telefono = request.form.get("telefono", "").strip()
        direccion = request.form.get("direccion", "").strip()
        notas = request.form.get("notas", "").strip()

        with get_db_connection() as connection:
            with connection.cursor() as cursor:
                if action == "create":
                    cursor.execute(
                        """INSERT INTO clients (nombre, email, telefono, direccion, notas)
                        VALUES (%s, %s, %s, %s, %s)""",
                        (nombre, email, telefono, direccion, notas),
                    )
                    flash("Cliente creado", "success")
                elif action == "update":
                    client_id = request.form.get("client_id")
                    if not client_id:
                        flash("Debe seleccionar un cliente", "warning")
                    else:
                        cursor.execute(
                            """UPDATE clients SET nombre=%s, email=%s, telefono=%s, direccion=%s, notas=%s
                            WHERE id=%s""",
                            (nombre, email, telefono, direccion, notas, client_id),
                        )
                        flash("Cliente actualizado", "success")
                elif action == "delete":
                    client_id = request.form.get("client_id")
                    if not client_id:
                        flash("No se encontró el cliente para eliminar", "warning")
                    else:
                        cursor.execute("DELETE FROM clients WHERE id=%s", (client_id,))
                        flash("Cliente eliminado", "info")

        return redirect(url_for("dashboard_clients"))

    edit_id = request.args.get("edit")
    if edit_id:
        edit_item = get_client(int(edit_id))

    return render_template(
        "dashboard_clients.html",
        clients=fetch_clients(),
        edit_client=edit_item,
    )


@app.route("/dashboard/users", methods=["GET", "POST"])
@maybe_login_required
def dashboard_users():
    edit_item = None
    if request.method == "POST":
        action = request.form.get("action")
        username = request.form.get("username", "").strip()
        email = request.form.get("email", "").strip()
        role = request.form.get("role", "staff").strip()
        password = request.form.get("password", "").strip()

        with get_db_connection() as connection:
            with connection.cursor() as cursor:
                if action == "create":
                    if not password:
                        flash("La contraseña es obligatoria para crear un usuario", "warning")
                    else:
                        cursor.execute(
                            """INSERT INTO users (username, password_hash, email, role)
                            VALUES (%s, %s, %s, %s)""",
                            (username, hash_password(password), email, role),
                        )
                        flash("Usuario creado", "success")
                elif action == "update":
                    user_id = request.form.get("user_id")
                    if not user_id:
                        flash("Debes seleccionar un usuario para editar", "warning")
                    else:
                        if password:
                            cursor.execute(
                                """UPDATE users SET username=%s, email=%s, role=%s, password_hash=%s WHERE id=%s""",
                                (username, email, role, hash_password(password), user_id),
                            )
                        else:
                            cursor.execute(
                                """UPDATE users SET username=%s, email=%s, role=%s WHERE id=%s""",
                                (username, email, role, user_id),
                            )
                        flash("Usuario actualizado", "success")
                elif action == "delete":
                    user_id = request.form.get("user_id")
                    if not user_id:
                        flash("Elige un usuario para borrar", "warning")
                    else:
                        cursor.execute("DELETE FROM users WHERE id=%s", (user_id,))
                        flash("Usuario eliminado", "info")

        return redirect(url_for("dashboard_users"))

    edit_id = request.args.get("edit")
    if edit_id:
        edit_item = get_user(int(edit_id))

    return render_template(
        "dashboard_users.html",
        users=fetch_users(),
        edit_user=edit_item,
    )


@app.errorhandler(404)
def not_found(error):
    return (
        render_template(
            "error.html",
            status_code=404,
            title="Ruta no encontrada",
            message="La ruta que intentas abrir no existe o fue movida.",
        ),
        404,
    )


@app.errorhandler(500)
def internal_error(error):
    return (
        render_template(
            "error.html",
            status_code=500,
            title="Error interno",
            message="Ocurrió un problema inesperado. Intenta de nuevo en unos minutos.",
        ),
        500,
    )


if __name__ == "__main__":
    app.run(debug=True)
