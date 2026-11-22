# 3 Methodology

## Figure caption (what the figure must convey)

Figure 2: Overall framework of proposed Sparse Diffusion Autoencoder.

## Method section

# 3 Methodology

In this section, we first introduce the proposed sparse diffusion autoencoder to discover the skeleton of spatiotemporal dynamics, namely the probe topology. Subsequently, we design a diffusion graph neural ordinary differential equation on the probe topology to model spatiotemporal dynamics. Finally, we propose the test-time adaptation strategy to dynamically sense emerging spatiotemporal patterns in long-term prediction. The overall framework is illustrated in Figure 2.

# 3.1 Sparse Diffusion Autoencoder

We introduce our approach for discovering the dynamical skeleton of complex systems, utilizing a codebook-based sparse encoder and a guided diffusion decoder.

Figure 2: Overall framework of proposed Sparse Diffusion Autoencoder.

# 3.1.1 Codebook-based Sparse Encoder

To discover the skeleton of spatiotemporal dynamics on the spatial domain, we first identify and record the rich dynamical patterns inherent in complex systems. Specifically, we maintain a codebook $C$ containing $K$ codewords for spatiotemporal dynamics, where each codeword $c \in \mathbb { R } ^ { d }$ is a $d .$ - dimensional learnable vector. For a given historical observation $\mathbf { u } \in \mathbb { R } ^ { t \times h \times w }$ , we employ an encoder $\mathcal { E }$ to encode along the time dimension, yielding a $d$ -dimensional representation vector $\dot { z } \in \mathbb { R } ^ { d \times h \times w }$ for the full-domain states. We replace the representation vector $z$ with the most similar codeword $c$ , which serves as the decoder’s input. The decoder then reconstructs the original observation $\hat { \bf { u } }$ . The encoder-decoder and the codebook are trained by minimizing the objective function [25]

$$
L = \log p ( \mathbf { u } | c ) + | | \mathbf { s g } [ \mathcal { E } ( \mathbf { u } ) ] - c | | _ { 2 } ^ { 2 } + \beta | | \mathcal { E } ( \mathbf { u } ) - \mathbf { s g } [ c ] | | _ { 2 } ^ { 2 } ,
$$

where sg indicates gradient detachment. Through this process, we effectively record the rich spatiotemporal dynamical patterns from the observation trajectories within the pretrained codebook.

In the inference stage, we first discretize the historical observation $u$ into a set of $k$ hit codewords $\{ c _ { i } \} _ { i = 1 } ^ { k }$ using pretrained encoder $\mathcal { E }$ and codebook $C$ . We define the governing region of each hit codeword $c _ { i }$ as the set of spatial grid points that are mapped to it, denoted as $u _ { c _ { i } }$ . Consequently, the full spatial domain is divided into $k$ region types by the $k$ hit codewords (a single region type might consist of dispersed patches). These $k$ regions represent $k$ local-scale spatiotemporal units. Therefore, we accordingly construct probe set $\mathcal { V } \overset { \vartriangle } { = } \{ v _ { i } \in \mathbb { R } ^ { l } \} _ { i = 1 } ^ { k }$ to represent them, where $l$ is the lookback window size.

For probe $v _ { i }$ , we select one spatial grid point from its corresponding codeword’s governing region $u _ { c _ { i } }$ as its coordinate. We use random selection here instead of averaging, ensuring that the probe falls within patches even if the patches of its region are spatially dispersed. Subsequently, we average the historical observation sequences of all grid points within ${ { u } _ { { { c } _ { i } } } }$ to aggregate them as probe states $\mathbf { v _ { i } } \in \mathbb { R } ^ { l }$ . Finally, we connect all probes to construct the topological structure $\mathcal { G } = \{ \mathcal { V } , E \}$ , and assign different weights $e _ { i j } \in E$ to each edge to characterize the spatial association strength. Specifically, edge weights $e _ { i j }$ quantify the spatial association strength from probe $v _ { i }$ to probe $v _ { j }$ . We consider the governing region $u _ { c _ { i } }$ associated with $v _ { i }$ and spatial neighborhood of every grid point within $u _ { c _ { i } }$ . We count how many grid points belonging to $v _ { j }$ ’s governing region $u _ { c _ { j } }$ appear within the combined neighborhoods of all points in ${ { u } _ { { { c } _ { i } } } }$ . This count is normalized along all probes to determine the edge weight $e _ { i j }$ . Thereby, we obtain the probe topology $\mathcal { G }$ of the spatiotemporal dynamics.

# 3.1.2 Guided Diffusion Decoder

We pretrain an unconditional diffusion model to capture the spatiotemporal patterns of the system state $u$ . Given the set of probes $\nu$ , we use these probe values $v _ { i }$ as sparse observations to guide the reconstruction by the diffusion decoder. Existing works [16, 15, 14] typically directly substitute probe values as the sparse observation $\mathcal { M } ( \boldsymbol { x } _ { K } )$ in Equation 3 to guide reconstruction. However, our approach differs in that we guide the governing regions $\boldsymbol { u } _ { c _ { i } }$ corresponding to the probes. That is, our probes represent the dynamical information of the entire governing region, not just single grid points. Therefore, we use probe value $v _ { i }$ to guide diffusion in reconstructing its governing region.

Specifically, we fill the probe value $v _ { i }$ to each grid point within its governing region ${ { u } _ { { { c } _ { i } } } }$ , serving as $\mathcal { M } ( \boldsymbol { x } _ { K } )$ in Equation 3 to guide reconstruction. Furthermore, considering the computationally intensive of the denoising process, we use the filled full-space state instead of Gaussian noise as the starting point for denoising to accelerate the diffusion sampling process.

# 3.2 Probe-graph Diffusive Predictor

Given the probe topology $\mathcal { G }$ and probe states $\mathbf { v _ { i } }$ , we now predict the spatiotemporal dynamics of the system. Specifically, we model this process as a neural diffusion process on the graph [26]

$$
\begin{array} { r l } & { h _ { t } = h _ { 0 } + \displaystyle \int _ { 0 } ^ { t } \left( \mathrm { A } \mathrm { - } \mathrm { I } \right) * h _ { \tau } d \tau , } \\ & { h _ { 0 } = \phi ( \mathbf { v } ) , } \\ & { v _ { t } = \psi ( h _ { t } ) , } \end{array}
$$

where $h _ { t }$ refers to the representation at time $t$ , $\phi$ and $\psi$ are the parameterized encoder and decoders, and A is the time-varying diffusion coefficient between probes, calculated by a parameterized attention network. To explicitly model the spatial association strength between probes, we introduce the edge weights into the calculation of the diffusion coefficient as

$$
a ( h _ { i } , h _ { j } ) = \mathrm { s o f t m a x } ( \frac { ( \mathbf { W } _ { K } h _ { i } ) ^ { \mathsf { T } } \mathbf { W } _ { Q } h _ { j } + \mathbf { W } _ { E } e _ { i j } } { d _ { k } } ) ,
$$

where $h _ { i }$ denotes the representation of the ith probe, $\mathbf { W } _ { Q } , \mathbf { W } _ { K }$ , and $\mathrm { W } _ { E }$ are learnable matrices. We employ a multi-head attention mechanism $\begin{array} { r } { \mathbf { A } = \frac { 1 } { k } \sum _ { k } \mathbf { A } ^ { k } } \end{array}$ to capture complex dynamical mechanisms.

# 3.3 Test-time Adapting Prediction

During long-term prediction, complex system dynamics exhibit continuous emergence of spatiotemporal patterns, implying time-varying dynamical spatial interactions. Therefore, we continuously update the predictor during testing to adapt to the latest spatiotemporal dynamics patterns. For a $T$ -step prediction, the prediction window is divided into $N$ sub-windows $\left\{ w _ { n } \right\} ^ { N }$ . We assume each window possesses specific spatial interactions, with a corresponding probe topology sequence $\{ \mathcal { G } _ { w _ { n } } \} ^ { N }$ . We update the probe topology at the beginning of each window through re-encoding. Specifically, at a window transition time, we decode the probe states back to full space. Following the method in Section 3.1.1, we then re-encode the probe topology $\mathcal { G }$ for the latest dynamics within the current window using encoder $\mathcal { E }$ and codebook $C$ . This topology is updated again at the next transition time.

We design a dynamic update strategy to dynamically determine the window transition time. Instead of using fixed-length sub-windows, we continuously monitor whether the recent evolution of each probe remains well-aligned with its assigned codeword in the latent space of the encoder $\mathcal { E }$ . Specifically, after each re-encoding, we obtain $k$ hit codewords $\{ c _ { i } \} _ { i = 1 } ^ { k }$ , where each $c _ { i } \in \mathbb { R } ^ { d }$ corresponds to a governing region. For each codeword, a probe $v _ { i }$ is randomly selected to represent its region and forms a probe graph $\mathcal { G }$ for prediction. At each prediction step, we compute the latent consistency score $\chi _ { t }$ by encoding the past $T$ -step trajectory of each probe $v _ { i }$ and evaluating its cosine similarity with the associated codeword $c _ { i }$ :

$$
\chi _ { t } = \frac { 1 } { k } \sum _ { i = 1 } ^ { k } \cos \left( \mathcal { E } ( v _ { i } ^ { t - T : t } ) , c _ { i } \right) .
$$

When $\chi _ { t }$ drops below a predefined threshold $\tau$ , it indicates that many probe representations have drifted away from their original latent codewords, suggesting a mismatch between the current probe partition and the evolving system dynamics. In response, we decode the probe graph of the past $T$ steps back to the full space using the diffusion decoder and recompute the probe topology via re-encoding. This strategy enables the model to adaptively reallocate codewords and update the graph structure in accordance with the varying speed and patterns of spatiotemporal evolution.

Table 1: Average performance of the trajectories predicted from different initial conditions with standard deviation from 10 runs. The best results are highlighted in bold.   
![](images/ff0f6a320f284b52104260d836bdf9f1c771881a42f3b920b7da3d1387aadf3c.jpg)
