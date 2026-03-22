"""
╔══════════════════════════════════════════════════════════════╗
║  SISTEMA DE PROVEEDORES — Flask + API REST (CRUD completo)  ║
║  Python 3.x + Flask + MySQL/MariaDB                         ║
║                                                              ║
║  INSTALAR:                                                   ║
║    pip install flask flask-cors mysql-connector-python       ║
║                bcrypt python-dotenv                          ║
║                                                              ║
║  EJECUTAR:                                                   ║
║    python app_proveedores.py                                 ║
╚══════════════════════════════════════════════════════════════╝
"""

from flask import Flask, request, jsonify, session, render_template, redirect, url_for
from flask_cors import CORS
from dotenv import load_dotenv
import mysql.connector
import bcrypt
import os
from datetime import date, datetime
from functools import wraps

load_dotenv()

app = Flask(__name__)
app.secret_key = os.getenv("SECRET_KEY", "clave_secreta_cambiar_en_produccion")
CORS(app)

# ══════════════════════════════════════════════════
#  CONEXIÓN A BASE DE DATOS
# ══════════════════════════════════════════════════
def get_db():
    return mysql.connector.connect(
        host=os.getenv("DB_HOST", "localhost"),
        port=int(os.getenv("DB_PORT", 3308)),
        user=os.getenv("DB_USER", "root"),
        password=os.getenv("DB_PASS", ""),
        database=os.getenv("DB_NAME", "proveedores_db"),
    )

def query(sql, params=None, fetchone=False, commit=False):
    conn = get_db()
    cur  = conn.cursor(dictionary=True)
    cur.execute(sql, params or ())
    if commit:
        conn.commit()
        result = cur.lastrowid
    elif fetchone:
        result = cur.fetchone()
    else:
        result = cur.fetchall()
    cur.close()
    conn.close()
    return result

def ok(data=None, msg="ok", code=200):
    return jsonify({"status": "ok", "message": msg, "data": data}), code

def err(msg="error", code=400):
    return jsonify({"status": "error", "message": msg}), code

def login_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if "user_id" not in session:
            return err("No autorizado", 401)
        return f(*args, **kwargs)
    return decorated

# ══════════════════════════════════════════════════
#  VISTAS HTML
# ══════════════════════════════════════════════════
@app.route("/")
def index():
    if "user_id" in session:
        return redirect(url_for("dashboard"))
    return render_template("login.html")

@app.route("/dashboard")
def dashboard():
    if "user_id" not in session:
        return redirect(url_for("index"))
    return render_template("dashboard.html", usuario=session.get("nombre"))

# ══════════════════════════════════════════════════
#  API — AUTENTICACIÓN
# ══════════════════════════════════════════════════
@app.route("/api/login", methods=["POST"])
def api_login():
    data = request.get_json()
    if not data or not data.get("username") or not data.get("password"):
        return err("username y password requeridos")

    user = query(
        "SELECT * FROM usuarios WHERE username = %s AND activo = 1",
        (data["username"],), fetchone=True
    )
    if not user:
        return err("Credenciales inválidas", 401)

    if not bcrypt.checkpw(data["password"].encode(), user["password_hash"].encode()):
        return err("Credenciales inválidas", 401)

    session["user_id"] = user["id"]
    session["nombre"]  = user["nombre"]
    session["rol"]     = user["rol"]
    return ok({"id": user["id"], "nombre": user["nombre"], "rol": user["rol"]}, "Login exitoso")

@app.route("/api/logout", methods=["POST"])
def api_logout():
    session.clear()
    return ok(msg="Sesión cerrada")

# ══════════════════════════════════════════════════
#  API — PROVEEDORES (CRUD COMPLETO)
# ══════════════════════════════════════════════════

# ── CREATE ────────────────────────────────────────
@app.route("/api/proveedores", methods=["POST"])
@login_required
def crear_proveedor():
    """
    POST /api/proveedores
    Body: { "nombre": "...", "ruc": "...", "telefono": "...",
            "email": "...", "direccion": "...", "categoria_id": 1 }
    """
    data = request.get_json()
    if not data or not data.get("nombre"):
        return err("El campo 'nombre' es requerido")

    new_id = query(
        """INSERT INTO proveedores (nombre, ruc, telefono, email, direccion, categoria_id)
           VALUES (%s, %s, %s, %s, %s, %s)""",
        (data["nombre"], data.get("ruc"), data.get("telefono"),
         data.get("email"), data.get("direccion"), data.get("categoria_id")),
        commit=True
    )
    return ok({"id": new_id}, "Proveedor creado exitosamente", 201)

# ── READ (todos) ──────────────────────────────────
@app.route("/api/proveedores", methods=["GET"])
@login_required
def listar_proveedores():
    """
    GET /api/proveedores
    Filtros opcionales: ?categoria_id=1&activo=1&buscar=nombre
    """
    categoria_id = request.args.get("categoria_id")
    buscar       = request.args.get("buscar")

    sql    = """
        SELECT p.id, p.nombre, p.ruc, p.telefono, p.email,
               p.direccion, p.activo, p.creado,
               c.nombre AS categoria
        FROM proveedores p
        LEFT JOIN categorias c ON p.categoria_id = c.id
        WHERE p.activo = 1
    """
    params = []
    if categoria_id:
        sql += " AND p.categoria_id = %s"
        params.append(categoria_id)
    if buscar:
        sql += " AND p.nombre LIKE %s"
        params.append(f"%{buscar}%")
    sql += " ORDER BY p.nombre"

    rows = query(sql, params)
    return ok(rows)

# ── READ (uno) ────────────────────────────────────
@app.route("/api/proveedores/<int:id>", methods=["GET"])
@login_required
def obtener_proveedor(id):
    """
    GET /api/proveedores/<id>
    Retorna un proveedor con sus productos.
    """
    proveedor = query("""
        SELECT p.*, c.nombre AS categoria
        FROM proveedores p
        LEFT JOIN categorias c ON p.categoria_id = c.id
        WHERE p.id = %s
    """, (id,), fetchone=True)

    if not proveedor:
        return err("Proveedor no encontrado", 404)

    productos = query(
        "SELECT * FROM productos WHERE proveedor_id = %s AND activo = 1",
        (id,)
    )
    proveedor["productos"] = productos
    return ok(proveedor)

# ── UPDATE ────────────────────────────────────────
@app.route("/api/proveedores/<int:id>", methods=["PUT"])
@login_required
def actualizar_proveedor(id):
    """
    PUT /api/proveedores/<id>
    Body: campos a actualizar (nombre, ruc, telefono, email, direccion, categoria_id)
    """
    data = request.get_json()
    if not data:
        return err("No se enviaron datos")

    campos = []
    params = []
    for campo in ["nombre", "ruc", "telefono", "email", "direccion", "categoria_id"]:
        if campo in data:
            campos.append(f"{campo} = %s")
            params.append(data[campo])

    if not campos:
        return err("No hay campos válidos para actualizar")

    params.append(id)
    query(f"UPDATE proveedores SET {', '.join(campos)} WHERE id = %s", params, commit=True)
    return ok(msg="Proveedor actualizado exitosamente")

# ── DELETE ────────────────────────────────────────
@app.route("/api/proveedores/<int:id>", methods=["DELETE"])
@login_required
def eliminar_proveedor(id):
    """
    DELETE /api/proveedores/<id>
    Elimina lógicamente (activo = 0).
    """
    proveedor = query("SELECT id FROM proveedores WHERE id = %s", (id,), fetchone=True)
    if not proveedor:
        return err("Proveedor no encontrado", 404)

    query("UPDATE proveedores SET activo = 0 WHERE id = %s", (id,), commit=True)
    return ok(msg="Proveedor eliminado exitosamente")

# ══════════════════════════════════════════════════
#  API — PRODUCTOS (CRUD COMPLETO)
# ══════════════════════════════════════════════════

@app.route("/api/productos", methods=["POST"])
@login_required
def crear_producto():
    """POST /api/productos — Body: { proveedor_id, nombre, precio, stock }"""
    data = request.get_json()
    if not data or not data.get("proveedor_id") or not data.get("nombre"):
        return err("proveedor_id y nombre son requeridos")

    new_id = query(
        "INSERT INTO productos (proveedor_id, nombre, precio, stock) VALUES (%s, %s, %s, %s)",
        (data["proveedor_id"], data["nombre"], data.get("precio", 0), data.get("stock", 0)),
        commit=True
    )
    return ok({"id": new_id}, "Producto creado", 201)

@app.route("/api/productos", methods=["GET"])
@login_required
def listar_productos():
    """GET /api/productos?proveedor_id=1"""
    proveedor_id = request.args.get("proveedor_id")
    sql = """
        SELECT pr.*, p.nombre AS proveedor
        FROM productos pr
        JOIN proveedores p ON pr.proveedor_id = p.id
        WHERE pr.activo = 1
    """
    params = []
    if proveedor_id:
        sql += " AND pr.proveedor_id = %s"
        params.append(proveedor_id)
    sql += " ORDER BY pr.nombre"
    return ok(query(sql, params))

@app.route("/api/productos/<int:id>", methods=["PUT"])
@login_required
def actualizar_producto(id):
    """PUT /api/productos/<id>"""
    data = request.get_json()
    campos, params = [], []
    for campo in ["nombre", "precio", "stock"]:
        if campo in data:
            campos.append(f"{campo} = %s")
            params.append(data[campo])
    if not campos:
        return err("Nada que actualizar")
    params.append(id)
    query(f"UPDATE productos SET {', '.join(campos)} WHERE id = %s", params, commit=True)
    return ok(msg="Producto actualizado")

@app.route("/api/productos/<int:id>", methods=["DELETE"])
@login_required
def eliminar_producto(id):
    """DELETE /api/productos/<id>"""
    query("UPDATE productos SET activo = 0 WHERE id = %s", (id,), commit=True)
    return ok(msg="Producto eliminado")

# ══════════════════════════════════════════════════
#  API — CATEGORÍAS
# ══════════════════════════════════════════════════
@app.route("/api/categorias", methods=["GET"])
@login_required
def listar_categorias():
    return ok(query("SELECT * FROM categorias WHERE activo = 1 ORDER BY nombre"))

@app.route("/api/categorias", methods=["POST"])
@login_required
def crear_categoria():
    data = request.get_json()
    if not data or not data.get("nombre"):
        return err("nombre requerido")
    new_id = query("INSERT INTO categorias (nombre) VALUES (%s)", (data["nombre"],), commit=True)
    return ok({"id": new_id}, "Categoría creada", 201)

# ══════════════════════════════════════════════════
#  API — RESUMEN
# ══════════════════════════════════════════════════
@app.route("/api/resumen", methods=["GET"])
@login_required
def resumen():
    row = query("""
        SELECT
            (SELECT COUNT(*) FROM proveedores WHERE activo = 1) AS total_proveedores,
            (SELECT COUNT(*) FROM productos   WHERE activo = 1) AS total_productos,
            (SELECT COUNT(*) FROM categorias  WHERE activo = 1) AS total_categorias
    """, fetchone=True)
    return ok(row)

# ══════════════════════════════════════════════════
#  INICIALIZACIÓN
# ══════════════════════════════════════════════════
def init_admin():
    try:
        user = query("SELECT id FROM usuarios WHERE username = 'admin'", fetchone=True)
        if user:
            pw_hash = bcrypt.hashpw(b"admin123", bcrypt.gensalt()).decode()
            query("UPDATE usuarios SET password_hash = %s WHERE username = 'admin'",
                  (pw_hash,), commit=True)
            print("✅ Admin inicializado — usuario: admin | contraseña: admin123")
    except Exception as e:
        print(f"⚠️  init_admin: {e}")

if __name__ == "__main__":
    init_admin()
    app.run(debug=True, port=5001)
