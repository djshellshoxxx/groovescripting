"""Ambiguous track names must never redirect semantic merge decisions."""

import copy
import json

import pytest

from groovescripting import merge


def _project():
    return {
        "version": 1,
        "tracks": [
            {"name": "Keep", "instrument": "drum"},
            {
                "name": "Bass",
                "instrument": "bass",
                "pattern": "C2",
                "params": {"cutoff": 200},
            },
        ],
    }


@pytest.mark.parametrize("dimension", ["pattern", "sound", "mix", "automation", "params.cutoff"])
@pytest.mark.parametrize("prefer", [None, "ours", "theirs"])
@pytest.mark.parametrize("rename_ours", [False, True])
def test_cross_input_dimension_ambiguity_rejects_before_resolution(dimension, prefer, rename_ours):
    base = _project()
    edited, renamed = copy.deepcopy(base), copy.deepcopy(base)
    edited["tracks"][1]["pattern"] = "D2"
    renamed["tracks"][1]["name"] = f"Bass.{dimension}"
    ours, theirs = (renamed, edited) if rename_ours else (edited, renamed)
    before = copy.deepcopy((base, ours, theirs))

    with pytest.raises(ValueError, match="ambiguous merge dimension"):
        merge.merge(base, ours, theirs, prefer=prefer)

    assert (base, ours, theirs) == before


def test_cross_input_ambiguity_never_overwrites_output(tmp_path, capsys):
    base, ours, theirs = _project(), _project(), _project()
    ours["tracks"][1]["pattern"] = "D2"
    theirs["tracks"][1]["name"] = "Bass.pattern"
    inputs = [tmp_path / f"{name}.json" for name in ("base", "ours", "theirs")]
    for path, project in zip(inputs, (base, ours, theirs)):
        path.write_text(json.dumps(project), encoding="utf-8")
    output = tmp_path / "result.json"
    output.write_text("preserve this existing result", encoding="utf-8")

    status = merge.cli(
        [*map(str, inputs), "--prefer", "ours", "--overwrite", "--output", str(output)]
    )

    assert status == 2
    assert "ambiguous merge dimension" in capsys.readouterr().err
    assert output.read_text(encoding="utf-8") == "preserve this existing result"


def test_unambiguous_dotted_track_names_keep_independent_edits():
    base = _project()
    base["tracks"][1]["name"] = "Bass.v2"
    ours, theirs = copy.deepcopy(base), copy.deepcopy(base)
    ours["tracks"][1]["pattern"] = "D2"
    theirs["tracks"][1]["params"]["cutoff"] = 400

    result, report = merge.merge(base, ours, theirs)

    assert not report["conflicts"]
    assert result["tracks"][1] == {
        "name": "Bass.v2",
        "instrument": "bass",
        "pattern": "D2",
        "params": {"cutoff": 400},
    }
