# Malvo App

Minecraft launcher with a minimalist look, Microsoft accounts first and mods from Modrinth and CurseForge.
Built on the open-source Modrinth Theseus codebase (GPLv3); the mod catalog still uses Modrinth's API.

```powershell
pnpm install
pnpm app:dev
```

Releases and in-app updates come from GitHub Releases. Builds from branches named `malvo/**` are published
to the rolling pre-release `malvo-dev`, which the app reads when the Insider update channel is selected.
Signing needs the repository secrets `TAURI_SIGNING_PRIVATE_KEY` and `TAURI_SIGNING_PRIVATE_KEY_PASSWORD`.
