let gameCopy = {};
let copyRequest;

function loadGameCopy() {
  copyRequest ??= api("/static/texty/hlasky.json")
    .then((data) => { gameCopy = data ?? {}; })
    .catch(() => { gameCopy = {}; });
  return copyRequest;
}

function pickCopy(value, fallback = "", values = {}) {
  const text = Array.isArray(value)
    ? value[Math.floor(Math.random() * value.length)]
    : value;
  return (typeof text === "string" && text ? text : fallback)
    .replace(/\{(\w+)\}/g, (placeholder, key) => values[key] ?? placeholder);
}

function localizeResult(v) {
  const resultContent = $("#vysledok-obsah");
  const resultCopy = gameCopy.vysledok;
  if (!resultCopy) return;
  const falseLeadCount = v.ty.falosne_stopy ?? 0;
  const rivalFalseLeadCount = v.super.falosne_stopy ?? 0;
  const won = v.spravne && (!v.super.spravne || v.ty.body > v.super.body);
  const leadKey = falseLeadCount ? "naletel" : "cisto";
  const headlineKey = v.spravne ? `ok_${leadKey}_${won ? "vyhral" : "prehral"}` : `zle_${leadKey}`;
  const verdict = resultContent.querySelector(".verdikt");
  const fallback = v.spravne ? gameCopy.primar?.spravne : gameCopy.primar?.zle;
  verdict.textContent = pickCopy(resultCopy.titulok?.[headlineKey], pickCopy(fallback, v.spravne ? "Correct diagnosis!" : "Incorrect diagnosis."));
  verdict.setAttribute("role", "heading");
  verdict.setAttribute("aria-level", "2");

  const comparison = resultCopy.porovnanie;
  const comparisonBlock = resultContent.querySelector(".pravda");
  if (comparison) {
    comparisonBlock.replaceChildren();
    const entries = [
      [comparison.sprievod_nadpis ?? "The companion claimed:", S.p.pacient.sprievod],
      [comparison.pravda_nadpis ?? "The evidence showed:", v.pravda],
    ];
    for (const [heading, text] of entries) {
      if (!text) continue;
      const line = document.createElement("p");
      const label = document.createElement("b");
      label.textContent = heading;
      line.append(label, ` ${text}`);
      comparisonBlock.append(line);
    }
    appendNote(comparisonBlock, pickCopy(comparison.spojka));
  }

  const falseLeadKey = falseLeadCount > 1 ? "naletel_viac" : falseLeadCount === 1 ? "naletel_raz"
    : v.spravne ? "nenaletel" : "nenaletel_ale_zle";
  const falseLead = resultContent.querySelector(".lez");
  appendNote(falseLead, pickCopy(resultCopy.falosna_stopa?.[falseLeadKey], "", { n: falseLeadCount }));
  if (falseLeadCount === 0 && rivalFalseLeadCount > 0) {
    appendNote(falseLead, pickCopy(resultCopy.falosna_stopa?.super_naletel, "", { n: rivalFalseLeadCount }));
  }
  const grade = resultContent.querySelector(".stlpec.ja .znamka");
  appendNote(grade, pickCopy(resultCopy.znamka?.[v.ty.znamka]));
}

function appendNote(element, text) {
  if (!text) return;
  const p = document.createElement("p");
  p.className = "game-note";
  p.textContent = text;
  element.after(p);
}

const ENGLISH_ROOM_LABELS = {
  ambulancia: "Patient Room",
  vysetrovna: "Examination Room",
  archiv: "Archive",
  zasadacka: "Conference Room",
  diagnoza: "Chief Physician",
  zapisnik: "Case Notebook",
};

function getRoomName(roomId) {
  const copyKey = roomId === "primar" ? "diagnoza" : roomId;
  return gameCopy.miestnosti?.[copyKey]?.nazov ?? ENGLISH_ROOM_LABELS[copyKey] ?? roomId;
}
