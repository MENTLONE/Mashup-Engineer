# Mashup Engineer

A local-first Windows desktop application for creating DJ-style mashups from an instrumental track and an acapella.

## Vision

Import two tracks, analyze their musical timing, synchronize the vocal to the instrumental, choose arrangement parameters, preview the result, and export a finished mix.

## Design direction

Retro-futuristic audio workstation: dark charcoal surfaces, warm phosphor-green displays, restrained amber indicators, rounded mechanical controls, and clear waveform timelines.

## Planned capabilities

- Import an instrumental and an acapella.
- Analyze tempo, beat grid, downbeats, and musical key.
- Time-stretch vocals while preserving pitch.
- Align beat grids and suggest vocal entry points.
- Adjust vocal/instrumental levels, entry, outro, pitch, and effects.
- Preview and export WAV/MP3 mixes.

## Technology

- Python audio engine: librosa, NumPy, SciPy, SoundFile, Pedalboard.
- Desktop interface: PySide6 (Qt).
- Packaging target: downloadable Windows application.

## Development status

Early foundation stage. The first validated audio experiment matched a 126 BPM acapella to a 124.2 BPM instrumental using pitch-preserving time-stretching. Beat-grid alignment and the desktop interface are next.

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
