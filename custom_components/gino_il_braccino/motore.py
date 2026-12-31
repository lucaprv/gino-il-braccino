"""Il cervello di Gino: solo conti, nessuna dipendenza da Home Assistant.

Tutte le potenze sono in watt, i costi in euro, le temperature in gradi.
"""

from __future__ import annotations

from dataclasses import dataclass, field

TERMOSIFONI = "termosifoni"
CLIMATIZZATORI = "climatizzatori"
RIPOSO = "riposo"

RENDIMENTO_ACCUMULO = 0.9
BUIO = 50  # watt: sotto questa produzione conta solo la batteria
MARGINE_CARICA = 5  # punti tra quando i clima iniziano e smettono di usare la batteria
NOTTE_LUNGA = 14  # ore, se non si sa quando torna il sole


@dataclass(frozen=True)
class Parametri:
    """Impostazioni scelte dall'utente."""

    caldaia_kw: float
    prezzo_immissione: float = 0.0
    cop_7: float = 3.5
    cop_0: float = 2.7
    soc_min: float = 20
    soc_piena: float = 90
    scarica_max: float = 3000
    carica_max: float = 3000
    tolleranza_comfort: float = 1.5
    attesa_comfort_s: float = 3600
    fuori_stagione: float = 20
    solo_autoconsumo: bool = True
    risparmio_minimo: float = 0.05
    tempo_minimo_s: float = 1800
    tolleranza_rete: float = 200
    limite_potenza: float = 3000
    riserva_clima: float = 50
    capacita: float | None = None  # kWh


@dataclass(frozen=True)
class Misure:
    """Fotografia della casa."""

    prezzo_energia: float | None
    prezzo_gas_ora: float | None
    fv: float
    consumo_base: float
    potenza_clima: float
    soc: float | None = None
    esterna: float | None = None
    obiettivo: float = 20.0
    minima_protetta: float | None = None
    ore_al_sole: float | None = None
    consumo_medio: float | None = None  # della casa nell'ultima ora circa

    @property
    def buio(self) -> bool:
        """I pannelli non producono."""
        return self.fv < BUIO


@dataclass
class Memoria:
    """Cosa Gino ricorda tra un calcolo e l'altro."""

    decisione: str = TERMOSIFONI
    dal: float = 0.0
    blocco_comfort: bool = False
    # In estate: climatizzatore -> [modo voluto, da quando]
    stanze: dict = field(default_factory=dict)


@dataclass
class Esito:
    """Risultato di un calcolo."""

    decisione: str
    motivo: str
    cop: float = 0.0
    costo_clima: float | None = None
    costo_gas: float | None = None
    risparmio: float | None = None
    da_fv: float = 0.0
    da_batteria: float = 0.0
    da_rete: float = 0.0
    prelievo_totale: float = 0.0
    surplus: float = 0.0
    calore_kw: float = 0.0
    dettagli: dict = field(default_factory=dict)

    @property
    def autoconsumo(self) -> float:
        """Percentuale dell'energia dei clima che non arriva dalla rete."""
        tot = self.da_fv + self.da_batteria + self.da_rete
        return 100 * (1 - self.da_rete / tot) if tot else 0.0


def num(valore: float, dec: int = 2) -> str:
    """Numero scritto all'italiana."""
    return f"{valore:.{dec}f}".replace(".", ",")


def cop(esterna: float | None, p: Parametri) -> float:
    """Resa del clima: retta tra 0 e 7 gradi, con limiti prudenti."""
    if esterna is None:
        return p.cop_7
    v = p.cop_0 + (p.cop_7 - p.cop_0) * esterna / 7
    return min(max(v, 1.5), 5.5)


def valore_batteria(soc: float, prezzo: float, p: Parametri) -> float:
    """Quanto vale un kWh in batteria.

    Piena: vale solo quanto lo pagherebbe la rete. Vicina al minimo: vale il
    prezzo pieno, perché usarlo adesso significa ricomprarlo stanotte.
    """
    ampiezza = max(p.soc_piena - p.soc_min, 1)
    carica = min(max((soc - p.soc_min) / ampiezza, 0), 1)
    return max(prezzo * (1 - carica), min(p.prezzo_immissione, prezzo))


def notte(m: Misure, p: Parametri) -> tuple[float, float] | None:
    """Al buio: kWh utili in batteria e kWh che servono alla casa fino al sole."""
    if not m.buio or m.soc is None or not p.capacita:
        return None
    utili = max(m.soc - p.soc_min, 0) / 100 * p.capacita * RENDIMENTO_ACCUMULO
    casa = m.consumo_base if m.consumo_medio is None else m.consumo_medio
    ore = NOTTE_LUNGA if m.ore_al_sole is None else m.ore_al_sole
    return utili, max(casa - m.fv, 0) / 1000 * ore


def batteria_per(m: Misure, p: Parametri, watt: float, acceso: bool) -> float:
    """Watt che la batteria può dare ai clima senza lasciare la casa a secco stanotte."""
    if m.soc is None or m.soc <= p.soc_min:
        return 0.0
    if m.soc < p.riserva_clima - (MARGINE_CARICA if acceso else 0):
        return 0.0
    if conto := notte(m, p):
        utili, servono = conto
        # Per partire deve avanzare almeno un'ora di clima
        if utili < servono + (0 if acceso else watt / 1000):
            return 0.0
    return p.scarica_max


def nota_batteria(m: Misure, p: Parametri, usata: bool = False) -> str:
    """Spiega cosa Gino fa della batteria, soprattutto al buio."""
    if m.soc is None:
        return ""
    carica = f"la batteria è al {num(m.soc, 0)}%"
    if m.soc <= p.soc_min:
        return f" È buio e {carica}, al minimo." if m.buio else ""
    if not usata and m.soc < p.riserva_clima:
        inizio = f" È buio, {carica}" if m.buio else f" L{carica[1:]}"
        return f"{inizio} e la tengo per la casa: ai clima ne do dal {num(p.riserva_clima, 0)}%."
    if not m.buio:
        return ""
    if conto := notte(m, p):
        return (
            f" È buio: in batteria ci sono {num(conto[0], 1)} kWh utili e alla casa ne servono "
            f"{num(conto[1], 1)} fino al ritorno del sole."
        )
    return f" È buio e {carica}."


def conti(m: Misure, p: Parametri, acceso: bool = False) -> Esito:
    """Confronta un'ora di clima con lo stesso calore fatto dalla caldaia."""
    prezzo, gas = m.prezzo_energia, m.prezzo_gas_ora
    assert prezzo is not None and gas is not None
    domanda = m.potenza_clima
    base = max(m.consumo_base, 0)
    fv = max(m.fv, 0)

    surplus = max(fv - base, 0)
    scoperto = max(base - fv, 0)
    batteria = p.scarica_max if m.soc is not None and m.soc > p.soc_min else 0.0
    rete_base = max(scoperto - batteria, 0)
    batteria_libera = max(batteria_per(m, p, domanda, acceso) - scoperto, 0)

    da_fv = min(domanda, surplus)
    da_batt = min(domanda - da_fv, batteria_libera)
    da_rete = domanda - da_fv - da_batt

    v_imm = p.prezzo_immissione
    if m.soc is None:
        v_batt = prezzo
        costo_fv = da_fv * v_imm
    else:
        v_batt = valore_batteria(m.soc, prezzo, p)
        # Il sole che la batteria non riesce ad assorbire finirebbe in rete;
        # il resto l'avrebbe caricata.
        assorbe = 0.0 if m.soc >= p.soc_piena else p.carica_max
        libero = min(da_fv, max(surplus - assorbe, 0))
        costo_fv = libero * v_imm + (da_fv - libero) * max(
            v_batt * RENDIMENTO_ACCUMULO, v_imm
        )
    costo_clima = (costo_fv + da_batt * v_batt + da_rete * prezzo) / 1000

    resa = cop(m.esterna, p)
    calore = domanda * resa / 1000
    costo_gas = calore * gas / p.caldaia_kw
    return Esito(
        decisione=TERMOSIFONI,
        motivo="",
        cop=resa,
        costo_clima=costo_clima,
        costo_gas=costo_gas,
        risparmio=costo_gas - costo_clima,
        da_fv=da_fv,
        da_batteria=da_batt,
        da_rete=da_rete,
        prelievo_totale=rete_base + da_rete,
        surplus=surplus,
        calore_kw=calore,
    )


def conti_energia(m: Misure, p: Parametri, domanda: float, per_clima: float) -> Esito:
    """Da dove arriva l'energia dei clima e quanto costa, senza confronto col gas."""
    base, fv = max(m.consumo_base, 0), max(m.fv, 0)
    surplus, scoperto = max(fv - base, 0), max(base - fv, 0)
    batteria = p.scarica_max if m.soc is not None and m.soc > p.soc_min else 0.0
    da_fv = min(domanda, surplus)
    da_batt = min(domanda - da_fv, max(per_clima - scoperto, 0))
    da_rete = domanda - da_fv - da_batt
    costo = None
    if m.prezzo_energia is not None:
        costo = (da_fv * p.prezzo_immissione + (da_batt + da_rete) * m.prezzo_energia) / 1000
    return Esito(
        decisione=RIPOSO,
        motivo="",
        costo_clima=costo,
        da_fv=da_fv,
        da_batteria=da_batt,
        da_rete=da_rete,
        prelievo_totale=max(scoperto - batteria, 0) + da_rete,
        surplus=surplus,
    )


def decidi(m: Misure, p: Parametri, mem: Memoria, adesso: float) -> Esito:
    """Sceglie chi scalda la casa e aggiorna la memoria."""
    if not m.prezzo_energia or not m.prezzo_gas_ora:
        return segna(
            Esito(TERMOSIFONI, "Mi mancano i prezzi di gas o energia: resto sui termosifoni."),
            mem,
            adesso,
        )

    sui_clima = mem.decisione == CLIMATIZZATORI
    e = conti(m, p, sui_clima)
    trascorso = adesso - mem.dal

    # Fuori stagione, con un grado di isteresi
    soglia = p.fuori_stagione - (1 if mem.decisione == RIPOSO else 0)
    if m.esterna is not None and m.esterna >= soglia:
        e.decisione = RIPOSO
        e.motivo = f"Fuori ci sono {num(m.esterna, 1)} °C: non serve scaldare."
        return segna(e, mem, adesso)

    # Salvagente comfort: i clima hanno avuto il loro tempo e la casa resta fredda
    if m.minima_protetta is None:
        mem.blocco_comfort = False
    elif mem.blocco_comfort:
        if m.minima_protetta >= m.obiettivo - min(0.3, p.tolleranza_comfort):
            mem.blocco_comfort = False
    elif (
        sui_clima
        and trascorso >= p.attesa_comfort_s
        and m.minima_protetta < m.obiettivo - p.tolleranza_comfort
    ):
        mem.blocco_comfort = True

    # Vincoli che valgono subito, senza aspettare il tempo minimo
    blocco = None
    if m.potenza_clima <= 0:
        blocco = "Nessun climatizzatore è raggiungibile: uso i termosifoni."
    elif mem.blocco_comfort:
        blocco = (
            f"I clima non bastano: ci sono {num(m.minima_protetta, 1)} °C contro "
            f"{num(m.obiettivo, 1)} °C richiesti. Prima il caldo, poi il risparmio."
        )
    elif e.prelievo_totale > p.limite_potenza:
        blocco = (
            f"Con i clima accesi preleverei {num(e.prelievo_totale / 1000, 1)} kW dalla "
            f"rete, oltre il limite di {num(p.limite_potenza / 1000, 1)} kW."
        )
    if blocco:
        e.decisione, e.motivo = TERMOSIFONI, blocco
        return segna(e, mem, adesso)

    costi = (
        f"clima {num(e.costo_clima)} €/h, stesso calore a gas {num(e.costo_gas)} €/h"
    )
    if p.solo_autoconsumo and e.da_rete > p.tolleranza_rete:
        e.decisione = TERMOSIFONI
        if e.risparmio > 0:
            # Non è il prezzo a decidere: va detto che è la regola
            e.motivo = (
                f"I clima costerebbero meno ({costi}), ma dovrei prelevare "
                f"{num(e.da_rete, 0)} W dalla rete e la tua regola è solo sole e batteria: "
                "uso i termosifoni."
            )
        else:
            e.motivo = (
                f"Convengono i termosifoni: {costi}. Per i clima dovrei anche prelevare "
                f"{num(e.da_rete, 0)} W dalla rete."
            )
        e.motivo += nota_batteria(m, p)
    elif e.risparmio >= (0 if sui_clima else p.risparmio_minimo):
        e.decisione = CLIMATIZZATORI
        e.motivo = (
            f"Conviene il clima: {costi}. Energia dei clima: "
            f"{num(e.autoconsumo, 0)}% da sole e batteria.{nota_batteria(m, p, True)}"
        )
    else:
        e.decisione = TERMOSIFONI
        e.motivo = f"Convengono i termosifoni: {costi}."

    if (
        mem.dal
        and mem.decisione in (TERMOSIFONI, CLIMATIZZATORI)
        and e.decisione != mem.decisione
        and trascorso < p.tempo_minimo_s
    ):
        minuti = int((p.tempo_minimo_s - trascorso) // 60) + 1
        e.motivo = (
            f"Resto sui {mem.decisione} ancora {minuti} min per non accendere e "
            f"spegnere di continuo. Poi: {e.motivo[0].lower()}{e.motivo[1:]}"
        )
        e.decisione = mem.decisione
        return e
    return segna(e, mem, adesso)


def segna(e: Esito, mem: Memoria, adesso: float) -> Esito:
    """Ricorda la decisione e da quando vale."""
    if e.decisione != mem.decisione or not mem.dal:
        mem.decisione = e.decisione
        mem.dal = adesso
    return e
