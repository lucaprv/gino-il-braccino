"""Legge i sensori, fa decidere il motore e, se autorizzato, comanda la casa."""

from __future__ import annotations

import asyncio
from collections import deque
from dataclasses import fields
from datetime import date, timedelta
import json
import logging
import math
import re
import time
from typing import Any

from homeassistant.components.energy.data import async_get_manager
from homeassistant.components.recorder import get_instance
from homeassistant.components.recorder.statistics import statistics_during_period
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import STATE_UNAVAILABLE, STATE_UNKNOWN
from homeassistant.core import HomeAssistant, State
from homeassistant.exceptions import HomeAssistantError, ServiceValidationError
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.storage import Store
from homeassistant.helpers.sun import get_astral_event_next
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator
from homeassistant.util import dt as dt_util

from .const import *  # noqa: F403
from .domande import async_risposta, non_capito
from .estate import (
    ATTESA,
    DEUMIDIFICA,
    ESTATE,
    FREDDO,
    INVERNO,
    MODI_ESTIVI,
    RAFFRESCA,
    SPENTO,
    ParametriEstate,
    Stanza,
    decidi_estate,
    media_esterna,
    stagione,
)
from .motore import (
    CLIMATIZZATORI,
    RIPOSO,
    TERMOSIFONI,
    Esito,
    Memoria,
    Misure,
    Parametri,
    decidi,
    notte,
    num,
)
from .voce import async_annuncia

_LOGGER = logging.getLogger(__name__)

NON_VALIDI = (STATE_UNAVAILABLE, STATE_UNKNOWN, None, "")
ATTIVI = {"on", "running", "run", "ending", "in_use", "active", "heating", "drying", "washing"}
WATT_ACCESO = 20  # un elettrodomestico misurato consuma almeno questo quando lavora
INTERVALLO = 60
RITARDO_SOLE = timedelta(minutes=90)  # dopo l'alba i pannelli ci mettono un po'
AVVIO = 120  # secondi di attesa dopo l'avvio prima di comandare
ASSESTAMENTO = 120  # tempo che un apparecchio ha per eseguire un comando
TENTATIVI = 3
RIPROVA_LENTA = 1800
GRAZIA_CLIMA = 300  # certi clima ogni tanto spariscono per qualche secondo
INTERVALLO_AI = 3600

type GinoEntry = ConfigEntry[Gino]


def archivio(hass: HomeAssistant, entry_id: str) -> Store:
    """Archivio su disco dello stato di Gino."""
    return Store(hass, 1, f"{DOMAIN}.{entry_id}")


async def riaccendi_termosifoni(
    hass: HomeAssistant, termostato: str, obiettivo: float, clima: list[str]
) -> None:
    """Rimette la casa sui termosifoni quando Gino lascia il comando."""
    await _imposta_clima(hass, termostato, "heat", obiettivo)
    for entita in clima:
        if (s := hass.states.get(entita)) and s.state == "heat":
            await _imposta_clima(hass, entita, "off", None)


async def spegni_estivi(hass: HomeAssistant, attesi: dict[str, dict[str, Any]]) -> None:
    """Spegne i clima che Gino aveva messo a raffrescare o deumidificare, e solo quelli."""
    for entita, a in attesi.items():
        s = hass.states.get(entita)
        if a["modo"] in MODI_ESTIVI and s and s.state == a["modo"]:
            try:
                await _imposta_clima(hass, entita, SPENTO, None)
            except (HomeAssistantError, ValueError) as err:
                _LOGGER.warning("%s non si spegne: %s", entita, err)


async def _imposta_clima(
    hass: HomeAssistant, entita: str, modo: str, temperatura: float | None
) -> None:
    await hass.services.async_call(
        "climate", "set_hvac_mode", {"entity_id": entita, "hvac_mode": modo}, blocking=True
    )
    if temperatura is None or modo == "off":
        return
    attr = s.attributes if (s := hass.states.get(entita)) else {}
    passo = attr.get("target_temp_step") or 0.5
    valore = round(temperatura / passo) * passo
    valore = min(max(valore, attr.get("min_temp", 5)), attr.get("max_temp", 35))
    await hass.services.async_call(
        "climate",
        "set_temperature",
        {"entity_id": entita, "temperature": round(valore, 2)},
        blocking=True,
    )


class Gino(DataUpdateCoordinator[Esito]):
    """Il coordinatore."""

    config_entry: GinoEntry

    def __init__(self, hass: HomeAssistant, entry: GinoEntry) -> None:
        """Prepara Gino."""
        super().__init__(
            hass,
            _LOGGER,
            config_entry=entry,
            name=NOME,
            update_interval=timedelta(seconds=INTERVALLO),
        )
        self.opt = {**DEFAULTS, **entry.options}
        self.clima = [
            dict(s.data) for s in entry.subentries.values() if s.subentry_type == SUB_CLIMA
        ]
        self.elettro = [
            dict(s.data) for s in entry.subentries.values() if s.subentry_type == SUB_ELETTRO
        ]
        o = self.opt
        self.par = Parametri(
            caldaia_kw=o[C_CALDAIA_KW],
            prezzo_immissione=o[C_PREZZO_IMMISSIONE],
            cop_7=o[C_COP_7],
            cop_0=o[C_COP_0],
            soc_min=o[C_SOC_MIN],
            soc_piena=o[C_SOC_PIENA],
            scarica_max=o[C_SCARICA_MAX],
            carica_max=o[C_CARICA_MAX],
            tolleranza_comfort=o[C_TOLLERANZA],
            attesa_comfort_s=o[C_ATTESA_COMFORT] * 60,
            fuori_stagione=o[C_FUORI_STAGIONE],
            solo_autoconsumo=o[C_STRATEGIA] == "autoconsumo",
            risparmio_minimo=o[C_SOGLIA],
            tempo_minimo_s=o[C_TEMPO_MIN] * 60,
            tolleranza_rete=o[C_TOLL_RETE],
            limite_potenza=o[C_LIMITE],
            riserva_clima=o[C_RISERVA],
            capacita=o.get(C_CAPACITA),
        )
        self.par_estate = ParametriEstate(
            temp_max=o[C_TEMP_MAX],
            temp_voluta=o[C_TEMP_ESTATE],
            umidita_max=o[C_UMIDITA_MAX],
            sole_minimo=o[C_SOLE_MIN],
            notte=o[C_NOTTE_ESTATE],
        )
        self._store = archivio(hass, entry.entry_id)
        self._lock = asyncio.Lock()
        self._campioni: deque[tuple[float, float, float]] = deque()
        self._avvio = time.time()
        self._casa_media: float | None = None  # circa un'ora, per il conto della notte
        self._casa_quando = 0.0
        self._ultimo = 0.0
        self._ultima_ai = 0.0
        self.memoria = Memoria()
        self.modalita = MOD_CONSIGLIA
        self.modalita_prima = MOD_CONSIGLIA
        self.obiettivo = 20.0
        self.simula = False
        self.sim = {"fv": 3000.0, "casa": 400.0, "soc": 95.0, "temperatura": 28.0, "umidita": 70.0}
        # entità -> {"modo", "raggiunto", "tentativi", "quando"}
        self.attesi: dict[str, dict[str, Any]] = {}
        self.applicato: list[Any] | None = None
        self.pausa_fino = 0.0
        self.stagione = AUTOMATICA  # scelta dall'utente
        self.stagione_ora = INVERNO  # quella in vigore
        self.media_esterna: float | None = None
        self.media_quando = 0.0
        self.pause: dict[str, float] = {}  # in estate ogni clima ha la sua pausa
        self.stanze: list[Stanza] = []
        self.voluti: dict[str, str] = {}
        self.risparmio_totale = 0.0
        self.risparmio_oggi = 0.0
        self.giorno = ""
        self.commento = ""
        self.dette: dict[str, Any] = {}  # frasi già usate, per non ripetersi
        self.ultima_ai = ""
        self.avvisi: list[str] = []
        self.misure: Misure | None = None
        self.attivi: list[str] = []

    # ---------- memoria su disco ----------

    async def async_carica(self) -> None:
        """Riprende da dove era rimasto."""
        d = await self._store.async_load()
        if d is None:
            t = self._attributo(self.opt.get(C_TERMOSTATO), "temperature")
            if t is not None:
                self.obiettivo = t
            self.simula = not self.opt.get(C_FV)
            return
        # Solo i campi conosciuti: l'archivio può venire da un'altra versione
        noti = {f.name for f in fields(Memoria)}
        self.memoria = Memoria(**{k: v for k, v in d["memoria"].items() if k in noti})
        self.memoria.stanze = d.get("memoria_stanze", self.memoria.stanze)
        for k in (
            "modalita", "modalita_prima", "obiettivo", "simula", "sim", "attesi", "applicato", "pausa_fino",
            "risparmio_totale", "risparmio_oggi", "giorno", "commento",
            "stagione", "stagione_ora", "media_esterna", "media_quando", "pause",
        ):
            if k in d:
                setattr(self, k, {**self.sim, **d[k]} if k == "sim" else d[k])

    def stato_da_salvare(self) -> dict[str, Any]:
        """Dati persistenti."""
        return {
            # Le stanze a parte: la 0.5.0 rifiuta campi in più e non partirebbe
            "memoria": {k: v for k, v in vars(self.memoria).items() if k != "stanze"},
            "memoria_stanze": self.memoria.stanze,
            "modalita": self.modalita,
            "modalita_prima": self.modalita_prima,
            "obiettivo": self.obiettivo,
            "simula": self.simula,
            "sim": self.sim,
            "attesi": self.attesi,
            "applicato": self.applicato,
            "pausa_fino": self.pausa_fino,
            "risparmio_totale": self.risparmio_totale,
            "risparmio_oggi": self.risparmio_oggi,
            "giorno": self.giorno,
            "commento": self.commento,
            "stagione": self.stagione,
            "stagione_ora": self.stagione_ora,
            "media_esterna": self.media_esterna,
            "media_quando": self.media_quando,
            "pause": self.pause,
        }

    async def async_salva(self) -> None:
        """Scrive subito su disco."""
        await self._store.async_save(self.stato_da_salvare())

    # ---------- lettura dei sensori ----------

    def _stato(self, entita: str | None) -> State | None:
        s = self.hass.states.get(entita) if entita else None
        return None if s is None or s.state in NON_VALIDI else s

    def _attributo(self, entita: str | None, nome: str) -> float | None:
        s = self._stato(entita)
        try:
            return float(s.attributes[nome]) if s else None
        except (KeyError, TypeError, ValueError):
            return None

    def _numero(self, entita: str | None, watt: bool = False) -> float | None:
        if (s := self._stato(entita)) is None:
            return None
        try:
            v = float(s.state)
        except ValueError:
            return None
        if v != v or v in (float("inf"), float("-inf")):
            return None
        if watt:
            v *= {"kW": 1000, "MW": 1_000_000}.get(s.attributes.get("unit_of_measurement"), 1)
        return v

    def _atteso(self, chiave: str, watt: bool = False) -> float | None:
        """Legge un sensore configurato e segnala se non risponde."""
        entita = self.opt.get(chiave)
        v = self._numero(entita, watt)
        if entita and v is None:
            self.avvisi.append(f"{entita} non dà un valore valido")
        return v

    def _temperatura(self, entita: str | None) -> float | None:
        if not entita:
            return None
        dominio = entita.split(".")[0]
        if dominio == "climate":
            return self._attributo(entita, "current_temperature")
        if dominio == "weather":
            return self._attributo(entita, "temperature")
        return self._numero(entita)

    def _clima_ok(self, entita: str) -> bool:
        s = self.hass.states.get(entita)
        if s is None:
            return False
        if s.state not in NON_VALIDI:
            return True
        return (
            self.memoria.decisione in (CLIMATIZZATORI, RAFFRESCA, DEUMIDIFICA)
            and time.time() - s.last_changed.timestamp() < GRAZIA_CLIMA
        )

    def _leggi_clima(self) -> tuple[float, float]:
        """Watt assorbiti adesso e watt previsti con tutti i clima accesi."""
        ora = previsti = 0.0
        self.stanze = []
        self._altrui = 0.0
        for c in self.clima:
            if not self._clima_ok(c[S_ENTITA]):
                self.avvisi.append(f"{c[S_ENTITA]} non è raggiungibile")
                continue
            s = self.hass.states.get(c[S_ENTITA])
            misurata = self._numero(c.get(S_POTENZA), True)
            scalda = s.state not in ("off", *NON_VALIDI) and s.attributes.get(
                "hvac_action", "heating"
            ) not in ("off", "idle")
            valida = misurata is not None and misurata > 50
            if self.stagione_ora == ESTATE:
                stanza = self._stanza(c, s, misurata if scalda and valida else c[S_WATT])
                self.stanze.append(stanza)
                if s.state != SPENTO and self.attesi.get(c[S_ENTITA], {}).get("modo") != s.state:
                    # Acceso da altri: per Gino è un consumo della casa come un altro
                    if not valida:
                        self._altrui += c[S_WATT] if scalda else 0
                    else:
                        self._altrui += misurata
                    continue
            if scalda:
                ora += misurata if valida else c[S_WATT]
            elif misurata is not None:
                ora += misurata
            previsti += misurata if scalda and valida else c[S_WATT]
        return ora, previsti

    def _aria(self, c: dict[str, Any], attributo: str, sensore: str) -> float | None:
        """Di norma conta il climatizzatore e il sensore riempie i buchi, o viceversa."""
        letture = [self._attributo(c[S_ENTITA], attributo), self._numero(c.get(sensore))]
        if c.get(S_PREVALE):
            letture.reverse()
            if c.get(sensore) and letture[0] is None:
                self.avvisi.append(f"{c[sensore]} non dà un valore valido")
        return next((x for x in letture if x is not None), None)

    def _nome_stanza(self, entita: str) -> str:
        s = self.hass.states.get(entita)
        nome = re.sub(r"^clima(tizzatore)?\s+", "", s.name if s else entita, flags=re.I)
        return nome[:1].upper() + nome[1:]

    def _stanza(self, c: dict[str, Any], s: State, watt: float) -> Stanza:
        """L'aria intorno a un climatizzatore, dal suo sensore o da quello scelto."""
        entita = c[S_ENTITA]
        if self.simula:
            t, u = self.sim["temperatura"], self.sim["umidita"]
            a_mano = False
        else:
            t = self._aria(c, "current_temperature", S_TEMP)
            u = self._aria(c, "current_humidity", S_UMIDITA)
            atteso = self.attesi.get(entita)
            # Un comando appena mandato può non essere ancora arrivato
            in_viaggio = atteso is not None and not atteso["raggiunto"]
            a_mano = time.time() < self.pause.get(entita, 0) or (
                s.state not in (SPENTO, *NON_VALIDI)
                and not in_viaggio
                and (atteso or {}).get("modo") != s.state
            )
        return Stanza(
            entita=entita,
            nome=self._nome_stanza(entita),
            watt=watt,
            temperatura=t,
            umidita=u,
            modi=tuple(s.attributes.get("hvac_modes") or MODI_ESTIVI),
            a_mano=a_mano,
            persa=s.state in NON_VALIDI,
        )

    def _leggi_elettro(self) -> float:
        self.attivi = []
        totale = 0.0
        for e in self.elettro:
            if (s := self._stato(e[S_ENTITA])) is None:
                continue
            w = self._numero(e[S_ENTITA], True)
            if w is not None and s.attributes.get("unit_of_measurement") in ("W", "kW"):
                attivo = w > WATT_ACCESO
            else:
                attivo = s.state.lower() in ATTIVI
                w = e[S_WATT]
            if attivo:
                self.attivi.append(e[S_NOME])
                totale += w
        return totale

    def leggi(self, adesso: float) -> Misure:
        """Compone la fotografia della casa."""
        self.avvisi = []
        clima_ora, clima_previsti = self._leggi_clima()
        elettro = self._leggi_elettro()

        if self.simula:
            fv, soc = self.sim["fv"], self.sim["soc"]
            base = self.sim["casa"]
        else:
            fv = self._atteso(C_FV, True) or 0.0
            soc = self._atteso(C_SOC)
            casa = self._atteso(C_CASA, True)
            if casa is None and self.opt.get(C_RETE):
                rete = self._atteso(C_RETE, True)
                batt = self._atteso(C_BATT, True)
                if rete is not None and (batt is not None or not self.opt.get(C_BATT)):
                    rete *= -1 if self.opt[C_RETE_INV] else 1
                    batt = (batt or 0) * (-1 if self.opt[C_BATT_INV] else 1)
                    casa = fv + rete + batt
            if casa is None:
                base = self.opt[C_BASE] + elettro + self._altrui
                self.avvisi.append("consumo di casa stimato, manca un sensore")
            else:
                base = max(casa - clima_ora, 0)

        self._campioni.append((adesso, fv, base))
        limite = adesso - (0 if self.simula else self.opt[C_FINESTRA] * 60)
        while len(self._campioni) > 1 and self._campioni[0][0] < limite:
            self._campioni.popleft()
        n = len(self._campioni)

        if self.simula or self._casa_media is None:
            self._casa_media = base
        else:
            peso = 1 - math.exp(-max(adesso - self._casa_quando, 0) / 3600)
            self._casa_media += (base - self._casa_media) * peso
        self._casa_quando = adesso

        protette = self.opt.get(C_PROTETTE) or [self.opt.get(C_TERMOSTATO)]
        temperature = [t for x in protette if (t := self._temperatura(x)) is not None]
        if not temperature:
            self.avvisi.append("nessuna temperatura interna disponibile")
        esterna = self._temperatura(self.opt.get(C_ESTERNA))
        if esterna is None and self.stagione_ora == INVERNO:
            self.avvisi.append("temperatura esterna assente: uso la resa a 7 °C")
        return Misure(
            prezzo_energia=self._atteso(C_PREZZO_ENERGIA),
            prezzo_gas_ora=self._atteso(C_PREZZO_GAS),
            fv=sum(c[1] for c in self._campioni) / n,
            consumo_base=sum(c[2] for c in self._campioni) / n,
            potenza_clima=clima_previsti,
            soc=soc,
            esterna=esterna,
            obiettivo=self.obiettivo,
            minima_protetta=min(temperature) if temperature else None,
            ore_al_sole=self._ore_al_sole(),
            consumo_medio=self._casa_media,
        )

    def _ore_al_sole(self) -> float | None:
        """Ore fino a quando i pannelli torneranno a dare qualcosa di utile."""
        adesso = dt_util.utcnow()
        try:
            alba = get_astral_event_next(self.hass, "sunrise", adesso)
            tramonto = get_astral_event_next(self.hass, "sunset", adesso)
            sorto_da_poco = get_astral_event_next(self.hass, "sunrise", adesso - RITARDO_SOLE)
        except ValueError:  # vicino ai poli
            return None
        if self.simula and tramonto < alba:
            return (alba + RITARDO_SOLE - tramonto).total_seconds() / 3600  # finge la notte
        prossimo = min(alba, sorto_da_poco) + RITARDO_SOLE
        return (prossimo - adesso).total_seconds() / 3600

    # ---------- stagione ----------

    def _aggiorna_stagione(self, adesso: float) -> None:
        """In automatico segue la media di un giorno della temperatura esterna."""
        if (esterna := self._temperatura(self.opt.get(C_ESTERNA))) is not None:
            self.media_esterna = media_esterna(
                self.media_esterna, esterna, adesso - self.media_quando
            )
            self.media_quando = adesso
        elif not self.opt.get(C_ESTERNA):
            self.media_esterna = None
        nuova = self.stagione
        if nuova == AUTOMATICA:
            nuova = stagione(
                self.stagione_ora, self.media_esterna, self.opt[C_ESTATE_DA], dt_util.now().month
            )
        if nuova != self.stagione_ora:
            self.stagione_ora = nuova
            self.memoria = Memoria()
            self.applicato, self.pausa_fino, self.pause = None, 0.0, {}
            self._campioni.clear()

    @property
    def estate(self) -> bool:
        """Vero se Gino pensa a rinfrescare invece che a scaldare."""
        return self.stagione_ora == ESTATE

    # ---------- ciclo principale ----------

    async def _async_update_data(self) -> Esito:
        async with self._lock:
            adesso = time.time()
            prima = self.memoria.decisione
            stagione_prima = self.stagione_ora
            self._aggiorna_stagione(adesso)
            comanda = self.comanda and self.hass.is_running and adesso - self._avvio >= AVVIO
            if comanda and self.estate:
                # Prima della lettura: un clima toccato a mano va escluso dai conti
                self._controlla_mani_estate(adesso)
            self.misure = self.leggi(adesso)
            if self.estate:
                esito, self.voluti = decidi_estate(
                    self.stanze, self.misure, self.par, self.par_estate, self.memoria, adesso
                )
            else:
                esito, self.voluti = decidi(self.misure, self.par, self.memoria, adesso), {}
            self._conta_risparmio(esito, adesso)
            if comanda and self.estate:
                await self._applica_estate(adesso)
            elif comanda:
                await self._controlla_mani(adesso)
                freddo = self.memoria.blocco_comfort and self._spento_da_me(self.opt[C_TERMOSTATO])
                if adesso >= self.pausa_fino or freddo:
                    await self._applica(esito.decisione, adesso)
            self._ultimo = adesso
            self._store.async_delay_save(self.stato_da_salvare, 30)
            # Dall'attesa del sole al riposo non cambia nulla in casa: non vale un annuncio
            fermo = {esito.decisione, prima} <= {ATTESA, RIPOSO}
            if (
                esito.decisione != prima
                and not fermo
                and self.stagione_ora == stagione_prima
                and self.modalita != MOD_SPENTO
                and not self.simula
            ):
                self.config_entry.async_create_background_task(
                    self.hass, self._annuncia(esito.motivo), "gino_annuncia"
                )
            if (
                esito.decisione != prima
                and self.modalita != MOD_SPENTO
                and self.opt[C_AI_AUTO]
                and self.opt.get(C_AI)
                and adesso - self._ultima_ai >= INTERVALLO_AI
            ):
                self._ultima_ai = adesso
                self.config_entry.async_create_background_task(
                    self.hass, self._commento_automatico(), "gino_commento"
                )
            return esito

    @property
    def comanda(self) -> bool:
        """Vero solo se Gino può toccare davvero gli apparecchi."""
        return self.modalita == MOD_AUTOMATICO and not self.simula

    @property
    def in_pausa(self) -> bool:
        """Vero se qualcuno ha comandato a mano da poco."""
        return self.comanda and not self.estate and time.time() < self.pausa_fino

    def _conta_risparmio(self, e: Esito, adesso: float) -> None:
        oggi = dt_util.now().date().isoformat()
        if oggi != self.giorno:
            self.giorno, self.risparmio_oggi = oggi, 0.0
        if not (
            self.comanda
            and not self.in_pausa
            and self._ultimo
            and self.applicato
            and self.applicato[0] == CLIMATIZZATORI
            and e.risparmio is not None
            and any(
                (s := self._stato(c[S_ENTITA]))
                and s.state == "heat"
                and s.attributes.get("hvac_action", "heating") == "heating"
                for c in self.clima
            )
        ):
            return
        euro = e.risparmio * min(adesso - self._ultimo, 300) / 3600
        self.risparmio_oggi += euro
        self.risparmio_totale += euro

    # ---------- comandi ----------

    async def _controlla_mani(self, adesso: float) -> None:
        """Capisce se un apparecchio è stato cambiato a mano o non ha obbedito."""
        termostato = self.opt[C_TERMOSTATO]
        for entita, a in list(self.attesi.items()):
            s = self._stato(entita)
            if s is None:
                continue
            if s.state == a["modo"]:
                a["raggiunto"], a["tentativi"] = True, 0
            elif a["raggiunto"]:
                _LOGGER.info("%s cambiato a mano: mi fermo", entita)
                self.pausa_fino = adesso + self.opt[C_PAUSA] * 60
                self.applicato = None
                del self.attesi[entita]
                if self._spento_da_me(termostato) and not self._clima_acceso():
                    # Nessuno scalderebbe più la casa durante la pausa
                    await self._comando(termostato, "heat", self.obiettivo, adesso)
            else:
                if a["tentativi"] >= TENTATIVI:
                    self.avvisi.append(f"{entita} non esegue i comandi")
                if adesso - a["quando"] > self._attesa(a):
                    self.applicato = None  # riprova

    def _controlla_mani_estate(self, adesso: float) -> None:
        """Come d'inverno, ma chi è toccato a mano esce dal gioco da solo."""
        for entita, a in list(self.attesi.items()):
            if (s := self._stato(entita)) is None:
                continue
            if s.state == a["modo"]:
                a["raggiunto"], a["tentativi"] = True, 0
            elif a["raggiunto"]:
                del self.attesi[entita]
                if entita != self.opt[C_TERMOSTATO]:
                    _LOGGER.info("%s cambiato a mano: non lo tocco", entita)
                    self.pause[entita] = adesso + self.opt[C_PAUSA] * 60
        self.pause = {k: v for k, v in self.pause.items() if v > adesso}

    async def _applica_estate(self, adesso: float) -> None:
        """Accende, cambia o spegne solo i clima che Gino può toccare."""
        termostato = self.opt[C_TERMOSTATO]
        comandi: list[tuple[str, str, float | None]] = []
        if self._spento_da_me(termostato):
            # Residuo dell'inverno: il termostato torna com'era e poi non lo guardo più
            comandi.append((termostato, "heat", self.obiettivo))
        for c in self.clima:
            entita = c[S_ENTITA]
            modo, suo = self.voluti.get(entita), self.attesi.get(entita, {}).get("modo")
            if self._stato(entita) is None or time.time() < self.pause.get(entita, 0):
                continue
            if modo in MODI_ESTIVI:
                gradi = self.opt[C_TEMP_ESTATE] if modo == FREDDO else None
                comandi.append((entita, modo, gradi))
            elif suo is not None and (suo != SPENTO or not self.attesi[entita]["raggiunto"]):
                comandi.append((entita, SPENTO, None))
        for entita, modo, gradi in comandi:
            try:
                await self._comando(entita, modo, gradi, adesso)
            except (HomeAssistantError, ValueError) as err:
                _LOGGER.warning("%s: comando non riuscito, riprovo: %s", entita, err)
                self.avvisi.append(f"{entita}: comando non riuscito")
        for entita, a in self.attesi.items():
            if not a["raggiunto"] and a["tentativi"] >= TENTATIVI:
                self.avvisi.append(f"{entita} non esegue i comandi")

    @staticmethod
    def _attesa(a: dict[str, Any]) -> float:
        return ASSESTAMENTO if a["tentativi"] < TENTATIVI else RIPROVA_LENTA

    def _clima_acceso(self) -> bool:
        return any((s := self._stato(c[S_ENTITA])) and s.state == "heat" for c in self.clima)

    async def _applica(self, decisione: str, adesso: float) -> None:
        voluto = [decisione, self.obiettivo]
        if self.applicato == voluto:
            return
        termostato = self.opt[C_TERMOSTATO]
        clima = [c[S_ENTITA] for c in self.clima if self._stato(c[S_ENTITA])]
        try:
            if decisione == CLIMATIZZATORI:
                for entita in clima:
                    try:
                        await self._comando(entita, "heat", self.obiettivo, adesso)
                    except (HomeAssistantError, ValueError) as err:
                        _LOGGER.warning("%s non si accende: %s", entita, err)
                if not self._clima_acceso():
                    # I termosifoni si spengono solo a clima davvero partiti
                    self.avvisi.append("aspetto che un clima confermi l'accensione")
                    if self._spento_da_me(termostato):
                        await self._comando(termostato, "heat", self.obiettivo, adesso)
                    return
                await self._comando(termostato, "off", None, adesso)
            else:
                if decisione == TERMOSIFONI or self._spento_da_me(termostato):
                    await self._comando(termostato, "heat", self.obiettivo, adesso)
                for entita in clima:
                    s = self._stato(entita)
                    if (s and s.state in ("heat", "auto", "heat_cool") and decisione != RIPOSO) or (
                        self.attesi.get(entita, {}).get("modo") in ("heat", *MODI_ESTIVI)
                    ):
                        await self._comando(entita, "off", None, adesso)
        except (HomeAssistantError, ValueError) as err:
            _LOGGER.warning("Comando non riuscito, riprovo al prossimo giro: %s", err)
            self.avvisi.append(f"comando non riuscito: {err}")
            return
        self.applicato = voluto

    def _spento_da_me(self, termostato: str) -> bool:
        return self.attesi.get(termostato, {}).get("modo") == "off"

    async def _comando(
        self, entita: str, modo: str, temperatura: float | None, adesso: float
    ) -> None:
        """Manda un comando, ma non lo ripete se è già stato eseguito o appena inviato."""
        a = self.attesi.get(entita)
        stesso = a is not None and a["modo"] == modo and a["temperatura"] == temperatura
        if stesso and (a["raggiunto"] or adesso - a["quando"] <= self._attesa(a)):
            return
        if not stesso and modo == "off" and (s := self._stato(entita)) and s.state == "off":
            self.attesi[entita] = {
                "modo": modo, "temperatura": None, "raggiunto": True, "tentativi": 0,
                "quando": adesso,
            }
            return
        await _imposta_clima(self.hass, entita, modo, temperatura)
        self.attesi[entita] = {
            "modo": modo,
            "temperatura": temperatura,
            "raggiunto": False,
            "tentativi": a["tentativi"] + 1 if stesso else 0,
            "quando": adesso,
        }

    async def async_lascia(self) -> None:
        """Gino molla il comando: se aveva spento il termostato, lo riaccende."""
        termostato = self.opt[C_TERMOSTATO]
        if self._spento_da_me(termostato):
            await riaccendi_termosifoni(
                self.hass,
                termostato,
                self.obiettivo,
                [c[S_ENTITA] for c in self.clima if c[S_ENTITA] in self.attesi],
            )
        await spegni_estivi(self.hass, self.attesi)
        self.attesi, self.applicato = {}, None

    # ---------- comandi dell'utente ----------

    async def async_modalita(self, nuova: str) -> None:
        """Cambia modalità."""
        async with self._lock:
            era = self.comanda
            if nuova == MOD_SPENTO and self.modalita != MOD_SPENTO:
                self.modalita_prima = self.modalita
            self.modalita = nuova
            self.pausa_fino, self.pause = 0.0, {}
            if era and not self.comanda:
                await self.async_lascia()
        await self._dopo_modifica()

    async def async_stagione(self, nuova: str) -> None:
        """Automatica, inverno o estate."""
        async with self._lock:
            self.stagione = nuova
        await self._dopo_modifica()

    async def async_simula(self, attiva: bool) -> None:
        """Accende o spegne il fotovoltaico simulato."""
        async with self._lock:
            era = self.comanda
            self.simula = attiva
            self._campioni.clear()
            self.memoria = Memoria()  # le attese nate da numeri finti non valgono più
            if era and not self.comanda:
                await self.async_lascia()
        await self._dopo_modifica()

    async def async_valore(self, chiave: str, valore: float) -> None:
        """Cambia temperatura desiderata o un valore simulato."""
        if chiave == "obiettivo":
            self.obiettivo = valore
        else:
            self.sim[chiave] = valore
            if self.simula:
                # Non comanda nulla: mostra subito l'effetto, senza tempo minimo
                self._campioni.clear()
                self.memoria = Memoria()
        await self._dopo_modifica()

    async def _dopo_modifica(self) -> None:
        await self.async_salva()
        await self.async_refresh()

    # ---------- la voce di Gino ----------

    def riassunto(self) -> dict[str, Any]:
        """I numeri che Gino passa all'intelligenza artificiale."""
        e, m = self.data, self.misure
        return {
            "decisione": e.decisione,
            "motivo": e.motivo,
            "modalita": self.modalita,
            "stagione": self.stagione_ora,
            "stanze": [
                {"nome": s.nome, "temperatura": s.temperatura, "umidita": s.umidita,
                 "clima": "acceso a mano" if s.a_mano else self.voluti.get(s.entita)}
                for s in self.stanze
            ],
            "fotovoltaico_simulato": self.simula,
            "gino_comanda_davvero": self.comanda,
            "produzione_fv_W": round(m.fv),
            "consumo_casa_senza_clima_W": round(m.consumo_base),
            "batteria_percento": m.soc,
            "buio": m.buio,
            "ore_al_ritorno_del_sole": m.ore_al_sole and round(m.ore_al_sole, 1),
            **self.conto_notte(),
            "elettrodomestici_in_funzione": self.attivi,
            "costo_clima_euro_ora": e.costo_clima and round(e.costo_clima, 3),
            "costo_gas_stesso_calore_euro_ora": e.costo_gas and round(e.costo_gas, 3),
            "prezzo_energia_euro_kWh": m.prezzo_energia,
            "prezzo_gas_euro_ora_caldaia": m.prezzo_gas_ora,
            "temperatura_interna_minima": m.minima_protetta,
            "temperatura_desiderata": m.obiettivo,
            "temperatura_esterna": m.esterna,
            "risparmio_oggi_euro": round(self.risparmio_oggi, 2),
            "risparmio_totale_euro": round(self.risparmio_totale, 2),
            "ore_caldaia_accesa_oggi": self.ore_caldaia(),
            "avvisi": self.avvisi,
        }

    def conto_notte(self) -> dict[str, float]:
        """Al buio, quanta batteria c'è e quanta ne serve alla casa."""
        if not (conto := notte(self.misure, self.par)):
            return {}
        return {"batteria_utile_kWh": round(conto[0], 1), "serve_alla_casa_kWh": round(conto[1], 1)}

    def umidita(self) -> list[tuple[str, float]]:
        """L'umidità vicino a ogni clima, in tutte le stagioni."""
        return [
            (self._nome_stanza(c[S_ENTITA]), u)
            for c in self.clima
            if (u := self._aria(c, "current_humidity", S_UMIDITA)) is not None
        ]

    def ore_caldaia(self) -> float | None:
        """Ore di caldaia accesa oggi, dal sensore scelto nelle impostazioni."""
        return self._numero(self.opt.get(C_ORE_CALDAIA))

    async def async_rispondi(self, domanda: str) -> str:
        """Prima risponde da solo; l'AI, se scelta, serve solo per il resto."""
        testo = await async_risposta(self, domanda)
        if testo is None and self.opt.get(C_AI):
            try:
                testo = self.ultima_ai = await self.async_chiedi(domanda)
            except HomeAssistantError as err:
                _LOGGER.warning("L'AI non ha risposto: %s", err)
        return testo or non_capito(self)

    def meteo(self) -> State | None:
        """Il meteo scelto, quello della temperatura esterna o il primo che c'è."""
        esterna = self.opt.get(C_ESTERNA) or ""
        for entita in (
            self.opt.get(C_METEO),
            esterna if esterna.startswith("weather.") else None,
            *sorted(self.hass.states.async_entity_ids("weather")),
        ):
            stato = self.hass.states.get(entita) if entita else None
            if stato and stato.state not in (STATE_UNAVAILABLE, STATE_UNKNOWN):
                return stato
        return None

    async def async_previsioni(self, entita: str) -> list[dict[str, Any]]:
        """Le previsioni giorno per giorno, vuote se il meteo non le dà."""
        try:
            r = await self.hass.services.async_call(
                "weather", "get_forecasts", {"entity_id": entita, "type": "daily"},
                blocking=True, return_response=True,
            )
        except HomeAssistantError as err:
            _LOGGER.debug("Niente previsioni da %s: %s", entita, err)
            return []
        return (r or {}).get(entita, {}).get("forecast") or []

    async def _annuncia(self, motivo: str) -> None:
        await async_annuncia(self.hass, self, motivo)

    async def _per_giorno(self, fonte: str | None, inizio: date) -> dict[date, dict[str, Any]]:
        """Statistiche giornaliere, dal registratore di Home Assistant."""
        if not fonte or "recorder" not in self.hass.config.components:
            return {}
        righe = await get_instance(self.hass).async_add_executor_job(
            statistics_during_period,
            self.hass, dt_util.start_of_local_day(inizio), None, {fonte}, "day",
            {"energy": "kWh"}, {"change", "state"},
        )
        return {
            dt_util.as_local(dt_util.utc_from_timestamp(r["start"])).date(): r
            for r in righe.get(fonte, [])
        }

    async def async_luce(self, inizio: date) -> dict[date, float]:
        """kWh prelevati ogni giorno."""
        fonte = self.opt.get(C_STAT_LUCE)
        if not fonte and "energy" in self.hass.config.components:
            prefs = (await async_get_manager(self.hass)).data or {}
            fonte = next(
                (
                    s["stat_energy_from"]
                    for s in prefs.get("energy_sources", [])
                    if s["type"] == "grid" and s.get("stat_energy_from")
                ),
                None,
            )
        giorni = await self._per_giorno(fonte, inizio)
        return {g: r["change"] for g, r in giorni.items() if r.get("change") is not None}

    async def async_caldaia(self, inizio: date) -> dict[date, float]:
        """Ore di caldaia accesa ogni giorno."""
        giorni = await self._per_giorno(self.opt.get(C_ORE_CALDAIA), inizio)
        # Il contatore riparte da zero ogni notte: lo stato finale è il totale del giorno
        return {g: max(r.get("change") or 0, r.get("state") or 0) for g, r in giorni.items()}

    async def _luce_recente(self) -> list[dict[str, Any]]:
        """Gli ultimi giorni, per l'AI."""
        luce = await self.async_luce(dt_util.now().date() - timedelta(days=8))
        return [{"giorno": g.isoformat(), "kWh": round(v, 1)} for g, v in luce.items()]

    async def async_chiedi(self, domanda: str) -> str:
        """Fa rispondere l'AI scelta nelle impostazioni, sui numeri veri."""
        if not (entita := self.opt.get(C_AI)):
            raise ServiceValidationError(
                "Scegli prima un'entità AI in Gino il Braccino > Configura > Voce di Gino"
            )
        voce = er.async_get(self.hass).async_get(entita)
        if voce and voce.platform == DOMAIN:
            raise ServiceValidationError(
                "Gino non può fare domande a sé stesso: in Voce di Gino scegli un'altra AI"
            )
        dati = {
            "adesso": dt_util.now().strftime("%Y-%m-%d %H:%M"),
            **self.riassunto(),
            "elettricita_prelevata_per_giorno": await self._luce_recente(),
        }
        istruzioni = (
            "Sei Gino il Braccino, l'assistente di casa tirchio e simpatico che fa "
            "risparmiare energia. Rispondi in italiano, al massimo tre frasi, senza "
            "elenchi. Usa solo i numeri qui sotto e non inventarne. Non puoi accendere "
            "o spegnere nulla da questa risposta. Rispondi solo a quello che ti viene "
            "chiesto: non ripetere decisione, motivo e costi se non c'entrano, e se nei dati "
            "la risposta non c'è, dillo. Se usi dati di sole o batteria e "
            "fotovoltaico_simulato è vero, di' che sono simulati.\n"
            f"La tua risposta precedente, da non ripetere: {self.ultima_ai or 'nessuna'}\n"
            f"Dati: {json.dumps(dati, ensure_ascii=False)}\n"
            f"Domanda: {domanda}"
        )
        if entita.startswith("conversation."):
            r = await self.hass.services.async_call(
                "conversation",
                "process",
                {"agent_id": entita, "text": istruzioni},
                blocking=True,
                return_response=True,
            )
            risposta = r["response"]
            testo = risposta.get("speech", {}).get("plain", {}).get("speech") or ""
            if risposta.get("response_type") == "error" or not testo:
                raise HomeAssistantError(f"{entita} non ha risposto: {testo}")
            return testo.strip()
        r = await self.hass.services.async_call(
            "ai_task",
            "generate_data",
            {"task_name": NOME, "entity_id": entita, "instructions": istruzioni},
            blocking=True,
            return_response=True,
        )
        return str(r["data"]).strip()

    async def async_commenta(self) -> None:
        """Aggiorna il commento di Gino."""
        self.commento = self.ultima_ai = await self.async_chiedi(
            "Commenta la tua decisione di adesso."
        )
        self.async_update_listeners()
        self._store.async_delay_save(self.stato_da_salvare, 5)

    async def _commento_automatico(self) -> None:
        try:
            await self.async_commenta()
        except HomeAssistantError as err:
            _LOGGER.warning("Commento AI non riuscito: %s", err)
