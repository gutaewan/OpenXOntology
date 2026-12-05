PYTHON := .venv/bin/python
VISUALIZATION := visualization/openxontology.html

.PHONY: setup verify info classes test visualize check

setup:
	python3 -m venv .venv
	$(PYTHON) -m pip install -r requirements.txt

verify:
	$(PYTHON) tools/openxontology.py verify

info:
	$(PYTHON) tools/openxontology.py info

classes:
	$(PYTHON) tools/openxontology.py query queries/list_classes.rq

test:
	$(PYTHON) -m unittest discover -s tests -p 'test_*.py'

visualize:
	$(PYTHON) tools/visualize_ontology.py --output $(VISUALIZATION)

check: verify test visualize
