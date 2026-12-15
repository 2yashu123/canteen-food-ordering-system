# 8. Software Quality Assurance (SQA) Plan

## 8.1 Quality Objectives
- Zero critical security or data-loss defects at release.
- Automated `pytest` pass rate of 100% with >= 70% code coverage across core modules.
- Zero `flake8` PEP8/lint violations on every commit via GitHub Actions.

## 8.2 Coding Standards & Reviews
- **Style Guide:** PEP 8 (`max-line-length = 120`), enforced by `flake8`.
- **Docstrings:** Every module, class, and route handler has a concise docstring.
- **Peer Review:** Every Pull Request requires at least 1 peer approval using the PR checklist in `11_Git_Workflow.md`.

## 8.3 Quality Metrics Tracked
| Metric | Target | Current Observed |
|---|---|---|
| Unit & Integration Test Pass Rate | 100% | 100% (15/15 passed) |
| Code Coverage (`blueprints`, `models`, `patterns`, `utils`) | >= 70% | 74% |
| Lint Errors (`flake8`) | 0 | 0 |
| Database Normalisation | 3NF | 13 normalised tables |
