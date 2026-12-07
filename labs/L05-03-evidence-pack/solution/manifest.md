# Release evidence manifest — SecureBank

Four artifacts indexed, each bound by its sha256 digest so the reviewer can recompute and detect any tampering or staleness.

| Lab | Artifact | Proves |
|---|---|---|
| L00-01 | readiness report | trusted build environment |
| L02-01 | triage summary | scan reviewed, gate decision recorded |
| L04-02 | signing policy | exact artifact digest signed + verified |
| L05-01 | policy report | pipeline hardened per policy |

The sha256 in `evidence-index.json` is the binding: change one byte of an artifact and the index no longer verifies.
