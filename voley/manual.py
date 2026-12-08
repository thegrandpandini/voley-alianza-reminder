"""Partidos que NO están en la FPV.

La FPV sólo publica lo que organiza. Torneos internacionales (Mundial de Clubes
de la FIVB, amistosos, copas) no aparecen en su API por más que se reintente.

Este módulo lee `data/partidos_manual.json` y los convierte en partidos
normales, para que el calendario los incluya igual que los de la FPV.
"""

from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path

from . import config
from .match import Match


class ManualError(RuntimeError):
    """El archivo de partidos manuales está mal formado."""


def _parse_start(value: str) -> datetime:
    """'2026-12-08T18:30' en hora de Perú (la del cartel del torneo)."""
    clean = str(value).strip().replace(" ", "T")
    if clean.endswith("Z"):
        clean = clean[:-1]
    if len(clean) == 16:
        clean = f"{clean}:00"
    naive = datetime.strptime(clean[:19], "%Y-%m-%dT%H:%M:%S")
    return naive.replace(tzinfo=config.PERU_TZ)


def _build(entry: dict, index: int) -> Match:
    missing = [key for key in ("id", "start", "home", "away") if not entry.get(key)]
    if missing:
        raise ManualError(
            f"Entrada #{index + 1} sin los campos obligatorios {missing}. "
            "Mínimo: id, start, home, away."
        )

    try:
        duration = int(entry.get("duration_min", config.DEFAULT_DURATION_MIN))
    except (TypeError, ValueError):
        duration = config.DEFAULT_DURATION_MIN
    if not 30 <= duration <= 300:
        duration = config.DEFAULT_DURATION_MIN

    return Match(
        fpv_id=0,                                  # no viene de la FPV
        start=_parse_start(entry["start"]),
        duration_min=duration,
        home=str(entry["home"]).strip(),
        away=str(entry["away"]).strip(),
        venue=str(entry.get("venue", "")).strip(),
        competition=str(entry.get("competition", "Otro torneo")).strip(),
        url=str(entry.get("url", "")).strip(),
        is_finished=False,
        home_is_followed=str(entry["home"]).strip().lower().startswith("alianza"),
        manual_id=str(entry["id"]).strip(),
    )


def load(path: str | None = None) -> tuple[list[Match], list[str]]:
    """Devuelve (partidos, avisos). Si el archivo no existe, no es un error."""
    source = Path(path or config.MANUAL_FILE)
    if not source.exists():
        return [], []

    try:
        raw = json.loads(source.read_text(encoding="utf-8"))
    except json.JSONDecodeError as error:
        raise ManualError(f"{source} no es JSON válido: {error}") from error

    if not isinstance(raw, list):
        raise ManualError(f"{source} debe contener una lista [ ... ] de partidos.")

    matches: list[Match] = []
    warnings: list[str] = []
    for index, entry in enumerate(raw):
        if not isinstance(entry, dict):
            warnings.append(f"Entrada #{index + 1} ignorada: no es un objeto.")
            continue
        try:
            matches.append(_build(entry, index))
        except (ManualError, ValueError, KeyError) as error:
            warnings.append(f"Entrada #{index + 1} ignorada: {error}")

    return matches, warnings
