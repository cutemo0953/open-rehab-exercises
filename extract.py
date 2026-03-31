#!/usr/bin/env python3
"""
extract.py — Extract exercise data from iRehab Go API source into JSON files.

Parses Go struct literals from seed.go, exercises_phase_c.go, and exercises_ctr.go
to produce:
  - exercises/{id}.json          (core metadata)
  - locales/{locale}/{id}.json   (per-locale name/instructions/audioCues)
  - exercises/index.json         (list of all exercise IDs)

Source locales available: zh-TW, en, vi, es, id
Stub locales (no data yet): ja, ko
"""

import json
import os
import re
import sys

# ─── Config ────────────────────────────────────────────────────────────────

GO_API_DIR = "/Users/QmoMBA/Downloads/IRehab-Golang-API/rehab"
OUT_DIR = "/Users/QmoMBA/Downloads/open-rehab-exercises"

SOURCE_FILES = [
    os.path.join(GO_API_DIR, "seed.go"),
    os.path.join(GO_API_DIR, "exercises_phase_c.go"),
    os.path.join(GO_API_DIR, "exercises_ctr.go"),
]

ALL_LOCALES = ["zh-TW", "en", "ja", "ko", "vi", "id", "es"]
# Map Go struct field names to locale codes
GO_LOCALE_MAP = {"Zh": "zh-TW", "En": "en", "Vi": "vi", "Es": "es", "Id": "id"}

# ─── Parsing helpers ───────────────────────────────────────────────────────

def read_all_sources():
    """Read and concatenate all Go source files."""
    text = ""
    for path in SOURCE_FILES:
        with open(path, "r", encoding="utf-8") as f:
            text += f.read() + "\n"
    return text


def extract_exercise_blocks(text):
    """
    Split the Go source into individual exercise struct blocks.
    Each exercise starts with '{' containing 'ID:' and ends with '},'.
    """
    # We look for top-level struct literals in the slice.
    # Pattern: match from ID: "..." to the closing '},' (with possible DefaultHoldSec or Contraindications as last field)
    blocks = []
    # Find all exercise blocks — they start with a line containing `ID:` and end with `},`
    # Use a state-machine approach for reliability

    lines = text.split('\n')
    in_block = False
    brace_depth = 0
    current_block = []

    for line in lines:
        stripped = line.strip()

        if not in_block:
            # Look for start of exercise struct
            if 'ID:' in stripped and '"ex-' in stripped:
                in_block = True
                brace_depth = 0
                current_block = []
                # Count braces from the line that starts the exercise (may have opening brace before it)
                # We need to find the opening brace — look at prior context
                # Actually, the `{` is on a prior line. Let's track from here.
                # We'll just collect lines and parse fields.

        if in_block:
            current_block.append(line)
            brace_depth += stripped.count('{') - stripped.count('}')

            # When we're back to 0 depth after collecting lines, block is done
            # But we started mid-block, so we need negative depth to indicate we've closed
            if brace_depth <= -1 or (stripped.startswith('}') and ('DefaultSets' in '\n'.join(current_block) or 'DefaultReps' in '\n'.join(current_block))):
                blocks.append('\n'.join(current_block))
                in_block = False
                current_block = []

    # Handle any remaining block
    if current_block and 'ID:' in '\n'.join(current_block):
        blocks.append('\n'.join(current_block))

    return blocks


def parse_go_string(s):
    """Extract a Go string literal value."""
    m = re.search(r'"([^"]*)"', s)
    return m.group(1) if m else ""


def parse_go_string_array(text):
    """Parse a Go []string{...} literal into a Python list."""
    # Find content between { and }
    m = re.search(r'\{(.*?)\}', text, re.DOTALL)
    if not m:
        return []
    inner = m.group(1)
    # Extract all quoted strings
    return re.findall(r'"((?:[^"\\]|\\.)*)"', inner)


def parse_int_field(block, field_name):
    """Parse an integer field like DefaultSets: 3."""
    # Handle inline comments like DefaultHoldSec: 600, // 10 min
    pattern = rf'{field_name}:\s*(\d+)'
    m = re.search(pattern, block)
    return int(m.group(1)) if m else 0


def parse_int_array(text):
    """Parse Go []int{1, 2, 3}."""
    m = re.search(r'\{(.*?)\}', text)
    if not m:
        return []
    return [int(x.strip()) for x in m.group(1).split(',') if x.strip()]


def parse_localized_string(block, field_name):
    """
    Parse a LocalizedString struct like:
      Name: structs.LocalizedString{Zh: "...", En: "...", ...}
    Returns dict {locale_code: value}
    """
    result = {}

    # Find the field — it may span multiple lines
    # First try single-line pattern
    pattern = rf'{field_name}:\s*structs\.LocalizedString\{{(.*?)\}}'
    m = re.search(pattern, block, re.DOTALL)
    if not m:
        # Try without structs. prefix (for inline)
        pattern = rf'{field_name}\s*:\s*LocalizedString\{{(.*?)\}}'
        m = re.search(pattern, block, re.DOTALL)
    if not m:
        return result

    inner = m.group(1)
    for go_key, locale in GO_LOCALE_MAP.items():
        # Match Zh: "...", En: "...", etc.
        # The value can contain escaped quotes
        pat = rf'{go_key}:\s*"((?:[^"\\]|\\.)*)"'
        fm = re.search(pat, inner)
        if fm:
            result[locale] = fm.group(1)

    return result


def parse_localized_strings(block, field_name):
    """
    Parse a LocalizedStrings struct (string arrays) like:
      AudioCues: structs.LocalizedStrings{
          Zh: []string{"a", "b"},
          En: []string{"c", "d"},
      }
    Returns dict {locale_code: [values]}
    """
    result = {}

    # Find the field block — may span many lines
    # Look for field_name: structs.LocalizedStrings{ ... }
    # Need to find balanced braces
    pattern = rf'{field_name}:\s*structs\.LocalizedStrings\{{'
    m = re.search(pattern, block)
    if not m:
        return result

    start = m.end()
    depth = 1
    pos = start
    while pos < len(block) and depth > 0:
        if block[pos] == '{':
            depth += 1
        elif block[pos] == '}':
            depth -= 1
        pos += 1

    inner = block[start:pos - 1]

    for go_key, locale in GO_LOCALE_MAP.items():
        # Match Zh: []string{"...", "..."}
        pat = rf'{go_key}:\s*\[\]string\{{(.*?)\}}'
        fm = re.search(pat, inner, re.DOTALL)
        if fm:
            strings = re.findall(r'"((?:[^"\\]|\\.)*)"', fm.group(1))
            result[locale] = strings

    return result


def parse_string_array_field(block, field_name):
    """Parse a []string field like Tags: []string{"a", "b"}."""
    pattern = rf'{field_name}:\s*\[\]string\{{(.*?)\}}'
    m = re.search(pattern, block, re.DOTALL)
    if not m:
        return []
    return re.findall(r'"((?:[^"\\]|\\.)*)"', m.group(1))


def parse_contraindications(block):
    """Parse Contraindications field."""
    result = {}
    # Contraindications: structs.ExerciseContra{Phases: []int{0, 1, 2}}
    # Use greedy match to capture the entire nested struct including inner braces
    m = re.search(r'Contraindications:\s*structs\.ExerciseContra\{(.*)\}', block, re.DOTALL)
    if not m:
        return result
    # Take only up to the first line or two — don't be too greedy across the whole block
    # Better approach: find balanced braces
    start_idx = block.find('Contraindications:')
    if start_idx == -1:
        return result
    # Find the opening brace of ExerciseContra{
    brace_start = block.find('{', start_idx + len('Contraindications:'))
    if brace_start == -1:
        return result
    depth = 1
    pos = brace_start + 1
    while pos < len(block) and depth > 0:
        if block[pos] == '{':
            depth += 1
        elif block[pos] == '}':
            depth -= 1
        pos += 1
    inner = block[brace_start + 1:pos - 1]

    # Phases
    pm = re.search(r'Phases:\s*\[\]int\{(.*?)\}', inner)
    if pm:
        phases = [int(x.strip()) for x in pm.group(1).split(',') if x.strip()]
        if phases:
            result["phases"] = phases

    # Conditions
    cm = re.search(r'Conditions:\s*\[\]string\{(.*?)\}', inner)
    if cm:
        conditions = re.findall(r'"((?:[^"\\]|\\.)*)"', cm.group(1))
        if conditions:
            result["conditions"] = conditions

    return result


def parse_exercise(block):
    """Parse a single exercise block into structured data."""
    ex = {}

    # ID
    m = re.search(r'ID:\s*"([^"]+)"', block)
    if not m:
        return None
    ex["id"] = m.group(1)

    # Version
    m = re.search(r'Version:\s*"([^"]+)"', block)
    ex["version"] = m.group(1) if m else "1.0"

    # Name (localized)
    ex["name"] = parse_localized_string(block, "Name")

    # Category
    m = re.search(r'Category:\s*"([^"]+)"', block)
    ex["category"] = m.group(1) if m else ""

    # BodyRegion
    m = re.search(r'BodyRegion:\s*"([^"]+)"', block)
    ex["bodyRegion"] = m.group(1) if m else ""

    # Tags
    ex["tags"] = parse_string_array_field(block, "Tags")

    # Equipment
    equipment = parse_string_array_field(block, "Equipment")
    if equipment:
        ex["equipment"] = equipment

    # Instructions (localized)
    ex["instructions"] = parse_localized_string(block, "Instructions")

    # AudioCues (localized string arrays)
    ex["audioCues"] = parse_localized_strings(block, "AudioCues")

    # Defaults
    ex["defaultSets"] = parse_int_field(block, "DefaultSets")
    ex["defaultReps"] = parse_int_field(block, "DefaultReps")
    hold = parse_int_field(block, "DefaultHoldSec")
    if hold:
        ex["defaultHoldSec"] = hold

    # Contraindications
    contra = parse_contraindications(block)
    if contra:
        ex["contraindications"] = contra

    return ex


# ─── Output generation ─────────────────────────────────────────────────────

def write_exercise_json(ex):
    """Write exercises/{id}.json — core metadata only (no localized text)."""
    core = {
        "id": ex["id"],
        "version": ex["version"],
        "category": ex["category"],
        "bodyRegion": ex["bodyRegion"],
        "tags": ex["tags"],
        "defaultSets": ex["defaultSets"],
        "defaultReps": ex["defaultReps"],
    }
    if "equipment" in ex:
        core["equipment"] = ex["equipment"]
    if "defaultHoldSec" in ex:
        core["defaultHoldSec"] = ex["defaultHoldSec"]
    if "contraindications" in ex:
        core["contraindications"] = ex["contraindications"]

    path = os.path.join(OUT_DIR, "exercises", f"{ex['id']}.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(core, f, indent=2, ensure_ascii=False)
        f.write("\n")


def write_locale_json(ex, locale):
    """Write locales/{locale}/{id}.json — localized name, instructions, audioCues."""
    data = {
        "id": ex["id"],
        "name": ex["name"].get(locale, ""),
        "instructions": ex["instructions"].get(locale, ""),
        "audioCues": ex["audioCues"].get(locale, []),
    }

    locale_dir = os.path.join(OUT_DIR, "locales", locale)
    os.makedirs(locale_dir, exist_ok=True)
    path = os.path.join(locale_dir, f"{ex['id']}.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
        f.write("\n")


def write_index(exercises):
    """Write exercises/index.json."""
    index = {
        "version": "1.0.0",
        "count": len(exercises),
        "exercises": [],
    }
    for ex in exercises:
        entry = {
            "id": ex["id"],
            "category": ex["category"],
            "bodyRegion": ex["bodyRegion"],
        }
        index["exercises"].append(entry)

    path = os.path.join(OUT_DIR, "exercises", "index.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(index, f, indent=2, ensure_ascii=False)
        f.write("\n")


# ─── Main ──────────────────────────────────────────────────────────────────

def main():
    print("Reading Go source files...")
    text = read_all_sources()

    print("Extracting exercise blocks...")
    blocks = extract_exercise_blocks(text)
    print(f"  Found {len(blocks)} exercise blocks")

    exercises = []
    for block in blocks:
        ex = parse_exercise(block)
        if ex:
            exercises.append(ex)
        else:
            # Debug: print first 80 chars of failed block
            print(f"  WARNING: Failed to parse block: {block[:80]}...")

    print(f"  Parsed {len(exercises)} exercises")

    # Deduplicate by ID (in case blocks overlap)
    seen = set()
    unique = []
    for ex in exercises:
        if ex["id"] not in seen:
            seen.add(ex["id"])
            unique.append(ex)
    exercises = unique
    print(f"  Unique exercises: {len(exercises)}")

    # Ensure output directories exist
    os.makedirs(os.path.join(OUT_DIR, "exercises"), exist_ok=True)
    for locale in ALL_LOCALES:
        os.makedirs(os.path.join(OUT_DIR, "locales", locale), exist_ok=True)

    # Write files
    print("Writing exercise files...")
    for ex in exercises:
        write_exercise_json(ex)
        for locale in ALL_LOCALES:
            write_locale_json(ex, locale)

    write_index(exercises)

    # Summary
    core_count = len(exercises)
    locale_count = core_count * len(ALL_LOCALES)
    total = core_count + locale_count + 1  # +1 for index.json
    print(f"\nDone!")
    print(f"  Core files:   {core_count}  (exercises/{{id}}.json)")
    print(f"  Locale files: {locale_count}  ({core_count} x {len(ALL_LOCALES)} locales)")
    print(f"  Index:        1  (exercises/index.json)")
    print(f"  Total:        {total} files")

    # Print body region breakdown
    regions = {}
    for ex in exercises:
        r = ex["bodyRegion"]
        regions[r] = regions.get(r, 0) + 1
    print(f"\nBody region breakdown:")
    for r, c in sorted(regions.items(), key=lambda x: -x[1]):
        print(f"  {r}: {c}")

    if len(exercises) != 76:
        print(f"\n  WARNING: Expected 76 exercises, got {len(exercises)}")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
