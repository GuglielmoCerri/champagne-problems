# champagne problems

> Tiny terminal animations. Zero dependencies. Completely useless, hopefully beautiful.

Each piece is **one file** that runs with nothing but the language's standard library.
Copy it, run it, enjoy it. No `pip install`, no assets, no build step — even the music is synthesized from scratch at startup.

## Gallery

| | Piece | Run it |
|---|---|---|
| <img src="duel/preview.gif" width="320" alt="duel"> | **[duel](duel/)** — two knights, two laser swords, a chiptune soundtrack, one winner (picked at random). [🔊 with sound](duel/duel.mp4) | `python duel/duel.py` |

<!-- Add new pieces here: preview GIF · name + one line · command -->

## Requirements

- A terminal with **256-color** ANSI support (Windows Terminal, iTerm2, most Linux terminals).
- A big window. Animations scale to the terminal size: the bigger, the better.
- Per-piece requirements (language version, audio player) are listed in each piece's README.

## House rules

1. **One piece = one file.** Everything it needs lives inside it.
2. **Standard library only.** If it needs `pip install`, it doesn't belong here.
3. **Same piece, other languages** go in a subfolder of the piece (e.g. `duel/c/`), never in a separate tree.
4. **Every piece ships a preview** (`preview.gif`) so it can be seen without running it.

## Layout

```
champagne-problems/
├── README.md        ← this gallery
├── LICENSE
└── <piece>/
    ├── README.md    ← what it is, how to run it, flags, requirements
    ├── <piece>.py
    ├── preview.gif
    └── c/           ← optional port
```

## License

[MIT](LICENSE)
