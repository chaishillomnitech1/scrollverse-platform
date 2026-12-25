.PHONY: lts-replay lts-audit
PRICES ?=
lts-replay:
	python3 last_trader_standing_engine.py $(if $(PRICES),--prices "$(PRICES)",) --seal
lts-audit:
	python3 last_trader_standing_engine.py $(if $(PRICES),--prices "$(PRICES)",)