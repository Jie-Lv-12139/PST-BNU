# 54-Node Reference Data Manifest

## Source

Copied from:

`../10_reabiliy_副本/data/54_nodes`

The source directory was treated as read-only. `.DS_Store` was not copied.

## Files

| File | Lines | SHA-256 |
| --- | ---: | --- |
| `54 node System Data branch data.csv` | 64 | `1c74e86a661e6342a96aa1c60a6a1ad62527f12763f539a9312dcd2da7d1b800` |
| `54 node System Data nodal data.csv` | 56 | `80dbc86a2f55123cab1048a125beab33dbf79f8428b5bf53aaf08dbbf22ca5b5` |
| `54 node System Data result.csv` | 51 | `be608a632f4e14ae96159152c73bf106852abe5340860be3cf394c59f20caf18` |
| `54 node System Data.csv` | 14 | `f7c317d82e7bee86c2945da5ee791e0c1902979f113b43abbcbaa8594b2c9994` |
| `dg.yaml` | 20 | `e33730ce5f50f059ceb04ba2bd3a2d0091cfee663284aa7b841d4769eb887c1c` |
| `params.yaml` | 146 | `549cfac401144a008204f698cfa44b6c12f44e02778fd5ad7729a8bba792df10` |

## Intended Use

This dataset is the local reference for the later 54-node validation milestone.
The current AC-PF tap optimizer is still a small two-bus prototype; this data is
staged now so the next milestone can add a parser and bounded large-case smoke
experiment without modifying upstream project folders.
