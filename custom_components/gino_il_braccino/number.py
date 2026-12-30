"""Temperatura desiderata e valori simulati."""

from homeassistant.components.number import NumberDeviceClass, NumberEntity, NumberMode
from homeassistant.const import PERCENTAGE, EntityCategory, UnitOfPower, UnitOfTemperature

from .entity import GinoEntity

SIMULATI = {
    "fv": (0, 10000, 50, UnitOfPower.WATT, NumberDeviceClass.POWER),
    "casa": (0, 10000, 50, UnitOfPower.WATT, NumberDeviceClass.POWER),
    "soc": (0, 100, 1, PERCENTAGE, NumberDeviceClass.BATTERY),
    "temperatura": (15, 40, 0.5, UnitOfTemperature.CELSIUS, NumberDeviceClass.TEMPERATURE),
    "umidita": (20, 100, 1, PERCENTAGE, NumberDeviceClass.HUMIDITY),
}


async def async_setup_entry(hass, entry, async_add_entities) -> None:
    """Crea i numeri."""
    g = entry.runtime_data
    async_add_entities([Obiettivo(g, "obiettivo"), *(Simulato(g, k) for k in SIMULATI)])


class Obiettivo(GinoEntity, NumberEntity):
    """Temperatura desiderata in casa."""

    _attr_device_class = NumberDeviceClass.TEMPERATURE
    _attr_native_unit_of_measurement = UnitOfTemperature.CELSIUS
    _attr_native_min_value = 16
    _attr_native_max_value = 25
    _attr_native_step = 0.5

    @property
    def native_value(self) -> float:
        """Valore."""
        return self.coordinator.obiettivo

    async def async_set_native_value(self, value: float) -> None:
        """Cambia valore."""
        await self.coordinator.async_valore("obiettivo", value)


class Simulato(GinoEntity, NumberEntity):
    """Un valore finto per le prove."""

    _attr_entity_category = EntityCategory.CONFIG
    _attr_mode = NumberMode.SLIDER

    def __init__(self, gino, chiave: str) -> None:
        """Imposta limiti e unità."""
        super().__init__(gino, f"sim_{chiave}")
        self._chiave = chiave
        (
            self._attr_native_min_value,
            self._attr_native_max_value,
            self._attr_native_step,
            self._attr_native_unit_of_measurement,
            self._attr_device_class,
        ) = SIMULATI[chiave]

    @property
    def native_value(self) -> float:
        """Valore."""
        return self.coordinator.sim[self._chiave]

    async def async_set_native_value(self, value: float) -> None:
        """Cambia valore."""
        await self.coordinator.async_valore(self._chiave, value)
