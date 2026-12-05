# ADR-0001 — Learning Platform and Source of Truth

- **Status:** Accepted for initial scaffold
- **Date:** 2026-12-05
- **Decision owners:** Data2AI Academy course engineering

## Context
The course needs a version-controlled learner portal, navigation, search, architecture diagrams and CI-based publication. Learner documentation must not drift from the source maintained with the labs.

## Decision
Use MkDocs Material for the initial documentation portal. Markdown in the repository remains the source of truth. The site is built by GitHub Actions and published to GitHub Pages.

## Consequences
- Documentation can be reviewed through pull requests.
- Strict builds can catch broken navigation and missing pages.
- Mermaid diagrams can be maintained alongside explanations.
- The learner portal is generated, not manually duplicated.
- Lab-specific executable files remain in the lab directories and are linked from their README.
- GitHub Pages must be enabled for the repository before deployment can succeed.

## Revisit when
The Academy requires generated learner views from structured lab metadata, instructor-only access control, cohort progress tracking or a richer interactive assessment platform.