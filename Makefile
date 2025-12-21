# ============================================
# ZLECENIE.NET - Makefile
# ============================================

.PHONY: help dev up down stop restart build logs shell test migrate seed clean test-panel cli

# Colors
GREEN  := $(shell tput setaf 2)
YELLOW := $(shell tput setaf 3)
RESET  := $(shell tput sgr0)

help: ## Show this help
	@echo "$(GREEN)Zlecenie.net$(RESET) - Available commands:"
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | awk 'BEGIN {FS = ":.*?## "}; {printf "  $(YELLOW)%-15s$(RESET) %s\n", $$1, $$2}'

# ============ Development ============

dev: ## Start development environment
	docker-compose up -d
	@echo "$(GREEN)✓ Services started$(RESET)"
	@echo "  Backend:     http://localhost:18000"
	@echo "  Frontend:    http://localhost:3000"
	@echo "  Test Panel:  http://localhost:8088"
	@echo "  Adminer:     http://localhost:18080"
	@echo "  Mailhog:     http://localhost:8025"

test-panel: ## Start test panel only
	docker-compose up -d test-panel
	@echo "$(GREEN)✓ Test Panel started at http://localhost:8088$(RESET)"

up: ## Start all services
	docker-compose up -d

down: ## Stop all services
	docker-compose down

stop: ## Gracefully stop all running services without removing containers
	docker-compose stop

restart: ## Restart all services
	docker-compose restart

build: ## Build/rebuild containers
	docker-compose build --no-cache

logs: ## Show logs (all services)
	docker-compose logs -f

logs-backend: ## Show backend logs
	docker-compose logs -f backend

logs-frontend: ## Show frontend logs
	docker-compose logs -f frontend

# ============ Shell Access ============

shell: ## Open shell in backend container
	docker-compose exec backend bash

cli: ## Run interactive CLI client
	cd cli && python zlecenie-cli.py --api-url http://localhost:18000

shell-db: ## Open PostgreSQL shell
	docker-compose exec postgres psql -U zlecenie -d zlecenie_db

shell-redis: ## Open Redis CLI
	docker-compose exec redis redis-cli

# ============ Database ============

migrate: ## Run database migrations
	docker-compose exec backend alembic upgrade head

migrate-new: ## Create new migration (usage: make migrate-new msg="description")
	docker-compose exec backend alembic revision --autogenerate -m "$(msg)"

migrate-down: ## Rollback last migration
	docker-compose exec backend alembic downgrade -1

seed: ## Seed database with sample data
	docker-compose exec backend python -c "from app.scripts.seed import seed_db; import asyncio; asyncio.run(seed_db())"

db-reset: ## Reset database (drop all, recreate, seed)
	docker-compose exec postgres psql -U zlecenie -c "DROP DATABASE IF EXISTS zlecenie_db"
	docker-compose exec postgres psql -U zlecenie -c "CREATE DATABASE zlecenie_db"
	docker-compose exec postgres psql -U zlecenie -d zlecenie_db -f /docker-entrypoint-initdb.d/init-db.sql
	@echo "$(GREEN)✓ Database reset$(RESET)"

# ============ Testing ============

test: ## Run all tests
	docker-compose exec backend pytest -v

test-cov: ## Run tests with coverage
	docker-compose exec backend pytest --cov=app --cov-report=html

test-watch: ## Run tests in watch mode
	docker-compose exec backend ptw -- -v

lint: ## Run linter
	docker-compose exec backend ruff check app/
	docker-compose exec frontend npm run lint

format: ## Format code
	docker-compose exec backend ruff format app/
	docker-compose exec frontend npm run format

# ============ CLI Client ============

cli-install: ## Install CLI dependencies
	pip install httpx rich typer prompt_toolkit

# ============ Production ============

prod-build: ## Build production images
	docker-compose -f docker-compose.yml -f docker-compose.prod.yml build

prod-up: ## Start production environment
	docker-compose -f docker-compose.yml -f docker-compose.prod.yml up -d

prod-deploy: ## Deploy to production
	@echo "$(YELLOW)Deploying to production...$(RESET)"
	./scripts/deploy.sh

# ============ Monitoring ============

monitoring-up: ## Start monitoring stack (Prometheus + Grafana)
	docker-compose -f docker-compose.monitoring.yml up -d
	@echo "$(GREEN)✓ Monitoring started$(RESET)"
	@echo "  Prometheus: http://localhost:9090"
	@echo "  Grafana:    http://localhost:3001 (admin/admin)"

monitoring-down: ## Stop monitoring stack
	docker-compose -f docker-compose.monitoring.yml down

monitoring-logs: ## Show monitoring logs
	docker-compose -f docker-compose.monitoring.yml logs -f

# ============ Utilities ============

clean: ## Clean up containers, volumes, and cache
	docker-compose down -v --remove-orphans
	docker system prune -f
	find . -type d -name __pycache__ -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name .pytest_cache -exec rm -rf {} + 2>/dev/null || true

status: ## Show service status
	docker-compose ps

health: ## Check service health
	@echo "Backend:"
	@curl -s http://localhost:8000/health | jq .
	@echo "\nDatabase:"
	@docker-compose exec postgres pg_isready -U zlecenie

backup: ## Backup database
	docker-compose exec postgres pg_dump -U zlecenie zlecenie_db > backups/db_$(shell date +%Y%m%d_%H%M%S).sql
	@echo "$(GREEN)✓ Backup created$(RESET)"

restore: ## Restore database (usage: make restore file=backups/db_xxx.sql)
	docker-compose exec -T postgres psql -U zlecenie zlecenie_db < $(file)
	@echo "$(GREEN)✓ Database restored$(RESET)"
