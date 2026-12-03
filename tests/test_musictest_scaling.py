"""Large musical assertion suites must stay linear in the selected event count."""

import json

import pytest

from groovescripting import musictest


@pytest.mark.parametrize("kind", ["all", "none"])
@pytest.mark.parametrize("failing", [False, True])
def test_predicate_assertions_bound_work_and_report_offenders(tmp_path, monkeypatch, kind, failing):
    class ComparedRecord(dict):
        comparisons = 0

        def __eq__(self, other):
            type(self).comparisons += 1
            return super().__eq__(other)

    # Count record comparisons rather than wall-clock time, which varies across CI hosts.
    records = [
        ComparedRecord(event_id=f"event-{i}", track="Lead", bar=1, beat=i / 4 + 1, velocity=0.5)
        for i in range(256)
    ]
    header = {"run_fingerprint": "test-fingerprint"}
    monkeypatch.setattr(musictest.trace, "collect", lambda *args, **kwargs: (header, records))
    expression = "velocity < 0.1" if (kind == "all") == failing else "velocity >= 0.1"
    suite = tmp_path / "suite.json"
    suite.write_text(
        json.dumps(
            {"version": 1, "project": "unused.json", "tests": [{"name": "velocities", kind: expression}]}
        ),
        encoding="utf-8",
    )
    project = {"version": 1, "tracks": [{"name": "Lead", "instrument": "lead"}]}

    report = musictest.evaluate(musictest.load_suite(suite), project=project)

    result = report["results"][0]
    assert result["passed"] is not failing
    assert result["matched"] == len(records)
    assert result["failing_count"] == (len(records) if failing else 0)
    assert [r["event_id"] for r in result["failing_events"]] == (
        [r["event_id"] for r in records[:20]] if failing else []
    )
    assert ComparedRecord.comparisons <= 4 * len(records)
