# Shortcuts for common tasks. On Windows without `make`, copy the command after
# each target name and run it directly (they are all plain docker commands).

.PHONY: up down reset seed test eval e2e logs

up:        ## Build and start everything (frontend :5173, backend :8000)
	docker compose up --build -d

down:      ## Stop everything (data is kept)
	docker compose down

reset:     ## Stop everything AND delete the database volume
	docker compose down -v

seed:      ## Create the demo student and the admin, with sample data
	docker compose exec backend python -m app.seed

test:      ## Run all backend tests (uses a separate mintly_test database)
	docker compose exec backend pytest

eval:      ## Print tutor retrieval quality at different similarity thresholds
	docker compose exec backend python -m scripts.tutor_eval

e2e:       ## Browser smoke test of the demo flow (needs the app running and seeded)
	cd frontend && npm install && npx playwright test

logs:      ## Follow the backend log
	docker compose logs -f backend
