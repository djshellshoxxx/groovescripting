# Native candidate builds and releases

[![Circuit Drift Labs](assets/cdl-mark.svg)](https://djshellshoxxx.github.io/circuitdriftlabs/)

GrooveScripting · [Circuit Drift Labs](https://djshellshoxxx.github.io/circuitdriftlabs/)

The **Release standalone executables** workflow validates source and builds the
Windows x64, Linux x64, macOS arm64 and macOS x64 executables. Every target runs
Ruff, the full test suite, the documented offline examples and executable smoke
checks before uploading its artifact.

## Validate a candidate

Open the workflow in GitHub Actions, choose **Run workflow**, and select the
branch to validate. Leave **tag** empty and **publish** disabled. The workflow
pins the selected event commit once and uses that same SHA on all four targets.
The resulting executables are workflow artifacts; this operation creates no
release or tag. To validate an existing tag without publishing it, enter the
version tag and leave **publish** disabled.

Pull requests also build without publishing. They use the event's commit SHA,
so a queued job does not depend on the temporary pull-request merge ref still
existing. A branch update after dispatch does not change the selected source.

## Publish an authorized version

Publication requires an existing `v`-prefixed tag that exactly matches the
package version, for example `v0.5.0` for version `0.5.0`. Tag creation and public
release publication remain separate owner-authorized actions.

- A pushed `v*` tag starts the existing release build and publication path.
- A manual run publishes only when **publish** is enabled and **tag** is supplied.
- Manual tag selection always uses `refs/tags/`, even if a branch has the same
  name. All native artifacts and Python distributions use the same resolved SHA.
- Publication waits for every native target, verifies the package version and
  checksums, and confirms that the tag still points to the built commit.
- The publisher refuses to replace an existing release or its assets.

Source selection and native builds have read-only repository permissions. Only
the gated publication job has write permission. A failed native target, a
missing artifact, a missing tag or a tag pointing to different source prevents
publication.

Hardware playback, OS volume controls, and macOS signing/notarization require
their own acceptance evidence; native smoke builds do not establish those.
