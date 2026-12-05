# Instructor Guide — Module 01: Vault Secrets Management

> **Status:** BUILDING · **Audience:** Instructor / Lab assistant

## Delivery intent

Teach secret management as a workload identity and authorization problem, not as a sequence of Vault CLI commands. Keep the SecureBank scenario consistent across all three labs.

## Proposed six-hour facilitation plan

| Segment | Duration | Instructor activity | Learner evidence |
|---|---:|---|---|
| Threat model and architecture | 45 min | Walk through assets, trust boundaries and attack paths | Threat notes |
| L01-01 deployment | 75 min | Demonstrate development mode, loopback binding and health checks | Status and cleanup |
| KV v2 and policy model | 60 min | Explain data vs metadata paths and policy capabilities | ACL policy |
| L01-02 AppRole | 75 min | Demonstrate RoleID, SecretID, TTL, one-use and denial tests | Positive/negative test |
| L01-03 integration | 75 min | Trace login, token use, KV read and token revocation | Application output |
| Challenge and review | 30 min | Review independent policy design and residual risks | Challenge report |

Total: 360 minutes. Validate actual pacing during pilot delivery.

## Instructor preflight

- Verify Docker Engine and Compose on the learner environment.
- Verify Vault image availability and registry access.
- Confirm port 8200 is free.
- Confirm OpenSSL and Python 3 are available.
- Test start, configure, validate, app run and cleanup on a clean workstation.
- Confirm `.env` and `.app-credentials/` are ignored by Git.
- Never ask learners to display root tokens, SecretIDs, client tokens or secret values.

## Demonstration sequence

1. Start Vault development mode and explain why it is not production.
2. Inspect Vault status and host loopback binding.
3. Enable KV v2 and write synthetic SecureBank records.
4. Read the policy and identify the exact KV v2 data path.
5. Configure AppRole with a one-use, short-lived SecretID.
6. Show a permitted database read and denied payments read.
7. Run the application and show runtime retrieval plus redaction.
8. Explain token self-revocation and SecretID single-use behavior.
9. Run cleanup and verify local credential files are gone.

## Hint ladder

### L01-01
- Hint 1: Check the Docker daemon before inspecting Vault.
- Hint 2: Inspect container health and logs separately from the host API.
- Hint 3: Confirm the host port is bound to loopback.

### L01-02
- Hint 1: KV v2 policy paths contain a data segment.
- Hint 2: Inspect the role's attached policies and TTL settings.
- Hint 3: Generate a fresh SecretID; do not broaden the policy to solve a denial.

### L01-03
- Hint 1: The application container resolves Vault by Compose service name.
- Hint 2: Distinguish AppRole login failure from KV authorization failure.
- Hint 3: The SecretID is one-use; reconfigure to obtain a new one.

## Common misconceptions to correct

- A root token is not an application identity.
- A SecretID is not the same as the client token issued after login.
- A valid token does not imply permission to read all paths.
- KV v2 API path syntax differs from its logical secret path.
- A local development server is not a production Vault deployment.
- A secret is not safe merely because it is absent from source code; image layers, environment, process arguments, logs, volumes and CI artifacts also matter.
- AppRole SecretID delivery is a trust boundary, not a solved problem.

## Assessment rubric (100 points)

| Dimension | Points |
|---|---:|
| Vault architecture and development/production distinction | 15 |
| KV v2 configuration and path correctness | 15 |
| ACL least-privilege policy | 20 |
| AppRole identity and TTL configuration | 15 |
| Positive and negative authorization tests | 15 |
| Runtime application integration and token revocation | 10 |
| Evidence quality, redaction and cleanup | 10 |
| **Total** | **100** |

## Critical failure conditions

A submission cannot pass if it:
- commits or displays a real credential, token or SecretID;
- exposes the Vault development API on a public interface;
- gives the application the root token;
- grants broad access merely to make the exercise pass;
- reports success without a negative authorization test;
- fails to clean up generated credentials and containers.

## Pilot acceptance

Before Module 01 is READY, run a pilot with at least one clean Windows/WSL2 workstation and one Linux workstation. Record exact Docker/Compose versions, Vault image digest, startup behavior, health check behavior, policy test results, application output, cleanup result and learner feedback.
