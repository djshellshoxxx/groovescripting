import numpy as np
import pytest

from groovescripting import audio, projects
from groovescripting.music import beat_frame


def project_with_offset(offset):
    return {
        "version": 1,
        "bpm": 120,
        "beats": 1,
        "bars": 1,
        "sample_rate": 8000,
        "channels": 1,
        "tracks": [{"name": "A", "instrument": "bass", "offset": offset}],
    }


@pytest.mark.parametrize("tail", ["cut", "wrap", "full"])
def test_large_track_offset_never_allocates_unbounded_silence(monkeypatch, tail):
    project = project_with_offset(1_000_000_000.25)
    source = np.ones((16, 1))
    original_zeros = np.zeros

    def bounded_zeros(shape, *args, **kwargs):
        assert np.prod(shape) <= 10_000, "track offset bypassed arrangement allocation budget"
        return original_zeros(shape, *args, **kwargs)

    monkeypatch.setattr(np, "zeros", bounded_zeros)
    if tail == "full":
        with pytest.raises(ValueError, match="frames"):
            projects.render_project(project, lambda *_: source, tail=tail)
        return
    output, _, stems = projects.render_project(project, lambda *_: source, tail=tail)
    expected = original_zeros((4000, 1))
    if tail == "wrap":
        expected[1000:1016] = 1
    np.testing.assert_array_equal(output, expected)
    np.testing.assert_array_equal(stems["A"], expected)


@pytest.mark.parametrize("tail", ["cut", "wrap", "full"])
@pytest.mark.parametrize("offset", [-0.25, 0, 0.75, 1.25])
def test_bounded_alignment_preserves_resampling_trim_pan_and_tails(tail, offset):
    project = project_with_offset(offset)
    project["channels"] = 2
    project["tracks"][0].update(gain=0.5, pan=-0.25, trim=1.25)
    source = np.linspace(-0.4, 0.4, 24000)[:, None]
    rendered, _, stems = projects.render_project(project, lambda *_: (source, 16000), tail=tail)

    aligned, _ = audio.mix(
        [
            {
                "data": source,
                "sample_rate": 16000,
                "gain": 0.5,
                "pan": -0.25,
                "trim_seconds": 0.625,
                "offset_seconds": beat_frame(offset, 120, 8000) / 8000,
            }
        ],
        8000,
        2,
    )
    frames = max(4000, len(aligned)) if tail == "full" else 4000
    expected = np.zeros((frames, 2))
    if tail == "wrap":
        for start in range(0, len(aligned), frames):
            part = aligned[start : start + frames]
            expected[: len(part)] += part
    else:
        expected[: min(frames, len(aligned))] = aligned[:frames]
    np.testing.assert_allclose(rendered, expected, rtol=0, atol=1e-15)
    np.testing.assert_array_equal(rendered, stems["A"])


def test_full_tail_budget_counts_prior_sections_before_alignment(monkeypatch):
    project = project_with_offset(2498)
    project["sections"] = [{"bars": 1, "repeat": 2}]
    source = np.ones((4001, 1))
    original_zeros = np.zeros

    def bounded_zeros(shape, *args, **kwargs):
        assert np.prod(shape) <= 10_000, "full-tail rejection allocated its oversized output"
        return original_zeros(shape, *args, **kwargs)

    monkeypatch.setattr(np, "zeros", bounded_zeros)
    with pytest.raises(ValueError, match="frames"):
        projects.render_project(project, lambda *_: source, tail="full")
