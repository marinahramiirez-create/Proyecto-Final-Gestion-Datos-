"""Detección de meteorología dudosa a partir de las observaciones de AEMET.

Sustituye a la búsqueda de palabras de procesar_plata.py, que daba siempre
"ambiguo" porque las propias columnas del fichero se llaman 'rviento' y
'nieve'. Aquí se miran los VALORES de la estación del aeropuerto, no el texto.

Limitación conocida: el fichero de Bronce es una foto de una sola hora
(la última observación). Para cruzarlo con la hora real de cada vuelo haría
falta el histórico de AEMET (valores climatológicos). En el MVP cada
expediente simulado lleva su propio 'parte_meteo'.
"""
from typing import Dict, List, Optional, Tuple

# Estaciones AEMET de algunos aeropuertos (comprobar con el inventario de AEMET)
ESTACION_AEROPUERTO = {
    "MAD": "3129",   # Madrid-Barajas
    "BCN": "0076",   # Barcelona-El Prat
    "AGP": "6155A",  # Málaga
    "VLC": "8414A",  # Valencia
    "SVQ": "5783",   # Sevilla
    "BIO": "1082",   # Bilbao
}

# Umbrales orientativos (supuesto): por encima de esto, puede haber
# circunstancia extraordinaria y lo valora una persona.
VISIBILIDAD_MIN_KM = 1.0   # 'vis' en km: niebla densa por debajo
RACHA_MAX_MS = 17.0        # 'vmax' en m/s (~61 km/h)
PRECIPITACION_MAX_MM = 10.0  # 'prec' en mm en la hora
NIEVE_MIN_CM = 0.1         # 'nieve': cualquier espesor


def _n(valor: float) -> str:
  """0.4 -> '0,4' · 17.0 -> '17' (formato español)."""
  return f"{valor:g}".replace(".", ",")


def motivos_meteo(obs: Dict) -> List[str]:
  """Lista de motivos por los que la observación es dudosa (vacía si no lo es)."""
  motivos = []
  vis = obs.get("vis")
  if vis is not None and vis < VISIBILIDAD_MIN_KM:
    motivos.append(f"visibilidad {_n(vis)} km (< {_n(VISIBILIDAD_MIN_KM)} km)")
  vmax = obs.get("vmax")
  if vmax is not None and vmax > RACHA_MAX_MS:
    motivos.append(f"racha de viento {_n(vmax)} m/s (> {_n(RACHA_MAX_MS)} m/s)")
  prec = obs.get("prec")
  if prec is not None and prec > PRECIPITACION_MAX_MM:
    motivos.append(f"precipitación {_n(prec)} mm (> {_n(PRECIPITACION_MAX_MM)} mm)")
  nieve = obs.get("nieve")
  if nieve is not None and nieve >= NIEVE_MIN_CM:
    motivos.append(f"nieve {_n(nieve)} cm")
  return motivos


def clima_ambiguo(obs: Optional[Dict]) -> Tuple[bool, str]:
  """(¿dudoso?, explicación). Sin observación no se presume nada: lo dice."""
  if not obs:
    return False, "Sin observación meteorológica de la estación: no se valora."
  motivos = motivos_meteo(obs)
  if motivos:
    return True, "Posible circunstancia extraordinaria: " + "; ".join(motivos) + "."
  return False, "Observación sin valores fuera de umbral."


def observacion_estacion(filas_aemet: List[Dict], codigo_iata: str) -> Optional[Dict]:
  """Busca en las filas de AEMET la estación del aeropuerto indicado."""
  idema = ESTACION_AEROPUERTO.get(codigo_iata.upper())
  if not idema:
    return None
  for fila in filas_aemet:
    if fila.get("idema") == idema:
      return fila
  return None
