.PHONY: build test demo grafico serve assets check clean

build:
	./bin/ara766 --version

test:
	python3 -m unittest discover -s tests -v

demo:
	./bin/ara766 demo

grafico:
	./bin/ara766 grafico assets/grafico.svg

serve:
	./bin/ara766 serve

assets:
	python3 tools/make_assets.py

check: test
	./bin/ara766 grafico /tmp/ara766-grafico-check.svg
	diff assets/grafico.svg /tmp/ara766-grafico-check.svg
	./bin/ara766 demo > /dev/null
	./bin/ara766 analisar exemplo/experimento.json > /dev/null

clean:
	find . -name __pycache__ -type d -exec rm -rf {} +
