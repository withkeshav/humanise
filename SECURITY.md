# Security policy

## Supported versions

Security fixes are made on the latest release on the `main` branch.

## Reporting a vulnerability

Please report security problems privately. On this repository's GitHub page, open the **Security** tab and use **Report a vulnerability**. Do not open a public issue for a vulnerability, and do not include secrets or private drafts in a public issue.

Include what you found, how to reproduce it, and what an attacker could do. You can expect an acknowledgement within a reasonable time. This is a volunteer project, so fixes are best effort.

## Scope

- `skills/humanise/scripts/lint.py` and `scripts/install.py` use only the Python standard library and make no network requests.
- The skill contains no credentials, analytics, or telemetry.
- Uploaded skills run inside third-party AI tools. Report problems with those tools to their vendors.
- Never put passwords, API keys, or confidential text in a skill, issue, draft attachment, or pull request.
