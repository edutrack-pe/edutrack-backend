"""Actas de tutoría (RF-08), calendario, tareas y avisos preventivos al apoderado (RF-11)."""

from datetime import date, timedelta

from fastapi import APIRouter, Depends, HTTPException, status
from sqlmodel import Session, select

from app.core.security import get_current_user, require_role
from app.db import get_session
from app.models import ActaTutoria, Curso, Estudiante, EventoCalendario, Rol, Tarea, User
from app.schemas import (
    ActaEstadoIn, ActaIn, ActaOut, AvisoOut, EventoIn, EventoOut, TareaEntregaIn, TareaOut,
)
from app.services.acceso import aulas_visibles, obtener_estudiante, verificar_aula

router = APIRouter(tags=["tutoría"])

DIAS_AVISO = 8


@router.get("/actas", response_model=list[ActaOut])
def listar_actas(estudiante_id: int, user: User = Depends(require_role(Rol.tutor, Rol.director)),
                 session: Session = Depends(get_session)):
    obtener_estudiante(session, user, estudiante_id)
    return session.exec(
        select(ActaTutoria).where(ActaTutoria.estudiante_id == estudiante_id)
        .order_by(ActaTutoria.fecha.desc(), ActaTutoria.id.desc())
    ).all()


@router.post("/actas", response_model=ActaOut, status_code=201, summary="RF-08 · Registrar acta de atención a padres")
def crear_acta(data: ActaIn, user: User = Depends(require_role(Rol.tutor)), session: Session = Depends(get_session)):
    obtener_estudiante(session, user, data.estudiante_id)
    acta = ActaTutoria(**data.model_dump(), tutor_id=user.id)
    session.add(acta)
    session.commit()
    session.refresh(acta)
    return acta


@router.patch("/actas/{acta_id}/estado", response_model=ActaOut,
              summary="RF-08 · Cambiar el estado del acta («En Seguimiento» / «Cumplido»)")
def cambiar_estado_acta(acta_id: int, data: ActaEstadoIn, user: User = Depends(require_role(Rol.tutor)),
                        session: Session = Depends(get_session)):
    acta = session.get(ActaTutoria, acta_id)
    if not acta:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Acta no encontrada")
    obtener_estudiante(session, user, acta.estudiante_id)
    acta.estado = data.estado
    session.add(acta)
    session.commit()
    session.refresh(acta)
    return acta


@router.get("/calendario", response_model=list[EventoOut], summary="Evaluaciones; `proximos=true` = próximos 8 días")
def calendario(
    aula_id: int | None = None,
    proximos: bool = False,
    user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
):
    q = select(EventoCalendario).order_by(EventoCalendario.fecha)
    visibles = aulas_visibles(session, user)
    if aula_id is not None:
        q = q.where(EventoCalendario.aula_id == aula_id)
    if visibles is not None:
        q = q.where(EventoCalendario.aula_id.in_(visibles or [-1]))
    hoy = date.today()
    if proximos:
        q = q.where(EventoCalendario.fecha >= hoy, EventoCalendario.fecha <= hoy + timedelta(days=DIAS_AVISO))
    return [EventoOut(**e.model_dump(), dias_restantes=(e.fecha - hoy).days) for e in session.exec(q)]


@router.post("/calendario", response_model=EventoOut, status_code=201)
def crear_evento(
    data: EventoIn,
    user: User = Depends(require_role(Rol.docente, Rol.tutor, Rol.director)),
    session: Session = Depends(get_session),
):
    verificar_aula(session, user, data.aula_id)
    evento = EventoCalendario(**data.model_dump())
    session.add(evento)
    session.commit()
    session.refresh(evento)
    return EventoOut(**evento.model_dump(), dias_restantes=(evento.fecha - date.today()).days)


# ---------- RF-11 · Tareas y avisos preventivos ----------

def _tarea_out(tarea: Tarea, curso: str | None, hoy: date) -> TareaOut:
    return TareaOut(**tarea.model_dump(), curso=curso, dias_restantes=(tarea.fecha_entrega - hoy).days)


@router.get("/tareas", response_model=list[TareaOut], summary="RF-11 · Tareas del estudiante (pendientes y entregadas)")
def listar_tareas(
    estudiante_id: int,
    solo_pendientes: bool = False,
    user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
):
    obtener_estudiante(session, user, estudiante_id)  # el apoderado solo ve a sus hijos
    q = (select(Tarea, Curso.nombre).join(Curso, Curso.id == Tarea.curso_id)
         .where(Tarea.estudiante_id == estudiante_id).order_by(Tarea.fecha_entrega, Tarea.id))
    if solo_pendientes:
        q = q.where(Tarea.entregada == False)  # noqa: E712
    hoy = date.today()
    return [_tarea_out(t, c, hoy) for t, c in session.exec(q)]


@router.patch("/tareas/{tarea_id}/entrega", response_model=TareaOut,
              summary="RF-11 · El docente del curso marca la tarea como entregada o pendiente")
def marcar_entrega(tarea_id: int, data: TareaEntregaIn, user: User = Depends(require_role(Rol.docente)),
                   session: Session = Depends(get_session)):
    tarea = session.get(Tarea, tarea_id)
    if not tarea:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Tarea no encontrada")
    curso = session.get(Curso, tarea.curso_id)
    if not curso or curso.docente_id != user.id:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Solo puedes actualizar tareas de tus cursos")
    tarea.entregada = data.entregada
    session.add(tarea)
    session.commit()
    session.refresh(tarea)
    return _tarea_out(tarea, curso.nombre, date.today())


def _cuando(dias: int) -> str:
    return "hoy" if dias == 0 else "mañana" if dias == 1 else f"en {dias} días"


@router.get("/avisos", response_model=list[AvisoOut],
            summary="RF-11 · Avisos preventivos al apoderado: evaluaciones y tareas de los próximos 8 días")
def avisos(user: User = Depends(require_role(Rol.padre)), session: Session = Depends(get_session)):
    hoy, limite = date.today(), date.today() + timedelta(days=DIAS_AVISO)
    salida: list[AvisoOut] = []
    for est in session.exec(select(Estudiante).where(Estudiante.apoderado_id == user.id).order_by(Estudiante.id)):
        nombre = est.nombres.split()[0] if est.nombres else est.nombres
        eventos = session.exec(select(EventoCalendario).where(
            EventoCalendario.aula_id == est.aula_id, EventoCalendario.fecha >= hoy, EventoCalendario.fecha <= limite))
        for e in eventos:
            dias = (e.fecha - hoy).days
            salida.append(AvisoOut(
                tipo="evaluacion", estudiante_id=est.id, estudiante=f"{est.nombres} {est.apellidos}",
                titulo=e.titulo, fecha=e.fecha, dias_restantes=dias,
                mensaje=f"Aviso preventivo: «{e.titulo}» de {nombre} es {_cuando(dias)} ({e.fecha:%d/%m/%Y}).",
            ))
        tareas = session.exec(select(Tarea).where(
            Tarea.estudiante_id == est.id, Tarea.entregada == False,  # noqa: E712
            Tarea.fecha_entrega >= hoy, Tarea.fecha_entrega <= limite))
        for t in tareas:
            dias = (t.fecha_entrega - hoy).days
            salida.append(AvisoOut(
                tipo="tarea", estudiante_id=est.id, estudiante=f"{est.nombres} {est.apellidos}",
                titulo=t.titulo, fecha=t.fecha_entrega, dias_restantes=dias,
                mensaje=f"Tarea pendiente: «{t.titulo}» de {nombre} vence {_cuando(dias)} ({t.fecha_entrega:%d/%m/%Y}).",
            ))
    return sorted(salida, key=lambda a: (a.fecha, a.tipo, a.estudiante_id))
