# Ethan's Great Dungeon

A fast, retro-styled arena platformer made with **pure Python and Pygame**.

Dodge accelerating fireballs, hop between floating platforms, grab gems and
shields, and survive as long as you can. Your best score, best survival time
and lifetime gem count are saved between sessions.

---

## Features

- **Delta-time movement** - the game runs at the same speed on any machine.
- **Tight platforming** - coyote time, jump buffering and variable jump height.
- **Dash ability** - a short burst of speed with brief invincibility and a
  cooldown meter.
- **One-way floating platforms** - jump up through them and land on top.
- **Collectibles** - gems add score, shields absorb one fireball hit.
- **Five projectile patterns** - side shots, top shots, diagonals, a three-shot
  rain and late-game crossfire.
- **Fair warnings** - pulsing arrows telegraph every fireball before it spawns.
- **Difficulty ramp** - fireballs get faster and spawn more often over time.
- **Juicy feedback** - particle bursts, floating score text, screen shake and
  a short death sequence.
- **Persistent records** - high score, best time, total gems and mute setting
  are stored in `savegame.json`.
- **Procedural chiptune sound effects** - new pickup/dash sounds are generated
  with only the Python standard library (`array` and `math`). No NumPy and no
  extra audio files.
- **Quality-of-life controls** - pause, mute, hitbox debug view, instant restart
  and a menu accessible at any time.
- **Cross-platform file names** - all asset paths use the correct letter case.

---

## Requirements

- Python **3.8+**
- Pygame **2.0+**

Tested with Python 3.11.9 and Pygame 2.6.1 on Windows.

---

## Installation

1. Clone the repository:

   ```bash
   git clone https://github.com/Glairozz/Pygame-Ethans-Great-Dungeon.git
   cd Pygame-Ethans-Great-Dungeon
   ```

2. Install Pygame:

   ```bash
   pip install pygame
   ```

   Or install from the included requirements file:

   ```bash
   pip install -r requirements.txt
   ```

---

## Running the game

From the project folder:

```bash
python "Ethan's Great Dungeon v1.0.py"
```

On Windows you can also use:

```powershell
py "Ethan's Great Dungeon v1.0.py"
```

The game opens in a 780 x 600 window.

---

## Controls

| Key | Action |
| --- | --- |
| `A` / `D` or `Left` / `Right` | Move |
| `Space` | Jump (hold for a higher jump) |
| `Shift` | Dash (brief invincibility) |
| `E` | Pause / resume |
| `R` | Start / restart |
| `M` | Mute / unmute |
| `C` | Toggle hitbox debug view |
| `Esc` | Return to menu (quit from the menu) |
| `Enter` | Start / retry |

---

## How to play

- **Survive.** Fireballs enter from the sides, the top and the corners. Watch
  for the pulsing warning arrows before each shot.
- **Jump through platforms.** Floating platforms are one-way: you can pass
  through them from below and land on top.
- **Dash through danger.** Dashing makes you briefly invincible, so it can be
  used as an emergency dodge. Watch the cooldown meter in the bottom-left.
- **Collect gems.** Each gem is worth 100 points and adds to your lifetime gem
  total. Up to three gems can be on screen at once.
- **Grab shields.** A shield absorbs one fireball hit and then breaks. Shields
  appear less often than gems.
- **Score.** You earn points for surviving (10 per second), collecting gems
  (100 each) and picking up shields (25 each). Your best run is saved when you
  die, restart or return to the menu.

---

## Save data

The game creates `savegame.json` in the project folder the first time it needs
to save something:

```json
{
  "high_score": 0,
  "best_time": 0,
  "total_gems": 0,
  "muted": false
}
```

- Delete the file to reset all records.
- The file is ignored by Git, so your personal records are never committed.

---

## Project structure

```text
.
├── Audio/                          # Music and original sound effects
├── Font/                           # Title and pixel fonts
├── Graphics/                       # Backgrounds, ground and platforms
├── NPCs/                           # Fireball animation frames
├── Player/                         # Idle, run and jump animation frames
├── Ethan's Great Dungeon v1.0.py   # Enhanced game (main entry point)
├── Alternate Test.py               # Original prototype, kept unchanged
├── requirements.txt
└── README.md
```

---

## Troubleshooting

**`ModuleNotFoundError: No module named 'pygame'`**

Install Pygame with `pip install pygame`.

**No sound**

- Check your system audio output.
- Press `M` in the game to make sure it is not muted.
- On headless machines or systems without an audio device the game still runs
  silently.

**The window does not open**

Make sure you are running the game from a desktop session with a display
available. The game needs a graphical environment.

**The game feels too fast or too slow**

The game uses delta-time physics, so it should be consistent. If the window is
being throttled by the operating system, close other heavy applications.

---

## Notes

- Only **Pygame** is required. All gameplay code is standard Python.
- New sound effects are synthesized at startup from standard-library arrays,
  so no extra audio assets are needed.
- `Alternate Test.py` is the original version of the game and is intentionally
  left untouched for reference.

---

## Credits

- Game code and enhancements: project contributors.
- Original art, fonts, music and sound effects: their respective creators.
- Built with [Pygame](https://www.pygame.org/).
