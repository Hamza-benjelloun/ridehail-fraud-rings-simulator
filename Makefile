.PHONY: help install dev test test-unit test-integration test-cov lint format clean
.PHONY: infra-up infra-down infra-logs infra-status infra-restart
.PHONY: kafka-topics kafka-create-topics kafka-consume
.PHONY: neo4j-shell neo4j-init-schema neo4j-clear
.PHONY: run-driver run-client run-dashboard
.PHONY: quickstart docs docs-serve docs-build docs-deploy

help: ## Show this help message
	@echo "Fraud Ring Simulation - Makefile Commands"
	@echo "=========================================="
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | sort | awk 'BEGIN {FS = ":.*?## "}; {printf "\033[36m%-20s\033[0m %s\n", $$1, $$2}'

# Development
install: ## Install dependencies
	uv sync

dev: ## Install with dev dependencies
	uv sync

test: ## Run all tests
	uv run pytest tests/ -v

test-unit: ## Run unit tests only
	uv run pytest tests/unit/ -v

test-integration: ## Run integration tests only
	uv run pytest tests/integration/ -v

test-cov: ## Run tests with coverage
	uv run pytest --cov=libs --cov=apps --cov-report=html --cov-report=term

lint: ## Run linters
	uv run ruff check .

format: ## Format code
	uv run ruff format .

clean: ## Clean build artifacts
	rm -rf build/ dist/ *.egg-info htmlcov/ .pytest_cache/ .coverage
	find . -type d -name __pycache__ -exec rm -rf {} +
	find . -type f -name "*.pyc" -delete

# Infrastructure
infra-up: ## Start all infrastructure services
	docker-compose -f infra/docker-compose.yml up -d
	@echo "Waiting for services to be healthy..."
	@sleep 10
	@docker-compose -f infra/docker-compose.yml ps

infra-down: ## Stop all infrastructure services
	docker-compose -f infra/docker-compose.yml down

infra-logs: ## Show logs from all services
	docker-compose -f infra/docker-compose.yml logs -f

infra-status: ## Check status of all services
	docker-compose -f infra/docker-compose.yml ps

infra-restart: ## Restart all infrastructure services
	docker-compose -f infra/docker-compose.yml restart

# Kafka
kafka-topics: ## List all Kafka topics
	docker exec -it fraud-kafka kafka-topics --list --bootstrap-server localhost:9092

kafka-create-topics: ## Create required Kafka topics
	docker exec -it fraud-kafka kafka-topics --create --if-not-exists \
		--bootstrap-server localhost:9092 \
		--topic synthetic.events \
		--partitions 3 \
		--replication-factor 1

kafka-consume: ## Consume events from Kafka (Ctrl+C to stop)
	docker exec -it fraud-kafka kafka-console-consumer \
		--bootstrap-server localhost:9092 \
		--topic synthetic.events \
		--from-beginning

# Neo4j
neo4j-shell: ## Open Neo4j Cypher shell
	docker exec -it fraud-neo4j cypher-shell -u neo4j -p fraudpassword

neo4j-init-schema: ## Initialize Neo4j schema (constraints and indexes)
	docker exec -i fraud-neo4j cypher-shell -u neo4j -p fraudpassword < infra/neo4j/schema.cypher
	@echo "Neo4j schema initialized successfully!"

neo4j-clear: ## Clear all data from Neo4j
	docker exec -it fraud-neo4j cypher-shell -u neo4j -p fraudpassword "MATCH (n) DETACH DELETE n"
	@echo "Neo4j database cleared!"

# Applications
run-driver: ## Run event generator (driver app)
	uv run python apps/driver/main.py

run-client: ## Run consumer (client app)
	uv run python apps/client/main.py

run-dashboard: ## Run real-time dashboard
	uv run streamlit run apps/dashboard/main.py

# Documentation
docs: docs-serve ## Alias for docs-serve

docs-serve: ## Serve documentation locally
	uv run mkdocs serve

docs-build: ## Build static documentation site
	uv run mkdocs build

docs-deploy: ## Deploy documentation to GitHub Pages
	uv run mkdocs gh-deploy

# Quick Start
quickstart: ## Quick start: setup everything and run
	@echo "🚀 Starting Fraud Ring Simulation..."
	@echo ""
	@echo "Step 1: Starting infrastructure..."
	$(MAKE) infra-up
	@echo ""
	@echo "Step 2: Initializing Neo4j schema..."
	@sleep 5
	$(MAKE) neo4j-init-schema
	@echo ""
	@echo "Step 3: Creating Kafka topics..."
	$(MAKE) kafka-create-topics
	@echo ""
	@echo "✅ Setup complete!"
	@echo ""
	@echo "Next steps:"
	@echo "  1. Ensure Ollama is running: ollama serve"
	@echo "  2. Pull model: ollama pull qwen2.5:0.5b"
	@echo "  3. Start event generator: make run-driver"
	@echo "  4. Start consumer (in another terminal): make run-client"
	@echo "  5. Access Neo4j Browser: http://localhost:7474 (neo4j/fraudpassword)"
	@echo "  6. View documentation: make docs-serve"
# Data cleaning commands
clean-data: ## Clear all data (Neo4j + Kafka offsets)
	@echo "🧹 Clearing all data..."
	@echo "  → Clearing Neo4j..."
	-docker exec fraud-neo4j cypher-shell -u neo4j -p fraudpassword -d neo4j "MATCH (n) DETACH DELETE n;" 2>/dev/null
	@echo "  → Resetting Kafka consumer offsets..."
	-docker exec fraud-kafka kafka-consumer-groups --bootstrap-server localhost:9092 --group fraud-ring-consumer --reset-offsets --to-earliest --topic synthetic.events --execute 2>/dev/null
	@echo "✅ All data cleared!"

clean-volumes: ## Stop services and remove all volumes (complete reset)
	@echo "🧹 Complete reset - removing all volumes..."
	docker-compose -f infra/docker-compose.yml down -v
	@echo "✅ Volumes removed!"

reset-all: clean-volumes infra-up ## Complete reset: clear volumes, restart services, reinitialize
	@echo "⏳ Waiting for services to start..."
	@sleep 15
	@echo "🔧 Initializing Neo4j schema..."
	@$(MAKE) neo4j-init-schema
	@echo "🔧 Creating Kafka topics..."
	@$(MAKE) kafka-create-topics
	@echo "✅ Complete reset done! System ready."
