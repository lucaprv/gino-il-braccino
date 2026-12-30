"""Base comune delle entità."""

from homeassistant.helpers.device_registry import DeviceEntryType, DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN, INDIRIZZO, NOME
from .coordinator import Gino


class GinoEntity(CoordinatorEntity[Gino]):
    """Entità di Gino."""

    _attr_has_entity_name = True

    def __init__(self, gino: Gino, chiave: str) -> None:
        """Imposta nome e dispositivo."""
        super().__init__(gino)
        eid = gino.config_entry.entry_id
        self._attr_translation_key = chiave
        self._attr_unique_id = f"{eid}_{chiave}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, eid)},
            name=NOME,
            manufacturer=NOME,
            model="Agente per il risparmio energetico",
            configuration_url=f"homeassistant://{INDIRIZZO}",
            entry_type=DeviceEntryType.SERVICE,
        )
