IMAGE := aletheia-apertus:local
OUTPUTS_DIR := $(CURDIR)/outputs
ENV_FILE := $(CURDIR)/.env
RUNS ?= 2

SCRIPTS := src/finding_1.py
# SCRIPTS += src/finding_2.py
# SCRIPTS += src/finding_3.py
# SCRIPTS += src/finding_4.py
# SCRIPTS += src/finding_5.py

.RECIPEPREFIX := >
.PHONY: build run check

check:
>@case "$(RUNS)" in ''|*[!0-9]*) echo 'RUNS must be a positive integer.' >&2; exit 1;; esac; \
  [ "$(RUNS)" -gt 0 ] || { echo 'RUNS must be greater than zero.' >&2; exit 1; }
>@for script in $(SCRIPTS); do \
    [ -f "$$script" ] || { echo "Missing script: $$script" >&2; exit 1; }; \
  done

build:
>docker build -t "$(IMAGE)" .

run: check
>$(MAKE) build
>mkdir -p "$(OUTPUTS_DIR)"
>@set -eu; \
  if [ -f "$(ENV_FILE)" ]; then \
    set -- --env-file "$(ENV_FILE)"; \
  else \
    set -- --env LLM_NAME --env LLM_BASE_URL --env LLM_API_KEY; \
  fi; \
  failed=0; run=1; \
  while [ "$$run" -le "$(RUNS)" ]; do \
    echo "=== RUN $$run / $(RUNS) ==="; \
    for script in $(SCRIPTS); do \
      echo "--- $$script ---"; \
      if docker run --rm "$$@" \
        --env RUN_INDEX="$$run" \
        --user "$$(id -u):$$(id -g)" \
        --mount type=bind,source="$(OUTPUTS_DIR)",target=/app/outputs \
        "$(IMAGE)" "$$script"; then \
        :; \
      else \
        echo "Execution error: $$script (run $$run)" >&2; \
        failed=1; \
      fi; \
    done; \
    run=$$((run + 1)); \
  done; \
  exit "$$failed"