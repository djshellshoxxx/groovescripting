import numpy as np
import pytest

from groovescripting import synth
from groovescripting.music import beat_frame


@pytest.mark.parametrize("instrument", ["drum", "bass", "lead"])
def test_tracing_skips_pcm_allocation_and_preserves_audio_schedule(monkeypatch, instrument):
    options = {
        "sample_rate": 8000,
        "beats": 1,
        "bars": 1,
        "bpm": 120,
        "seed": 17,
        "humanize": 0.005,
        "velocity_humanize": 0.1,
        "events": [{"beat": 0.5, "duration": 0.25, "notes": [60], "velocity": 0.8}],
    }
    before = synth.render(instrument, options)
    frames = beat_frame(1, 120, 8000)
    original_zeros = np.zeros

    def reject_pcm_allocation(shape, *args, **kwargs):
        assert np.prod(shape) < frames, "tracing allocated an unused PCM buffer"
        return original_zeros(shape, *args, **kwargs)

    records = []
    with monkeypatch.context() as patch:
        patch.setattr(np, "zeros", reject_pcm_allocation)
        assert synth.render(instrument, options, trace=records) is None
    assert len(records) == 1 and records[0]["accepted"]
    start = records[0]["frame"]
    assert 1960 <= start <= 2040
    assert not before[:start].any()
    assert before[start : start + 64].any()
    np.testing.assert_array_equal(before, synth.render(instrument, options))
