import sqlite3
import ssl
import csv
import io
import urllib.request
import urllib.parse
import urllib.error
from datetime import datetime
from flask import Flask, render_template_string, request, redirect, url_for, Response

app = Flask(__name__)
DB = "ventas_v4.db"

TOKEN = "AQUI_TU_TOKEN_DE_TELEGRAM"
CHAT_ID = "1173922455"

PRODUCTOS = [
    {"id": "P01", "nombre": "Laptop Pro 16", "cat": "Tecnología", "precio": 4850.0},
    {"id": "P02", "nombre": "Smartphone Ultra 5G", "cat": "Tecnología", "precio": 3299.0},
    {"id": "P03", "nombre": "Monitor Curvo 32", "cat": "Tecnología", "precio": 1420.0},
    {"id": "P04", "nombre": "Teclado Mecánico RGB", "cat": "Tecnología", "precio": 260.0},
    {"id": "P05", "nombre": "Silla Ergonómica", "cat": "Muebles", "precio": 880.0},
    {"id": "P06", "nombre": "Escritorio Elevable", "cat": "Muebles", "precio": 1150.0},
    {"id": "P07", "nombre": "Cafetera Express", "cat": "Hogar", "precio": 695.0},
    {"id": "P08", "nombre": "Audífonos Pro", "cat": "Audio", "precio": 740.0},
]

def notificar_telegram(cliente, dni, correo, tel, av, dist, detalle, pago, total):
    texto = (
        f"NUEVO PEDIDO EN MEGASTORE\n"
        f"Cliente: {cliente} ({dni})\n"
        f"Tel: {tel} | Correo: {correo}\n"
        f"Direccion: {av} - {dist}\n"
        f"Productos: {detalle}\n"
        f"Pago: {pago}\n"
        f"TOTAL A COBRAR: S/ {total:.2f}"
    )
    try:
        params = urllib.parse.urlencode({"chat_id": CHAT_ID, "text": texto})
        servidor = "api.telegram.org"
        url = f"https://{servidor}/bot{TOKEN}/sendMessage?{params}"
        contexto_ssl = ssl._create_unverified_context()
        urllib.request.urlopen(url, timeout=10, context=contexto_ssl).read()
        return None
    except urllib.error.HTTPError as e:
        return f"Telegram rechazó el envío (Error {e.code}): {e.read().decode('utf-8', errors='ignore')}"
    except Exception as e:
        return f"Error de red en Python: {e}"

HTML = """<!DOCTYPE html>
<html lang="es"><head><meta charset="UTF-8"><title>Tienda Web</title>
<style>
*{box-sizing:border-box;font-family:Arial,sans-serif}body{background:#e2e8f0;margin:0}
.nav{background:#1e3a8a;color:#fff;padding:15px 25px;display:flex;justify-content:space-between;font-weight:bold}
.wrap{max-width:1200px;margin:20px auto;padding:0 15px}.grid{display:flex;gap:20px;flex-wrap:wrap}
.box{background:#fff;border:2px solid #94a3b8;border-radius:8px;padding:18px;margin-bottom:18px}
table{width:100%;border-collapse:collapse;font-size:14px}th,td{border:1px solid #64748b;padding:8px;text-align:left}
th{background:#1e293b;color:#fff}input,select{width:100%;padding:8px;margin-bottom:8px;border:1px solid #64748b;border-radius:4px}
.cant{width:65px;margin:0;text-align:center}.total{background:#dbeafe;border:2px solid #2563eb;padding:12px;border-radius:6px;display:flex;justify-content:space-between;font-weight:bold;color:#1e40af;margin:10px 0}
.btn-enviar{width:100%;background:#16a34a;color:#fff;border:0;padding:12px;font-size:16px;font-weight:bold;border-radius:6px;cursor:pointer}
.btn-excel{background:#0284c7;color:#fff;text-decoration:none;padding:8px 14px;border-radius:6px;font-size:14px;font-weight:bold}
.btn-del{background:#dc2626;color:#fff;text-decoration:none;padding:5px 10px;border-radius:4px;font-size:12px;font-weight:bold}
.ok{background:#dcfce7;border:2px solid #16a34a;padding:12px;border-radius:6px;margin-bottom:15px}
.err{background:#fee2e2;border:2px solid #dc2626;padding:12px;border-radius:6px;margin-bottom:15px}
</style></head><body>
<div class="nav"><span>🛒 MegaStore Web</span><span>Pedidos: {{ lista|length }}</span></div>
<div class="wrap">
{% if msg %}<div class="ok">✅ {{ msg }}</div>{% endif %}
{% if err %}<div class="err">⚠️ {{ err }}</div>{% endif %}
<form method="POST"><div class="grid">
<div class="box" style="flex:1.4"><h3>1. Productos</h3><table>
<tr><th>Producto</th><th>Categoría</th><th>Precio</th><th>Cant.</th></tr>
{% for p in prods %}<tr><td><b>{{ p.nombre }}</b></td><td>{{ p.cat }}</td><td>S/ {{ "%.2f"|format(p.precio) }}</td>
<td><input type="number" name="c_{{ p.id }}" class="cant" data-p="{{ p.precio }}" min="0" value="0"></td></tr>{% endfor %}
</table></div>
<div style="flex:1"><div class="box"><h3>2. Datos del Cliente</h3>
<input name="nombre" placeholder="Nombre completo *" required>
<input name="dni" placeholder="DNI / RUC *" required>
<input type="email" name="email" placeholder="Correo electrónico *" required>
<input name="tel" placeholder="Teléfono / WhatsApp *" required>
<input name="av" placeholder="Dirección (Av. / Calle / Jr.) *" required>
<input name="distrito" placeholder="Distrito / Ciudad *" required></div>
<div class="box"><h3>3. Envío y Pago</h3>
<select name="envio" id="env"><option value="0">Estándar (S/ 0.00)</option><option value="25">Express 24h (S/ 25.00)</option></select>
<select name="pago"><option>Yape / Plin</option><option>Tarjeta</option><option>Efectivo</option></select>
<div class="total"><span>Total:</span><span id="tot">S/ 0.00</span></div>
<button type="submit" class="btn-enviar">🚀 Confirmar y Enviar Pedido</button></div></div></div></form>
{% if lista %}<div class="box">
<div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:12px">
<h3 style="margin:0">📋 Pedidos Registrados</h3>
<a href="/exportar" class="btn-excel">📊 Exportar a Excel (CSV)</a>
</div>
<table>
<tr><th>ID</th><th>Fecha</th><th>Cliente (DNI)</th><th>Correo</th><th>Tel.</th><th>Dirección (Av.)</th><th>Detalle</th><th>Pago</th><th>Total</th><th>Acción</th></tr>
{% for r in lista %}<tr><td>#{{ r[0] }}</td><td>{{ r[1] }}</td><td>{{ r[2] }} ({{ r[3] }})</td><td>{{ r[4] }}</td><td>{{ r[5] }}</td><td>{{ r[6] }} - {{ r[7] }}</td><td>{{ r[8] }}</td><td>{{ r[9] }}</td><td><b>S/ {{ "%.2f"|format(r[10]) }}</b></td>
<td><a href="/eliminar/{{ r[0] }}" class="btn-del" onclick="return confirm('¿Eliminar el pedido #{{ r[0] }}?')">🗑️ Eliminar</a></td></tr>{% endfor %}
</table></div>{% endif %}</div>
<script>
function calc(){let s=0;document.querySelectorAll('.cant').forEach(i=>s+=(parseInt(i.value)||0)*parseFloat(i.dataset.p));
s+=parseFloat(document.getElementById('env').value);document.getElementById('tot').innerText='S/ '+s.toFixed(2);}
document.querySelectorAll('.cant').forEach(i=>i.addEventListener('input',calc));
document.getElementById('env').addEventListener('change',calc);
</script></body></html>"""

@app.route("/", methods=["GET", "POST"])
def inicio():
    msg = "¡Pedido guardado y enviado a tu Telegram!" if request.args.get("ok") else None
    if request.args.get("del"):
        msg = "Pedido eliminado correctamente de la base de datos."
    err = request.args.get("err")

    with sqlite3.connect(DB) as c:
        c.execute("CREATE TABLE IF NOT EXISTS ventas(id INTEGER PRIMARY KEY AUTOINCREMENT, fecha TEXT, cli TEXT, dni TEXT, email TEXT, tel TEXT, av TEXT, dist TEXT, det TEXT, pago TEXT, tot REAL)")
        if request.method == "POST":
            det, tot = [], 0.0
            for p in PRODUCTOS:
                n = int(request.form.get(f"c_{p['id']}", 0) or 0)
                if n > 0:
                    tot += n * p["precio"]
                    det.append(f"{n}x {p['nombre']}")
            if not det:
                err = "Elige al menos 1 producto."
            else:
                tot += float(request.form.get("envio", 0))
                detalle_str = ", ".join(det)
                c.execute("INSERT INTO ventas(fecha,cli,dni,email,tel,av,dist,det,pago,tot) VALUES(?,?,?,?,?,?,?,?,?,?)",
                          (datetime.now().strftime("%d/%m %H:%M"), request.form["nombre"], request.form["dni"], request.form["email"], request.form["tel"], request.form["av"], request.form["distrito"], detalle_str, request.form["pago"], tot))
                
                error_tg = notificar_telegram(
                    request.form["nombre"], request.form["dni"], request.form["email"],
                    request.form["tel"], request.form["av"], request.form["distrito"],
                    detalle_str, request.form["pago"], tot
                )
                if error_tg:
                    return redirect(url_for("inicio", err=error_tg))
                return redirect(url_for("inicio", ok=1))

        lista = c.execute("SELECT * FROM ventas ORDER BY id DESC").fetchall()
    return render_template_string(HTML, prods=PRODUCTOS, lista=lista, msg=msg, err=err)

@app.route("/eliminar/<int:id_pedido>")
def eliminar(id_pedido):
    with sqlite3.connect(DB) as c:
        c.execute("DELETE FROM ventas WHERE id = ?", (id_pedido,))
    return redirect(url_for("inicio", **{"del": 1}))

@app.route("/exportar")
def exportar():
    with sqlite3.connect(DB) as c:
        filas = c.execute("SELECT * FROM ventas ORDER BY id DESC").fetchall()

    salida = io.StringIO()
    escritor = csv.writer(salida, delimiter=";")
    escritor.writerow(["ID", "Fecha", "Cliente", "DNI/RUC", "Correo", "Telefono", "Direccion", "Distrito", "Productos", "Metodo de Pago", "Total (S/)"])
    for f in filas:
        escritor.writerow(f)

    contenido_csv = "\ufeff" + salida.getvalue()
    return Response(
        contenido_csv,
        mimetype="text/csv",
        headers={"Content-Disposition": "attachment; filename=reporte_ventas_megastore.csv"}
    )

if __name__ == "__main__":
    app.run(debug=False)

