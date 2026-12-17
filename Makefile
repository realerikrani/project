.PHONY: test
test:
	python3 -m pip install -e .
	PROJECT_DATABASE_PATH=./projects.sqlite python3 -m pytest

.PHONY: test-system
test-system:
	nohup python3 demo.py > demo.log 2>&1 & echo $$! > demo.pid
	for i in $$(seq 1 100); do curl -s http://127.0.0.1:8080/projects >/dev/null && break; sleep 0.1; done
	PROJECT_DATABASE_PATH=./projects.sqlite python3 -m pytest -m pysteptest; status=$$?; kill $$(cat demo.pid) 2>/dev/null || true; rm -f demo.pid ./projects.sqlite; exit $$status

.PHONY: lint
lint:
	python3 -m ruff check .
	python3 -m ruff format . --check
	MYPYPATH=src python3 -m mypy --namespace-packages --explicit-package-bases src test

.PHONY: pin
pin:
	python3 -m pip install --only-binary :all: --upgrade pip-tools pip wheel setuptools
	python3 -m piptools compile --strip-extras --quiet --generate-hashes --upgrade requirements/prod.in -o requirements/prod.txt
	python3 -m piptools compile --strip-extras --quiet --generate-hashes --upgrade requirements/dev.in -o requirements/dev.txt

.PHONY: install
install:
	# https://cryptography.io/en/latest/changelog/#v49-0-0
	python3 -m piptools sync --pip-args "--only-binary :all: --no-binary cryptography --require-hashes" \
  requirements/dev.txt requirements/prod.txt
	python3 -m pip check

.PHONY: build
build:
	python3 -m build
