# Public Release Hygiene Audit

Date: 2026-07-21

Audit source commit: `359357223d7691b3f28b491b74e35597260007c0`

This audit concerns repository transport, privacy, and public reproducibility.
It changes no mathematical model, solver path, experiment status, frozen
evidence file, or manuscript claim.

## Decision

Do not push the complete internal Git history directly to GitHub. Preserve it
locally as the research record and prepare a separate root-snapshot branch for
public release. The snapshot must retain all 28 frozen evidence files, all 10
frozen support files, source, tests, PGLib inputs, literature, manuscript, and
project documentation. It may omit only explicitly listed, non-authoritative
intermediate outputs.

This is non-destructive: the internal branch and every historical object remain
unchanged. The public branch is a transport/review surface, not a replacement
for the internal audit history.

## Large-Object Findings

The current tree contains 877 tracked files. Its largest regular Git blob is:

`results/experiments/pglib_case30_pst2_congestion_stress_distribution_m_training-n12-s2026080111-rho0p0-main7400-certreserve800-covered-parametric-accounting.json`

- size: `104263806` bytes (`99.4337` MiB);
- SHA-256: `47a0918c6356e030e4a73394e875f1adc6e3005987fe00a002a02b7b897db4be`;
- status: intermediate and not named by the frozen evidence manifest, support
  manifest, preregistered stress protocol, final held-out aggregate, source, or
  tests.

The complete Git history is the actual blocker. It contains unreachable-from-
HEAD historical blobs of `167115348`, `166365175`, and `166350441` bytes, among
others. GitHub documents a hard regular-Git limit above 100 MiB and recommends
Git LFS or release assets for larger files:

- https://docs.github.com/en/repositories/working-with-files/managing-large-files/about-large-files-on-github
- https://docs.github.com/en/repositories/working-with-files/managing-large-files/moving-a-file-in-your-repository-to-git-large-file-storage

Git LFS is not installed on the frozen machine. Migrating the existing history
would rewrite commit identifiers and is not authorized as part of this audit.

## Snapshot Exclusions

The candidate public root snapshot may omit exactly these three unreferenced
intermediate artifacts:

1. `results/experiments/pglib_case30_pst2_congestion_stress_distribution_m_training-n12-s2026080111-rho0p0-main7400-certreserve800-covered-parametric-accounting.json`
   - size: `104263806` bytes
   - SHA-256: `47a0918c6356e030e4a73394e875f1adc6e3005987fe00a002a02b7b897db4be`
2. `results/experiments/pglib_case30_pst2_congestion_stress_distribution_m_training-n8-s2026071911-rho0p2-main4700-certreserve500.json`
   - size: `69385638` bytes
   - SHA-256: `6bf861f57eb39c76fcd7418fb879b8e8f7eaea54f1f3516fa7cb18e9b9808e90`
3. `results/experiments/pglib_case30_pst2_congestion_stress_distribution_m_training-n8-s2026071911-rho0p2-main4700-certreserve500-quality-recovery.json`
   - size: `68626159` bytes
   - SHA-256: `db483b1e5822d7823004adc4035c9cd440667c5f2e03ebdd2c260b6d8d82a32e`

Two other large training artifacts are intentionally retained because the
preregistered stress protocol and final held-out aggregate name them directly:

- the `rho0p0-main4700-certreserve500` SAA artifact (`67298330` bytes);
- the `rho0p2-main4700-certreserve500-incumbent-handoff` DRO artifact
  (`65811198` bytes).

After the three exclusions, the largest public-snapshot blob is `67298330`
bytes. No frozen evidence or support hash is removed.

## Privacy and Credential Findings

No credential value was found in tracked text. `GRB_LICENSEID` is read by one
runner, but every committed `gurobi_license_id` field is `null`. No WLS access
ID, WLS secret, private key, API key, password, or Gurobi license file is
tracked.

Four comparator records and three raw stdout logs contain the inert local path
prefix `/Users/jielv/...`. Two comparator records are frozen evidence, so they
must not be silently rewritten. These strings reveal a local account name and
directory layout but no credential. Upstream PGLib and literature files also
contain their original authors' public contact emails.

Before publication, the repository owner should explicitly accept the benign
local-path provenance or authorize a separately hash-mapped sanitized evidence
release. The frozen internal records must remain byte-for-byte unchanged.

## Reproduction Boundary

A one-commit public snapshot cannot contain the original freeze commit object
without also making its ancestor history reachable. Therefore:

- `experiments/verify_tpwrs_release.py` is the authoritative portable public
  check; it verifies both sealed manifests and all 38 frozen files without
  claiming current-platform reexecution;
- the exact manifest builder remains reproducible in the full-history research
  clone, but its `freeze_commit_exists` environment check is not expected to
  pass in the root snapshot;
- the 39-test release gate, 154-test solver-backed gate, and manuscript build do
  not require the omitted internal history.

## Pending Owner Decisions

1. Choose the public host and repository URL.
2. Choose an explicit source/data license compatible with the included upstream
   PGLib and literature materials.
3. Supply author, affiliation, funding, conflict, and contact metadata.
4. Decide whether the benign `/Users/jielv/...` provenance is acceptable.
5. Push the candidate root-snapshot branch as the public default branch, then
   repeat the portable verifier and fast release tests from that remote.
