"""La pagina di Gino nel menu laterale e i dati che le servono."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import probatio

from homeassistant.components import frontend, websocket_api
from homeassistant.components.http import StaticPathConfig
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.translation import async_get_translations
from homeassistant.loader import async_get_integration

from .config_flow import PASSI, _schema, controlla, unisci
from .const import (
    C_AI,
    C_CASA,
    C_FV,
    C_ORE_CALDAIA,
    C_PREZZO_ENERGIA,
    C_PREZZO_GAS,
    C_STAT_LUCE,
    C_TERMOSTATO,
    DEFAULTS,
    DOMAIN,
    INDIRIZZO,
    S_ENTITA,
    S_NOME,
    S_POTENZA,
    SUB_CLIMA,
    SUB_ELETTRO,
)
from .coordinator import ATTIVI, WATT_ACCESO

FILE = "/gino_il_braccino_www"


async def async_prepara_pagina(hass: HomeAssistant) -> None:
    """Pubblica i file e registra i comandi: una volta sola."""
    # La versione nel percorso vale per tutti i file: il browser non usa quelli vecchi
    versione = (await async_get_integration(hass, DOMAIN)).version
    await hass.http.async_register_static_paths(
        [StaticPathConfig(f"{FILE}/{versione}", str(Path(__file__).parent / "www"), False)]
    )
    websocket_api.async_register_command(hass, ws_stato)
    websocket_api.async_register_command(hass, ws_impostazioni)
    websocket_api.async_register_command(hass, ws_salva)


async def async_mostra_pagina(hass: HomeAssistant, nella_barra: bool) -> None:
    """Registra la pagina. Fuori dalla barra laterale resta apribile dal suo indirizzo."""
    esistente = hass.data.get(frontend.DATA_PANELS, {}).get(INDIRIZZO)
    if esistente and esistente.show_in_sidebar == nella_barra:
        return
    versione = (await async_get_integration(hass, DOMAIN)).version
    # Come panel_custom, che però non permette di nascondere la voce
    frontend.async_register_built_in_panel(
        hass,
        component_name="custom",
        sidebar_title="Gino",
        sidebar_icon="mdi:hand-coin",
        frontend_url_path=INDIRIZZO,
        config={
            "_panel_custom": {
                "name": "gino-pagina",
                "embed_iframe": False,
                "trust_external": False,
                "handle_safe_area": False,
                "module_url": f"{FILE}/{versione}/gino-pagina.js",
            }
        },
        update=True,
        show_in_sidebar=nella_barra,
    )


@callback
def togli_pagina(hass: HomeAssistant) -> None:
    """Elimina la pagina."""
    frontend.async_remove_panel(hass, INDIRIZZO, warn_if_unknown=False)


def _entry(hass: HomeAssistant, connection, msg):
    voci = hass.config_entries.async_loaded_entries(DOMAIN)
    if not voci:
        connection.send_error(msg["id"], "non_attivo", "Gino si sta avviando")
        return None
    return voci[0]


@websocket_api.websocket_command({probatio.Required("type"): f"{DOMAIN}/stato"})
@callback
def ws_stato(hass: HomeAssistant, connection, msg: dict[str, Any]) -> None:
    """Nomi delle entità che la pagina deve leggere."""
    if (entry := _entry(hass, connection, msg)) is None:
        return
    prefisso = f"{entry.entry_id}_"
    o = entry.options
    connection.send_result(
        msg["id"],
        {
            "entita": {
                e.unique_id.removeprefix(prefisso): e.entity_id
                for e in er.async_entries_for_config_entry(er.async_get(hass), entry.entry_id)
            },
            "prezzo_energia": o.get(C_PREZZO_ENERGIA),
            "prezzo_gas": o.get(C_PREZZO_GAS),
            "termostato": o.get(C_TERMOSTATO),
            "clima": [
                s.data[S_ENTITA] for s in entry.subentries.values() if s.subentry_type == SUB_CLIMA
            ],
            "potenze": {
                s.data[S_ENTITA]: s.data[S_POTENZA]
                for s in entry.subentries.values()
                if s.subentry_type == SUB_CLIMA and s.data.get(S_POTENZA)
            },
            "elettrodomestici": [
                {"nome": s.data[S_NOME], "entita": s.data[S_ENTITA]}
                for s in entry.subentries.values()
                if s.subentry_type == SUB_ELETTRO
            ],
            "stati_attivi": sorted(ATTIVI),
            "watt_acceso": WATT_ACCESO,
            "fv": o.get(C_FV),
            "casa": o.get(C_CASA),
            "statistica_elettricita": o.get(C_STAT_LUCE),
            "ore_caldaia": o.get(C_ORE_CALDAIA),
            "ai": bool(o.get(C_AI)),
        },
    )


@websocket_api.websocket_command(
    {
        probatio.Required("type"): f"{DOMAIN}/impostazioni",
        probatio.Optional("lingua", default="it"): str,
    }
)
@websocket_api.require_admin
@websocket_api.async_response
async def ws_impostazioni(hass: HomeAssistant, connection, msg: dict[str, Any]) -> None:
    """Le schede di Configura, con testi e valori attuali."""
    if (entry := _entry(hass, connection, msg)) is None:
        return
    testi: dict[str, str] = {}
    for categoria in ("options", "selector"):
        testi |= await async_get_translations(hass, msg["lingua"], categoria, [DOMAIN])
    base = f"component.{DOMAIN}"
    valori = {**DEFAULTS, **entry.options}
    schede = []
    for passo, campi in PASSI.items():
        radice = f"{base}.options.step.{passo}"
        lista = []
        for chiave, (obbligatorio, selettore) in campi.items():
            campo = {
                "chiave": chiave,
                "nome": testi.get(f"{radice}.data.{chiave}", chiave),
                "aiuto": testi.get(f"{radice}.data_description.{chiave}"),
                "obbligatorio": obbligatorio,
                "tipo": selettore.selector_type,
                "config": dict(selettore.config or {}),
                "valore": valori.get(chiave),
            }
            if chiave_testo := campo["config"].get("translation_key"):
                campo["scelte"] = {
                    x: testi.get(f"{base}.selector.{chiave_testo}.options.{x}", x)
                    for x in campo["config"]["options"]
                }
            lista.append(campo)
        schede.append(
            {
                "passo": passo,
                "titolo": testi.get(f"{radice}.title", passo),
                "descrizione": testi.get(f"{radice}.description"),
                "campi": lista,
            }
        )
    connection.send_result(
        msg["id"],
        {
            "schede": schede,
            "apparecchi": [
                {"titolo": s.title, "tipo": s.subentry_type} for s in entry.subentries.values()
            ],
        },
    )


@websocket_api.websocket_command(
    {
        probatio.Required("type"): f"{DOMAIN}/salva",
        probatio.Required("passo"): probatio.In(list(PASSI)),
        probatio.Required("dati"): dict,
        probatio.Optional("lingua", default="it"): str,
    }
)
@websocket_api.require_admin
@websocket_api.async_response
async def ws_salva(hass: HomeAssistant, connection, msg: dict[str, Any]) -> None:
    """Salva una scheda con gli stessi controlli di Configura."""
    if (entry := _entry(hass, connection, msg)) is None:
        return
    passo = msg["passo"]
    try:
        dati = _schema(PASSI[passo], {})(msg["dati"])
    except probatio.Invalid as err:
        connection.send_error(msg["id"], "non_valido", f"Valore non valido: {err}")
        return
    if errori := controlla(entry, passo, dati):
        testi = await async_get_translations(hass, msg["lingua"], "options", [DOMAIN])
        codice = next(iter(errori.values()))
        connection.send_error(
            msg["id"],
            "non_valido",
            testi.get(f"component.{DOMAIN}.options.error.{codice}", codice),
        )
        return
    # L'ascoltatore dell'integrazione ricarica Gino da solo
    hass.config_entries.async_update_entry(entry, options=unisci(entry, passo, dati))
    connection.send_result(msg["id"])
