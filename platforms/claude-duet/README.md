# Claude Duet

Claude Duet runs on your Claude account. Memory, skills, and connectors set up in Claude are available there from the first message, and Claude Duet supports plugins. There is no separate Duet skill upload or local folder.

## Install

Install Humanise once on your Claude account from the main Claude Plugins page:

1. Open [claude.ai/customize/plugins](https://claude.ai/customize/plugins) or **Plugins** in Claude Desktop.
2. Select **Add > Add marketplace**, enter `withkeshav/humanise` or `https://github.com/withkeshav/humanise`, and install **Humanise**.
3. Or use the manual plugin upload in [platforms/claude-desktop/README.md](../claude-desktop/README.md) with `humanise-plugin.zip`.
4. Make sure the plugin is turned on for your account.

Open Claude Duet or go to `claude.ai/duet`. The Humanise plugin installed on the account should be available without another upload. Ask for Humanise by name in a task or thread.

## Update

Updates follow the Claude account plugin. With the repository marketplace and **Sync automatically** enabled, a new release updates on the account after the marketplace syncs. Otherwise select **Check for updates** in the Plugins marketplace settings. A manually uploaded plugin needs a fresh upload from `platforms/claude-desktop/humanise-plugin.zip`; uploading a skill-only ZIP produces a minimal My Uploads conversion in observed Claude Desktop behaviour, without automatic updates.

Official docs checked 2026-12-21: https://support.claude.com/en/articles/17631495-get-started-with-claude-duet
