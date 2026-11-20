# Compression pass — unresolved items and author decisions

1. **Page target.** The approved target of 43 pages was met (49 → 43, −6 pages). The review's
   aspirational 42 would require removing the sharded equations from the main appendix or further
   cutting irreplaceable results. I did not do either. If the venue imposes a hard 42-page limit,
   the author must choose which protected item to drop; my recommendation is to keep 43.

2. **Appendix A depth.** A compact appendix with the sharded equations, divisibility conditions and
   the T=S=1 reduction remains in the main paper; the notation table and derivation crosswalk were
   moved to the supplement. An earlier review required an in-paper crosswalk, so I deliberately did
   not move the equations themselves. If that earlier requirement is no longer active, the remaining
   appendix could be moved for one more page.

3. **Table 5 retained.** The analytical prefill-traffic sensitivity table stays in the main paper
   because it answers a previous submission-blocking objection about the one-pass KV assumption.
   Moving it to the supplement would save about 0.2 page but reopen that objection.

4. **Figure redrawing.** Figures 1–3 still have small labels at final column width; this pass only
   shortened captions. Redrawing requires the Mermaid/matplotlib sources and was out of scope for a
   compression pass.

5. **Venue formatting and affiliation.** Still absent from the repository; author-supplied.

6. **Production-engine comparator.** The new external reference uses a Transformers dynamic-batching
   loop on a T4, not vLLM/SGLang; the manuscript now says so explicitly. Running vLLM remains blocked
   by Kaggle image version mismatches.

7. **Validation evidence after compression.** `mvn test` was not rerun in this pass because no Java
   source changed; the last run was 286/286. `numerical_check.py` is 43/43 after the pass. Both PDFs
   were visually checked for clean compilation; a full page-by-page visual inspection of the 43-page
   PDF is still recommended before submission.
