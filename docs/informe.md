# Informe técnico de IndustrialData

**Alumno:** propietario del repositorio `ludriaz/industrialdata-guiado`  
**Fecha:** 26-11-2026  
**Versión evaluada:** etiqueta `entrega-ut1`

## 1. Problema y alcance

La práctica construye una plataforma didáctica para seis máquinas y 22 sensores a partir de cuatro fuentes: telemetría JSON Lines, producción CSV, mantenimiento CSV y catálogo PostgreSQL. El objetivo es transformar originales trazables en capas Silver y Gold, detectar calidad e incidencias y calcular energía e intensidad con denominadores evaluables.

El alcance es un escenario sintético de 24 horas con cadencia de 60 segundos. No prueba causalidad, tiempo real, alta disponibilidad ni escalabilidad distribuida. La operación está planificada durante toda la ventana, por lo que no modela turnos externos.

## 2. Arquitectura y modelo

El flujo es `Raw → validación/reconciliación → Silver → reglas e integración temporal → publicación Gold → panel`. Los originales se conservan con hash SHA-256, archivo y línea. `current.json` cambia de forma atómica solo después de generar un snapshot completo.

- Telemetría: `event_id` identifica el evento y `(sensor_id,timestamp_utc)` es la clave canónica. Cada sensor pertenece a una máquina; una máquina tiene varios sensores, así que sensor→máquina es función, pero máquina→sensor no.
- Producción: `production_id` identifica intervalos no solapados por máquina con piezas correctas y rechazadas.
- Mantenimiento: `maintenance_id` identifica intervalos planificados o no planificados por máquina.
- Catálogo SQL: seis máquinas, 22 sensores, unidades, ventana, periodo, límites físicos y operativos. Rechaza claves huérfanas antes del análisis.

JSON Lines permite aislar una línea inválida; CSV representa tablas empresariales con esquema completo; SQL mantiene datos maestros con restricciones. Guardar Raw permite auditoría, repetición y prueba de que el procesamiento no alteró el original.

## 3. Proceso y decisiones de calidad

A1 normaliza ambas fechas a UTC y valida identidad, zona horaria, ventana inclusiva, número finito, rango físico y rejilla. Un límite operativo superado sigue siendo una observación válida: es la evidencia de una posible incidencia.

A2 conserva la primera observación aceptada. En la ejecución inicial hubo 31.697 entradas: 31.691 nuevas, un duplicado y cinco rechazadas. La ecuación `input = accepted_new + duplicates + rejected` se cumple. Al repetir no apareció ninguna fila nueva; tras incorporar el lote tardío se añadió exactamente una fila y la cobertura de `M01_temperature` pasó a completa.

A3 y A4 producen banderas; el agrupador proporcionado decide episodios y corta huecos mayores que 1,5 cadencias. Una coincidencia con mantenimiento solo clasifica el intervalo como planificado, no demuestra causalidad.

A5 integra potencia con retención izquierda solo entre pares válidos y nunca extrapola la última muestra. A6 devuelve intensidad solo con cobertura energética ≥95 %, cobertura productiva prácticamente completa, ningún intervalo cruzado y piezas correctas positivas.

## 4. Hallazgos

1. **Calidad localizada.** Antes del lote tardío, `M01_temperature` tenía una muestra ausente; después quedó completa. `M03_temperature` conserva diez ausencias consecutivas, cobertura 99,3056 %, y genera un episodio de 10 minutos. La cobertura global alta puede ocultar un hueco local relevante.
2. **Seis episodios diferenciados.** Se detectaron temperatura alta en M01 (5 muestras), vibración alta en M02 (3), ausencia de temperatura en M03 (10), consumo improductivo en M04 (10), parada planificada en M05 (10) y no planificada en M06 (10). Son clasificaciones deterministas, no diagnósticos causales.
3. **Energía similar, contexto distinto.** La energía diaria por máquina quedó entre 47,64 y 48,02 kWh. M05 y M06 consumen algo menos durante sus paradas, pero atribuir el descenso al mantenimiento requeriría evidencia adicional.
4. **La calidad cambia la conclusión.** Las 144 horas-máquina resultaron evaluables y la intensidad media se situó cerca de 0,0167 kWh/pieza. Si se elimina la producción de M04, la prueba de integración demuestra que su intensidad pasa a desconocida: informar cero sugeriría falsamente eficiencia perfecta.

## 5. Verificación, rendimiento y coste

Resultados: 4 pruebas de infraestructura, 19 de alumno y 16 de integración superadas. La persistencia conservó 31.692 filas, 45 archivos y los conteos SQL (6 máquinas, 22 sensores y 5 ajustes) al recrear contenedores sin borrar el volumen.

En complejidad, para 11.000 elementos la lista tardó una mediana de 0,2876 s y el conjunto 0,000458 s. La lista realiza búsquedas lineales repetidas; el conjunto usa memoria O(n) a cambio de pertenencia esperada O(1). Tres repeticiones pequeñas no constituyen un benchmark universal.

Para 31.692 filas, CSV ocupó 7.237.020 bytes y Parquet 1.210.505 bytes (83,3 % menos). CSV leyó y agregó en 0,0495 s de mediana frente a 0,0671 s de Parquet; Parquet usó mayor RSS. La caché no se vació y el tamaño es pequeño, por lo que no se generaliza una ventaja temporal.

Pandas y Spark 4.0.3 produjeron resultados equivalentes con `rtol=atol=1e-9`. En un millón de observaciones, las repeticiones calientes fueron ~1,04–1,10 s en pandas y ~0,63–0,74 s en Spark, pero el primer Spark tardó 4,88 s y el arranque 3,68 s. Es `local[2]`, no un clúster.

El perfil de 101.211 filas tardó 4,24 s y alcanzó ~440 MB RSS; el de 1.012.011 tardó 37,01 s y ~2,24 GB RSS. El snapshot de un millón ocupó 45,5 MB. Una extrapolación lineal a 365 días estima ~16,6 GB/año por copia, sin incluir replicación, índices ni copias de seguridad.

## 6. Limitaciones y siguiente iteración

Los datos caben en memoria; un millón de filas no demuestra escalabilidad distribuida. Faltan el reinicio real del motor Docker Desktop, captura o vídeo de defensa y validación con señales físicas reales. La siguiente iteración debería añadir contratos versionados, monitorización de latencia, política explícita de correcciones, particionado temporal y pruebas de carga sostenida.

## 7. Fuentes, ayudas y aportaciones

La plantilla, simulador, catálogo, integración temporal, publicador, panel y pruebas de referencia proceden del repositorio docente. La aportación individual es A1–A7, tres pruebas propias, decisiones, ejecución reproducible e interpretación. Se utilizó OpenAI Codex para una primera implementación y redacción; todo se contrastó con contratos, pruebas y mediciones locales. Véase `docs/decisiones.md`.

## Anexo: reproducción

```console
cp .env.example .env
docker compose build pipeline
docker compose up -d --wait db dashboard
docker compose run --rm simulator
docker compose run --rm pipeline
docker compose run --rm pipeline python -m pytest -q
docker compose run --rm pipeline python scripts/benchmark.py
docker compose --profile spark run --rm spark
```
