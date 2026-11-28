---
name: odovzdanie
description: Uloženie a zdieľanie práce s tímom cez git v main (commit + sync). Použi vždy, keď je kus práce hotový, alebo keď používateľ povie „ulož“, „pošli“, „commit“, „sync“ alebo „odovzdaj“, a tiež pri konflikte po sync. Pre všetky roly.
---

# Odovzdanie práce (všetci pracujeme v main)

Tím nepoužíva vetvy ani Pull Requesty. Každý mení **len svoje súbory** (pozri `TIM.md`),
preto konflikty vznikajú zriedka. Ukladať treba **často, každých 20 až 30 minút**.

## Postup
1. `git status`: skontroluj, čo sa ide commitnúť. Nikdy `.env`, `.venv` ani veľké súbory.
   Ak sú medzi zmenami cudzie súbory (iná rola), upozorni používateľa a necommituj ich bez súhlasu.
2. Pred commitom skontroluj, či si nevybavil nejakú žiadosť zo `ziadosti/` (pozri `ziadosti/README.md`).
   Ak áno, zmeň jej Stav na ✅ a napíš Odpoveď (čo a v ktorom commite).
3. `python -m pytest`: testy musia prejsť. Ak neprejdú, oprav to pred commitom. Nikdy necommituj rozbitý main.
4. Commit so správou podľa formátu nižšie (časť **Commit správy**).
5. `git pull --rebase`, aby si mal najnovšiu prácu ostatných.
6. `python -m pytest` znova, lebo kód ostatných sa mohol zmeniť.
7. `git push`.

Vo VS Code to isté: Source Control → správa → **Commit** → **Sync Changes**.

## Nikdy
- `git push --force`, mazanie cudzích súborov, commit `vysledky/hraci.jsonl`, `.env`, `.venv`, `node_modules`.

## Commit správy (povinný formát)
Z histórie musí byť jasné, **kto, čo a prečo** zmenil, bez otvárania kódu.
```
[Meno] typ: čo sa zmenilo (max ~70 znakov, po slovensky)

- prečo / detail 1
- detail 2
```
**Typy:** `pridané` (nová vec) · `opravené` (chyba) · `upravené` (zmena existujúceho) · `grafika` · `texty` · `docs`
**Dobré príklady:**
- `[Tomáš] pridané: pohyb hráča WASD a kolízie so stenami na testovacej mape`
- `[Martin] grafika: mapa nemocnice v Tiled – chodba, ambulancia, vyšetrovňa`
- `[Patrik] pridané: pacient Bankový účet VIP klienta (falošná notifikácia)`
- `[Dávid] opravené: súper sa zacyklil, keď model vrátil neplatné id akcie`
**Zlé príklady (nepoužívať):** `update`, `fix`, `zmeny`, `asdf`, `wip`, `commit 3`, `final final2`
- Jeden commit = jedna logická zmena. Ak si spravil 2 rôzne veci, sprav 2 commity.
- Ak meníš rozhranie z `TIM.md`, napíš to do tela správy: `- POZOR: zmena API /api/tim, Tomáš musí upraviť volanie`.

## Konflikt
- Ak je konflikt v **tvojom** súbore, vyrieš ho.
- Ak je konflikt v **cudzom** súbore, NEprepisuj cudziu prácu. Ponechaj obe zmeny, ak sa dá, inak sa spýtaj používateľa, nech to rieši s autorom.
- Po vyriešení: `git add` → `git rebase --continue` → testy → `git push`.

## Zmena rozhrania
Ak tvoja zmena mení niečo z časti Rozhrania v `TIM.md` (formát prípadu, výstup agentov,
funkcie, eval), uprav `TIM.md` v tom istom commite a povedz používateľovi, komu to má oznámiť.
