# Brief: NC-FSCIL

**Message**: A fixed, pre-assigned ETF classifier (maximally separated prototypes for all classes of all sessions) is the shared target; features from backbone f + projection g are pulled to it by dot-regression loss in base and incremental sessions.

**Shows**: Input x_i → backbone f (h_i) → projection layer g → ℓ2 normalize → μ̂_i → dot-regression loss ℒ vs ETF classifier Ŵ_ETF (fixed, whole label space K0+K'). Base session t=0: f and g trained. Incremental sessions 1≤t≤T: f frozen, g finetuned; memory ℳ of mean old-class features h_c feeds g. Inference: argmax ⟨μ̂, w_k⟩. Formula: ℒ = ½(ŵ_{y_i}ᵀ μ̂_i − 1)² only. Theory, other equations left to caption.

**Composition**: 16:9, left to right; two session bands/panels sharing the central ETF simplex hub. Emphasis on ETF classifier (large simplex-triangle/sphere illustration, fixed lock icon).

**Look**: backbone as feature-map stack, g small MLP, vectors as colored bars; blue = trainable, grey/ice = frozen, gold = ETF prototypes; memory as small cylinder.

**Constraints**: no regularizer; no invented parts.
