# Open Rehab Exercises

An open-source library of **76 rehabilitation exercises** with multilingual support, extracted from the [iRehab](https://irehab.denovortho.com) clinical rehabilitation platform.

## What's Inside

```
exercises/
  index.json              # Master list of all 76 exercise IDs
  ex-quad-set.json        # Core metadata (category, bodyRegion, tags, defaults)
  ex-heel-slides.json
  ...

locales/
  zh-TW/ex-quad-set.json  # Traditional Chinese
  en/ex-quad-set.json     # English
  vi/ex-quad-set.json     # Vietnamese
  es/ex-quad-set.json     # Spanish
  id/ex-quad-set.json     # Indonesian
  ja/ex-quad-set.json     # Japanese (stub — contributions welcome)
  ko/ex-quad-set.json     # Korean (stub — contributions welcome)

schema/
  exercise.schema.json    # JSON Schema for core exercise files
  locale.schema.json      # JSON Schema for locale files
```

## Exercise Coverage

| Body Region   | Count | Examples |
|---------------|-------|---------|
| Knee (TKA)    | 36    | Quad sets, heel slides, step-ups, balance board |
| Wrist (CTR)   | 8     | Tendon gliding, nerve gliding, gentle fist |
| Pelvic Floor  | 7     | Kegel slow/quick, TA activation, The Knack |
| Foot / Ankle  | 6     | Toe curls, short foot, isometric inversion |
| Hip           | 5     | Clamshell, bridging, hip abduction |
| Elbow         | 4     | Pronation/supination, isometric flexion |
| Shoulder      | 3     | Pendulum, scapular squeeze |
| Spine / Trunk | 4     | Chin tuck, pelvic tilt, log roll, diaphragmatic breathing |
| Hand          | 1     | Grip strengthening |

## Locale Status

| Locale | Status | Coverage |
|--------|--------|----------|
| zh-TW  | Complete | 76/76 |
| en     | Complete | 76/76 |
| vi     | Complete | 76/76 |
| es     | Complete | 76/76 |
| id     | Complete | 76/76 |
| ja     | Stub     | 0/76 — contributions welcome |
| ko     | Stub     | 0/76 — contributions welcome |

## Usage

Each exercise has two files:

**Core metadata** (`exercises/{id}.json`):
```json
{
  "id": "ex-quad-set",
  "version": "1.0",
  "category": "strengthening",
  "bodyRegion": "knee",
  "tags": ["supine", "bed-ridden", "no-equipment"],
  "defaultSets": 3,
  "defaultReps": 10,
  "defaultHoldSec": 5
}
```

**Localized text** (`locales/{locale}/{id}.json`):
```json
{
  "id": "ex-quad-set",
  "name": "Quad Sets",
  "instructions": "Lie flat, tighten thigh muscle pressing knee down, hold 5 seconds, release.",
  "audioCues": ["Tighten your thigh muscle", "Press your knee down", "Hold for 5 seconds", "Release"]
}
```

## Disclaimer

This exercise library is provided for **educational and informational purposes only**. It is not a substitute for professional medical advice, diagnosis, or treatment.

- Always consult a qualified healthcare provider before starting any rehabilitation program.
- Exercise selection, progression, and contraindications must be evaluated by a licensed physical therapist or physician for each individual patient.
- The authors and contributors are not liable for any injury or harm resulting from the use of this information.

## Origin

These exercises were authored by orthopaedic surgeons and physical therapists at [Deno Orthopaedics](https://denovortho.com) for the iRehab patient rehabilitation platform. They are released here as open data to benefit the global rehabilitation community.

## License

- **Exercise content** (exercises/, locales/): [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)
- **Code and schemas**: [MIT License](LICENSE)

## Contributing

Contributions are welcome, especially:

- **Translations** for Japanese (ja) and Korean (ko)
- **New exercises** for additional body regions or conditions
- **Corrections** to existing translations or clinical descriptions

Please open a pull request or issue to contribute.
