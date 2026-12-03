import numpy as np
import pytest

from groovescripting import projects, synth


@pytest.mark.parametrize("tail", ["full", "wrap"])
def test_arrangement_preserves_long_per_voice_drum_tails(tail):
    project = {
        "version": 1,
        "bpm": 120,
        "beats": 1,
        "sample_rate": 8000,
        "channels": 1,
        "tracks": [
            {
                "name": "Hats",
                "instrument": "drum",
                "params": {
                    "voice": "closed_hat",
                    "events": [{"beat": 0.75}],
                    "drum_params": {"closed_hat": {"decay": 1}},
                },
            },
        ],
    }
    params = next(projects.expand(project))["tracks"][0]["params"]
    full = synth.render("drum", dict(params, tail=8))
    expected = full
    if tail == "wrap":
        expected = np.zeros((4000, 1))
        for start in range(0, len(full), 4000):
            part = full[start : start + 4000]
            expected[: len(part)] += part

    output, _, stems = projects.render_project(project, synth.render, tail=tail)
    np.testing.assert_array_equal(output, expected)
    np.testing.assert_array_equal(stems["Hats"], expected)


def test_drum_tail_estimate_preserves_longer_global_decay_and_cut_policy():
    project = {
        "version": 1,
        "sample_rate": 8000,
        "tracks": [
            {
                "name": "Drums",
                "instrument": "drum",
                "params": {"decay": 2, "drum_params": {"closed_hat": {"decay": 1}}},
            },
        ],
    }
    assert next(projects.expand(project, "full"))["tracks"][0]["params"]["tail"] == 16
    assert next(projects.expand(project, "cut"))["tracks"][0]["params"]["tail"] == 0


def test_section_override_and_preset_drum_decay_resolve_before_tail_estimate():
    project = {
        "version": 1,
        "sample_rate": 8000,
        "tracks": [{"name": "Drums", "instrument": "drum", "preset": "breakbeat"}],
        "sections": [{"tracks": {"Drums": {"params": {"drum_params": {"snare": {"decay": 1.5}}}}}}],
    }
    assert next(projects.expand(project, "full"))["tracks"][0]["params"]["tail"] == 12
