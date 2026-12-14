import csv
from io import StringIO
from flask import Flask, render_template, request, redirect, url_for, flash, make_response
from config import Config
from database import query, execute

app = Flask(__name__)
app.config.from_object(Config)

@app.route("/")
def inicio():
    datos = {
        "total": query("SELECT COUNT(*) n FROM organizacion", one=True)["n"],
        "identificadas": query("SELECT COUNT(*) n FROM organizacion WHERE estado_id=1", one=True)["n"],
        "contactadas": query("SELECT COUNT(*) n FROM organizacion WHERE estado_id=2", one=True)["n"],
        "vinculadas": query("SELECT COUNT(*) n FROM organizacion WHERE estado_id=5", one=True)["n"],
        "vencidos": query("SELECT COUNT(*) n FROM seguimiento WHERE realizado=0 AND fecha_programada<CURDATE()", one=True)["n"]
    }
    recientes = query("SELECT o.id,o.nombre,s.nombre sector,e.nombre estado FROM organizacion o JOIN sector s ON s.id=o.sector_id JOIN estado e ON e.id=o.estado_id ORDER BY o.fecha_registro DESC LIMIT 5")
    return render_template("dashboard.html", datos=datos, recientes=recientes)

@app.route("/organizaciones")
def organizaciones():
    q = request.args.get("q", "").strip()
    estado = request.args.get("estado", "")
    sector = request.args.get("sector", "")
    filas = query("""
        SELECT o.*,c.nombre clasificacion,e.nombre estado,s.nombre sector
        FROM organizacion o JOIN clasificacion c ON c.id=o.clasificacion_id
        JOIN estado e ON e.id=o.estado_id JOIN sector s ON s.id=o.sector_id
        WHERE (o.nombre LIKE %s OR %s='')
        AND (o.estado_id=%s OR %s='')
        AND (o.sector_id=%s OR %s='')
        ORDER BY o.nombre
    """, (f"%{q}%", q, estado or -1, estado, sector or -1, sector))
    return render_template("organizaciones.html", filas=filas, estados=query("SELECT * FROM estado"), sectores=query("SELECT * FROM sector"), q=q, estado=estado, sector=sector)

@app.route("/organizaciones/nueva", methods=["GET", "POST"])
def nueva_organizacion():
    if request.method == "POST":
        f = request.form
        nombre = f.get("nombre", "").strip()
        email = f.get("email", "").strip() or None
        telefono = f.get("telefono", "").strip() or None
        if not nombre or not f.get("clasificacion_id") or not f.get("sector_id") or not f.get("pais"):
            flash("Completa los campos obligatorios.", "error")
        elif not email and not telefono:
            flash("Registra un correo o un teléfono de contacto.", "error")
        elif query("SELECT id FROM organizacion WHERE LOWER(nombre)=LOWER(%s)", (nombre,), one=True):
            flash("Ya existe una organización con ese nombre. Verifica el registro antes de continuar.", "error")
        else:
            oid = execute("""INSERT INTO organizacion(nombre,clasificacion_id,sector_id,ambito,pais,ciudad,creado_por,actualizado_por)
                VALUES(%s,%s,%s,%s,%s,%s,1,1)""",
                (nombre, f["clasificacion_id"], f["sector_id"], f.get("ambito","nacional"), f["pais"].strip(), f.get("ciudad","").strip() or None))
            execute("INSERT INTO contacto(organizacion_id,nombre,cargo,email,telefono) VALUES(%s,%s,%s,%s,%s)",
                (oid, f.get("contacto","").strip() or "Contacto principal", f.get("cargo","").strip() or None, email, telefono))
            flash("Organización registrada correctamente.", "ok")
            return redirect(url_for("detalle_organizacion", oid=oid))
    return render_template("organizacion_form.html", clasificaciones=query("SELECT * FROM clasificacion"), sectores=query("SELECT * FROM sector"))

@app.route("/organizaciones/<int:oid>")
def detalle_organizacion(oid):
    org = query("""SELECT o.*,c.nombre clasificacion,e.nombre estado,s.nombre sector
        FROM organizacion o JOIN clasificacion c ON c.id=o.clasificacion_id
        JOIN estado e ON e.id=o.estado_id JOIN sector s ON s.id=o.sector_id WHERE o.id=%s""", (oid,), one=True)
    if not org:
        flash("Organización no encontrada.", "error")
        return redirect(url_for("organizaciones"))
    contactos = query("SELECT * FROM contacto WHERE organizacion_id=%s", (oid,))
    gestiones = query("""SELECT g.*,c.nombre contacto,u.nombre responsable FROM gestion g
        LEFT JOIN contacto c ON c.id=g.contacto_id JOIN usuario u ON u.id=g.responsable_id
        WHERE g.organizacion_id=%s ORDER BY g.fecha DESC""", (oid,))
    seguimientos = query("SELECT * FROM seguimiento WHERE organizacion_id=%s ORDER BY fecha_programada DESC", (oid,))
    historial = query("SELECT * FROM historial_cambio WHERE organizacion_id=%s ORDER BY fecha DESC", (oid,))
    mesas = query("SELECT * FROM mesa_sectorial ORDER BY nombre")
    mesas_asignadas = query("SELECT om.*,m.nombre mesa FROM organizacion_mesa om JOIN mesa_sectorial m ON m.id=om.mesa_id WHERE om.organizacion_id=%s", (oid,))
    return render_template("organizacion_detalle.html", org=org, contactos=contactos, gestiones=gestiones, seguimientos=seguimientos, historial=historial, estados=query("SELECT * FROM estado"), mesas=mesas, mesas_asignadas=mesas_asignadas)

@app.route("/organizaciones/<int:oid>/estado", methods=["POST"])
def cambiar_estado(oid):
    execute("UPDATE organizacion SET estado_id=%s,actualizado_por=1 WHERE id=%s", (request.form["estado_id"], oid))
    flash("Estado actualizado. Se guardó el cambio en el historial.", "ok")
    return redirect(url_for("detalle_organizacion", oid=oid))


@app.route("/organizaciones/<int:oid>/mesa", methods=["POST"])
def asignar_mesa(oid):
    mesa_id = request.form.get("mesa_id")
    pertinencia = request.form.get("pertinencia")
    if mesa_id and pertinencia:
        execute("""INSERT INTO organizacion_mesa(organizacion_id,mesa_id,pertinencia)
            VALUES(%s,%s,%s) ON DUPLICATE KEY UPDATE pertinencia=VALUES(pertinencia)""",
            (oid, mesa_id, pertinencia))
        flash("Mesa sectorial y pertinencia guardadas.", "ok")
    else:
        flash("Selecciona una mesa y una pertinencia.", "error")
    return redirect(url_for("detalle_organizacion", oid=oid))

@app.route("/organizaciones/<int:oid>/contacto", methods=["POST"])
def agregar_contacto(oid):
    f=request.form
    email=f.get("email","").strip() or None
    tel=f.get("telefono","").strip() or None
    if not f.get("nombre","").strip() or (not email and not tel):
        flash("El contacto requiere nombre y correo o teléfono.", "error")
    else:
        execute("INSERT INTO contacto(organizacion_id,nombre,cargo,email,telefono) VALUES(%s,%s,%s,%s,%s)",
                (oid,f["nombre"].strip(),f.get("cargo","").strip() or None,email,tel))
        flash("Contacto agregado.", "ok")
    return redirect(url_for("detalle_organizacion", oid=oid))

@app.route("/organizaciones/<int:oid>/gestion", methods=["GET","POST"])
def nueva_gestion(oid):
    org=query("SELECT * FROM organizacion WHERE id=%s",(oid,),one=True)
    contactos=query("SELECT * FROM contacto WHERE organizacion_id=%s",(oid,))
    if request.method=="POST":
        f=request.form
        execute("INSERT INTO gestion(organizacion_id,contacto_id,responsable_id,tipo,medio,observacion) VALUES(%s,%s,1,%s,%s,%s)",
                (oid,f.get("contacto_id") or None,f["tipo"],f["medio"],f["observacion"].strip()))
        nuevo={"acercamiento":2,"respuesta":3,"seguimiento":4}.get(f["tipo"])
        if nuevo: execute("UPDATE organizacion SET estado_id=%s,actualizado_por=1 WHERE id=%s",(nuevo,oid))
        flash("Gestión registrada.", "ok")
        return redirect(url_for("detalle_organizacion",oid=oid))
    return render_template("gestion_form.html",org=org,contactos=contactos)

@app.route("/seguimientos")
def seguimientos():
    filas=query("""SELECT s.*,o.nombre organizacion,u.nombre responsable,
        (s.fecha_programada<CURDATE()) vencido FROM seguimiento s
        JOIN organizacion o ON o.id=s.organizacion_id JOIN usuario u ON u.id=s.responsable_id
        ORDER BY s.realizado,s.fecha_programada""")
    return render_template("seguimientos.html",filas=filas)

@app.route("/organizaciones/<int:oid>/seguimiento", methods=["GET","POST"])
def nuevo_seguimiento(oid):
    org=query("SELECT * FROM organizacion WHERE id=%s",(oid,),one=True)
    if request.method=="POST":
        execute("INSERT INTO seguimiento(organizacion_id,responsable_id,fecha_programada) VALUES(%s,1,%s)",(oid,request.form["fecha_programada"]))
        flash("Seguimiento programado.", "ok")
        return redirect(url_for("seguimientos"))
    return render_template("seguimiento_form.html",org=org)

@app.route("/seguimientos/<int:sid>/cerrar", methods=["POST"])
def cerrar_seguimiento(sid):
    execute("UPDATE seguimiento SET realizado=1,fecha_cierre=NOW(),resultado=%s WHERE id=%s",
            (request.form.get("resultado","").strip() or "Seguimiento realizado",sid))
    flash("Seguimiento cerrado.", "ok")
    return redirect(url_for("seguimientos"))

@app.route("/organizaciones/<int:oid>/borrador", methods=["GET","POST"])
def borrador(oid):
    org=query("SELECT * FROM organizacion WHERE id=%s",(oid,),one=True)
    mesas=query("SELECT * FROM mesa_sectorial ORDER BY nombre")
    if request.method=="POST":
        execute("INSERT INTO borrador(organizacion_id,mesa_id,texto,creado_por) VALUES(%s,%s,%s,1)",
                (oid,request.form["mesa_id"],request.form["texto"].strip()))
        flash("Borrador guardado. No se envió ningún mensaje.", "ok")
        return redirect(url_for("detalle_organizacion",oid=oid))
    return render_template("borrador.html",org=org,mesas=mesas)

def obtener_reporte(f):
    cond=[]; params=[]
    if f.get("sector"): cond.append("o.sector_id=%s"); params.append(f["sector"])
    if f.get("estado"): cond.append("o.estado_id=%s"); params.append(f["estado"])
    if f.get("pais"): cond.append("o.pais LIKE %s"); params.append("%"+f["pais"]+"%")
    if f.get("desde"): cond.append("DATE(o.fecha_registro)>=%s"); params.append(f["desde"])
    if f.get("hasta"): cond.append("DATE(o.fecha_registro)<=%s"); params.append(f["hasta"])
    where=(" WHERE "+" AND ".join(cond)) if cond else ""
    return query("""SELECT o.nombre,s.nombre sector,o.pais,e.nombre estado,o.fecha_registro
        FROM organizacion o JOIN sector s ON s.id=o.sector_id JOIN estado e ON e.id=o.estado_id"""+where+" ORDER BY o.fecha_registro DESC",tuple(params))

@app.route("/reportes")
def reportes():
    f={k:request.args.get(k,"") for k in ["sector","estado","pais","desde","hasta"]}
    return render_template("reportes.html",filas=obtener_reporte(f),f=f,sectores=query("SELECT * FROM sector"),estados=query("SELECT * FROM estado"))

@app.route("/reportes/csv")
def reporte_csv():
    f={k:request.args.get(k,"") for k in ["sector","estado","pais","desde","hasta"]}
    salida=StringIO(); w=csv.writer(salida)
    w.writerow(["Organización","Sector","País","Estado","Fecha de registro"])
    for r in obtener_reporte(f): w.writerow([r["nombre"],r["sector"],r["pais"],r["estado"],r["fecha_registro"]])
    resp=make_response("\ufeff"+salida.getvalue())
    resp.headers["Content-Type"]="text/csv; charset=utf-8"
    resp.headers["Content-Disposition"]="attachment; filename=reporte_mesas_sectoriales.csv"
    return resp

@app.errorhandler(404)
def no_encontrado(e):
    return render_template("error.html",mensaje="La página solicitada no existe."),404

if __name__=="__main__":
    app.run(debug=True)
