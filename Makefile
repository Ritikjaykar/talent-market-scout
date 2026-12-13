install:
	pip install -r backend/requirements.txt
	cd frontend && npm install

backend:
	uvicorn backend.app.main:app --reload --port 8000

frontend:
	cd frontend && npm run dev

test:
	python -m unittest discover -s backend/tests -p "test_*.py" -v
