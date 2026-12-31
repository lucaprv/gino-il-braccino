// Cosa dice Gino e che faccia fa. Solo testo e numeri: nessun accesso alla pagina.

export const num = (v, dec = 2) =>
  v === null || v === undefined || Number.isNaN(v)
    ? "–"
    : Number(v).toLocaleString("it-IT", { minimumFractionDigits: dec, maximumFractionDigits: dec });

const media = (v) => (v.length ? v.reduce((a, b) => a + b, 0) / v.length : null);

/** Confronta un giorno con la media dei giorni precedenti. */
export function confronto(giorni) {
  if (giorni.length < 4) return null;
  const ultimo = giorni[giorni.length - 1];
  const m = media(giorni.slice(0, -1).map((g) => g.v));
  return m ? { ultimo, media: m, scarto: (100 * (ultimo.v - m)) / m } : null;
}

/**
 * d: { haFv, modalita, decisione, estate, buio, costoClima, costoGas, motivo, simulato, comanda, pausa, avvisi[], attivi[],
 *      surplus, autoconsumo, risparmioOra, risparmioOggi,
 *      prezzoEnergia, prezzoGas, oreCaldaiaOggi, luce[{t,v}] in kWh }
 */
export function voce(d) {
  const consigli = [];
  let faccia = "attento";
  let titolo;

  if (d.modalita === "spento") {
    faccia = "dorme";
    titolo = "Sono spento. Quando vuoi risparmiare, riaccendimi.";
  } else if (d.decisione === "raffresca") {
    faccia = d.autoconsumo >= 80 ? "felice" : "furbo";
    titolo = d.buio && d.autoconsumo >= 80
      ? "Un po' di fresco con la batteria che avanza."
      : d.autoconsumo >= 80
        ? "Un po' di fresco ce lo offre il sole."
        : "Ancora un po' di fresco, poi aspetto che torni il sole.";
  } else if (d.decisione === "deumidifica") {
    faccia = d.autoconsumo >= 80 ? "felice" : "furbo";
    titolo = d.buio && d.autoconsumo >= 80
      ? "Via un po' di umidità, con la batteria che avanza."
      : d.autoconsumo >= 80
        ? "Via un po' di umidità: paga il sole."
        : "Ancora un po' di aria asciutta, poi aspetto che torni il sole.";
  } else if (d.decisione === "attesa") {
    titolo = "Un po' di fresco servirebbe, ma aspetto che il sole basti.";
  } else if (d.decisione === "riposo" && d.estate) {
    faccia = "dorme";
    titolo = "In casa si sta bene così: clima spenti e portafoglio chiuso.";
  } else if (d.decisione === "riposo") {
    faccia = "dorme";
    titolo = "Fuori si sta bene: non serve scaldare. Il risparmio migliore che ci sia.";
  } else if (d.decisione === "climatizzatori") {
    const nostra = d.autoconsumo >= 80;
    faccia = nostra ? "felice" : "furbo";
    titolo =
      nostra && d.buio
        ? "Scalda coi clima: la batteria basta anche per loro."
        : nostra
        ? "Scalda coi clima: l'energia è roba nostra e il gas resta chiuso."
        : "Scalda coi clima: adesso costano meno del gas.";
  } else {
    // Se i clima costano meno, a scegliere i termosifoni è una regola e non il prezzo
    titolo =
      d.costoClima != null && d.costoGas != null && d.costoClima < d.costoGas
        ? "Per ora vado di termosifoni, anche se i clima costerebbero meno."
        : "Meglio i termosifoni, per ora.";
  }
  if (d.simulato && d.modalita !== "spento") titolo = `Facciamo finta che ci sia il fotovoltaico. ${titolo}`;

  if (d.motivo && d.modalita !== "spento" && (d.estate || d.decisione !== "riposo")) consigli.push(d.motivo);
  if (d.pausa) consigli.push("Hai cambiato qualcosa a mano: per un po' non tocco nulla.");
  if (d.avvisi?.length) {
    if (faccia !== "dorme") faccia = "preoccupato";
    consigli.push(`Controlla: ${d.avvisi.join("; ")}.`);
  }

  if (d.oreCaldaiaOggi !== null && d.oreCaldaiaOggi !== undefined && d.prezzoGas && !(d.estate && d.oreCaldaiaOggi < 0.05)) {
    const euro = d.oreCaldaiaOggi * d.prezzoGas;
    consigli.push(
      d.oreCaldaiaOggi < 0.05
        ? "Oggi la caldaia non si è quasi accesa. Così mi piace."
        : `Oggi la caldaia è rimasta accesa ${num(d.oreCaldaiaOggi, 1)} ore: finora hai speso ${num(euro)} € di gas.`
    );
  }

  const c = confronto(d.luce || []);
  if (c) {
    const giorno = new Date(c.ultimo.t).toLocaleDateString("it-IT", { day: "numeric", month: "long" });
    const euro = d.prezzoEnergia ? ` (${num(c.ultimo.v * d.prezzoEnergia)} €)` : "";
    const p = Math.round(Math.abs(c.scarto));
    const giudizio =
      p < 5
        ? "in linea con la media"
        : c.scarto > 0
          ? `${p}% più della media. Vediamo cosa è rimasto acceso`
          : `${p}% meno della media. Bravi`;
    if (c.scarto > 20 && faccia === "attento") faccia = "preoccupato";
    consigli.push(`Elettricità del ${giorno}: ${num(c.ultimo.v, 1)} kWh${euro}, ${giudizio}.`);
  }

  if (d.attivi?.length) {
    const nomi = d.attivi.join(" e ");
    consigli.push(
      d.surplus > 300
        ? `In funzione: ${nomi}. Buon momento, c'è sole che avanza${d.simulato ? " (simulato)" : ""}.`
        : `In funzione: ${nomi}.${d.haFv ? " La prossima volta, se puoi, aspetta il sole." : ""}`
    );
  } else if (d.surplus > 1000 && !d.simulato) {
    consigli.push(`Avanzano ${num(d.surplus, 0)} W di sole: è il momento giusto per una lavatrice.`);
  }

  if (d.risparmioOggi > 0.005) consigli.push(`Oggi ti ho fatto risparmiare circa ${num(d.risparmioOggi)} €.`);
  if (d.modalita === "consiglia" && !d.simulato)
    consigli.push("Per ora consiglio soltanto. In Automatico accendo e spengo io.");
  return { faccia, titolo, consigli };
}

const pupilla = (x, y = 63) => `<circle cx="${x}" cy="${y}" r="4" fill="#33211a"/>`;
const OCCHI = {
  furbo: `<g class="palpebre">${pupilla(48)}</g><g class="aperto">${pupilla(72)}</g><path d="M66 63h13" class="l chiuso"/>`,
  felice: '<path d="M42 64q6-8 12 0M66 64q6-8 12 0" class="l ridono"/>',
  attento: `<g class="palpebre"><g class="sguardo">${pupilla(48)}${pupilla(72)}</g></g>`,
  preoccupato:
    `<g class="palpebre"><g class="sguardo">${pupilla(48, 65)}${pupilla(72, 65)}</g></g><path d="M41 59l11-3M79 59l-11-3" class="l ciglia" stroke-width="3"/><path class="goccia" d="M88 56q5 7 0 9-5-2 0-9z" fill="#8fd0f5"/>`,
  dorme: '<path d="M42 63q6 5 12 0M66 63q6 5 12 0" class="l"/>',
};
// Attorno alla testa. La moneta si vede solo quando si muove
const CONTORNO = {
  felice: '<g class="moneta"><circle cx="105" cy="92" r="9" fill="#ffd54a" stroke="#c98d00" stroke-width="2"/><text x="105" y="96" text-anchor="middle" font-size="12" font-weight="700" fill="#8a5a00">€</text></g>',
  dorme: '<text class="z z1" x="96" y="30" font-size="16" font-weight="700" fill="#fff">z</text><text class="z z2" x="105" y="19" font-size="11" font-weight="700" fill="#fff">z</text>',
};
const BOCCA = {
  furbo: "M53 91q7 5 14 0",
  felice: "M50 89q10 11 20 0",
  attento: "M54 92h12",
  preoccupato: "M53 94q7-6 14 0",
  dorme: "M57 92h6",
};
export const DESCRIZIONE = {
  furbo: "Gino fa l'occhiolino",
  felice: "Gino sorride",
  attento: "Gino è attento",
  preoccupato: "Gino è preoccupato",
  dorme: "Gino dorme",
};

/**
 * I movimenti di ogni faccia. Solo transform e opacity, che il telefono anima senza fatica.
 * Senza animazioni il disegno resta quello fermo.
 */
export const MOTO = `
.aperto,.moneta{opacity:0}
@media (prefers-reduced-motion:no-preference){
.gino-svg{animation:arriva .45s ease-out}
.gino-svg *{transform-box:view-box}
.palpebre{transform-origin:60px 63px;animation:batti 5s infinite}
.testa{transform-origin:60px 104px}
.baffi{transform-origin:60px 80px}
.bocca{transform-origin:60px 92px}
.g-felice .testa{animation:dondola 2.4s ease-in-out infinite}
.g-felice .baffi{animation:baffi 1.2s ease-in-out infinite}
.g-felice .euro{animation:brilla 2.4s ease-in-out infinite}
.g-felice .moneta{transform-origin:105px 92px;animation:moneta 4.8s ease-out infinite}
.g-furbo .testa{animation:ammicca 4s ease-in-out infinite}
.g-furbo .aperto{animation:aperto 4s infinite}
.g-furbo .chiuso{animation:chiuso 4s infinite}
.g-furbo .baffi{animation:baffo 4s ease-in-out infinite}
.g-attento .sguardo{animation:guarda 7s ease-in-out infinite}
.g-attento .testa{animation:segue 7s ease-in-out infinite}
.g-preoccupato .testa{animation:trema 3.5s ease-in-out infinite}
.g-preoccupato .sguardo{animation:guarda 3.5s ease-in-out infinite}
.g-preoccupato .ciglia{animation:ciglia 3.5s ease-in-out infinite}
.g-preoccupato .goccia{animation:goccia 2.8s ease-in infinite}
.g-preoccupato .bocca{animation:freme .7s ease-in-out infinite}
.g-dorme .testa{animation:respira 4.5s ease-in-out infinite}
.g-dorme .bocca{animation:russa 4.5s ease-in-out infinite}
.g-dorme .z{animation:sale 4.5s ease-out infinite}
.g-dorme .z2{animation-delay:1.1s}
}
@keyframes arriva{0%{transform:scale(.9)}60%{transform:scale(1.04)}100%{transform:none}}
@keyframes batti{0%,95%,100%{transform:none}97%{transform:scaleY(.1)}}
@keyframes dondola{0%,100%{transform:rotate(-3deg)}25%,75%{transform:translateY(-2px)}50%{transform:rotate(3deg)}}
@keyframes baffi{0%,100%{transform:rotate(-3deg)}50%{transform:rotate(3deg)}}
@keyframes brilla{0%,100%{opacity:1}50%{opacity:.55}}
@keyframes moneta{0%{opacity:0;transform:translateY(14px)}10%{opacity:1}35%{opacity:1;transform:translateY(-34px) scaleX(1)}42%{transform:translateY(-36px) scaleX(.15)}49%{opacity:1;transform:translateY(-36px) scaleX(1)}62%,100%{opacity:0;transform:translateY(-46px)}}
@keyframes ammicca{0%,45%,85%,100%{transform:none}55%,75%{transform:rotate(5deg)}}
@keyframes aperto{0%,48%{opacity:1}50%,80%{opacity:0}82%,100%{opacity:1}}
@keyframes chiuso{0%,48%{opacity:0}50%,80%{opacity:1}82%,100%{opacity:0}}
@keyframes baffo{0%,48%,82%,100%{transform:none}58%,72%{transform:rotate(-7deg)}}
@keyframes guarda{0%,12%,88%,100%{transform:none}22%,42%{transform:translateX(-4px)}56%,78%{transform:translateX(4px)}}
@keyframes segue{0%,12%,88%,100%{transform:none}24%,42%{transform:rotate(-2deg)}58%,78%{transform:rotate(2deg)}}
@keyframes trema{0%,60%,100%{transform:none}66%,78%{transform:translateX(-1.5px)}72%,84%{transform:translateX(1.5px)}}
@keyframes ciglia{0%,55%,100%{transform:none}65%,85%{transform:translateY(-3px)}}
@keyframes goccia{0%{opacity:0;transform:translateY(-6px)}20%{opacity:1;transform:none}75%{opacity:1;transform:translateY(22px)}90%,100%{opacity:0;transform:translateY(28px)}}
@keyframes freme{0%,100%{transform:none}50%{transform:scaleX(.88)}}
@keyframes respira{0%,100%{transform:none}45%{transform:scale(1.015,1.035)}}
@keyframes russa{0%,100%{transform:none}45%{transform:scaleX(1.5)}}
@keyframes sale{0%{opacity:0;transform:translate(-8px,12px)}25%{opacity:1}65%{opacity:1;transform:none}100%{opacity:0;transform:translate(4px,-8px)}}
`;

export function disegnaGino(faccia) {
  return `<svg viewBox="0 0 120 120" class="gino-svg g-${faccia}" role="img" aria-label="${DESCRIZIONE[faccia]}">
<rect width="120" height="120" rx="26" fill="#f08a24"/>
<g class="testa"><circle cx="29" cy="66" r="8" fill="#e8a57e"/><circle cx="91" cy="66" r="8" fill="#e8a57e"/>
<rect x="30" y="36" width="60" height="68" rx="28" fill="#f7c6a3"/>
<path d="M26 48q2-30 34-30t34 30z" fill="#1d5c43"/><rect x="22" y="44" width="76" height="9" rx="4.5" fill="#143f2e"/>
<path class="euro" d="M67.5 24.5a9 9 0 1 0 0 14M50 29.3h13M50 33.7h12" fill="none" stroke="#ffd54a" stroke-width="3.2" stroke-linecap="round"/>
${OCCHI[faccia]}
<ellipse cx="60" cy="73" rx="7" ry="6" fill="#e8a57e"/>
<path class="baffi" d="M60 80q-10-6-20 5 12 5 20 0 8 5 20 0-10-11-20-5z" fill="#5a3422"/>
<path class="bocca" d="${BOCCA[faccia]}" fill="none" stroke="#8a4b35" stroke-width="3" stroke-linecap="round"/></g>
${CONTORNO[faccia] || ""}
</svg>`;
}
