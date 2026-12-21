.PHONY: run test verify privacy

run:
	python -m pipeline.run

test:
	python -m pytest tests -q

verify:
	python -m pipeline.verify_database

privacy:
	python -m pipeline.privacy
	python -m pipeline.privacy_values
	python -m pipeline.privacy_repository
	python -m pipeline.privacy_content
