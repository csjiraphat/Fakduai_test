---
trigger: always_on
description: How the agent works on this repo - scope, planning, testing, git and safety.
---

# Agent workflow

## Scope and truth
- REQUIREMENTS.md is the spec; AGENTS.md holds the agreed contract and layout.
  If a request conflicts with either, or is ambiguous, stop and ask. Do not guess.
- Build only what REQUIREMENTS.md asks for. No auth, no extra endpoints, no
  extra pages, no state-management or UI libraries beyond the agreed stack.
  Suggest extras in a sentence; never implement them unasked.
- Optimise for readability over cleverness: the owner must explain and edit
  this code live in an interview. Small functions, explicit names, short
  comments only where the *why* is not obvious.

## Working loop (per part: backend, frontend, tests, docker, docs)
1. Read the matching skill in `.agents/skills/` before starting the part.
2. Propose a short plan (files to touch, approach, open questions) and wait
   for approval before writing code.
3. Implement in small steps.
4. Verify: run the backend tests and/or `npm run type-check && npm run build`
   for the parts touched. Never claim "done" without showing the result. If a
   check cannot run (no Docker, no network), say so explicitly.
5. Finish with: what was built, how it works, why this approach was chosen,
   known limitations, and what the owner should be ready to explain.

## Dependencies
- Do not install or upgrade packages without approval. When approved, pin
  exact versions in `requirements.txt` / `package-lock.json`.

## Git
- Always work on a separate branch; never commit or work directly on `main`.
  Always ask permission before merging into `main`.
- Small commits, one logical change each, Conventional Commits style:
  `feat(backend): add status transition service`, `test: ...`, `chore(docker): ...`.
- Never commit `.env`, credentials, `node_modules/`, `.venv/`, `dist/`,
  `__pycache__/`. Check `git status` before every commit.
- Never run `git push`, `git push --force`, `git reset --hard`, `git clean`,
  history rewrites, or branch deletion without asking first.

## Safety
- Ask before any destructive command: deleting files/folders, dropping or
  truncating tables, `docker compose down -v`, `docker volume rm`, `prune`.
- Never print or hard-code real secrets. Defaults in `.env.example` and
  compose are local-only placeholders.
