import os
import pandas as pd
import requests

API_KEY = os.environ.get("AEMET_API_KEY", "")
headers = {"api_key": API_KEY, "accept": "application/json"}
url = "https://opendata.aemet.es/opendata/api/observacion/convencional/todas"

res = requests.get(url, headers=headers).json()

if res.get("estado") == 200 and "datos" in res:
    datos_res = requests.get(res["datos"]).json()
    df = pd.DataFrame(datos_res)
    df.to_json(
        "bronce/aemet_observacion.json",
        orient="records",
        force_ascii=False,
        indent=2,
    )
    df.to_parquet("bronce/aemet_observacion.parquet", index=False)
    print("Guardado OK:", df.shape)
else:
    print("Error:", res)
    