UV_RUN		= uv run
PYTHON		= $(UV_RUN) python3
RUFF		= $(UV_RUN) ruff
PYRIGHT		= $(UV_RUN) basedpyright

SRC			= agents
ARGS		?=

run: install
	@$(PYTHON) -B -m $(SRC) $(ARGS)

install:
	uv sync

debug: install
	@$(PYTHON) -B -m pdb -m $(SRC) $(ARGS)

lint: install
	$(RUFF) check $(SRC)
	$(RUFF) format --check $(SRC)
	$(PYRIGHT) $(SRC)

lint-strict: install
	$(RUFF) check $(SRC) --select ALL
	$(RUFF) format --check $(SRC)
	$(PYRIGHT) $(SRC) --level error

format: install
	$(RUFF) check --fix $(SRC)
	$(RUFF) format $(SRC)

clean:
	find . -type d -name "__pycache__" -exec rm -rf {} +
	find . -type d -name ".ruff_cache" -exec rm -rf {} +

fclean: clean
	rm -rf .venv

test: install
	$(PYTHON) -B -m pytest tests

.PHONY: run clean fclean install lint lint-strict format debug test
