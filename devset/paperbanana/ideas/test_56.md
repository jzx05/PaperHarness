# 3 Method

## Figure caption (what the figure must convey)

Figure 2: Overview of DiffLiG.The model takes gridded meteorological forecasts $\mathcal { X }$ , station coordinates $\mathcal { P }$ , and historical station observations $\mathcal { H }$ as input. The GeoLiquidNet module encodes temporal features for each station based on $\mathcal { H }$ and $\mathcal { P }$ . The Forecast Encoder assigns temporal attention weights across different time steps of $\mathcal { X }$ , followed by an embedding MLP to extract forecast representations. These representations are integrated by the Dynamic Edge Modulator, which constructs adaptive graph edges through edge gating, attention net, and geographic decay. The Probabilistic Forecast Diffuser generates multiple perturbed predictions to capture epistemic uncertainty. A Multi-Criteria Forecast Selector evaluates and selects the most reliable prediction among them. Finally, the selected prediction is refined by the Station Bias Module, which incorporates site-specific adjustments through an output MLP, producing the final forecast $\hat { \mathcal { Y } } = \{ \hat { y } _ { j } \} _ { j = 1 } ^ { M }$ , where $\hat { y } _ { j } \approx \overset { \ v { } ^ { - } } { y _ { j } ^ { ( + T _ { 2 } ) } }$ .

## Method section

# 3 Method

# 3.1 Problem Formulation

We address the problem of spatial interpolation from structured gridded meteorological forecasts to irregularly distributed observation stations. Our goal is to develop a lightweight and scalable graph neural network (GNN) framework that ensures physical consistency, strong spatial generalization, and the ability to model predictive uncertainty.

Formally, the model takes as input a triplet $( \mathcal { X } , \mathcal { P } , \mathcal { H } )$

• $\mathcal { X } = \left\{ \mathbf { X } ^ { ( t ) } \in \mathbb { R } ^ { C \times H \times W } \mid t = - T _ { 1 } , \ldots , 0 , \ldots , + T _ { 2 } \right\}$ denotes the gridded forecast data over $T = T _ { 1 } + T _ { 2 } + 1$ time steps. Each $\mathbf { X } ^ { ( t ) }$ is a multichannel spatial field (e.g., precipitation, wind) with $C$ variables over a regular grid of size $H \times W$ (e.g., $7 2 1 \times 1 4 4 0$ for $0 . 2 5 ^ { \circ }$ global resolution).

• $\mathcal { P } = \left\{ p _ { j } \in \mathbb { R } ^ { 2 } \ \middle | \ j = 1 , \ldots , M \right\}$ represents the spatial coordinates (latitude and longitude) of $M$ observation stations.

• $\mathcal { H } = \left\{ h _ { j } ^ { ( t ) } \in \mathbb { R } \Big | \ j = 1 , \ldots , M ; \ t = - T _ { 1 } , \dots , 0 \right\}$ contains the historical observations at each station over $T _ { 1 } + 1$ time steps (from $t = - T _ { 1 }$ to $t = 0$ ).

The objective is to learn a mapping function:

$$
\mathcal { F } : ( \mathcal { X } , \mathcal { P } , \mathcal { H } ) \longrightarrow \hat { \mathcal { V } } , \quad \mathrm { w h e r e } \quad \hat { \mathcal { V } } = \left\{ \hat { y } _ { j } \in \mathbb { R } \mid j = 1 , \dotsc , M \right\}
$$

that predicts the target variable at each station for the future time step $t = + T _ { 2 }$ . The model is trained to minimize the prediction error with respect to the ground truth:

$$
\hat { y } _ { j } \approx y _ { j } ^ { ( + T _ { 2 } ) } , \quad \forall j = 1 , \dots , M .
$$

# 3.2 DiffLiG Overview

Figure 2: Overview of DiffLiG.The model takes gridded meteorological forecasts $\mathcal { X }$ , station coordinates $\mathcal { P }$ , and historical station observations $\mathcal { H }$ as input. The GeoLiquidNet module encodes temporal features for each station based on $\mathcal { H }$ and $\mathcal { P }$ . The Forecast Encoder assigns temporal attention weights across different time steps of $\mathcal { X }$ , followed by an embedding MLP to extract forecast representations. These representations are integrated by the Dynamic Edge Modulator, which constructs adaptive graph edges through edge gating, attention net, and geographic decay. The Probabilistic Forecast Diffuser generates multiple perturbed predictions to capture epistemic uncertainty. A Multi-Criteria Forecast Selector evaluates and selects the most reliable prediction among them. Finally, the selected prediction is refined by the Station Bias Module, which incorporates site-specific adjustments through an output MLP, producing the final forecast $\hat { \mathcal { Y } } = \{ \hat { y } _ { j } \} _ { j = 1 } ^ { M }$ , where $\hat { y } _ { j } \approx \overset { \ v { } ^ { - } } { y _ { j } ^ { ( + T _ { 2 } ) } }$ .

# 3.3 GeoLiquidNet

To handle the non-stationary nature of precipitation sequences, where relevant timescales vary across weather systems[26], regions, and station density, we propose GeoLiquidOU, a module that learns spatially-conditioned time constants to adaptively control hidden state transitions. Inspired by Liquid Time-constant Networks (LTC) [15], which model time constants as input-dependent variables to capture nonlinear dynamics, GeoLiquidOU inherits this property to adaptively modulate temporal sensitivity based on each site’s historical inputs. Neuroscientific insights further support this design: the diversity of timescales in the brain reflects the dynamic nature of encoded information [41], analogous to varying temporal patterns in meteorological data. GeoLiquidOU thus integrates dynamic temporal encoding with location-aware adaptability, enhancing both interpretability and flexibility in modeling site-specific temporal patterns. Further analytical discussions on the OU-based dynamics are deferred to the Appendix E.

Formally, for a station with input sequence $h = \{ h ^ { ( 1 ) } , h ^ { ( 2 ) } , \ldots , h ^ { ( T ) } \}$ and location $\boldsymbol { p } \in \mathbb { R } ^ { 2 }$ , the module first embeds each timestep via $z ^ { ( t ) } = \phi _ { \mathrm { p r o j } } ( h ^ { ( t ) } )$ , where $\phi _ { \mathrm { p r o j } } ( \cdot )$ is a learnable projection MLP that maps the raw observation $h ^ { ( t ) }$ into a latent feature space.

A learnable location encoder $\tau ( p )$ then generates the time-step controller as:

$$
\tau ( p ) = \mathrm { S i g m o i d } ( W _ { 2 } \cdot \operatorname { t a n h } ( W _ { 1 } \cdot p ) ) + 0 . 5 ,
$$

where $W _ { 1 }$ and $W _ { 2 }$ are linear transformation matrices. The output $\tau ( p )$ serves as a positive locationdependent scaling factor that defines a site-specific time interval $\Delta t = \tau ( p ) \cdot \Delta t _ { \mathrm { b a s e } }$ .

The latent state $\mathbf { z } _ { t } \in \mathbb { R } ^ { d }$ evolves through a parameterized Ornstein–Uhlenbeck (OU) process:

$$
\Delta \mathbf { z } _ { t } = \Delta t \cdot \left[ \gamma \cdot ( \Theta ( \mathbf { z } ^ { ( t ) } ) - \mathbf { z } _ { t } ) + \pmb { \sigma } \cdot \pmb { \varepsilon } \right] ,
$$

where $\Theta ( \cdot )$ is a learnable MLP that predicts the target equilibrium state, $\gamma , \sigma \in \mathbb { R } ^ { d }$ are trainable dynamic coefficients controlling the deterministic and stochastic components, and $\varepsilon \sim \mathcal { N } ( 0 , \mathbf { I } )$ denotes Gaussian noise.

The process is initialized with ${ \bf z } _ { 0 } = \phi _ { \mathrm { i n i t } } ( h ^ { ( 1 ) } )$ , and iteratively updated over $T$ steps. The final state $\mathbf { z } _ { T }$ thus encodes the historical evolution of each site, capturing temporal dynamics modulated by its geographic location. This continuous-time formulation allows GeoLiquidNet to flexibly adapt to diverse temporal rhythms across stations, enhancing generalization and interpretability in sequence modeling.

# 3.4 Spatial Message Passing Network

To model the spatial heterogeneity and directional propagation of meteorological variables, we introduce a Spatial Message Passing Network (SMPN). It adaptively learns graph structure and edge importance through four components: edge selection, distance-aware decay, directional attention, and residual node update.

Edge Selection Mechanism. We employ a neural discriminator $\psi ( \cdot )$ to predict the existence probability of an edge based on node coordinates and their Haversine distance: $g _ { i j } = \mathcal { G } ( \psi ( [ \mathbf { p } _ { i } , \mathbf { p } _ { j } , \mathbf { \bar { \psi } } _ { d _ { i j } } ] ) )$ , where $\mathcal { G } ( \cdot )$ denotes a learnable gating function that outputs an edge existence probability. During training, a binary gate $\tilde { g } _ { i j } \in \{ 0 , 1 \}$ is sampled from $g _ { i j }$ to enable data-driven, spatially adaptive edge pruning [12, 19].

Distance-aware Decay. To reflect spatial attenuation, each edge is weighted by a decay factor $\kappa _ { i j } = \exp ( - \beta d _ { i j } ^ { 2 } )$ , where $d _ { i j }$ is the Haversine distance. The decay rate $\beta$ is learned via a bounded sigmoid function, allowing smooth, interpretable modulation of long-range influence.

Multi-head Attention. To capture directional dependencies, we design an interaction-aware attention mechanism [37, 40, 8]. For each edge, the input vector $\mathbf { e } _ { i j } = [ \mathbf { h } _ { i } \bar { \| } \mathbf { h } _ { j } \| ( \mathbf { p } _ { i } - \mathbf { p } _ { j } ) ]$ is processed by $M$ attention heads. Normalized scores $\alpha _ { i j . } ^ { ( m ) }$ determine the contribution of neighbor $j$ to $i$ , enabling asymmetric and context-sensitive aggregation [42].

Residual Update. The final propagation weight is $w _ { i j } = \tilde { g } _ { i j } \cdot \kappa _ { i j } \cdot \alpha _ { i j }$ . Messages $m _ { i j }$ are generated via $\phi _ { \mathrm { m s g } }$ and aggregated with normalization. Each node is updated via a residual MLP [7, 16]:

$$
\mathbf h _ { i } ^ { \prime } = \mathbf h _ { i } + \phi _ { \mathrm { u p d } } ( [ \mathbf h _ { i } , \bar { \mathbf m } _ { i } ] )
$$

This enables stable, fine-grained updates across two stages: first from gridded fields to stations, then among stations for local refinement.

Input: Node features $\mathbf { h } _ { i }$ , positions $\mathbf { p } _ { i }$ , number of spatial neighbors $k$ , edge gates $\tilde { g } _ { i j }$ , decay factors $\kappa _ { i j }$ , attentions $\alpha _ { i j }$

1. For each node $i$ , identify the $k$ nearest neighbors $\mathcal { N } _ { k } ( i )$ based on Haversine distance

2. Initialize $\bar { \mathbf { m } } _ { i } \gets \mathbf { 0 }$ , count $ 0$

3. For each $j \in \mathcal { N } _ { k } ( i )$ : – If $\tilde { g } _ { i j } = 1$ , compute propagation weight $w _ { i j } = \tilde { g } _ { i j } \cdot \kappa _ { i j } \cdot \alpha _ { i j }$ – Compute message $m _ { i j } = \phi _ { \mathrm { m s g } } ( [ \mathbf { h } _ { i } , \mathbf { h } _ { j } , \mathbf { p } _ { i } - \mathbf { p } _ { j } ] )$ – Accumulate: $\bar { \mathbf { m } } _ { i } + = \boldsymbol { w } _ { i j } \cdot \boldsymbol { m } _ { i j }$ ; increment count

4. Normalize: $\bar { \mathbf { m } } _ { i } \gets \bar { \mathbf { m } } _ { i } / \mathrm { c o u n t }$

5. Update node state: $\mathbf h _ { i } ^ { \prime } = \mathbf h _ { i } + \phi _ { \mathrm { u p d } } ( [ \mathbf h _ { i } , \bar { \mathbf m } _ { i } ] )$

# 3.5 Probabilistic Forecast Diffuser

To capture the inherent uncertainty of meteorological predictions and generate diverse forecast candidates, we propose a Probabilistic Forecast Diffuser. This module injects stochastic perturbations into node features and processes them through a graph-based denoising network, yielding a set of sample-level forecasts for subsequent evaluation and selection. A concise mathematical analysis explaining why the diffusion process enables recovery and amplification of extreme precipitation values is provided in Appendix F.

Sample Generation via Diffusion. Given node features $x$ and position encodings $\phi ( \mathbf { p } )$ , we generate $N$ samples by adding Gaussian noise $\varepsilon _ { i } \sim \mathcal { N } ( 0 , \sigma ^ { 2 } I )$ and passing the perturbed inputs through a graph U-Net denoiser $f _ { \mathrm { U N e t } }$ [18, 35, 1]. Each sample is constructed via residual correction:

$$
s _ { i } = \lambda \cdot x + ( 1 - \lambda ) \cdot ( x + \varepsilon _ { i } - f _ { \mathrm { U N e t } } ( x + \varepsilon _ { i } + \phi ( \mathbf { p } ) ) )
$$

Here, $\lambda \in [ 0 , 1 ]$ is a blending coefficient that controls the contribution of original versus corrected features. The result is an ensemble of spatially coherent yet diverse forecasts $\{ s _ { 1 } , \ldots , s _ { N } \}$ .

Uncertainty Estimation. We quantify prediction uncertainty for each node by computing the sample variance:

$$
u _ { j } = \frac { 1 } { N } \sum _ { i = 1 } ^ { N } ( s _ { i , j } - \bar { s } _ { j } ) ^ { 2 } , \quad \bar { s } _ { j } = \frac { 1 } { N } \sum _ { i = 1 } ^ { N } s _ { i , j }
$$

This serves as a natural metric for identifying regions of disagreement across the ensemble and guiding adaptive selection.

# 3.6 Multi-Criteria Score Selector

To extract the most plausible forecast from the generated ensemble, or combine multiple outputs into a robust final prediction, we introduce the Multi-Criteria Score Selector. This module evaluates each candidate using three scoring perspectives: semantic consensus, spatial coherence, and physical plausibility [21, 25].

1. Semantic Consensus. A self-attention mechanism is applied across all $N$ samples to estimate their mutual agreement. Each sample is assigned an attention-based consensus score, measuring its alignment with the ensemble majority.

2. Spatial Coherence. To enforce geophysical smoothness, we pass each sample through a lightweight graph convolution network that estimates the degree of spatial consistency across neighboring stations. This captures the natural continuity of meteorological variables in space.

3. Extreme Value Detection. We implement a lightweight MLP-based scoring head that focuses on detecting physically implausible or statistically extreme predictions. It penalizes samples that contain abnormal spikes, unrealistic magnitudes, or values significantly deviating from historical ranges, thereby reducing their influence during ensemble selection.

Final Selection. The above three scores are aggregated using a two-layer MLP to compute a unified quality score $q _ { i }$ for each sample. We apply a softmax over all scores to produce sample weights. The final output is selected via either hard picking (the best-scoring $q _ { i }$ ) or weighted fusion of the ensemble.

# E.2 Discrete-Time Approximation via Euler Method

To implement the update in discrete time with step size $\Delta t$ , we apply Euler’s method:

$$
\begin{array} { c } { { h [ n + 1 ] = h [ n ] + \Delta t \cdot \kappa [ \theta [ n ] - h [ n ] ] } } \\ { { = ( 1 - \alpha ) h [ n ] + \alpha \theta [ n ] , } } \end{array}
$$

where $\alpha = \kappa \Delta t \in ( 0 , 1 )$ . This update rule corresponds exactly to an Exponential Weighted Moving Average (EWMA), widely used in both time series filtering and biologically inspired computing.

# E.3 Explicit Recursion and Temporal Weighting

Unrolling the recursion across $N$ steps yields:

$$
h [ N ] = ( 1 - \alpha ) ^ { N } h [ 0 ] + \sum _ { i = 0 } ^ { N - 1 } \alpha ( 1 - \alpha ) ^ { N - 1 - i } \theta [ i ] ,
$$

where the contribution of past inputs decays exponentially. The unnormalized weight for timestep $i$ is:

$$
w _ { i } = \alpha ( 1 - \alpha ) ^ { N - 1 - i } ,
$$

and the normalized weight becomes:

$$
\bar { w } _ { i } = \frac { w _ { i } } { \sum _ { j = 0 } ^ { N - 1 } w _ { j } } = \frac { \alpha ( 1 - \alpha ) ^ { N - 1 - i } } { 1 - ( 1 - \alpha ) ^ { N } } .
$$

This shows that the discrete update implicitly applies a form of exponential memory over past $\theta$ values, where smaller $\alpha$ values yield longer memory horizons.

OU Attention Weight Distribution   
Figure 9: Visualization of OU attention weights.

# E.4 Frequency-Domain Interpretation: A Low-Pass Filter

We now analyze the above recursion as a linear time-invariant (LTI) system with input $\theta [ n ]$ and output $h [ n ]$ . Applying the $z$ -transform yields the transfer function:

$$
H ( z ) = { \frac { \alpha z ^ { - 1 } } { 1 - ( 1 - \alpha ) z ^ { - 1 } } } .
$$

Evaluating on the unit circle $z = e ^ { i \omega }$ gives the magnitude response:

$$
\left| H ( e ^ { i \omega } ) \right| = \frac { \alpha } { \sqrt { 1 - 2 ( 1 - \alpha ) \cos \omega + ( 1 - \alpha ) ^ { 2 } } } .
$$

This confirms that the system behaves as a classic first-order low-pass filter. Its key frequency characteristics are:

• Zero frequency $( \omega = 0$ ):

$$
| H ( e ^ { i 0 } ) | = \frac { \alpha } { 1 - ( 1 - \alpha ) } = 1 .
$$

This indicates full preservation of low-frequency (DC) components, allowing long-term trends to pass through unchanged.

• Highest frequency $( \omega = \pi$ ):

$$
| H ( e ^ { i \pi } ) | = { \frac { \alpha } { \sqrt { ( 2 - \alpha ) ^ { 2 } } } } = { \frac { \alpha } { 2 - \alpha } } \ll 1 .
$$

This shows that high-frequency signals (rapid temporal variations) are strongly attenuated, effectively denoising short-term fluctuations.

• General behavior: The magnitude response $| H ( e ^ { i \omega } ) |$ decreases monotonically with increasing $\omega$ . The parameter $\alpha$ controls the cutoff: smaller values of $\alpha$ lead to longer memory and stronger smoothing.

# E.5 Interpretation for GeoLiquidOU

This analysis shows that the GeoLiquidOU module dynamically adjusts the temporal sensitivity of each station by learning a site-specific decay factor $\alpha = \tau ( p ) \cdot \kappa$ , where $\tau ( p )$ is a location-aware time constant. This enables the model to function as a learnable, spatially-conditioned low-pass filter, selectively integrating temporal context based on local variability.

# F Latent-Space Noise Injection and UNet Denoising with Residual Perturbation

Let $z _ { 0 } = E ( x _ { 0 } ) \in \mathbb { R } ^ { d }$ be the latent-space representation of the original interpolated value $x _ { 0 }$ . Under the DDPM framework [18, 36], the forward diffusion (noise injection) at step $t$ is defined by

$$
z _ { t } = \sqrt { \alpha _ { t } } z _ { 0 } + \sqrt { 1 - \alpha _ { t } } \epsilon , \epsilon \sim \mathcal { N } ( 0 , I _ { d } ) ,
$$

so that

$$
z _ { t } \sim \mathcal { N } \big ( \sqrt { \alpha _ { t } } z _ { 0 } , ( 1 - \alpha _ { t } ) I _ { d } \big ) .
$$

Here, $\alpha _ { t } \in ( 0 , 1 )$ denotes the precomputed noise-schedule coefficient.

In the reverse (denoising) step, a UNet model $\epsilon _ { \theta } ( z _ { t } , t )$ is trained to predict the injected noise. Denote the prediction error by

$$
\delta = \epsilon _ { \theta } ( z _ { t } , t ) - \epsilon ,
$$

which can be modeled as a zero-mean Gaussian random vector with covariance $\sigma _ { \delta } ^ { 2 } I _ { d }$ . The corresponding one-step reconstruction in latent space is then

$$
\tilde { z } _ { 0 } = \frac { 1 } { \sqrt { \alpha _ { t } } } \Big ( z _ { t } - \sqrt { 1 - \alpha _ { t } } \epsilon _ { \theta } \big ( z _ { t } , t \big ) \Big ) = z _ { 0 } \ - \ \underbrace { \frac { \sqrt { 1 - \alpha _ { t } } } { \sqrt { \alpha _ { t } } } } _ { \Delta z } \delta .
$$

Since $\delta \sim \mathcal { N } ( 0 , \sigma _ { \delta } ^ { 2 } I _ { d } )$ , it follows that

$$
\begin{array} { r } { \tilde { z } _ { 0 } \sim \mathcal { N } \Big ( z _ { 0 } , \frac { 1 - \alpha _ { t } } { \alpha _ { t } } \sigma _ { \delta } ^ { 2 } I _ { d } \Big ) . } \end{array}
$$

Because the residual covariance $\frac { 1 - \alpha _ { t } } { \alpha _ { t } } \sigma _ { \delta } ^ { 2 } I _ { d }$ is positive definite, the reconstructed latent vector $\tilde { z } _ { 0 }$ admits nonzero variance around $z _ { \mathrm { 0 } }$ . In other words, despite denoising, the model retains a controlled stochastic perturbation in latent space, which—when subsequently decoded—enables recovery or amplification of extreme values beyond the initial interpolated range.

# G Cross-Variable Forecasting: Temperature as Input

To verify the adaptability of our model architecture to alternative meteorological variables, we conduct a parallel experiment using 2-meter temperature (T2M) fields from Pangu-Weather. While the entire model is retrained from scratch on the T2M dataset, the network structure remains unchanged.

Figure 10: Spatial Distribution of Absolute Temperature Errors. The annual mean absolute error (MAE) of 2-meter temperature predictions across China using our method DiffLiG.

Figure 11: Spatial Distribution of Relative Temperature Errors. The relative error percentage $( \% )$ of 2-meter temperature predictions, highlighting spatial performance differences across varied terrain and climate zones.

Figure 12: Scatter Plot of Predicted vs Observed Annual Mean T2M. This plot shows stationlevel comparisons between predicted and observed annual average temperatures. A best-fit line $( y = 0 . 8 6 x + 0 . 1 2 )$ is provided alongside the identity line.

Figure 13: Performance Comparison on 2-meter Temperature Prediction. Our method DiffLiG, retrained using Pangu-Weather T2M inputs, achieves the best RMSE and ACC scores among baseline methods including MGNN, GCN, and classical interpolation techniques.

# H Sensitivity to Forecast Horizon and Graph Connectivity

To evaluate the robustness and stability of our model across different forecasting and structural configurations, we conduct a series of sensitivity experiments. Specifically, we examine the impact of four critical parameters:

• Forecast lead time,   
• Retrospective window size,   
• Maximum number of edges from ERA5 grid points to stations • Maximum number of inter-station connections.

Unless otherwise specified, the model is trained with the following default configuration: forecast lead time of 1 day, retrospective window size of 5 days, a maximum of 4 connections from each ERA5 grid point to nearby stations, and up to 3 connections between observation stations. The goal of this analysis is to assess the sensitivity of model performance with respect to these parameters, thereby providing insight into the design choices behind spatial and temporal coupling strategies.

# H.1 Sensitivity to Forecast Lead Time

Figure 14: Impact of Lead Time on Forecast Accuracy.

To assess how prediction horizon affects model performance, we conduct a sensitivity analysis by varying the lead time from 1 to 7 days. As shown in Figure 14, the model retains relatively high accuracy and low RMSE at short-term forecasts. However, performance deteriorates as the prediction window extends, particularly in terms of event detection $\mathrm { T S } @ 2 \mathrm { m m } )$ . This suggests that while the model can extrapolate coarse patterns over longer horizons, precise localization of extreme events becomes more challenging.

# H.2 Impact of Backtracking Window Size

Figure 15: Forecast performance under different temporal backtracking window sizes.

Figure 15 illustrates how the backtracking window size—i.e., the number of past days used for stationlevel temporal encoding—affects forecast performance. As the window length increases, performance steadily improves across all metrics, suggesting that a longer temporal context helps capture the heterogeneous evolution of local precipitation patterns. To balance accuracy and computational efficiency, we choose a 5-day window as the default configuration.

# H.3 Impact of ERA5-to-Station Edge Connectivity

Figure 16 illustrates the impact of varying the maximum number of ERA5-to-station edges on prediction performance. As the number of edges increases, we observe consistent improvements across RMSE. However, the performance gain plateaus beyond 4 edges, indicating diminishing returns with denser spatial connections. Based on this trend, we select 4 as the default edge limit in our model configuration to balance accuracy and computational efficiency.

Impact of ERA5-Station Edge Connectivity on Forecast Performance   
Figure 16: Forecast performance across different ERA5-to-station edge limits.

Impact of Maximum Station-to-Station Connectivity on Forecast Performance

Figure 17: Forecast performance under different inter-station connectivity levels.

# H.4 Impact of Station-to-Station Connectivity

Figure 17 shows the effect of varying the number of station-to-station connections on forecast performance. Unlike the ERA5-to-station connectivity, increasing inter-station edge counts leads to only minor fluctuations in RMSE, ACC, and $\mathrm { T S } @ 2 \mathrm { m m }$ . The performance remains relatively stable across different settings, indicating that the model is less sensitive to this parameter. We therefore fix the maximum number of inter-station edges at 3 for subsequent experiments.

# I Implementation and Training Details

# I.1 Training Objective and Loss Function

The proposed graph-based forecasting framework is trained in a supervised regression setting. The objective is to minimize the discrepancy between the predicted values and ground-truth observations at meteorological stations, thereby enabling accurate station-level interpolation.

Let $\hat { y } _ { i }$ denote the predicted value and $y _ { i }$ the corresponding ground-truth observation for the $i$ -th sample across time and space. The loss function is defined as the mean squared error (MSE) over all station samples:

$$
\mathcal { L } _ { \mathrm { M S E } } = \frac { 1 } { N } \sum _ { i = 1 } ^ { N } \left. \hat { y } _ { i } - y _ { i } \right. ^ { 2 }
$$

where $N$ is the total number of training samples. This loss directly supervises the end-to-end prediction pipeline, encouraging the model to align with observed precipitation patterns across both spatial and temporal dimensions.

# I.2 Task Configuration

We formulate the task as a station-level spatial interpolation problem, where the model observes past $T _ { 1 } = 5$ days of gridded data to predict the station value at the next day $( T _ { 2 } = 1$ ). The temporal granularity is set to daily. For each target station, the maximum number of spatial edges is constrained to ensure computational efficiency and physical relevance:

• Grid-to-station connections: at most 4 ERA5 grid nodes;   
• Station-to-station connections: at most 3 surrounding stations.

We use a 7-year dataset ranging from 2016 to 2022. Specifically, we assign the years 2016–2020 for training, 2021 for validation, and 2022 for final testing. All models are implemented using the PyTorch deep learning framework.

# I.3 Training Configuration

The entire training process is conducted on a single NVIDIA RTX 4090D GPU with 24GB of memory. Each training epoch requires approximately 3 minutes. The total training spans 150 epochs and completes in about 7.5 hours. This setup demonstrates strong computational efficiency and scalability.

# I.4 Staged Training Strategy

We progressively activate key modules to stabilize training dynamics and ease inter-module adaptation. The training process follows the table 7:

# J Haversine Distance Computation

To measure the great-circle distance between two stations on the Earth’s surface, we employ the Haversine formula, which accounts for the spherical geometry of the planet.

Let the two geographic locations be denoted as $\mathbf { p } _ { i } = ( \lambda _ { i } , \phi _ { i } )$ and $\mathbf { p } _ { j } = ( \lambda _ { j } , \phi _ { j } )$ , where $\lambda$ and $\phi$ represent the longitude and latitude (in degrees), respectively. These coordinates are first converted into radians:

Table 6: Training Hyperparameters   
Table 7: Staged Training Strategy   
$$
\lambda _ { i } ^ { \mathrm { r a d } } = \lambda _ { i } \cdot \frac { \pi } { 1 8 0 } , \quad \phi _ { i } ^ { \mathrm { r a d } } = \phi _ { i } \cdot \frac { \pi } { 1 8 0 }
$$

We then compute the difference in latitude and longitude:

$$
\Delta \phi = \phi _ { j } ^ { \mathrm { r a d } } - \phi _ { i } ^ { \mathrm { r a d } } , \quad \Delta \lambda = \lambda _ { j } ^ { \mathrm { r a d } } - \lambda _ { i } ^ { \mathrm { r a d } }
$$

The Haversine formula estimates the spherical distance $d _ { i j }$ between the two points as follows:

$$
\begin{array} { l } { { a = \sin ^ { 2 } \left( \displaystyle \frac { \Delta \phi } { 2 } \right) + \cos ( \phi _ { i } ^ { \mathrm { r a d } } ) \cdot \cos ( \phi _ { j } ^ { \mathrm { r a d } } ) \cdot \sin ^ { 2 } \left( \displaystyle \frac { \Delta \lambda } { 2 } \right) } } \\ { { c = 2 \cdot \tan 2 \left( \sqrt { a } , \sqrt { 1 - a } \right) } } \\ { { d _ { i j } = R \cdot c } } \end{array}
$$

Here, $R = 6 3 7 1 { \mathrm { k m } }$ denotes the average radius of the Earth.

# K Baseline Method Descriptions

To evaluate the effectiveness and generalizability of our proposed framework, we compare against a broad set of baseline models, categorized into four methodological groups. These baselines cover a range of paradigms from classical statistical interpolation to advanced neural forecasting models.

(1) Traditional Interpolation Methods. We include four classic spatial interpolation techniques widely used in geostatistics and meteorology:

• Nearest Neighbor assigns each station the value of the closest grid point without smoothing, often leading to abrupt spatial transitions.

• Linear Interpolation assumes uniform variation between nearby points, but does not capture spatial correlation or terrain effects.   
• Inverse Distance Weighting (IDW) assigns weights inversely proportional to distance, introducing smooth decay but lacking adaptivity to local density or directional features.   
• Ordinary Kriging (OK) estimates station values using spatial covariance models (variograms), providing statistically grounded predictions but requiring stationarity assumptions and manual variogram fitting.

While these methods are computationally efficient and interpretable, they rely on static spatial assumptions, lack learnable parameters, and do not account for temporal context or spatial heterogeneity, resulting in degraded performance over complex terrains or data-sparse regions.

(2) Graph Neural Network (GNN) Models. GNNs provide a flexible framework for modeling spatial relationships among stations by learning representations through message passing:

• GCN [19] applies localized spectral convolutions on fixed station graphs, but tends to oversmooth signals across the network.   
• GAT [38] introduces attention mechanisms to weigh neighbor importance, improving expressiveness but still relying on static edges. GraphSAGE [14] supports inductive learning via sampled aggregation, yet assumes homogeneous information flow across all regions.   
• KCN [3] combines kernel-based weighting with graph convolutions to capture geostatistical structure, but uses fixed kernels and non-adaptive connectivity.

Despite their spatial modeling strengths, these GNNs often employ fixed topologies and uniform propagation rules, which limit their ability to adjust to station-specific characteristics and introduce oversmoothing in high-resolution prediction tasks.

(3) Physics-Inspired and Multimodal Graphs. We also include two architectures that incorporate physical priors or multimodal inputs:

• MeshGraphNet [31] learns graph-based simulators aligned with physical PDEs, capturing spatial continuity but requiring large data and stable mesh structures. • MGNN [39] constructs heterogeneous graphs combining reanalysis grids and observational stations, enabling multimodal fusion but still relying on predefined graph rules and lacking dynamic edge adaptation.

These models offer better spatial fidelity than standard GNNs but often inherit rigid structures or handcrafted designs, limiting flexibility in highly heterogeneous or evolving forecast settings.

(4) Generative and Transformer-Based Spatial Models. To assess uncertainty modeling and spatial diversity, we include:

• Diffusion Models [18] generate samples via iterative noise reversal, allowing diverse outputs but often requiring long sampling chains and lacking explicit graph structure. • Vision Transformer (ViT) [11] applies global self-attention over spatial patches, capturing long-range dependencies but prone to global averaging, which may obscure local extremes or abrupt transitions.

These models demonstrate strong generative capacity, yet often lack station-aware structure and may smooth over localized variations, making them less suitable for fine-grained, heterogeneous interpolation tasks.

Together, these baselines form a representative and challenging benchmark suite, allowing us to assess not only interpolation accuracy but also spatial adaptivity, generalization capacity, and robustness to heterogeneity.

# L Evaluation Metrics

We adopt three widely used metrics to evaluate interpolation and prediction accuracy for station-level precipitation: Anomaly Correlation Coefficient (ACC), Root Mean Square Error (RMSE), and Threat Score (TS) under a $2 \mathrm { m m }$ threshold. The formal definitions are provided below.

Given the true values $y _ { i }$ and predicted values $\hat { y } _ { i }$ at each location $i$ , we define their respective climatological means $\bar { y } _ { i }$ and $\bar { \hat { y } } _ { i } { \mathrm { : } }$ as the multi-year averages over a reference period for the observed and predicted data, respectively. The anomaly correlation coefficient (ACC) is then computed as:

$$
\mathrm { A C C } = \frac { \sum _ { i } ( y _ { i } - \bar { y } _ { i } ) ( \hat { y } _ { i } - \bar { \hat { y } } _ { i } ) } { \sqrt { \sum _ { i } ( y _ { i } - \bar { y } _ { i } ) ^ { 2 } } \cdot \sqrt { \sum _ { i } ( \hat { y } _ { i } - \bar { \hat { y } } _ { i } ) ^ { 2 } } }
$$

ACC measures the pattern similarity between predicted and observed anomalies, accounting for inter-location variance.

Root Mean Square Error (RMSE). RMSE evaluates the overall deviation between predictions and ground truth, and is defined as:

$$
\mathrm { R M S E } = \sqrt { \frac { 1 } { N } \sum _ { i = 1 } ^ { N } ( y _ { i } - \hat { y } _ { i } ) ^ { 2 } }
$$

where $N$ is the total number of evaluated samples. RMSE is sensitive to large errors and commonly used in regression tasks.

Threat Score at 2mm $( \mathbf { T S } @ 2 \mathbf { m } \mathbf { m } )$ . To assess the model’s ability to detect light to moderate precipitation events, we calculate the Threat Score (TS) under a fixed threshold of $2 \mathrm { m m / d a y }$ :

$$
\mathrm { T S } @ 2 \mathrm { m m } = \frac { \mathrm { T P } } { \mathrm { T P } + \mathrm { F N } + \mathrm { F P } }
$$

where TP (true positives), FN (false negatives), and FP (false positives) are determined based on thresholded binary classification:

$$
\mathrm { T P } = \sum _ { i } \mathbf { 1 } [ y _ { i } \geq 2 \wedge \hat { y } _ { i } \geq 2 ] , \quad \mathrm { F N } = \sum _ { i } \mathbf { 1 } [ y _ { i } \geq 2 \wedge \hat { y } _ { i } < 2 ] , \quad \mathrm { F P } = \sum _ { i } \mathbf { 1 } [ y _ { i } < 2 \wedge \hat { y } _ { i } \geq 2 ]
$$

TS reflects the model’s event-level accuracy in a binary detection task and is widely used in precipitation forecast verification.

# M License and Attribution Details

This study uses several existing assets whose licenses and usage terms are properly acknowledged and respected:

• Model License. The proposed model will be released under the CC-BY 4.0 license upon publication.   
Baselines. All baseline models used in our experiments are implemented based on opensource releases from their original papers. We cite the corresponding works in our main text, and all implementations respect the original licenses provided by their authors.   
ERA5 Data. We use the hourly precipitation product from the ERA5 reanalysis dataset, provided by the European Centre for Medium-Range Weather Forecasts (ECMWF). This dataset is publicly accessible via the [Copernicus Climate Data Store](https://cds.climate.copernicus.eu/) and is licensed under CC-BY 4.0. We use the version released in 2022.

• CMA Observation Data. The ground truth observation data from the China Meteorological Administration (CMA) is not publicly available. Access to this dataset was granted to us through proper institutional authorization.

No scraped, re-packaged, or third-party datasets outside of these sources are used in this study.
