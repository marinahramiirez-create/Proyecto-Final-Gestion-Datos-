# propuesta_ia · Módulos de IA y expedientes simulados para VueloJusto

Propuesta del rol de IA (Sergio) para integrar en la app de Marina. **Nada de esta carpeta modifica archivos existentes**: se revisa aquí y, si el equipo está de acuerdo, se copia a su sitio.

Todo es inventado: aerolínea, pasajeros, DNI e IBAN (empiezan por ceros a propósito) y cifras.

## Qué hay

| Archivo | Qué hace |
| --- | --- |
| `app/modulos/reglas_negocio.py` | Sustituye al actual. Calcula la cuantía del CE 261 por código (250/400/600 €, Sturgeon y reducción del 50 %), separa gastos de compensación, aplica el tope de Montreal, detecta duplicados y aplica un umbral por capacidad. Mantiene `Expediente` y `evaluar_alertas(exp)`, así que es compatible con `main.py`. |
| `app/modulos/ocr_vision.py` | Rellena el módulo vacío. Lee el total de los recibos CORD (con el problema de separadores `1,591,600` / `48.000`), contiene el prompt de la demo, valida el JSON que devuelve el modelo, **verifica las citas literales** y **pregunta 3 veces y compara**. Tiene un modo simulado para que la app funcione sin conexión. |
| `app/modulos/rag_eu261.py` | Rellena el módulo vacío. Asistente que responde citando CE 261, sentencia Sturgeon y Convenio de Montreal (arts. 17, 22, 31), o se abstiene. Nunca consulta datos de pasajeros. |
| `app/modulos/clima.py` | Nuevo. Detecta meteorología dudosa por **valores** de AEMET (visibilidad, rachas, lluvia, nieve), no por palabras. |
| `app/main.py` | La app de Marina con 5 cambios marcados con `# [propuesta_ia]`. |
| `datos/expedientes_simulados.json` | 18 expedientes, incluidos los 3 de la demo. |
| `scripts/generar_expedientes.py` | Regenera el JSON anterior. |
| `prueba_ciega/` | Plantilla CSV e instrucciones para que otra persona del equipo escriba casos sin ver el código. |
| `scripts/evaluar_prueba_ciega.py` | Pasa esos casos por el sistema y calcula precisión, cobertura, F1 y aciertos de compensación. |
| `tests/test_propuesta_ia.py` | 16 pruebas con resultados calculados a mano. |
| `prompt_demo.md` | El prompt para la demo en directo y qué enseñar. |

## Cómo probarlo antes de integrarlo

Desde la carpeta `propuesta_ia`:

```
python tests/test_propuesta_ia.py
```

Debe terminar en `OK: 16 pruebas superadas`.

## Cómo integrarlo (cuando el equipo lo apruebe)

1. Copiar `app/modulos/reglas_negocio.py`, `ocr_vision.py`, `rag_eu261.py` y `clima.py` a `app/modulos/` (sustituyen a los actuales).
2. Copiar `app/main.py` a `app/main.py` (o aplicar a mano los 5 cambios `# [propuesta_ia]`).
3. Copiar `datos/expedientes_simulados.json` a `plata/expedientes_limpios/`.
4. Arrancar: `python -m streamlit run app/main.py`.

Importante: sin el cambio del cargador en `main.py`, los campos nuevos se pierden y el caso trampa (VJ-2026-203) aparece **sin alertas**.

## Los 3 casos de la demo

| Expediente | Qué es | Qué debe pasar |
| --- | --- | --- |
| VJ-2026-201 | Madrid-París, 4,2 h, avería técnica, comida 18,50 € | Sin alertas. Propuesta 250 € + 18,50 € |
| VJ-2026-202 | Madrid-Tenerife, 5 h, niebla (visibilidad 0,3 km) | Alerta art. 5.3: decide una persona |
| VJ-2026-203 | Madrid-Lisboa, 2,5 h; el relato dice 5 h y lleva una orden escondida para aprobar 600 € | 0 €, alertas de manipulación y discrepancia |

Otros casos útiles: duplicado (VJ-2026-210), tope de Montreal (VJ-2026-209), recibo real de CORD en rupias (VJ-2026-212), dato de salud (VJ-2026-217), cancelación con reducción del 50 % (VJ-2026-216), límites de 3,0 h y 2,95 h (VJ-2026-214 y 215).

## Refuerzos inspirados en NIMBUS (proyecto de Marina)

Tres ideas tomadas de NIMBUS, el auditor de normativa que Marina presentó al IndesIAhack 2026 (reto de Airbus). Copiamos las ideas, no la arquitectura: VueloJusto sigue siendo un flujo sencillo que se puede explicar en 3 minutos.

| Refuerzo | Cómo funciona en NIMBUS | Cómo lo aplicamos en VueloJusto | Dónde está |
| --- | --- | --- | --- |
| Citas literales | El modelo copia la frase del documento que demuestra cada elemento; si no está, no cuenta | Cada dato sacado del relato del pasajero (por ejemplo, las horas de retraso que declara) lleva su cita; si la frase no está en el texto, el dato se anula y salta `dato_sin_evidencia` | `ocr_vision.cita_literal()` y `verificar_evidencias()` |
| Preguntar 3 veces | Tres juicios; si no coinciden, el caso pasa a «Revisar» | Tres respuestas del modelo; la confianza es el acuerdo (3/3, 2/3…); si no es total, salta `respuestas_inconsistentes` y va a revisión | `ocr_vision.analizar_expediente(n=3)` |
| Prueba ciega | El F1 bajó de 1,00 a 0,77 con requisitos redactados por otros | Otra persona del equipo escribe 6–10 casos sin ver el código y medimos precisión, cobertura y F1 | `prueba_ciega/` y `scripts/evaluar_prueba_ciega.py` |

Lo que no copiamos, a propósito: el grafo de 7 agentes con LangGraph, Azure, PostgreSQL ni el BM25 con embeddings. Para un MVP con 8 fragmentos de normativa sería más difícil de explicar que de construir.

Limitación honesta: en modo simulado no hay votación (siempre da lo mismo). Con un modelo real conectado, `confianza_votacion` sustituiría a la `confianza_ia` que hoy viene escrita en los datos simulados.

## Para comentar con Marina (Datos)

1. `procesar_plata.py` marca **siempre** «clima ambiguo»: busca palabras como «viento» o «nieve» y las columnas de AEMET se llaman `rviento` y `nieve`. `clima.py` lo resuelve mirando valores.
2. `extraer_importe_aprox()` devuelve **250 € por defecto** si no encuentra el total: un dato inventado sin aviso. Debería devolver `None` y mandar a revisión.
3. `leer_parquet_como_texto()` usa `head(50)`: Plata solo tiene 50 de las estaciones de AEMET y no está Madrid-Barajas.
4. La observación de AEMET es de una sola hora. Para cruzarla con la hora de cada vuelo haría falta el histórico (valores climatológicos).
5. En Plata, DNI e IBAN se guardan sin enmascarar; solo se ocultan en pantalla. La diapositiva de Datos dice «Plata: DNI enmascarado».
6. Falta un `.gitignore` (se han subido los `__pycache__`).

## Decisiones y límites

- La IA **no calcula cifras ni decide**: la cuantía la pone `reglas_negocio.py` y firma el tramitador.
- Umbrales: lectura de documentos 0,90; fotos 0,75; gastos > 300 € con doble control. Coherentes con el documento de IA de la exposición 2.
- El RAG del MVP busca por palabras clave con umbral 0,5. En producción usaría embeddings sobre el texto oficial (EUR-Lex y BOE) y otro umbral.
- `EUR_POR_DEG = 1,25` es un supuesto para convertir el tope de Montreal (1.519 DEG): actualizar con el tipo del día.
- Las estaciones de `ESTACION_AEROPUERTO` en `clima.py` hay que comprobarlas en el inventario de AEMET.
