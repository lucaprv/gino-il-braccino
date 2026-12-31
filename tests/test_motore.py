from dataclasses import replace
import pytest
from custom_components.gino_il_braccino.motore import *

P = Parametri(caldaia_kw=12, limite_potenza=4500)
M = Misure(prezzo_energia=0.4, prezzo_gas_ora=1.5, fv=0, consumo_base=400, potenza_clima=2000,
           soc=None, esterna=7, obiettivo=20, minima_protetta=19.8)
T0 = 1_000_000.0
def vai(m, p=P, mem=None, t=T0): return decidi(m, p, mem or Memoria(), t)

def test_sole_e_batteria_piena():
    e = vai(replace(M, fv=3000, soc=95))
    assert e.decisione == CLIMATIZZATORI and e.costo_clima == 0
    assert e.costo_gas == pytest.approx(2 * 3.5 * 1.5 / 12)
def test_prelievo_rete():
    assert vai(M).decisione == TERMOSIFONI
def test_risparmio_puro_usa_la_rete_se_costa_meno():
    p = replace(P, solo_autoconsumo=False)
    assert vai(replace(M, prezzo_energia=0.2), p).decisione == CLIMATIZZATORI
    assert vai(replace(M, prezzo_energia=0.5), p).decisione == TERMOSIFONI
def test_lavatrice_mangia_il_sole():
    assert vai(replace(M, fv=3000, consumo_base=2800)).decisione == TERMOSIFONI
    assert vai(replace(M, fv=3000, consumo_base=2800, soc=95)).decisione == CLIMATIZZATORI
def test_batteria_al_minimo_e_riserva():
    e = vai(replace(M, soc=20)); assert e.da_batteria == 0 and e.decisione == TERMOSIFONI
    assert conti(replace(M, soc=30), P).costo_clima > conti(replace(M, soc=80), P).costo_clima
def test_energia_quadra():
    for fv in (0, 500, 2500, 6000):
        for soc in (None, 10, 50, 100):
            e = conti(replace(M, fv=fv, soc=soc), P)
            assert e.da_fv + e.da_batteria + e.da_rete == pytest.approx(2000)
            assert min(e.da_fv, e.da_batteria, e.da_rete) >= 0
def test_limite_contatore():
    e = vai(replace(M, consumo_base=3500, prezzo_energia=0.1), replace(P, solo_autoconsumo=False))
    assert e.decisione == TERMOSIFONI and "limite" in e.motivo
def test_tempo_minimo_e_limite_immediato():
    mem = Memoria(CLIMATIZZATORI, T0)
    assert vai(M, mem=mem, t=T0+600).decisione == CLIMATIZZATORI
    assert vai(M, mem=mem, t=T0+1801).decisione == TERMOSIFONI
    mem = Memoria(CLIMATIZZATORI, T0)
    assert vai(replace(M, consumo_base=5000), mem=mem, t=T0+60).decisione == TERMOSIFONI
def test_comfort():
    sole = replace(M, fv=5000, soc=95); mem = Memoria(CLIMATIZZATORI, T0)
    freddo = replace(sole, minima_protetta=18)
    assert vai(freddo, mem=mem, t=T0+600).decisione == CLIMATIZZATORI
    assert vai(freddo, mem=mem, t=T0+3601).decisione == TERMOSIFONI
    assert vai(replace(sole, minima_protetta=19), mem=mem, t=T0+9000).decisione == TERMOSIFONI
    assert vai(replace(sole, minima_protetta=19.8), mem=mem, t=T0+9100).decisione == CLIMATIZZATORI
def test_prezzi_mancanti_riposo_e_clima_assenti():
    assert "prezzi" in vai(replace(M, prezzo_gas_ora=None)).motivo
    assert vai(replace(M, esterna=22)).decisione == RIPOSO
    assert vai(replace(M, fv=5000, potenza_clima=0)).decisione == TERMOSIFONI
def test_motivo_dice_chi_costa_meno():
    e = vai(replace(M, prezzo_energia=0.2)); assert e.decisione == TERMOSIFONI and e.risparmio > 0
    assert e.motivo.startswith("I clima costerebbero meno") and "la tua regola" in e.motivo and "eglio" not in e.motivo
    e = vai(replace(M, prezzo_energia=0.6)); assert e.decisione == TERMOSIFONI and e.risparmio < 0
    assert e.motivo.startswith("Convengono i termosifoni") and "regola" not in e.motivo
