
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
        port=int(os.getenv("DB_PORT", 3306)),
        user=os.getenv("DB_USER", "root"),
        password=os.getenv("DB_PASS", ""),
        database=os.getenv("DB_NAME", "agenda_judicial"),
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

# ══════════════════════════════════════════════════
#  HELPERS
# ══════════════════════════════════════════════════
def serial(obj):
    """Convierte fechas a string para JSON."""
    if isinstance(obj, (date, datetime)):
        return obj.isoformat()
    raise TypeError(f"Type {type(obj)} not serializable")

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

def json_serial(rows):
    """Serializa filas con fechas."""
    import json
    return json.loads(json.dumps(rows, default=serial))

# ══════════════════════════════════════════════════
#  VISTAS HTML (Frontend mínimo)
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
    """
    POST /api/login
    Body: { "username": "admin", "password": "admin123" }
    """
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

@app.route("/api/me", methods=["GET"])
@login_required
def api_me():
    user = query("SELECT id, username, nombre, rol FROM usuarios WHERE id = %s",
                 (session["user_id"],), fetchone=True)
    return ok(user)

# ══════════════════════════════════════════════════
#  API — AGENDA
# ══════════════════════════════════════════════════
@app.route("/api/agenda", methods=["GET"])
@login_required
def api_agenda_list():
    """
    GET /api/agenda?fecha=2024-01-07
    Retorna las citas del día con aseguradora, abogado y juzgado.
    """
    fecha = request.args.get("fecha", date.today().isoformat())
    rows  = query("""
        SELECT a.id, a.fecha, a.hora, a.descripcion,
               e.abogado, e.estado,
               as2.nombre AS aseguradora,
               j.nombre   AS juzgado
        FROM agenda a
        JOIN expedientes e  ON a.expediente_id = e.id
        JOIN aseguradoras as2 ON e.aseguradora_id = as2.id
        JOIN juzgados j     ON e.juzgado_id = j.id
        WHERE a.fecha = %s
        ORDER BY a.hora
    """, (fecha,))
    return ok(json_serial(rows))

@app.route("/api/agenda", methods=["POST"])
@login_required
def api_agenda_create():
    """
    POST /api/agenda
    Body: { "expediente_id": 1, "fecha": "2024-01-07", "hora": "09:00", "descripcion": "..." }
    """
    data = request.get_json()
    if not data or not data.get("expediente_id") or not data.get("fecha"):
        return err("expediente_id y fecha son requeridos")

    new_id = query(
        "INSERT INTO agenda (expediente_id, fecha, hora, descripcion) VALUES (%s, %s, %s, %s)",
        (data["expediente_id"], data["fecha"], data.get("hora"), data.get("descripcion")),
        commit=True
    )
    return ok({"id": new_id}, "Cita creada", 201)

@app.route("/api/agenda/<int:id>", methods=["DELETE"])
@login_required
def api_agenda_delete(id):
    query("DELETE FROM agenda WHERE id = %s", (id,), commit=True)
    return ok(msg="Cita eliminada")

# ══════════════════════════════════════════════════
#  API — EXPEDIENTES
# ══════════════════════════════════════════════════
@app.route("/api/expedientes", methods=["GET"])
@login_required
def api_expedientes_list():
    """
    GET /api/expedientes?estado=pendiente&aseguradora_id=1
    """
    estado         = request.args.get("estado")
    aseguradora_id = request.args.get("aseguradora_id")

    sql    = """
        SELECT e.id, e.abogado, e.estado, e.fecha_inicio, e.fecha_cierre, e.notas,
               a.nombre AS aseguradora, j.nombre AS juzgado
        FROM expedientes e
        JOIN aseguradoras a ON e.aseguradora_id = a.id
        JOIN juzgados j     ON e.juzgado_id     = j.id
        WHERE 1=1
    """
    params = []
    if estado:
        sql += " AND e.estado = %s"
        params.append(estado)
    if aseguradora_id:
        sql += " AND e.aseguradora_id = %s"
        params.append(aseguradora_id)
    sql += " ORDER BY e.creado DESC"

    rows = query(sql, params)
    return ok(json_serial(rows))

@app.route("/api/expedientes/<int:id>", methods=["GET"])
@login_required
def api_expediente_get(id):
    row = query("""
        SELECT e.*, a.nombre AS aseguradora, j.nombre AS juzgado
        FROM expedientes e
        JOIN aseguradoras a ON e.aseguradora_id = a.id
        JOIN juzgados j     ON e.juzgado_id     = j.id
        WHERE e.id = %s
    """, (id,), fetchone=True)
    if not row:
        return err("Expediente no encontrado", 404)
    return ok(json_serial(row))

@app.route("/api/expedientes", methods=["POST"])
@login_required
def api_expediente_create():
    """
    POST /api/expedientes
    Body: { "aseguradora_id": 1, "abogado": "Juan", "juzgado_id": 1,
            "estado": "pendiente", "fecha_inicio": "2024-01-07", "notas": "..." }
    """
    data = request.get_json()
    if not data or not data.get("aseguradora_id") or not data.get("abogado") or not data.get("juzgado_id"):
        return err("aseguradora_id, abogado y juzgado_id son requeridos")

    new_id = query(
        """INSERT INTO expedientes
           (aseguradora_id, abogado, juzgado_id, estado, fecha_inicio, notas)
           VALUES (%s, %s, %s, %s, %s, %s)""",
        (data["aseguradora_id"], data["abogado"], data["juzgado_id"],
         data.get("estado", "pendiente"), data.get("fecha_inicio"), data.get("notas")),
        commit=True
    )
    return ok({"id": new_id}, "Expediente creado", 201)

@app.route("/api/expedientes/<int:id>", methods=["PUT"])
@login_required
def api_expediente_update(id):
    """
    PUT /api/expedientes/<id>
    Body: campos a actualizar
    """
    data = request.get_json()
    fields = []
    params = []
    for campo in ["abogado", "estado", "fecha_inicio", "fecha_cierre", "notas", "aseguradora_id", "juzgado_id"]:
        if campo in data:
            fields.append(f"{campo} = %s")
            params.append(data[campo])
    if not fields:
        return err("Nada que actualizar")
    params.append(id)
    query(f"UPDATE expedientes SET {', '.join(fields)} WHERE id = %s", params, commit=True)
    return ok(msg="Expediente actualizado")

@app.route("/api/expedientes/<int:id>", methods=["DELETE"])
@login_required
def api_expediente_delete(id):
    query("DELETE FROM expedientes WHERE id = %s", (id,), commit=True)
    return ok(msg="Expediente eliminado")

# ══════════════════════════════════════════════════
#  API — RESUMEN / ESTADÍSTICAS
# ══════════════════════════════════════════════════
@app.route("/api/resumen", methods=["GET"])
@login_required
def api_resumen():
    """
    GET /api/resumen
    Retorna conteos de expedientes por estado.
    """
    row = query("""
        SELECT
            SUM(estado = 'pendiente')  AS pendientes,
            SUM(estado = 'en_curso')   AS en_curso,
            SUM(estado = 'cerrado')    AS cerrados
        FROM expedientes
    """, fetchone=True)
    return ok(row)

# ══════════════════════════════════════════════════
#  API — ASEGURADORAS
# ══════════════════════════════════════════════════
@app.route("/api/aseguradoras", methods=["GET"])
@login_required
def api_aseguradoras():
    rows = query("SELECT * FROM aseguradoras WHERE activo = 1 ORDER BY nombre")
    return ok(rows)

@app.route("/api/aseguradoras", methods=["POST"])
@login_required
def api_aseguradora_create():
    data = request.get_json()
    if not data or not data.get("nombre"):
        return err("nombre requerido")
    new_id = query("INSERT INTO aseguradoras (nombre) VALUES (%s)", (data["nombre"],), commit=True)
    return ok({"id": new_id}, "Aseguradora creada", 201)

@app.route("/api/aseguradoras/<int:id>", methods=["DELETE"])
@login_required
def api_aseguradora_delete(id):
    query("UPDATE aseguradoras SET activo = 0 WHERE id = %s", (id,), commit=True)
    return ok(msg="Aseguradora desactivada")

# ══════════════════════════════════════════════════
#  API — JUZGADOS
# ══════════════════════════════════════════════════
@app.route("/api/juzgados", methods=["GET"])
@login_required
def api_juzgados():
    rows = query("SELECT * FROM juzgados WHERE activo = 1 ORDER BY nombre")
    return ok(rows)

@app.route("/api/juzgados", methods=["POST"])
@login_required
def api_juzgado_create():
    data = request.get_json()
    if not data or not data.get("nombre"):
        return err("nombre requerido")
    new_id = query("INSERT INTO juzgados (nombre, ciudad) VALUES (%s, %s)",
                   (data["nombre"], data.get("ciudad")), commit=True)
    return ok({"id": new_id}, "Juzgado creado", 201)

# ══════════════════════════════════════════════════
#  API — USUARIOS
# ══════════════════════════════════════════════════
@app.route("/api/usuarios", methods=["GET"])
@login_required
def api_usuarios():
    rows = query("SELECT id, username, nombre, rol, activo, creado FROM usuarios ORDER BY nombre")
    return ok(json_serial(rows))

@app.route("/api/usuarios", methods=["POST"])
@login_required
def api_usuario_create():
    """
    POST /api/usuarios
    Body: { "username": "...", "password": "...", "nombre": "...", "rol": "usuario" }
    """
    data = request.get_json()
    if not data or not data.get("username") or not data.get("password") or not data.get("nombre"):
        return err("username, password y nombre requeridos")

    pw_hash = bcrypt.hashpw(data["password"].encode(), bcrypt.gensalt()).decode()
    try:
        new_id = query(
            "INSERT INTO usuarios (username, password_hash, nombre, rol) VALUES (%s, %s, %s, %s)",
            (data["username"], pw_hash, data["nombre"], data.get("rol", "usuario")),
            commit=True
        )
        return ok({"id": new_id}, "Usuario creado", 201)
    except Exception as e:
        return err(f"Error: {str(e)}")

@app.route("/api/usuarios/<int:id>", methods=["DELETE"])
@login_required
def api_usuario_delete(id):
    query("UPDATE usuarios SET activo = 0 WHERE id = %s", (id,), commit=True)
    return ok(msg="Usuario desactivado")

# ══════════════════════════════════════════════════
#  INICIALIZACIÓN
# ══════════════════════════════════════════════════
def init_admin():
    """Crea el usuario admin con contraseña 'admin123' si no existe."""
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
    app.run(debug=True, port=5000)
