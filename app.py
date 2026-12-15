import os
from flask import Flask, render_template, request, session, redirect, url_for

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "sistema-academico-clave-2026")


def evaluar_estudiante(nombre, nota_medio, nota_fin, asistencia, nota_recup=None):
    promedio = round((nota_medio + nota_fin) / 2, 2)
    if asistencia < 70:
        estado = "Reprueba por faltas"
        aprobado = False
    elif promedio >= 7.0:
        estado = "Aprueba"
        aprobado = True
    elif promedio >= 4.0:
        if nota_recup is None:
            return {
                "nombre": nombre,
                "nota_medio": nota_medio,
                "nota_fin": nota_fin,
                "asistencia": asistencia,
                "promedio": promedio,
                "requiere_recuperacion": True,
                "nota_recup": None,
                "estado": "Debe dar prueba de recuperación",
                "aprobado": None,
            }
        if nota_recup >= 7.0:
            estado = "Aprueba (en recuperación)"
            aprobado = True
        else:
            estado = "Reprueba (en recuperación)"
            aprobado = False
    else:
        estado = "Reprueba por notas"
        aprobado = False

    return {
        "nombre": nombre,
        "nota_medio": nota_medio,
        "nota_fin": nota_fin,
        "asistencia": asistencia,
        "promedio": promedio,
        "requiere_recuperacion": nota_recup is not None,
        "nota_recup": nota_recup,
        "estado": estado,
        "aprobado": aprobado,
    }


@app.route("/", methods=["GET", "POST"])
def index():
    if "estudiantes" not in session:
        session["estudiantes"] = []

    pendiente = session.get("pendiente")
    error = None

    if request.method == "POST":
        accion = request.form.get("accion", "agregar")

        if accion == "limpiar":
            session["estudiantes"] = []
            session.pop("pendiente", None)
            return redirect(url_for("index"))

        if accion == "recuperacion" and pendiente:
            try:
                nota_recup = float(request.form.get("nota_recup", ""))
                if not (0 <= nota_recup <= 10):
                    raise ValueError
                resultado = evaluar_estudiante(
                    pendiente["nombre"],
                    pendiente["nota_medio"],
                    pendiente["nota_fin"],
                    pendiente["asistencia"],
                    nota_recup=nota_recup,
                )
                estudiantes = session["estudiantes"]
                estudiantes.append(resultado)
                session["estudiantes"] = estudiantes
                session.pop("pendiente", None)
                return redirect(url_for("index"))
            except ValueError:
                error = "Ingresa una nota de recuperación válida entre 0 y 10."

        elif accion == "agregar":
            try:
                nombre = request.form.get("nombre", "").strip()
                nota_medio = float(request.form.get("nota_medio", ""))
                nota_fin = float(request.form.get("nota_fin", ""))
                asistencia = float(request.form.get("asistencia", ""))

                if not nombre:
                    error = "El nombre del estudiante es obligatorio."
                elif not (0 <= nota_medio <= 10 and 0 <= nota_fin <= 10):
                    error = "Las notas deben estar entre 0 y 10."
                elif not (0 <= asistencia <= 100):
                    error = "La asistencia debe estar entre 0 y 100."
                else:
                    resultado = evaluar_estudiante(nombre, nota_medio, nota_fin, asistencia)
                    if resultado["requiere_recuperacion"]:
                        session["pendiente"] = resultado
                        return redirect(url_for("index"))
                    estudiantes = session["estudiantes"]
                    estudiantes.append(resultado)
                    session["estudiantes"] = estudiantes
                    return redirect(url_for("index"))
            except ValueError:
                error = "Verifica que las notas y la asistencia sean números válidos."

    estudiantes = session.get("estudiantes", [])
    total = len(estudiantes)
    aprobados = sum(1 for e in estudiantes if e["aprobado"])
    reprobados = total - aprobados

    return render_template(
        "index.html",
        estudiantes=estudiantes,
        pendiente=session.get("pendiente"),
        total=total,
        aprobados=aprobados,
        reprobados=reprobados,
        error=error,
    )


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port)
