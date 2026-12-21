"""Métricas derivadas de los registros de inferencia.

Se alimentan de los mismos eventos que escribe el logger estructurado y
exponen volumen, tasa de error y distribución de latencia por endpoint.
"""

from __future__ import annotations

import math
import threading
from collections import defaultdict

_LOCK = threading.Lock()
_MAX_LATENCIES = 10_000
_ENDPOINTS: dict[str, dict] = defaultdict(
    lambda: {"count": 0, "errors": 0, "latencies_ms": []}
)


def record_request(
    endpoint: str,
    status: int,
    latency_ms: float,
    **labels: object,
) -> None:
    """Registra una llamada a inferencia para derivar métricas agregadas."""
    with _LOCK:
        bucket = _ENDPOINTS[endpoint]
        bucket["count"] += 1
        if status >= 400:
            bucket["errors"] += 1
        latencies = bucket["latencies_ms"]
        latencies.append(float(latency_ms))
        if len(latencies) > _MAX_LATENCIES:
            del latencies[: len(latencies) - _MAX_LATENCIES]
        for key, value in labels.items():
            bucket.setdefault(f"label_{key}", value)


def _percentile(values: list[float], percentile: float) -> float:
    if not values:
        return 0.0
    ordered = sorted(values)
    position = (len(ordered) - 1) * percentile
    lower = math.floor(position)
    upper = math.ceil(position)
    if lower == upper:
        return round(ordered[lower], 3)
    weight = position - lower
    return round(ordered[lower] * (1 - weight) + ordered[upper] * weight, 3)


def snapshot() -> dict:
    """Devuelve volumen, tasa de error y percentiles de latencia por endpoint."""
    with _LOCK:
        per_endpoint = {}
        total_count = 0
        total_errors = 0
        for endpoint, bucket in _ENDPOINTS.items():
            latencies = list(bucket["latencies_ms"])
            count = bucket["count"]
            total_count += count
            total_errors += bucket["errors"]
            per_endpoint[endpoint] = {
                "requests": count,
                "errors": bucket["errors"],
                "error_rate": round(bucket["errors"] / count, 4) if count else 0.0,
                "latency_ms_p50": _percentile(latencies, 0.50),
                "latency_ms_p95": _percentile(latencies, 0.95),
                "latency_ms_max": round(max(latencies), 3) if latencies else 0.0,
            }
        return {
            "requests_total": total_count,
            "errors_total": total_errors,
            "error_rate": round(total_errors / total_count, 4) if total_count else 0.0,
            "endpoints": per_endpoint,
        }


def reset() -> None:
    """Vacia las métricas (uso en tests)."""
    with _LOCK:
        _ENDPOINTS.clear()
