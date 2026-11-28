---
name: odovzdanie
description: Saving and sharing work with the team via git on main (commit + sync). Use whenever a piece of work is done, or when the user says "save", "send", "commit", "sync" or "submit it", and also on a conflict after sync. For all roles.
---

# Submitting work (we all work on main)

The team doesn't use branches or Pull Requests. Everyone changes **only their own files** (see `TIM.md` / PLAN.md section 4),
so conflicts are rare. Save **often, every 20 to 30 minutes**.

## Steps
1. `git status`: check what's about to be committed. Never `.env`, `.venv`, or large files.
   If someone else's files (a different role) are among the changes, warn the user and don't commit them without consent.
2. Before committing, check whether you handled a request from `ziadosti/` (see `ziadosti/README.md`).
   If so, change its Status to ✅ and write the Answer (what, and in which commit).
3. `python -m pytest`: tests must pass. If they don't, fix it before committing. Never commit a broken main.
4. Commit with a message following the format below (**Commit messages** section).
5. `git pull --rebase`, to get everyone else's latest work.
6. `python -m pytest` again, since others' code may have changed.
7. `git push`.

Same thing in VS Code: Source Control -> message -> **Commit** -> **Sync Changes**.

## Never
- `git push --force`, deleting other people's files, committing `.env`, `.venv`, `node_modules`, `*.db`, or raw DDXPlus data (`data/ddxplus/raw/`).

## Commit messages (required format)
The history must make it clear **who changed what and why**, without opening the code.
```
[Name] type: what changed (max ~70 characters, in English)

- why / detail 1
- detail 2
```
**Types:** `added` (new thing) · `fixed` (bug) · `changed` (modified existing) · `art` · `text` · `docs`
**Good examples:**
- `[Tomas] added: login and register endpoints with hashed passwords`
- `[Martin] added: doctor page differential table with probability and match`
- `[Patrik] added: DDXPlus evidences with Slovak translations`
- `[David] fixed: information gain ignored the evidence hierarchy`
**Bad examples (don't use):** `update`, `fix`, `changes`, `asdf`, `wip`, `commit 3`, `final final2`
- One commit = one logical change. If you did 2 different things, make 2 commits.
- If you change a contract from PLAN.md section 5, say so in the message body: `- NOTE: /api/sessions changed, Martin must update the call`.

## Conflict
- If the conflict is in **your own** file, resolve it.
- If the conflict is in **someone else's** file, do NOT overwrite their work. Keep both changes if possible, otherwise ask the user to sort it out with the author.
- After resolving: `git add` -> `git rebase --continue` -> tests -> `git push`.

## Interface change
If your change modifies a contract from PLAN.md section 5 (data files, engine API, HTTP API), update PLAN.md
in the same commit, create a request in `ziadosti/` for whoever is affected, and tell the user.
