PYTHON := .venv/bin/python

.PHONY: setup verify info classes

setup:
	python3 -m venv .venv
	$(PYTHON) -m pip install -r requirements.txt

verify:
	$(PYTHON) tools/openxontology.py verify

info:
	$(PYTHON) tools/openxontology.py info

classes:
	$(PYTHON) tools/openxontology.py query queries/list_classes.rq
