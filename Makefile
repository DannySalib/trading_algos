.PHONY: test

DATA ?= all

app:
	./.venv/bin/python3 -m streamlit run src/tradingsys/app.py src/tradingsys/app.py
data_dump:
	./.venv/bin/python3 -m src.tradingsys.data_dump --data $(DATA)
test:
	pytest -o log_cli=true --log-cli-level=WARNING
clean:
	rm -rf .tradingsyscache
	rm -rf Data