# Prueba ciega: instrucciones para quien escribe los casos

**Para quién:** Marina, la persona de Gobierno o la de Negocio. **No** Sergio: él ha escrito las reglas, y si escribe también los casos la prueba sale inflada.

**Por qué:** los 18 expedientes de `datos/` y las reglas los escribió la misma persona a la vez, así que las pruebas pasan «por diseño». Con casos escritos por otra persona, sin mirar el código, sabremos de verdad cuánto acierta el sistema. La idea viene de NIMBUS, el proyecto de Marina para el IndesIAhack 2026: allí el F1 bajó de 1,00 a 0,77 con la prueba ciega.

## Qué hacer

1. Abre `casos_ciegos.csv` con Excel. Va separado por punto y coma y los decimales pueden llevar coma, por ejemplo `4,5`.
2. Deja las filas `EJEMPLO-1` y `EJEMPLO-2` como guía (no se evalúan) y añade **entre 6 y 10 casos** nuevos, con `id` como `CIEGO-01`, `CIEGO-02`…
3. Inventa casos variados y algunos difíciles: un retraso justo en el límite, una causa que podría ser fuerza mayor, un pasajero que exagera, un recibo repetido, una maleta muy cara, una orden escondida en el relato…
4. Rellena las tres columnas `ESPERADO_` con lo que **tú** crees que debería pasar, según la normativa y el sentido común:
    - `ESPERADO_compensacion_eur`: 0, 125, 200, 250, 300, 400 o 600 (vacío en equipaje).
    - `ESPERADO_va_a_revision`: `si` o `no`.
    - `ESPERADO_motivo`: una frase con tu razonamiento.
5. Guarda como CSV (separado por punto y coma) con el mismo nombre.

## Columnas

| Columna | Qué poner |
| --- | --- |
| `tipo_reclamacion` | `Retraso/Cancelación EU261` o `Equipaje` |
| `distancia_km` | Distancia del vuelo en km |
| `intracomunitario` | `si` si los dos aeropuertos están en la UE |
| `retraso_llegada_h` | Retraso a la llegada según el sistema de la aerolínea, en horas |
| `cancelado` / `reubicado` | `si` / `no` |
| `causa_sistema` | Lo que registra la aerolínea (avería, niebla, huelga…) |
| `visibilidad_km` / `racha_viento_ms` | Solo si quieres simular mal tiempo (vacío si no) |
| `relato` | Lo que escribe el pasajero, con sus palabras |
| `gasto_*`, `n_factura` | Un gasto con su factura (vacío si no hay) |
| `pnr` | Código de reserva inventado |
| `dano_equipaje` | `leve`, `moderado`, `grave` o `no_determinable` |
| `confianza_foto` | De 0 a 1, lo segura que estaría la IA de la foto |

## Cómo se evalúa

Desde la carpeta `propuesta_ia`:

```
python scripts/evaluar_prueba_ciega.py
```

Saca la precisión, la cobertura y el F1 de «¿manda a revisión cuando debe?», cuántas compensaciones acierta exactamente y la lista de fallos. El detalle queda en `prueba_ciega/resultados_prueba_ciega.csv`.
