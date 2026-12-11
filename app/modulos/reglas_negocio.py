from dataclasses import dataclass
from typing import List


@dataclass
class Expediente:
  id_expediente: str
  vuelo: str
  tipo_reclamacion: str  # "Retraso/Cancelación EU261" o "Equipaje"
  importe_solicitado_eur: float
  confianza_ia: float  # de 0.0 a 1.0 (ej: 0.85 = 85%)
  clima_ambiguo: bool
  resumen_ia: str
  articulo_eu261: str
  dni_mascara: str
  iban_mascara: str


def evaluar_alertas(exp: Expediente) -> List[str]:
  """Devuelve la lista de motivos por los que se exige revisión/doble control humano."""
  alertas = []
  if exp.confianza_ia < 0.90:
    alertas.append(
        f"Confianza IA baja ({exp.confianza_ia*100:.0f}% < 90%): pasa a cola"
        " manual."
    )
  if exp.importe_solicitado_eur > 300.0:
    alertas.append(
        f"Gasto superior a 300 € ({exp.importe_solicitado_eur:.2f} €): exige"
        " doble comprobación."
    )
  if exp.clima_ambiguo:
    alertas.append(
        "Condición meteorológica ambigua: deriva fuerza mayor a criterio"
        " humano."
    )
  return alertas
