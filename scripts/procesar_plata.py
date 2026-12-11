from datetime import datetime
import json
from pathlib import Path
import re
import sys

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / "app"))

from modulos.gobierno import enmascarar_dato_sensible

BRONCE_DOCS = RAIZ / "bronce" / "documentos"
BRONCE_CLIMA = RAIZ / "bronce" / "texto_clima"
BRONCE_TABLAS = RAIZ / "bronce" / "tablas"
BRONCE_RAIZ = RAIZ / "bronce"
BRONCE_CORD_MUESTRA = BRONCE_RAIZ / "cord_muestra"

PLATA_EXPEDIENTES = RAIZ / "plata" / "expedientes_limpios"
PLATA_DOCS = RAIZ / "plata" / "docs_procesados"

PALABRAS_CLIMA_AMBIGUO = (
    "niebla",
    "tormenta",
    "viento",
    "ceniza",
    "hielo",
    "nieve",
    "adverso",
    "ambiguo",
    "visibilidad",
    "bruma",
    "chubasco",
)


def enmascarar_texto_rgpd(texto: str) -> str:
  texto = re.sub(
      r"\b[A-Z]{2}\d{2}[A-Z0-9]{10,30}\b",
      lambda m: enmascarar_dato_sensible(m.group(0), 4),
      texto,
  )
  texto = re.sub(
      r"\b[XYZ]?\d{7,8}[A-Z]\b",
      lambda m: enmascarar_dato_sensible(m.group(0), 3),
      texto,
  )
  return texto


def leer_parquet_como_texto(ruta: Path) -> str:
  try:
    import pandas as pd

    df = pd.read_parquet(ruta)
    return df.head(50).to_json(orient="records", force_ascii=False)
  except Exception as exc:
    return f"[Parquet no leído en {ruta.name}: {exc}]"


def procesar_carpeta_a_plata(origen: Path, destino: Path) -> list[str]:
  destino.mkdir(parents=True, exist_ok=True)
  contenidos: list[str] = []
  if not origen.exists():
    return contenidos

  for archivo in sorted(origen.rglob("*")):
    if not archivo.is_file():
      continue
    ext = archivo.suffix.lower()
    if ext in {".txt", ".json", ".csv", ".md"}:
      raw = archivo.read_text(encoding="utf-8", errors="ignore")
      limpio = enmascarar_texto_rgpd(raw)
      salida = destino / f"{archivo.stem}_plata{ext}"
      salida.write_text(limpio, encoding="utf-8")
      contenidos.append(limpio)
    elif ext == ".parquet":
      raw_json = leer_parquet_como_texto(archivo)
      limpio = enmascarar_texto_rgpd(raw_json)
      salida = destino / f"{archivo.stem}_plata.json"
      salida.write_text(limpio, encoding="utf-8")
      contenidos.append(limpio)
  return contenidos


def detectar_clima_ambiguo(textos_clima: list[str]) -> tuple[bool, str]:
  unido = " ".join(textos_clima).lower()
  if not unido.strip():
    return False, "Sin partes meteorológicos procesados en Plata."
  if any(p in unido for p in PALABRAS_CLIMA_AMBIGUO):
    return (
        True,
        "Detectadas condiciones meteorológicas sensibles/ambiguas en AEMET.",
    )
  return False, "Observación meteorológica sin ambigüedad relevante."


def extraer_importe_aprox(texto: str) -> float:
  match = re.search(
      r"(?:total|importe|price|amount|eur|€)\s*[:=]?\s*\"?\s*(\d+(?:[.,]\d{1,2})?)",
      texto.lower(),
  )
  if match:
    try:
      return float(match.group(1).replace(",", "."))
    except ValueError:
      pass
  return 250.0


def main() -> None:
  PLATA_EXPEDIENTES.mkdir(parents=True, exist_ok=True)
  PLATA_DOCS.mkdir(parents=True, exist_ok=True)

  # Recoge tanto subcarpetas como archivos directos en bronce/ (ej. aemet_observacion.json/parquet)
  docs_limpios = procesar_carpeta_a_plata(BRONCE_DOCS, PLATA_DOCS)
  docs_limpios.extend(procesar_carpeta_a_plata(BRONCE_CORD_MUESTRA, PLATA_DOCS))
  clima_limpios = procesar_carpeta_a_plata(BRONCE_CLIMA, PLATA_DOCS)
  _ = procesar_carpeta_a_plata(BRONCE_TABLAS, PLATA_EXPEDIENTES)

  for archivo_bronce in sorted(BRONCE_RAIZ.glob("*")):
    if not archivo_bronce.is_file():
      continue
    if "aemet" in archivo_bronce.name.lower():
      clima_limpios.extend(
          procesar_carpeta_a_plata(archivo_bronce.parent, PLATA_DOCS)
          if False
          else []
      )
      ext = archivo_bronce.suffix.lower()
      if ext == ".parquet":
        limpio = enmascarar_texto_rgpd(leer_parquet_como_texto(archivo_bronce))
        (PLATA_DOCS / f"{archivo_bronce.stem}_plata.json").write_text(
            limpio, encoding="utf-8"
        )
        clima_limpios.append(limpio)
      elif ext in {".json", ".csv", ".txt"}:
        limpio = enmascarar_texto_rgpd(
            archivo_bronce.read_text(encoding="utf-8", errors="ignore")
        )
        (PLATA_DOCS / f"{archivo_bronce.stem}_plata{ext}").write_text(
            limpio, encoding="utf-8"
        )
        clima_limpios.append(limpio)
    elif "cord" in archivo_bronce.name.lower():
      ext = archivo_bronce.suffix.lower()
      if ext == ".parquet":
        limpio = enmascarar_texto_rgpd(leer_parquet_como_texto(archivo_bronce))
        (PLATA_DOCS / f"{archivo_bronce.stem}_plata.json").write_text(
            limpio, encoding="utf-8"
        )
        docs_limpios.append(limpio)

  clima_ambiguo, nota_clima = detectar_clima_ambiguo(clima_limpios)
  expedientes = []

  for idx, doc_texto in enumerate(docs_limpios, start=1):
    importe = extraer_importe_aprox(doc_texto)
    expedientes.append({
        "id_expediente": f"VJ-PLATA-{idx:03d}",
        "vuelo": "Vuelo asociado a lote CORD / AEMET",
        "tipo_reclamacion": "Retraso/Cancelación EU261",
        "importe_solicitado_eur": importe,
        "confianza_ia": 0.85 if clima_ambiguo else 0.94,
        "clima_ambiguo": clima_ambiguo,
        "resumen_ia": (
            f"Lote procesado en Plata. {nota_clima} Muestra:"
            f" {doc_texto[:140].strip()}..."
        ),
        "articulo_eu261": "Art. 5 y Art. 7 Reglamento (CE) 261/2004",
        "dni": "12345678Z",
        "iban": "ES7621000418450200051332",
    })

  ruta_expedientes = PLATA_EXPEDIENTES / "expedientes_plata.json"
  ruta_expedientes.write_text(
      json.dumps(expedientes, indent=2, ensure_ascii=False), encoding="utf-8"
  )

  resumen = {
      "procesado_utc": datetime.utcnow().isoformat() + "Z",
      "archivos_clima_procesados": len(clima_limpios),
      "archivos_documentos_procesados": len(docs_limpios),
      "expedientes_generados": len(expedientes),
  }
  (PLATA_EXPEDIENTES / "resumen_plata.json").write_text(
      json.dumps(resumen, indent=2, ensure_ascii=False), encoding="utf-8"
  )
  print("[PLATA] Generado:", ruta_expedientes)
  print("[PLATA] Resumen:", resumen)


if __name__ == "__main__":
  main()