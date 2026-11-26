"""TU TRABAJO. Los contratos completos y ejemplos están en docs/GUIA.md.
No importes soluciones externas ni leas escenarios_esperados.json desde el detector.
Las funciones deben trabajar con los argumentos recibidos, sin valores fijos de la demo.
"""
import math
from .common import timestamp, iso

def normalizar(row, sensor, catalog):
    """A1. Devuelve una COPIA validada y con fechas UTC, o lanza ValueError.
    Comprueba máquina/variable/unidad contra sensor; fechas con zona; ventana
    inclusiva del catálogo; valor numérico finito (no bool), rango FÍSICO y rejilla.
    Una superación del rango operativo se conserva. No modifiques row.
    """
    result = row.copy()
    expected = (
        ('machine_id', 'invalid_machine_id'),
        ('variable', 'invalid_variable'),
        ('unit', 'invalid_unit'),
    )
    for field, reason in expected:
        if result.get(field) != sensor[field]:
            raise ValueError(reason)

    observed_at = timestamp(result['timestamp_utc'])
    ingested_at = timestamp(result['ingested_at_utc'])
    start = timestamp(catalog['start'])
    end = timestamp(catalog['end'])
    if not start <= observed_at <= end:
        raise ValueError('outside_window')

    value = result.get('value')
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError('numeric_value_required')
    value = float(value)
    if (not math.isfinite(value)
            or value < sensor['physical_min']
            or value > sensor['physical_max']):
        raise ValueError('physical_range')

    elapsed = (observed_at - start).total_seconds()
    period = sensor['expected_period_s']
    if not math.isclose(elapsed % period, 0.0, abs_tol=1e-9):
        raise ValueError('off_grid')

    result['timestamp_utc'] = iso(observed_at)
    result['ingested_at_utc'] = iso(ingested_at)
    result['value'] = value
    return result

def clasificar(row, previous, event_collision=False):
    """A2. Devuelve 'new' o 'duplicate'; conflicto -> ValueError.
    event_collision -> event_id_collision. Si previous existe, comparar
    machine_id, variable, unit y value; diferencia -> conflicting_value.
    Mismo contenido de negocio = duplicado aunque cambien event_id o recepción.
    """
    if event_collision:
        raise ValueError('event_id_collision')
    if previous is None:
        return 'new'
    business_fields = ('machine_id', 'variable', 'unit', 'value')
    if any(row.get(field) != previous.get(field) for field in business_fields):
        raise ValueError('conflicting_value')
    return 'duplicate'

def superaciones(values, limit):
    """A3. Lista de bool: valor estrictamente mayor que limit.
    La agrupación temporal, 5/3 muestras y corte de huecos ya están proporcionados.
    """
    return [value > limit for value in values]

def estados(known_zero, values, planned, idle_kw):
    """A4. Dict con listas bool: idle_consumption, planned_stop, unplanned_stop.
    known_zero implica producción conocida y cero unidades (correctas+rechazadas).
    Consumo improductivo: cero producción y potencia > umbral.
    Parada: cero producción y potencia <= umbral; dividir según planned.
    No afirmar parada/consumo improductivo cuando producción es desconocida.
    """
    if not (len(known_zero) == len(values) == len(planned)):
        raise ValueError('length_mismatch')
    idle_consumption = []
    planned_stop = []
    unplanned_stop = []
    for zero, value, is_planned in zip(known_zero, values, planned):
        consuming = bool(zero and value > idle_kw)
        stopped = bool(zero and value <= idle_kw)
        idle_consumption.append(consuming)
        planned_stop.append(bool(stopped and is_planned))
        unplanned_stop.append(bool(stopped and not is_planned))
    return {
        'idle_consumption': idle_consumption,
        'planned_stop': planned_stop,
        'unplanned_stop': unplanned_stop,
    }

def energia(times, values, start, end, cadence=60):
    """A5. Devuelve (kWh, segundos cubiertos) para [start,end).
    Fechas ordenadas con zona. Retención del valor izquierdo entre muestras.
    Solo huecos positivos <= 1.5*cadence; recortar al periodo; no extrapolar.
    """
    start = timestamp(start)
    end = timestamp(end)
    samples = sorted(
        ((timestamp(moment), float(value)) for moment, value in zip(times, values)),
        key=lambda item: item[0],
    )
    kwh = 0.0
    covered_seconds = 0.0
    for (left, power), (right, _) in zip(samples, samples[1:]):
        duration = (right - left).total_seconds()
        if duration <= 0 or duration > 1.5 * cadence:
            continue
        segment_start = max(left, start)
        segment_end = min(right, end)
        seconds = (segment_end - segment_start).total_seconds()
        if seconds <= 0:
            continue
        kwh += power * seconds / 3600
        covered_seconds += seconds
    return kwh, covered_seconds

def intensidad(kwh, units_ok, energy_coverage, production_coverage, crossing):
    """A6. kWh/pieza correcta o None si no es evaluable.
    Requiere cobertura energética >= .95, producción >= .999999,
    ausencia de intervalos cruzados y units_ok > 0. No inventar ceros.
    """
    if (energy_coverage < .95
            or production_coverage < .999999
            or crossing
            or units_ok <= 0):
        return None
    return kwh / units_ok
