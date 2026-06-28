# Star Blaster: Ground Defense (Kivy Cross-Platform Edition)

A base-defense arcade shooter migrated to a unified cross-platform Python architecture using Kivy.

## Cross-Platform Enhancements
- **100% Shared Logic**: All game loops, UI, physics, and input are handled by `main.py` using Kivy, ensuring native compatibility on Android and iOS without writing Swift or Go.
- **Unified Save Schema**: Implemented `savegame.json` state format saving all state factors (`hp`, `score`, `wave`, `ai_guns`) consistently across mobile and desktop.
- **Procedural Audio**: Dynamically converted Pygame `array` byte-buffers to standard `.wav` files via `wave` format, natively loaded by Kivy `SoundLoader`.
- **Resolution Independence**: Implemented virtual 900x650 viewport via Canvas transforms `Scale` and `Translate` rendering identical bounding-boxes uniformly across mobile screen scales.

## Build Process
A `buildozer.spec` is included. To compile mobile variants, execute:
```bash
buildozer android debug
```
