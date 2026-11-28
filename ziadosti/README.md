# Žiadosti medzi členmi tímu

Systém na koordináciu medzi rolami bez zásahu do cudzích súborov.

## Pravidlá

- Každá žiadosť je **nový súbor** `ziadosti/<HHMM>-<od>-pre-<komu>-<kratky-nazov>.md`,
  napr. `1540-david-pre-tomas-nalez-v-api.md`. Mená: `david`, `patrik`, `tomas`, `martin`.
- **Stav** a **Odpoveď** mení LEN príjemca. Autor súbor po vytvorení už nemení.
- Hotové žiadosti sa nemažú — zostávajú ako história.

## Šablóna obsahu

```
# <krátky názov>
- Od: <Meno> · Pre: <Meno> · Čas: <HH:MM>
- Stav: 🆕 nová      (🆕 nová → 🔄 robím → ✅ hotové / ❌ nebude)
## Čo potrebujem
## Prečo
## Odpoveď (píše príjemca)
```

## Ako postupovať

- Na začiatku úlohy (po `git pull --rebase`) pozri `ziadosti/*-pre-<moje-meno>-*.md` so stavom 🆕 alebo 🔄.
- Cudzí súbor nemeň bez žiadosti — vytvor žiadosť pre jeho majiteľa.
- Po vybavení zmeň Stav na ✅ a napíš Odpoveď (čo a v ktorom commite).
- Commit správy: `[Meno] ziadost: pre Tomáša – …` alebo `[Meno] ziadost: ✅ hotové – …`.
