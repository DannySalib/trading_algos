.PHONY: test

run:
	./.venv/bin/python3 -m src.tradingsys.main
test:
	pytest -o log_cli=true --log-cli-level=WARNING