# 3.1 Geometric Decoupling of Logits

## Figure caption (what the figure must convey)

Figure 3: Decision Boundary Evolution: From Euclidean Softmax to GeoEnergy.

## Method section

# 3.1 Geometric Decoupling of Logits

We decouple magnitude and direction by projecting each class weight onto a unit hypersphere. Logits are reformulated as:

$$
f _ { j } = s \cdot \| h _ { i } \| \cdot \cos ( \theta _ { j , i } ) ,
$$

where $\theta _ { j , i }$ is the angle between embedding $\boldsymbol { h } _ { i }$ and weight $W _ { j }$ , and $s$ is a scaling factor. This design enforces angular structure via normalized weights while retaining $\| h _ { i } \|$ to preserve confidence expressiveness. Compared to traditional formulations where $f _ { j } = W _ { j } ^ { \top } { \pmb { h } } _ { i } = \| \pmb { W } _ { j } \| \cdot \| \pmb { h } _ { i } \| \cdot \cos ( \theta _ { j , i } )$ , GeoEnergy enforces $\| \boldsymbol { W } _ { j } \| = 1$ to eliminate magnitude-based distortions. This enhances geometric interpretability, aligning with the goal of making class separation rely solely on direction. Such a formulation encourages tighter intra-class alignment and enlarged inter-class angular margins, which is theoretically beneficial for classification in high-dimensional spaces.

Proposition 1 (Reduced Intra-Class Variation). By normalizing the class weight vectors while preserving the feature norm for energy scaling, GeoEnergy promotes directional alignment among features of the same class, leading to improved angular compactness:

$$
\cos ( \theta _ { j , i } ) = \frac { W _ { j } ^ { \top } \pmb { h } _ { i } } { \lVert \boldsymbol { W } _ { j } \rVert \cdot \lVert \boldsymbol { h } _ { i } \rVert } , \quad \mathrm { w i t h ~ } \lVert \boldsymbol { W } _ { j } \rVert = 1 .
$$

The expected pairwise cosine similarity for same-class features increases:

$$
\mathbb { E } _ { x _ { i } , x _ { j } \sim y _ { i } } [ 1 - \cos ( \angle ( \tilde { h } _ { i } ^ { ( k ) } , \tilde { h } _ { j } ^ { ( k ) } ) ) ]  0
$$

indicating tighter angular compactness.

Proposition 2 (Increased Inter-Class Separation). The scaling factor $s$ amplifies angular differences in the logit space, thus increasing margin:

$$
z _ { i } = s \cdot \cos ( \theta _ { i } ) , \quad z _ { j } = s \cdot \cos ( \theta _ { j } ) , \quad \| z _ { i } - z _ { j } \| = s \cdot | \cos ( \theta _ { i } ) - \cos ( \theta _ { j } ) | .
$$

If the feature mapping $\phi$ satisfies Lipschitz continuity, i.e.,

$$
\| \phi ( { \boldsymbol x } _ { i } ) - \phi ( { \boldsymbol x } _ { j } ) \| \leq L \| { \boldsymbol x } _ { i } - { \boldsymbol x } _ { j } \| ,
$$

Table 1: Performance of OOD detection using metrics such as AUROC(↑), AUPR(↑), and FPR95(↓), alongside ID ACC on the Cora dataset across three types of OOD scenarios. The best results are highlighted in bold.   
then logit differences satisfy: $\| z _ { i } - z _ { j } \| \geq s \cdot L \cdot \| x _ { i } - x _ { j } \| ,$ providing a lower bound for decision margin controlled by $s$ .

# 3.2 Energy-Based OOD Detection via Angular Regularization

Following GNNSafe [13], we define the Helmholtz free energy for OOD detection as:

$$
E ( \pmb { x } , \mathcal { G } _ { \pmb { x } } ) = - \log \sum _ { c = 1 } ^ { C } \exp ( f _ { c } ) .
$$

Under our angular logit formulation, the energy score becomes:

$$
E _ { \mathrm { a n g u l a r } } ( \pmb { x } _ { i } ) = - \log \sum _ { j = 1 } ^ { C } \exp ( s \cdot \| \pmb { h } _ { i } \| \cdot \cos ( \theta _ { j , i } ) ) .
$$

This reshaped energy surface allows $\mathrm { I D }$ samples to cluster in low-energy regions while pushing OOD nodes to high-energy areas. Moreover, the preservation of $\| h _ { i } \|$ enables confidence sharpness that supports calibration. GeoEnergy acts as a plug-in logit head and energy scoring mechanism, which can be seamlessly applied to energy-based graph models such as GNNSafe [13], NodeSafe [15], and TopoOOD [14]. During training, it replaces the standard dot-product logit formulation, while during inference, its angular energy serves as the OOD scoring function. Crucially, GeoEnergy requires no modification of the graph encoder, making it a practical and generalizable to existing frameworks.
