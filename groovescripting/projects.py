"""Versioned JSON arrangements and deterministic aligned stems."""

import copy
import json
from pathlib import Path

import numpy as np

from . import automation
from .atomic import write_atomic
from .audio import buffer, mix, rate
from .music import beat_frame
from .validation import validate_common_values, validate_instrument_params


def validate(project):
    if not isinstance(project, dict) or project.get("version") != 1:
        raise ValueError("project version must be 1")
    unknown = set(project) - {
        "version",
        "bpm",
        "beats",
        "bars",
        "subdivision",
        "swing",
        "sample_rate",
        "channels",
        "seed",
        "tracks",
        "sections",
        "humanize",
        "velocity_humanize",
    }
    if unknown:
        raise ValueError("unknown project keys: " + ", ".join(sorted(unknown)))
    validate_common_values(project)
    rate(project.get("sample_rate", 44100))
    for k, default in [("bpm", 120), ("beats", 4), ("bars", 1), ("subdivision", 4)]:
        v = project.get(k, default)
        if isinstance(v, bool) or not isinstance(v, (int, float)) or not np.isfinite(v) or v <= 0:
            raise ValueError(f"{k} must be positive")
        if k != "bpm" and int(v) != v:
            raise ValueError(f"{k} must be integer")
    if project.get("channels", 2) not in (1, 2):
        raise ValueError("channels must be 1 or 2")
    seed = project.get("seed", 0)
    if isinstance(seed, bool) or not isinstance(seed, int) or seed < 0:
        raise ValueError("seed must be a nonnegative integer")
    tracks = project.get("tracks")
    if not isinstance(tracks, list) or not tracks:
        raise ValueError("project requires tracks")
    names = set()
    for t in tracks:
        if not isinstance(t, dict):
            raise ValueError("track must be an object")
        unknown = set(t) - {
            "name",
            "instrument",
            "preset",
            "params",
            "pattern",
            "gain",
            "pan",
            "mute",
            "solo",
            "offset",
            "trim",
            "automation",
        }
        if unknown:
            raise ValueError("unknown track keys: " + ", ".join(sorted(unknown)))
        for k in ("mute", "solo"):
            if not isinstance(t.get(k, False), bool):
                raise ValueError(f"{k} must be boolean")
        name = t.get("name")
        if not isinstance(name, str) or not name or name in names:
            raise ValueError("track names must be unique nonempty strings")
        names.add(name)
        if t.get("instrument") not in ("drum", "bass", "lead"):
            raise ValueError("unknown instrument")
        if not isinstance(t.get("params", {}), dict):
            raise ValueError("params must be an object")
        validate_instrument_params(t["instrument"], t.get("params", {}))
        automation.validate(t.get("automation", []))
        for k, default in [("gain", 1), ("pan", 0), ("offset", 0), ("trim", None)]:
            value = t.get(k, default)
            if value is not None and (not isinstance(value, (int, float)) or not np.isfinite(value)):
                raise ValueError(f"{k} must be finite")
        if not -1 <= t.get("pan", 0) <= 1 or (t.get("trim") is not None and t["trim"] < 0):
            raise ValueError("invalid pan or trim")
    sections = project.get("sections", [])
    if not isinstance(sections, list):
        raise ValueError("sections must be a list")
    for s in sections:
        if not isinstance(s, dict):
            raise ValueError("section must be an object")
        unknown = set(s) - {"name", "bars", "repeat", "tracks", "variation"}
        if unknown:
            raise ValueError("unknown section keys: " + ", ".join(sorted(unknown)))
        for k in ("bars", "repeat"):
            v = s.get(k, project.get("bars", 1) if k == "bars" else 1)
            if isinstance(v, bool) or not isinstance(v, int) or v < 1:
                raise ValueError(f"section {k} must be a positive integer")
        overrides = s.get("tracks", {})
        if not isinstance(overrides, dict) or set(overrides) - names:
            raise ValueError("section tracks must reference existing track names")
        for name, v in overrides.items():
            if not isinstance(v, dict):
                raise ValueError("track override must be an object")
            if set(v) - {
                "preset",
                "params",
                "pattern",
                "gain",
                "pan",
                "mute",
                "solo",
                "offset",
                "trim",
                "automation",
            }:
                raise ValueError("unknown or immutable track override keys")
            original = next(t for t in tracks if t["name"] == name)
            merged = dict(original, **{k: value for k, value in v.items() if k != "params"})
            if not isinstance(v.get("params", {}), dict):
                raise ValueError("override params must be an object")
            merged["params"] = dict(original.get("params", {}), **v.get("params", {}))
            validate(dict(project, tracks=[merged], sections=[]))
        if not isinstance(s.get("variation", 0), int) or s.get("variation", 0) < 0:
            raise ValueError("variation must be nonnegative integer")
    return project


def load(path):
    return validate(json.loads(Path(path).read_text(encoding="utf-8")))


def save(path, project, overwrite=False):
    validate(project)
    write_atomic(
        path,
        lambda temporary: temporary.write_text(json.dumps(project, indent=2) + "\n", encoding="utf-8"),
        overwrite=overwrite,
    )


def expand(project, tail="cut"):
    """Yield every section repetition and each track's resolved render parameters.

    Shared by rendering and tracing so both observe identical seeds, overrides and timing.
    """
    validate(project)
    if tail not in ("cut", "full", "wrap"):
        raise ValueError("tail must be cut, full or wrap")
    sr = rate(project.get("sample_rate", 44100))
    bpm = project.get("bpm", 120)
    beats = project.get("beats", 4)
    sections = project.get("sections") or [dict(bars=project.get("bars", 1))]
    sequence = 0
    cursor_beats = 0
    for section_index, section in enumerate(sections):
        for repetition in range(section.get("repeat", 1)):
            bars = section.get("bars", project.get("bars", 1))
            selected = []
            for original in project["tracks"]:
                t = copy.deepcopy(original)
                overrides = section.get("tracks", {}).get(t["name"], {})
                t["params"].update(overrides.get("params", {})) if "params" in t else t.update(
                    params=copy.deepcopy(overrides.get("params", {}))
                )
                t.update({k: v for k, v in overrides.items() if k != "params"})
                selected.append(t)
            validate(dict(project, tracks=selected, sections=[]))
            solo = any(t.get("solo", False) and not t.get("mute", False) for t in selected)
            target = beat_frame(cursor_beats + bars * beats, bpm, sr) - beat_frame(cursor_beats, bpm, sr)
            tracks = []
            for index, t in enumerate(selected):
                silent = t.get("mute", False) or (solo and not t.get("solo", False))
                params = dict(t.get("params", {}))
                if "preset" in t:
                    from .presets import resolve

                    params = resolve(t["instrument"], t["preset"], params)
                params.update(
                    bpm=bpm,
                    bars=bars,
                    beats=beats,
                    subdivision=project.get("subdivision", 4),
                    swing=project.get("swing", 0),
                    humanize=project.get("humanize", params.get("humanize", 0)),
                    velocity_humanize=project.get("velocity_humanize", params.get("velocity_humanize", 0)),
                    sample_rate=sr,
                    channels=project.get("channels", 2),
                    seed=project.get("seed", 0)
                    + sequence * 1009
                    + index * 9176
                    + section.get("variation", 0),
                )
                if "pattern" in t:
                    params["pattern"] = t["pattern"]
                if tail in ("full", "wrap"):
                    from .synth import tail_seconds

                    params["tail"] = tail_seconds(t["instrument"], params)
                else:
                    params["tail"] = 0
                tracks.append(dict(index=index, track=t, params=params, silent=silent))
            yield dict(
                section_index=section_index,
                section=section,
                repetition=repetition,
                sequence=sequence,
                cursor_beats=cursor_beats,
                bars=bars,
                target=target,
                tracks=tracks,
            )
            sequence += 1
            cursor_beats += bars * beats


def _align_stem(stem, offset, frames, wrap=False):
    """Position audio without first allocating silence out to the track offset."""
    if offset < 0:
        stem = stem[-offset:]
        offset = 0
    if wrap:
        aligned = np.zeros((frames, stem.shape[1]))
        position = offset % frames
        for start in range(0, len(stem), frames):
            part = stem[start : start + frames]
            first = min(len(part), frames - position)
            aligned[position : position + first] += part[:first]
            aligned[: len(part) - first] += part[first:]
        return aligned
    if not offset:
        return stem[:frames]
    length = min(frames, offset + len(stem))
    aligned = np.zeros((length, stem.shape[1]))
    if offset < length:
        aligned[offset:] = stem[: length - offset]
    return aligned


def render_project(project, render_fn, tail="cut", automation_fn=None):
    automation_fn = automation.apply if automation_fn is None else automation_fn
    validate(project)
    sr = rate(project.get("sample_rate", 44100))
    channels = project.get("channels", 2)
    bpm = project.get("bpm", 120)
    sections = project.get("sections") or [dict(bars=project.get("bars", 1))]
    section_count = sum(s.get("repeat", 1) for s in sections)
    total_beats = sum(
        s.get("bars", project.get("bars", 1)) * s.get("repeat", 1) for s in sections
    ) * project.get("beats", 4)
    total_frames = beat_frame(total_beats, bpm, sr)
    if not 1 <= total_frames <= 10_000_000:
        raise ValueError("Arrangement must contain 1..10,000,000 frames; split longer work into chunks")
    chunks = []
    stem_chunks = {t["name"]: [] for t in project["tracks"]}
    for step in expand(project, tail):
        target = step["target"]
        sequence = step["sequence"]
        rendered = {}
        for item in step["tracks"]:
            t = item["track"]
            if item["silent"]:
                rendered[t["name"]] = np.zeros((0, channels))
                continue
            result = render_fn(t["instrument"], item["params"])
            data, source = result if isinstance(result, tuple) else (result, sr)
            data = buffer(data)
            lanes = t.get("automation", [])
            if lanes:
                data, _ = mix([dict(data=data, sample_rate=source)], sr, channels)
                source = sr
                data = automation_fn(data, sr, bpm, lanes, step["cursor_beats"] + float(t.get("offset", 0)))
            track = dict(
                data=data,
                sample_rate=source,
                gain=t.get("gain", 1),
                pan=t.get("pan", 0),
            )
            if t.get("trim") is not None:
                track["trim_seconds"] = beat_frame(t["trim"], bpm, sr) / sr
            stem, _ = mix([track], sr, channels)
            offset = beat_frame(t.get("offset", 0), bpm, sr)
            frames = target
            if tail == "full" and sequence == section_count - 1:
                length = max(0, offset) + max(0, len(stem) + min(0, offset))
                frames = max(target, length)
                if total_frames - step["target"] + frames > 10_000_000:
                    raise ValueError("Arrangement including tails exceeds 10,000,000 frames")
            rendered[t["name"]] = _align_stem(stem, offset, frames, tail == "wrap")
        if tail == "full" and sequence == section_count - 1:
            target = max([target] + [len(stem) for stem in rendered.values()])
        chunk = np.zeros((target, channels))
        for name in stem_chunks:
            stem = rendered[name]
            # Most stems already match the section length. Reuse their buffer rather
            # than allocating and copying another full-size array for every track.
            if len(stem) == target:
                padded = stem
            else:
                padded = np.zeros_like(chunk)
                padded[: len(stem)] = stem
            stem_chunks[name].append(padded)
            chunk += padded
        chunks.append(chunk)
    return np.concatenate(chunks), sr, {name: np.concatenate(values) for name, values in stem_chunks.items()}


validate_project = validate
