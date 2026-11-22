# 3 Method

## Figure caption (what the figure must convey)

Figure 2: Pretraining of Brain Harmony (BrainHarmonix). A. Unimodal Encoding (UE): BrainHarmonix-S $( \varepsilon _ { S } )$ learns T1 structure via a Masked Autoencoder (MAE); gray cubes represent visible patches, while purple cubes are masked and reconstructed by the decoder $( \mathcal { D } _ { S } ^ { \prime } )$ . BrainHarmonix-F $( \varepsilon _ { F } )$ uses the Joint Embedding Predictive Architecture (JEPA) for fMRI, incorporating our Temporal Adaptive Patch Embedding (TAPE) for heterogeneous TRs and geometric harmonics for cortical alignment, with the observation encoder $( \varepsilon _ { F } ^ { \prime } )$ and predictor $( \mathcal { P } )$ following standard JEPA. B. Multimodal Fusion (MF): The Harmonizer $( { \mathcal { H } } )$ fuses structural and functional latents into 1D tokens (in green), then decoder ( $\mathcal { D } _ { S }$ & $\mathcal { D } _ { F }$ ) reconstruct modality-specific latents.

## Method section

# 3 Method

The pretraining of Brain Harmony (BrainHarmonix) comprises two sequential stages (Figure 2): (1) Unimodal Encoding (UE): we first separately train modality-specific encoders for T1 (BrainHarmonix-S) and fMRI (BrainHarmonix-F). This separation allows flexible use of unpaired structural and functional data. For BrainHarmonix-S, we employ a 3D Masked Autoencoder (MAE) [15] that effectively captures structural information from the largest curation of T1 imaging datasets (given the widely adoption of MAE, readers are referred directly to Section 4.2 for implementation details). For BrainHarmonix-F, we propose two significant innovations to masked brain modeling: first, a geometric harmonics-based alignment method that pre-aligns brain dynamics with structural geometry; second, an innovative Temporal Adaptive Patch Embedding (TAPE) layer, enabling the encoder to flexibly accommodate any TR for the first time. Leveraging this unprecedented flexibility, we further introduce data augmentation techniques for fMRI time series, creating hierarchical TR values by downsampling high-resolution data. (2) Multimodal Fusion (MF): modality-specific representations are fused through a set of learnable 1D brain hub tokens. These tokens act as a representational bottleneck, explicitly trained to reconstruct both structural and functional latents, resulting in a highly compact and unified latent space for human brain morphology and function.

# 3.1 Unimodal Encoding (UE)

In this subsection, we highlight two key innovations introduced in our approach for encoding fMRI dynamics (BrainHarmonix-F). First, we propose a geometric pre-alignment between brain dynamics and geometric harmonics, leveraging the foundational constraint that brain morphology inherently imposes on functional dynamics. Second, to effectively handle datasets with heterogeneous TRs, we introduce the Temporal Adaptive Patch Embedding (TAPE) layer, which enables token generation with consistent temporal length across varying TRs. For the encoding of T1 imaging (BrainHarmonixS), readers are referred to the implementation details provided in Section 4.2.

Figure 2: Pretraining of Brain Harmony (BrainHarmonix). A. Unimodal Encoding (UE): BrainHarmonix-S $( \varepsilon _ { S } )$ learns T1 structure via a Masked Autoencoder (MAE); gray cubes represent visible patches, while purple cubes are masked and reconstructed by the decoder $( \mathcal { D } _ { S } ^ { \prime } )$ . BrainHarmonix-F $( \varepsilon _ { F } )$ uses the Joint Embedding Predictive Architecture (JEPA) for fMRI, incorporating our Temporal Adaptive Patch Embedding (TAPE) for heterogeneous TRs and geometric harmonics for cortical alignment, with the observation encoder $( \varepsilon _ { F } ^ { \prime } )$ and predictor $( \mathcal { P } )$ following standard JEPA. B. Multimodal Fusion (MF): The Harmonizer $( { \mathcal { H } } )$ fuses structural and functional latents into 1D tokens (in green), then decoder ( $\mathcal { D } _ { S }$ & $\mathcal { D } _ { F }$ ) reconstruct modality-specific latents.

# 3.1.1 Pre-alignment between brain dynamics and geometry

Recent neuroscientific research has revealed the profound relationship between brain morphology and functional dynamics, demonstrating that functional brain activity propagates as waves constrained by cortical geometry [8]. In BrainHarmonix-F, we propose to pre-align brain dynamics with morphology. Specifically, we position brain ROIs in the transformer using geometric harmonics derived from population-level cortical surface mesh, thereby enhancing the structurefunction coherence of the learned latent space of brain dynamics.

Figure 3: Geometric harmonics.

Geometric harmonics are the natural, orthogonal vibration patterns of the brain’s folded surface. Given a mesh representation $\mathcal { M }$ of a population-averaged cortical surface derived from T1 imaging, the Laplace-Beltrami operator (LBO) $\Delta _ { { \scriptscriptstyle M } }$ is constructed to capture local vertex-to-vertex spatial relationships and cortical curvature. The corresponding eigenvalue problem can then be solved as follows:

$$
\Delta _ { \mathcal { M } } \psi = - \lambda \psi , \psi _ { i } \stackrel { \downarrow } { \longrightarrow } \overline { { \psi } } _ { i }
$$

where $\psi = \{ \psi _ { 1 } , \psi _ { 2 } . . . \psi _ { i } . . . \}$ is the sequence of geometric harmonics with the corresponding eigenvalues $\lambda = \{ \lambda _ { 1 } , \lambda _ { 2 } . . . \lambda _ { i } . . . \}$ ordered regarding spatial frequency (Figure 3). Each $\psi _ { i } \in \mathbb { R } ^ { V \times \bar { 1 } }$ is further downsampled through averaging within one ROI to formulate $\overline { { \psi } } _ { i } \in \mathbb { R } ^ { N \times 1 }$ , where $V$ represents the number of vertices in the mesh and $N$ denotes the number of ROIs in a brain parcellation. First $J$ downsampled harmonics $\overline { { \psi } } _ { J } \in \mathbb { R } ^ { N \times J }$ are selected for learning positional embedding. We incorporate a learnable linear layer to transform geometric harmonics $\psi _ { J }$ into positional embeddings $E \in \mathbb { R } ^ { N \times d }$ , where $d$ denotes the embedding dimension of the transformer.

By explicitly encoding the geometric constraints into fMRI representations, we pre-align functional brain organization with cortical structure, enabling more effective integration during subsequent modality fusion. Moreover, embedding this physics-informed inductive bias, derived from populationlevel observations, can further enhance cross-subject and cross-dataset alignment.

# 3.1.2 Temporal Adaptive Patch Embedding (TAPE)

FMRI data collection spans scanners, sites and pulse-sequences that sample the BOLD signals anywhere from sub-second to several-second TRs. However, existing brain dynamics foundation models rely on a fixed TR for both pretraining and downstream tasks [4], or downsample datasets with higher temporal resolutions to match lower ones [5]. This limitation restricts their ability to incorporate diverse datasets during pretraining and adapt flexibly to downstream tasks with varying TRs. Furthermore, downsampling inevitably sacrifices finer temporal details, reducing the richness of information encoded at higher temporal resolutions. The inability of existing models to accommodate heterogeneous TRs stems from the use of a uniform patch size and a patch embedding layer with a fixed size in the transformer. When training on fMRI data

Figure 4: Temporal Adaptive Patch Embedding (TAPE). Tokens represent the same temporal duration $\tau$ . Embedding weights are correspondingly resized. Shorter time series with fewer tokens are zero-padded, with attention masks excluding padded tokens afterwards.

with diverse TRs, employing a single patch size leads each patch to inadvertently represent different temporal durations across data. The embedding layer, however, fails to accurately interpret the varying temporal extents of the input. As a result, the tokens passed to the transformer lack consistent and well-defined temporal semantics, introducing ambiguity that hampers effective modeling of brain dynamics. This limitation ultimately degrades the quality of learned representations and impairs downstream performance, particularly in capturing brain–behavior associations.

To overcome this critical limitation, in BrainHarmonix-F, we propose Temporal Adaptive Patch Embedding (TAPE) that dynamically accommodates varying TRs across fMRI data (Figure 4). We first define a consistent temporal duration $\tau$ for any token and a base embedding weight $\boldsymbol { \omega } ^ { * } \in \mathbb { R } ^ { k ^ { * } }$ corresponding to the patch size $k ^ { * }$ . Given an arbitrary fMRI time series with repetition time $\mathrm { T R } = s$ the corresponding patch size $k$ and resized embedding weights $\boldsymbol \omega \in \mathbb { R } ^ { k }$ are computed as:

$$
k = { \mathrm { r o u n d } } \left( { \frac { \tau } { s } } \right) , \omega = ( ( \boldsymbol { B } _ { k } ^ { k ^ { * } } ) ^ { T } ) ^ { \dagger } \cdot \omega ^ { * }
$$

where $\omega$ is obtained by pseudoinverse resize (PI-resize) [16], with the linear transformation matrix $B _ { k } ^ { k ^ { * } } \in \mathbb { R } ^ { k \times k ^ { * } }$ . Since different fMRI scans may vary in total duration, patchifying with temporally consistent tokens could result in a varying number of tokens across time series. If the maximum number of tokens per time series across the dataset is $m$ , any time series producing fewer tokens $( n < m )$ will be zero-padded followed by an attention mask, ensuring tokens derived from padding are excluded from attention computation (Figure 4).

Previously, no established data augmentation techniques existed for fMRI time series; our TAPE uniquely supports arbitrary TRs, enabling the first-ever augmentation by downsampling highresolution scans into diverse TRs, enhancing model performance (details in Section 4.1).

# 3.2 Multimodal Fusion (MF)

At BrainHarmonix’s MF stage, we introduce learnable 1D brain hub tokens that serve as a representational bottleneck. These tokens are trained through the attention-based model [17] to reconstruct both structural and functional latents, effectively capturing the shared information between modalities (Figure 2.B.). 1D brain hub tokens foster a unified and compact latent space that encapsulates the holistic nature of brain morphology and dynamics.

Let $\mathbf { Z } _ { S } \in \mathbb { R } ^ { N _ { S } \times d }$ , $\mathbf { Z } _ { F } \in \mathbb { R } ^ { N _ { F } \times d }$ be the modalitity-specific latents of one paired T1-fMRI produced by BrainHarmonix-S and BrainHarmonix-F, respectively, where $d$ is the common embedding dimension and $N _ { S }$ , $N _ { F }$ are the numbers of tokens in each modality. We introduce a set of $N _ { H }$ learnable continuous-valued 1D brain hub tokens $\mathbf { H } _ { 0 } \in \mathbb { R } ^ { N _ { H } \times d }$ , shared by all pairs and optimized jointly with the network in MF. At every forward pass we concatenate the hubs with the two modality sequences and feed the resulting stream to the Harmonizer transformer $( { \mathcal { H } } )$ :

$$
\mathbf { Z } _ { 0 } = [ \mathbf { H } _ { 0 } ; \mathbf { Z } _ { S } ; \mathbf { Z } _ { F } ] \in \mathbb { R } ^ { ( N _ { H } + N _ { S } + N _ { F } ) \times d } , \widetilde { \mathbf { H } } = \mathcal { H } ( \mathbf { Z } _ { 0 } ) _ { 1 : N _ { H } } \in \mathbb { R } ^ { N _ { H } \times d }
$$

where $\mathbf { Z } _ { 0 }$ is the concatenated input to $\mathcal { H }$ and $\widetilde { \bf H }$ is the hub tokens updated by $\mathcal { H }$ . Self-attention within $\mathcal { H }$ allows the 1D tokens to gather information from both structural and functional tokens, while also enabling cross-modal interactions between $\mathbf { Z } _ { S }$ and $\mathbf { Z } _ { F }$ .

Two lightweight decoders $( \mathcal { D } _ { S } , \mathcal { D } _ { F } )$ project $\widetilde { \bf H }$ back into each modality’s latent space (Figure 2.B.). Formally, our training in MF is defined as:

$$
\operatorname* { m i n } _ { \theta _ { \mathcal { H } } , \theta _ { \mathcal { D } _ { S } } , \theta _ { \mathcal { D } _ { F } } } \mathcal { L } _ { \mathrm { f u s i o n } } = \| \mathcal { D } _ { S } ( \widetilde { \mathbf { H } } ) - \mathbf { Z } _ { S } \| _ { 2 } ^ { 2 } + \| \mathcal { D } _ { F } ( \widetilde { \mathbf { H } } ) - \mathbf { Z } _ { F } \| _ { 2 } ^ { 2 }
$$

where $\theta _ { \mathcal { H } } , \ \theta _ { \mathcal { D } _ { S } } , \ \theta _ { \mathcal { D } _ { F } }$ represents the parameters in $\mathcal { H } , \mathcal { D } _ { S }$ , and $\mathcal { D } _ { F }$ , respectively. $\lVert \cdot \rVert _ { 2 } ^ { 2 }$ denotes the Mean Square Error.
