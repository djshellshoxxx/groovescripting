import numpy as np
import pytest
import soundfile as sf

from groovescripting import cli, synth


@pytest.mark.parametrize("tail", ["cut", "full", "wrap"])
def test_cli_preserves_per_voice_drum_tails(tmp_path, tail):
    output = tmp_path / "drums.wav"
    args = [
        "--voice",
        "closed_hat",
        "--pattern",
        "...x",
        "--bpm",
        "120",
        "--beats",
        "1",
        "--sample-rate",
        "8000",
        "--channels",
        "1",
        "--drum-param",
        "closed_hat.decay=1",
        "--tail",
        tail,
        "--subtype",
        "FLOAT",
        "--output",
        str(output),
    ]
    options = cli.render_options(cli.parser("groovdrm").parse_args(args), "drum")
    expected = synth.render("drum", dict(options, tail=0 if tail == "cut" else 8))
    if tail == "wrap":
        folded = np.zeros((4000, 1))
        for start in range(0, len(expected), 4000):
            part = expected[start : start + 4000]
            folded[: len(part)] += part
        expected = folded
    assert cli.run("groovdrm", args) == 0
    actual, sr = sf.read(output, always_2d=True)
    assert sr == 8000
    np.testing.assert_allclose(actual, expected, atol=1e-7, rtol=1e-6)
