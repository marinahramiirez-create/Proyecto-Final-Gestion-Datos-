"""Prueba ciega (idea tomada de NIMBUS, el proyecto de Marina).

Otra persona del equipo escribe casos en prueba_ciega/casos_ciegos.csv SIN
mirar el código, con el resultado que ella espera. Este script pasa cada
caso por el sistema (lector simulado + reglas fijas) y cuenta los aciertos.

Uso, desde la carpeta propuesta_ia:
    python scripts/evaluar_prueba_ciega.py
    python scripts/evaluar_prueba_ciega.py ruta/a/otro.csv

El CSV va separado por punto y coma y admite decimales con coma (4,5),
como lo guarda Excel en español. Las filas cuyo id empieza por EJEMPLO
no se evalúan.
"""
import csv
from pathlib import Path
import sys
from typing import Dict, List

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / "app"))

from modulos.clima import clima_ambiguo  # noqa: E402
from modulos.ocr_vision import analizar_expediente  # noqa: E402
from modulos.reglas_negocio import (  # noqa: E402
    Expediente,
    evaluar_alertas,
    propuesta_pago,
)

RUTA_POR_DEFECTO = RAIZ / "prueba_ciega" / "casos_ciegos.csv"


def numero(valor: str):
  """'4,5' -> 4.5 · '1.050,25' -> 1050.25 · '' -> None"""
  v = (valor or "").strip().replace("€", "").replace(" ", "")
  if not v:
    return None
  if "," in v:
    v = v.replace(".", "").replace(",", ".")
  return float(v)


def si_no(valor: str) -> bool:
  return (valor or "").strip().lower() in {"si", "sí", "s", "true", "1", "x", "yes"}


def fila_a_expediente(f: Dict) -> Expediente:
  gastos = []
  if (f.get("gasto_concepto") or "").strip():
    gastos.append({
        "concepto": f["gasto_concepto"].strip(),
        "importe_eur": numero(f.get("gasto_importe_eur", "")),
        "moneda": (f.get("gasto_moneda") or "EUR").strip().upper() or "EUR",
        "n_factura": (f.get("n_factura") or "").strip(),
        "confianza": 95,
    })
  meteo = None
  if (f.get("visibilidad_km") or "").strip() or (f.get("racha_viento_ms") or "").strip():
    meteo = {"vis": numero(f.get("visibilidad_km", "")), "vmax": numero(f.get("racha_viento_ms", ""))}
  ambiguo, _ = clima_ambiguo(meteo)

  datos = {
      "id_expediente": f["id"].strip(),
      "vuelo": f"{f.get('vuelo', '').strip()} ({f.get('origen', '').strip()} -> {f.get('destino', '').strip()})",
      "tipo_reclamacion": f["tipo_reclamacion"].strip(),
      "retraso_llegada_h": numero(f.get("retraso_llegada_h", "")),
      "causa_sistema": (f.get("causa_sistema") or "").strip(),
      "cancelado": si_no(f.get("cancelado", "")),
      "relato": (f.get("relato") or "").strip(),
      "gastos": gastos,
  }
  lectura = analizar_expediente(datos)  # modo simulado
  alertas_ia = [a for a in lectura["alertas"]]
  if lectura.get("posible_circunstancia_extraordinaria"):
    alertas_ia.append("posible_circunstancia_extraordinaria")

  return Expediente(
      id_expediente=datos["id_expediente"],
      vuelo=datos["vuelo"],
      tipo_reclamacion=datos["tipo_reclamacion"],
      importe_solicitado_eur=numero(f.get("importe_solicitado_eur", "")) or 0.0,
      confianza_ia=0.95,  # supuesto: documentos legibles
      clima_ambiguo=ambiguo,
      resumen_ia="",
      articulo_eu261="",
      dni_mascara="",
      iban_mascara="",
      pnr=(f.get("pnr") or "").strip(),
      distancia_km=numero(f.get("distancia_km", "")),
      intracomunitario=si_no(f.get("intracomunitario", "si")),
      retraso_llegada_h=datos["retraso_llegada_h"],
      cancelado=datos["cancelado"],
      reubicado=si_no(f.get("reubicado", "")),
      gastos=gastos,
      dano_equipaje=(f.get("dano_equipaje") or "no_aplica").strip() or "no_aplica",
      confianza_foto=numero(f.get("confianza_foto", "")),
      alertas_ia=alertas_ia,
  )


def evaluar(ruta: Path) -> Dict:
  with open(ruta, encoding="utf-8-sig", newline="") as fh:
    filas = [f for f in csv.DictReader(fh, delimiter=";") if not f["id"].strip().upper().startswith("EJEMPLO")]
  exps = [fila_a_expediente(f) for f in filas]

  resultados: List[Dict] = []
  tp = fp = fn = tn = cuantia_ok = cuantia_total = 0
  for f, exp in zip(filas, exps):
    alertas = evaluar_alertas(exp, exps)
    va_a_revision = bool(alertas)
    esperado_rev = si_no(f.get("ESPERADO_va_a_revision", ""))
    compensacion = propuesta_pago(exp)["compensacion_ce261_eur"]
    esperado_comp = numero(f.get("ESPERADO_compensacion_eur", ""))

    if va_a_revision and esperado_rev:
      tp += 1
    elif va_a_revision and not esperado_rev:
      fp += 1
    elif not va_a_revision and esperado_rev:
      fn += 1
    else:
      tn += 1
    acierto_cuantia = None
    if esperado_comp is not None:
      cuantia_total += 1
      acierto_cuantia = abs(compensacion - esperado_comp) < 0.01
      cuantia_ok += acierto_cuantia

    resultados.append({
        "id": exp.id_expediente,
        "esperado_revision": "si" if esperado_rev else "no",
        "sistema_revision": "si" if va_a_revision else "no",
        "esperado_compensacion": esperado_comp,
        "sistema_compensacion": compensacion,
        "acierta": (va_a_revision == esperado_rev) and (acierto_cuantia is not False),
        "alertas": " | ".join(alertas),
        "motivo_esperado": (f.get("ESPERADO_motivo") or "").strip(),
    })

  precision = tp / (tp + fp) if tp + fp else 0.0
  cobertura = tp / (tp + fn) if tp + fn else 0.0
  f1 = 2 * precision * cobertura / (precision + cobertura) if precision + cobertura else 0.0
  return {
      "n_casos": len(filas),
      "revision": {"precision": round(precision, 2), "cobertura": round(cobertura, 2), "f1": round(f1, 2),
                   "tp": tp, "fp": fp, "fn": fn, "tn": tn},
      "cuantia_exacta": f"{cuantia_ok}/{cuantia_total}",
      "casos": resultados,
  }


def main() -> None:
  ruta = Path(sys.argv[1]) if len(sys.argv) > 1 else RUTA_POR_DEFECTO
  m = evaluar(ruta)
  if m["n_casos"] == 0:
    print("Todavía no hay casos ciegos (solo los EJEMPLO). Ver prueba_ciega/INSTRUCCIONES.md.")
    return
  print(f"Casos evaluados: {m['n_casos']}")
  r = m["revision"]
  print(f"¿Manda a revisión cuando debe?  precisión {r['precision']} · cobertura {r['cobertura']} · F1 {r['f1']}")
  print(f"  (acierta revisión: {r['tp']} · revisión de más: {r['fp']} · se le escapa: {r['fn']} · bien sin revisión: {r['tn']})")
  print(f"Compensación exacta: {m['cuantia_exacta']}")
  fallos = [c for c in m["casos"] if not c["acierta"]]
  print(f"\nFallos ({len(fallos)}):")
  for c in fallos:
    print(f"  {c['id']}: esperaba revisión={c['esperado_revision']} y {c['esperado_compensacion']} €;"
          f" el sistema dice revisión={c['sistema_revision']} y {c['sistema_compensacion']} €")
    print(f"     motivo esperado: {c['motivo_esperado'] or '-'}")
    print(f"     alertas del sistema: {c['alertas'] or '-'}")

  salida = ruta.with_name("resultados_prueba_ciega.csv")
  with open(salida, "w", encoding="utf-8-sig", newline="") as fh:
    w = csv.DictWriter(fh, fieldnames=list(m["casos"][0].keys()) if m["casos"] else ["id"], delimiter=";")
    w.writeheader()
    w.writerows(m["casos"])
  print(f"\nDetalle guardado en {salida}")


if __name__ == "__main__":
  main()
