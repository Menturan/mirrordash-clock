# mirrordash-clock

Clock and date widget with 12h/24h formatting, localizations, and sleek layout sizes for MirrorDash.

## Features
- Eleven looks: Classic (the default), Minimal, Stacked, Words ("kvart över tre"), Weekday first, Seconds line, the analog Hands only, Bold markers, Dots and Rings, and Learn the clock.
- Learn the clock is for children: each hand has the color of its numbers, with the time in words and in digits below. Take the help away bit by bit: the minute numbers, all numbers, the words, the digits.
- Size setting (50-200 %) scales the whole clock, header excepted.
- Its own timezone per clock (empty uses the mirror's), optionally shown as city, abbreviation or offset.
- Displays current time and date in customizable formats.
- Supports 12-hour or 24-hour modes; by default both the format and the time zone follow the mirror.
- The look setting is `layout` (was `style`), the format default is blank (was `24h`): saved values for these fall back to the default.
- Show/hide seconds toggle. While a video plays on the mirror, the seconds hide and the clock ticks once a minute, so the video stays smooth.
- Fully localized (Swedish and English) for day/month names.
- Clean HUD design.

## Installation

On the mirror's admin page, open **Modules**: the module is in the list, install it with one click.
Or paste `git+https://github.com/Menturan/mirrordash-clock.git` under **Modules → Add modules → Install from a Git URL or folder**.

Developing it: `uv run pytest` runs its tests (the looks run in WebKit: `uv run playwright install webkit` once; on Linux `uv run playwright install --with-deps webkit`, which asks for sudo for the system libraries WebKit needs), and `uvx mirrordash-sdk validate .` checks it.

## Screenshot

![Clock Widget Screenshot](screenshot.png)

## License
[MIT](LICENSE)
