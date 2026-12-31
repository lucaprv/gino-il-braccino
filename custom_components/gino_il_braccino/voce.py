"""Gino a voce: testi da pronunciare ed Echo."""

from __future__ import annotations

import logging
import re
import time

from homeassistant.core import Event, EventStateChangedData, HomeAssistant, callback
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.event import async_track_state_change_event
from homeassistant.util import dt as dt_util

from .const import C_ECHO, C_ECHO_ASCOLTO, C_PARLA_CAMBIO, C_SILENZIO_A, C_SILENZIO_DA

_LOGGER = logging.getLogger(__name__)

PAUSA_ECHO = 15  # Alexa a volte ripete la stessa frase
VECCHIO = 60  # al riavvio Home Assistant ripropone l'ultima frase sentita
DOMANDA_BREVE = "Come stanno andando i consumi in casa?"

PAROLE = (
    (r"€/kWh", "euro al chilowattora"),
    (r"€/h", "euro l'ora"),
    (r"€", "euro"),
    (r"\bkWh\b", "chilowattora"),
    (r"\bkW\b", "chilowatt"),
    (r"\bW\b", "watt"),
    (r"\bkm/h\b", "chilometri all'ora"),
    (r"°C", "gradi"),
    (r"%", " per cento"),
    (r"[*_#`]", ""),
)


def a_voce(testo: str) -> str:
    """Scioglie simboli e unità, che le voci leggono male."""
    for cerca, metti in PAROLE:
        testo = re.sub(cerca, metti, testo)
    return re.sub(r"\s+", " ", testo).strip()


def domanda_per_gino(*frasi: str | None) -> str | None:
    """La domanda, se una delle frasi nomina Gino."""
    for frase in frasi:
        if not frase or not re.search(r"\bgino\b", frase, re.I):
            continue
        if re.search(r"\b(chiama|telefona|messaggio)\b", frase, re.I):
            return None  # un altro Gino
        resto = re.split(r"\bgino\b", frase, maxsplit=1, flags=re.I)[1].strip(" ,.:;?!")
        return resto if len(resto.split()) >= 2 else DOMANDA_BREVE
    return None


def parla_di(hass: HomeAssistant, ascolto: str) -> str | None:
    """L'entità che fa parlare lo stesso Echo che ha sentito la domanda."""
    reg = er.async_get(hass)
    voce = reg.async_get(ascolto)
    if voce is None or voce.device_id is None:
        return None
    for e in er.async_entries_for_device(reg, voce.device_id):
        if e.domain == "notify" and e.unique_id.endswith("speak"):
            return e.entity_id
    return None


async def async_parla(hass: HomeAssistant, echo: list[str], testo: str) -> None:
    """Fa dire una frase agli Echo."""
    if not echo:
        return
    try:
        await hass.services.async_call(
            "notify", "send_message", {"entity_id": echo, "message": a_voce(testo)}, blocking=True
        )
    except (HomeAssistantError, ValueError) as err:
        _LOGGER.warning("Gino non riesce a parlare da %s: %s", ", ".join(echo), err)


def ora_di_silenzio(opt: dict) -> bool:
    """Vero nelle ore in cui Gino non parla di sua iniziativa."""
    adesso = dt_util.now().strftime("%H:%M:%S")
    da, a = opt[C_SILENZIO_DA], opt[C_SILENZIO_A]
    return da <= adesso < a if da <= a else adesso >= da or adesso < a


@callback
def async_ascolta(hass: HomeAssistant, gino):
    """Ascolta le frasi dette agli Echo scelti. Restituisce la funzione per smettere."""
    ascoltati = gino.opt.get(C_ECHO_ASCOLTO) or []
    ultima: dict[str, float] = {}

    async def rispondi(entita: str, domanda: str) -> None:
        echo = parla_di(hass, entita)
        await async_parla(
            hass, [echo] if echo else gino.opt.get(C_ECHO) or [], await gino.async_rispondi(domanda)
        )

    @callback
    def sentito(event: Event[EventStateChangedData]) -> None:
        nuovo, vecchio = event.data["new_state"], event.data["old_state"]
        if nuovo is None or (vecchio is not None and vecchio.state == nuovo.state):
            return
        quando = dt_util.parse_datetime(nuovo.state)
        if quando is None or abs((dt_util.utcnow() - quando).total_seconds()) > VECCHIO:
            return
        # La frase detta finisce ora in un campo ora nell'altro
        domanda = domanda_per_gino(
            nuovo.attributes.get("voice_reply"), nuovo.attributes.get("voice_command")
        )
        entita = nuovo.entity_id
        if domanda is None or time.monotonic() - ultima.get(entita, -PAUSA_ECHO) < PAUSA_ECHO:
            return
        ultima[entita] = time.monotonic()
        gino.config_entry.async_create_background_task(
            hass, rispondi(entita, domanda), "gino_risponde"
        )

    if not ascoltati:
        return lambda: None
    return async_track_state_change_event(hass, ascoltati, sentito)


async def async_annuncia(hass: HomeAssistant, gino, motivo: str) -> None:
    """Dice da solo che ha cambiato idea, se è stato autorizzato."""
    if gino.opt[C_PARLA_CAMBIO] and not ora_di_silenzio(gino.opt):
        await async_parla(hass, gino.opt.get(C_ECHO) or [], f"Sono Gino. {motivo}")
