# 4 Compatible Discrete and Continuous Prediction Models

## Figure caption (what the figure must convey)

Figure 3: Image Tokenizer: The tokenizer provides two semantic and detail representations. These two representations are concatenated and fed into the image decoder and later to the world model. During training the decoder receives continuous or discrete tokens randomly in the fine-tuning phase. World Model: To generate the next frame, the model receives either sampled Gaussian noise or fully masked tokens as the target frame, along with encoded context frames. The model progressively denoises or unmasks the target frame. This iterative sampling process is repeated to generates target frame. Inference Rollout: During inference, the world model autoregressively generates next frame. This process repeats for the desired number of frames in the rollout sequence.

## Method section

# 4 Compatible Discrete and Continuous Prediction Models

The above shortcomings all appear in conjunction with approaches based on video diffusion. This modeling approach could be a potential cause of these methods’ failure. To enable a fair comparison between discrete and continuous latent world models, we design a hybrid image tokenizer that supports both objectives and allows us to evaluate directly which objective better handles the challenges of long-horizon prediction in a simple and controlled setting. Our study is conducted using two efficient formulations: flow matching for continuous models and masked generative modeling for discrete models.

# 4.1 Hybrid Image Tokenizer

Preliminary. Given an image $\mathbf { I } \ \in \ \mathbb { R } ^ { H \times W \times 3 }$ , the encoder $\mathcal { E }$ produces a latent $\mathbf { x } \ = \mathcal { E } ( \mathbf { I } ) \ \in$ $\mathbb { R } ^ { H ^ { \prime } \times W ^ { \prime } \times d }$ , where d is latent channel dimension. The latent $\mathbf { x }$ is then quantized to the closest codebook entry, resulting in $\mathbf { q } = \mathcal { Q } ( \mathbf { x } ) \in \mathbb { R } ^ { H ^ { \prime } \times W ^ { \prime } \times d }$ , using a codebook $\mathcal { C } \in \mathbb { R } ^ { K \times d }$ with $k$ entries. The tokenizer is trained using the VQGAN [15] objective.

Our design. Building upon recent works [43, 85, 88], we design a custom hybrid tokenizer, suitable for both discrete and continuous predictive video modeling. VQ-VAEs [73] typically optimize latent representation learning for pixel-level reconstruction. Prior works show that these representations typically lack desirable properties such as semantic structure [43].To address these limitations, we adopt a factorized token design [3], using separate encoders $\mathcal { E } _ { s }$ and $\mathcal { E } _ { d }$ to produce semantic tokens $\mathbf { x } _ { s }$ and detail tokens $\mathbf { x } _ { d }$ , respectively. The former are obtained via additional distillation from DINOv2 [55] as shown in the Figure 3. Each output is quantized independently using separate codebooks $\mathcal { C } _ { s }$ and $\mathcal { C } _ { d }$ , yielding $\mathbf { q } _ { s } = \mathcal { Q } _ { s } ( \mathbf { x } _ { s } )$ and $\mathbf { q } _ { d } = \mathcal { Q } _ { d } ( \mathbf { x } _ { d } )$ . We convert the tokenizer into a hybrid model by fine-tuning it with a $50 \%$ probability of bypassing the VQ bottleneck during training. This simple modification allows a single tokenizer to support both discrete and continuous latent representations. The final continuous representation is $\mathbf { x } = \left( \mathbf { x } _ { s } ; \mathbf { x } _ { d } \right)$ and the corresponding quantized representation is $\mathbf { q } = ( \mathbf { q } _ { s } ; \mathbf { q } _ { d } )$ . The decoder reconstructs the image from the final representation.

Figure 3: Image Tokenizer: The tokenizer provides two semantic and detail representation. These two representations are concatenated and fed into the image decoder and later to the world model. During training the decoder receive continuous or discrete tokens randomly in the fine-tuning phase. World Model: To generate the next frame, the model receives either sampled Gaussian noise or fully masked tokens as the target frame, along with encoded context frames. The model progressively denoise or unmask the target frame. This iterative sampling process is repeated to generate target frame. Inference Rollout: During inference, the world model autoregressively generates next frame. This process repeats for the desired number of frames in the rollout sequence.

# 4.2 Latent Space World Model

We formulate our world model as a next-frame autoregressive model for both discrete and continuous objectives, as demonstrated in Figure 3. The model receives the context frames $\mathbf { x } _ { 0 : N - 1 }$ and a target frame $\mathbf { x } _ { N } ^ { \tau = 1 }$ , initialized by noise or a complete mask. The model predicts the next frame $\mathbf { x } _ { N } ^ { \tau = 0 }$ iteratively over multiple $M$ denoising or unmasking steps. During inference rollouts, the model updates its context by appending the most recently generated frame $\mathbf { x } _ { N } ^ { \tau = 0 }$ , discarding the earliest context frame $\mathbf { x } _ { \mathrm { 0 } }$ of the previous inference step. This sliding-window process is repeated for each next-frame generation to get long-horizon predictions in the latent space (Figure 3). For visualization, each generated latent is decoded into an image using the tokenizer decoder.

In this work, we consider the flow matching [46, 49, 14] objective for the continuous world model and the masked generative modeling objective [10, 87] for the discrete world model.

# 4.2.1 Flow Matching

We follow the flow matching (FM) objective introduced by Lipman [46]: we define a forward trajectory from the data distribution to a standard normal distribution via linear interpolation:

$$
\mathbf { x } ^ { \tau } = ( 1 - \tau ) \mathbf { x } + \tau \epsilon , \quad \tau \in [ 0 , 1 ] , \quad \epsilon \sim \mathcal { N } ( 0 , I )
$$

To use the flow matching objective for next frame prediction, the corrupted target frame $\mathbf { x } _ { N } ^ { \tau }$ is conditioned on previous frames $\mathbf { x } _ { 0 : N - 1 }$ . The model predicts $\mathbf { v } \big ( \mathbf { x } _ { N } ^ { \tau } ; \mathbf { x } _ { 0 : N - 1 } \big )$ , the velocity that would take $\mathbf { x } _ { N } ^ { \tau }$ towards the Gaussian prior. We train the model with the following objective as:

$$
\mathcal { L } = \mathbb { E } _ { \tau \sim [ 0 , 1 ] , \epsilon \sim \mathcal { N } ( 0 , I ) } \left[ | | \mathbf { v } ( \mathbf { x } _ { N } ^ { \tau } ; \mathbf { x } _ { 0 : N - 1 } ) - ( \epsilon - \mathbf { x } _ { N } ) | | ^ { 2 } \right] ,
$$

At inference time, we sample a noise vector as the new target frame and iteratively transform it towards the data manifold. At each iteration the model calculates the velocity conditioned on context frames and update the target frame as:

$$
\mathbf { x } _ { N } ^ { \tau - \delta _ { \tau } } = \mathbf { x } _ { N } ^ { \tau } - \delta _ { \tau } \cdot \mathbf { v } ( \mathbf { x } _ { N } ^ { \tau } ; \mathbf { x } _ { 0 : N - 1 } )
$$

where $\delta _ { \tau }$ is the step size used to update the target frame at time step $\tau$ . After integrating from $\tau = 1$ to $\tau = 0$ , the resulting latent $\mathbf { x } _ { N } ^ { 0 }$ is the generated next frame in latent space.

# 4.2.2 Masked Generative Model

In the discrete setting, we extend masked generative modeling (MGM), following the MaskGIT objective [10], from image generation to next-frame prediction. The encoded latents of image frames are represented using discrete tokens $\mathbf { q }$ .

During training, we apply a binary mask $\mathcal { M } \in \{ 0 , 1 \} ^ { H ^ { \prime } \times W ^ { \prime } }$ to the target frame $\mathbf { q } _ { N }$ , resulting in the masked frame $\mathbf { q } _ { N } ^ { \mathcal { M } } = \mathbf { q } _ { N } \circ \mathcal { M } + [ \mathsf { M A S K } ] \circ ( \dot { 1 } - \mathcal { M } )$ , where [MASK] is a learned special token. The masking ratio for the whole frame is sampled uniformly from $0 \%$ to $100 \%$ using a predefined scheduler. The MGM model takes as input the concatenated sequence of context frames and the noised target frame $( \mathbf { q } _ { 0 : N - 1 } ; \mathbf { q } _ { N } ^ { \mathcal { M } } )$ , and is trained to predict all the token IDs of the target frame. The training objective is a standard cross-entropy loss, defined as follows:

$$
\mathcal { L } _ { \mathrm { C E } } = \mathbb { E } _ { \mathcal { M } } \left[ - \sum _ { i } \log p _ { \theta } \left( \mathbf { q } _ { N } ^ { ( i ) } \mid \mathbf { q } _ { 0 : N - 1 } , \mathbf { q } _ { N } ^ { \mathcal { M } } \right) \right] ,
$$

where $i$ indexes over all token positions in the target frame $\mathbf { q } _ { N }$ . The model receives discrete token indices from the tokenizer, which discards any pairwise similarity structure among latent tokens. Following [67], to reintroduce this structure, we utilize the similarities between quantized code vectors in the VQ codebooks as an extra regularizer to improve the training objective. At inference, given a fully masked target frame and the context frames $\left( { \bf q } _ { 0 : N - 1 } \right)$ , the model iteratively predicts and replaces masked tokens. We follow, the confidence-based sampling [10] heuristics for unmasking the target frame.

# 4.2.3 Conditioning with Ego-motion

To verify that our model is capable of action control, we implement the option for additional condition signals via adaptive layer normalization [58]. We embed steering angle and speed with a two-layer MLP, and add them to the other condition signals.
