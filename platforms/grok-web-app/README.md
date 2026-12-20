# Grok web app

This folder contains the exact single-file edition for Grok on the web, iOS, and Android: `platforms/grok-web-app/SKILL.md`.

## Install

1. Go to `https://grok.com` and sign in, or open the Grok app.
2. Open **Skills** (look under **Settings** or **Customise**; labels vary by build).
3. Choose **Upload** and select `platforms/grok-web-app/SKILL.md`.
4. If your build shows only **New Skill**, create a skill named `humanise`, copy the description from the file's YAML frontmatter into the description field, and paste the body of `SKILL.md` after the frontmatter into the instructions field. Save it.

The skill file inlines all references and all eleven specialist playbooks, so no other files are needed. In a new chat, ask for Humanise by name, for example: "Use the Humanise skill to edit this draft in my voice and audit its citations."

## Update

Grok web has no documented GitHub sync for personal skills. When a new Humanise release is published, edit the skill or replace it with the new `SKILL.md` from this folder, then start a new chat.

Official sources checked 2026-12-20: https://grok.com/news/grok-skills and https://docs.grok.com/build/agents-window/help/customization/skills
