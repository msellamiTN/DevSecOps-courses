#!/bin/sh
# One-shot model fetcher: downloads the GGUF served by the `llm` container
# into the shared agent-models volume. Idempotent — skips an existing file.
set -eu

FILE="${LLM_MODEL_FILE:-Qwen3-0.6B-Q4_K_M.gguf}"
REPO="${LLM_MODEL_REPO:-unsloth/Qwen3-0.6B-GGUF}"
URL="https://huggingface.co/${REPO}/resolve/main/${FILE}"

if [ -s "/models/${FILE}" ]; then
  echo "[model-init] ${FILE} already present, skipping download"
  exit 0
fi

echo "[model-init] downloading ${REPO}/${FILE} from huggingface.co"
curl -fL --retry 3 --retry-delay 5 --connect-timeout 15 -o "/models/${FILE}.part" "$URL"
mv "/models/${FILE}.part" "/models/${FILE}"
chmod 644 "/models/${FILE}"
echo "[model-init] done: ${FILE} ($(du -h "/models/${FILE}" | cut -f1))"
