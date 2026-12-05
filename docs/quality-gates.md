# Academy Quality Gates and Definition of Done

## Course readiness

A course is READY only when learner content, executable labs, automated validation, instructor materials, security controls, assessments and publication are coherent.

## Lab quality gate

Every executable lab must include:
- learner-facing README and measurable objectives;
- business scenario, architecture and trust boundaries;
- prerequisites and environment preflight;
- starter implementation and expected initial state;
- executable build steps;
- validation of the actual security contract;
- controlled Break/Fix and root-cause path;
- independent challenge with acceptance criteria;
- separate reference solution;
- cleanup and credential revocation;
- troubleshooting and evidence checklist;
- instructor notes and assessment rubric;
- tested toolchain and compatibility notes.

## Security quality gate

- No credentials, private keys, tokens or sensitive data committed.
- Training targets are local or explicitly authorized ephemeral systems.
- Least privilege is applied to CI workflows and identities.
- Findings are triaged rather than blindly suppressed.
- Exceptions have owner, rationale, scope and expiry.
- SBOM, signature and provenance claims are accurately scoped.
- No claim that a passing scan proves the software is secure.

## Documentation quality gate

- Markdown lint passes.
- Links and navigation are valid.
- Commands are tested in the declared environment.
- Tool versions are pinned or explicitly marked as not yet validated.
- Learner and instructor materials are separated.

## Release status vocabulary

- **SCAFFOLD** — documentation or specification exists; execution incomplete.
- **BUILDING** — implementation and tests are in progress.
- **VALIDATED** — executable implementation and automated checks pass in the documented environment.
- **READY** — all learner, instructor, security, Break/Fix, Challenge, cleanup and release gates pass.

Never promote a lab to READY from syntax checks alone.
