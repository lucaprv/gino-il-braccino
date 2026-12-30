"""Gino il Braccino: sceglie come scaldare e rinfrescare casa spendendo meno."""

from __future__ import annotations

import probatio

from homeassistant.const import Platform
from homeassistant.core import HomeAssistant, ServiceCall, ServiceResponse, SupportsResponse
from homeassistant.exceptions import HomeAssistantError, ServiceValidationError
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers.typing import ConfigType

from .const import C_BARRA, C_TERMOSTATO, DOMAIN, PRIMA_DELLA_0_5, S_ENTITA, SUB_CLIMA
from .coordinator import Gino, GinoEntry, archivio, riaccendi_termosifoni, spegni_estivi
from .pagina import async_mostra_pagina, async_prepara_pagina, togli_pagina
from .voce import async_ascolta

PLATFORMS = [
    Platform.BUTTON,
    Platform.CONVERSATION,
    Platform.NUMBER,
    Platform.SELECT,
    Platform.SENSOR,
    Platform.SWITCH,
]
CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)


async def async_setup(hass: HomeAssistant, config: ConfigType) -> bool:
    """Registra l'azione per fare domande a Gino."""

    async def chiedi(call: ServiceCall) -> ServiceResponse:
        voci = hass.config_entries.async_loaded_entries(DOMAIN)
        if not voci:
            raise ServiceValidationError("Gino il Braccino non è attivo")
        return {"risposta": await voci[0].runtime_data.async_rispondi(call.data["domanda"])}

    await async_prepara_pagina(hass)
    hass.services.async_register(
        DOMAIN,
        "chiedi",
        chiedi,
        schema=probatio.Schema({probatio.Required("domanda"): cv.string}),
        supports_response=SupportsResponse.ONLY,
    )
    return True


async def async_migrate_entry(hass: HomeAssistant, entry: GinoEntry) -> bool:
    """Scrive nelle impostazioni ciò che prima era sottinteso, così nulla cambia."""
    if entry.version == 1 and entry.minor_version < 2:
        hass.config_entries.async_update_entry(
            entry, options={**PRIMA_DELLA_0_5, **entry.options}, minor_version=2
        )
    return entry.version == 1


async def async_setup_entry(hass: HomeAssistant, entry: GinoEntry) -> bool:
    """Avvia Gino."""
    gino = Gino(hass, entry)
    await gino.async_carica()
    await gino.async_config_entry_first_refresh()
    entry.runtime_data = gino
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    await async_mostra_pagina(hass, gino.opt[C_BARRA])
    entry.async_on_unload(async_ascolta(hass, gino))
    entry.async_on_unload(entry.add_update_listener(_ricarica))
    return True


async def _ricarica(hass: HomeAssistant, entry: GinoEntry) -> None:
    await hass.config_entries.async_reload(entry.entry_id)


async def async_unload_entry(hass: HomeAssistant, entry: GinoEntry) -> bool:
    """Ferma Gino. Se viene disattivato, prima riaccende i termosifoni."""
    ok = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    if ok:
        gino = entry.runtime_data
        if entry.disabled_by:
            await gino.async_lascia()
            togli_pagina(hass)
        await gino.async_salva()
    return ok


async def async_remove_entry(hass: HomeAssistant, entry: GinoEntry) -> None:
    """Alla rimozione non lascia la casa al freddo."""
    togli_pagina(hass)
    store = archivio(hass, entry.entry_id)
    dati = await store.async_load() or {}
    attesi = dati.get("attesi", {})
    termostato = entry.options.get(C_TERMOSTATO)
    try:
        await spegni_estivi(hass, attesi)
        if attesi.get(termostato, {}).get("modo") == "off":
            clima = [
                s.data[S_ENTITA]
                for s in entry.subentries.values()
                if s.subentry_type == SUB_CLIMA and s.data[S_ENTITA] in attesi
            ]
            await riaccendi_termosifoni(hass, termostato, dati["obiettivo"], clima)
    except HomeAssistantError:
        pass
    finally:
        await store.async_remove()
