.PHONY: validate test fixture summary manifest

validate:
	python3 scripts/validate_public_bundle.py

test:
	python3 -m unittest discover -s tests -v
	cd fixtures/go-navigation && go test ./...

fixture:
	cd fixtures/go-navigation && go test ./...

summary:
	python3 scripts/summarize_results.py --input data/attempts-template.csv --output artifacts/synthetic-summary.csv

manifest:
	python3 scripts/write_public_manifest.py
