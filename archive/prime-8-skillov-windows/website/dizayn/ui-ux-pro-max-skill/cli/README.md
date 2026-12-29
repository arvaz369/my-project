# uipro-cli

CLI to install UI/UX Pro Max skill for AI coding assistants.

## Installation

```powershell
npm.cmd install -g uipro-cli
```

## Usage

```powershell
# Install for specific AI assistant
uipro.cmd init --ai claude      # Claude Code
uipro.cmd init --ai cursor      # Cursor
uipro.cmd init --ai windsurf    # Windsurf
uipro.cmd init --ai antigravity # Antigravity
uipro.cmd init --ai copilot     # GitHub Copilot
uipro.cmd init --ai kiro        # Kiro
uipro.cmd init --ai codex       # Codex (Skills)
uipro.cmd init --ai roocode     # Roo Code
uipro.cmd init --ai qoder       # Qoder
uipro.cmd init --ai gemini      # Gemini CLI
uipro.cmd init --ai trae        # Trae
uipro.cmd init --ai opencode    # OpenCode
uipro.cmd init --ai continue    # Continue (Skills)
uipro.cmd init --ai all         # All assistants

# Options
uipro.cmd init --offline        # Skip GitHub download, use bundled assets only
uipro.cmd init --force          # Overwrite existing files

# Other commands
uipro.cmd versions              # List available versions
uipro.cmd update                # Update to latest version
```

## How It Works

By default, `uipro init` tries to download the latest release from GitHub to ensure you get the most up-to-date version. If the download fails (network error, rate limit), it automatically falls back to the bundled assets included in the CLI package.

Use `--offline` to skip the GitHub download and use bundled assets directly.

## Development

```powershell
# Install dependencies
bun install

# Run locally
bun run src/index.ts --help

# Build
bun run build

# Link for local testing
bun link
```

## License

CC-BY-NC-4.0
