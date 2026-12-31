"""Costanti di Gino il Braccino."""

DOMAIN = "gino_il_braccino"
NOME = "Gino il Braccino"

SUB_CLIMA = "climatizzatore"
SUB_ELETTRO = "elettrodomestico"

MOD_SPENTO = "spento"
MOD_CONSIGLIA = "consiglia"
MOD_AUTOMATICO = "automatico"
MODALITA = [MOD_SPENTO, MOD_CONSIGLIA, MOD_AUTOMATICO]

AUTOMATICA = "automatica"
STAGIONI = [AUTOMATICA, "inverno", "estate"]

# Chiavi delle impostazioni
C_TERMOSTATO = "termostato"
C_CLIMATIZZATORI = "climatizzatori"
C_PREZZO_ENERGIA = "prezzo_energia"
C_PREZZO_GAS = "prezzo_gas_ora"
C_CALDAIA_KW = "caldaia_kw"
C_PREZZO_IMMISSIONE = "prezzo_immissione"
C_COP_7 = "cop_7"
C_COP_0 = "cop_0"
C_FV = "sensore_fv"
C_CASA = "sensore_casa"
C_RETE = "sensore_rete"
C_RETE_INV = "rete_invertita"
C_SOC = "sensore_soc"
C_BATT = "sensore_batteria"
C_BATT_INV = "batteria_invertita"
C_SOC_MIN = "soc_min"
C_SOC_PIENA = "soc_piena"
C_CAPACITA = "capacita_batteria"
C_RISERVA = "riserva_clima"
C_NOTTE_ESTATE = "notte_estate"
C_SCARICA_MAX = "scarica_max"
C_CARICA_MAX = "carica_max"
C_ESTERNA = "temperatura_esterna"
C_PROTETTE = "temperature_protette"
C_TOLLERANZA = "tolleranza_comfort"
C_ATTESA_COMFORT = "attesa_comfort"
C_FUORI_STAGIONE = "fuori_stagione"
C_STRATEGIA = "strategia"
C_ESTATE_DA = "estate_da"
C_TEMP_MAX = "temp_max_estate"
C_TEMP_ESTATE = "temp_estate"
C_UMIDITA_MAX = "umidita_max"
C_SOLE_MIN = "sole_minimo"
C_SOGLIA = "risparmio_minimo"
C_TEMPO_MIN = "tempo_minimo"
C_TOLL_RETE = "tolleranza_rete"
C_LIMITE = "limite_potenza"
C_BASE = "consumo_base"
C_FINESTRA = "finestra_media"
C_PAUSA = "pausa_manuale"
C_STAT_LUCE = "statistica_elettricita"
C_ORE_CALDAIA = "ore_caldaia"
C_METEO = "meteo"
C_AI = "ai_task"
C_AI_AUTO = "commento_automatico"
C_ECHO_ASCOLTO = "echo_ascolto"
C_ECHO = "echo_voce"
C_PARLA_CAMBIO = "parla_da_solo"
C_SILENZIO_DA = "silenzio_da"
C_SILENZIO_A = "silenzio_a"
C_BARRA = "nella_barra"

INDIRIZZO = "gino"  # della pagina

# Chiavi delle sotto-voci
S_ENTITA = "entita"
S_NOME = "nome"
S_POTENZA = "sensore_potenza"
S_WATT = "watt"
S_TEMP = "sensore_temperatura"
S_UMIDITA = "sensore_umidita"
S_PREVALE = "sensori_prima_del_clima"

DEFAULTS = {
    C_PREZZO_IMMISSIONE: 0.0,
    C_COP_7: 3.5,
    C_COP_0: 2.7,
    C_RETE_INV: False,
    C_BATT_INV: False,
    C_SOC_MIN: 20,
    C_SOC_PIENA: 90,
    C_RISERVA: 50,
    C_NOTTE_ESTATE: True,
    C_SCARICA_MAX: 3000,
    C_CARICA_MAX: 3000,
    C_TOLLERANZA: 1.5,
    C_ATTESA_COMFORT: 60,
    C_FUORI_STAGIONE: 20,
    C_ESTATE_DA: 20,
    C_TEMP_MAX: 26,
    C_TEMP_ESTATE: 25,
    C_UMIDITA_MAX: 65,
    C_SOLE_MIN: 1500,
    C_STRATEGIA: "autoconsumo",
    C_SOGLIA: 0.05,
    C_TEMPO_MIN: 30,
    C_TOLL_RETE: 200,
    C_LIMITE: 3000,
    C_BASE: 300,
    C_FINESTRA: 10,
    C_PAUSA: 120,
    C_AI_AUTO: False,
    C_PARLA_CAMBIO: False,
    C_BARRA: True,
    C_SILENZIO_DA: "22:00:00",
    C_SILENZIO_A: "08:00:00",
}

# Sottinteso fino alla 0.4: chi aggiorna lo ritrova scritto nelle impostazioni
PRIMA_DELLA_0_5 = {C_ORE_CALDAIA: "sensor.ore_caldaia_accesa_oggi"}

WATT_CLIMA = 1000
WATT_ELETTRO = 1500
