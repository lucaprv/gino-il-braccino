"""Sensori di Gino."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime
from typing import Any

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.const import PERCENTAGE, EntityCategory, UnitOfPower
from homeassistant.util import dt as dt_util

from .coordinator import Gino
from .entity import GinoEntity
from .estate import ATTESA, DEUMIDIFICA, RAFFRESCA
from .motore import CLIMATIZZATORI, RIPOSO, TERMOSIFONI

EURO_ORA = "€/h"


def _corto(testo: str) -> str:
    return testo if len(testo) <= 255 else f"{testo[:252]}..."


@dataclass(frozen=True, kw_only=True)
class Descrizione(SensorEntityDescription):
    """Sensore con la sua formula."""

    valore: Callable[[Gino], Any]


def _descr(chiave: str, valore: Callable[[Gino], Any], **kw: Any) -> Descrizione:
    return Descrizione(key=chiave, valore=valore, **kw)


MISURA = SensorStateClass.MEASUREMENT
SENSORI = [
    _descr("motivo", lambda g: _corto(g.data.motivo)),
    _descr("commento", lambda g: _corto(g.commento) or None),
    _descr("risparmio_ora", lambda g: g.data.risparmio, native_unit_of_measurement=EURO_ORA,
           state_class=MISURA, suggested_display_precision=2),
    _descr("costo_clima", lambda g: g.data.costo_clima, native_unit_of_measurement=EURO_ORA,
           state_class=MISURA, suggested_display_precision=2),
    _descr("costo_gas", lambda g: g.data.costo_gas, native_unit_of_measurement=EURO_ORA,
           state_class=MISURA, suggested_display_precision=2),
    _descr("surplus", lambda g: round(g.data.surplus), device_class=SensorDeviceClass.POWER,
           native_unit_of_measurement=UnitOfPower.WATT, state_class=MISURA),
    _descr("autoconsumo", lambda g: round(g.data.autoconsumo),
           native_unit_of_measurement=PERCENTAGE, state_class=MISURA),
    _descr("cop", lambda g: round(g.data.cop, 2) or None, state_class=MISURA,
           entity_category=EntityCategory.DIAGNOSTIC),
    _descr("risparmio_oggi", lambda g: round(g.risparmio_oggi, 4),
           device_class=SensorDeviceClass.MONETARY, native_unit_of_measurement="EUR",
           suggested_display_precision=2),
    _descr("risparmio_totale", lambda g: round(g.risparmio_totale, 4),
           device_class=SensorDeviceClass.MONETARY, native_unit_of_measurement="EUR",
           state_class=SensorStateClass.TOTAL, suggested_display_precision=2),
]


async def async_setup_entry(hass, entry, async_add_entities) -> None:
    """Crea i sensori."""
    g = entry.runtime_data
    async_add_entities([Decisione(g, "decisione"), *(Sensore(g, d) for d in SENSORI)])


class Sensore(GinoEntity, SensorEntity):
    """Sensore semplice."""

    entity_description: Descrizione

    def __init__(self, gino: Gino, d: Descrizione) -> None:
        """Collega la formula."""
        super().__init__(gino, d.key)
        self.entity_description = d

    @property
    def native_value(self) -> Any:
        """Valore."""
        return self.entity_description.valore(self.coordinator)

    @property
    def extra_state_attributes(self) -> dict[str, Any] | None:
        """Il testo intero, perché lo stato è limitato a 255 caratteri."""
        if self.entity_description.key == "commento":
            return {"testo": self.coordinator.commento}
        if self.entity_description.key == "motivo":
            return {"testo": self.coordinator.data.motivo}
        return None


class Decisione(GinoEntity, SensorEntity):
    """Cosa fare adesso: chi scalda d'inverno, se rinfrescare d'estate."""

    _attr_device_class = SensorDeviceClass.ENUM
    _attr_options = [TERMOSIFONI, CLIMATIZZATORI, RIPOSO, RAFFRESCA, DEUMIDIFICA, ATTESA]

    @property
    def native_value(self) -> str:
        """Decisione."""
        return self.coordinator.data.decisione

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        """Tutti i numeri del calcolo."""
        g, e, m = self.coordinator, self.coordinator.data, self.coordinator.misure
        pausa: datetime | None = (
            dt_util.as_local(dt_util.utc_from_timestamp(g.pausa_fino)) if g.in_pausa else None
        )
        return {
            "comanda_gli_apparecchi": g.comanda and not g.in_pausa,
            "pausa_manuale_fino": pausa,
            "fotovoltaico_simulato": g.simula,
            "produzione_fv": round(m.fv),
            "consumo_casa_senza_clima": round(m.consumo_base),
            "potenza_clima_prevista": round(m.potenza_clima),
            "batteria": m.soc,
            "buio": m.buio,
            "ore_al_sole": m.ore_al_sole and round(m.ore_al_sole, 1),
            **g.conto_notte(),
            "clima_dal_sole": round(e.da_fv),
            "clima_dalla_batteria": round(e.da_batteria),
            "clima_dalla_rete": round(e.da_rete),
            "elettrodomestici_in_funzione": g.attivi,
            "stagione": g.stagione_ora,
            "stanze": [
                {
                    "nome": s.nome,
                    "temperatura": s.temperatura,
                    "umidita": s.umidita,
                    "modo": None if s.a_mano else g.voluti.get(s.entita),
                    "a_mano": s.a_mano,
                }
                for s in g.stanze
            ],
            "avvisi": g.avvisi,
        }
