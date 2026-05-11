import os, json, sqlite3
from datetime import datetime
from flask import Flask, request, jsonify, session, redirect, url_for, render_template, send_file
from werkzeug.security import generate_password_hash, check_password_hash
from functools import wraps
import io, openpyxl
from openpyxl.styles import Font, PatternFill, Alignment

app = Flask(__name__)
app.secret_key = os.environ.get('SECRET_KEY', 'nutrirecord-secret-2024-ilc')

DB_PATH = os.environ.get('DB_PATH', 'nutrirecord.db')

# ─── DB INIT ────────────────────────────────────────────
def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db()
    c = conn.cursor()
    c.execute('''CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT UNIQUE NOT NULL,
        password TEXT NOT NULL,
        nombre TEXT,
        rol TEXT DEFAULT 'nutricionista',
        activo INTEGER DEFAULT 1,
        created_at TEXT
    )''')
    c.execute('''CREATE TABLE IF NOT EXISTS registros (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER,
        data TEXT NOT NULL,
        created_at TEXT,
        updated_at TEXT,
        FOREIGN KEY(user_id) REFERENCES users(id)
    )''')
    # Usuario admin por defecto
    existing = c.execute("SELECT id FROM users WHERE username='admin'").fetchone()
    if not existing:
        c.execute("INSERT INTO users (username,password,nombre,rol,activo,created_at) VALUES (?,?,?,?,?,?)",
            ('admin', generate_password_hash('admin123'), 'Administrador', 'admin', 1, datetime.now().isoformat()))
    conn.commit()
    conn.close()

# ─── AUTH ────────────────────────────────────────────────
def login_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if 'user_id' not in session:
            return jsonify({'error': 'No autenticado'}), 401
        return f(*args, **kwargs)
    return decorated

def admin_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if 'user_id' not in session:
            return jsonify({'error': 'No autenticado'}), 401
        if session.get('rol') != 'admin':
            return jsonify({'error': 'Sin permisos'}), 403
        return f(*args, **kwargs)
    return decorated

# ─── RUTAS ──────────────────────────────────────────────
@app.route('/')
def index():
    if 'user_id' not in session:
        return redirect('/login')
    return render_template('app.html')

@app.route('/login')
def login_page():
    if 'user_id' in session:
        return redirect('/')
    return render_template('login.html')

# API AUTH
@app.route('/api/login', methods=['POST'])
def api_login():
    data = request.json
    conn = get_db()
    user = conn.execute("SELECT * FROM users WHERE username=? AND activo=1", (data.get('username',''),)).fetchone()
    conn.close()
    if not user or not check_password_hash(user['password'], data.get('password','')):
        return jsonify({'error': 'Usuario o contraseña incorrectos'}), 401
    session.permanent = True
    session['user_id'] = user['id']
    session['username'] = user['username']
    session['nombre'] = user['nombre']
    session['rol'] = user['rol']
    return jsonify({'ok': True, 'nombre': user['nombre'], 'rol': user['rol'], 'username': user['username']})

@app.route('/api/logout', methods=['POST'])
def api_logout():
    session.clear()
    return jsonify({'ok': True})

@app.route('/api/me')
def api_me():
    if 'user_id' not in session:
        return jsonify({'autenticado': False}), 401
    return jsonify({'autenticado': True, 'nombre': session.get('nombre'), 'rol': session.get('rol'), 'username': session.get('username')})

# API REGISTROS
@app.route('/api/registros', methods=['GET'])
@login_required
def get_registros():
    conn = get_db()
    rows = conn.execute(
        "SELECT r.id, r.data, r.created_at, r.updated_at, u.nombre as creado_por FROM registros r LEFT JOIN users u ON r.user_id=u.id ORDER BY r.created_at DESC"
    ).fetchall()
    conn.close()
    result = []
    for row in rows:
        try:
            d = json.loads(row['data'])
            d['_db_id'] = row['id']
            d['_creado_por'] = row['creado_por']
            d['_created_at'] = row['created_at']
            result.append(d)
        except:
            pass
    return jsonify(result)

@app.route('/api/registros', methods=['POST'])
@login_required
def create_registro():
    data = request.json
    now = datetime.now().isoformat()
    conn = get_db()
    cursor = conn.execute(
        "INSERT INTO registros (user_id, data, created_at, updated_at) VALUES (?,?,?,?)",
        (session['user_id'], json.dumps(data), now, now)
    )
    db_id = cursor.lastrowid
    conn.commit()
    conn.close()
    return jsonify({'ok': True, 'id': db_id})

@app.route('/api/registros/<int:rid>', methods=['DELETE'])
@login_required
def delete_registro(rid):
    conn = get_db()
    rec = conn.execute("SELECT user_id FROM registros WHERE id=?", (rid,)).fetchone()
    if not rec:
        conn.close()
        return jsonify({'error': 'No encontrado'}), 404
    # Solo el creador o admin puede borrar
    if rec['user_id'] != session['user_id'] and session.get('rol') != 'admin':
        conn.close()
        return jsonify({'error': 'Sin permisos'}), 403
    conn.execute("DELETE FROM registros WHERE id=?", (rid,))
    conn.commit()
    conn.close()
    return jsonify({'ok': True})

@app.route('/api/registros/bulk-delete', methods=['POST'])
@admin_required
def bulk_delete():
    ids = request.json.get('ids', [])
    conn = get_db()
    conn.execute("DELETE FROM registros WHERE id IN ({})".format(','.join('?'*len(ids))), ids)
    conn.commit()
    conn.close()
    return jsonify({'ok': True})

# API USUARIOS (solo admin)
@app.route('/api/usuarios', methods=['GET'])
@admin_required
def get_usuarios():
    conn = get_db()
    rows = conn.execute("SELECT id, username, nombre, rol, activo, created_at FROM users ORDER BY id").fetchall()
    conn.close()
    return jsonify([dict(r) for r in rows])

@app.route('/api/usuarios', methods=['POST'])
@admin_required
def create_usuario():
    data = request.json
    if not data.get('username') or not data.get('password'):
        return jsonify({'error': 'Username y contraseña requeridos'}), 400
    conn = get_db()
    try:
        conn.execute("INSERT INTO users (username,password,nombre,rol,activo,created_at) VALUES (?,?,?,?,1,?)",
            (data['username'], generate_password_hash(data['password']), data.get('nombre',''), data.get('rol','nutricionista'), datetime.now().isoformat()))
        conn.commit()
    except sqlite3.IntegrityError:
        conn.close()
        return jsonify({'error': 'El usuario ya existe'}), 409
    conn.close()
    return jsonify({'ok': True})

@app.route('/api/usuarios/<int:uid>', methods=['PUT'])
@admin_required
def update_usuario(uid):
    data = request.json
    conn = get_db()
    if data.get('password'):
        conn.execute("UPDATE users SET nombre=?, rol=?, activo=?, password=? WHERE id=?",
            (data.get('nombre',''), data.get('rol','nutricionista'), data.get('activo',1), generate_password_hash(data['password']), uid))
    else:
        conn.execute("UPDATE users SET nombre=?, rol=?, activo=? WHERE id=?",
            (data.get('nombre',''), data.get('rol','nutricionista'), data.get('activo',1), uid))
    conn.commit()
    conn.close()
    return jsonify({'ok': True})

@app.route('/api/usuarios/<int:uid>', methods=['DELETE'])
@admin_required
def delete_usuario(uid):
    if uid == session['user_id']:
        return jsonify({'error': 'No puedes eliminar tu propio usuario'}), 400
    conn = get_db()
    conn.execute("DELETE FROM users WHERE id=?", (uid,))
    conn.commit()
    conn.close()
    return jsonify({'ok': True})

@app.route('/api/cambiar-password', methods=['POST'])
@login_required
def cambiar_password():
    data = request.json
    conn = get_db()
    user = conn.execute("SELECT * FROM users WHERE id=?", (session['user_id'],)).fetchone()
    if not check_password_hash(user['password'], data.get('actual','')):
        conn.close()
        return jsonify({'error': 'Contraseña actual incorrecta'}), 400
    conn.execute("UPDATE users SET password=? WHERE id=?", (generate_password_hash(data['nueva']), session['user_id']))
    conn.commit()
    conn.close()
    return jsonify({'ok': True})

# EXPORTAR EXCEL
@app.route('/api/exportar-excel')
@login_required
def exportar_excel():
    conn = get_db()
    rows = conn.execute(
        "SELECT r.data, r.created_at, u.nombre as creado_por FROM registros r LEFT JOIN users u ON r.user_id=u.id ORDER BY r.created_at DESC"
    ).fetchall()
    conn.close()

    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = 'Registros'

    headers = ['Tipo','Fecha','Servicio','Expediente','Cama','Nombre','Género','Edad',
        'Edema','Grado Edema','Ascitis','Amputación','% Amputado','Segmentos',
        'Peso (kg)','Talla (cm)','AR (cm)','CB (cm)','CP (cm)','CA (cm)','MB (cm)','PSC (mm)',
        'Peso corregido (kg)','Peso seco (kg)','Peso ideal (kg)',
        'Peso utilizado','Tipo peso utilizado',
        'Objetivo nutricional','Factor kcal/kg','kcal/día Factor PI',
        'Fórmula GEB','GEB (kcal/día)','IMC','Clasificación IMC','Registrado por']

    header_fill = PatternFill('solid', fgColor='0B6E6E')
    header_font = Font(bold=True, color='FFFFFF', size=11)
    for ci, h in enumerate(headers, 1):
        cell = ws.cell(row=1, column=ci, value=h)
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = Alignment(horizontal='center', wrap_text=True)

    ws.row_dimensions[1].height = 30

    for row in rows:
        try:
            r = json.loads(row['data'])
        except:
            continue
        segs = '; '.join([(s.get('nombre','')+'('+str(s.get('pct',''))+'%)') for s in (r.get('ampSegs') or [])])
        ws.append([
            r.get('tipo','Nuevo'), r.get('fecha',''), r.get('serv',''), r.get('exp',''), r.get('cama',''),
            r.get('nom',''), 'Masculino' if r.get('gen')=='M' else 'Femenino' if r.get('gen')=='F' else '',
            r.get('edad',''),
            r.get('edema',''), r.get('edemaGrado',''), r.get('ascitis',''), r.get('amputacion',''),
            r.get('ampPct',''), segs,
            r.get('peso',''), r.get('talla',''),
            r.get('ar',''), r.get('cb',''), r.get('cp',''), r.get('ca',''), r.get('mb',''), r.get('psc',''),
            r.get('pesoCorregido',''), r.get('pesoSeco',''), r.get('pesoIdeal',''),
            r.get('pesoUsoVal',''), r.get('pesoUsoLabel',''),
            r.get('factorLabel',''), r.get('factorVal',''), r.get('kcalFactor',''),
            r.get('gebNombre',''), r.get('gebVal',''),
            r.get('imcVal',''), r.get('imcCat',''),
            row['creado_por'] or ''
        ])

    col_widths = [12,12,18,14,8,24,10,6,8,10,8,10,10,30,14,14,8,8,8,8,8,8,14,12,12,14,16,16,12,14,16,12,8,16,18]
    for i, w in enumerate(col_widths, 1):
        ws.column_dimensions[openpyxl.utils.get_column_letter(i)].width = w

    buf = io.BytesIO()
    wb.save(buf)
    buf.seek(0)
    filename = f"nutrirecord_{datetime.now().strftime('%Y%m%d_%H%M')}.xlsx"
    return send_file(buf, download_name=filename, as_attachment=True,
                     mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')

if __name__ == '__main__':
    init_db()
    port = int(os.environ.get('PORT', 5000))
    app.run(host='0.0.0.0', port=port, debug=False)
