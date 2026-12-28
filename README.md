# Mashup Engineer

A local-first Windows desktop application for creating DJ-style mashups from an instrumental track and an acapella.

## Vision

Import two tracks, analyze their musical timing, synchronize the vocal to the instrumental, choose arrangement parameters, preview the result, and export a finished mix.

## Design direction

Retro-futuristic audio workstation: dark charcoal surfaces, warm phosphor-green displays, restrained amber indicators, rounded mechanical controls, and clear waveform timelines.

## Planned capabilities

- Import an instrumental and an acapella.
- Analyze tempo, beat grid, downbeats, and musical key.
- Time-stretch vocals to the instrumental tempo while preserving the vocal's original pitch.
- Use a 4/4 dance-music grid and align vocal entry to an instrumental bar line.
- Ignore instrumental key for synchronization: no automatic key matching or downward pitch shifting.
- Favor playful, experimental mashups over professional mastering.
- Adjust vocal/instrumental levels, entry, outro, pitch, and effects.
- Preview and export WAV/MP3 mixes.

## Technology

- Python audio engine: librosa, NumPy, SciPy, SoundFile, Pedalboard.
- Desktop interface: PySide6 (Qt).
- Packaging target: downloadable Windows application.

## Development status

Build 0022: the first mix renderer time-stretches the vocal to the instrumental tempo without changing its original pitch, centers the active vocal performance, and snaps the entry to the nearest available 4/4 bar line. Key detection is informational only; it does not drive pitch correction. The bar-line and placement logic are heuristic and need testing across different source tracks.

## Run locally

The project is under active development. Setup instructions will be added as the application skeleton is introduced.

## Project structure

```text
app/
  audio/             Audio loading and rendering
  analysis/          Tempo, beat-grid, and key analysis
  synchronization/   Tempo and beat alignment
  arrangement/       Vocal placement and transitions
  interface/         PySide6 desktop UI
  export/            Audio export
tests/
docs/
```

## License

License to be selected before public distribution.
