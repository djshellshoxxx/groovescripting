import numpy as np
import soundfile as sf

from groovescripting import audio, cli


def test_mix_without_stems_reads_each_input_once(tmp_path, monkeypatch):
    sources = [tmp_path / "one.wav", tmp_path / "two.wav"]
    for source, level in zip(sources, [0.1, 0.2]):
        sf.write(source, np.full(80, level), 8000, subtype="FLOAT")
    reads = []
    original_read = audio.read

    def counted_read(path):
        reads.append(path)
        return original_read(path)

    monkeypatch.setattr(audio, "read", counted_read)
    output = tmp_path / "mix.wav"
    assert (
        cli.run(
            "groovmix", [*map(str, sources), "-o", str(output), "--sample-rate", "8000", "--channels", "1"]
        )
        == 0
    )
    assert reads == list(map(str, sources)), "mixdown must not reread sources to generate unrequested stems"
    data, sr = sf.read(output)
    assert sr == 8000
    np.testing.assert_allclose(data, 0.3, atol=1 / 32768)
