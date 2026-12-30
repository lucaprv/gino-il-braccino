"""Modalità di Gino."""

from homeassistant.components.select import SelectEntity

from .const import MODALITA
from .entity import GinoEntity


async def async_setup_entry(hass, entry, async_add_entities) -> None:
    """Crea il selettore."""
    async_add_entities([Modalita(entry.runtime_data, "modalita")])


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
