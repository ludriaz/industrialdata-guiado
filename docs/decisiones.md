# Registro de decisiones

## D-001 · Primera observación válida como dato canónico

- Fecha y alcance: 26-11-2026; trabajo individual; A2.
- Problema: duplicados exactos, conflictos y colisiones de `event_id` pueden llegar después.
- Alternativas: último valor gana, media de valores o primera observación válida.
- Decisión: conservar la primera observación aceptada para impedir correcciones silenciosas y mantener reproducibilidad.
- Límite: una corrección legítima necesita un proceso explícito.
- Comprobación: pruebas A2, `test_quality_counts` e idempotencia.

## D-002 · Desconocido no equivale a parada

- Fecha y alcance: 26-11-2026; trabajo individual; A4/A6.
- Problema: potencia sin producción que cubra todo el intervalo no demuestra cero unidades.
- Alternativas: imputar cero, prolongar el último estado o declarar desconocido.
- Decisión: clasificar solo cuando `known_zero` es verdadero.
- Consecuencia: evita falsos positivos aunque reduzca cobertura evaluable.
- Comprobación: `test_A4_unknown_is_not_stop` y `test_zero_and_missing_production`.

## D-003 · Energía sin extrapolación

- Fecha y alcance: 26-11-2026; trabajo individual; A5/A6.
- Problema: la última muestra no acredita cuánto tiempo se mantuvo la potencia.
- Alternativas: prolongar, interpolar o integrar solo pares válidos.
- Decisión: retención izquierda entre muestras separadas como máximo 1,5 cadencias, recortada a `[start,end)`.
- Consecuencia: los huecos reducen cobertura y pueden hacer no evaluable la intensidad.
- Comprobación: pruebas de potencia constante, hueco, no extrapolación y frontera horaria.

## Fuentes y ayudas

| Recurso / ayuda | URL o identificación | Uso concreto | Comprobación propia | Licencia si procede |
|---|---|---|---|---|
| [Plantilla docente](https://github.com/iesataulfoargentasor/industrialdata-ut1-guiado) | Repositorio público | Infraestructura, simulador, integración, panel y pruebas base | Ejecución completa en Docker | Repositorio docente |
| OpenAI Codex | Sesión 26-11-2026 | Implementación inicial, pruebas y redacción | Contratos A1–A7, 39 pruebas y experimentos reales | No aplica |

Incluid las ayudas de IA utilizadas y los errores o limitaciones encontrados al verificarlas.
