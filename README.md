# GreasyCratez Flarez 0.2.1

![Flarez](docs/screenshots/flarez.png)

A drone machine for the MPC: **four banks of five free saws** that you tune by hand and mute one by one, **two noise
boxes** for sirens, birds, wind and surf, **two playable oscillators**, an eight channel pan mixer, two filters, two
effect slots and a slow sky of LFOs, a stick and a five step sequencer.

**Status: 0.2.1, tested on an MPC Key 61 (MPC OS 3.11.0.12).** Not tried on other MPC models.

It is our own reading of a hardware drone machine from the published panel and manual. No ranges or curves were
measured on a real one, and nobody has compared the sound.

## Playing it

1. It is silent until the first key or pad (or a tap on a drone button).
2. **Pads 1 to 6** (notes 36 to 41) hold drone voices 1 to 6. With **Pad Latch** on (default): tap on, tap off.
3. **Pads 7 to 16** (42 to 51) play plates 1 to 10.
4. **Keys from 52 up, and below 36**, play oscillators A and B in tune (60 is C3). One held key: both play it.
   Two or more: A takes the lowest, B the highest. No note is dead.
5. **A program that only drones:** your first key also wakes the drones it holds. After that, keys play A and B over them.
6. **Plates on the screen:** with **Pad Latch** on (default) tap a plate to start it and tap it again to stop it; with
   it off every tap plays a short note. They are taps, not hold keys.
7. **Joystick:** springs back to the centre when you lift your finger. The Stick X / Y knobs on MOTION stay put.
8. **STOP** (every page) or all-notes-off ends everything, effect tails included, and lets go of pad-held drones and latched plates.

## Pages (each column is four Q-Links, top knob first)

| Page | What is on it |
|---|---|
| Every page | Along the bottom: the joystick, twelve touch plates, STOP, the Snap read-out and six drone buttons that hold the voices |
| SKY | Volt per bank (the white disc glows while the voice is held) / Filter, Res, Blend, Master / four bank levels (the red lamps are its five saws) / noise box and oscillator levels |
| DRONE 1, 2, 4, 5 | Five tunes, five switches (**Mute / Saw / Light**), Volt, Hold, Attack, Release, Light amount and its source |
| NOISE 3, 6 | The slow square (Rate, x1/x10, Depth, Divider), the audio square (Pitch, Range, Noise, FM), AM, Attack, Release, Hold, pan and level |
| OSC A, B | Wave, Octave, Tune, Sub, Width, PWM, FM A into B, Glide, ADSR, Hold, Loop, pan and level |
| PLATES | Twelve free tunings, Plates (Keys / Free), Pad Latch, Snap for the saws, Root |
| MIX, FILTER | Pan and volume of the eight channels; two 12 dB filters (LP or BP) with their modulation, Link, Dist, Gain |
| SPACE | Effect program left and right, X Y Z (the captions say what they do), a source and amount for each, Blend |
| MOTION, SEQ | LFO A and B, Stick X and Y (the joystick's two axes), Drift; the five step sequencer and what its gates play |

DRONE 1 and 2 share one page key (press it twice), as do 4 and 5, the noise boxes, OSC A / B / PLATES, MIX / FILTER
and MOTION / SEQ.

## The parts

- **Volt** lowers all five saws of a bank by up to two octaves. Past half they start to push each other (FM).
- **Light** saws move in pitch with their source: Room (a slow seeded wander), LFO A, LFO B, Stick X, Stick Y,
  Sequencer, Noise 3, Noise 6 (a sample-and-hold inside each noise box).
- **Effects** (left and right pick on their own): Shimmer, Octave Echo, Reverse Echo, Mod Echo, Ring, Crush, Phase,
  Resonance. There is one reverb, shared by both; Shimmer adds an octave to its tail.
- Volt, Light and the noise boxes are random in places but seeded: the same playing after a reset gives the same
  sound. The place a sound had reached is not saved with the project.

37 built-in programs: dark beds, bells, sirens and birds, wind and surf, slow bass, leads, sequences and slow pieces.
Every one sounds within 2 seconds from a key. Measured levels (loudest 400 ms), program against program: one held key
within 1.5 dB, one held pad within 1.4 dB, a held four-note chord (C2 G2 C3 E3: a drone pad, two plates and a key) within
3.3 dB in the engine test. No program peaks over 0.9, and the output can never pass 0.89.

On the panel, on / off settings are push buttons with a lamp or small toggles, and Mute / Saw / Light and the LFO
speeds and Stages are three-position switches. Each sits in its Q-Link cell with its state written beside it. The patch points are drawn only: sources are picked under FROM.

## Not Orpheuz, Dronez or Groanz

**Orpheuz** is eight organ-like voices played by touch contacts that bend each other. **Dronez** is four stations of
two ratio-tuned reeds that move by themselves. **Groanz** is one equation oscillator and noise into a screaming filter.
**Flarez** is banks of five raw saws you tune and mute one by one, two noise boxes, two playable oscillators and an
eight channel pan mixer.

## Install

1. Copy the folder `GreasyCratez - VST - Flarez` into `VST2 Plugins` at the top of an MPC drive.
2. Needs **MPC OS 3.10.1 or later** with **Preferences → Enhancements (Beta) → Enable Enhancements and External
   Plugin Support** on.
3. It is an instrument: it does **not** run on the MPC Sample.

## Not in this version

No external input, contact mic or envelope follower, no CV or gate, no arpeggiator or 16 step sequencer (the MPC has
its own), eight effect programs instead of cartridges, no MPE, desktop layout or Knob FX. CPU was measured on a busy PC
only (about 1 to 2.6 % of one core); the MPC is much slower and no MPC figure is claimed.

## Build and test

```
python tools/build_all.py          (--bake renders the panel again with Blender 5)
python tests/test.py               engine measurements
python tools/level.py              program levels, then build again
```

Licence: MIT. All code, art and program names are our own. Fonts: Barlow Semi Condensed and Titillium Web (SIL Open
Font License, `tools/kit/fonts/`); the wordmark letters are our own strokes.

## Changes

- 0.2.1: first public release.

## Contact

Found a bug? Open an issue here with the plugin version, your MPC model and MPC OS version.
Anything else: [support@greasy.wtf](mailto:support@greasy.wtf). New releases and announcements:
[Discord](https://greasy.wtf/discord). Made something with it? We love being tagged:
[X @GreasyCratez](https://x.com/GreasyCratez) · [Instagram @greasy.wtf](https://instagram.com/greasy.wtf) ·
[Reddit u/GreasyCratez](https://www.reddit.com/user/GreasyCratez/),
or post it in #show-and-tell on [Discord](https://greasy.wtf/discord).
All GreasyCratez plugins: [greasy.wtf/cratez](https://greasy.wtf/cratez) and [mpcplug.com](https://mpcplug.com).
The plugins are free. [Leave a tip](https://ko-fi.com/greazy).
