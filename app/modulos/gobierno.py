from datetime import datetime
import json
from pathlib import Path
from typing import Dict

PASOS_INCIDENCIA_IA = [
    "1. Contener: Anular dictamen erróneo al instante.",
    "2. Rectificar: Avisar al pasajero y corregir pago.",
    "3. Auditar: Registrar causa y agente responsable.",
    "4. Ajustar: Recalibrar umbrales del modelo.",
]

POLITICA_BORRADO = {
    "copia_dni": "Eliminada tras validar titularidad.",
    "recibos_y_fotos": "Suprimidos a los 30 días del cierre del expediente.",
}


def enmascarar_dato_sensible(valor: str, visibles_final: int = 4) -> str:
  limpio = (valor or "").strip()
  if len(limpio) <= visibles_final:
    return "*" * len(limpio)
  return ("*" * (len(limpio) - visibles_final)) + limpio[-visibles_final:]


def registrar_firma_oro(
    carpeta_oro: Path,
    id_expediente: str,
    decision: str,
    agente: str,
    rol: str,
    motivo: str,
    alertas_activas: list,
) -> Path:
  """Guarda el dictamen firmado por una persona en la capa Oro."""
  carpeta_oro.mkdir(parents=True, exist_ok=True)
  registro: Dict = {
      "id_expediente": id_expediente,
      "decision_humana": decision,
      "firmado_por": agente,
      "rol": rol,
      "motivo_o_notas": motivo,
      "alertas_detectadas": alertas_activas,
      "aviso_ia": (
          "Propuesta asistida por IA bajo Reglamento (CE) 261/2004 y RGPD"
          " Art. 22. Decisión final humana."
      ),
      "timestamp_utc": datetime.utcnow().isoformat() + "Z",
  }
  destino = carpeta_oro / f"{id_expediente}_dictamen.json"
  destino.write_text(
      json.dumps(registro, indent=2, ensure_ascii=False), encoding="utf-8"
  )
  return destino
