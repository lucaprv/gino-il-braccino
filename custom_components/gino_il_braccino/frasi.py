"""Attrezzi comuni per le risposte di Gino."""

from __future__ import annotations

import random
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .coordinator import Gino


def scegli(gino: Gino, tema: str, frasi: tuple[str, ...] | list[str]) -> str:
    """Una frase a caso, ma mai la stessa due volte di fila sullo stesso tema."""
    nuove = [i for i in range(len(frasi)) if i != gino.dette.get(tema)] or [0]
    gino.dette[tema] = random.choice(nuove)
    return frasi[gino.dette[tema]]


def a_giro(gino: Gino, tema: str, voci: dict[str, str], quante: int) -> list[str]:
    """Le voci dette meno di recente: così si alternano tutte."""
    storia = gino.dette.setdefault(tema, [])
    scelte = sorted(voci, key=lambda k: storia.index(k) if k in storia else -1)[:quante]
    storia[:] = [k for k in storia if k not in scelte] + scelte
    return [voci[k] for k in scelte]
