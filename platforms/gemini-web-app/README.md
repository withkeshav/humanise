# Gemini web app

This folder contains the exact file to upload to Gemini Apps on the web, Mac app, and mobile apps: `platforms/gemini-web-app/SKILL.md`.

Gemini does not import a GitHub URL or other link. Download this file and upload it.

## New install

1. Go to `https://gemini.google.com` and sign in.
2. Open **Customise > Skills**. If Customise is hidden, open **More** first.
3. Select **Create > Upload**.
4. Choose `platforms/gemini-web-app/SKILL.md` from this repository. The file must stay named `SKILL.md`.
5. Select **Open**, review the skill, and select **Upload** and then **Create**.

You can also select the repository folder `platforms/gemini-web-app/` or a ZIP that contains `SKILL.md` at its root if the picker asks for a folder or archive. Upload one skill at a time.

## Update the existing skill

1. Open **Customise > Skills**.
2. Open **humanise** under Installed.
3. Select **More** and then **Replace skill**.
4. Choose the new `platforms/gemini-web-app/SKILL.md` and select **Save**.

Gemini does not update a skill from GitHub. Repeat the replace step when a new Humanise release is published.

## Notes

The compact web edition keeps the core skill instructions, triage and meaning lock, integrity audit, submission checklist, voice profile template, a quick pattern guide with all 36 pattern titles and Tell lines, condensed specialist rules for all eleven domains, and the message layout and names appendix. Full pattern examples and specialist playbooks live in the repository skill. It has no scripts and no external files. Gemini's documented limits are 100 MB total, 100 files, a `SKILL.md` under 10 MB, a kebab-case name up to 64 characters, and a description up to 1,024 characters; this file is 117,830 bytes (about 118 KB decimal, roughly 18,574 whitespace tokens) and stays far below all of them. The menu uses the US spelling **Customize** in Google's documentation.

Confidentiality on web surfaces: uploading or pasting a draft sends it to Google and to the model provider. Do not upload privileged, unpublished, client, or personal drafts unless your client and provider terms allow it. A pasted `VOICE.md` profile is not stored by Humanise; keep private samples out of public shared chats and files.

Official docs checked 2026-12-21: https://support.google.com/gemini/answer/17094296 and https://support.google.com/gemini/answer/18977944
