# Dexter 3.0 browser port

The TypeScript app uses PixiJS for scene rendering, HTML controls for the interface, and browser media playback. The original source folders are never needed at runtime. The 3.0 dialogue file is copied into src/dialogues.yml. Edit this copy, then rebuild. scripts/prepare.mjs maps WAV references to the OGG copies from main (2), checks asset paths and generates src/story.json.

## Run locally

Use Node 24 and npm. On a fresh checkout run `npm ci`, then `npm run dev`. This workspace also contains a local npm CLI for Windows systems without npm on PATH. Use `node package/bin/npm-cli.js run dev` here. Open the localhost URL printed by Vite. Opening index.html directly from disk will not work.

## Play

Use the arrows to go back and forward. Tap the dialogue or press Space to reveal the rest of the line, then repeat to advance. Select a response by tapping it or pressing 1–3. Escape toggles settings or skips the current video. The settings menu controls volume and returns to the main menu. Returning to the menu resets the playthrough when you start again.

## Build and verify

- `npm test` exercises all 6,561 paths and checks reverse navigation.
- `npm run build` validates the story, checks TypeScript and creates dist.
- `node scripts/browser.mjs` uses installed Chrome and a simulated SDK. It serves the dist files from Playwright directly. Set PREVIEW_URL to test an HTTP preview instead.
- `npm run preview` serves the production build on localhost.
- On Windows, run `tar.exe -a -cf Archives/Dexter-draft.zip -C dist assets audio_ogg bg_assets game_fonts hud_assets menu_assets pause_assets car_ending.mp4 credits.mp4 index.html` to create a draft archive.

## Yandex Games

The build requests /sdk.js on the platform and runs standalone on localhost. Each completed ending requests one fullscreen ad after the credits finish or are skipped. Opening credits from the menu never requests an ad. If no ad is available, the game returns to the menu. The current game is Russian-language and designed for landscape. Menu audio starts after interaction. Confirm distribution rights for the supplied media before publishing.
