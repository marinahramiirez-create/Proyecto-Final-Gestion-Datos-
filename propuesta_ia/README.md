# propuesta_ia · Módulos de IA y expedientes simulados para VueloJusto

Propuesta del rol de IA (Sergio) para integrar en la app de Marina. **Nada de esta carpeta modifica archivos existentes**: se revisa aquí y, si el equipo está de acuerdo, se copia a su sitio.

Todo es inventado: aerolínea, pasajeros, DNI e IBAN (empiezan por ceros a propósito) y cifras.

## Qué hay

| Archivo | Qué hace |
| --- | --- |
| `app/modulos/reglas_negocio.py` | Sustituye al actual. Calcula la cuantía del CE 261 por código (250/400/600 €, Sturgeon y reducción del 50 %), separa gastos de compensación, aplica el tope de Montreal, detecta duplicados y aplica un umbral por capacidad. Mantiene `Expediente` y `evaluar_alertas(exp)`, así que es compatible con `main.py`. |
| `app/modulos/ocr_vision.py` | Rellena el módulo vacío. Lee el total de los recibos CORD (con el problema de separadores `1,591,600` / `48.000`), contiene el prompt de la demo, valida el JSON que devuelve el modelo, **verifica las citas literales** y **pregunta 3 veces y compara**. Tiene un modo simulado para que la app funcione sin conexión. |
| `app/modulos/rag_eu261.py` | Rellena el módulo vacío. Asistente que responde citando CE 261, sentencia Sturgeon y Convenio de Montreal (arts. 17, 22, 31), o se abstiene. Nunca consulta datos de pasajeros. |
| `app/modulos/entrada.py` | Nuevo. Bandeja de entrada en directo: expedientes al azar, escritos a mano o recibidos por QR desde un formulario de Google. Las alertas no vienen escritas: las calcula el sistema al llegar. |
| `app/modulos/clima.py` | Nuevo. Detecta meteorología dudosa por **valores** de AEMET (visibilidad, rachas, lluvia, nieve), no por palabras. |
| `app/main.py` | La app de Marina con los cambios marcados con `# [propuesta_ia]`, incluida la «Bandeja de entrada». |
| `datos/expedientes_simulados.json` | 18 expedientes, incluidos los 3 de la demo. |
| `scripts/generar_expedientes.py` | Regenera el JSON anterior. |
| `formulario_qr/crear_formulario.gs` | Script de Google Apps Script que crea el formulario del QR y su hoja de respuestas en un clic. |
| `prueba_ciega/` | Plantilla CSV e instrucciones para que otra persona del equipo escriba casos sin ver el código. |
| `scripts/evaluar_prueba_ciega.py` | Pasa esos casos por el sistema y calcula precisión, cobertura, F1 y aciertos de compensación. |
| `tests/test_propuesta_ia.py` | 20 pruebas con resultados calculados a mano. |
| `prompt_demo.md` | El prompt para la demo en directo y qué enseñar. |

## Cómo probarlo antes de integrarlo

Desde la carpeta `propuesta_ia`:

```
python tests/test_propuesta_ia.py
```

Debe terminar en `OK: 20 pruebas superadas`.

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

## Bandeja de entrada en directo (para que la demo no parezca preparada)

En la app, el desplegable **«📥 Bandeja de entrada»** tiene cuatro pestañas:

| Pestaña | Qué hace |
| --- | --- |
| 📱 Por QR (compañeros) | Trae las reclamaciones que la clase ha rellenado en el móvil |
| 🎲 Al azar | Genera una reclamación al azar; a veces con orden escondida, exageración o factura repetida |
| ✍️ Escríbelo tú | Formulario dentro de la app, para que alguien escriba el relato en el portátil |
| 🧹 Preparar demo | Borra lo que ha llegado en directo, para empezar de cero |

Cada expediente nuevo se guarda en Bronce tal cual llega (`bronce/expedientes_entrantes/`), se procesa a Plata (`plata/expedientes_limpios/expedientes_entrantes.json`) y queda pendiente de firma. Esos archivos no se suben a GitHub (están en `.gitignore`).

En las reclamaciones por QR el pasajero solo da su versión. El retraso y la causa oficiales los pone el sistema de la aerolínea, que aquí está simulado: casi siempre coinciden con lo que dice el pasajero, pero a veces el registro dice menos horas, y se ve si el sistema detecta la discrepancia.

### Cómo montar el formulario del QR (una vez, unos 5 minutos)

**Opción rápida (recomendada): el script `formulario_qr/crear_formulario.gs`**

1. Con tu cuenta **personal** de Gmail (las de la universidad pueden bloquear compartir la hoja), entra en [script.google.com](https://script.google.com) → «Nuevo proyecto».
2. Borra lo que haya, pega el contenido de `formulario_qr/crear_formulario.gs` y guarda.
3. Elige la función `crearFormularioVueloJusto` y pulsa **Ejecutar**. Acepta los permisos: «Configuración avanzada» → «Ir a… (no seguro)». Es normal, porque el script es tuyo.
4. En el «Registro de ejecución» salen los enlaces del **FORMULARIO** (para el QR) y de la **HOJA** (para la app). El script ya deja la hoja compartida como lector y desactiva la recogida de correos.

**Opción manual**

1. En Google Forms, crea un formulario con estas preguntas, **con el mismo texto** (la app las reconoce por sus palabras):
1. **¿Qué te ha pasado?** · Opción múltiple: Mi vuelo llegó con retraso / Mi maleta llegó dañada
2. **¿Qué vuelo era?** · Desplegable: Madrid → París / Madrid → Roma / Barcelona → Ámsterdam / Madrid → Berlín / Madrid → Atenas / Madrid → Tenerife / Barcelona → Lisboa / Madrid → Dublín / Málaga → Londres / Madrid → Nueva York / Barcelona → Casablanca / Madrid → Ciudad de México / Valencia → Palma / Sevilla → Bruselas
3. **¿Cuántas horas de retraso tuviste al llegar?** · Respuesta corta (número)
4. **Cuéntanos qué pasó** · Párrafo
5. **¿Cuánto dinero reclamas? (€)** · Respuesta corta (número)
6. **¿Tuviste gastos? (€, pon 0 si no)** · Respuesta corta (número)
7. **Si fue la maleta: ¿cómo de dañada está?** · Opción múltiple: Leve / Moderado / Grave / No lo sé
8. **Es una demo: no escribo datos reales (nombre, DNI, teléfono…)** · Casilla obligatoria: Entendido
2. Pestaña **Respuestas** → **Vincular con Hojas de cálculo** → crear hoja nueva.
3. En la hoja: **Compartir** → «Cualquier persona con el enlace» → **Lector**. Copia el enlace de la hoja.
4. En la app: pestaña «📱 Por QR», pega el enlace y pulsa **Recibir respuestas nuevas**. La app lo recuerda para la próxima vez.
5. El QR: en Google Forms, **Enviar** → icono de enlace → copiar. Ábrelo en Chrome y, con clic derecho, **Crear código QR para esta página**. Ponlo en una diapositiva.

El formulario no pide ningún dato personal (ni nombre, ni DNI, ni correo): es minimización de datos (art. 5 del RGPD), y conviene decirlo en la exposición. En Google Forms, desactiva «Recopilar direcciones de correo electrónico».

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
