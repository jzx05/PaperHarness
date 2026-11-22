# Brief: DiffSF reverse process with detailed denoising block

**Message (5 s):** Scene flow is recovered by iterative denoising, and each denoising step is a two-stage network: a coarse initial estimate V̂_init, then a refined prediction V̂_pred.

**Shows**
- Reverse-process chain (small, a strip): Gaussian noise V_T → … → V_t → V_{t-1} → … → V_0 (scene flow). One step V_t → V_{t-1} is expanded into the denoising block f_θ.
- Denoising block f_θ (largest area, the focus), inputs: V_t, P_source, P_target.
  - Stage 1 (initial estimate): Warp P_source with V_t → Feature Extraction (shared weights, colour A) on the warped source and on P_target → Global Correlation → V̂_init.
  - Stage 2 (refined prediction): Warp P_source with V̂_init → Feature Extraction (shared weights, colour B, different from A) on both clouds → Local-Global-Cross Transformer → Global Correlation → V̂_pred.
  - V̂_pred feeds the posterior step μ̃_t(V_t, V̂_pred) (+ noise z) → V_{t-1}.
- Symbols: V_T, V_t, V_{t-1}, V_0, P_source, P_target, V̂_init, V̂_pred, f_θ. No equations; the loss, forward process, M_cross/M_self and the transformer equations stay in the caption/text.

**Composition:** left-to-right; a reverse-chain strip with the zoomed denoising block beneath/beside it; inside the block, stage 1 then stage 2. Aspect ratio 2.33 (17.5 cm wide).

**Look:** point clouds drawn as dot clouds (source blue, target orange); scene flow as small arrow fields on points; noise as scattered random arrows; Feature Extraction as identical twin boxes colour-coded for shared weights (stage 1 one hue, stage 2 another); Transformer as an attention-block icon; Global Correlation as a small matrix-grid icon; Warp as a ⊕ / warp operation node. Flat, light palette, little text.

**Constraints:** reverse process only (no forward process, no loss) — user's choice. Global Correlation stays a labelled box (no matrices). Shared weights shown by identical colour, the two Feature Extraction pairs in different colours. Building blocks are from GMSF; don't imply they're new.
