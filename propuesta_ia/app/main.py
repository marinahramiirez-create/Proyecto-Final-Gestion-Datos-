import json
from pathlib import Path
import urllib.request
from modulos.gobierno import (
    PASOS_INCIDENCIA_IA,
    POLITICA_BORRADO,
    enmascarar_dato_sensible,
    registrar_firma_oro,
)
from modulos.reglas_negocio import (  # [propuesta_ia] funciones nuevas
    Expediente,
    eur,
    evaluar_alertas,
    expediente_desde_dict,
    propuesta_pago,
)
from modulos.entrada import (  # [propuesta_ia] expedientes que llegan en directo
    CAUSAS,
    DANOS,
    RUTAS,
    PREGUNTAS_FORMULARIO,
    cargar_entrantes,
    desde_formulario,
    desde_respuesta_qr,
    etiquetas_rutas,
    generar_aleatorio,
    nuevas_respuestas,
    registrar_entrada,
    url_csv,
    vaciar_bandeja,
)
import streamlit as st

RAIZ_PROYECTO = Path(__file__).resolve().parent.parent
CARPETA_ORO = RAIZ_PROYECTO / "oro" / "dictamenes_firmados"
CARPETA_PLATA_EXP = RAIZ_PROYECTO / "plata" / "expedientes_limpios"
RUTA_RESUMEN_PLATA = CARPETA_PLATA_EXP / "resumen_plata.json"
# [propuesta_ia] 18 expedientes simulados (procesar_plata.py no los sobrescribe)
RUTA_EXPEDIENTES_PLATA = CARPETA_PLATA_EXP / "expedientes_simulados.json"
# [propuesta_ia] bandeja de entrada en directo
CARPETA_BRONCE_ENTRANTES = RAIZ_PROYECTO / "bronce" / "expedientes_entrantes"
RUTA_ENTRANTES_PLATA = CARPETA_PLATA_EXP / "expedientes_entrantes.json"
RUTA_CONFIG_QR = Path(__file__).resolve().parent / "config_formulario_qr.txt"

st.set_page_config(
    page_title="VueloJusto · Aerolíneas Horizonte S.A.", layout="wide"
)


def cargar_datos_plata() -> list[dict]:
  """[propuesta_ia] Simulados + los que han llegado en directo, como dicts."""
  datos = []
  if RUTA_EXPEDIENTES_PLATA.exists():
    datos = json.loads(RUTA_EXPEDIENTES_PLATA.read_text(encoding="utf-8"))
  return datos + cargar_entrantes(RUTA_ENTRANTES_PLATA)


def cargar_expedientes() -> list[Expediente]:
  entrantes = [  # [propuesta_ia]
      expediente_desde_dict(item, enmascarar_dato_sensible)
      for item in cargar_entrantes(RUTA_ENTRANTES_PLATA)
  ]
  if RUTA_EXPEDIENTES_PLATA.exists():
    datos = json.loads(RUTA_EXPEDIENTES_PLATA.read_text(encoding="utf-8"))
    if datos:
      # [propuesta_ia] carga TODOS los campos (alertas de la IA, retraso, gastos...)
      return [expediente_desde_dict(item, enmascarar_dato_sensible) for item in datos] + entrantes

  return [
      Expediente(
          id_expediente="VJ-2026-104",
          vuelo="HZ402 (MAD -> FRA)",
          tipo_reclamacion="Retraso/Cancelación EU261",
          importe_solicitado_eur=250.0,
          confianza_ia=0.96,
          clima_ambiguo=False,
          resumen_ia=(
              "Retraso de 4h10m por rotación operativa. Corresponde"
              " compensación estándar."
          ),
          articulo_eu261="Art. 5 y Art. 7 Reglamento (CE) 261/2004",
          dni_mascara=enmascarar_dato_sensible("12345678Z", 3),
          iban_mascara=enmascarar_dato_sensible(
              "ES7621000418450200051332", 4
          ),
      ),
      Expediente(
          id_expediente="VJ-2026-105",
          vuelo="HZ819 (BCN -> LHR)",
          tipo_reclamacion="Equipaje",
          importe_solicitado_eur=420.0,
          confianza_ia=0.82,
          clima_ambiguo=True,
          resumen_ia=(
              "Factura de maleta/gastos por 420 € y parte meteorológico con"
              " niebla dispersa."
          ),
          articulo_eu261="Convenio de Montreal / Art. 5 EU261 (fuerza mayor)",
          dni_mascara=enmascarar_dato_sensible("87654321X", 3),
          iban_mascara=enmascarar_dato_sensible(
              "ES9121000418450200051332", 4
          ),
      ),
  ]


st.title("VueloJusto — Gestión Inteligente de Reclamaciones (CE 261/2004)")
st.caption(
    "Arquitectura Bronce → Plata → Oro · Transparencia IA y Revisión Humana"
    " Obligatoria (RGPD Art. 22)"
)

st.info(
    "Aviso de IA: La IA extrae datos, resume normativa EU261 y prioriza"
    " casos, pero **nunca** aprueba pagos, rechaza reclamaciones ni ejecuta"
    " transferencias por sí sola."
)

# [propuesta_ia] Bandeja de entrada: expedientes nuevos en directo
def _recibir(bruto: dict) -> None:
  registro = registrar_entrada(bruto, CARPETA_BRONCE_ENTRANTES, RUTA_ENTRANTES_PLATA)
  st.session_state["nuevo_id"] = registro["id_expediente"]
  st.session_state["aviso_entrada"] = (
      f"Ha llegado {registro['id_expediente']} · {registro['vuelo']}. "
      "Bronce: guardado tal cual llegó → Plata: leído por la IA y pasado por"
      " las reglas fijas → Oro: pendiente de tu firma."
  )
  st.rerun()


with st.expander("📥 Bandeja de entrada: llega un expediente nuevo", expanded=False):
  pestana_qr, pestana_azar, pestana_manual, pestana_demo = st.tabs(
      ["📱 Por QR (compañeros)", "🎲 Al azar", "✍️ Escríbelo tú", "🧹 Preparar demo"]
  )
  with pestana_qr:
    st.write(
        "Tus compañeros escanean el QR y rellenan el formulario en el móvil."
        " Pulsa el botón para traer las reclamaciones nuevas al sistema."
    )
    url_guardada = RUTA_CONFIG_QR.read_text(encoding="utf-8").strip() if RUTA_CONFIG_QR.exists() else ""
    url_hoja = st.text_input("Enlace de la hoja de respuestas (Google Sheets)", value=url_guardada)
    if st.button("Recibir respuestas nuevas", type="primary"):
      if not url_hoja.strip():
        st.error("Pega el enlace de la hoja de respuestas.")
      else:
        try:
          with urllib.request.urlopen(url_csv(url_hoja), timeout=10) as r:
            texto = r.read().decode("utf-8")
        except Exception as e:  # sin red, enlace mal copiado o hoja no compartida
          st.error(f"No se pudo leer la hoja ({e}). ¿Está compartida como «cualquier persona con el enlace»?")
        else:
          RUTA_CONFIG_QR.write_text(url_hoja.strip(), encoding="utf-8")
          pendientes = nuevas_respuestas(texto, cargar_entrantes(RUTA_ENTRANTES_PLATA))
          if not pendientes:
            st.info("No hay respuestas nuevas todavía.")
          else:
            ultimo = None
            for respuesta in pendientes:
              ultimo = registrar_entrada(
                  desde_respuesta_qr(respuesta, cargar_datos_plata()),
                  CARPETA_BRONCE_ENTRANTES, RUTA_ENTRANTES_PLATA,
              )
            st.session_state["nuevo_id"] = ultimo["id_expediente"]
            st.session_state["aviso_entrada"] = (
                f"Han llegado {len(pendientes)} reclamaciones por QR. Bronce: guardadas"
                " tal cual → Plata: leídas por la IA y pasadas por las reglas → Oro:"
                " pendientes de firma. Búscalas con 🆕 en el desplegable."
            )
            st.rerun()
    st.caption("Cómo preparar el formulario (Google Forms, con el mismo texto en cada pregunta):")
    for pregunta, tipo, opciones in PREGUNTAS_FORMULARIO:
      if pregunta == "¿Qué vuelo era?":
        opciones = etiquetas_rutas()
      st.caption(f"• {pregunta} · {tipo}" + (f": {' / '.join(opciones)}" if opciones else ""))
  with pestana_azar:
    st.write(
        "Genera una reclamación al azar: ruta, retraso, causa y relato. A veces"
        " llega con una orden escondida, una exageración o una factura repetida."
        " Las alertas no vienen escritas: las saca el sistema ahora."
    )
    if st.button("Recibir un expediente al azar", type="primary"):
      _recibir(generar_aleatorio(cargar_datos_plata()))
  with pestana_manual:
    with st.form("expediente_manual"):
      tipo_m = st.radio("Tipo", ["Retraso/Cancelación EU261", "Equipaje"], horizontal=True)
      ruta_m = st.selectbox(
          "Ruta", range(len(RUTAS)),
          format_func=lambda i: f"{RUTAS[i][0]} → {RUTAS[i][1]} ({RUTAS[i][2]:,} km)".replace(",", "."),
      )
      retraso_m = st.number_input("Retraso a la llegada según la aerolínea (h)", 0.0, 24.0, 3.5, 0.5)
      causa_m = st.selectbox("Causa registrada por la aerolínea", range(len(CAUSAS)), format_func=lambda i: CAUSAS[i][0])
      relato_m = st.text_area("Relato del pasajero (escríbelo con tus palabras)")
      importe_m = st.number_input("Importe que reclama (€)", 0.0, 10000.0, 250.0, 10.0)
      gasto_m = st.number_input("Gasto con factura, si lo hay (€)", 0.0, 10000.0, 0.0, 5.0)
      dano_m = st.selectbox("Daño de la maleta (solo equipaje)", [d for d, _ in DANOS])
      if st.form_submit_button("Enviar reclamación"):
        if not relato_m.strip():
          st.error("Escribe el relato del pasajero.")
        else:
          _recibir(desde_formulario(
              cargar_datos_plata(), ruta_m, tipo_m, retraso_m, causa_m,
              relato_m, importe_m, gasto_m, dano_m,
          ))
  with pestana_demo:
    st.write("Borra los expedientes que han llegado en directo para empezar la demo desde cero.")
    if st.button("Vaciar la bandeja de entrada"):
      borrados = vaciar_bandeja(CARPETA_BRONCE_ENTRANTES, RUTA_ENTRANTES_PLATA)
      st.session_state.pop("nuevo_id", None)
      st.success(f"Bandeja vacía ({borrados} expedientes borrados de Bronce y Plata).")

if "aviso_entrada" in st.session_state:
  st.success(st.session_state.pop("aviso_entrada"))

# Barra lateral: Rol y flujo Bronce -> Plata -> Oro
st.sidebar.header("Control de Sesión y Capas")
rol = st.sidebar.selectbox(
    "Rol activo", ["Tramitador", "Personal de Equipajes", "Dirección"]
)
agente = st.sidebar.text_input("Nombre del agente", value="Agente Revisión 01")

st.sidebar.markdown("---")
st.sidebar.markdown("**Flujo de datos**")
st.sidebar.markdown("- **Bronce:** Vuelos/PNR, clima, PDF/JPG, fotos maleta")
st.sidebar.markdown("- **Plata:** Normalizado + DNI/IBAN protegido")
st.sidebar.markdown("- **Oro:** Dictámenes firmados por persona")

if RUTA_RESUMEN_PLATA.exists():
  resumen_plata = json.loads(RUTA_RESUMEN_PLATA.read_text(encoding="utf-8"))
  st.sidebar.markdown("---")
  st.sidebar.markdown("**Último lote en Capa Plata**")
  st.sidebar.caption(
      f"Clima: {resumen_plata.get('archivos_clima_procesados', 0)} · "
      f"Tablas: {resumen_plata.get('archivos_tablas_procesados', 0)} · "
      f"Docs: {resumen_plata.get('archivos_documentos_procesados', 0)}"
  )

expedientes = cargar_expedientes()
ids = [e.id_expediente for e in expedientes]  # [propuesta_ia] abre el recién llegado
indice = ids.index(st.session_state["nuevo_id"]) if st.session_state.get("nuevo_id") in ids else 0
seleccion = st.selectbox(
    "Selecciona un expediente",
    expedientes,
    index=indice,
    format_func=lambda x: (
        ("🆕 " if x.id_expediente.startswith("VJ-2026-3") else "")
        + f"{x.id_expediente} · {x.vuelo} ({x.tipo_reclamacion})"
    ),
)

alertas = evaluar_alertas(seleccion, expedientes)  # [propuesta_ia] detecta duplicados

col1, col2 = st.columns([1.2, 1])

with col1:
  st.subheader("Detalle del Expediente (Capa Plata)")
  st.write(f"**Vuelo:** {seleccion.vuelo}")
  st.write(f"**Tipo:** {seleccion.tipo_reclamacion}")
  st.write(f"**Importe reclamado:** {eur(seleccion.importe_solicitado_eur)}")
  st.write(f"**Confianza IA:** {seleccion.confianza_ia*100:.0f}%")
  st.write(
      f"**DNI (protegido):** `{seleccion.dni_mascara}` · **IBAN"
      f" (protegido):** `{seleccion.iban_mascara}`"
  )
  st.write(f"**Propuesta / Cita normativa:** {seleccion.articulo_eu261}")
  # [propuesta_ia] cifra calculada por reglas fijas, nunca por la IA
  pago = propuesta_pago(seleccion)
  st.write(
      f"**Propuesta de pago (reglas fijas):** {eur(pago['compensacion_ce261_eur'])}"
      f" de compensación + {eur(pago['gastos_eur'])} de gastos ="
      f" **{eur(pago['total_propuesto_eur'])}**"
  )
  if pago["tope_montreal_eur"]:
    st.caption(f"Tope del Convenio de Montreal: {eur(pago['tope_montreal_eur'])} (aprox.)")
  st.write(f"**Resumen IA:** {seleccion.resumen_ia}")

with col2:
  st.subheader("Alertas y Firma Humana (Capa Oro)")
  if alertas:
    for a in alertas:
      st.warning(a)
  else:
    st.success("Sin alertas de umbral activas; requiere firma humana.")

  decision = st.radio(
      "Decisión del responsable (obligatoria)",
      ["Aprobar propuesta", "Rechazar reclamación", "Solicitar más pruebas"],
  )
  motivo = st.text_area(
      "Justificación o validación del cálculo / prueba",
      placeholder=(
          "Ej. Verificado recibo, cálculo EU261 y parte operativo..."
      ),
  )

  if st.button("Firmar y guardar en Oro", type="primary"):
    if not agente.strip():
      st.error("Indica el nombre del agente antes de firmar.")
    else:
      ruta_guardada = registrar_firma_oro(
          carpeta_oro=CARPETA_ORO,
          id_expediente=seleccion.id_expediente,
          decision=decision,
          agente=agente.strip(),
          rol=rol,
          motivo=motivo.strip(),
          alertas_activas=alertas,
      )
      st.success(f"Dictamen firmado y guardado en: `{ruta_guardada}`")

with st.expander("Gobierno de datos, plazos de borrado y protocolo ante error"):
  st.markdown("**Política de borrado (RGPD):**")
  for k, v in POLITICA_BORRADO.items():
    st.write(f"- **{k}:** {v}")
  st.markdown("**Protocolo en 4 pasos si ocurre un error de IA:**")
  for paso in PASOS_INCIDENCIA_IA:
    st.write(f"- {paso}")