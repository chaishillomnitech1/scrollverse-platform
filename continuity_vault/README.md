# Continuity Vault

Repository-local append-only evidence stream, separate from the existing LTS runtime ledger under logs/.

- events.jsonl: committed hash-linked events.
- records/: evidence artifacts referenced by events.
- checkpoints/: checkpoint snapshots.
- exports/: generated portable .svpack bundles (not committed by default).

Commands:

```bash
python3 scrollverse_continuity_engine.py --ledger continuity_vault/events.jsonl verify
python3 scrollverse_continuity_engine.py --ledger continuity_vault/events.jsonl checkpoint --id CP-PR21-MERGED --note 'PR #21 merged; production remains unverified'
python3 scrollverse_continuity_engine.py --ledger continuity_vault/events.jsonl export --out continuity_vault/exports/scrollverse_pr21.svpack
```

The ledger verifies canonical event hashes, previous-event links, and the SHA-256 of every referenced artifact. Verification fails closed when an artifact is missing, has no recorded digest, or has changed. Export first verifies the full chain and all referenced artifacts; it never silently skips missing evidence. Checkpoints never imply deployment.

The HTTPS probe inventories bounded same-origin static resources and inline scripts. It does not execute a browser or exhaustively inspect dynamic chunks, CSS imports, workers, source maps, fetch/XHR destinations, or external assets. Static pattern absence is not proof of no signing capability. --seal-live is deliberately disabled. Human review and separate deployment/runtime evidence are mandatory.

Authority: live_execution_authority NONE; wallet_signing_authority NONE; transaction_execution DISABLED; production_live_status UNVERIFIED.
