# L00-02 Broken Threat Model Fixture

Use `../fixtures/incomplete-threat-model.json` for BREAK/FIX testing:

```bash
python3 scripts/module-00/threat_model_gate.py \
  --model labs/L00-02-threat-modeling/fixtures/incomplete-threat-model.json
```

Expected: non-zero exit code reporting missing references, invalid STRIDE categories, or inconsistent risk scores.
