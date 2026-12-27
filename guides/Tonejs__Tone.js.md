---
repo: Tonejs/Tone.js
slot: web-audio
checked: 2026-12-27
---
# Tonejs/Tone.js

Good for: music that changes with the action, loops that stay in time, and simple sound effects without audio files.

## Before you start

- **Sound needs a tap first.** Browsers block audio until the user taps or presses a key, so call `await Tone.start()` inside that event.
- **Version:** the last stable release is 15.1.22 (April 2025). Work goes on in the `next` versions; stay on stable for a product.

## Set up

1. Install it:
   ```bash
   npm install tone
   ```
2. Start the audio in the first click or key handler: `await Tone.start()`.
3. Keep one clock: schedule loops on `Tone.getTransport()` and change layers on the next bar.

## First prompt

```
Add a drum loop with Tone.js that has three levels: calm, fight and boss.
Move between levels on the beat. Add a mute button, and start sound only after the first tap.
```

## Good to know

- Only playing finished files? You don't need it: three.js's `PositionalAudio` or plain Web Audio is enough.
- Test on a real phone. Many synth voices at once can crackle there.
