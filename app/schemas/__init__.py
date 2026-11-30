"""DTOs de entrada/salida de la API (contrato OpenAPI)."""

from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, Field, field_validator, model_validator

from app.models import Riesgo, Rol


class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"
    rol: Rol
    nombre: str


class UserOut(BaseModel):
    id: int
    email: str
    nombre: str
    rol: Rol


class AulaOut(BaseModel):
    id: int
    nombre: str
    grado: int
    seccion: str
    tutor_id: int | None


class ApoderadoOut(BaseModel):
    id: int
    nombre: str
    email: str


def _texto_limpio(valor: str) -> str:
    limpio = " ".join(valor.split())
    if not limpio:
        raise ValueError("Este campo es obligatorio")
    return limpio


class EstudianteBase(BaseModel):
    nombres: str = Field(min_length=2, max_length=100)
    apellidos: str = Field(min_length=2, max_length=100)
    aula_id: int
    apoderado_id: int | None = None

    _limpiar = field_validator("nombres", "apellidos")(_texto_limpio)


class EstudianteIn(EstudianteBase):
    codigo: str = Field(pattern=r"^[A-Z]\d{4,8}$", description="Código del estudiante, p. ej. A0123")

    @field_validator("codigo", mode="before")
    @classmethod
    def _mayusculas(cls, v: str) -> str:
        return v.strip().upper() if isinstance(v, str) else v


class EstudianteUpdate(EstudianteBase):
    pass


class EstudianteOut(BaseModel):
    id: int
    codigo: str
    nombres: str
    apellidos: str
    aula_id: int
    apoderado_id: int | None = None
    riesgo: Riesgo | None = None
    probabilidad: float | None = None


class NotaIn(BaseModel):
    estudiante_id: int
    curso_id: int
    bimestre: int = Field(ge=1, le=4)
    valor: float = Field(ge=0, le=20)


class NotaOut(NotaIn):
    id: int
    curso: str | None = None


class NotaUpdate(BaseModel):
    valor: float | None = Field(default=None, ge=0, le=20, validate_default=True)

    @field_validator("valor", mode="before")
    @classmethod
    def _obligatorio(cls, v):
        if v is None or (isinstance(v, str) and not v.strip()):
            raise ValueError("El campo Promedio Bimestral es obligatorio")
        return v


class CursoOut(BaseModel):
    id: int
    nombre: str
    aula_id: int
    docente_id: int | None


class ConductaIn(BaseModel):
    estudiante_id: int
    bimestre: int = Field(ge=1, le=4)
    valor: int = Field(ge=1, le=3, description="1 buena, 2 regular, 3 necesita mejorar")
    observacion: str | None = Field(default=None, max_length=255)


class ConductaOut(ConductaIn):
    id: int


class AsistenciaIn(BaseModel):
    estudiante_id: int
    fecha: date
    presente: bool = True


class AsistenciaOut(AsistenciaIn):
    id: int


class EncuestaIn(BaseModel):
    estudiante_id: int
    horas_estudio: float = Field(ge=0, le=60)
    nivel_edu_padres: int = Field(ge=1, le=3)
    acceso_tecnologia: bool
    tiempo_disponible_padres: int = Field(ge=1, le=3)
    comunicacion_familiar: int = Field(ge=1, le=3)


class PautaOut(BaseModel):
    factor: str
    texto: str


class PrediccionOut(BaseModel):
    id: int
    estudiante_id: int
    bimestre: int
    riesgo: Riesgo
    probabilidad: float
    factores: list[str]
    modelo_version: str | None = None
    fecha: datetime


class FichaEstudiante(BaseModel):
    estudiante: EstudianteOut
    aula: str
    notas: list[NotaOut]
    asistencias_total: int
    inasistencias: int
    asistencia_pct: float | None = None
    conducta: list[ConductaOut] = []
    tareas_entregadas_pct: float | None
    prediccion: PrediccionOut | None
    pautas: list[PautaOut]


class ResultadoPrediccionAula(BaseModel):
    aula_id: int
    bimestre: int
    procesados: int
    sin_datos: list[str]
    resumen: dict[str, int]
    alertas_generadas: int = 0
    modelo_version: str | None = None


class ResumenAula(BaseModel):
    aula_id: int
    aula: str
    grado: int
    seccion: str
    total: int
    verde: int
    amarillo: int
    rojo: int
    sin_calcular: int


class RangoNotas(BaseModel):
    rango: str
    estudiantes: int


class DashboardOut(BaseModel):
    total_estudiantes: int
    evaluados: int
    verde: int
    amarillo: int
    rojo: int
    sin_calcular: int
    porcentajes: dict[str, float]
    aulas: list[ResumenAula]
    asistencia_pct: float | None = None
    distribucion_notas: list[RangoNotas] = []


class AlertaOut(BaseModel):
    id: int
    estudiante_id: int
    estudiante: str | None = None
    aula: str | None = None
    prediccion_id: int | None = None
    riesgo: Riesgo
    probabilidad: float | None = None
    factores: list[str] = []
    mensaje: str
    leida: bool
    fecha: datetime


MSG_ACUERDOS = "Complete la descripción de los acuerdos antes de guardar"
EstadoActa = Literal["En Seguimiento", "Cumplido"]


class ActaIn(BaseModel):
    estudiante_id: int
    fecha: date
    acuerdos: str = Field(default="", max_length=1000, validate_default=True)
    compromisos: str | None = Field(default=None, max_length=1000)
    estado: EstadoActa = "En Seguimiento"

    @field_validator("acuerdos", mode="before")
    @classmethod
    def _acuerdos(cls, v):
        limpio = " ".join(v.split()) if isinstance(v, str) else ""
        if len(limpio) < 3:
            raise ValueError(MSG_ACUERDOS)
        return limpio


class ActaOut(BaseModel):
    id: int
    estudiante_id: int
    tutor_id: int
    fecha: date
    acuerdos: str
    compromisos: str | None = None
    estado: str


class ActaEstadoIn(BaseModel):
    estado: EstadoActa


class TareaOut(BaseModel):
    id: int
    estudiante_id: int
    curso_id: int
    curso: str | None = None
    titulo: str
    fecha_entrega: date
    entregada: bool
    dias_restantes: int


class TareaEntregaIn(BaseModel):
    entregada: bool


class AvisoOut(BaseModel):
    """RF-11 · Aviso preventivo al apoderado (evaluación o tarea en los próximos 8 días)."""

    tipo: Literal["evaluacion", "tarea"]
    estudiante_id: int
    estudiante: str
    titulo: str
    fecha: date
    dias_restantes: int
    mensaje: str


class EventoIn(BaseModel):
    aula_id: int
    curso_id: int | None = None
    titulo: str
    fecha: date


class EventoOut(EventoIn):
    id: int
    dias_restantes: int | None = None


MSG_UMBRAL = "El umbral debe ser un valor decimal entre 0.0 y 1.0"


class ConfigRiesgoIO(BaseModel):
    umbral_amarillo: float
    umbral_rojo: float

    @field_validator("umbral_amarillo", "umbral_rojo", mode="before")
    @classmethod
    def _rango(cls, v):
        if isinstance(v, bool):
            raise ValueError(MSG_UMBRAL)
        try:
            numero = float(v)
        except (TypeError, ValueError):
            raise ValueError(MSG_UMBRAL) from None
        if not 0.0 <= numero <= 1.0:
            raise ValueError(MSG_UMBRAL)
        return numero

    @model_validator(mode="after")
    def validar(self) -> "ConfigRiesgoIO":
        if self.umbral_amarillo >= self.umbral_rojo:
            raise ValueError("umbral_amarillo debe ser menor que umbral_rojo")
        return self


class IngestaOut(BaseModel):
    filas: int = 0
    insertados: int
    errores: list[str]


# --- Modelo predictivo publicado (lectura para director y analista) ---

class MatrizConfusion(BaseModel):
    vn: int
    fp: int
    fn: int
    vp: int


class MetricasConUmbral(BaseModel):
    umbral: float
    precision: float
    recall: float
    f1: float
    matriz_confusion: MatrizConfusion


class MetricasPrueba(MetricasConUmbral):
    auc_roc: float


class DatosEntrenamiento(BaseModel):
    origen: str
    filas: int
    entrenamiento: int
    prueba: int
    proporcion_en_riesgo: float


class ValidacionCruzada(BaseModel):
    folds: int
    f1_media: float
    f1_desviacion: float
    auc_media: float


class ImportanciaVariable(BaseModel):
    variable: str
    importancia: float


class MetasCalidad(BaseModel):
    f1_minimo: float
    auc_minimo_exclusivo: float


class EvaluacionModelo(BaseModel):
    datos: DatosEntrenamiento
    validacion_cruzada: ValidacionCruzada
    prueba: MetricasPrueba
    sensibilidad_umbral: list[MetricasConUmbral]
    importancia_variables: list[ImportanciaVariable]
    variables_descartadas_vif: list[str]
    vif_maximo: float | None
    mejores_hiperparametros: dict[str, int | float | str | None]
    metas: MetasCalidad
    cumple_rnf02: bool


class ModeloOut(BaseModel):
    version: str
    fecha_entrenamiento: datetime | None = None
    variables: list[str]
    umbral_decision: float | None = None
    evaluacion: EvaluacionModelo | None = None
