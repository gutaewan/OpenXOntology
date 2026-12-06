PYTHON := .venv/bin/python
VISUALIZATION := visualization/openxontology.html

.PHONY: setup verify info classes test discovery video-model-setup youtube-app visualize check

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

discovery:
	$(PYTHON) tools/discovery_agent.py run

video-model-setup:
	$(PYTHON) tools/install_video_model.py

youtube-app:
	$(PYTHON) tools/youtube_search_server.py

visualize:
	$(PYTHON) tools/visualize_ontology.py --output $(VISUALIZATION)

check: verify test visualize
