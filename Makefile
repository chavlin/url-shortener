.DEFAULT_GOAL := help

# Prints all targets that have a "## description" comment on the same line.
# grep finds matching lines; awk splits on ":.*##" to separate target name ($$1)
# from description ($$2); printf renders the name in cyan (\033[36m), padded to
# 16 chars (%-16s), followed by the description. $$ is Make's escaped $.
help: ## Show this help message
	@grep -E '^[a-zA-Z_-]+:.*##' $(MAKEFILE_LIST) | awk 'BEGIN {FS = ":.*##"}; {printf "  \033[36m%-16s\033[0m %s\n", $$1, $$2}'

env: ## Install dependencies
	uv sync

clean: ## Remove virtualenv and caches
	rm -rf .venv .pytest_cache

format: ## Auto-format and fix lint issues
	uv run ruff check . --fix
	uv run ruff format .
	uv run mypy src/

# Checks that the web service is reachable before running integration tests.
# curl -sf returns non-zero on failure; the || prints a message and exits.
check-server:
	@curl -sf http://localhost:5001/health-check > /dev/null || \
		(echo "\033[31mError: web server is not running. Start it with: make docker-up\033[0m" && exit 1)

test-unit:
	uv run python -m pytest tests/unit

test-integration: check-server
	uv run python -m pytest tests/integration

test-all: check-server ## Run tests
	uv run python -m pytest

docker-up: ## Build and start Docker services
	docker compose -f docker/docker-compose.yaml up --build

docker-down: ## Stop Docker services
	docker compose -f docker/docker-compose.yaml down
