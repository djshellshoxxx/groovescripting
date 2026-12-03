"""Exercise release selection and publication guards against real Git repositories."""

import os
import shutil
import subprocess
import textwrap
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
WORKFLOW = ROOT / ".github" / "workflows" / "release.yml"


def git(directory, *args, check=True):
    return subprocess.run(["git", *args], cwd=directory, check=check, capture_output=True, text=True)


def step_script(name):
    """Read the actual Bash step, without adding a YAML dependency to the package."""
    lines = WORKFLOW.read_text(encoding="utf-8").splitlines()
    start = lines.index(f"      - name: {name}")
    start = lines.index("        run: |", start) + 1
    end = start
    while end < len(lines) and (not lines[end].strip() or lines[end].startswith("          ")):
        end += 1
    return textwrap.dedent("\n".join(lines[start:end]))


@pytest.fixture
def repository(tmp_path):
    origin = tmp_path / "origin.git"
    author = tmp_path / "author"
    author.mkdir()
    git(tmp_path, "init", "--bare", str(origin))
    git(author, "init", "--initial-branch=main")
    git(author, "config", "user.name", "Release tests")
    git(author, "config", "user.email", "release-tests@example.invalid")
    (author / "version.txt").write_text("release\n", encoding="utf-8")
    git(author, "add", ".")
    git(author, "commit", "-m", "Tagged source")
    tagged = git(author, "rev-parse", "HEAD").stdout.strip()
    git(author, "tag", "-a", "v0.5.0", "-m", "Release tag")
    (author / "version.txt").write_text("candidate\n", encoding="utf-8")
    git(author, "commit", "-am", "Candidate source")
    candidate = git(author, "rev-parse", "HEAD").stdout.strip()
    git(author, "branch", "v0.5.0")
    git(author, "remote", "add", "origin", str(origin))
    git(author, "push", "origin", "refs/heads/main", "refs/heads/v0.5.0", "refs/tags/v0.5.0")
    checkout = tmp_path / "checkout"
    checkout.mkdir()
    git(checkout, "init")
    git(checkout, "remote", "add", "origin", str(origin))
    return origin, checkout, tagged, candidate


def checkout_ref(directory, ref):
    git(directory, "fetch", "--depth=1", "--no-tags", "origin", ref)
    git(directory, "checkout", "--detach", "FETCH_HEAD")


def select_source(directory, *, event, ref, tag="", publish=False):
    output = directory / "step-output.txt"
    env = {
        **os.environ,
        "GITHUB_EVENT_NAME": event,
        "GITHUB_REF": ref,
        "GITHUB_OUTPUT": str(output),
        "REQUESTED_TAG": tag,
        "PUBLISH_REQUESTED": str(publish).lower(),
    }
    result = subprocess.run(
        ["bash", "-c", step_script("Select immutable source")],
        cwd=directory,
        env=env,
        capture_output=True,
        text=True,
    )
    values = dict(line.split("=", 1) for line in output.read_text().splitlines()) if output.exists() else {}
    return result, values


@pytest.mark.skipif(shutil.which("bash") is None, reason="Release steps require Bash")
def test_pr_build_survives_removed_merge_ref(repository):
    origin, checkout, _, candidate = repository
    git(origin, "update-ref", "refs/pull/13/merge", candidate)
    git(origin, "update-ref", "-d", "refs/pull/13/merge")
    deleted_ref = git(checkout, "fetch", "origin", "refs/pull/13/merge", check=False)
    assert deleted_ref.returncode != 0
    checkout_ref(checkout, candidate)
    result, output = select_source(checkout, event="pull_request", ref="refs/pull/13/merge")
    assert result.returncode == 0, result.stderr
    assert output == {"sha": candidate, "tag": ""}
    workflow = WORKFLOW.read_text(encoding="utf-8")
    assert "ref: ${{ inputs.tag && format('refs/tags/{0}', inputs.tag) || github.sha }}" in workflow
    assert workflow.count("ref: ${{ needs.source.outputs.sha }}") == 2


@pytest.mark.skipif(shutil.which("bash") is None, reason="Release steps require Bash")
@pytest.mark.parametrize("event", ["push", "workflow_dispatch"])
def test_current_source_candidate_does_not_publish(repository, event):
    _, checkout, _, candidate = repository
    checkout_ref(checkout, candidate)
    result, output = select_source(checkout, event=event, ref="refs/heads/main")
    assert result.returncode == 0, result.stderr
    assert output == {"sha": candidate, "tag": ""}


@pytest.mark.skipif(shutil.which("bash") is None, reason="Release steps require Bash")
def test_manual_release_uses_tag_despite_same_named_branch(repository):
    _, checkout, tagged, _ = repository
    checkout_ref(checkout, "refs/tags/v0.5.0")
    result, output = select_source(
        checkout, event="workflow_dispatch", ref="refs/heads/main", tag="v0.5.0", publish=True
    )
    assert result.returncode == 0, result.stderr
    assert output == {"sha": tagged, "tag": "v0.5.0"}


@pytest.mark.skipif(shutil.which("bash") is None, reason="Release steps require Bash")
@pytest.mark.parametrize("tag", ["", "main", "v-missing", "vbad\nname"])
def test_manual_publication_rejects_missing_or_invalid_tag(repository, tag):
    _, checkout, _, candidate = repository
    checkout_ref(checkout, candidate)
    result, output = select_source(
        checkout, event="workflow_dispatch", ref="refs/heads/main", tag=tag, publish=True
    )
    assert result.returncode != 0
    assert output == {}


@pytest.mark.skipif(shutil.which("bash") is None, reason="Release steps require Bash")
def test_tag_push_refuses_retargeted_source(repository):
    _, checkout, _, candidate = repository
    checkout_ref(checkout, candidate)
    result, output = select_source(checkout, event="push", ref="refs/tags/v0.5.0")
    assert result.returncode != 0
    assert "Tag no longer matches" in result.stderr
    assert output == {}


@pytest.mark.skipif(shutil.which("bash") is None, reason="Release steps require Bash")
@pytest.mark.parametrize("retarget_tag", [False, True])
def test_publish_rechecks_tag_after_native_builds(repository, tmp_path, retarget_tag):
    origin, checkout, tagged, candidate = repository
    checkout_ref(checkout, tagged)
    if retarget_tag:
        git(origin, "update-ref", "refs/tags/v0.5.0", candidate)
    marker = tmp_path / "published"
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    gh = bin_dir / "gh"
    gh.write_bytes(b'#!/usr/bin/env bash\ntouch "$PUBLISH_MARKER"\n')
    gh.chmod(0o755)
    result = subprocess.run(
        ["bash", "-c", step_script("Publish new release")],
        cwd=checkout,
        env={
            **os.environ,
            "PATH": str(bin_dir) + os.pathsep + os.environ["PATH"],
            "TAG": "v0.5.0",
            "PUBLISH_MARKER": str(marker),
        },
        capture_output=True,
        text=True,
    )
    if retarget_tag:
        assert result.returncode != 0
        assert "Tag no longer matches" in result.stderr
        assert not marker.exists()
    else:
        assert result.returncode == 0, result.stderr
        assert marker.exists()


def test_publication_is_explicit_and_builds_have_read_only_permissions():
    workflow = WORKFLOW.read_text(encoding="utf-8")
    assert "        type: boolean\n        default: false" in workflow
    assert "permissions:\n  contents: read" in workflow
    publish_job = workflow.split("\n  publish:\n", 1)[1]
    assert "    permissions:\n      contents: write" in publish_job
    assert "github.event_name == 'workflow_dispatch' && inputs.publish" in publish_job
    assert "github.event_name == 'push' && startsWith(github.ref, 'refs/tags/v')" in publish_job
    assert "needs: [source, build]" in publish_job
