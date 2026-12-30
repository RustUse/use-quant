# Project decisions

RustUse maintainers review changes through pull requests. Record decisions about
public types, feature dependencies, numerical conventions and version changes in
the pull request and summarize consumer impact in CHANGELOG.md.

A change to a child must preserve independent use. Changes to shared conventions
should explain the effect on other facades. Discuss cross-repository changes
separately in the affected projects. Release approval is a separate maintainer
decision tied to an exact commit and package inventory.
