# 54-Node Case Inventory

Status: PASS

## Counts

- nodes: `54`
- branches: `61`
- source_nodes: `(51, 52, 53, 54)`
- total_load_kva: `14411.9600`

## Base Parameters

- V_BASE: `13.5`
- S_BASE: `1`
- R_PER_KILO: `0.1`
- X_PER_KILO: `0.5`
- V_LOWER_BOUND: `0.95`
- V_UPPER_BOUND: `1.05`

## Next Use

This validates that the copied 54-node files can be parsed locally.
The next large-case step can build an AC/PST smoke experiment on top
of this loader without touching the upstream `10` folders.
