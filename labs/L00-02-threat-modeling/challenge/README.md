# L00-02 Independent Challenge — SecureBank Release Workflow

Extend the base threat model to include all six STRIDE categories. You may mark a category not applicable only when you document the system boundary and evidence supporting that decision.

Acceptance criteria:
- Every threat has a unique ID and references at least one known asset and trust boundary.
- Every threat has a concrete mitigation, accountable owner and residual-risk statement.
- Impact and likelihood are integers from 1 to 5.
- Risk score equals impact × likelihood and rating matches the defined scale.
- Add one threat about untrusted pull-request code and one about artifact-to-deployment substitution.
- Add one threat involving availability or repudiation.
- The validator accepts the completed model and rejects a deliberately broken copy.
- Submit a short rationale for the highest residual risk and the evidence needed to confirm each mitigation.

Do not copy the reference fixture unchanged. Use the starter template and your own threat scenarios.
