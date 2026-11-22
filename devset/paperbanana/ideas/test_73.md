# 3 Weight Bias Correction for Activation Alignment

## Figure caption (what the figure must convey)

Figure 2: A summary of Any-Precision’s and our training pipeline.

## Method section

# 3 Weight Bias Correction for Activation Alignment

Activation distribution mismatch in multi-bit networks. As discussed in Section 2, multi-bit networks often suffer from mismatched activation distributions across bit-widths. To isolate the source of this mismatch, we decompose the post-convolutional activation into two components: the quantized input activation and the quantized weight. To simplify the analysis, we fix the input activation to a specific precision (e.g., 4-bit). Under this setup, any observed variation in the output can be attributed solely to the quantized weights, thereby reducing the problem to a single source of quantization noise.

In Fig. 3(a), we visualize the post-convolutional activations of ResNet-50 for bit-widths $b \in B =$ $\{ 2 , 3 , 5 \}$ using a batch of ImageNet examples. Although the input activation is fixed, the output distributions vary noticeably across bit-widths. This indicates that the differences can be attributed to quantization-induced bias in the weights. Fig.3(b) supports this explanation by showing that the quantized weights exhibit clear scale distortions compared to the original weights. This observation is consistent with prior observations of [2, 28], which highlight the presence of systematic bias introduced during quantization.

Many multi-bit networks [13, 18, 8] address this activation mismatch problem by training separate BN parameters for each bit-width to independently correct activation distributions. As illustrated in Fig. 3(a), this approach successfully aligns BN outputs across different precisions. While effective, aligning output activations typically requires access to the training data and additional forward/backward passes, which incurs additional training overhead.

Bias correction for quantized weights. Instead of rectifying the output activations, we address the bias at its source by aligning the quantized weights prior to convolution. By doing this, we can match activation outputs across bit-widths just by correcting the weights during the initial training stage, without having to explicitly match the activations themselves. As a result, BN layers can be shared across all bit-widths, as shown in Fig. 2, avoiding the additional overhead of calibrating separate BN layers. It is important to note that this correction is performed under a fixed activation bit-width (e.g., 4 bits), meaning that aligning the weights directly translates to more consistent activation outputs across different bit-widths. Specifically, we adjust the quantized weight vector ${ \bf w } _ { q }$ with respect to their full-precision counterpart w, and compute the corrected weights ${ \bf w } _ { q } ^ { \prime }$ as follows:

$$
{ \mathbf { w } _ { q } } ^ { \prime } = \sqrt { \frac { \mathbb { V } [ \mathbf { w } ] } { \mathbb { V } [ \mathbf { w } _ { q } ] } } ( \mathbf { w } _ { q } + ( \mathbb { E } [ \mathbf { w } ] - \mathbb { E } [ \mathbf { w } _ { q } ] ) ) ,
$$

where $\mathbb { E } [ \cdot ]$ and $\mathbb { V } [ \cdot ]$ denote the expectation and variance, respectively. This weight alignment enables multiple child models to share a single set of BN parameters with minimal interference. To compensate for residual discrepancies not fully addressed by bias correction, we additionally apply BN adaptation [29]. While adjusting running statistics has been proven to be effective in fixed-quantized networks [30], its use in multi-bit networks [5] remains limited and often lacks clarity on when it is applied (e.g., applied at every epoch in [5], which is unnecessary). Applying BN adaptation once at the final training stage as shown in Fig. 2, is sufficient to correct the running mean and variance for each bit-width, achieving optimal performance without additional overhead.
