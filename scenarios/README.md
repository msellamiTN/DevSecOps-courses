# Scenario Factory

Scenarios provide business context and controlled failure modes across modules.

## Primary scenario — SecureBank

A fictional digital banking product team delivers a containerized transaction API. The team must protect credentials, control dependency and image risk, test application behavior, produce software inventory, sign artifacts and enforce delivery policy.

All data is synthetic. The application runs locally or in an isolated ephemeral environment. No real banking data, external target or production identity is used.

## Scenario dimensions
`SCENARIO × COURSE × CAPABILITY × FAILURE MODE × EVIDENCE`

## Planned controlled failures
- A secret is embedded in application configuration.
- A dependency fixture is intentionally vulnerable.
- A container uses an outdated or oversized base image.
- An IaC manifest contains an insecure configuration.
- A source fixture violates a selected secure coding rule.
- The test application contains a known, bounded web weakness.
- An artifact is modified after signing.
- A CI job has excessive permissions or an incorrectly configured gate.

Every failure must be isolated, reproducible, documented, safe to reset and paired with a prevention discussion.