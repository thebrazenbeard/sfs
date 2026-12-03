# Evidence and reproducibility

## Current public slice

Execution environment: isolated Linux container, Python 3.13.5, standard library only. Tests use synthetic data. The pre-implementation stub yielded seven assertion failures and one missing-path error in eight tests. After implementation, all eight passed using:

    python -m unittest discover -s tests -v

The separate overlap study ran twice and produced identical JSON. Enumeration, a parity predicate and SQLite natural join agreed for all eight constraint triples.

SHA-256 of locally executed files:
- sfs/model.py: 45cb06d76c2ca43fd12b59ff1d84ef750dd20373a74aa98a859d214b22e01a2d
- tests/test_model.py: edd2da1118c687ad2e1ffefc21f036e586ecfe3c46de273638ad6b75d7688882
- research/overlap.py: b1bfee7f578b1f5ff1e3444a2a92eeb612ce8200e9d70e550342df3da3913bd7
- stdout of overlap.py: 4c0bdf3c70cfabd5b433ea78ce8eb1834ef7d6229a8f1c77f96b5ae286b2bb7f

Same-author verification only. Not a production security boundary, native filesystem test, independent review or deployed runtime.

## Earlier research themes to preserve

Earlier exploratory work included organizational views, delta overhead, namespace branching and semantic conflict, independent availability, migration ordering, deterministic regeneration, constrained capacity, PAX/Git interoperability, XOR fragment recovery, lenses, sparse-file transformation versus pathname replacement, regeneration viability, credential rotation, false corroboration, recovery diversity, observer-relative manifestation, contextual retrieval, opportunistic reminding, derived relationships and component composition.

Important adverse findings from that research: equal bytes can conceal distinct instance behavior; delta encoding can be larger than full maps; terminally valid migration can fail during transition; naive capacity admission can oversubscribe; identical signatures do not choose an authoritative successor; diverse representations can share fatal dependencies; context-aware retrieval can equal conditional manifestation; declared capability can be false.

This is a thematic inventory, not a public reproduction or verification of the previous numbered studies. Original private records and source files are not included. Publish independently authored sanitized reproductions with exact scope and receipts only after review.
