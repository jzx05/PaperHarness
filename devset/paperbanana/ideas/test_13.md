# 4.1 Architecture

## Figure caption (what the figure must convey)

Figure 1: AION-1 integrates 39 different data modalities — multiband images, optical spectra, and various properties and measurements — into a single model usable for a wide range of downstream applications. It implements a two-step process: first, bespoke tokenization strategies that homogenize the diverse scientific data, followed by multimodal masked modeling that learns how different observations relate, inducing a deep understanding of the underlying physical objects. Astronomers can then leverage AION-1’s rich astrophysical understanding for a variety of downstream tasks.

## Method section

# 4.1 Architecture

We adopt a Transformer-based encoder-decoder framework suitable for the multi-modal masked prediction (see Figure 1). Beyond a standard encoder-decoder architecture, we emphasize below

the modality specific embedding scheme needed at the input of both the encoder and decoder to implement our objective.

Concretely, each modality $i \in \{ 1 , \ldots , M \}$ has its own token embedding $\mathrm { E m b e d } _ { i } ( \cdot )$ , a learnable modality embedding $\mathbf { m } _ { i }$ , and positional embedding $\mathbf { p } _ { t }$ for token position $t$ . Then, for an observed token from modality $i$ , $\boldsymbol { x } _ { t } ^ { i }$ , the full embedding is given by

$$
{ \bf e } _ { t } ^ { ( \mathrm { e n c } ) } = \mathrm { E m b e d } _ { i } ( x _ { t } ^ { i } ) + { \bf m } _ { i } + { \bf p } _ { t } .
$$

In the decoder, we feed information on the target we are querying tokens for, without providing their value:

$$
{ \bf e } _ { t } ^ { ( \mathrm { d e c } ) } = { \bf m } _ { i } + { \bf p } _ { t } ,
$$

omitting any direct lexical embedding $\operatorname { E m b e d } _ { i } ( x _ { t } )$

In our implementation we use a different modality embedding $\mathbf { m } _ { i }$ for each modality and each source to identify the unique combination of data type and associated provenance metadata. In other words, two astronomical images from two different instruments will have two different modality embeddings even though they are both images. This is to provide the model with important provenance information which implicitly encodes aspects of data quality and resolution of the observations.

# 4.2 Modality Masking Strategy

A key consideration is to select which tokens become inputs (observed) vs. outputs (predicted) for each modality during training. We find that the dirichlet sampling from the original 4M implementation is ineficient when dealing with modalities that vary widely in length, and therefrore results in a high frequency of mostly empty batches. Therefore, we follow a simplified approach:

Input Token Budget We select a global input token budget $B$ . To populate the budget, we randomly pick one modality, and then uniformly randomly select a number of tokens for inclusion from that modality. We then fill the remaining budget by uniformly sampling tokens from the other modalities.

Output Token Budget. For the remaining unselected tokens, we choose the number of tokens to predict for each modality by sampling from a Beta distribution skewed toward zero, which draws down the number of output tokens per sample, aligning with the eventual distribution of output tokens under a cosine schedule iterative sampling (e.g., in MaskGIT-style), ensuring that inference-time usage patterns are well covered during training. Similar to the input, one modality is chosen to drawn an unconstrained number of tokens first, and the rest are filled by uniform random draws from the remaining modalities.

# C.1.2 Architecture and quantization.

Subsampled Linear Projection Given a batch of images, $\mathbf { x } \in \mathbb { R } ^ { B \times C \times H \times W }$ (batch by channels by height by width), we project it to a higher-dimensional space of size $\dim _ { \operatorname { o u t } } \approx 6 C$ using

$$
\hat { \mathbf { x } } = \alpha ( \mathbf { m } _ { c } ) \big ( \tilde { \mathbf { x } } W + b \big ) ,
$$

with learnable $W \in \mathbb { R } ^ { C \times \mathrm { d i m _ { o u t } } }$ and $b \in \mathbb { R } ^ { \mathrm { d i m _ { o u t } } }$ . The scale factor $\alpha ( \mathbf { m } )$ keeps the feature norm invariant to missing channels. The projection is inverted after decoding. We introduce the subsampled linear projection to expand each image into a higher-dimensional embedding that disentangles survey-specific channel information while preserving feature norms even when some bands are missing.

Autoencoder Once subsampled, we feed the output of the subsampled linear projection, which is now a 54-dimensional image, into a ResNet-based autoencoder. Specifically, we use the $\mathbf { M a g V i T }$ architecture adapted from [77], in which we remove transformer blocks. The encoder therefore consists of 2 downsampling ResNet blocks, which reduce the dimensionality of the input image by a factor of 16, resulting in a laten space that is $2 4 \times 2 4 \times 5 1 2$ ; this is compressed to $d = 4$ dimensions before being fed to the quantizer. The output of the quantizer is then projected back to 512 dimensions, before being upsampled in the decoder. In total, the ResNet-based autoencoder has roughly 50M learnable parameters.

Quantizer At the bottleneck of the tokenizer, we quantize features into a discrete set of codes. We experiment with multiple approaches, but empirically, we find that Finite Scale Quantization [FSQ; 42] yields the best performance in terms of reconstruction fidelity and training stability. Further, to explore the trade-off between reconstruction loss and codebook utilization, we vary the codebook size from smaller (e.g., $2 ^ { 4 }$ ) to larger (e.g., $2 ^ { 1 4 }$ ) - following the recommended configurations in the FSQ paper - and observe that a size of $2 ^ { 1 2 }$ offers a desirable balance: the reconstruction loss plateaus with larger codebooks, while code usage remains sufficiently high to avoid underfitting with smaller codebooks; see Figure 8 for reference. Consequently, our final configuration employs FSQ with codebook levels of $\smash { n _ { i } = \{ 8 , 5 , 5 , 5 \} }$ , equating to a rough size of $2 ^ { 1 2 }$ codes.

Figure 8: Tokenizer Codebook Scaling: We present the image tokenizer reconstruction error (MSE) as a function of FSQ quantizer size. We choose $2 ^ { 1 2 }$ as our ultimate codebook size for images, as it reconstruction loss appears to plateau around this point.

# C.1.3 Loss Function and Per-band Weighting

The tokenizer is trained using an inverse-variance-weighted Gaussian negative log-likelihood (NLL) that leverages our prior knowledge of the noise properties in each image, as reported by the data

Figure 9: Image Tokenizer Performance: Reconstruction quality of the image tokenizer on three representative Legacy Survey images. The columns show, left to right, the original image, the reconstruction from the tokens, the reconstruction from the Legacy Survey tractor, the $r$ -band residual for the tokenizer, and the $r$ -band residual for the tractor.

generation pipelines. The NLL is given by:

$$
{ \mathcal { L } } _ { \mathrm { N L L } } = \sum _ { i } { \frac { 1 } { 2 } } \parallel \Sigma _ { 1 } ^ { - { \frac { 1 } { 2 } } } \mathbf { m } _ { i } \left( \mathbf { x } _ { i } - \mathrm { D e c } _ { \theta } ( \mathrm { E n c } _ { \phi } ( \mathbf { x } _ { i } ) ) \right) \parallel _ { 2 } ^ { 2 }
$$

where $\mathbf { x } _ { i }$ is the input image, $\Sigma _ { i }$ is the diagonal noise covariance provided by the imaging pipeline, accounting for background and shot noise from bright sources, and $\mathbf { m } _ { i }$ is the survey pipeline mask which removes masked pixels in the image.

# C.1.4 Training Details

We train with the image tokenizer using the Adam [30] optimizer with a learning rate of $5 \times 1 0 ^ { - 4 }$ on batches of 256 images, sampling LS:HSC at a 20:1 ratio to reflect the relative size of the two datasets. The learning rate is warmed up over 1k steps before being decayed for $4 0 0 \mathrm { k }$ steps using a cosine decay. Training converges in ${ \sim } 5 $ days on 4 × NVIDIA H100 GPUs, yielding a final reconstruction score of $\mathcal { L } _ { \mathrm { N L L } } = 0 . 0 0 7 7 5$ . We show some representative samples of the tokenizer’s reconstruction quality in Figure 9, and include reconstructions from the Legacy Survey pipeline tractor for comparison.

# C.2 Multi-Survey Spectrum Tokenizer

# C.2.1 Preprocessing

Each input spectrum provides (i) observed-frame flux density per unit wavelength $\mathbf f ( \lambda )$ , (ii) inverse standard deviation $\mathbf { i s t d } ( \lambda )$ , and (iii) a per-pixel mask $\mathbf { m } ( \lambda )$ . Our tokenizer ingests heterogeneous measurements drawn from both DESI and SDSS. For each survey, we compute a robust median flux ˜f (ignoring masked pixels), use a $\log _ { 1 0 }$ range compression, and quantize it with a 1-D scalar tokenizer (codebook size $= 1 0 2 4 ,$ ). We then normalize f and istd by $\tilde { \mathbf { f } }$ and stack them into a 2-channel array. The array is linearly interpolated onto a fixed latent grid of 8704 points covering $3 5 0 0 { - } 1 0 4 6 2 . 4 \mathring \mathrm { A }$ at $0 . 8 \mathring \mathrm { A }$ spacing; this common grid is then shared between SDSS and DESI, and removes survey-specific wavelength/dispersion differences.

Figure 10: Spectrum Tokenizer Performance: Reconstruction quality of the spectrum tokenizer on two representative DESI EDR spectra. Top panels show the normalized flux as a function of wavelength, with original input (black) and reconstructed output (red) overlaid. Bottom panels show the residuals in units of the input uncertainty $( \sigma )$ .

# C.2.2 Architecture & Quantization

Autoencoder The stacked spectrum flux and inverse standard deviation $\mathbf { x } \in \mathbb { R } ^ { B \times 2 \times 8 7 0 4 }$ is encoded by a 4-stage ConvNeXt-V2 backbone [75], consisting of an initial downsampling stack composed of a $4 \times 4$ convolution and LayerNorm, followed by three downsampling stacks of $2 \times 2$ convolutions and LayerNorms. Each of the four downsampling stacks is followed by multiple ConvNeXt V2 processing blocks. This compresses the spectrum into a $2 7 3 \times 5 1 2$ latent space, which is then further downsampled to 10 dimension before being fed to the quantizer; this dimensionality is chosen to conform to the $2 ^ { 1 0 }$ codebook size used by the quantizer. Like with the image, these steps are inverted during the decoding part of the autoencoder.

Quantizer We use a Look-up-Free Quantizer [LFQ; 78] with an embedding dimension of ten (equating to a codebook size of 1024 codes) to convert the latent sequence into discrete codes. Contrary to the images, we find here here that LFQ quantization slightly outperforms FSQ for the spectrum.

# C.2.3 Losses

For each spectrum we project the decoder output back to its native wavelength grid and apply three losses:

1. Flux likelihood. Gaussian NLL weighted by inverse variance $w ( \lambda )$ , identical to Eq. (5).   
2. Mask accuracy. Binary cross-entropy between the predicted reliability map $\hat { \mathbf { m } } ( \lambda )$ and the ground-truth mask $\mathbf { m } ( \lambda )$ .   
3. Commitment. LFQ commitment loss with weight $\beta _ { \mathrm { q } } = 0 . 2 5$ .

# C.2.4 Training Details

We train with using the AdamW optimizer with a constant $1 0 ^ { - 4 }$ learning rate, a 0.1 weight decay penalty, and a global batch size of 128. Training for $2 1 5 \mathrm { k }$ steps ${ \sim } 2 4$ hours on 4 × NVIDIA H100) yields a token reconstruction $R ^ { 2 } = 0 . 9 9 4$ and a mean mask AUC of 0.92. Reconstruction quality on two representative spectra from DESI are shown in Figure 10.

# C.3 Scalar Tokenizer

While the scalar values could be quantized directly, equal width binning directly in the data space would lead to an uneven probability mass assignment and potentially imbalance training. Therefore, we map every scalar value to a unit normal Gaussian before quantization. To that end, we first need

to tabulate the empirical cumulative distribution function $F _ { x }$ on the training set5. Once tabulated, we map a scalar value $x _ { i }$ to a standard normal variate via

$$
z _ { i } = \Phi ^ { - 1 } \bigl ( F _ { x } ( x _ { i } ) \bigr ) ,
$$

where $\Phi ^ { - 1 }$ is the inverse CDF of $\mathcal { N } ( 0 , 1 )$ . Because $z \sim \mathcal { N } ( 0 , 1 )$ , equal-width binning in $z$ -space allocates the same probability mass to every bin, automatically adapting to long tails or sharp peaks in the original distribution. Each Gaussianised scalar $z _ { i }$ is quantised independently with an FSQ codebook of $K = 1 0 2 4$ centroids. Centroids are fixed a priori: we place them at the $K$ equally spaced quantiles of the standard normal, i.e. $c _ { k } = \Phi ^ { - 1 } \big ( ( k - \textstyle \frac { \cdot } { 2 } ) / { K } \big )$ . No parameters are learned and no loss is required. To recover an approximate scalar value $\hat { x } _ { i } ^ { - }$ from its token $c _ { i }$ ,

$$
\hat { x } _ { i } ~ = ~ F _ { x } ^ { - 1 } \big ( \Phi ( c _ { i } ) \big ) .
$$

With $K = 1 0 2 4$ bins the median absolute reconstruction error is below typical measurement uncertainties, ensuring that tokenisation fidelity is sufficient for downstream tasks while keeping the representation compact and parameter-free. Note that for some of the scalars with large dynamic ranges, we also apply a $\log _ { 1 0 }$ or arcsinh transform before CDF mapping and tokenization. We apply the scalar tokenizer to the following scalars from each survey:

• Legacy Survey: $\{ g , r , i , z \}$ fluxes, WISE W1-W4 fluxes, $E ( B - V )$ extinction, ellipticity components $( e _ { 1 } , e _ { 2 } )$ , circularized half-light radius $R _ { \mathrm { e f f } }$ .   
• HSC: $\{ g , r , i , z , y \}$ fluxes, shape tensor components.   
• SDSS & DESI: pipeline-reported redshift $( z )$ .   
• Gaia: 110 BP/RP coefficients, parallax, sky coordinates (ra, dec), $G$ , BP, RP fluxes.

# C.4 Scalar Field Tokenizer

In addition to images, we included an additional tokenizer specialized for scalar maps with values in $[ 0 , 1 ]$ . This tokenizer is particularly adapted to handle segmentation maps, but could also be used to generate any property map scaled between 0 and 1, such as Star Formation Rate maps derived from Integral Field Spectroscopy.

# C.4.1 Data & Preprocessing

The scalar field tokenizer was trained to autoencode a mixture of 5 categories of normalized singlechannel images derived from Legacy Survey photometry: RGB cutouts converted to grayscale; individual red, green, and blue channels from the RGB cutouts; and an ‘object mask’ indicating the silhouettes of sources detected in each cutout. The object mask is generated from the Tractor model photometry included in the Legacy Survey data release. The Tractor classifies each detected source as one of 5 morphological types and fits a corresponding elliptical surface brightness model to the light emitted by the source. After fitting, parameters can be extracted from the surface brightness profile to define a centered ellipse enclosing $50 \%$ of the total emission from a given source. We generate an object mask for each cutout by painting such ellipses onto a null background for all sources detected in the cutout. The ellipses are filled with a constant value selected from $\{ 0 . 2 , 0 . 4 , 0 . 6 , 0 . 8 , 1 . 0 \}$ which corresponds to the morphological type.

# C.4.2 Architecture & Quantization

Autoencoder We base our architecture on VQ-VAE [67]; the encoder is comprised of a stack of 3 convolutional downsampling layers followed by 2 residual blocks, and this arrangement is mirrored in the decoder (with upsampling transpose convolutions replacing the downsampling convolutions). The downsampling convolutions have kernel size 4, stride 2, padding 1, and $1 2 8 / 2 5 6 / 5 1 2 \mathrm { l }$ ernels, respectively. Each residual block consists of a sequence of 2 convolutional layers separated by a batch norm layer, where the convolutions have kernel size $3 / 1$ , stride 1, and padding $1 / 0$ , respectively. All layers are ReLU-activated.

Quantizer We use a Finite Scale Quantizer [42] to quantize 4-dimensional codes with $n _ { \mathrm { d i m } } =$ $\{ 8 , 5 , 5 , 5 \}$ discrete levels available in the respective dimensions, yielding a codebook size of 1000.

# C.4.3 Training Details

This tokenizer was optimized under a mean squared error objective using the AdamW optimizer with the weight decay parameter set to 0.01. The model was trained with batch size 256 for 114,000 steps at a base learning rate of $1 0 ^ { - 4 }$ . The base learning rate was modified by a linear warmup phase in the first 1,000 steps and a cosine decay over the final 72,000 steps. The model weights were updated as an exponential moving average of previous values with a decay parameter of 0.9999. Under these conditions, the loss converged to $\mathcal { L } _ { \mathrm { M S E } } \approx 0 . 0 0 1 7$ .

# D Details on Generative Capabilities

AION-1 is a generative model: once pretrained, it represents the joint distribution of all 39 tokenised modalities. At inference time we can therefore draw posterior samples of any modality in the training set by passing the appropriate query tokens and iteratively resampling them conditioned on the visible context. To generate these posteriors, we perform the following steps.

First, we pass the query modality through its appropriate tokenizer, producing a set of input tokens $\mathbf { x } ^ { \mathrm { i n } } { = } \left( x _ { 1 } , \ldots , x _ { N _ { \mathrm { i n } } } \right)$ . These are passed to the AION-1 encoder, while the decoder receives a sequence of query tokens $\mathbf { x } ^ { \mathrm { q r y } } = ( x _ { N _ { \mathrm { i n } } + 1 } , \dots , x _ { N } )$ whose values are to be inferred. At test-time we need samples from

$$
p _ { \theta } \big ( \mathbf { x } ^ { \mathrm { q r y } } \mid \mathbf { x } ^ { \mathrm { i n } } \big ) \ = \ \prod _ { j \in \mathcal { Q } } p _ { \theta } \big ( x _ { j } \mid \mathbf { x } ^ { \mathrm { i n } } \big ) ,
$$

where $\mathcal { Q }$ indexes the query positions and $p _ { \theta }$ is the categorical distribution produced by the frozen decoder. To perform this sampling, we follow the ROAR generation scheme introduced in 4M [44]: at each iteration $t$ we

1. Draw a fresh random permutation $\pi _ { t } : \mathcal { Q } _ { t }  \mathcal { Q } _ { t }$ of the still-unknown query indices $\mathcal { Q } _ { t }$ ;

2. Reveal the first $\rho _ { t } = \lfloor r ^ { t } \rfloor \mathcal { Q } _ { t } \rfloor .$ positions of this permutation,

$$
S _ { t } ~ = ~ \{ \pi _ { t } ( 1 ) , \ldots , \pi _ { t } ( \rho _ { t } ) \} ;
$$

3. Sample those tokens once from the model,

$$
\begin{array} { r } { \boldsymbol { x } _ { j } ^ { ( t ) } \sim p _ { \theta } \big ( \cdot \big | \mathbf { x } ^ { \mathrm { i n } } \cup \mathbf { x } _ { \mathcal { Q } _ { t - 1 } \setminus S _ { t } } ^ { ( t - 1 ) } \big ) , \quad j \in \mathcal { S } _ { t } ; } \end{array}
$$

4. Promote them to inputs: $\mathbf { x } ^ { \mathrm { i n } }  \mathbf { x } ^ { \mathrm { i n } } \cup \{ x _ { j } ^ { ( t ) } \} _ { j \in S _ { t } }$ and update $\mathcal { Q } _ { t + 1 } = \mathcal { Q } _ { t } \backslash \mathcal { S } _ { t }$

With a decay factor $r \in [ 0 , 1 )$ the number of unresolved tokens drops exponentially, so the full sample is generated in $T = \mathcal { O } ( \log | \mathcal { Q } | )$ decoder calls. After sampling is complete, every query token is routed back through its modality-specific tokenizer to recover the original data representation. Repeating the entire ROAR loop $M$ times with a non-zero sampling temperature $\tau > 0$ yields $M$ i.i.d. draws $\{ \hat { \mathbf { x } } ^ { ( k ) } \} _ { k = 1 } ^ { M }$ from the conditional distribution in Equation 7.

Importantly, we note that these draws are plausibility samples from the decoder’s categorical outputs under an iterative reveal schedule; they are not guaranteed to be well-calibrated joint posteriors for sequences of tokens longer than a single token. We discuss this limitation in further detail in subsec:limitations.

# E Details on Galaxy and Stellar Parameter Inference

Data (Galaxy Parameter Inference). For inferring galaxy parameters, we use the data from the PRObabilistic Value-Added Bright Galaxy Survey (PROVABGS) [24], which provides derived physical properties from galaxy photometry and spectroscopy using a Bayesian Spectral Energy Density (SED) physical model. In particular, we extract:

• $z$ : Redshift of the galaxy • $Z _ { \mathrm { m e t } }$ : Metallicity • $M _ { * }$ : Stellar mass • $t _ { \mathrm { a g e } }$ : Stellar population age • SFR: Star formation rate

We cross-match these galaxies with the Legacy Survey [16] imaging and photometry in the southern hemisphere and DESI spectroscopy [2]. Then, we apply several quality cuts to ensure reliable parameter estimates. In particular, we remove any objects with $M _ { * } < 0$ as well as objects with any unphysical photometric magnitudes $( m < 0$ ). After these cuts, we arrive at a relatively clean sample of $\approx 1 0 0 , 0 0 0$ galaxies suitable for testing and validating our inference pipeline.

To accommodate the large dynamic range in certain parameters, we take the logarithm of both $Z _ { \mathrm { m e t } }$ and $M _ { * }$ . We also convert SFR into the specific star formation rate (sSFR), given by

$$
\mathrm { s S F R } \ = \ \log { \frac { \mathrm { S F R } } { M _ { * } } } ,
$$

which is often more insightful for characterizing the relative growth of stellar mass in the galaxy.

Data (Stellar Parameter Inference). The Gaia dataset that we train AION-1 on is a subset of the available data in Gaia DR3. We cross-match this subset with DESI to produce the sample for which we evaluate stellar parameter inference. The training set and validation sets consist of the cross-matched stars belonging to the training and validation healpixes during pretraining to ensure that the validation is performed on stars that AION-1 has not seen during pretraining.

While the MMU dataset for DESI provides stellar spectra, we turn to the catalog of [80] (hereafter Z24) for stellar parameters. Z24 uses a data-driven method with regularization from physical models to provides estimates for basic stellar parameters like $T _ { \mathrm { e f f } }$ , $\log g$ , and $\mathrm { [ F e / H ] }$ , as well as for various abundances [X/Fe] from DESI spectra.

Models. We perform parameter inference by training linear models on top of AION-1 embeddings. Given some data inputs, we first tokenize them, then extract the corresponding embeddings from the pretrained and frozen AION-1 encoder. We experiment with both mean-pooling and cross-attention to compress the sequence dimension of the embeddings before applying a linear projection layer to the channel dimension to produce estimates for each quantity of interest.

Data Fusion. We train all downstream models on various input combinations as a demonstration of data fusion. In particular, for galaxies we train downstream models on galaxy photometry, galaxy photometry and imaging, and galaxy photometry, imaging and spectroscopy. For stars: we train downstream models on stellar photometry, stellar photometry and low resolution spectroscopy, and low resolution spectroscopy and parallax.

Supervised Baselines In the following section we detail the dedicated, supervised baselines used for galaxy and stellar property prediction.

We train two baseline models for stellar property prediction:

• ConvNeXt Regressor on Raw Spectra. This model uses multiple stacks of alternating ConvNeXt [74] processing blocks and downsampling blocks—identical in architecture to the encoder used for AION-1 spectrum tokenization—followed by attention pooling and a final linear projection. It is trained directly on the raw, pixel-level stellar spectra and noise estimates.

• XGBoost on Token Representations. We train an XGBoost regressor on the mean-pooled tokens produced by the AION-1 spectrum tokenizer. Because these tokens are already a compressed, high-level representation of the spectra, the XGBoost model’s task is, in principle, simpler than that of the ConvNeXt regressor, which must simultaneously learn to extract features and perform the final prediction.

For galaxy property prediction, we train three different baseline models:

• XGBoost on Photometry. We train an XGBoost regressor directly on the photometric measurements of galaxies (e.g., magnitudes or fluxes in various bands).   
• ConvNeXt-Tiny on Images. As a second baseline, we adopt the ConvNeXt-tiny architecture trained on galaxy images. This approach matches the baseline provided in the Multi-Modal Universe (MMU) framework.   
Convolutional $^ +$ Attention Network on Spectra. Inspired by the method of [41] and used as a baseline in [48], we train a network that combines convolutional layers with attention-based pooling on the galaxy spectra.

Self-Supervised Baselines. We also use a number of state-of-the-art self-supervised baselines from the literature. For galaxies, we use the following models:

• AstroCLIP [48], a previous state-of-the-art multimodal foundation model for galaxies; we follow the authors’ recommended protocol, extracting frozen embeddings from the CLIP image encoder and training a lightweight MLP ontop of the embeddings. Note that AstroCLIP was trained on Legacy Survey $\{ \bar { g } , r , z \}$ cut-outs only, so in our setting it has access to one fewer band $( i )$ than AION-1. • DINOv2 [47] represents a widely used vision model; we feed RGB-converted $\{ g , r , z \}$ images to the ViT- $\mathrm { g } / 1 4$ backbone and again attach the same MLP probe.

For stars, we compare performance against a current state-of-the-art baseline from [34], who developed a Transformer-based foundation model for stellar data. More specifically, the task is to predict APOGEE-derived stellar parameters - namely $T _ { \mathrm { e f f } }$ , $\log g$ , and $\mathrm { [ F e / H ] }$ - from Gaia XP spectral coefficients. We use the same data as [34], and cross-match APOGEE-derived stellar parameters with the MMU Gaia data, producing a set of roughly $\sim 1 0 , 0 0 0$ APOGEE parameter-Gaia XP spectral pairs. We feed as input to both AION-1 and the [34] model only the first 32 BP coefficients and first $\bar { 3 } 2 \mathsf { R P }$ coefficients due to the fact that the [34] model only has a context length of 64; we artificially handicap AION - which does not have this restriction - in order to perform a fair comparison. We note here that [34] has been explicitly given APOGEE-derived stellar parameters and Gaia XP coefficients during its pretraining stage, and so this task is one that it has effectively been trained for. On the other hand, the pretraining dataset for AION-B does not contain APOGEE data, nor any other stellar parameters; we simply train a simple linear projection layer with cross-attention pooling on 5000 paired examples, and leave the weights of the AION model itself frozen.

Performance and Scaling. We present below an extended set of results on stellar and galaxy parameter inference.

In Figure 12 we show the performance of AION-1-B, AION-1-L, and AION-1-XL, as well of the two baselines, on the prediction of individual properties as a function of training set size. We find that in general, AION-1 outperforms the baselines across the board, with the XGBoost baseline typically being slightly worse and the ConvNet baseline being significantly worse, especially in the low-data regime where only 100 training samples are available. However, while the ConvNet baseline performs very poorly with few samples, its performance improves with training set size up until the full training sample of $\sim 5 0 , 0 0 0$ examples, at which point it performs essentially identically to—and in some cases better than—AION-1-B/L/XL and the XGB baseline. It is possible that the regression task is not particularly difficult, and thus model performance saturates early; with AION-1-B performing essentially the same as AION-1-L, we find that scaling up to a large model provides little benefit for this task.

Figure 11 shows that overall, independent of input modalities, cross-attention pooling (solid lines) significantly outperforms mean-pooling (dashed lines).

# F Details on Morphology Classification

Data. We construct the downstream sample by cross-matching the Galaxy ${ \bf Z 0 0 1 0 }$ catalog [69, 33, GZ10;] with the Legacy Survey DR10 imaging footprint, yielding $\sim 8 , 0 0 0$ galaxies with $\{ g , r , i , z \}$ cutouts.

Table 6: $\overline { { \mathbf { R } ^ { 2 } } }$ (↑) for galaxy property estimation. Inputs to the model are: photometry $\overline { { ( P h ) } }$ , photometry and imaging $( P h + I m )$ , and photometry, imaging, and spectra $( P h + I m + S p )$ . Mean implies taking the average over AION-1 embeddings followed by a linear projection head, while Attention implies training a cross-attention layer with a linear projection head on the full set of embeddings. Supervised models are: $^ 1 \mathrm { { X G B o o s t } }$ , 2ConvNext, 3Convolution $^ +$ Attention Network. All models are trained on $\sim 1 0 0 , 0 0 0$ examples.   
Figure 11: Predictive performance as measured by standard deviation of residuals on a held-out evaluation set of models with various input combinations on various physical properties of stars. Lower is better. Each line represents a different model, with dashed lines indicating mean-pooled linear probes and solid lines indicating cross-attention pooled linear probes. The color of the line represents the inputs that the model is given. All embeddings are generated from the frozen, pretrained encoder of Aion-1-L.

Figure 12: Predictive performance of AION-1-B/L/XL, a convolutional baseline from raw spectra, and an XGBoost baseline from spectrum tokens as a function of training set size for different stellar properties. Performance is measured in terms of the standard deviation of the residuals, and thus lower is better.

Models. For AION-1, we tokenize each cutout with the multi-survey image tokenizer, mean-pool the resulting embeddings6, and pass the 768-d mean vector to a two-layer MLP head (hidden size $=$ 256, GELU, dropout $= 0 . 1$ ). The head is trained on $8 0 \%$ of the sample with class-stratified splits and evaluated on the remaining $2 0 \%$ .

Baselines. We replicate this protocol with the DINOv2 baseline, replacing the tokenizer with the ViT-g/14 backbone and applying the RGB normalization recommended by [47]. EfficientNet-B3 is trained end-to-end from random initialization using the same splits and standard data augmentations. Finally, we adapt ZooBot [69] by fine-tuning the penultimate layer on our 8, 000 samples; although ZooBot was never exposed to GZ10 labels, it benefits from pre-training on $\sim 3 0 0 , 0 0 0$ images covering the broader, harder GZ-5 decision tree, and thus acts as an approximate upper bound on achievable accuracy.

Results. As Table 4 shows, AION-1-L tops all baselines except ZooBot, exceeding EfficientNet by $+ 7 . 2$ pp and DINOv2 by $+ 1 5 . 8 ~ \mathrm { p p }$ , while using only a lightweight MLP head. Moreover, it reaches close to the ZooBot accuracy, only under-performing by $- 2 . 4 \mathrm { p p }$ , despite seeing two orders of magnitude fewer labeled galaxy images during its inference process.

Figure 12: (continued)

# G Details on Dense Predictions

In this section, we provide additional details on our dense fine-tuning experiments, which involve predicting segmentation maps and detecting sets of objects from image inputs. While prior work by [44, 7] classifies object detection as a sparse prediction task—treating it as an autoregressive sequence generation problem—we refer to it as dense prediction in contrast to our scalar prediction tasks. This distinction emphasizes the structured nature of segmentation and object detection compared to simpler regression-based outputs.

# G.1 Architecture

Semantic Segmentation. We implement a lightweight convolutional upsampler trained on top of AION-1’s encoder representations. Our upsampler design is largely inspired by the mask decoder from $[ 3 1 ] ^ { 7 }$ , but with a key modification: we do not include hypernetworks instantiated from additional register tokens. Instead, we use a single convolutional layer to project the upsampled output to the desired number of segmentation maps, simplifying the architecture while maintaining efficiency.

Clump Detection. For clump detection, we introduce no additional model parameters. Instead, we finetune AION-1’s decoder to autoregressively generate linearized object tokens, following the same tokenization scheme used in our pre-training catalog data. This approach enables the model to predict structured object sequences without requiring task-specific modifications.

# G.2 Galaxy Zoo 3D Segmentation

Galaxy $\mathrm { Z o o } ~ 3 \mathrm { D }$ is a dataset derived from volunteer annotations of galaxies, originally presented in [39] and collected through the Zooniverse8 citizen science platform. Each galaxy sample was annotated by 15 volunteers, who were asked to mark the galactic center, any stars in the frame, and to draw bounding boxes around galactic bars and spiral arms.

Figure 13: IoU scores for spiral arm and bar segmentation across different models, evaluated at three fractions of the available training data $33 \%$ (937), $66 \%$ (1874), and $100 \%$ (2811).

For this study, we focus on the vote maps, which consist of four dense arrays containing pixel-wise annotation counts (ranging from 0 to 15) indicating how many annotators included a given pixel in their annotations. Segmenting bars and spiral arms is particularly challenging, which is why human annotations are crucial for this task.

Following [71], we filter out samples that do not reach a confidence level of 0.2 and compare our results to a model proposed in the same study, which we trained ourselves. The ground truth segmentation is defined as the set of pixels that received any number of votes from annotators, normalized by the maximum number of votes received per sample.

For our dense predictions, we finetune a small convolutional head on top of AION’s frozen encoding module and optimize the trainable parameters using mean squared error (MSE).

We evaluate our model using the Intersection over Union (IoU) metric, reporting separate IoU scores for spiral arms and bars rather than a combined mean IoU (mIoU). The IoU is defined as:

$$
\mathrm { I o U } = \frac { | \hat { \mathbf { M } } \cap \mathbf { M } | } { | \hat { \mathbf { M } } \cup \mathbf { M } | } ,
$$

where $\hat { \mathbf { M } } , \mathbf { M } \in [ 0 , 1 ] ^ { H \times W }$ denote the predicted and ground truth segmentation masks, respectively.

We determine separate segmentation thresholds for spiral arms and bars using $20 \%$ of our validation set. These thresholds are computed independently, as annotators tend to agree more consistently on bar structures than on spiral arms. This approach ensures optimal segmentation performance for both components.

# G.3 Galaxy Zoo Clump Detection

We additionally investigate the Seq2Seq problem of autoregressively generating galaxy clumps [17]. Specifically, we finetune AION-1 to generate an ordered sequence of clumps – where the number of clumps varies across different examples – by conditioning on Legacy Survey Images. To achieve this, we use the catalog tokenizer used during pre-training, which encodes catalog objects into a structured sequence of quintuples, each consisting of pixel coordinates, elliptical shapes, and radius. We then finetune the model with a causal language modeling objective, conditioning on both the previously generated clumps and the corresponding Legacy Survey images. This setup allows the model to learn spatial and morphological dependencies among clumps, ultimately improving its ability to generate realistic clump distributions for galaxy images. This dataset consists of 3727 cross-matched samples. Some qualitative examples are shown in Figure 14.

Figure 14: Qualitative examples of ground truth and predicted clump objects in Legacy Survey.

# H Details on Retrieval Evaluation

# H.1 Evaluation Metric

For each query galaxy, we first produce an embedding using AION-1. We then generate embeddings for all other galaxies in the search corpus. All embeddings are averaged together to produce a single vector, $\mathbf { x } \in \mathbb { R } ^ { d }$ , where $d$ is the embedding dimension of the specific AION model used. Next, we compute the cosine similarity between the query embedding, $\mathbf { x _ { q } }$ and each candidate embedding $\mathbf { x _ { c } }$ as

$$
S _ { c } ( \mathbf { x _ { q } } , \mathbf { x _ { c } } ) = \frac { ( \mathbf { x _ { q } } ) ^ { T } \mathbf { x _ { c } } } { | | \mathbf { x _ { q } } | | _ { 2 } ^ { 2 } | | \mathbf { x _ { k } } | | _ { 2 } ^ { 2 } } .
$$

The entire corpus (excluding the embedding) is then ranked in descending order of similarity. We compute the normalized Discounted Cumulative Gain (nDCG) retrieved objects, where the relevance, $r _ { i }$ of each object, $i$ , is determined by the criteria described in the sections below. Specifically, the DCG at rank $k$ is defined as:

$$
\operatorname { D C G @ } k = \sum _ { i = 1 } ^ { k } { \frac { 2 ^ { r _ { i } } - 1 } { \log _ { 2 } ( i + 1 ) } } ,
$$

The ideal DCG (IDCG) is computed by sorting the items by descending relevance. The normalized DCG is then

$$
\mathrm { n D C G @ } k = \frac { \mathrm { D C G @ } k } { \mathrm { I D C G @ } k } .
$$

Figure 15: nDCG $@ 1 0$ as a Function of Aggregated Query Size. Overall, we find that meanpooling multiple queries of the same object type to form our query vector dramatically improves model performance when searching for mergers and spirals, up to a query count of roughly 15. This holds for all models.

In our experiments, we focus on $k = 1 0$ and report $\mathrm { \ n D C G @ 1 0 }$ as our evaluation metric.

# H.2 Galaxy Zoo Object Labels

Data. We use the Galaxy Zoo DECaLS catalog [69], which provides citizen-science morphological classifications for a large set of galaxies observed in the Legacy Imaging Survey [16]. We then cross-match these classified objects with corresponding Legacy Survey South images. To ensure that each galaxy has sufficiently reliable volunteer annotations, we discard any objects with fewer than three total volunteer votes. This leaves $\approx 1 7 1 , 0 0 0$ galaxies.

Within this filtered dataset, we focus on two morphological classes of interest: mergers and spirals. We select high-confidence examples of these two classes by identifying galaxies for which more than $f = 0 . 9$ of the volunteers have voted for the corresponding morphology (merger or spiral). These high-confidence galaxies form our set of query objects in the retrieval experiments. In total, we have 726 merging galaxies and 24, 622 spiral galaxies.

For each object in the dataset, we define a relevance label based on the fraction $f$ of volunteers who voted for the same morphological class. Thus, an object whose volunteer vote distribution aligns more strongly with merger or spiral morphology is assigned a higher relevance label than one whose distribution is more ambiguous. This setup encourages the retrieval model to prioritize both the correct morphological class and the degree of confidence in that classification.

Aggregated Query Results. In addition to evaluating single query objects, we investigate whether aggregating multiple queries can improve retrieval performance. Specifically, instead of using a single galaxy embedding as the query, we compute a single query embedding by averaging the embeddings of multiple galaxies from the same morphological class (merger or spiral). The rationale is that features indicative of the given morphology will be reinforced across several galaxy embeddings, while idiosyncratic features unrelated to that morphology will be muted.

Figure 15 shows how the $\mathrm { n D C G } @ 1 0$ score varies with the number of query embeddings being averaged. We observe that performance systematically increases up to about 15 queries, after which gains plateau. In particular, for merger queries, this approach more than doubles the nDCG $@ 1 0$ compared to single-query retrieval, while for spirals it boosts $\mathrm { n D C G } @ 1 0$ by approximately 0.25. Notably, even with aggregated queries, our best models still outperform the baseline method of [62], underscoring the effectiveness of this aggregation strategy.

Table 7: nDCG@10 for Strong Lensing Retrieval. We evaluate retrieval performance on strong gravitational lenses, measuring nDCG for galaxies retrieved via cosine similarity of AION-1’s average token embeddings. Each column is labeled $\mathbf X \to \mathbf Y$ , $\mathbf { X }$ being the modality used to produce the query embedding and Y the key embedding. For all four columns, we show the results for the three AION-1 variants (B, L, XL). Since the state-of-the-art self-supervised baseline only generates legacy survey (LS) embeddings, we only show its results on the $\mathbf { L S } \to \mathbf { L S }$ task.

# H.3 Strong Lens Finding

Data. For the strong lensing retrieval task, we start by filtering the cross-matched catalog of objects within the Legacy Survey and HSC datasets to approximately reproduce the parent sample used in the HSC strong lensing searches [29]. Specifically, we impose three additional cuts: (1) objects with photometric redshifts between 0.2 and 1.2, (2) objects with an estimated stellar mass above $5 \times \dot { 1 0 } ^ { 1 0 } M _ { \odot }$ , and (3) objects with a star formation rate to stellar mass ratio less than $1 \times 1 0 ^ { - 1 0 }$ . In order to identify the strong gravitational lenses within the resulting parent sample, we cross-match with previous lens-finding catalogs [57, 73, 58, 28, 59, 72, 29, 11, 55, 53, 35, 63, 8, 10, 9, 51, 45, 19, 26, 23, 46]. Most strong lensing catalogs offer a grade for each candidate. Since the criteria for this grading varies between catalogs, we ignore these grades and instead assign a relevance score of 1.0 to all the strong lensing candidates found within each catalog. All other objects in our parent sample are given a relevance score of 0.0. Even with the additional filtering, strong gravitational lenses make up only $0 . 1 \%$ of our parent sample.

For each object in the parent sample, we have both the HSC and Legacy Survey observations. For AION-1, we extract the embeddings by passing the tokenized observation through the frozen encoder. We then average the output over the patch dimension. For the state-of-the-art baseline model [62], we directly use the representation output by the model. Unlike AION-1, the baseline is trained solely for legacy survey images. The resulting AION-1 embeddings have 768 dimensions for both modalities, whereas the baseline model embeddings have 128 dimensions for the Legacy Survey modality.

Results. Since we have both HSC and Legacy Survey (LS) embeddings for our strong lens catalog, we can perform two retrieval tasks within a modality: LS query with LS keys $( \mathbf { L S } \to \mathbf { L S } )$ ) and HSC query with HSC keys $\mathbf { H S C } \to \mathbf { H S C }$ . We can also explore two retrieval tasks between modalities: LS query with HSC keys $( \mathbf { L S } \to \mathbf { H S C }$ ) and HSC query with LS keys $( \mathbf { H } \mathbf { S } \mathbf { C }  \mathbf { L } \mathbf { S } $ ). The state-of-the-art baseline only enables $\mathbf { L S } \to \mathbf { L S }$ . The $\mathrm { n D C G } @ 1 0$ metrics for these tasks are reported in Table 7.

We find that we outperform the state-of-the-art on the $\mathbf { L S } \to \mathbf { L S }$ task for all three AION-1 model sizes, with the largest model leading to the greatest performance improvement. Switching from the $\mathbf { L S } \to \mathbf { L S }$ task to the $\mathbf { H S C } \to \mathbf { H S C }$ task leads to further gains in the retrieval metric, confirming that AION-1 is successfully leveraging the higher-resolution information present in the HSC images. For the cross-modality tasks we find mixed performance for AION-1. On the $\mathbf { L S } \to \mathbf { H S C }$ task we get the worst retrieval performance of any modality combination, but on the $\mathbf { H S C } \to \mathbf { L S }$ task we get equivalent retrieval performance to the $\mathbf { H S C } \to \mathbf { H S C }$ task. One possible cause is that our retrieval depends on informative query embeddings. For example, in Appendix subsection H.2 we find that aggregating query embeddings leads to significant improvements in performance on galaxy morphology retrieval. For strong lensing retrieval, the HSC embeddings are derived from more informative (higher-resolution) observations than the LS embeddings. This leads to better performance when we query with the more informative HSC embeddings over the LS embeddings.

The low overall $\mathrm { n D C G } @ 1 0$ score for all models and tasks reflects the inherent challenge in retrieving strong-lensing images. The Einstein ring that characterizes a strong gravitational lens is often dim compared to other features in the image, and strong lenses themselves are incredibly rare events. Despite this challenge, the state-of-the-art model we outperform has already been used to identify 1192 new strong lensing candidates [61].

Figure 16: Out-of-distribution conditional generation. DESI spectra sampled from AION-1 (blue) conditioned on HSC images (insets), overlaid on the true DESI spectra (black). Even though HSC–DESI pairs were never seen during pre-training, the model reproduces key spectral features, demonstrating emergent transitive understanding.

# H.4 Emergent Transfer Properties

# H.4.1 Generative Transfer of Multimodal Understanding

Our training mixture contains many pairwise matches, e.g. HSC images $ \mathrm { S D S S }$ spectra and SDSS spectra $ \mathrm { D E S I }$ spectra. However, the model is never trained to on the DESI-HSC pairs, and so never learns to produce HSC images from DESI spectra directly. Nevertheless, when we condition use AION-1 to sample a DESI spectrum from an HSC image, the generated spectrum (blue) closely tracks the ground-truth DESI spectrum (black); see Figure 16. Both a quiescent (red) galaxy and a starforming (blue) galaxy are reproduced with realistic absorption and emission features, demonstrating that AION-1 has learned a transitive mapping across modalities. This is likely due to the fact that AION-1 already understands the mapping between HSC and other spectroscopic (SDSS) or imaging (Legacy Survey) surveys, as well as the mapping between those intermediate surveys and the final target survey, DESI.

# H.4.2 Survey-to-survey Transfer in Embedding Space

Beyond conditional generation, we ask whether AION-1’s frozen image encoder produces surveyinvariant representations that let us port knowledge from one telescope to another. Specifically, we train a single linear classifier on Legacy Survey embeddings to predict the ten Galaxy Zoo-10 morphology classes. The encoder weights remain fixed; only the 10-way soft-max layer is optimized. We then apply this exact head—without any fine-tuning—to embeddings of Hyper Suprime-Cam (HSC) images. To create the evaluation set we cross-match the HSC wide catalog (see subsection A.2 with Galaxy Zoo-10 (GZ10) volunteer votes and explicitly remove any targets that overlap with the Legacy Survey-GZ10 training set to prevent test leakage. The resulting sample contains $\mathord { \sim } 1 , 0 0 0$ galaxies. As reported in Table 8, the zero-shot classifier attains $8 4 - 8 6 \%$ accuracy across all AION-1 scales, essentially matching its performance on the native Legacy Survey domain. This robustness holds despite factor-of- ${ \sim } 2$ differences in depth, distinct filter sets $( \{ g , r , \dot { i } , z , y \}$ vs. $\{ g , r , i , z \} ,$ ), and a different pixel scale. The result underscores that AION-1 embeddings capture morphology in a way that is largely agnostic to survey-specific imaging characteristics, enabling workflows that recycle scarce labeled data from one survey to bootstrap science in another.

Table 8: Zero-shot morphology-classification accuracy $\overline { { ( \% ) } }$ . A classifier trained on Legacy Survey images transfers directly to HSC, indicating that AION-1 produces survey-invariant representations.

# I Details on Model Scaling

We evaluate how the model size impact its performances. The evaluation computes the categorical cross-entropy on predicted token outputs given input tokens that are randomly selected among every available modality. The overall evaluation loss is the weighted average of each modality loss. Figure 17 reports the overall evaluation loss and the image and spectrum losses for the legacy and SDSS surveys respectively. The decrease we see in the overall evaluation loss for the legacy survey indicates the model performs better when its size increases. However, the evaluation loss on SDSS remains similar regardless the size of the model. When checking for modality specifically (second row of Figure 17), it appears the image evaluation loss decreases with the size of the model while the spectrum evaluation loss stagnates. This indicates the amelioration observed while scaling the model is largely due to better performances in predicting token images. This trend could be explained by the fact that the complete dataset contains much more samples with images than with spectra (Figure 2a). There might not be enough spectrum data to observe improvement while scaling the model.

Additionally, we evaluate the impact of adding the GAIA dataset to the training set. GAIA contains 77M objects with spectrum data, thus should theoretically bring more information about this modality. Figure 17 compares the evaluation losses for different model sizes trained on all surveys except GAIA (Base Dataset i.e. Legacy survey $+ \ S _ { Ḋ } \mathrm { Ḋ } \mathrm { Ḋ } S S Ḍ Ḍ + \mathrm { Ḋ } \mathrm { Ḋ } E S I Ḍ + \mathrm { Ḋ } \mathrm { Ḋ } \mathrm { Ḋ } \mathrm { Ḋ } V Ḍ ) $ and on all surveys including GAIA (Base Dataset $^ +$ GAIA). For both evaluations on Legacy and SDSS surveys the loss is higher when training with Base Dataset $+ \mathrm { G A I A }$ . Adding GAIA survey to the training dataset seems thus to impacts negatively the performances of the model on the other surveys. It is the case for image and even spectrum modality. The decreased performance on spectrum modality of SDSS survey, while adding spectrum information from GAIA in the training dataset, could be explained by the fact that GAIA spectrum is of much lower resolution than the one of SDSS.

# J Full Modality Tokens

Table 9: Complete list of modalities used in our multi-survey analysis. The modalities are grouped by their source surveys and measurement types. Numbers in parentheses indicate the count of modalities in each category.

Figure 17: Evaluation losses for different model sizes on Legacy and SDSS surveys including image and spectrum modality. Base dataset refers to the training on all surveys except GAIA, while Base Dataset $^ +$ GAIA are the models trained on all surveys described in Figure 2a.
