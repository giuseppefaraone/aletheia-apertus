IMAGE := aletheia-apertus:local
RESULTS_DIR := $(CURDIR)/data/results
ENV_FILE := $(CURDIR)/.env

.RECIPEPREFIX := >

.PHONY: build run

build:
>docker build -t $(IMAGE) .

run: build
>mkdir -p "$(RESULTS_DIR)"
>@if [ -f "$(ENV_FILE)" ]; then \
    docker run --rm \
      --env-file "$(ENV_FILE)" \
      --user "$$(id -u):$$(id -g)" \
      --mount type=bind,source="$(RESULTS_DIR)",target=/app/data/results \
      "$(IMAGE)"; \
  else \
    docker run --rm \
      --env LLM_NAME \
      --env LLM_BASE_URL \
      --env LLM_API_KEY \
      --user "$$(id -u):$$(id -g)" \
      --mount type=bind,source="$(RESULTS_DIR)",target=/app/data/results \
      "$(IMAGE)"; \
  fi
