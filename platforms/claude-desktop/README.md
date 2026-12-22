# Claude Desktop, claude.ai, and Cowork

Claude Desktop, claude.ai, and Cowork use the plugin saved to your Claude account. Claude Duet uses Claude account skills, memory, and connectors and supports plugins; install Humanise on the account first. Claude Code signed in to the same account can also sync account plugins.

## Recommended: add the repository marketplace

1. Open **Plugins** in the sidebar, or go to [claude.ai/customize/plugins](https://claude.ai/customize/plugins). If the sidebar still says **Customize**, open **Customize > Plugins**.
2. Select **Add > Add marketplace** and enter `withkeshav/humanise` or `https://github.com/withkeshav/humanise`.
3. Install **Humanise** from the marketplace.
4. Open the plugin page and check that it lists the `humanise` skill, the icon, and the current version.
5. Turn on **Sync automatically** for the marketplace if offered, or select **Check for updates** after a release. Automatic sync on GitHub uses a webhook and may ask for the Claude GitHub App and admin access to the repository.

The authored plugin includes the skill, the eleven specialist subagents for Cowork and Claude Code, plugin metadata, and the repository link. Chat loads the skill and skips agents by design.

## Manual plugin upload

Use `platforms/claude-desktop/humanise-plugin.zip` in this folder. The archive has one top-level `humanise/` folder with `.claude-plugin/plugin.json`, `.claude-plugin/icon.png`, `.mcp.json`, `hooks/hooks.json`, root `plugin.json`, `mcp.json`, `hooks.json`, `.cursor-plugin/plugin.json`, `.cursor-plugin/mcp.json`, `mcp/humanise_mcp.py`, `skills/humanise/`, the eleven `agents/*.md` subagents, `README.md`, and `LICENSE`.

1. Open **Plugins > Add > Upload plugin**.
2. Choose `humanise-plugin.zip`, upload it, and turn the plugin on.
3. To update, remove the old uploaded copy and upload the rebuilt ZIP. Uploaded copies have no GitHub source link, so they do not update automatically.

Do not upload the skill-only ZIP when you want the authored plugin. In observed Claude Desktop behaviour, a skill-only upload is converted into a plugin under **My Uploads** with minimal metadata, no root subagents, and no automatic updates. If an older Humanise copy is already listed under **My Uploads**, remove it before installing from the marketplace.

## Manual skill upload fallback

The portable skill ZIP is `dist/humanise.zip`. Upload it under **Plugins > Add > Upload plugin**, or under the older **Customize > Skills > Add > Upload skill**. In observed Claude Desktop behaviour, it is wrapped as a My Uploads converted plugin and places the skill at `skills/humanise/`. Use this only when the marketplace and plugin upload are unavailable. The 500-character `SKILL.md` description is kept as a safety margin for converted wrappers, not as a documented vendor limit.

Official docs checked 2026-12-21: https://claude.com/docs/plugins/overview , https://claude.com/docs/plugins/platform-support , https://claude.com/docs/skills/how-to
