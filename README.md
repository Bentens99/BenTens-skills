# BenTens-skills

Claude Code skills I build and share. Each one installs as a plugin and updates when I push a new version.

## Install

In Claude Code, add the marketplace once:

```
/plugin marketplace add Bentens99/BenTens-skills
```

Then install the skills you want:

```
/plugin install distill@bentens-skills
/plugin install visualize@bentens-skills
/plugin install notebooklm-prep@bentens-skills
/plugin install gearbox@bentens-skills
```

From a terminal, the same works with `claude plugin marketplace add Bentens99/BenTens-skills` and `claude plugin install distill@bentens-skills`.

## Get updates automatically

Auto-update is off by default for marketplaces you add yourself. To turn it on, run `/plugin`, open Marketplaces, select `bentens-skills` and turn on auto-update. Claude Code then refreshes the skills after a session starts.

To update by hand instead:

```
/plugin marketplace update bentens-skills
```

## Skills

- **distill**: prints one paste-ready `/compact` block for the current session, so work continues after compaction with only the context it needs.
- **visualize**: turns a topic you are studying into a short Manim animation and learns from your feedback. The first run sets up its own Python environment (about 300MB). Run with `/visualize`.
- **notebooklm-prep**: converts files and folders into Markdown optimized for NotebookLM, with optional upload. Source: [Bentens99/notebooklm-prep](https://github.com/Bentens99/notebooklm-prep).
- **gearbox**: splits a plan into phases and runs each phase on the right model and effort level. Source: [Bentens99/the-gearbox](https://github.com/Bentens99/the-gearbox).

This repo is generated from my private skills repo. Changes made here directly are overwritten on the next publish.
