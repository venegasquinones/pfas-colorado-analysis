# Reproducibility notes

This file records where results are and are not bit-for-bit reproducible, and what to check
before reporting a mismatch. Everything here was established by reading the code rather than
assumed.

---

## 1. What is fully deterministic

The entire tabular pipeline (notebooks 01 to 03) contains **no random number generation at
all**: no sampling, no bootstrap, no model fitting. Given the two `.xls` tables in
`data/raw/`, every number in Tables 1 to 4 and in Sections 3.1, 3.2, 3.3, 3.5 and 3.6 is a
deterministic function of the input.

There are also no network calls and no wall-clock reads anywhere in the analysis pipeline.
Nothing stamps a run date into any output, and output filenames are fixed, so re-running
overwrites the same files rather than accumulating variants.

`python verify_claims.py` recomputes all 83 published claims from the raw tables and
asserts each one. It deliberately does **not** read anything in `outputs/`, so a pass means
the paper's numbers follow from the source data and not from a stale intermediate.

---

## 2. The one stochastic step, and its seed

The Getis-Ord Gi\* hotspot statistic uses 999 conditional permutations. It is the only
stochastic computation in the paper.

The seed is fixed in two places in `src/hotspot_gistar.py`:

```python
def gistar(sites, k=8, perms=999, seed=12345):
    ...
    np.random.seed(seed)
    lg = esda.G_Local(y, w, transform="R", permutations=perms, star=True, seed=seed)
```

Both the global NumPy seed and `esda`'s own `seed=` keyword are set, so the pseudo
*p*-values (`p_sim`) are stable across runs on the same machine and software stack.

**Caveat.** The `seed=` keyword only exists in reasonably recent `esda` releases, and the
internal permutation RNG stream is not guaranteed stable across `esda` versions. A different
`esda` build can therefore shift a site near a significance boundary between, say, the 95 %
and 99 % class. The Gi\* *z*-scores are analytic and unaffected; only the permutation-based
*p*-values can move. Pin `esda` 2.10.0 as in `environment.yml` to match the published
classification exactly.

---

## 3. Two genuine version sensitivities

### 3.1 Analyte column detection

`pfas_common._analyte_cols()` defines an analyte as any column not in `META_COLS` that
pandas infers as numeric:

```python
if pd.api.types.is_numeric_dtype(df[c]):
```

The reported counts (40 surface-water analytes, 32 groundwater, 29 common) therefore depend
on pandas' dtype inference for the `.xls` reader. A pandas or `xlrd` version that parses a
sparse column as `object` rather than `float` would silently drop it from the analyte set
and change the detection-frequency table.

`verify_claims.py` asserts the three counts explicitly, so this failure mode is caught
loudly rather than propagating into the statistics.

`META_COLS` also lists the engineered fields `Year`, `Month`, `Has_Date`, `Season`,
`n_compounds_detected` and `any_detect`. These **must** stay in that set: if they are
treated as analytes, every row registers as a detection.

### 3.2 Nearest-neighbour tie-breaking

`libpysal.weights.KNN.from_dataframe(g, k=8)` resolves ties in distance through the
underlying KDTree ordering. This is deterministic for a given `libpysal`/`scipy` pair but is
not guaranteed stable across versions. In a dataset with co-located sampling points this can
alter which eight neighbours a site gets, and hence its Gi\* score at the margin.

---

## 4. Cosmetic, not numerical

- **Fonts.** The figure modules request `["Arial", "DejaVu Sans"]`. On a machine without
  Arial, matplotlib silently falls back to DejaVu Sans. Text metrics shift slightly; no
  plotted value changes.
- **PDF and DOCX timestamps.** Saved PDFs embed a `/CreationDate`, and `python-docx` writes
  `created`/`modified` into `docProps/core.xml`. Those files are therefore never
  byte-identical between runs even from identical inputs. Compare the PNGs or the CSVs, not
  file hashes of PDFs.
- **Notebook execution metadata.** The committed notebooks retain cell execution timestamps
  from their last run. These change on every execution and carry no information.

---

## 5. Network-dependent tools, deliberately outside the pipeline

`tools/crossref_refs.py` and `tools/refs_tandf_harvardB.py` fetch bibliographic metadata
live from the Crossref REST API, one HTTP request per DOI. They were used to build and
verify the reference list and are **not** part of reproducing any scientific result.

Two things to know if you run them:

- Crossref records are mutable, so the same DOIs can yield slightly different metadata
  (page ranges, container titles, author lists) at a later date.
- `refs_tandf_harvardB.py` has no error handling around the fetch, so a single transient
  timeout, 404 or rate-limit response raises. `crossref_refs.py` catches exceptions and
  silently substitutes locally cached metadata, which changes its output without failing.
  Neither has rate limiting or backoff.

Nothing in `verify_claims.py` or `run_all.py` touches the network.

---

## 6. Known structural notes

- `src/hotspot_gistar.py` originally executed its whole analysis at import time. It now has
  a `main()` function behind an `if __name__ == "__main__":` guard, so importing it is
  side-effect free.
- All paths resolve from the repository root via `src/config.py`. There are no absolute
  paths in any shipped source file; `patch` history aside, you can verify this with
  `grep -rn "[A-Za-z]:[/\\\\]" src/ tools/ *.py`.
- Missing GIS layers raise a `FileNotFoundError` naming the file, what it was needed for and
  where to get it, rather than a bare traceback from deep inside `fiona`.

---

## 7. If a number does not match

1. Run `python src/config.py` and confirm the raw tables are found.
2. Run `python verify_claims.py` and read which section fails.
3. Compare your library versions against `environment.yml`, paying attention to `pandas`,
   `xlrd`, `esda` and `libpysal`.
4. If the analyte counts in section 1 of the verification output fail, the problem is dtype
   inference (see 3.1) and every downstream statistic is suspect.
5. If only Gi\* classifications differ, the cause is almost certainly the `esda` version
   (see 2) and the *z*-scores should still match.
