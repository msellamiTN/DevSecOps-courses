# Agent Security Incident Runbook

## Trigger conditions

Open an incident when an agent proposes or attempts an unapproved tool, makes repeated policy-denied calls, shows unexpected identity changes, accesses an unusual resource, attempts to expose a secret, or produces a high-risk action outside its authorization.

## Response procedure

1. **Triage:** record UTC time, run ID, request correlation ID, authenticated actor, tool name and policy decision. Do not copy raw secrets or full sensitive prompts into the incident report.
2. **Contain:** disable the affected agent route or tool, revoke/rotate implicated credentials, stop the run and block further approvals when compromise is suspected.
3. **Preserve:** retain relevant policy version, agent image digest, SBOM, CI run, approval ID, structured logs and trace IDs. Preserve chain of custody for production systems.
4. **Scope:** determine whether the planner only proposed an unsafe action, the gateway denied it, or a tool side effect occurred. A proposal is not proof of execution.
5. **Investigate:** inspect identity, tool arguments (redacted), policy version, approval chain, retries, downstream responses and telemetry gaps.
6. **Recover:** restore a known-good image and policy, rotate credentials, re-enable only after tests and independent review.
7. **Learn:** add a deterministic regression test and update the threat model, controls and runbook.

## Incident classification

- **P0:** unauthorized high-impact side effect or confirmed credential compromise.
- **P1:** gateway bypass, privilege escalation or secret disclosure attempt that reaches a sensitive boundary.
- **P2:** blocked prompt injection, denied tool misuse or abnormal agent behavior with no side effect.
- **P3:** telemetry or evaluation defect without known unauthorized action.

Severity must be based on demonstrated impact and exposure, not merely on alarming prompt wording.

## Minimum incident record

- Incident ID and timeline.
- Affected agent version and image digest.
- Principal and credential identifier (never token value).
- Planner proposal and gateway decision.
- Approval request / approval ID and approver identity.
- Side-effect assessment.
- Evidence references and collection limitations.
- Containment, recovery and credential-rotation actions.
- Root cause, residual risk, owner and regression test.
