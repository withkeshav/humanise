# Grok web app

This folder contains the exact single-file edition for Grok on the web, iOS, and Android: `platforms/grok-web-app/SKILL.md`.

## Install

1. Go to `https://grok.com` and sign in, or open the Grok app.
2. Open **Skills** (look under **Settings** or **Customise**; labels vary by build and no official web help page documents the exact menu).
3. Choose **Upload** and select `platforms/grok-web-app/SKILL.md`.
4. If your build shows only **New Skill**, create a skill named `humanise`, copy the description from the file's YAML frontmatter into the description field, and paste the body of `SKILL.md` after the frontmatter into the instructions field. Save it.

The compact web edition keeps the core skill instructions, triage and meaning lock, integrity audit, submission checklist, voice profile template, a quick pattern guide with all 36 pattern titles and Tell lines, condensed specialist rules for all eleven domains, and the message layout and names appendix. Full pattern examples and specialist playbooks live in the repository skill. No other files are needed for upload. In a new chat, ask for Humanise by name, for example: "Use the Humanise skill to edit this draft in my voice and audit its citations."

Confidentiality on web surfaces: uploading or pasting a draft sends it to xAI and the model provider. Do not upload privileged, unpublished, client, or personal drafts unless your client and provider terms allow it. A pasted `VOICE.md` profile is not stored by Humanise; keep private samples out of public shared chats and files.

## Update

Grok web has no documented GitHub sync for personal skills. When a new Humanise release is published, edit the skill or replace it with the new `SKILL.md` from this folder, then start a new chat.

Official sources checked 2026-12-21: https://grok.com/news/grok-skills. The Grok web menu labels are not documented on a public help page; the Grok Build Agents Window docs at https://docs.grok.com/build/agents-window/help/customization/skills cover a different surface.
