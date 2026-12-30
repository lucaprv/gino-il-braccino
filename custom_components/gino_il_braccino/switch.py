"""Interruttori di Gino."""

from typing import Any

from homeassistant.components.switch import SwitchEntity

from .const import MOD_SPENTO
from .entity import GinoEntity


async def async_setup_entry(hass, entry, async_add_entities) -> None:
    """Crea gli interruttori."""
    async_add_entities([Acceso(entry.runtime_data, "acceso"), Simula(entry.runtime_data, "simula")])


class Acceso(GinoEntity, SwitchEntity):
    """Accende e spegne Gino. È solo un altro modo di cambiare la modalità."""

    @property
    def is_on(self) -> bool:
        """Stato."""
        return self.coordinator.modalita != MOD_SPENTO

    async def async_turn_on(self, **kwargs: Any) -> None:
        """Torna alla modalità che c'era prima di spegnere."""
        if not self.is_on:
            await self.coordinator.async_modalita(self.coordinator.modalita_prima)

    async def async_turn_off(self, **kwargs: Any) -> None:
        """Spegne."""
        await self.coordinator.async_modalita(MOD_SPENTO)


class Simula(GinoEntity, SwitchEntity):
    """Con la simulazione attiva Gino non comanda mai gli apparecchi."""

    @property
    def is_on(self) -> bool:
        """Stato."""
        return self.coordinator.simula

    async def async_turn_on(self, **kwargs: Any) -> None:
        """Attiva."""
        await self.coordinator.async_simula(True)

    async def async_turn_off(self, **kwargs: Any) -> None:
        """Disattiva."""
        await self.coordinator.async_simula(False)
