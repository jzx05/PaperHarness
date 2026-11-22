# Brief: DIFFormer method overview figure

**Message**: The model takes a whole dataset (or batch) of instances at once and passes it through K diffusion layers. In each layer every instance exchanges features with every other instance, weighted by an inferred diffusivity, and the regularized energy drops from layer to layer. The final states give a prediction for each instance.

**Shows** (words only, no math; per the user):
- **Input instances**: a whole dataset or batch drawn as a scatter of points. A few points are coloured (labeled) and most are grey (unlabeled). No input graph is drawn.
- **Energy-constrained diffusion layers (× K)**, the main stage. Inside one layer:
  - **Diffusivity inference**: all-pair weights computed from the distances between instance states, drawn as an N×N heatmap with a small distance glyph.
  - **State conservation**: each instance keeps part of its own state, drawn as a self-loop.
  - **State propagation**: each instance takes in states from all other instances, drawn as dense links between all pairs with thickness set by the weights.
  - Layers repeat: the updated states feed the next layer's diffusivity inference. Show this as a loop arrow labelled "next layer", or as a short stack of layer snapshots where clusters tighten from layer to layer.
- **Regularized energy**: a descending curve or downhill landscape under the layers that falls at each step. The diffusivity is derived from it, shown with a thin arrow labelled "guides".
- **Final instance states**: the cleaned-up embedding scatter after K layers, with clusters well separated.
- **MLP predictor**: a small block.
- **Predictions**: every instance coloured by its predicted class.
- **Left out** (for the caption or paper): all equations and symbols, the step size τ, the weight λ, the function f, the theorem, and the optional observed graph.

**Composition**: Reads left to right on a 16:9 canvas (1.78) at 17.5 cm print width. Input on the left, a wide central diffusion stage that dominates, the energy curve running beneath it, and the predictor and predictions on the right.

**Look**: Instances are drawn as dots throughout, with pale blue tints for the diffusion stage, a warm orange accent reserved for the energy curve, and class colours on labeled and predicted points. Soft card shadows and light gradients; very few words.

**Constraints**: All-pair links between arbitrary instances, not a sparse graph. Nothing implies that an input graph is required. Energy falls monotonically across layers.

**Related figures**: one kept exemplar per layout direction (see use_exemplars); listed after the exemplars are chosen.
