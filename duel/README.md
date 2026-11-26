# duel

Two ASCII knights walk in, ignite their laser swords and fight it out over twelve rounds of clashes and hits, to a looping chiptune soundtrack. The winner is decided at random, so every run ends differently.

![duel](preview.gif)

🔊 The music is half the fun: **[watch the full fight with sound](duel.mp4)**.

## Run

```sh
python duel.py
```

| Flag | Effect |
|---|---|
| `--inline` | Windows only: run in the current console instead of opening a new window. Use it when recording. |
| `--mute` | Skip audio generation and playback (also makes startup instant). |

`Ctrl+C` stops it at any time. Tweak `SPEED` at the top of the file to make it faster or slower.

## Requirements

- Python 3.8+, standard library only.
- Terminal with 256-color ANSI support, ideally maximized: the sprites scale with the window.
- Audio (optional — it runs silently if none is available):
  - **Windows:** built-in (`winmm`).
  - **macOS:** `afplay` (built-in).
  - **Linux:** `paplay` or `aplay`.

## How it works

- **Graphics:** an 8×9 character sprite per knight, mirrored for the opponent and scaled to the terminal size. Each frame is redrawn in full with ANSI escape codes; sparks are simple particles with gravity.
- **Audio:** all sounds (music, ignition, whoosh, clash, hit, fanfare) are synthesized sample by sample with square/saw/triangle oscillators and noise, written to temporary `.wav` files with the `wave` module and deleted on exit.
- **Windows:** by default the script relaunches itself in a new console window, so it gets a clean, full-size screen and stays open at the end until you press Enter.
