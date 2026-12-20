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

The single file inlines the full pattern catalogue, integrity audit, submission checklist, voice profile template, triage protocol, and all eleven specialist playbooks. It has no scripts and no external files. Gemini's limits are 100 MB total, 100 files, and a `SKILL.md` under 10 MB; this file is far below all three. The `name` is kebab-case and the description is under 1,024 characters.

Official docs checked 2026-12-20: https://support.google.com/gemini/answer/17094296 and https://support.google.com/gemini/answer/18977944
