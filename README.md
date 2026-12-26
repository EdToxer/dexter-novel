# Dexter 3.0 browser port

The TypeScript app uses PixiJS for scene rendering, HTML controls for the interface, and browser media playback. The original source folders are never needed at runtime. The 3.0 dialogue file is copied into src/dialogues.yml. Edit this copy, then rebuild. scripts/prepare.mjs maps WAV references to the OGG copies from main (2), checks asset paths and generates src/story.json.

## Run locally

Use Node 24 and npm. On a fresh checkout run `npm ci`, then `npm run dev`. Open the localhost URL printed by Vite. Opening index.html directly from disk will not work.

## Play

Use the arrows to go back and forward. Tap the dialogue or press Space to reveal the rest of the line, then repeat to advance. Select a response by tapping it or pressing 1вЂ“3. Escape toggles settings or skips the current video. The settings menu controls volume and returns to the main menu. Returning to the menu resets the playthrough when you start again.

## Build and verify

- `npm test` exercises all 6,561 paths and checks reverse navigation.
- `npm run build` validates the story, checks TypeScript and creates dist.
- `node scripts/browser.mjs` runs the production build inside a Chrome iframe at a nested path. It checks the menu, audio, mobile layouts, choices and all three endings. Install Chrome first.

## itch.io upload

Build with `npm run build`. Zip the contents of `dist` so that `index.html` is at the archive root. On Windows run this from the project directory:

```powershell
tar.exe -a -cf dexter-itch.zip -C dist index.html assets audio_ogg bg_assets game_fonts hud_assets menu_assets pause_assets car_ending.mp4 credits.mp4
```

Choose HTML on itch.io and mark the ZIP for browser play. Use a 960 × 540 embed or fullscreen launch. The game is in Russian and scales to fit the available space. Audio starts after interaction. All endings return to the menu after the credits finish or are skipped.
