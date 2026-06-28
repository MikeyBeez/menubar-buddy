# Menubar Buddy

![Menubar Buddy running, riding a bike, and farting rainbows across the menu bar](assets/demo.gif)

A little stick figure who lives in your macOS menu bar. He runs back and forth in the
empty space up there, waving his arms — and every so often he stops to do something
ridiculous: a cartwheel, a moonwalk, a little dance, a running slide. He rides a bike.
He paddles a canoe. He pedals a penny-farthing, rockets past on a jetpack, drifts by
under a hot-air balloon, and swims a front crawl with his arms reaching down below the
bar.

And he farts rainbows.

That last part is the important part. The bursts of multicolored stars look innocent
until you open the menu and find a setting literally labeled **Farts** — at which point
every sparkle is, retroactively and permanently, a fart. You're welcome.

He's transparent and click-through, so he never blocks anything you're doing — he just
shares the unused real estate in your menu bar and gets on with his day.

## What he does

- **On foot:** runs, sprints, jumps, skips, slides, dances, cartwheels, moonwalks, waves
  hello, blinks.
- **Vehicles (17 of them):** bike, unicycle, skateboard, penny-farthing, kick scooter,
  canoe, kayak, rowboat, surfboard, **swimming**, jetpack, hot-air balloon,
  propeller-beanie helicopter, hang glider, pogo stick, galloping horse, space hopper,
  and a magic carpet.
- **Farts:** bursts of stars (and hearts every few laps) that puff out, billow like gas,
  drift, and dissipate over a few seconds.

## Requirements

- macOS
- A **framework build** of Python (the one from [python.org](https://www.python.org) or
  Homebrew, `brew install python`). The bare Command Line Tools Python can't show
  menu-bar apps. The installer warns you if yours won't work.

## Install

```sh
git clone https://github.com/YOURNAME/menubar-buddy.git
cd menubar-buddy
./install.sh
```

That creates a self-contained virtual environment, installs the two dependencies
(`rumps` and `pyobjc`), and loads a per-user launch agent so the little guy starts at
login. Look for the runner glyph in your menu bar.

If your default `python3` isn't a framework build, point the installer at one:

```sh
PYTHON=/opt/homebrew/bin/python3 ./install.sh
```

## Settings

Everything lives under the runner glyph in the menu bar:

- **Show Menubar Buddy** — hide or show him (he stays running, just invisible).
- **Farts** — Off / Rare / Normal / Often.
- **Tricks** — how often he does on-foot stunts.
- **Vehicles** — how often he hops on something.
- **Speed** — Slow / Normal / Fast.
- **Quit** — actually quits (he's back at next login).

Changes apply instantly and are remembered between launches.

## Uninstall

```sh
./uninstall.sh
```

Stops him and removes the launch agent. Your virtual environment and saved settings are
left in place; delete them by hand if you want a clean sweep.

## How it works

He lives in a single borderless, transparent, click-through `NSWindow` pinned to the top
of the screen at status-window level. The window is taller than the menu bar so the
farts have somewhere to drift — the part below the bar is fully transparent and ignores
the mouse, so it never interferes with anything. A timer ticks ~25 times a second; each
tick advances a little state machine (run, trick, ride, or fart) and redraws the figure
as plain `NSBezierPath` strokes. The menu and the animation are one process and share
one settings dict, so toggles take effect immediately.

## Customizing

It is about 800 lines of readable Python in `menubar_buddy/animation.py`:

- The frequencies are plain probabilities in `RunnerView.advance` — tweak to taste.
- Each vehicle is a small `draw_*()` function plus one line in the `VEHICLES` registry
  (a duration and a speed). Adding a new ride is genuinely a few lines.
- Colors, sizes, and the cast of tricks are all constants near the top.

## License

MIT. Have fun with him.
