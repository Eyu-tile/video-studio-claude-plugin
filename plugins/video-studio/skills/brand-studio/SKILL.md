---
name: brand-studio
description: Run video work per brand, with every new ad in a session of its own. Use when someone sets up a brand or client ("new brand", "add a client", "set up Acme"), starts a new ad or task for a brand ("new ad for Acme", "new task", "start an ad from this brief", "next ad"), asks what ads are running for a brand ("show the board", "what's open for Acme"), or wants to go back to an ad ("open AC0003", "continue the spring sale ad").
---

# Brands and their ads

One folder per brand, one task code per ad, one session per ad. The person should never have to set any of
this up by hand.

## Set up a brand
`vs brand new "<Brand>" [--prefix AC]` makes `$VS_BRANDS/<Brand>/` (default `~/VideoStudio/<Brand>/`): a
video-studio workspace, `AGENTS.md` and `CLAUDE.md` with the brand's working rules (every Claude Code or Codex
session opened there reads them), and task history. Then:
1. Fill in `video-studio/style/brand.md` with the person: colours, fonts, caption style, voice, words to avoid,
   claims rules, logo files. Ask; don't invent brand facts.
2. Bring in their assets: `vs add <files|folders|links> --library` for logos, fonts and music used everywhere.
3. Optional: learn their footage library (`/library-learning`).

## A new ad: always its own session
When the person asks for a new ad or task (in any session, including one already working on another ad):
1. Get the brief: what the ad is for, length, format, hooks, offer, deadline. A sentence is enough to start;
   the new session asks the rest.
2. Run `vs brand job "<Brand>" "<brief>"` (or `--brief <file>`; inside the brand's folder the brand can be `.`).
   It creates the task code (AC0003), the project, `brief.md`, a kickoff prompt, and opens a NEW session on it:
   a new terminal window or tab (or tmux), running Claude Code or Codex (`--host`) in the brand folder. That
   session starts on the brief and stops at the approval gates.
3. Tell the person the code, where the session opened, and `vs brand jobs` for the board. Do NOT start working
   on the new ad in the current session: it belongs to its own.

Where no terminal can be opened (a cloud or remote session), `vs brand job ... --open cloud` prepares the task and
prints the kickoff prompt. If you can start sessions yourself (a create-session tool), start one with that prompt
in the brand's repository; otherwise give the person the printed command to run on their machine.

## Board and returning
- `vs brand jobs [<Brand>]`: every ad with its status, last version, open feedback and its host.
- `vs brand open <CODE>`: reopens that ad's own session (Claude Code resumes the exact conversation; Codex opens
  its session picker in the brand folder).
- Inside an ad's session, `vs task resume <CODE>` is always the first step; deliveries go through
  `vs task deliver`, feedback through `vs task feedback`.

## Rules
- One ad, one session, one task code. Never mix two ads' work in one session.
- The brand's `style/brand.md` and `vs lessons brief --brand "<Brand>"` come before any plan.
- A new brand starts with an empty guide: ask for it, never fill it with guesses.
