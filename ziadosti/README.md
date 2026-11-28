# Requests between team members

A system for coordinating between roles without touching someone else's files.

## Rules

- Each request is a **new file** `ziadosti/<HHMM>-<from>-pre-<to>-<short-name>.md`,
  e.g. `1540-david-pre-tomas-nalez-v-api.md`. Names: `david`, `patrik`, `tomas`, `martin`.
- **Status** and **Answer** are changed ONLY by the recipient. The author never edits the file after creating it.
- Done requests are not deleted - they stay as history.

## Content template

```
# <short title>
- From: <Name> · To: <Name> · Time: <HH:MM>
- Status: 🆕 new      (🆕 new -> 🔄 working on it -> ✅ done / ❌ won't do)
## What I need
## Why
## Answer (written by the recipient)
```

## How to proceed

- At the start of a task (after `git pull --rebase`), check `ziadosti/*-pre-<my-name>-*.md` with status 🆕 or 🔄.
- Don't change someone else's file without a request - create one for its owner instead.
- Once handled, change Status to ✅ and write the Answer (what, and in which commit).
- Commit messages: `[Name] request: for Tomas - ...` or `[Name] request: done - ...`.
