"""Pulsante per far parlare Gino."""

from homeassistant.components.button import ButtonEntity

from .entity import GinoEntity


async def async_setup_entry(hass, entry, async_add_entities) -> None:
    """Crea il pulsante."""
    async_add_entities([Commenta(entry.runtime_data, "commenta")])


class Commenta(GinoEntity, ButtonEntity):
    """Chiede un commento all'AI."""

    async def async_press(self) -> None:
        """Premuto."""
        await self.coordinator.async_commenta()
