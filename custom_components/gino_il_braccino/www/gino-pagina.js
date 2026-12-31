// Niente await qui fuori: Home Assistant crea la pagina appena lo script è caricato, e
// l'elemento deve essere già registrato. I file vecchi si evitano con la versione nel percorso.
import { voce, disegnaGino, MOTO, num } from "./gino-voce.js";

const DOMINIO = "gino_il_braccino";
const ORA = 3600e3;
const GIORNO = 24 * ORA;
const esc = (s) =>
  String(s ?? "").replace(/[&<>"']/g, (c) => `&#${c.charCodeAt(0)};`);
const ore = (t) => new Date(t).toLocaleTimeString("it-IT", { hour: "2-digit", minute: "2-digit" });
const data = (t) => new Date(t).toLocaleDateString("it-IT", { day: "numeric", month: "short" });

const CSS = `
:host{display:block;color-scheme:light;min-height:100%;background:var(--primary-background-color);color:var(--primary-text-color);
 --carta:var(--ha-card-background,var(--card-background-color,#fff));--testo2:var(--secondary-text-color);
 --bordo:var(--divider-color);--luce:#257de0;--gas:#f47230;--sole:#f2a600;--secco:#c2408f;--fermo:#8b9096;
 font-family:var(--ha-font-family-body,Roboto,system-ui,sans-serif);font-size:16px;line-height:1.45}
:host([scuro]){color-scheme:dark;--luce:#338ced;--gas:#e76624;--sole:#d28e05;--secco:#cf559d}
*{box-sizing:border-box}
[hidden]{display:none!important}
header{display:flex;align-items:center;gap:4px;padding:8px 12px;border-bottom:1px solid var(--bordo)}
header h1{font-size:20px;font-weight:500;margin:0 auto 0 4px}
#acceso{display:flex;align-items:center;gap:8px;background:none;border:0;min-height:44px;margin-right:12px}
#acceso i{width:40px;height:24px;border-radius:12px;background:var(--fermo);position:relative;transition:background .2s}
#acceso i::after{content:"";position:absolute;top:3px;left:3px;width:18px;height:18px;border-radius:50%;background:#fff;transition:left .2s}
#acceso[aria-checked=true] i{background:var(--primary-color)}
#acceso[aria-checked=true] i::after{left:19px}
nav{display:flex;gap:4px;flex-wrap:wrap}
nav button{background:none;border:0;border-bottom:3px solid transparent;color:var(--testo2);padding:10px 12px;min-height:44px}
nav button[aria-selected=true]{color:var(--primary-text-color);border-color:var(--primary-color)}
main{max-width:1080px;margin:0 auto;padding:16px}
section[hidden]{display:none}
button,input,select{font:inherit;color:inherit}
button{cursor:pointer}
:focus-visible{outline:2px solid var(--primary-color);outline-offset:2px}
.gino{display:grid;grid-template-columns:180px 1fr;gap:24px;align-items:center;margin-bottom:20px}
.faccia svg{width:100%;display:block}
.titolo{font-size:26px;line-height:1.25;font-weight:500;margin:0 0 10px;text-wrap:balance}
.consigli{margin:0;padding:0;list-style:none;color:var(--testo2)}
.consigli li{padding:3px 0}
.finto{display:inline-block;border:1px dashed var(--testo2);border-radius:6px;padding:1px 8px;font-size:13px;color:var(--testo2)}
.carta{background:var(--carta);border:1px solid var(--bordo);border-radius:12px;padding:16px;margin-bottom:16px}
.carta h2{font-size:17px;font-weight:500;margin:0 0 4px}
.nota{color:var(--testo2);font-size:14px;margin:0 0 10px}
.numeri{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:16px}
.numeri span{display:block;color:var(--testo2);font-size:14px}
.numeri b{font-size:24px;font-weight:600}
.apparecchi{margin:0;padding:0;list-style:none}
.apparecchi li{display:grid;grid-template-columns:14px 1fr auto;column-gap:12px;align-items:center;padding:10px 0;border-top:1px solid var(--bordo)}
.apparecchi li:first-child{border-top:0}
.apparecchi i{width:12px;height:12px;border-radius:50%;border:2px solid var(--fermo)}
.apparecchi .on i{background:var(--c);border-color:var(--c)}
.apparecchi span{min-width:0;overflow-wrap:anywhere}
.apparecchi b{font-weight:400;color:var(--testo2);text-align:right}
.apparecchi .on b{font-weight:600;color:var(--primary-text-color)}
.apparecchi small{grid-column:2/4;color:var(--testo2);font-size:14px}
.riga{display:flex;gap:16px;flex-wrap:wrap;align-items:end}
.riga>*{flex:1 1 180px}
label{display:block;font-size:14px;color:var(--testo2)}
input:not([type=checkbox]):not([type=range]),select{width:100%;min-height:44px;padding:8px 10px;margin-top:4px;border:1px solid var(--bordo);border-radius:8px;background:var(--primary-background-color);color:var(--primary-text-color)}
select option{background:var(--carta);color:var(--primary-text-color)}
input[type=range]{width:100%;min-height:32px;accent-color:var(--primary-color)}
.modi{display:flex;border:1px solid var(--bordo);border-radius:10px;overflow:hidden;margin-top:4px}
.modi button{flex:1;background:none;border:0;min-height:44px;padding:8px}
.modi button[aria-pressed=true]{background:var(--primary-color);color:var(--text-primary-color,#fff)}
.fai{background:var(--primary-color);color:var(--text-primary-color,#fff);border:0;border-radius:8px;min-height:44px;padding:8px 18px}
.fai:disabled{opacity:.5}
.leg{display:flex;gap:16px;flex-wrap:wrap;font-size:14px;color:var(--testo2);margin:4px 0}
.leg i{display:inline-block;width:12px;height:12px;border-radius:3px;margin-right:6px;vertical-align:-1px}
.graf{position:relative}
.graf svg{display:block;width:100%;overflow:visible}
.graf text{fill:var(--testo2);font-size:12px}
.graf .val{fill:var(--primary-text-color)}
.tip{position:absolute;pointer-events:none;background:var(--carta);border:1px solid var(--bordo);border-radius:8px;padding:6px 10px;font-size:14px;box-shadow:0 2px 8px #0003;white-space:nowrap;top:0;z-index:2}
details{margin-top:8px;font-size:14px}
summary{cursor:pointer;color:var(--testo2);min-height:32px}
table{border-collapse:collapse;width:100%;font-variant-numeric:tabular-nums}
td,th{text-align:left;padding:4px 8px 4px 0;border-bottom:1px solid var(--bordo);font-weight:400}
.campi{display:grid;grid-template-columns:repeat(auto-fill,minmax(260px,1fr));gap:16px;margin:12px 0;align-items:start}
.campi small{display:block;margin-top:4px}
.spunta{display:flex;gap:10px;align-items:center;min-height:44px;color:var(--primary-text-color);font-size:16px}
.spunta input{width:20px;height:20px}
.esito{margin-left:12px;font-size:14px}
.gruppo{font-size:14px;font-weight:600;color:var(--testo2);margin:20px 4px 6px}
.gruppo:first-child{margin-top:4px}
.voci{padding:0;overflow:hidden;margin:0}
.voci button{display:grid;grid-template-columns:1fr auto;column-gap:12px;align-items:center;width:100%;min-height:64px;padding:10px 16px;background:none;border:0;border-top:1px solid var(--bordo);text-align:left}
.voci button:first-child{border-top:0}
.voci button:hover{background:var(--primary-background-color)}
.voci button:focus-visible{outline-offset:-2px}
.voci small{grid-column:1;color:var(--testo2);font-size:14px;overflow-wrap:anywhere}
.voci button::after{content:"";grid-column:2;grid-row:1/3;width:9px;height:9px;border:solid var(--testo2);border-width:2px 2px 0 0;transform:rotate(45deg)}
.voci .sospeso{color:var(--primary-text-color);font-weight:600}
.indietro{display:inline-flex;align-items:center;gap:10px;background:none;border:0;min-height:44px;padding:4px 8px 4px 4px;margin-bottom:8px;color:var(--primary-color)}
.indietro::before{content:"";width:9px;height:9px;border:solid;border-width:0 0 2px 2px;transform:rotate(45deg)}
.dettaglio{max-width:720px;margin-inline:auto}
.dettaglio h2{font-size:20px}
.dettaglio h3{font-size:16px;font-weight:600;margin:24px 0 0}
.avanzate{border-top:1px solid var(--bordo);margin-top:20px;font-size:inherit}
.avanzate summary{min-height:44px;padding-top:12px;color:var(--primary-text-color)}
.salva{position:sticky;bottom:0;background:var(--carta);margin:16px -16px -16px;padding:12px 16px;border-top:1px solid var(--bordo);border-radius:0 0 12px 12px}
.pill{display:inline-flex;align-items:center;border:1px solid var(--bordo);border-radius:16px;padding:0 4px 0 10px;margin:4px 6px 0 0;font-size:14px}
.pill button{background:none;border:0;min-width:32px;min-height:32px}
.pronte{display:flex;flex-wrap:wrap;gap:8px;margin-top:12px}
.pronte button{background:none;border:1px solid var(--bordo);border-radius:22px;min-height:44px;padding:6px 16px;text-align:left}
.risposta{margin:12px 0 0;padding-left:14px;border-left:3px solid var(--primary-color);white-space:pre-wrap}
.guida{max-width:74ch;margin-inline:auto;padding:8px 24px 24px}
.guida h2{font-size:26px;margin:16px 0 8px}
.guida h3{font-size:19px;font-weight:600;margin:28px 0 6px}
.guida p,.guida ul,.guida ol{margin:0 0 10px}
.guida li{margin:4px 0}
.guida .espressione{display:flex;gap:12px;align-items:center;margin-left:-24px}
.espressione svg{width:52px;flex:none}
.l{fill:none;stroke:#33211a;stroke-width:4;stroke-linecap:round}
.risposta:empty{display:none}
a{color:var(--primary-color)}
@media (max-width:600px){header{flex-wrap:wrap;padding-bottom:0}nav{width:100%;justify-content:space-between}nav button{padding:10px 6px}.gino{grid-template-columns:96px 1fr;gap:14px;align-items:start}.titolo{font-size:20px}main{padding:12px}}
`;

// Come sono raccolte le schede delle impostazioni. Quelle non elencate finiscono in "Altro".
const GRUPPI = [
  ["La casa", ["apparecchi", "comfort"]],
  ["Energia", ["fotovoltaico", "prezzi"]],
  ["Come decide Gino", ["regole", "estate"]],
  ["Voce", ["voce", "alexa"]],
  ["Pagina", ["consumi", "pagina"]],
];

// I campi dentro ogni scheda. Quelli non elencati si vedono in cima, così non ne sparisce nessuno.
const PARTI = {
  fotovoltaico: [
    ["Sensori", ["sensore_fv", "sensore_casa", "sensore_rete", "rete_invertita"]],
    ["Batteria", ["sensore_soc", "sensore_batteria", "batteria_invertita", "capacita_batteria", "soc_min", "riserva_clima"]],
  ],
  voce: [
    ["Intelligenza artificiale", ["ai_task", "commento_automatico"]],
    ["Domande sul tempo", ["meteo"]],
  ],
  estate: [
    ["Rinfrescare", ["temp_max_estate", "temp_estate", "notte_estate"]],
    ["Deumidificare", ["umidita_max"]],
  ],
  alexa: [
    ["Fare domande", ["echo_ascolto"]],
    ["Ricevere avvisi", ["echo_voce", "parla_da_solo", "silenzio_da", "silenzio_a"]],
  ],
};
const AVANZATI = new Set([
  "soc_piena", "scarica_max", "carica_max", "caldaia_kw", "cop_7", "cop_0", "attesa_comfort", "fuori_stagione",
  "tolleranza_rete", "risparmio_minimo", "tempo_minimo", "consumo_base", "finestra_media", "sole_minimo", "estate_da",
]);

// Resta in memoria tra un'apertura e l'altra, così la pagina si riempie subito
let ultimoStato = null;

class GinoPagina extends HTMLElement {
  constructor() {
    super();
    this.attachShadow({ mode: "open" });
    this._scheda = "adesso";
    this._luce = [];
    this._gas = [];
    // Se l'elemento è stato creato prima di essere registrato, le proprietà già impostate
    // nascondono i metodi qui sotto: vanno tolte e impostate di nuovo
    for (const k of ["narrow", "hass"]) {
      if (!Object.hasOwn(this, k)) continue;
      const v = this[k];
      delete this[k];
      this[k] = v;
    }
  }

  set hass(h) {
    const primo = !this._hass;
    this._hass = h;
    this.toggleAttribute("scuro", !!h.themes?.darkMode);
    const menu = this.shadowRoot.querySelector("ha-menu-button");
    if (menu) menu.hass = h;
    if (primo) this._avvia();
    else this._aggiorna();
  }

  set narrow(n) {
    this._narrow = n;
    const menu = this.shadowRoot.querySelector("ha-menu-button");
    if (menu) menu.narrow = n;
  }

  connectedCallback() {
    this._timer = setInterval(() => this._scheda === "grafici" && this._caricaGrafici(), 5 * 60e3);
    this._oss = new ResizeObserver(() => this._disegna?.());
    this._oss.observe(this);
    if (this._staccata) this._caricaTutto();
    this._staccata = false;
    this._indietro = (ev) => this._schede && this._apriScheda(ev.state?.ginoScheda ?? null);
    window.addEventListener("popstate", this._indietro);
  }

  disconnectedCallback() {
    this._staccata = true;
    clearInterval(this._timer);
    this._oss?.disconnect();
    window.removeEventListener("popstate", this._indietro);
  }

  $(s) {
    return this.shadowRoot.querySelector(s);
  }

  // ---------- struttura ----------

  _avvia() {
    this.shadowRoot.innerHTML = `<style>${CSS}${MOTO}</style>
<header><ha-menu-button></ha-menu-button><h1>Gino il Braccino</h1><button id="acceso" role="switch" disabled><span></span><i></i></button>
<nav role="tablist">${[["adesso", "Adesso"], ["grafici", "Grafici"], ["impostazioni", "Impostazioni"], ["guida", "Guida"]]
  .filter(([k]) => k !== "impostazioni" || this._hass.user?.is_admin)
  .map(([k, n]) => `<button role="tab" data-tab="${k}">${n}</button>`).join("")}</nav></header>
<main>
<p id="attesa" class="nota" hidden></p>
<section id="adesso" inert>
  <div class="gino"><div class="faccia">${disegnaGino("attento")}</div><div><span class="finto" id="finto" hidden>Dati del fotovoltaico simulati</span>
    <p class="titolo" aria-live="polite">Un attimo, faccio due conti…</p><ul class="consigli"></ul></div></div>
  <div class="carta"><h2>Cosa è acceso</h2><ul class="apparecchi" id="apparecchi"></ul></div>
  <div class="carta"><h2 id="t-costi">Un'ora di caldo, adesso</h2><p class="nota" id="nota-costi"></p><div class="numeri" id="costi"></div></div>
  <div class="carta"><h2>Sole, casa e batteria</h2><p class="nota" id="nota-casa"></p><div class="numeri" id="casa"></div></div>
  <div class="carta"><h2>Comandi</h2><div class="riga">
    <div><label>Modalità</label><div class="modi">${[["spento", "Spento"], ["consiglia", "Consiglia"], ["automatico", "Automatico"]]
      .map(([k, n]) => `<button data-modo="${k}">${n}</button>`).join("")}</div></div>
    <label>Stagione<select id="stagione"><option value="automatica">Automatica</option><option value="inverno">Inverno</option><option value="estate">Estate</option></select></label>
    <label id="l-obiettivo">Temperatura desiderata (°C)<input type="number" id="obiettivo" min="16" max="25" step="0.5"></label>
    <label>Prezzo energia (€/kWh)<input type="number" id="p-energia" min="0" step="0.001"></label>
    <label>Costo gas (€ per ora di caldaia)<input type="number" id="p-gas" min="0" step="0.01"></label>
  </div><p class="nota" id="nota-comandi" style="margin:10px 0 0"></p></div>
  <div class="carta"><h2>Fotovoltaico simulato</h2>
    <label class="spunta"><input type="checkbox" id="simula"> Usa valori finti per provare Gino</label>
    <p class="nota">Finché è acceso, Gino non comanda gli apparecchi.</p>
    <div class="riga" id="cursori">${[["sim_fv", "Produzione", 10000, 50], ["sim_casa", "Consumo casa", 10000, 50], ["sim_soc", "Batteria", 100, 1], ["sim_temperatura", "Temperatura in casa", 40, 0.5, 15], ["sim_umidita", "Umidità in casa", 100, 1, 20]]
      .map(([k, n, m, p, da = 0]) => `<label data-cursore="${k}">${n}: <b data-val="${k}"></b><input type="range" data-sim="${k}" min="${da}" max="${m}" step="${p}"></label>`).join("")}</div></div>
  <div class="carta"><h2>Chiedi a Gino</h2><div id="ai"></div></div>
</section>
<section id="grafici" hidden>
  <div class="carta"><h2>Elettricità prelevata, per giorno</h2><p class="nota" id="n-luce"></p><div class="graf" id="g-luce"></div></div>
  <div class="carta"><h2>Ore di caldaia accesa, per giorno</h2><p class="nota" id="n-gas"></p><div class="graf" id="g-gas"></div></div>
  <div class="carta"><h2>Costo di un'ora di caldo, ultime 24 ore</h2><p class="nota" id="n-costi"></p><div class="graf" id="g-costi"></div></div>
  <div class="carta"><h2>Le scelte di Gino, ultime 24 ore</h2><p class="nota" id="n-chi"></p><div class="graf" id="g-chi"></div></div>
  <div class="carta"><h2>Sole e consumo di casa, ultime 24 ore</h2><p class="nota" id="n-sole"></p><div class="graf" id="g-sole"></div></div>
</section>
<section id="impostazioni" hidden></section>
<section id="guida" class="carta guida" hidden></section>
</main>`;
    const menu = this.$("ha-menu-button");
    menu.hass = this._hass;
    menu.narrow = this._narrow;
    this.shadowRoot.querySelectorAll("[data-tab]").forEach((b) =>
      b.addEventListener("click", () => this._vai(b.dataset.tab))
    );
    this.shadowRoot.querySelectorAll("[data-modo]").forEach((b) =>
      b.addEventListener("click", () => this._servizio("select", "select_option", "modalita", { option: b.dataset.modo }))
    );
    this.$("#acceso").addEventListener("click", (ev) =>
      this._servizio("switch", ev.currentTarget.getAttribute("aria-checked") === "true" ? "turn_off" : "turn_on", "acceso")
    );
    this.$("#obiettivo").addEventListener("change", (e) => this._numero(this._s.entita.obiettivo, e.target));
    this.$("#stagione").addEventListener("change", (e) =>
      this._servizio("select", "select_option", "stagione", { option: e.target.value })
    );
    this.$("#p-energia").addEventListener("change", (e) => this._numero(this._s.prezzo_energia, e.target));
    this.$("#p-gas").addEventListener("change", (e) => this._numero(this._s.prezzo_gas, e.target));
    this.$("#simula").addEventListener("change", (e) =>
      this._servizio("switch", e.target.checked ? "turn_on" : "turn_off", "simula")
    );
    this.shadowRoot.querySelectorAll("[data-sim]").forEach((i) => {
      i.addEventListener("input", () => this._valoreSim(i.dataset.sim, i.value));
      i.addEventListener("change", () => this._numero(this._s.entita[i.dataset.sim], i));
    });
    this._vai(this._scheda);
    if (ultimoStato) this._usa(ultimoStato);
    this._caricaTutto();
  }

  async _caricaTutto() {
    try {
      ultimoStato = await this._hass.callWS({ type: `${DOMINIO}/stato` });
    } catch (e) {
      this.$("#attesa").hidden = false;
      this.$("#attesa").textContent = `Gino non risponde ancora (${e.message || e.code}). Riprovo tra poco.`;
      setTimeout(() => this.isConnected && this._caricaTutto(), 3000);
      return;
    }
    this.$("#attesa").hidden = true;
    this._usa(ultimoStato);
    if (this._scheda === "grafici") this._caricaGrafici();
    await this._caricaConsumi();
    this._firma = null;
    this._aggiorna();
  }

  /** Riempie la pagina con le entità di Gino. */
  _usa(stato) {
    const ridisegna = this._s?.ai !== stato.ai;
    this._s = stato;
    this._firma = null;
    this.$("#adesso").inert = this.$("#acceso").disabled = false;
    if (ridisegna) this._disegnaAi();
    this._aggiorna();
  }

  _vai(tab) {
    this._scheda = tab;
    this.shadowRoot.querySelectorAll("[data-tab]").forEach((b) => b.setAttribute("aria-selected", b.dataset.tab === tab));
    this.shadowRoot.querySelectorAll("section").forEach((s) => (s.hidden = s.id !== tab));
    if (tab === "grafici") this._caricaGrafici();
    if (tab === "impostazioni") this._caricaImpostazioni();
    if (tab === "guida") this._caricaGuida();
  }

  // ---------- comandi ----------

  async _chiama(dominio, servizio, dati) {
    try {
      await this._hass.callService(dominio, servizio, dati);
    } catch (e) {
      this._avviso(e.message);
    }
  }

  _avviso(testo) {
    this.dispatchEvent(new CustomEvent("hass-notification", { detail: { message: testo }, bubbles: true, composed: true }));
  }

  _servizio(dominio, servizio, chiave, dati = {}) {
    return this._chiama(dominio, servizio, { entity_id: this._s.entita[chiave], ...dati });
  }

  _numero(entita, campo) {
    const dominio = entita?.split(".")[0];
    if (!["number", "input_number"].includes(dominio) || campo.value === "") return;
    this._chiama(dominio, "set_value", { entity_id: entita, value: Number(campo.value) });
    campo.blur();
  }

  // ---------- scheda Adesso ----------

  _st(id) {
    return id ? this._hass.states[id] : undefined;
  }

  _n(id) {
    const v = parseFloat(this._st(id)?.state);
    return Number.isNaN(v) ? null : v;
  }

  _watt(id) {
    const v = this._n(id);
    return v === null ? null : v * (this._st(id).attributes.unit_of_measurement === "kW" ? 1000 : 1);
  }

  _dati() {
    const e = this._s.entita;
    const dec = this._st(e.decisione);
    const a = dec?.attributes || {};
    return {
      modalita: this._st(e.modalita)?.state,
      decisione: dec?.state,
      buio: !!a.buio,
      estate: a.stagione === "estate",
      stanze: a.stanze || [],
      haFv: !!a.fotovoltaico_simulato || !!this._s.fv,
      motivo: this._st(e.motivo)?.attributes.testo || "",
      simulato: !!a.fotovoltaico_simulato,
      comanda: !!a.comanda_gli_apparecchi,
      pausa: a.pausa_manuale_fino,
      avvisi: a.avvisi || [],
      attivi: a.elettrodomestici_in_funzione || [],
      a,
      // Quello che resta tolti i clima, se sono loro la scelta di adesso
      surplus: Math.max((this._n(e.surplus) || 0) - (dec?.state === "termosifoni" ? 0 : a.clima_dal_sole || 0), 0),
      autoconsumo: this._n(e.autoconsumo) || 0,
      costoClima: this._n(e.costo_clima),
      costoGas: this._n(e.costo_gas),
      risparmioOra: this._n(e.risparmio_ora),
      risparmioOggi: this._n(e.risparmio_oggi) || 0,
      risparmioTotale: this._n(e.risparmio_totale) || 0,
      prezzoEnergia: this._n(this._s.prezzo_energia),
      prezzoGas: this._n(this._s.prezzo_gas),
      oreCaldaiaOggi: this._n(this._s.ore_caldaia),
      luce: this._luce,
    };
  }

  _aggiorna() {
    if (!this._s) return;
    const e = this._s.entita;
    const viste = [...Object.values(e), this._s.prezzo_energia, this._s.prezzo_gas, this._s.ore_caldaia,
      this._s.termostato, ...this._s.clima, this._s.fv, this._s.casa,
      ...Object.values(this._s.potenze), ...this._s.elettrodomestici.map((x) => x.entita)];
    const firma = viste.map((id) => this._st(id)?.last_updated).join();
    if (firma === this._firma) return;
    this._firma = firma;
    const d = this._dati();
    if (!d.decisione || d.decisione === "unavailable") return;

    const v = voce(d);
    if (v.faccia !== this._faccia) {
      this._faccia = v.faccia;
      this.$(".faccia").innerHTML = disegnaGino(v.faccia);
    }
    this.$("#finto").hidden = !d.simulato;
    if (this.$(".titolo").textContent !== v.titolo) this.$(".titolo").textContent = v.titolo;
    this.$(".consigli").innerHTML = v.consigli.map((c) => `<li>${esc(c)}</li>`).join("");

    const tile = (n, val) => `<div><span>${esc(n)}</span><b>${esc(val)}</b></div>`;
    const aria = (t, u) =>
      [t != null && `${num(t, 1)} °C`, u != null && `${num(u, 0)}%`].filter(Boolean).join(" · ") || "–";
    const MODI = { cool: "rinfresca", dry: "deumidifica", off: "spento" };
    this.$("#t-costi").textContent = d.estate ? "L'aria nelle stanze" : "Un'ora di caldo, adesso";
    this.$("#nota-costi").textContent = d.estate
      ? `Temperatura e umidità vicino a ogni climatizzatore, e cosa ${d.comanda ? "sta facendo" : "farebbe"} Gino.${d.simulato ? " Sono i valori simulati." : ""}`
      : "Quanto costa lo stesso calore coi clima e col gas.";
    this.$("#costi").innerHTML = d.estate
      ? d.stanze.map((s) => tile(`${s.nome}: ${s.a_mano ? "comandato a mano" : MODI[s.modo] || "spento"}`, aria(s.temperatura, s.umidita))).join("") ||
        tile("Climatizzatori", "–")
      :
      tile("Coi climatizzatori", `${num(d.costoClima)} €`) +
      tile("Stesso calore a gas", `${num(d.costoGas)} €`) +
      tile("Risparmiati oggi", `${num(d.risparmioOggi)} €`) +
      tile("Risparmiati in tutto", `${num(d.risparmioTotale)} €`);

    const f = d.simulato ? " (finto)" : "";
    this.$("#apparecchi").innerHTML = this._apparecchi(d);
    this.$("#nota-casa").textContent = d.simulato
      ? "Produzione, consumo e batteria sono finti. Lo stato degli apparecchi qui sopra è vero."
      : d.haFv ? "" : "Collega i sensori del fotovoltaico nelle impostazioni per vedere produzione e consumo.";
    this.$("#casa").innerHTML =
      (!d.haFv && !this._s.casa && d.a.batteria == null ? tile("Sensori collegati", "Nessuno") : "") +
      (d.haFv ? tile(`Sole${f}`, `${num(d.a.produzione_fv, 0)} W`) : "") +
      (d.simulato || this._s.casa ? tile(`Casa senza clima${f}`, `${num(d.a.consumo_casa_senza_clima, 0)} W`) : "") +
      (d.a.batteria != null ? tile(`Batteria${f}`, `${num(d.a.batteria, 0)}%`) : "") +
      (d.a.batteria_utile_kWh != null
        ? tile("Batteria utile", `${num(d.a.batteria_utile_kWh, 1)} kWh`) +
          tile("Alla casa fino al sole", `${num(d.a.serve_alla_casa_kWh, 1)} kWh`)
        : "") +
      "";

    this.shadowRoot.querySelectorAll("[data-modo]").forEach((b) => b.setAttribute("aria-pressed", b.dataset.modo === d.modalita));
    const acceso = d.modalita !== "spento";
    this.$("#acceso").setAttribute("aria-checked", acceso);
    this.$("#acceso span").textContent = acceso ? "Acceso" : "Spento";
    this.$("#nota-comandi").textContent = d.comanda
      ? (d.estate ? "Gino sta comandando i climatizzatori. Quelli accesi a mano non li tocca." : "Gino sta comandando climatizzatori e termostato.")
      : d.pausa ? `Gino è in pausa fino alle ${ore(d.pausa)}, perché qualcosa è stato cambiato a mano.`
        : d.modalita === "automatico" && d.simulato ? "Automatico, ma col fotovoltaico simulato Gino non comanda nulla."
          : "Gino non sta comandando nulla.";
    const metti = (sel, id) => {
      const c = this.$(sel);
      if (this.shadowRoot.activeElement !== c) c.value = this._n(id) ?? "";
      c.disabled = !["number", "input_number"].includes(id?.split(".")[0]);
    };
    const ultimo = this.$("#ultimo");
    if (ultimo) ultimo.textContent = this._st(e.commento)?.attributes.testo || "";
    metti("#obiettivo", e.obiettivo);
    metti("#p-energia", this._s.prezzo_energia);
    metti("#p-gas", this._s.prezzo_gas);
    this.$("#simula").checked = d.simulato;
    this.$("#cursori").hidden = !d.simulato;
    const stagione = this.$("#stagione");
    if (this.shadowRoot.activeElement !== stagione) stagione.value = this._st(e.stagione)?.state ?? "automatica";
    stagione.options[0].textContent = stagione.value === "automatica" ? `Automatica (${d.estate ? "estate" : "inverno"})` : "Automatica";
    this.$("#l-obiettivo").hidden = d.estate;
    for (const k of ["sim_temperatura", "sim_umidita"]) this.$(`[data-cursore=${k}]`).hidden = !d.estate;
    this.shadowRoot.querySelectorAll("[data-sim]").forEach((i) => {
      if (this.shadowRoot.activeElement === i) return;
      i.value = this._n(e[i.dataset.sim]) ?? 0;
      this._valoreSim(i.dataset.sim, i.value);
    });
  }

  /** Una riga per caldaia, climatizzatori ed elettrodomestici, con lo stato vero. */
  _apparecchi(d) {
    const righe = [];
    const vivo = (id) => {
      const s = this._st(id);
      return s && !["unavailable", "unknown"].includes(s.state) ? s : null;
    };
    const gradi = (v) => (v != null ? `${num(v, 1)} °C` : null);
    const metti = (nome, stato, acceso, colore, ...note) => righe.push({ nome, stato, acceso, colore, nota: note.filter(Boolean).join(" · ") });

    const t = vivo(this._s.termostato);
    const at = t?.attributes || {};
    // Senza hvac_action non si sa se la fiamma è accesa: si dice solo che il termostato è attivo
    const brucia = t && at.hvac_action === "heating";
    metti("Caldaia", !t ? "Non risponde" : t.state === "off" ? "Spenta" : brucia ? "Accesa" : at.hvac_action ? "Ferma" : "Termostato attivo",
      brucia, "var(--gas)",
      gradi(at.current_temperature) && `In casa ${gradi(at.current_temperature)}`,
      t && t.state !== "off" && at.temperature != null && `richiesti ${gradi(at.temperature)}`,
      d.oreCaldaiaOggi !== null && `accesa ${num(d.oreCaldaiaOggi, 1)} ore oggi`);

    const MODI = { heat: "Riscalda", cool: "Rinfresca", dry: "Deumidifica", fan_only: "Ventila", auto: "Automatico", heat_cool: "Automatico", off: "Spento" };
    for (const id of this._s.clima) {
      const s = vivo(id);
      const a = s?.attributes || {};
      const acceso = !!s && s.state !== "off";
      const fermo = acceso && a.hvac_action === "idle";
      const w = this._watt(this._s.potenze[id]);
      metti(this._st(id)?.attributes.friendly_name || id, !s ? "Non risponde" : fermo ? `${MODI[s.state] || s.state}, in attesa` : MODI[s.state] || s.state,
        acceso, "var(--luce)",
        gradi(a.current_temperature), a.current_humidity != null && `umidità ${num(a.current_humidity, 0)}%`,
        acceso && a.temperature != null && s.state !== "dry" && s.state !== "fan_only" && `impostato a ${gradi(a.temperature)}`,
        acceso && w !== null && `${num(w, 0)} W`);
    }

    for (const x of this._s.elettrodomestici) {
      const s = vivo(x.entita);
      const w = ["W", "kW"].includes(s?.attributes.unit_of_measurement) ? this._watt(x.entita) : null;
      const acceso = !!s && (w !== null ? w > this._s.watt_acceso : this._s.stati_attivi.includes(s.state.toLowerCase()));
      metti(x.nome, !s ? "Non risponde" : acceso ? "In funzione" : "A riposo", acceso, "var(--secco)", acceso && w !== null && `${num(w, 0)} W`);
    }
    return righe.map((r) =>
      `<li class="${r.acceso ? "on" : ""}" style="--c:${r.colore}"><i></i><span>${esc(r.nome)}</span><b>${esc(r.stato)}</b>${r.nota ? `<small>${esc(r.nota)}</small>` : ""}</li>`
    ).join("");
  }

  _valoreSim(chiave, v) {
    this.$(`[data-val=${chiave}]`).textContent = chiave === "sim_temperatura" ? `${num(Number(v), 1)} °C` : `${num(Number(v), 0)} ${["sim_soc", "sim_umidita"].includes(chiave) ? "%" : "W"}`;
  }

  _disegnaAi() {
    const box = this.$("#ai");
    const nota = this._s.ai ? "" : `<p class="nota">Senza AI Gino risponde alle domande che conosce, come queste. Per domande libere scegli un agente in Impostazioni, alla voce Voce di Gino.</p>`;
    box.innerHTML = `${nota}<form class="riga"><label style="flex:4 1 260px">La tua domanda<input id="domanda" placeholder="Conviene fare la lavatrice adesso?"></label>
<button class="fai" style="flex:0 0 auto">Chiedi</button></form><div class="pronte">${["Come va?", "Come stai?", "Che tempo fa?", "Come posso risparmiare?", "Conviene fare la lavatrice adesso?", "Quanto ho consumato ieri?", "Quanto ho speso questo mese?", "Quanto costa scaldare adesso?", "Perché hai scelto così?", "Raccontami una battuta"].map((t) => `<button type="button">${t}</button>`).join("")}</div><p class="risposta" id="risposta" aria-live="polite"></p><p class="risposta" id="ultimo"></p>`;
    this.shadowRoot.querySelectorAll(".pronte button").forEach((b) =>
      b.addEventListener("click", () => {
        this.$("#domanda").value = b.textContent;
        this.$("#ai form").requestSubmit();
      })
    );
    this.$("#ai form").addEventListener("submit", async (ev) => {
      ev.preventDefault();
      const domanda = this.$("#domanda").value.trim() || "Come stanno andando i consumi in casa?";
      const b = this.$("#ai .fai");
      const r = this.$("#risposta");
      b.disabled = true;
      r.textContent = "Fammi fare due conti…";
      try {
        const x = await this._hass.callWS({
          type: "call_service", domain: DOMINIO, service: "chiedi",
          service_data: { domanda }, return_response: true,
        });
        r.textContent = x.response.risposta;
      } catch (e) {
        r.textContent = `Non riesco a rispondere: ${e.message}`;
      }
      b.disabled = false;
    });
  }

  // ---------- dati dei grafici ----------

  async _caricaConsumi() {
    const inizio = new Date();
    inizio.setHours(0, 0, 0, 0);
    inizio.setDate(inizio.getDate() - 13);
    let luce = this._s.statistica_elettricita;
    if (!luce) {
      try {
        const p = await this._hass.callWS({ type: "energy/get_prefs" });
        for (const s of p.energy_sources.filter((x) => x.type === "grid"))
          luce ||= s.stat_energy_from || s.flow_from?.[0]?.stat_energy_from;
      } catch { /* dashboard Energia non configurata */ }
    }
    this._idLuce = luce;
    const ids = [luce, this._s.ore_caldaia].filter(Boolean);
    let r = {};
    if (ids.length) {
      try {
        r = await this._hass.callWS({
          type: "recorder/statistics_during_period", start_time: inizio.toISOString(),
          statistic_ids: ids, period: "day", types: ["change", "state"], units: { energy: "kWh" },
        });
      } catch (e) {
        this._avviso(`Statistiche non disponibili: ${e.message}`);
      }
    }
    this._giorni = Array.from({ length: 14 }, (_, i) => {
      const g = new Date(inizio);
      g.setDate(g.getDate() + i);
      return g.getTime();
    });
    const mezzanotte = (t) => new Date(t).setHours(0, 0, 0, 0);
    const oggi = mezzanotte(Date.now());
    this._luce = (r[luce] || []).filter((x) => x.change != null).map((x) => ({ t: mezzanotte(x.start), v: x.change }));
    // Il contatore riparte da zero ogni notte: lo stato finale è il totale del giorno
    this._gas = (r[this._s.ore_caldaia] || [])
      .map((x) => ({ t: mezzanotte(x.start), v: Math.max(x.change || 0, x.state || 0) }))
      .filter((x) => x.t !== oggi);
    const adesso = this._n(this._s.ore_caldaia);
    if (adesso !== null) this._gas.push({ t: oggi, v: adesso });
  }

  async _caricaGrafici() {
    if (!this._s) return;
    const e = this._s.entita;
    const fine = Date.now();
    const inizio = fine - GIORNO;
    const ids = [e.costo_clima, e.costo_gas, e.decisione, e.simula, this._s.fv, this._s.casa].filter(Boolean);
    let st = {};
    try {
      [, st] = await Promise.all([
        this._caricaConsumi(),
        this._hass.callWS({
          type: "history/history_during_period", start_time: new Date(inizio).toISOString(),
          end_time: new Date(fine).toISOString(), entity_ids: ids, minimal_response: true, no_attributes: true,
          significant_changes_only: false,
        }),
      ]);
    } catch (x) {
      this._avviso(`Storico non disponibile: ${x.message}`);
    }
    this._storia = (id) => (st[id] || []).map((r) => ({ t: Math.max((r.lu ?? r.lc) * 1000, inizio), s: r.s }));
    this._finestra = [inizio, fine];
    this._disegna = () => this._scheda === "grafici" && this._disegnaGrafici();
    this._disegna();
  }

  _disegnaGrafici() {
    const e = this._s.entita;
    const pe = this._n(this._s.prezzo_energia);
    const pg = this._n(this._s.prezzo_gas);
    const [inizio, fine] = this._finestra;

    const ultima = this._luce.at(-1);
    this._testo("#n-luce", !this._idLuce
      ? "Manca la fonte: sceglila in Impostazioni, alla voce Consumi per i grafici."
      : ultima ? `Dati fino al ${data(ultima.t)}. I costi usano il prezzo di oggi, ${num(pe, 2)} €/kWh.` : "Nessun dato negli ultimi 14 giorni.");
    this._barre("#g-luce", this._luce, "var(--luce)", "kWh", pe);
    this._testo("#n-gas", !this._s.ore_caldaia
      ? "Manca il sensore: sceglilo in Impostazioni, alla voce Consumi per i grafici."
      : this._gas.length ? `Dati dal ${data(this._gas[0].t)}; oggi è ancora in corso. I costi usano il prezzo di oggi, ${num(pg, 2)} €/h.` : "Nessun dato.");
    this._barre("#g-gas", this._gas, "var(--gas)", "ore", pg);

    const numeri = (id, k = 1) => this._storia(id).map((r) => ({ t: r.t, v: parseFloat(r.s) * k })).map((r) => (Number.isNaN(r.v) ? { t: r.t, v: null } : r));
    const finto = this._storia(e.simula).some((r) => r.s === "on") ? " Contiene dati con fotovoltaico simulato." : "";
    this._testo("#n-costi", `Quanto costa lo stesso calore coi clima e a gas.${finto}`);
    this._linee("#g-costi", [
      { nome: "Climatizzatori", colore: "var(--luce)", punti: numeri(e.costo_clima) },
      { nome: "Gas", colore: "var(--gas)", punti: numeri(e.costo_gas) },
    ], "€/h", 2, inizio, fine);
    this._testo("#n-chi", `La scelta di Gino nel tempo.${finto}`);
    this._fascia("#g-chi", this._storia(e.decisione), inizio, fine);

    if (this._s.fv || this._s.casa) {
      const k = (id) => (this._st(id)?.attributes.unit_of_measurement === "kW" ? 1 : 0.001);
      this._testo("#n-sole", "Misure reali dei sensori collegati.");
      this._linee("#g-sole", [
        this._s.casa && { nome: "Consumo casa", colore: "var(--luce)", punti: numeri(this._s.casa, k(this._s.casa)) },
        this._s.fv && { nome: "Produzione", colore: "var(--sole)", punti: numeri(this._s.fv, k(this._s.fv)) },
      ].filter(Boolean), "kW", 1, inizio, fine);
    } else {
      this._testo("#n-sole", "Comparirà quando collegherai i sensori veri del fotovoltaico. I valori simulati non finiscono qui.");
      this.$("#g-sole").innerHTML = "";
    }
  }

  _testo(sel, t) {
    this.$(sel).textContent = t;
  }

  _scala(max) {
    const grezzo = (max || 1) / 4;
    const p = 10 ** Math.floor(Math.log10(grezzo));
    const passo = [1, 2, 2.5, 5, 10].map((k) => k * p).find((k) => k >= grezzo);
    const n = Math.max(1, Math.ceil((max || 1) / passo - 1e-9));
    return { tetto: passo * n, tacche: Array.from({ length: n + 1 }, (_, i) => i * passo), dec: passo >= 1 && passo % 1 === 0 ? 0 : passo >= 0.1 && Math.abs(passo * 10 - Math.round(passo * 10)) < 1e-9 ? 1 : 2 };
  }

  _suggerimento(box, W, trova) {
    const tip = document.createElement("div");
    tip.className = "tip";
    tip.hidden = true;
    box.append(tip);
    const svg = box.querySelector("svg");
    const muovi = (ev) => {
      const r = svg.getBoundingClientRect();
      const t = trova(ev.clientX - r.left);
      tip.hidden = !t;
      box.querySelector(".mirino")?.setAttribute("visibility", t ? "visible" : "hidden");
      if (!t) return;
      tip.innerHTML = t.html;
      tip.style.left = `${Math.min(Math.max(t.x - tip.offsetWidth / 2, 0), W - tip.offsetWidth)}px`;
      const m = box.querySelector(".mirino");
      if (m) { m.setAttribute("x1", t.x); m.setAttribute("x2", t.x); }
    };
    svg.addEventListener("pointermove", muovi);
    svg.addEventListener("pointerdown", muovi);
    svg.addEventListener("pointerleave", () => {
      tip.hidden = true;
      box.querySelector(".mirino")?.setAttribute("visibility", "hidden");
    });
  }

  _barre(sel, righe, colore, unita, prezzo) {
    const box = this.$(sel);
    if (!righe.length) return void (box.innerHTML = "");
    const W = box.clientWidth, H = 200, S = 36, B = 22, A = 18;
    const { tetto, tacche, dec } = this._scala(Math.max(...righe.map((r) => r.v)));
    const y = (v) => A + (H - A - B) * (1 - v / tetto);
    const passo = (W - S) / 14;
    const largo = Math.min(24, passo * 0.65);
    const x = (i) => S + passo * (i + 0.5);
    const per = new Map(righe.map((r) => [r.t, r.v]));
    const oggi = new Date().setHours(0, 0, 0, 0);
    const complete = righe.filter((r) => r.t !== oggi).map((r) => r.v);
    const media = complete.length > 2 ? complete.reduce((a, b) => a + b, 0) / complete.length : null;
    const ultimo = righe.at(-1).t;
    const salta = passo < 44 ? 2 : 1;
    let g = tacche.map((t) => `<line x1="${S}" x2="${W}" y1="${y(t)}" y2="${y(t)}" stroke="var(--bordo)"/><text x="${S - 6}" y="${y(t) + 4}" text-anchor="end">${num(t, dec)}</text>`).join("");
    this._giorni.forEach((t, i) => {
      if ((13 - i) % salta === 0) g += `<text x="${x(i)}" y="${H - 4}" text-anchor="middle">${data(t)}</text>`;
      const v = per.get(t);
      if (v === undefined) return;
      const alto = y(0) - y(v), r = Math.min(4, alto, largo / 2), x0 = x(i) - largo / 2;
      g += `<path d="M${x0} ${y(0)}v${-(alto - r)}q0 ${-r} ${r} ${-r}h${largo - 2 * r}q${r} 0 ${r} ${r}v${alto - r}z" fill="${colore}"${t === oggi ? ' opacity=".55"' : ""}/>`;
      if (t === ultimo) g += `<text class="val" x="${x(i)}" y="${y(v) - 5}" text-anchor="middle">${num(v, 1)}</text>`;
    });
    if (media) g += `<line x1="${S}" x2="${W}" y1="${y(media)}" y2="${y(media)}" stroke="var(--testo2)" stroke-width="1.5" stroke-dasharray="6 4"/>`;
    const euro = (v) => (prezzo ? ` · ${num(v * prezzo)} €` : "");
    box.innerHTML = `<svg height="${H}" viewBox="0 0 ${W} ${H}" role="img" aria-label="Valori per giorno, elencati nella tabella sotto">${g}</svg>
${media ? `<p class="nota" style="margin:4px 0 0">Linea tratteggiata: media di ${num(media, 1)} ${unita} al giorno${euro(media)}</p>` : ""}
<details><summary>Tabella</summary><table><tr><th>Giorno</th><th>${unita}</th><th>€</th></tr>${righe.map((r) => `<tr><td>${data(r.t)}</td><td>${num(r.v, 1)}</td><td>${prezzo ? num(r.v * prezzo) : "–"}</td></tr>`).join("")}</table></details>`;
    this._suggerimento(box, W, (px) => {
      const i = Math.floor((px - S) / passo);
      const v = per.get(this._giorni[i]);
      return v === undefined ? null : { x: x(i), html: `${data(this._giorni[i])}: <b>${num(v, 1)} ${unita}</b>${euro(v)}` };
    });
  }

  _asseOre(inizio, fine, x, H, W) {
    const passo = W < 520 ? 6 : 3;
    const t = new Date(inizio);
    t.setMinutes(0, 0, 0);
    let g = "";
    while (t.getTime() <= fine) {
      const px = x(t.getTime());
      if (t.getTime() >= inizio && t.getHours() % passo === 0 && px < W - 14)
        g += `<text x="${px}" y="${H - 4}" text-anchor="middle">${ore(t)}</text>`;
      t.setHours(t.getHours() + 1);
    }
    return g;
  }

  _linee(sel, serie, unita, dec, inizio, fine) {
    const box = this.$(sel);
    const tutti = serie.flatMap((s) => s.punti.map((p) => p.v).filter((v) => v !== null));
    if (!tutti.length) return void (box.innerHTML = `<p class="nota">Ancora nessun dato.</p>`);
    const W = box.clientWidth, H = 200, S = 40, B = 22, A = 10;
    const { tetto, tacche, dec: dt } = this._scala(Math.max(...tutti, 0));
    const y = (v) => A + (H - A - B) * (1 - Math.max(v, 0) / tetto);
    const x = (t) => S + ((W - S - 6) * (t - inizio)) / (fine - inizio);
    let g = tacche.map((t) => `<line x1="${S}" x2="${W}" y1="${y(t)}" y2="${y(t)}" stroke="var(--bordo)"/><text x="${S - 6}" y="${y(t) + 4}" text-anchor="end">${num(t, dt)}</text>`).join("");
    g += this._asseOre(inizio, fine, x, H, W);
    for (const s of serie) {
      let d = "", prima = null;
      for (const p of s.punti) {
        if (p.v !== null) d += prima === null ? `M${x(p.t)} ${y(p.v)}` : `H${x(p.t)}V${y(p.v)}`;
        else if (prima !== null) d += `H${x(p.t)}`;
        prima = p.v;
      }
      if (prima !== null) d += `H${x(fine)}`;
      g += `<path d="${d}" fill="none" stroke="${s.colore}" stroke-width="2" stroke-linejoin="round"/>`;
      if (prima !== null) g += `<circle cx="${x(fine)}" cy="${y(prima)}" r="4" fill="${s.colore}" stroke="var(--carta)" stroke-width="2"/>`;
    }
    g += `<line class="mirino" y1="${A}" y2="${H - B}" stroke="var(--testo2)" visibility="hidden"/>`;
    const vale = (s, t) => s.punti.findLast((p) => p.t <= t)?.v ?? null;
    const leg = serie.map((s) => `<span><i style="background:${s.colore}"></i>${esc(s.nome)}</span>`).join("");
    const passi = Array.from({ length: 25 }, (_, i) => inizio + i * ORA).filter((t) => t <= fine && serie.some((s) => vale(s, t) !== null));
    box.innerHTML = `${serie.length > 1 ? `<div class="leg">${leg}</div>` : ""}<svg height="${H}" viewBox="0 0 ${W} ${H}" role="img" aria-label="Andamento, elencato ora per ora nella tabella sotto">${g}</svg>
<p class="nota" style="margin:0">Valori in ${unita}</p>
<details><summary>Tabella</summary><table><tr><th>Ora</th>${serie.map((s) => `<th>${esc(s.nome)}</th>`).join("")}</tr>${passi.map((t) => `<tr><td>${ore(t)}</td>${serie.map((s) => `<td>${num(vale(s, t), dec)}</td>`).join("")}</tr>`).join("")}</table></details>`;
    this._suggerimento(box, W, (px) => {
      const t = inizio + ((px - S) / (W - S - 6)) * (fine - inizio);
      if (t < inizio || t > fine) return null;
      const r = serie.filter((s) => vale(s, t) !== null);
      return r.length ? { x: x(t), html: `${ore(t)}<br>${r.map((s) => `${esc(s.nome)}: <b>${num(vale(s, t), dec)} ${unita}</b>`).join("<br>")}` } : null;
    });
  }

  _fascia(sel, righe, inizio, fine) {
    const box = this.$(sel);
    const tipi = { climatizzatori: ["Climatizzatori", "var(--luce)"], termosifoni: ["Termosifoni", "var(--gas)"], riposo: ["Riposo", "var(--fermo)"], raffresca: ["Rinfresca", "var(--luce)"], deumidifica: ["Deumidifica", "var(--secco)"], attesa: ["Aspetta il sole", "var(--sole)"] };
    const blocchi = [];
    righe.forEach((r, i) => {
      const b = righe[i + 1]?.t ?? fine;
      if (!tipi[r.s] || b <= r.t) return;
      const u = blocchi.at(-1);
      if (u && u.s === r.s && u.b === r.t) u.b = b;
      else blocchi.push({ s: r.s, a: r.t, b });
    });
    if (!blocchi.length) return void (box.innerHTML = `<p class="nota">Ancora nessun dato.</p>`);
    const W = box.clientWidth, H = 54, S = 40;
    const x = (t) => S + ((W - S - 6) * (t - inizio)) / (fine - inizio);
    const g = blocchi.map((b) => `<rect x="${x(b.a)}" y="4" width="${Math.max(x(b.b) - x(b.a) - 2, 1)}" height="24" rx="4" fill="${tipi[b.s][1]}"/>`).join("") + this._asseOre(inizio, fine, x, H, W);
    const usati = [...new Set(blocchi.map((b) => b.s))];
    const dura = (b) => { const m = Math.round((b.b - b.a) / 60e3); return m < 60 ? `${m} min` : `${Math.floor(m / 60)} h ${m % 60} min`; };
    box.innerHTML = `<div class="leg">${usati.map((k) => `<span><i style="background:${tipi[k][1]}"></i>${tipi[k][0]}</span>`).join("")}</div>
<svg height="${H}" viewBox="0 0 ${W} ${H}" role="img" aria-label="Scelte nel tempo, elencate nella tabella sotto">${g}</svg>
<details><summary>Tabella</summary><table><tr><th>Dalle</th><th>Alle</th><th>Scelta</th></tr>${blocchi.map((b) => `<tr><td>${ore(b.a)}</td><td>${ore(b.b)}</td><td>${tipi[b.s][0]}</td></tr>`).join("")}</table></details>`;
    this._suggerimento(box, W, (px) => {
      const t = inizio + ((px - S) / (W - S - 6)) * (fine - inizio);
      const b = blocchi.find((k) => t >= k.a && t <= k.b);
      return b ? { x: px, html: `<b>${tipi[b.s][0]}</b><br>${ore(b.a)}–${ore(b.b)} · ${dura(b)}` } : null;
    });
  }

  // ---------- guida ----------

  async _caricaGuida() {
    const box = this.$("#guida");
    if (box.childElementCount) return;
    try {
      const r = await fetch(new URL("guida.md", import.meta.url));
      if (!r.ok) throw new Error(r.status);
      box.innerHTML = this._testoGuida(await r.text());
    } catch (e) {
      box.textContent = `Guida non disponibile (${e.message}).`;
    }
  }

  /** Il poco Markdown che serve alla guida: titoli, elenchi, grassetto. */
  _testoGuida(md) {
    const facce = { "Sorride": "felice", "Fa l'occhiolino": "furbo", "Attento": "attento", "Preoccupato": "preoccupato", "Dorme": "dorme" };
    const riga = (t) => esc(t).replace(/\*\*(.+?)\*\*/g, "<b>$1</b>");
    return md.replace(/\r/g, "").trim().split(/\n{2,}/).map((b) => {
      const titolo = b.match(/^(#+) (.*)$/);
      if (titolo) return `<h${titolo[1].length + 1}>${riga(titolo[2])}</h${titolo[1].length + 1}>`;
      const tipo = b.startsWith("- ") ? "ul" : /^1\. /.test(b) ? "ol" : null;
      if (!tipo) return `<p>${riga(b)}</p>`;
      return `<${tipo}>${b.split("\n").map((r) => {
        const t = r.replace(/^(- |\d+\. )/, "");
        const f = facce[t.match(/^\*\*(.+?)\*\*/)?.[1]];
        return f ? `<li class="espressione">${disegnaGino(f)}<span>${riga(t)}</span></li>` : `<li>${riga(t)}</li>`;
      }).join("")}</${tipo}>`;
    }).join("");
  }

  // ---------- impostazioni ----------

  async _caricaImpostazioni() {
    const box = this.$("#impostazioni");
    if (this._schede?.some((s) => s.el.dataset.sospeso)) return;
    let r;
    try {
      r = await this._hass.callWS({ type: `${DOMINIO}/impostazioni`, lingua: this._hass.language || "it" });
    } catch (e) {
      box.innerHTML = `<p class="nota">Impostazioni non disponibili: ${esc(e.message)}</p>`;
      return;
    }
    const nomi = { climatizzatore: "climatizzatore", elettrodomestico: "elettrodomestico" };
    const app = document.createElement("div");
    app.className = "carta";
    app.innerHTML = `<h2>Climatizzatori ed elettrodomestici</h2>
${r.apparecchi.length ? `<ul>${r.apparecchi.map((a) => `<li>${esc(a.titolo)} (${nomi[a.tipo] || esc(a.tipo)})</li>`).join("")}</ul>` : `<p class="nota">Non ne hai ancora aggiunti.</p>`}
<a href="/config/integrations/integration/${DOMINIO}">Aggiungi o modifica apparecchi</a>`;
    app.querySelector("a").addEventListener("click", (ev) => {
      ev.preventDefault();
      history.pushState(null, "", ev.target.getAttribute("href"));
      window.dispatchEvent(new CustomEvent("location-changed", { detail: { replace: false } }));
    });
    const schede = [
      { passo: "apparecchi", titolo: "Climatizzatori ed elettrodomestici", el: app, riassunto: () => r.apparecchi.map((a) => a.titolo).join(", ") || "Nessuno, aggiungili da qui" },
      ...r.schede.map((s) => ({ ...s, el: this._modulo(s), riassunto: () => this._riassunto(s) })),
    ];
    const altro = schede.map((s) => s.passo).filter((k) => !GRUPPI.some(([, v]) => v.includes(k)));

    box.innerHTML = `<div class="dettaglio" id="indice"></div>`;
    const indice = box.firstChild;
    for (const [nome, passi] of [...GRUPPI, ["Altro", altro]]) {
      const voci = passi.map((k) => schede.find((s) => s.passo === k)).filter(Boolean);
      if (!voci.length) continue;
      indice.insertAdjacentHTML("beforeend", `<h2 class="gruppo">${nome}</h2><div class="carta voci"></div>`);
      for (const s of voci) {
        s.voce = document.createElement("button");
        s.voce.innerHTML = `<span>${esc(s.titolo)}</span><small></small>`;
        s.voce.addEventListener("click", () => {
          // Il tasto indietro del telefono torna all'elenco invece di uscire dalla pagina
          history.pushState({ ...history.state, ginoScheda: s.passo }, "");
          this._apriScheda(s.passo);
        });
        indice.lastChild.append(s.voce);
        s.pagina = document.createElement("div");
        s.pagina.className = "dettaglio";
        s.pagina.hidden = true;
        s.pagina.innerHTML = `<button class="indietro">Tutte le impostazioni</button>`;
        s.pagina.firstChild.addEventListener("click", () =>
          history.state?.ginoScheda ? history.back() : this._apriScheda(null));
        s.pagina.append(s.el);
        box.append(s.pagina);
      }
    }
    this._schede = schede;
    this._apriScheda(null);
  }

  /** Mostra una sola scheda delle impostazioni, oppure l'elenco. */
  _apriScheda(passo) {
    const prima = this._schede.find((s) => !s.pagina.hidden);
    const ora = this._schede.find((s) => s.passo === passo);
    this.$("#indice").hidden = !!ora;
    for (const s of this._schede) {
      s.pagina.hidden = s !== ora;
      const sospeso = s.el.dataset.sospeso === "si";
      const nota = s.voce.querySelector("small");
      nota.textContent = sospeso ? "Modifiche non salvate" : s.riassunto();
      nota.classList.toggle("sospeso", sospeso);
    }
    if (ora) {
      this.$("#impostazioni").scrollIntoView({ block: "start" });
      ora.pagina.firstChild.focus({ preventScroll: true });
    } else if (prima) {
      prima.voce.scrollIntoView({ block: "center" });
      prima.voce.focus({ preventScroll: true });
    }
  }

  /** Una riga che dice com'è impostata la scheda, da leggere senza aprirla. */
  _riassunto(s) {
    const v = Object.fromEntries(s.campi.map((c) => [c.chiave, c.valore]));
    const nome = (id) => this._st(id)?.attributes.friendly_name || id;
    const quanti = (l) => (l || []).length;
    const echo = quanti(v.echo_ascolto) + quanti(v.echo_voce);
    const fv = ["sensore_fv", "sensore_casa", "sensore_rete", "sensore_soc", "sensore_batteria"].filter((k) => v[k]).length;
    return {
      fotovoltaico: () => (fv ? `${fv} sensori collegati su 5` : "Nessun sensore collegato"),
      prezzi: () => "Energia, gas e resa dei climatizzatori",
      comfort: () => (v.termostato ? nome(v.termostato) : "Termostato da scegliere"),
      regole: () => s.campi.find((c) => c.chiave === "strategia")?.scelte?.[v.strategia] || "",
      estate: () => `Rinfresca da ${num(v.temp_max_estate, 1)} °C, deumidifica dal ${num(v.umidita_max, 0)}%`,
      voce: () => (v.ai_task ? nome(v.ai_task) : "Nessun agente, Gino risponde da solo"),
      consumi: () => (v.statistica_elettricita && v.ore_caldaia ? "Fonti collegate" : "Fonti da completare"),
      alexa: () => (echo ? "Echo collegati" : "Nessun Echo scelto"),
      pagina: () => (v.nella_barra ? "Gino è nella barra laterale" : "Gino è nascosto dalla barra laterale"),
    }[s.passo]?.() ?? s.descrizione ?? "";
  }

  _candidati(c) {
    if (c.tipo === "statistic") return (this._stat || []).map((s) => [s.statistic_id, s.name || this._st(s.statistic_id)?.attributes.friendly_name || ""]);
    const lista = (v) => (v ? [].concat(v) : null);
    const filtri = lista(c.config.filter) || [c.config];
    return Object.values(this._hass.states)
      .filter((s) => filtri.some((f) =>
        (!f.domain || lista(f.domain).includes(s.entity_id.split(".")[0])) &&
        (!f.device_class || lista(f.device_class).includes(s.attributes.device_class))))
      .map((s) => [s.entity_id, s.attributes.friendly_name || ""])
      .sort((a, b) => a[1].localeCompare(b[1]));
  }

  _modulo(s) {
    const f = document.createElement("form");
    f.className = "carta";
    f.innerHTML = `<h2>${esc(s.titolo)}</h2>${s.descrizione ? `<p class="nota">${esc(s.descrizione)}</p>` : ""}
<div class="salva"><button class="fai">Salva</button><span class="esito" role="status"></span></div>`;
    const salva = f.querySelector(".salva");
    const spazio = (titolo) => {
      const d = document.createElement("div");
      d.innerHTML = `${titolo ? `<h3>${titolo}</h3>` : ""}<div class="campi"></div>`;
      salva.before(d);
      return d.lastChild;
    };
    const parti = (PARTI[s.passo] || []).map(([t, chiavi]) => ({ t, chiavi }));
    const noti = new Set(parti.flatMap((p) => p.chiavi));
    if (s.campi.some((c) => !noti.has(c.chiave) && !AVANZATI.has(c.chiave))) parti.unshift({ t: "" });
    parti.forEach((p) => (p.el = spazio(p.t)));
    const avanzate = document.createElement("details");
    avanzate.className = "avanzate";
    avanzate.innerHTML = `<summary>Impostazioni avanzate</summary><p class="nota">Vanno bene così per quasi tutti.</p><div class="campi"></div>`;
    if (s.campi.some((c) => AVANZATI.has(c.chiave))) salva.before(avanzate);
    const posto = (k) => (AVANZATI.has(k) ? avanzate.lastChild : (parti.find((p) => p.chiavi?.includes(k)) || parti[0]).el);
    // Un valore sbagliato dentro una parte chiusa bloccherebbe il salvataggio senza dire perché
    f.addEventListener("invalid", (ev) => { if (avanzate.contains(ev.target)) avanzate.open = true; }, true);
    const cambiato = () => { f.dataset.sospeso = "si"; f.querySelector(".esito").textContent = ""; };
    f.addEventListener("input", cambiato);
    const leggi = {};
    for (const c of s.campi) {
      const el = document.createElement("div");
      const aiuto = c.aiuto ? `<small class="nota">${esc(c.aiuto)}</small>` : "";
      if (c.tipo === "boolean") {
        el.innerHTML = `<label class="spunta"><input type="checkbox" ${c.valore ? "checked" : ""}>${esc(c.nome)}</label>${aiuto}`;
        leggi[c.chiave] = () => el.querySelector("input").checked;
      } else if (c.tipo === "select") {
        el.innerHTML = `<label>${esc(c.nome)}<select>${Object.entries(c.scelte).map(([k, n]) => `<option value="${esc(k)}" ${k === c.valore ? "selected" : ""}>${esc(n)}</option>`).join("")}</select></label>${aiuto}`;
        leggi[c.chiave] = () => el.querySelector("select").value;
      } else if (c.tipo === "time") {
        el.innerHTML = `<label>${esc(c.nome)}<input type="time" required value="${esc(String(c.valore).slice(0, 5))}"></label>${aiuto}`;
        leggi[c.chiave] = () => `${el.querySelector("input").value}:00`;
      } else if (c.tipo === "number") {
        const u = c.config.unit_of_measurement;
        el.innerHTML = `<label>${esc(c.nome)}${u ? ` (${esc(u)})` : ""}<input type="number" required min="${c.config.min}" max="${c.config.max}" step="${c.config.step}" value="${esc(c.valore)}"></label>${aiuto}`;
        leggi[c.chiave] = () => Number(el.querySelector("input").value);
      } else {
        const id = `lista-${c.chiave}`;
        const multi = c.config.multiple;
        const scelti = multi ? [...(c.valore || [])] : null;
        el.innerHTML = `<label>${esc(c.nome)}<input list="${id}" autocomplete="off" ${c.obbligatorio && !multi ? "required" : ""} value="${multi ? "" : esc(c.valore)}" placeholder="${multi ? "Aggiungi…" : "Nessuno"}"></label><datalist id="${id}"></datalist><small class="nota nome"></small><div class="pillole"></div>${aiuto}`;
        const campo = el.querySelector("input");
        const nome = (v) => this._st(v)?.attributes.friendly_name || v;
        const mostra = () => {
          if (!multi) return void (el.querySelector(".nome").textContent = campo.value && nome(campo.value) !== campo.value ? nome(campo.value) : "");
          const p = el.querySelector(".pillole");
          p.innerHTML = "";
          scelti.forEach((v, i) => {
            const x = document.createElement("span");
            x.className = "pill";
            x.innerHTML = `${esc(nome(v))}<button type="button" aria-label="Togli ${esc(nome(v))}">×</button>`;
            x.querySelector("button").addEventListener("click", () => { scelti.splice(i, 1); cambiato(); mostra(); });
            p.append(x);
          });
        };
        campo.addEventListener("focus", async () => {
          if (c.tipo === "statistic") this._stat ||= await this._hass.callWS({ type: "recorder/list_statistic_ids", statistic_type: "sum" });
          el.querySelector("datalist").innerHTML = this._candidati(c).map(([v, n]) => `<option value="${esc(v)}">${esc(n)}</option>`).join("");
        });
        campo.addEventListener("change", () => {
          if (multi && this._st(campo.value) && !scelti.includes(campo.value)) { scelti.push(campo.value); campo.value = ""; }
          mostra();
        });
        mostra();
        leggi[c.chiave] = () => (multi ? (scelti.length ? scelti : undefined) : campo.value.trim() || undefined);
      }
      posto(c.chiave).append(el);
    }
    f.addEventListener("submit", async (ev) => {
      ev.preventDefault();
      const esito = f.querySelector(".esito");
      const b = f.querySelector(".fai");
      const dati = {};
      for (const [k, g] of Object.entries(leggi)) if (g() !== undefined) dati[k] = g();
      b.disabled = true;
      esito.textContent = "Salvo…";
      try {
        await this._hass.callWS({ type: `${DOMINIO}/salva`, passo: s.passo, dati, lingua: this._hass.language || "it" });
        esito.textContent = "Salvato";
        s.campi.forEach((c) => (c.valore = dati[c.chiave]));
        delete f.dataset.sospeso;
        setTimeout(() => this._ricaricaStato(), 1500);
      } catch (e) {
        esito.textContent = e.message;
      }
      b.disabled = false;
    });
    return f;
  }

  async _ricaricaStato() {
    try {
      this._s = await this._hass.callWS({ type: `${DOMINIO}/stato` });
      this._firma = null;
      this._disegnaAi();
      this._aggiorna();
    } catch {
      setTimeout(() => this.isConnected && this._ricaricaStato(), 2000);
    }
  }
}

if (!customElements.get("gino-pagina")) customElements.define("gino-pagina", GinoPagina);
