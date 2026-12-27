---
repo: microsoft/playwright-cli
slot: page-capture
checked: 2026-12-27
---
# microsoft/playwright-cli

Good for: letting the agent open a browser game or page, press keys, take screenshots and record video.

## Before you start

- **Needs Node.js 20 or newer.**
- **A game is one picture to it.** A 3D or canvas game has no buttons it can read, so ask for screenshots and key presses.
- **Not a phone test.** It can't tell you how the game runs on a real phone. For frame-rate traces use the slot's pick, `ChromeDevTools/chrome-devtools-mcp`.

## Set up

1. Install it in the project:
   ```bash
   npm install --save-dev @playwright/cli
   npx playwright-cli --help
   ```
   Its README uses `npm install -g` instead, which is for the whole computer.
2. The scout copies its skill (`install.py --slot page-capture --use microsoft/playwright-cli`). Without the scout: `npx playwright-cli install --skills=claude`. Plain `--skills` writes to `.agents/skills`, for Codex and others.
3. If it finds no browser, run `npx playwright-cli install-browser chromium`.
4. Start your local server as usual.

## First prompt

```
Use playwright-cli to open my game at LOCAL ADDRESS in a visible window (--headed).
Play the first level for two minutes. Take a screenshot every 10 seconds and record a video.
List the three worst visual or control problems, with the screenshot for each. Fix nothing yet.
```

## Good to know

- Video: `video-start game.webm`, then `video-stop`. Other browsers: `open --browser=firefox` or `webkit`.
