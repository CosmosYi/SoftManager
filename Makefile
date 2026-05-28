.PHONY: install backend frontend test backend-test frontend-test migrate

install:
	cd backend && python3 -m pip install -r requirements.txt
	cd frontend && npm install

backend:
	cd backend && python3 -m uvicorn app.main:app --host 127.0.0.1 --port 8001

frontend:
	cd frontend && npm run dev -- --host 127.0.0.1 --port 5174

test: backend-test frontend-test

backend-test:
	cd backend && python3 -m pytest -q

frontend-test:
	cd frontend && npm test -- --run

migrate:
	cd backend && python3 -m alembic upgrade head
