import os
from datasets import load_dataset
import pandas as pd

salida_dir = "bronce/cord_muestra"
os.makedirs(salida_dir, exist_ok=True)

dataset = load_dataset("naver-clova-ix/cord-v2", split="train", streaming=True)

filas = []
for i, fila in enumerate(dataset.take(10)):
  nombre_img = f"recibo_{i+1}.jpg"
  ruta_img = os.path.join(salida_dir, nombre_img)

  img = fila["image"]
  if img.mode != "RGB":
    img = img.convert("RGB")
  img.save(ruta_img, format="JPEG")

  filas.append({
      "id": i + 1,
      "archivo_imagen": nombre_img,
      "ground_truth": fila.get("ground_truth", ""),
  })

df = pd.DataFrame(filas)
df.to_parquet(os.path.join(salida_dir, "cord_muestra.parquet"), index=False)
print(f"Listo: {len(filas)} muestras guardadas en {salida_dir}")
