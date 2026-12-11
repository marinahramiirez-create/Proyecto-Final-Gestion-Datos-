from pathlib import Path
from modulos.gobierno import (
    PASOS_INCIDENCIA_IA,
    POLITICA_BORRADO,
    enmascarar_dato_sensible,
    registrar_firma_oro,
)
from modulos.reglas_negocio import Expediente, evaluar_alertas
import streamlit as st

RAIZ_PROYECTO = Path(__file__).resolve().parent.parent
CARPETA_ORO = RAIZ_PROYECTO / "oro" / "dictamenes_firmados"

st.set_page_config(
    page_title="VueloJusto · Aerolíneas Horizonte S.A.", layout="wide"
)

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

# Casos de ejemplo para probar reglas
expedientes_demo = [
    Expediente(
        id_expediente="VJ-2026-104",
        vuelo="HZ402 (MAD -> FRA)",
        tipo_reclamacion="Retraso/Cancelación EU261",
        importe_solicitado_eur=250.0,
        confianza_ia=0.96,
        clima_ambiguo=False,
        resumen_ia=(
            "Retraso de 4h10m por rotación operativa. Corresponde compensación"
            " estándar."
        ),
        articulo_eu261="Art. 5 y Art. 7 Reglamento (CE) 261/2004",
        dni_mascara=enmascarar_dato_sensible("12345678Z"),
        iban_mascara=enmascarar_dato_sensible("ES7621000418450200051332"),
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
        dni_mascara=enmascarar_dato_sensible("87654321X"),
        iban_mascara=enmascarar_dato_sensible("ES9121000418450200051332"),
    ),
]

expedientes = cargar_expedientes()
seleccion = st.selectbox(
    "Selecciona un expediente",
    expedientes,
    format_func=lambda x: f"{x.id_expediente} · {x.vuelo} ({x.tipo_reclamacion})",
)

alertas = evaluar_alertas(seleccion)

col1, col2 = st.columns([1.2, 1])

with col1:
  st.subheader("Detalle del Expediente (Capa Plata)")
  st.write(f"**Vuelo:** {seleccion.vuelo}")
  st.write(f"**Tipo:** {seleccion.tipo_reclamacion}")
  st.write(f"**Importe reclamado:** {seleccion.importe_solicitado_eur:.2f} €")
  st.write(f"**Confianza IA:** {seleccion.confianza_ia*100:.0f}%")
  st.write(
      f"**DNI (protegido):** `{seleccion.dni_mascara}` · **IBAN"
      f" (protegido):** `{seleccion.iban_mascara}`"
  )
  st.write(f"**Propuesta / Cita normativa:** {seleccion.articulo_eu261}")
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

    import json

CARPETA_PLATA_EXP = RAIZ_PROYECTO / "plata" / "expedientes_limpios"
RUTA_RESUMEN_PLATA = CARPETA_PLATA_EXP / "resumen_plata.json"
RUTA_EXPEDIENTES_PLATA = CARPETA_PLATA_EXP / "expedientes_plata.json"


def cargar_expedientes() -> list[Expediente]:
  if RUTA_EXPEDIENTES_PLATA.exists():
    datos = json.loads(
        RUTA_EXPEDIENTES_PLATA.read_text(encoding="utf-8")
    )
    return [
        Expediente(
            id_expediente=item["id_expediente"],
            vuelo=item["vuelo"],
            tipo_reclamacion=item["tipo_reclamacion"],
            importe_solicitado_eur=float(item["importe_solicitado_eur"]),
            confianza_ia=float(item["confianza_ia"]),
            clima_ambiguo=bool(item["clima_ambiguo"]),
            resumen_ia=item["resumen_ia"],
            articulo_eu261=item["articulo_eu261"],
            dni_mascara=enmascarar_dato_sensible(
                item.get("dni", ""), 3
            ),
            iban_mascara=enmascarar_dato_sensible(
                item.get("iban", ""), 4
            ),
        )
        for item in datos
    ]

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

if RUTA_RESUMEN_PLATA.exists():
  resumen_plata = json.loads(
      RUTA_RESUMEN_PLATA.read_text(encoding="utf-8")
  )
  st.sidebar.markdown("---")
  st.sidebar.markdown("**Último lote en Capa Plata**")
  st.sidebar.caption(
      f"Clima: {resumen_plata.get('archivos_clima_procesados', 0)} · "
      f"Tablas: {resumen_plata.get('archivos_tablas_procesados', 0)} · "
      f"Docs: {resumen_plata.get('archivos_documentos_procesados', 0)}"
  )
  