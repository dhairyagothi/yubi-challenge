.PHONY: install run test docker-build docker-run docker-test
install:
	python -m pip install -e ".[dev]"
run:
	python src/main.py --steps 1000 --seed 7
test:
	pytest -q
docker-build:
	docker build --pull -t marketmind:0.1.0 .
docker-run:
	docker run --rm marketmind:0.1.0
docker-test:
	docker run --rm --entrypoint pytest marketmind:0.1.0 -q

