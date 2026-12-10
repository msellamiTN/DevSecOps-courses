#!/usr/bin/env python3
"""L05-06 grader — checks the learner's GitLab CI pipeline in practice/.

Usage: python3 validation/verify.py --target practice
Prints `LAB SCORE: N/9 PASS`.
"""
import argparse, re, sys, pathlib

CHECKS = []

def check(name):
    def wrap(fn):
        CHECKS.append((name, fn))
        return fn
    return wrap

def load(target):
    p = pathlib.Path(target) / ".gitlab-ci.yml"
    return p.read_text() if p.exists() else ""

@check("secrets scan: gitleaks runs as its own stage before build")
def c1(ci):
    return "gitleaks" in ci and re.search(r"stage:\s*secrets", ci) is not None

@check("SAST: semgrep with hard-fail (--error or --severity gate)")
def c2(ci):
    return "semgrep" in ci and "--error" in ci

@check("immutable identity: TAG is per-pipeline, no `:latest` image")
def c3(ci):
    return "CI_PIPELINE" in ci and ":latest" not in ci

@check("image scan gate: trivy fails closed on HIGH,CRITICAL")
def c4(ci):
    return "trivy" in ci and "--exit-code" in ci and "HIGH,CRITICAL" in ci

@check("SBOM: cyclonedx of the built artefact + sha256")
def c5(ci):
    return "cyclonedx" in ci and "sbom" in ci and "sha256" in ci

@check("runtime secrets: vault kv get, token comes from a CI variable")
def c6(ci):
    return "vault kv get" in ci and "VAULT_TOKEN" in ci and not re.search(
        r'VAULT_TOKEN:\s*["\']?hvs\.', ci)

@check("DAST: ephemeral ZAP target cleaned in after_script")
def c7(ci):
    return "zap-baseline" in ci and "after_script" in ci

@check("provenance: cosign sign-blob, key from a file-type CI variable")
def c8(ci):
    return "sign-blob" in ci and "COSIGN_KEY" in ci

@check("observability: SBOM uploaded to Dependency-Track")
def c9(ci):
    return "api/v1/bom" in ci and "DTRACK_API_KEY" in ci

@check("human gate: `when: manual` release approval")
def c10(ci):
    return re.search(r"when:\s*manual", ci) is not None

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--target", default="practice")
    a = ap.parse_args()
    ci = load(a.target)
    if not ci:
        print(f"no .gitlab-ci.yml found in {a.target}/ — copy your pipeline there")
        sys.exit(1)
    bad = re.findall(r'DEPLOY_TOKEN:\s*"[^"]+"(?!.*masked)', ci)
    if bad:
        print("FAIL  hardcoded secret literal still committed in variables:")
        sys.exit(1)
    passed = 0
    for name, fn in CHECKS:
        ok = bool(fn(ci))
        passed += ok
        print(f"{'PASS' if ok else 'FAIL'}  {name}")
    print(f"LAB SCORE: {passed}/{len(CHECKS)} {'PASS' if passed == len(CHECKS) else 'FAIL'}")
    sys.exit(0 if passed == len(CHECKS) else 1)

if __name__ == "__main__":
    main()
