# Exploratory research: composable informational environments

## New questions

**1. Named information without a fixed host.** Information-centric networking makes requests for named data rather than a particular server central. A logical volume could similarly express the information it needs while providers remain interchangeable. A name is not a promise of availability or authorization. Compare with ordinary resolution tables and content-addressed stores. See RFC 8793: https://www.rfc-editor.org/rfc/rfc8793.html

**2. Informational chemistry.** Gamma models computation as multiset transformations inspired by chemical reactions. Imagine a temporary composition that becomes a candidate when compatible information and capability requirements coexist, then dissolves when the evidence is withdrawn. The consumer supplies the relevance criteria; production does not grant permission or force acceptance. Persistent information should not be destructively consumed merely to match this metaphor. A reaction can duplicate mistaken claims, trigger unbounded feedback, or produce incompatible combinations. Compare with Linda, event subscriptions and rule engines before adding mechanisms. See Banâtre and Le Métayer, The GAMMA model and its discipline of programming (1990): https://www.sciencedirect.com/science/article/pii/016764239090044E ; Gelernter, Generative Communication in Linda (1985): https://dblp.org/rec/journals/toplas/Gelernter85.html

**3. Compatibility geometry.** Sheaf theory provides a language for relating local descriptions to global ones. A simpler existing relational-database result already warns that overlapping compatible projections may have no globally consistent completion on cyclic schemas. In a virtual array of three domains, require A=B, B=C and C!=A. Each pairwise relation allows both values for every shared variable, but there is no global assignment. This is not a new theorem; it is a concrete design falsifier for naive composition. See Beeri et al., On the Desirability of Acyclic Database Schemes (1983): https://research.ibm.com/publications/on-the-desirability-of-acyclic-database-schemes ; Structure and Complexity of Bag Consistency (2021): https://doi.org/10.1145/3452021.3458329 ; Sheaves are the canonical data structure for sensor integration (2017): https://www.sciencedirect.com/science/article/pii/S156625351630207X

The finite experiment in overlap.py enumerates eight binary constraint triples; all have compatible pairwise overlap projections, four have global witnesses. An ordinary SQLite natural join reproduces the result. No sheaf engine is needed. No measured real-world prevalence, independent review, or novel mathematics is claimed.

## Strong precedents

- Pfaff et al., Ventana (2006): composable versioned filesystem trees for virtual environments. https://www.usenix.org/conference/nsdi-06/virtualization-aware-file-systems-getting-beyond-limitations-virtual-disks
- Perspective dissertation (2009): overlapping attribute-defined views and placement. https://pdl.cmu.edu/PDL-FTP/Storage/CMU-PDL-09-113_abs.shtml
- Plan 9-inspired multiple filesystem namespaces in sense-and-respond systems (2005): https://www.usenix.org/legacy/event/mobisys05/eesr05/tech/full_papers/tilak/tilak_html/

Further comparison portfolio: VHD/VHDX, ProjFS/FUSE, OverlayFS, Git worktrees and partial clone, erasure-coded object stores, OceanStore, Tahoe-LAFS, iRODS, Coda, storage reservations, OCFL/BagIt, proofs of retrievability, invariant confluence, bidirectional lenses, uncertain databases, blackboard architectures, service composition and incremental views. These are research leads, not dependencies or claims that all have been reproduced.

## Unconventional candidates, not adopted requirements

- A virtual volume might advertise a *set* of possible realizations rather than a fixed one; choose only a feasible, verifiable realization and retain recovery paths.
- An unresolved question may have a durable organizational place even when no evidence currently manifests for it. New knowledge can make old artifacts relevant.
- A temporary cross-domain workspace might be treated as a hypothesis about functional compatibility, with supporting and contrary evidence. Never equate visibility with integration.
- A recovery portfolio might prioritize diversity of failure dependencies over copy count, subject to actual resource costs and shared roots.

The strongest competing explanation is that these are combinations of ordinary storage, database views, pub/sub and planners. SFS should earn its additional abstraction by demonstrating a useful behavior or measurable reduction in complexity, not by renaming established mechanisms.
