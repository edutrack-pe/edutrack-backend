"""Escenarios de la matriz de trazabilidad: RF-02, RF-05, RF-08, RF-09, RF-10 y RF-11."""

from datetime import date, timedelta

from app.db import get_session
from app.main import app
from app.models import Aula


def _detalle(r) -> str:
    d = r.json()["detail"]
    return d if isinstance(d, str) else ". ".join(e["msg"] for e in d)


def _hijo(client, padre):
    return client.get("/api/estudiantes", headers=padre).json()[0]


# ---------- RF-11 · Tareas y avisos al apoderado ----------

def test_apoderado_ve_tareas_pendientes_y_entregadas_de_su_hijo(client, login):
    padre = login("padre@edutrack.pe")
    hijo = _hijo(client, padre)
    tareas = client.get(f"/api/tareas?estudiante_id={hijo['id']}", headers=padre).json()
    assert tareas and {"curso", "titulo", "fecha_entrega", "entregada", "dias_restantes"} <= tareas[0].keys()
    pendientes = client.get(f"/api/tareas?estudiante_id={hijo['id']}&solo_pendientes=true", headers=padre).json()
    assert pendientes and all(not t["entregada"] for t in pendientes)
    assert len(pendientes) < len(tareas) or all(not t["entregada"] for t in tareas)

    otro = client.get("/api/estudiantes", headers=login("padre2@edutrack.pe")).json()[0]
    assert client.get(f"/api/tareas?estudiante_id={otro['id']}", headers=padre).status_code == 403


def test_docente_marca_tarea_y_el_portal_se_actualiza(client, login):
    padre = login("padre@edutrack.pe")
    hijo = _hijo(client, padre)
    pendiente = client.get(f"/api/tareas?estudiante_id={hijo['id']}&solo_pendientes=true", headers=padre).json()[0]

    cursos = client.get(f"/api/cursos?aula_id={hijo['aula_id']}", headers=login("director@edutrack.pe")).json()
    curso = next(c for c in cursos if c["id"] == pendiente["curso_id"])
    docentes = {"docente1@edutrack.pe", "docente2@edutrack.pe"}
    propio = otro = None
    for email in docentes:
        h = login(email)
        if client.get("/api/auth/me", headers=h).json()["id"] == curso["docente_id"]:
            propio = h
        else:
            otro = h

    assert client.patch(f"/api/tareas/{pendiente['id']}/entrega", headers=otro, json={"entregada": True}).status_code == 403
    assert client.patch(f"/api/tareas/{pendiente['id']}/entrega", headers=padre, json={"entregada": True}).status_code == 403
    r = client.patch(f"/api/tareas/{pendiente['id']}/entrega", headers=propio, json={"entregada": True})
    assert r.status_code == 200 and r.json()["entregada"] is True

    despues = client.get(f"/api/tareas?estudiante_id={hijo['id']}", headers=padre).json()
    assert next(t for t in despues if t["id"] == pendiente["id"])["entregada"] is True


def test_avisos_preventivos_de_los_proximos_8_dias(client, login):
    padre = login("padre@edutrack.pe")
    hijo = _hijo(client, padre)
    tutor = login("tutor1@edutrack.pe")
    cerca = client.post("/api/calendario", headers=tutor, json={
        "aula_id": hijo["aula_id"], "titulo": "Examen de Matemática", "fecha": str(date.today() + timedelta(days=3))})
    lejos = client.post("/api/calendario", headers=tutor, json={
        "aula_id": hijo["aula_id"], "titulo": "Feria de Ciencias", "fecha": str(date.today() + timedelta(days=12))})
    assert cerca.status_code == lejos.status_code == 201

    avisos = client.get("/api/avisos", headers=padre).json()
    assert avisos and all(0 <= a["dias_restantes"] <= 8 for a in avisos)
    examen = next(a for a in avisos if a["titulo"] == "Examen de Matemática")
    assert examen["tipo"] == "evaluacion" and examen["dias_restantes"] == 3
    assert "en 3 días" in examen["mensaje"]
    assert not any(a["titulo"] == "Feria de Ciencias" for a in avisos)
    assert any(a["tipo"] == "tarea" for a in avisos)
    assert {a["estudiante_id"] for a in avisos} == {hijo["id"]}

    assert client.get("/api/avisos", headers=tutor).status_code == 403


def test_tareas_futuras_no_cuentan_como_no_entregadas(client, login):
    padre = login("padre@edutrack.pe")
    hijo = _hijo(client, padre)
    tareas = client.get(f"/api/tareas?estudiante_id={hijo['id']}", headers=padre).json()
    vencidas = [t for t in tareas if t["dias_restantes"] <= 0]
    esperado = round(sum(t["entregada"] for t in vencidas) / len(vencidas), 3)
    ficha = client.get(f"/api/estudiantes/{hijo['id']}", headers=padre).json()
    assert ficha["tareas_entregadas_pct"] == esperado


# ---------- RF-08 · Atención a padres ----------

def test_acta_requiere_acuerdos_y_cambia_de_estado(client, login):
    tutor = login("tutor1@edutrack.pe")
    est = client.get("/api/estudiantes", headers=tutor).json()[0]
    base = {"estudiante_id": est["id"], "fecha": str(date.today())}

    vacia = client.post("/api/actas", headers=tutor, json={**base, "acuerdos": "   "})
    assert vacia.status_code == 422
    assert _detalle(vacia) == "Complete la descripción de los acuerdos antes de guardar"
    assert _detalle(client.post("/api/actas", headers=tutor, json=base)) == \
        "Complete la descripción de los acuerdos antes de guardar"

    acta = client.post("/api/actas", headers=tutor, json={**base, "acuerdos": "Revisar la agenda diariamente"}).json()
    assert acta["estado"] == "En Seguimiento"
    r = client.patch(f"/api/actas/{acta['id']}/estado", headers=tutor, json={"estado": "Cumplido"})
    assert r.status_code == 200 and r.json()["estado"] == "Cumplido"
    assert client.get(f"/api/actas?estudiante_id={est['id']}", headers=tutor).json()[0]["estado"] == "Cumplido"
    assert client.patch(f"/api/actas/{acta['id']}/estado", headers=tutor, json={"estado": "Otro"}).status_code == 422
    otro_tutor = login("tutor2@edutrack.pe")
    assert client.patch(f"/api/actas/{acta['id']}/estado", headers=otro_tutor,
                        json={"estado": "En Seguimiento"}).status_code == 403


# ---------- RF-10 · Umbral ----------

def test_umbral_fuera_de_rango_y_nuevo_umbral_en_la_siguiente_prediccion(client, login):
    analista = login("analista@edutrack.pe")
    for valor in (1.5, -0.1, "abc"):
        r = client.put("/api/config/riesgo", headers=analista, json={"umbral_amarillo": 0.4, "umbral_rojo": valor})
        assert r.status_code == 422
        assert _detalle(r) == "El umbral debe ser un valor decimal entre 0.0 y 1.0"

    aula_id = client.get("/api/aulas", headers=analista).json()[0]["id"]
    antes = client.post(f"/api/predicciones/aula/{aula_id}", headers=analista).json()["resumen"]
    assert client.put("/api/config/riesgo", headers=analista,
                      json={"umbral_amarillo": 0.01, "umbral_rojo": 0.02}).status_code == 200
    despues = client.post(f"/api/predicciones/aula/{aula_id}", headers=analista).json()["resumen"]
    assert despues["rojo"] >= antes["rojo"]
    assert despues.get("verde", 0) <= antes.get("verde", 0)


# ---------- RF-02 · Ficha ----------

def test_tutor_no_modifica_alumnos_fuera_de_su_tutoria(client, login):
    director = login("director@edutrack.pe")
    ajeno = client.get(f"/api/estudiantes?aula_id={client.get('/api/aulas', headers=director).json()[-1]['id']}",
                       headers=director).json()[0]
    tutor = login("tutor1@edutrack.pe")
    r = client.put(f"/api/estudiantes/{ajeno['id']}", headers=tutor, json={
        "nombres": "X Y", "apellidos": "Z W", "aula_id": ajeno["aula_id"], "apoderado_id": ajeno["apoderado_id"]})
    assert r.status_code == 403
    assert r.json()["detail"] == "No tiene permisos para modificar alumnos fuera de su tutoría"
    c = client.put("/api/conducta", headers=tutor, json={"estudiante_id": ajeno["id"], "bimestre": 1, "valor": 1})
    assert c.status_code == 403 and c.json()["detail"] == "No tiene permisos para modificar alumnos fuera de su tutoría"


def test_promedio_bimestral_obligatorio(client, login):
    tutor = login("tutor1@edutrack.pe")
    est = client.get("/api/estudiantes", headers=tutor).json()[0]
    nota = client.get(f"/api/notas?estudiante_id={est['id']}", headers=tutor).json()[0]
    for email in ("docente1@edutrack.pe", "docente2@edutrack.pe"):
        h = login(email)
        for cuerpo in ({}, {"valor": None}, {"valor": ""}):
            r = client.put(f"/api/notas/{nota['id']}", headers=h, json=cuerpo)
            assert r.status_code == 422
            assert _detalle(r) == "El campo Promedio Bimestral es obligatorio"


# ---------- RF-05 · Dashboard ----------

def test_dashboard_con_asistencia_e_histograma(client, login):
    dash = client.get("/api/dashboard/resumen", headers=login("director@edutrack.pe")).json()
    assert 0 < dash["asistencia_pct"] <= 100
    rangos = dash["distribucion_notas"]
    assert [r["rango"] for r in rangos] == ["0–10", "11–13", "14–16", "17–20"]
    assert sum(r["estudiantes"] for r in rangos) == dash["total_estudiantes"]

    filtrado = client.get("/api/dashboard/resumen?grado=5", headers=login("director@edutrack.pe")).json()
    assert filtrado["asistencia_pct"] is None
    assert sum(r["estudiantes"] for r in filtrado["distribucion_notas"]) == 0


# ---------- RF-09 · Reporte PDF ----------

def test_reporte_pdf_nombre_y_sin_datos(client, login):
    director = login("director@edutrack.pe")
    aula = client.get("/api/aulas", headers=director).json()[0]
    r = client.get(f"/api/reportes/aula/{aula['id']}/pdf", headers=director)
    assert r.status_code == 200 and r.content.startswith(b"%PDF")
    disp = r.headers["content-disposition"]
    assert disp.startswith("inline;") and f'filename="reporte_bimestral_{date.today().year}_' in disp

    # Aula nueva sin estudiantes ni notas → no se genera el PDF
    sesion = next(app.dependency_overrides[get_session]())
    vacia = Aula(nombre="5° Z", grado=5, seccion="Z", colegio_id=sesion.get(Aula, aula["id"]).colegio_id)
    sesion.add(vacia)
    sesion.commit()
    sesion.refresh(vacia)
    sin_datos = client.get(f"/api/reportes/aula/{vacia.id}/pdf", headers=director)
    assert sin_datos.status_code == 404
    assert sin_datos.json()["detail"] == "No hay datos para generar el documento PDF"
    sesion.close()
