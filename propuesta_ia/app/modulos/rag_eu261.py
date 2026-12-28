"""Asistente con documentos (RAG) para el tramitador.

Versión MVP sin dependencias: busca por palabras clave en una base de
fragmentos normativos (resumidos con palabras propias, NO texto literal)
y responde SIEMPRE citando el artículo. Si nada es suficientemente
relevante, se abstiene.

En producción la búsqueda se haría con embeddings sobre el texto oficial
(EUR-Lex y BOE). Aquí la relevancia es la proporción de palabras clave de la
pregunta que encuentra en el fragmento.

Reglas:
- Nunca consulta datos de pasajeros: solo normativa.
- Cada respuesta lleva norma, artículo y vigencia.
- Sin base suficiente: "No tengo base normativa verificada".
"""
import re
import unicodedata
from typing import Dict, List

UMBRAL_RELEVANCIA = 0.5  # en el MVP por palabras clave; con embeddings sería otro valor

RESPUESTA_ABSTENCION = (
    "No tengo base normativa verificada para responder a esto. Consulta al"
    " responsable jurídico."
)

BASE_NORMATIVA: List[Dict] = [
    {
        "id": "CE261-art5.3",
        "norma": "Reglamento (CE) 261/2004",
        "articulo": "art. 5.3",
        "vigente_desde": "2005-02-17",
        "texto": (
            "La aerolínea no tiene que pagar la compensación por cancelación si"
            " demuestra que se debió a circunstancias extraordinarias que no"
            " habría podido evitar aunque hubiera tomado todas las medidas"
            " razonables (por ejemplo, meteorología incompatible con el vuelo)."
            " La asistencia al pasajero se mantiene."
        ),
        "claves": [
            "circunstancias", "extraordinarias", "fuerza", "mayor", "meteorologia",
            "niebla", "tormenta", "huelga", "control", "exencion", "eximir", "clima",
        ],
    },
    {
        "id": "CE261-art6",
        "norma": "Reglamento (CE) 261/2004",
        "articulo": "art. 6",
        "vigente_desde": "2005-02-17",
        "texto": (
            "Ante un retraso en la salida, el pasajero tiene derecho a asistencia"
            " (comida, bebida, comunicaciones y, si pasa la noche, hotel y"
            " traslado) a partir de 2 h en vuelos de hasta 1.500 km, 3 h en"
            " intracomunitarios de más de 1.500 km y en el resto de 1.500 a"
            " 3.500 km, y 4 h en los demás. Con 5 h o más puede pedir el"
            " reembolso del billete."
        ),
        "claves": [
            "retraso", "asistencia", "comida", "bebida", "hotel", "alojamiento",
            "reembolso", "horas", "espera",
        ],
    },
    {
        "id": "CE261-art7",
        "norma": "Reglamento (CE) 261/2004",
        "articulo": "art. 7",
        "vigente_desde": "2005-02-17",
        "texto": (
            "La compensación es de 250 € en vuelos de hasta 1.500 km, 400 € en"
            " vuelos intracomunitarios de más de 1.500 km y en el resto de vuelos"
            " de 1.500 a 3.500 km, y 600 € en los demás. Se reduce a la mitad si"
            " se ofrece un transporte alternativo que llega con un retraso"
            " limitado (2, 3 o 4 h según la distancia)."
        ),
        "claves": [
            "compensacion", "indemnizacion", "cuantia", "importe", "cuanto",
            "250", "400", "600", "distancia", "km", "reduccion", "mitad",
        ],
    },
    {
        "id": "TJUE-Sturgeon",
        "norma": "Sentencia del TJUE, asuntos C-402/07 y C-432/07 (Sturgeon, 2009)",
        "articulo": "interpretación de los arts. 5, 6 y 7",
        "vigente_desde": "2009-11-19",
        "texto": (
            "Los pasajeros de vuelos que llegan a su destino con 3 horas o más de"
            " retraso tienen derecho a la misma compensación que en una"
            " cancelación, salvo circunstancias extraordinarias."
        ),
        "claves": [
            "retraso", "tres", "3", "horas", "llegada", "compensacion", "sturgeon",
            "indemnizacion",
        ],
    },
    {
        "id": "CE261-art9",
        "norma": "Reglamento (CE) 261/2004",
        "articulo": "art. 9",
        "vigente_desde": "2005-02-17",
        "texto": (
            "El derecho de atención incluye comida y refrescos suficientes según"
            " la espera, alojamiento en hotel si hace falta pasar la noche, el"
            " transporte entre aeropuerto y hotel, y dos llamadas o mensajes."
        ),
        "claves": [
            "atencion", "comida", "refrescos", "hotel", "alojamiento", "transporte",
            "taxi", "llamadas", "gastos", "recibo",
        ],
    },
    {
        "id": "Montreal-art17",
        "norma": "Convenio de Montreal de 1999",
        "articulo": "art. 17.2",
        "vigente_desde": "2004-06-28",
        "texto": (
            "La aerolínea responde de la destrucción, pérdida o avería del"
            " equipaje facturado si ocurrió a bordo o mientras estaba bajo su"
            " custodia, salvo que el daño se deba a un defecto propio del"
            " equipaje."
        ),
        "claves": [
            "equipaje", "maleta", "dano", "danada", "rota", "rotura", "averia",
            "perdida", "perdido", "facturado", "responsabilidad",
        ],
    },
    {
        "id": "Montreal-art22",
        "norma": "Convenio de Montreal de 1999 (límites revisados por la OACI en 2024)",
        "articulo": "art. 22.2",
        "vigente_desde": "2024-12-28",
        "texto": (
            "La responsabilidad por destrucción, pérdida, avería o retraso del"
            " equipaje tiene un límite de 1.519 derechos especiales de giro (DEG)"
            " por pasajero, salvo que se haya hecho una declaración especial de"
            " valor al facturar."
        ),
        "claves": [
            "limite", "tope", "maximo", "equipaje", "maleta", "deg", "cuanto",
            "importe", "indemnizacion",
        ],
    },
    {
        "id": "Montreal-art31",
        "norma": "Convenio de Montreal de 1999",
        "articulo": "art. 31",
        "vigente_desde": "2004-06-28",
        "texto": (
            "En caso de avería del equipaje, el pasajero debe protestar por"
            " escrito a la aerolínea en un plazo de 7 días desde que lo recibe;"
            " en caso de retraso del equipaje, en 21 días desde que se le entrega."
        ),
        "claves": [
            "plazo", "dias", "7", "21", "protesta", "reclamar", "escrito",
            "equipaje", "maleta", "averia", "dano",
        ],
    },
]

PALABRAS_VACIAS = {
    "el", "la", "los", "las", "un", "una", "de", "del", "a", "al", "en", "y",
    "o", "que", "por", "para", "con", "se", "es", "si", "no", "me", "mi", "su",
    "le", "lo", "hay", "tiene", "hace", "falta", "cual", "como", "puede",
    "pasajero", "vuelo", "aerolinea", "derecho", "caso", "este",
}


def _normalizar(texto: str) -> List[str]:
  sin_tildes = unicodedata.normalize("NFKD", texto.lower())
  sin_tildes = "".join(c for c in sin_tildes if not unicodedata.combining(c))
  return [p for p in re.findall(r"[a-z0-9]+", sin_tildes) if p not in PALABRAS_VACIAS]


def buscar(pregunta: str, k: int = 3) -> List[Dict]:
  """Devuelve los k fragmentos más relevantes con su puntuación (0 a 1)."""
  palabras = set(_normalizar(pregunta))
  if not palabras:
    return []
  resultados = []
  for frag in BASE_NORMATIVA:
    claves = set(frag["claves"]) | set(_normalizar(frag["texto"]))
    aciertos = palabras & set(frag["claves"])
    cobertura = len(palabras & claves) / len(palabras)
    # Exigimos al menos una palabra clave del fragmento, no solo del texto
    relevancia = cobertura if aciertos else 0.0
    resultados.append({**frag, "relevancia": round(relevancia, 2)})
  resultados.sort(key=lambda r: r["relevancia"], reverse=True)
  return resultados[:k]


def responder(pregunta: str) -> Dict:
  """Respuesta con cita obligatoria o abstención."""
  mejores = buscar(pregunta)
  if not mejores or mejores[0]["relevancia"] < UMBRAL_RELEVANCIA:
    return {
        "respuesta": RESPUESTA_ABSTENCION,
        "citas": [],
        "relevancia": mejores[0]["relevancia"] if mejores else 0.0,
        "abstencion": True,
    }
  usados = [m for m in mejores if m["relevancia"] >= UMBRAL_RELEVANCIA]
  return {
      "respuesta": " ".join(m["texto"] for m in usados),
      "citas": [f"{m['norma']}, {m['articulo']} (vigente desde {m['vigente_desde']})" for m in usados],
      "relevancia": usados[0]["relevancia"],
      "abstencion": False,
  }
