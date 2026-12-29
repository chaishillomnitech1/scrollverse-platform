.PHONY: lts-replay lts-audit continuity-verify continuity-checkpoint continuity-export verify-live
PRICES ?=
LIVE_URL ?= https://scrollatlas.lol
LIVE_ROUTES ?= / /research/lts-001
CONTINUITY_LEDGER ?= continuity_vault/events.jsonl
SVPACK_OUT ?= continuity_vault/exports/scrollverse_continuity.svpack

lts-replay:
	python3 last_trader_standing_engine.py $(if $(PRICES),--prices "$(PRICES)",) --seal
lts-audit:
	python3 last_trader_standing_engine.py $(if $(PRICES),--prices "$(PRICES)",)
continuity-verify:
	python3 scrollverse_continuity_engine.py --ledger "$(CONTINUITY_LEDGER)" verify
continuity-checkpoint:
	@test -n "$(CHECKPOINT_ID)" || (echo "Set CHECKPOINT_ID=..."; exit 2)
	@test -n "$(CHECKPOINT_NOTE)" || (echo "Set CHECKPOINT_NOTE=..."; exit 2)
	python3 scrollverse_continuity_engine.py --ledger "$(CONTINUITY_LEDGER)" checkpoint --id "$(CHECKPOINT_ID)" --note "$(CHECKPOINT_NOTE)"
continuity-export:
	python3 scrollverse_continuity_engine.py --ledger "$(CONTINUITY_LEDGER)" export --out "$(SVPACK_OUT)"
verify-live:
	python3 verify_live_deployment.py --url "$(LIVE_URL)" --routes $(LIVE_ROUTES)
