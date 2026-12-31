"""Impostazioni di Gino dall'interfaccia."""

from __future__ import annotations

from typing import Any

import probatio

from homeassistant.config_entries import (
    ConfigEntry,
    ConfigFlow,
    ConfigFlowResult,
    ConfigSubentryFlow,
    OptionsFlow,
    SubentryFlowResult,
)
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers import entity_registry as er, selector as sel

from .const import *  # noqa: F403

PREZZO = ["input_number", "number", "sensor"]
W = "W"


def _entita(dominio: str | list[str], multi: bool = False, classe: str | None = None):
    cfg: dict[str, Any] = {"domain": dominio, "multiple": multi}
    if classe:
        cfg["device_class"] = classe
    return sel.EntitySelector(sel.EntitySelectorConfig(**cfg))


def _num(minimo: float, massimo: float, passo: float, unita: str | None = None):
    cfg: dict[str, Any] = {
        "min": minimo, "max": massimo, "step": passo, "mode": sel.NumberSelectorMode.BOX,
    }
    if unita:
        cfg["unit_of_measurement"] = unita
    return sel.NumberSelector(sel.NumberSelectorConfig(**cfg))


# passo -> {chiave: (obbligatoria, selettore)}
PASSI: dict[str, dict[str, tuple[bool, Any]]] = {
    "fotovoltaico": {
        C_FV: (False, _entita("sensor", classe="power")),
        C_CASA: (False, _entita("sensor", classe="power")),
        C_RETE: (False, _entita("sensor", classe="power")),
        C_RETE_INV: (True, sel.BooleanSelector()),
        C_SOC: (False, _entita("sensor")),
        C_BATT: (False, _entita("sensor", classe="power")),
        C_BATT_INV: (True, sel.BooleanSelector()),
        C_SOC_MIN: (True, _num(0, 90, 1, "%")),
        C_SOC_PIENA: (True, _num(10, 100, 1, "%")),
        C_RISERVA: (False, _num(0, 100, 1, "%")),
        C_CAPACITA: (False, _num(0.5, 200, 0.1, "kWh")),
        C_SCARICA_MAX: (True, _num(0, 20000, 100, W)),
        C_CARICA_MAX: (True, _num(0, 20000, 100, W)),
    },
    "prezzi": {
        C_PREZZO_ENERGIA: (True, _entita(PREZZO)),
        C_PREZZO_GAS: (True, _entita(PREZZO)),
        C_CALDAIA_KW: (True, _num(1, 100, 0.1, "kW")),
        C_PREZZO_IMMISSIONE: (True, _num(0, 1, 0.001, "€/kWh")),
        C_COP_7: (True, _num(1, 7, 0.1)),
        C_COP_0: (True, _num(1, 7, 0.1)),
    },
    "comfort": {
        C_TERMOSTATO: (True, _entita("climate")),
        C_ESTERNA: (False, _entita(["weather", "sensor"])),
        C_PROTETTE: (False, _entita(["sensor", "climate"], multi=True)),
        C_TOLLERANZA: (True, _num(0.5, 5, 0.1, "°C")),
        C_ATTESA_COMFORT: (True, _num(10, 240, 5, "min")),
        C_FUORI_STAGIONE: (True, _num(10, 30, 0.5, "°C")),
    },
    "regole": {
        C_STRATEGIA: (
            True,
            sel.SelectSelector(
                sel.SelectSelectorConfig(
                    options=["autoconsumo", "risparmio"], translation_key="strategia"
                )
            ),
        ),
        C_TOLL_RETE: (True, _num(0, 3000, 50, W)),
        C_SOGLIA: (True, _num(0, 2, 0.01, "€/h")),
        C_TEMPO_MIN: (True, _num(5, 240, 5, "min")),
        C_LIMITE: (True, _num(500, 20000, 100, W)),
        C_BASE: (True, _num(0, 5000, 50, W)),
        C_FINESTRA: (True, _num(0, 60, 1, "min")),
        C_PAUSA: (True, _num(0, 1440, 10, "min")),
    },
    "estate": {
        C_TEMP_MAX: (True, _num(20, 35, 0.5, "°C")),
        C_TEMP_ESTATE: (True, _num(18, 30, 0.5, "°C")),
        C_UMIDITA_MAX: (True, _num(40, 100, 1, "%")),
        C_SOLE_MIN: (True, _num(0, 20000, 100, W)),
        C_ESTATE_DA: (True, _num(12, 30, 0.5, "°C")),
        C_NOTTE_ESTATE: (True, sel.BooleanSelector()),
    },
    "consumi": {
        C_STAT_LUCE: (False, sel.StatisticSelector()),
        C_ORE_CALDAIA: (False, _entita("sensor")),
    },
    "voce": {
        C_AI: (False, _entita(["ai_task", "conversation"])),
        C_AI_AUTO: (True, sel.BooleanSelector()),
        C_METEO: (False, _entita("weather")),
    },
    "alexa": {
        C_ECHO_ASCOLTO: (False, _entita("event", multi=True)),
        C_ECHO: (False, _entita("notify", multi=True)),
        C_PARLA_CAMBIO: (True, sel.BooleanSelector()),
        C_SILENZIO_DA: (True, sel.TimeSelector()),
        C_SILENZIO_A: (True, sel.TimeSelector()),
    },
    "pagina": {
        C_BARRA: (True, sel.BooleanSelector()),
    },
}


def _schema(campi: dict[str, tuple[bool, Any]], valori: dict[str, Any]) -> probatio.Schema:
    """Usa valori suggeriti, così un campo facoltativo si può anche svuotare."""
    return probatio.Schema(
        {
            (probatio.Required if obbl else probatio.Optional)(
                k, description={"suggested_value": valori.get(k)}
            ): s
            for k, (obbl, s) in campi.items()
        }
    )


def controlla(entry: ConfigEntry, passo: str, dati: dict[str, Any]) -> dict[str, str]:
    """Errori di una scheda. Usato dalle finestre di Home Assistant e dalla pagina di Gino."""
    if passo == "fotovoltaico" and dati[C_SOC_MIN] >= dati[C_SOC_PIENA]:
        return {C_SOC_MIN: "soglie_batteria"}
    if passo == "estate" and dati[C_TEMP_ESTATE] >= dati[C_TEMP_MAX]:
        return {C_TEMP_ESTATE: "soglie_estate"}
    if passo == "voce" and dati[C_AI_AUTO] and not dati.get(C_AI):
        return {C_AI: "serve_ai"}
    if passo == "alexa" and dati[C_PARLA_CAMBIO] and not dati.get(C_ECHO):
        return {C_ECHO: "serve_echo"}
    if passo == "comfort" and any(
        s.subentry_type == SUB_CLIMA and s.data[S_ENTITA] == dati[C_TERMOSTATO]
        for s in entry.subentries.values()
    ):
        return {C_TERMOSTATO: "termostato_tra_i_clima"}
    return {}


def unisci(entry: ConfigEntry, passo: str, dati: dict[str, Any]) -> dict[str, Any]:
    """Opzioni complete dopo aver salvato una scheda."""
    vecchie = {**DEFAULTS, **entry.options}
    return {**{k: v for k, v in vecchie.items() if k not in PASSI[passo]}, **dati}


def _nome(hass: HomeAssistant, entita: str) -> str:
    return s.name if (s := hass.states.get(entita)) else entita


def _sensore_potenza(hass: HomeAssistant, entita: str) -> str | None:
    """Cerca il sensore di potenza dello stesso apparecchio."""
    reg = er.async_get(hass)
    if not (voce := reg.async_get(entita)) or not voce.device_id:
        return None
    trovati = [
        e.entity_id
        for e in er.async_entries_for_device(reg, voce.device_id)
        if e.domain == "sensor"
        and (s := hass.states.get(e.entity_id))
        and s.attributes.get("unit_of_measurement") in ("W", "kW")
    ]
    trovati.sort(key=lambda x: ("realtime" not in x, "compressor" in x, x))
    return trovati[0] if trovati else None


class GinoConfigFlow(ConfigFlow, domain=DOMAIN):
    """Primo avvio: solo l'indispensabile."""

    VERSION = 1
    MINOR_VERSION = 2

    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """Chiede apparecchi e prezzi."""
        errors: dict[str, str] = {}
        if user_input is not None:
            scelti = user_input.pop(C_CLIMATIZZATORI)
            if not scelti:
                errors[C_CLIMATIZZATORI] = "serve_un_clima"
            elif user_input[C_TERMOSTATO] in scelti:
                errors[C_CLIMATIZZATORI] = "termostato_tra_i_clima"
            else:
                return self.async_create_entry(
                    title=NOME,
                    data={},
                    options={**DEFAULTS, **user_input},
                    subentries=[
                        {
                            "subentry_type": SUB_CLIMA,
                            "title": _nome(self.hass, e),
                            "unique_id": e,
                            "data": {
                                S_ENTITA: e,
                                S_WATT: WATT_CLIMA,
                                **({S_POTENZA: p} if (p := _sensore_potenza(self.hass, e)) else {}),
                            },
                        }
                        for e in scelti
                    ],
                )
            user_input[C_CLIMATIZZATORI] = scelti

        campi = {
            C_TERMOSTATO: (True, _entita("climate")),
            C_CLIMATIZZATORI: (True, _entita("climate", multi=True)),
            C_PREZZO_ENERGIA: (True, _entita(PREZZO)),
            C_PREZZO_GAS: (True, _entita(PREZZO)),
            C_CALDAIA_KW: PASSI["prezzi"][C_CALDAIA_KW],
            C_ESTERNA: PASSI["comfort"][C_ESTERNA],
        }
        # Propone gli aiutanti con l'unità di misura giusta, se ci sono
        valori = {
            chiave: s.entity_id
            for chiave, unita in ((C_PREZZO_ENERGIA, "€/kWh"), (C_PREZZO_GAS, "€/h"))
            for s in self.hass.states.async_all("input_number")
            if s.attributes.get("unit_of_measurement") == unita
        }
        if meteo := self.hass.states.async_entity_ids("weather"):
            valori[C_ESTERNA] = meteo[0]
        return self.async_show_form(
            step_id="user", data_schema=_schema(campi, user_input or valori), errors=errors
        )

    @staticmethod
    @callback
    def async_get_options_flow(config_entry) -> OptionsFlow:
        """Pulsante Configura."""
        return GinoOptionsFlow()

    @classmethod
    @callback
    def async_get_supported_subentry_types(cls, config_entry) -> dict[str, type[ConfigSubentryFlow]]:
        """Clima ed elettrodomestici si aggiungono uno alla volta."""
        return {SUB_CLIMA: ClimaFlow, SUB_ELETTRO: ElettroFlow}


class GinoOptionsFlow(OptionsFlow):
    """Le schede delle impostazioni."""

    async def async_step_init(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """Menu."""
        return self.async_show_menu(step_id="init", menu_options=list(PASSI))

    async def _scheda(self, passo: str, dati: dict[str, Any] | None) -> ConfigFlowResult:
        campi, errors = PASSI[passo], {}
        vecchie = {**DEFAULTS, **self.config_entry.options}
        if dati is not None:
            errors = controlla(self.config_entry, passo, dati)
            if not errors:
                return self.async_create_entry(data=unisci(self.config_entry, passo, dati))
        return self.async_show_form(
            step_id=passo, data_schema=_schema(campi, dati or vecchie), errors=errors
        )

    async def async_step_fotovoltaico(self, user_input=None) -> ConfigFlowResult:
        """Fotovoltaico e batteria."""
        return await self._scheda("fotovoltaico", user_input)

    async def async_step_prezzi(self, user_input=None) -> ConfigFlowResult:
        """Prezzi e rese."""
        return await self._scheda("prezzi", user_input)

    async def async_step_comfort(self, user_input=None) -> ConfigFlowResult:
        """Termostato e temperature."""
        return await self._scheda("comfort", user_input)

    async def async_step_regole(self, user_input=None) -> ConfigFlowResult:
        """Regole di decisione."""
        return await self._scheda("regole", user_input)

    async def async_step_estate(self, user_input=None) -> ConfigFlowResult:
        """Raffrescare e deumidificare."""
        return await self._scheda("estate", user_input)

    async def async_step_consumi(self, user_input=None) -> ConfigFlowResult:
        """Dati per i grafici."""
        return await self._scheda("consumi", user_input)

    async def async_step_voce(self, user_input=None) -> ConfigFlowResult:
        """Intelligenza artificiale."""
        return await self._scheda("voce", user_input)

    async def async_step_alexa(self, user_input=None) -> ConfigFlowResult:
        """Gli Echo."""
        return await self._scheda("alexa", user_input)

    async def async_step_pagina(self, user_input=None) -> ConfigFlowResult:
        """La barra laterale."""
        return await self._scheda("pagina", user_input)


class _ApparecchioFlow(ConfigSubentryFlow):
    """Aggiunge o modifica un apparecchio."""

    campi: dict[str, tuple[bool, Any]]
    predefiniti: dict[str, Any]

    def _titolo(self, dati: dict[str, Any]) -> str:
        return dati.get(S_NOME) or _nome(self.hass, dati[S_ENTITA])

    def _errori(self, dati: dict[str, Any], corrente: str | None) -> dict[str, str]:
        entry = self._get_entry()
        if any(
            s.subentry_id != corrente and s.unique_id == dati[S_ENTITA]
            for s in entry.subentries.values()
        ):
            return {S_ENTITA: "gia_presente"}
        if dati[S_ENTITA] == entry.options.get(C_TERMOSTATO):
            return {S_ENTITA: "termostato_tra_i_clima"}
        return {}

    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> SubentryFlowResult:
        """Nuovo apparecchio."""
        errors = {}
        if user_input is not None and not (errors := self._errori(user_input, None)):
            return self.async_create_entry(
                title=self._titolo(user_input), data=user_input, unique_id=user_input[S_ENTITA]
            )
        return self.async_show_form(
            step_id="user",
            data_schema=_schema(self.campi, user_input or self.predefiniti),
            errors=errors,
        )

    async def async_step_reconfigure(
        self, user_input: dict[str, Any] | None = None
    ) -> SubentryFlowResult:
        """Modifica."""
        sub, errors = self._get_reconfigure_subentry(), {}
        if user_input is not None and not (errors := self._errori(user_input, sub.subentry_id)):
            return self.async_update_and_abort(
                self._get_entry(),
                sub,
                title=self._titolo(user_input),
                data=user_input,
                unique_id=user_input[S_ENTITA],
            )
        return self.async_show_form(
            step_id="reconfigure",
            data_schema=_schema(self.campi, user_input or {**self.predefiniti, **sub.data}),
            errors=errors,
        )


class ClimaFlow(_ApparecchioFlow):
    """Climatizzatore."""

    campi = {
        S_ENTITA: (True, _entita("climate")),
        S_POTENZA: (False, _entita("sensor", classe="power")),
        S_WATT: (True, _num(100, 10000, 50, W)),
        S_TEMP: (False, _entita("sensor", classe="temperature")),
        S_UMIDITA: (False, _entita("sensor", classe="humidity")),
        S_PREVALE: (False, sel.BooleanSelector()),
    }
    predefiniti = {S_WATT: WATT_CLIMA, S_PREVALE: False}


class ElettroFlow(_ApparecchioFlow):
    """Elettrodomestico."""

    campi = {
        S_NOME: (True, sel.TextSelector()),
        S_ENTITA: (True, _entita(["sensor", "binary_sensor", "switch"])),
        S_WATT: (True, _num(10, 10000, 10, W)),
    }
    predefiniti = {S_WATT: WATT_ELETTRO}
