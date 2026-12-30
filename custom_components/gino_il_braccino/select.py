"""Modalità di Gino e stagione."""

from homeassistant.components.select import SelectEntity

from .const import MODALITA, STAGIONI
from .entity import GinoEntity


async def async_setup_entry(hass, entry, async_add_entities) -> None:
    """Crea i selettori."""
    g = entry.runtime_data
    async_add_entities([Modalita(g, "modalita"), Stagione(g, "stagione")])


class Modalita(GinoEntity, SelectEntity):
    """Spento, consiglia o automatico."""

    _attr_options = MODALITA

    @property
    def current_option(self) -> str:
        """Modalità attuale."""
        return self.coordinator.modalita

    async def async_select_option(self, option: str) -> None:
        """Cambia modalità."""
        await self.coordinator.async_modalita(option)


class Stagione(GinoEntity, SelectEntity):
    """Inverno scalda, estate raffresca. In automatico decide la temperatura esterna."""

    _attr_options = STAGIONI

    @property
    def current_option(self) -> str:
        """Scelta attuale."""
        return self.coordinator.stagione

    async def async_select_option(self, option: str) -> None:
        """Cambia stagione."""
        await self.coordinator.async_stagione(option)
