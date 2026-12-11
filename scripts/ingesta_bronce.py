from datetime import datetime
from pathlib import Path
import subprocess
import sys

RAIZ = Path(__file__).resolve().parent.parent
BRONCE_DOCS = RAIZ / "bronce" / "documentos"
BRONCE_CLIMA = RAIZ / "bronce" / "texto_clima"
BRONCE_TABLAS = RAIZ / "bronce" / "tablas"


def ejecutar_script_fuente(nombre_script: str, destino: Path) -> None:
  destino.mkdir(parents=True, exist_ok=True)
  ruta_script = RAIZ / nombre_script
  if not ruta_script.exists():
    print(f"[AVISO] No se encontró {ruta_script}, se omite.")
    return

  print(f"[BRONCe] Ejecutando {nombre_script} -> destino sugerido: {destino}")
  resultado = subprocess.run(
      [sys.executable, str(ruta_script)],
      cwd=str(RAIZ),
      capture_output=True,
      text=True,
  )
  if resultado.returncode == 0:
    print(f"[OK] {nombre_script} finalizado correctamente.")
    if resultado.stdout.strip():
      print(resultado.stdout.strip())
  else:
    print(f"[ERROR] Fallo en {nombre_script}:")
    print(resultado.stderr.strip())


def main() -> None:
  print(f"=== Ingesta Capa Bronce ({datetime.utcnow().isoformat()}Z) ===")
  ejecutar_script_fuente("extraer_cord.py", BRONCE_DOCS)
  ejecutar_script_fuente("extraer_aemet.py", BRONCE_CLIMA)
  BRONCE_TABLAS.mkdir(parents=True, exist_ok=True)


if __name__ == "__main__":
  main()
  