# Matriz de trazabilidad · MVP TB4

Relaciona cada historia y criterio con el código que lo implementa y la prueba automatizada que lo verifica.
Rutas relativas a cada repositorio (rama `feature/mvp-tb4`). **BE** = edutrack-backend · **FE** = edutrack-frontend · **ML** = edutrack-ml.

| HU | Criterio / escenario | Implementación | Prueba automatizada | Resultado |
|---|---|---|---|---|
| HU01 | Credenciales incorrectas → «Credenciales incorrectas», sin token | BE `app/routers/auth.py` | BE `tests/test_mvp.py::test_credenciales_incorrectas_no_generan_token` · FE `e2e-integral` Esc. 1 | ✅ |
| HU01 | Token JWT de 8 h con rol | BE `app/core/config.py`, `app/core/security.py` | BE `test_token_dura_8_horas_y_lleva_el_rol` | ✅ |
| HU01 | 401 sin token, vencido o alterado | BE `security.get_current_user` | BE `test_sin_token_401`, `test_token_vencido_o_alterado_401` · E2E Esc. 1 | ✅ |
| HU01 | 403 por rol sin permiso | BE `require_role` | BE `test_rol_sin_permiso_403`, `tests/test_auth_rbac.py` · E2E Esc. 1 | ✅ |
| HU01 | Menú y rutas por rol | FE `src/components/menu.tsx`, `ProtectedRoute` | FE `src/pages/acceso.test.tsx`, `e2e/roles.spec.ts` | ✅ |
| HU02 | Registrar estudiante con validaciones (código, nombres, aula, apoderado) | BE `app/routers/estudiantes.py`, `app/schemas` · FE `FormularioEstudiante.tsx` | BE `test_registrar_editar_y_persistir_estudiante`, `test_validaciones_de_registro` · FE `mvp.test.tsx` · E2E Esc. 2 | ✅ |
| HU02 | Duplicado de código → 409 | BE `crear_estudiante` | BE `test_validaciones_de_registro[409]` · FE `mvp.test.tsx` · E2E Esc. 2 | ✅ |
| HU02 | Editar y persistir (otra sesión lee el cambio) | BE `PUT /estudiantes/{id}` | BE `test_registrar_editar_y_persistir_estudiante` · E2E Esc. 2 (recarga) | ✅ |
| HU02 | Tutor solo corrige nombres; docente/apoderado no editan | BE `editar_estudiante` · FE formulario | BE `test_permisos_de_edicion` · FE `mvp.test.tsx` | ✅ |
| HU02 | Corrección de notas (docente del curso) y conducta | BE `PUT /notas/{id}`, `PUT /conducta` | BE `test_corregir_nota_y_conducta` | ✅ |
| HU03 | CSV y XLSX válidos se importan | BE `app/services/ingesta.py` | BE `tests/test_ingesta.py` (CSV, XLSX) · E2E Esc. 3 | ✅ |
| HU03 | «Error en la fila 12: formato de nota inválido» y no se inserta nada | BE `importar` (transaccional) | BE `test_un_error_detiene_toda_la_carga`, `test_ejemplos_de_carga` · FE `gestion.test.tsx` · E2E Esc. 3 | ✅ |
| HU03 | «Formato no permitido, adjunte un archivo CSV o XLSX» | BE `leer_archivo` · FE `formatoPermitido` | BE `test_formato_no_permitido` (docx, pdf, xls) · FE `gestion.test.tsx` · E2E Esc. 3 | ✅ |
| HU03 | Duplicados en el archivo y contra la base | BE `importar` + `uq_nota_estudiante_curso_bimestre` | BE `test_duplicado_dentro_del_archivo`, `test_reimportar_el_mismo_archivo_no_duplica` · E2E Esc. 3 | ✅ |
| HU03 | Plantilla y validaciones por fila (rango, curso, bimestre, fecha) | BE `ingesta.py` | BE `test_validaciones_por_fila`, `test_asistencias` | ✅ |
| HU03 | Archivo > 5 MB → 413 | BE `academico.ingesta` | BE `test_archivo_demasiado_grande` | ✅ |
| HU04 | Pipeline: limpieza, VIF, SMOTE solo en entrenamiento, CV 5 folds, métricas | ML `pipeline/entrenar.py` | ML `tests/test_pipeline.py` | ✅ |
| HU04 | Probabilidad ≥ 0,70 → riesgo alto | ML `RiskModel._nivel`, BE `ConfigRiesgo` | ML `tests/test_predict.py` · BE `tests/test_flujo_riesgo.py` | ✅ |
| HU04 | Factores individuales (no globales) | ML `RiskModel.factores_lote` (oclusión) | ML `test_predict.py` (factores distintos por estudiante) | ✅ |
| HU04 | Sin notas del bimestre → «Datos insuficientes…» sin llamar al ML | BE `app/services/prediccion.py` | BE `test_datos_insuficientes_no_llama_al_ml` · E2E Esc. 4a | ✅ |
| HU04 | Se guarda predicción con versión y fecha | BE `Prediccion.modelo_version` | BE `test_prediccion_individual_guarda_version_y_fecha` · E2E Esc. 4b | ✅ |
| HU04 | La predicción depende de los datos reales | BE + ML | BE `test_la_prediccion_cambia_si_cambian_los_datos` · E2E Esc. 4b (RF real) | ✅ |
| HU04 | RNF‑02: F1 ≥ 0,75 y AUC > 0,80 | ML `reports/metricas.json` | ML *quality gate* en CI | ✅ F1 0,755 · ✅ AUC 0,923 (CV F1 0,748 ± 0,019) |
| HU05 | Totales, evaluados, niveles y porcentajes consistentes | BE `GET /dashboard/resumen` | BE `test_dashboard_consistente_y_filtros` · E2E Esc. 5 | ✅ |
| HU05 | Filtros por grado, sección y riesgo | BE dashboard y `GET /estudiantes` · FE `FiltrosPanorama.tsx` | BE `test_dashboard_consistente_y_filtros` · FE `mvp.test.tsx` · E2E Esc. 5 | ✅ |
| HU05 | «Sin información disponible para el filtro seleccionado» | FE `Dashboard.tsx` | FE `mvp.test.tsx` | ✅ |
| HU05 | Estados de carga, vacío y error | FE `Cargando`, `Vacio`, `ErrorApi` | FE `seguimiento.test.tsx` | ✅ |
| HU06 | Alerta automática al tutor del aula con detalle y factores | BE `_registrar_alerta`, `GET /alertas/{id}` · FE `Alertas` | BE `test_alertas_con_detalle_sin_duplicados_y_por_tutor` · FE `gestion.test.tsx` · E2E Esc. 6 | ✅ |
| HU06 | Sin duplicados al recalcular | BE `_registrar_alerta` | BE (misma prueba) · FE `datos.test.ts` | ✅ |
| HU06 | Otro tutor no ve ni abre la alerta (Escenario 02) | BE `acceso.py` | BE (misma prueba) · E2E Esc. 6 | ✅ |
| HU06 | Marcar «Leída» reduce el contador en 1 (Escenario 03) | BE `PATCH /alertas/{id}/leer` · FE contador | BE (misma prueba) · FE `gestion.test.tsx` · E2E Esc. 6 | ✅ |
| HU07 | Portal con notas, asistencia, nivel y recomendaciones | BE ficha · FE `PortalPadre.tsx`, `DetalleFicha` | BE `test_portal_familiar_aislado` · FE `mvp.test.tsx` · E2E Esc. 7 | ✅ |
| HU07 | Lenguaje no estigmatizante; sin probabilidades para la familia | BE `app/services/pautas.py` · FE aviso preventivo | BE `test_pautas_sin_lenguaje_estigmatizante` · FE `seguimiento.test.tsx` · E2E Esc. 7 | ✅ |
| HU07 | Un apoderado no accede a otro estudiante | BE `obtener_estudiante` | BE `test_portal_familiar_aislado` · E2E Esc. 7 | ✅ |
| RF-02 | «Ficha actualizada correctamente» al guardar | FE `FichaEstudiante.tsx` (Snackbar) | FE `escenarios.test.tsx` | ✅ |
| RF-02 | «El campo Promedio Bimestral es obligatorio» | BE `NotaUpdate` + manejador 422 en `app/main.py` | BE `tests/test_escenarios.py::test_promedio_bimestral_obligatorio` | ✅ |
| RF-02 | «No tiene permisos para modificar alumnos fuera de su tutoría» | BE `acceso.obtener_estudiante_editable` | BE `test_tutor_no_modifica_alumnos_fuera_de_su_tutoria` · FE `escenarios.test.tsx` | ✅ |
| RF-05 | Tasa de asistencia e histograma de promedios | BE `GET /dashboard/resumen` (`asistencia_pct`, `distribucion_notas`) · FE `panorama/Rendimiento.tsx` | BE `test_dashboard_con_asistencia_e_histograma` · FE `seguimiento.test.tsx` | ✅ |
| RF-07 | Pestaña «Progreso de mi Hijo», «Asistencia perfecta: 100% de asistencia registrada», comentarios del tutor | FE `PortalPadre.tsx`, `DetalleFicha` · BE seed (observaciones de conducta) | FE `escenarios.test.tsx` | ✅ |
| RF-08 | «Atención a Padres»: acta «En Seguimiento» → «Cumplido»; «Complete la descripción de los acuerdos antes de guardar» | BE `ActaTutoria.estado` (migración `0002_estado_acta`), `PATCH /actas/{id}/estado` · FE `Familia.tsx` | BE `test_acta_requiere_acuerdos_y_cambia_de_estado`, `test_migraciones` · FE `escenarios.test.tsx`, `gestion.test.tsx` · E2E integral Esc. 9 | ✅ |
| RF-09 | `reporte_bimestral_<año>_<aula>.pdf` con membrete, vista previa, botón deshabilitado y «No hay datos para generar el documento PDF» | BE `reporte_pdf` (404 sin datos, `inline`), `services/reportes.py` · FE `VistaPdf.tsx`, `MapaAula.tsx` | BE `test_reporte_pdf_nombre_y_sin_datos` · FE `seguimiento.test.tsx`, `escenarios.test.tsx`, `client.test.ts` · E2E `flujos.spec.ts`, integral Esc. 9 | ✅ |
| RF-10 | «El umbral debe ser un valor decimal entre 0.0 y 1.0»; la siguiente predicción usa el nuevo umbral | BE `ConfigRiesgoIO` | BE `test_umbral_fuera_de_rango_y_nuevo_umbral_en_la_siguiente_prediccion` · E2E integral Esc. 9 | ✅ |
| RF-11 | El apoderado ve las tareas pendientes y entregadas de su hijo(a) | BE `GET /tareas` · FE `components/Tareas.tsx`, portal | BE `test_apoderado_ve_tareas_pendientes_y_entregadas_de_su_hijo` · FE `escenarios.test.tsx` · E2E integral Esc. 8 | ✅ |
| RF-11 | El docente del curso marca la entrega y el portal se actualiza | BE `PATCH /tareas/{id}/entrega` · FE ficha del estudiante | BE `test_docente_marca_tarea_y_el_portal_se_actualiza` · FE `escenarios.test.tsx` · E2E integral Esc. 8 | ✅ |
| RF-11 | Aviso preventivo al apoderado de evaluaciones y tareas en los próximos 8 días | BE `GET /avisos` · FE `components/Avisos.tsx` | BE `test_avisos_preventivos_de_los_proximos_8_dias` · FE `escenarios.test.tsx` · E2E integral Esc. 8 | ✅ (aviso dentro del portal; no se envían correos ni SMS) |
| DoD | Cobertura > 70 % | CI de los tres repos | Ver `COVERAGE_REPORT.md` | ✅ 95 % / 99,8 % / 86 % |
| DoD | p95 ≤ 2 s | — | `tests/performance/locustfile.py` · `PERFORMANCE_REPORT.md` | ✅ (entorno local) |
| DoD | Documentación Swagger | FastAPI `/docs` | Verificación manual de `/docs` | ✅ |
| DoD | Persistencia en MySQL 8 y TLS hacia la base | BE `app/db.py`, `alembic/` | Suite BE con `TEST_DATABASE_URL`, `tests/test_db.py`, E2E integral sobre MySQL · `DATABASE_REPORT.md` | ✅ (local) |
| DoD | Despliegue en AWS EC2/RDS | `infra/`, `deploy.yml` | — | ⚠️ Sin evidencia |
