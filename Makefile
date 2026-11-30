# StudyNova — tâches de documentation
CDC_DIR := docs/cahier-des-charges
DIAG_TOOL := tools/excalidraw

.PHONY: help figures pdf diagrammes clean

help: ## Affiche cette aide
	@grep -E '^[a-z]+:.*## ' $(MAKEFILE_LIST) | awk -F':.*## ' '{printf "  make %-11s %s\n", $$1, $$2}'

figures: ## Copie les exports PNG de docs/diagrammes/images dans le cahier des charges
	cp docs/diagrammes/images/*.png $(CDC_DIR)/figures/

pdf: figures ## Compile le cahier des charges (docs/cahier-des-charges/build/main.pdf)
	cd $(CDC_DIR) && latexmk -pdf -interaction=nonstopmode -halt-on-error -outdir=build main.tex

diagrammes: ## Ouvre l'éditeur Excalidraw local (http://127.0.0.1:5180)
	@test -d $(DIAG_TOOL)/node_modules || npm install --prefix $(DIAG_TOOL)
	npm --prefix $(DIAG_TOOL) run dev

clean: ## Supprime les artefacts LaTeX
	rm -rf $(CDC_DIR)/build
