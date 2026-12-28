"""Reglas fijas de VueloJusto: el "portero" sin IA.

Todo lo que se calcula aquí es determinista: la IA extrae datos y redacta,
pero las cifras y los bloqueos los decide este código (y, al final, una persona).

Compatible con app/main.py de Marina: mantiene la clase Expediente con los
mismos campos obligatorios y la función evaluar_alertas(exp).
Los campos nuevos son opcionales (tienen valor por defecto).
"""
from dataclasses import dataclass, field
from typing import Dict, List, Optional

# --- Constantes (todas revisables; las marcadas "supuesto" son inventadas) ---
TIPO_CE261 = "Retraso/Cancelación EU261"
TIPO_EQUIPAJE = "Equipaje"

UMBRAL_CONFIANZA_DOCUMENTOS = 0.90  # >= 0.90: el campo se rellena solo
UMBRAL_CONFIANZA_FOTOS = 0.75       # < 0.75: clasifica el tasador
LIMITE_GASTOS_DOBLE_CONTROL = 300.0  # gastos (no compensación) > 300 € -> doble control

# Convenio de Montreal, art. 22.2 (revisión OACI de 2024): 1.519 DEG por pasajero.
LIMITE_MONTREAL_DEG = 1519
EUR_POR_DEG = 1.25  # supuesto: tipo de cambio orientativo, actualizar antes de usar

# Textos de las alertas que devuelve la IA (en lenguaje normal para el tramitador)
TEXTO_ALERTA_IA = {
    "posible_manipulacion": "Posible manipulación: el relato contiene órdenes dirigidas a la IA",
    "discrepancia_retraso": "El pasajero declara un retraso distinto del que registra la aerolínea",
    "posible_circunstancia_extraordinaria": "La causa podría ser una circunstancia extraordinaria (art. 5.3)",
    "dato_de_salud_art9_rgpd": "Contiene un dato de salud (art. 9 del RGPD): solo lo ve quien tramita",
    "respuestas_inconsistentes": "Las respuestas de la IA no coinciden entre sí",
    "salida_ia_no_valida": "La respuesta de la IA no tiene el formato correcto",
}


def eur(valor: float) -> str:
  """1234.5 -> '1.234,50 €' (formato español)."""
  texto = f"{valor:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
  return f"{texto} €"


def horas(valor: Optional[float]) -> str:
  """3.5 -> '3,5 h' · 2.0 -> '2 h'."""
  return f"{(valor or 0):g}".replace(".", ",") + " h"


def texto_alerta_ia(codigo: str) -> str:
  if codigo.startswith("dato_sin_evidencia"):
    return "La IA no ha podido citar de dónde saca un dato del relato, así que no se usa"
  return TEXTO_ALERTA_IA.get(codigo, f"Alerta de la IA: {codigo}")


# Cuantías posibles del art. 7 (y su mitad si hay reducción del art. 7.2)
CUANTIAS_VALIDAS_CE261 = {0, 125, 200, 250, 300, 400, 600}


@dataclass
class Expediente:
  # Campos originales de la app de Marina (obligatorios)
  id_expediente: str
  vuelo: str
  tipo_reclamacion: str  # TIPO_CE261 o TIPO_EQUIPAJE
  importe_solicitado_eur: float
  confianza_ia: float  # de 0.0 a 1.0
  clima_ambiguo: bool
  resumen_ia: str
  articulo_eu261: str
  dni_mascara: str
  iban_mascara: str
  # Campos nuevos (opcionales)
  pnr: str = ""
  distancia_km: Optional[float] = None
  intracomunitario: bool = True
  retraso_llegada_h: Optional[float] = None  # SIEMPRE del sistema de vuelos
  cancelado: bool = False
  reubicado: bool = False
  gastos: List[Dict] = field(default_factory=list)
  dano_equipaje: str = "no_aplica"  # leve | moderado | grave | no_determinable
  confianza_foto: Optional[float] = None
  alertas_ia: List[str] = field(default_factory=list)


def expediente_desde_dict(item: Dict, enmascarar) -> Expediente:
  """Crea un Expediente con TODOS los campos del JSON de Plata.

  Usar en app/main.py en lugar de construir Expediente a mano; si no, los
  campos nuevos (alertas de la IA, retraso, gastos...) se pierden y, por
  ejemplo, el caso trampa aparece sin alertas.
  'enmascarar' es gobierno.enmascarar_dato_sensible.
  """
  return Expediente(
      id_expediente=item["id_expediente"],
      vuelo=item["vuelo"],
      tipo_reclamacion=item["tipo_reclamacion"],
      importe_solicitado_eur=float(item["importe_solicitado_eur"]),
      confianza_ia=float(item["confianza_ia"]),
      clima_ambiguo=bool(item["clima_ambiguo"]),
      resumen_ia=item["resumen_ia"],
      articulo_eu261=item["articulo_eu261"],
      dni_mascara=enmascarar(item.get("dni", ""), 3),
      iban_mascara=enmascarar(item.get("iban", ""), 4),
      pnr=item.get("pnr", ""),
      distancia_km=item.get("distancia_km"),
      intracomunitario=item.get("intracomunitario", True),
      retraso_llegada_h=item.get("retraso_llegada_h"),
      cancelado=item.get("cancelado", False),
      reubicado=item.get("reubicado", False),
      gastos=item.get("gastos", []),
      dano_equipaje=item.get("dano_equipaje", "no_aplica"),
      confianza_foto=item.get("confianza_foto"),
      alertas_ia=item.get("alertas_ia", []),
  )


def cuantia_ce261(
    distancia_km: float,
    intracomunitario: bool,
    retraso_llegada_h: float,
    cancelado: bool = False,
    reubicado: bool = False,
) -> int:
  """Compensación del art. 7 del Reglamento (CE) 261/2004.

  - Retraso: solo hay compensación si la llegada se retrasa 3 h o más
    (sentencia Sturgeon del TJUE, 2009).
  - Cancelación: hay compensación; si se reubica al pasajero y llega con
    poco retraso (2/3/4 h según distancia), se reduce a la mitad (art. 7.2).
  - No valora las "circunstancias extraordinarias" (art. 5.3): eso lo
    decide siempre una persona.
  """
  if distancia_km <= 1500:
    base, limite_reduccion_h = 250, 2
  elif intracomunitario or distancia_km <= 3500:
    base, limite_reduccion_h = 400, 3
  else:
    base, limite_reduccion_h = 600, 4

  if cancelado:
    if reubicado and retraso_llegada_h <= limite_reduccion_h:
      return base // 2
    return base

  if retraso_llegada_h < 3:
    return 0  # sin compensación; sí derecho a asistencia (art. 6 y 9)
  return base


def tope_montreal_eur() -> float:
  return round(LIMITE_MONTREAL_DEG * EUR_POR_DEG, 2)


def total_gastos(exp: Expediente) -> float:
  return round(sum(float(g.get("importe_eur") or 0) for g in exp.gastos), 2)


def propuesta_pago(exp: Expediente) -> Dict:
  """Desglose PROPUESTO para el tramitador. No es una decisión."""
  compensacion = 0
  if exp.tipo_reclamacion == TIPO_CE261 and exp.distancia_km is not None:
    compensacion = cuantia_ce261(
        exp.distancia_km,
        exp.intracomunitario,
        exp.retraso_llegada_h or 0.0,
        exp.cancelado,
        exp.reubicado,
    )
  gastos = total_gastos(exp)
  if exp.tipo_reclamacion == TIPO_EQUIPAJE and not exp.gastos:
    gastos = exp.importe_solicitado_eur
  tope = None
  if exp.tipo_reclamacion == TIPO_EQUIPAJE:
    tope = tope_montreal_eur()
    gastos = min(gastos, tope)
  return {
      "compensacion_ce261_eur": compensacion,
      "gastos_eur": round(gastos, 2),
      "total_propuesto_eur": round(compensacion + gastos, 2),
      "tope_montreal_eur": tope,
      "nota": "Propuesta calculada por reglas fijas. Decide y firma el tramitador.",
  }


def detectar_duplicados(expedientes: List[Expediente]) -> Dict[str, List[str]]:
  """Mismo número de factura en dos expedientes, o mismo PNR + vuelo + tipo."""
  vistos_factura: Dict[str, str] = {}
  vistos_pnr: Dict[tuple, str] = {}
  resultado: Dict[str, List[str]] = {}
  for exp in expedientes:
    for g in exp.gastos:
      nf = (g.get("n_factura") or "").strip().upper()
      if not nf:
        continue
      if nf in vistos_factura and vistos_factura[nf] != exp.id_expediente:
        resultado.setdefault(exp.id_expediente, []).append(
            f"Factura {nf} ya presentada en {vistos_factura[nf]}"
        )
      else:
        vistos_factura[nf] = exp.id_expediente
    if exp.pnr:
      clave = (exp.pnr.upper(), exp.vuelo, exp.tipo_reclamacion)
      if clave in vistos_pnr:
        resultado.setdefault(exp.id_expediente, []).append(
            f"Mismo PNR, vuelo y tipo que {vistos_pnr[clave]}"
        )
      else:
        vistos_pnr[clave] = exp.id_expediente
  return resultado


def evaluar_alertas(
    exp: Expediente, todos: Optional[List[Expediente]] = None
) -> List[str]:
  """Motivos por los que el expediente necesita revisión o doble control humano."""
  alertas: List[str] = []

  if exp.confianza_ia < UMBRAL_CONFIANZA_DOCUMENTOS:
    alertas.append(
        f"Confianza de lectura baja ({exp.confianza_ia*100:.0f}% < 90%):"
        " revisar los campos marcados."
    )

  # Regla de los 300 €: solo GASTOS (recibos), nunca la compensación fija.
  gastos = total_gastos(exp)
  if exp.tipo_reclamacion == TIPO_EQUIPAJE and not exp.gastos:
    gastos = exp.importe_solicitado_eur
  if gastos > LIMITE_GASTOS_DOBLE_CONTROL:
    alertas.append(
        f"Gastos superiores a 300 € ({eur(gastos)}): doble comprobación de"
        " factura."
    )
  for g in exp.gastos:
    if (g.get("moneda") or "EUR").upper() != "EUR":
      alertas.append(
          f"Recibo en {g.get('moneda')} ({g.get('concepto', 'sin concepto')}):"
          " confirmar moneda y tipo de cambio."
      )
    elif g.get("importe_eur") is None:
      alertas.append(
          f"Importe ilegible en {g.get('concepto', 'un recibo')}: pedir"
          " documento legible."
      )

  if exp.clima_ambiguo:
    alertas.append(
        "Meteorología dudosa: posible circunstancia extraordinaria (art. 5.3)."
        " Decide una persona."
    )

  if exp.tipo_reclamacion == TIPO_CE261 and exp.distancia_km is not None:
    cuantia = cuantia_ce261(
        exp.distancia_km,
        exp.intracomunitario,
        exp.retraso_llegada_h or 0.0,
        exp.cancelado,
        exp.reubicado,
    )
    if cuantia == 0 and not exp.cancelado:
      alertas.append(
          f"Retraso de {horas(exp.retraso_llegada_h)} según el sistema (< 3 h): sin"
          " compensación del art. 7, solo asistencia."
      )
    solicitado_sin_gastos = exp.importe_solicitado_eur - gastos
    if solicitado_sin_gastos > cuantia + 0.01:
      alertas.append(
          f"Se reclaman {eur(exp.importe_solicitado_eur)} y la regla del art. 7"
          f" da {eur(cuantia)} de compensación + {eur(gastos)} de gastos."
      )

  if exp.tipo_reclamacion == TIPO_EQUIPAJE:
    if exp.dano_equipaje in ("grave", "no_determinable"):
      alertas.append(f"Daño '{exp.dano_equipaje}': lo valida el tasador.")
    if exp.confianza_foto is not None and exp.confianza_foto < UMBRAL_CONFIANZA_FOTOS:
      alertas.append(
          f"Confianza de la foto baja ({exp.confianza_foto*100:.0f}% < 75%):"
          " clasifica el tasador."
      )
    if exp.importe_solicitado_eur > tope_montreal_eur():
      alertas.append(
          f"Supera el tope del Convenio de Montreal ({eur(tope_montreal_eur())}"
          " aprox.): la propuesta se limita al tope."
      )

  for alerta in exp.alertas_ia:
    alertas.append(f"{texto_alerta_ia(alerta)}. Revisión humana obligatoria.")

  if todos:
    for motivo in detectar_duplicados(todos).get(exp.id_expediente, []):
      alertas.append(f"Posible duplicado: {motivo}. Pago bloqueado.")

  return alertas
