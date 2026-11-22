# 3 Method

## Figure caption (what the figure must convey)

Figure 2: Overall design of LaViDa. LaViDa’s architecture consists of a vision encoder, a diffusion language model, and an MLP vision projector. The bottom half of the figure illustrates the image encoding process, while the top half depicts the diffusion language modeling process. These two pipelines are described in detail in Sec. 3.1.

## Method section

# 3 Method

# 3.1 Model Architecture

LaViDa’s model architecture follows a similar design to common AR VLMs like LLaVa [36]. It consists of a vision encoder and a diffusion language model. These two parts are connected by a MLP projection network. The overall design is illustrated in Figure 2.

Vision Encoder. Given an input image $I$ and text prompt $P$ , we first resize the image to $7 6 8 ^ { 2 }$ and divide it into four non-overlapping views of $3 8 4 ^ { 2 }$ , denoted $I _ { 1 : 4 }$ . We also resize the original image to $3 8 4 ^ { 2 }$ to obtain a fifth view, $I _ { 5 }$ , following the design of prior works [36, 45]. These five views are independently encoded by the vision encoder (SigLIP-400M [82]), each producing $2 7 ^ { 2 }$ embeddings, denoted $V _ { 1 : 5 }$ . In total, this yields 3645 embeddings per image. To reduce sequence length for efficient training, we apply $2 \times 2$ average pooling on each view, reducing embeddings to $1 4 ^ { 2 }$ per view, or 980 total. The embeddings of five views are then flattened and concatenated into a 1D sequence before being processed by the projection network to obtain the final visual context of the diffusion language model. This process mirrors the vision encoding process in AR LLMs [26] and is illustrated in the bottom part of Figure 2.

Diffusion Language Model. The diffusion language model is a multi-layer Transformer [71] whose architecture resembles that of LLMs. The only major difference is that its attention mask is noncausal, and it uses the diffusion language modeling objective described in Section 2.2 instead of the next-token prediction used in AR models. The input to the diffusion language model consists of the projected vision embeddings, the prompt $P$ , and partially masked response $X _ { t }$ . The outputs of the last transformer block are passed through a final linear layer to obtain token-wise logits $\grave { p _ { \theta } ( X _ { 0 } ^ { i } | I , P , X _ { t } ) }$ for the unmasked response $X _ { 0 }$ . In our experiments, we explored LLaDA-8B (default) and Dream-7B as our diffusion language model. This process is illustrated in the upper half of Figure 2.

# 3.2 Training Algorithms

Our training objective is based on the diffusion language modeling objective described in Section 2.2. Each training sample consists of an image $I$ , text prompt $P$ and clean text answer $X _ { 0 }$ from the training data. For multi-round conversation, we sample one round as the "answer" and treat the history as "prompt". We first sample a timestep $t \in [ 0 , 1 ]$ and a partially masked answer $X _ { t }$ using the forward process described in Section 2.2. LaViDa then implements the conditioned reverse process $p _ { \theta } ( X _ { 0 } | I , P , X _ { t } )$ . The canonical diffusion vision-language modeling objective is formulated as:

$$
\mathcal { L } _ { \mathrm { { D - V L M } } } = - \mathbb { E } _ { t , I , P , X _ { 0 } , X _ { t } } \left[ \frac { 1 } { t } \log p _ { \theta } ( X _ { 0 } | I , P , X _ { t } ) \right]
$$

Figure 3: Technical Details of LaViDa. (a) We propose Complementary Masking to ensure loss is calculated over all tokens in the data for training efficiency. (b) We propose Prefix-DLM attention mask that enables KV caching. We visualize the attention mask of image tokens (Img1-2), prompt tokens (Pmt1-2), and text and mask tokens in the noise answer $X _ { t }$ (Ans1, [M], Ans3). Rows represent queries, while columns are keys. Colored squares indicate that queries and keys can interact.

where $p _ { \theta } ( X _ { 0 } | I , P , X _ { t } )$ factorizes into $\begin{array} { r } { \prod _ { i = 1 } ^ { L } p _ { \theta } ( X _ { 0 } ^ { i } | I , P , X _ { t } ) } \end{array}$ following the formulation in Section 2.2. Notably, the loss is only computed over mask tokens where $X _ { t } ^ { i } = [ M ]$ , because $p _ { \theta } ( X _ { 0 } ^ { i } | I , P , X _ { t } )$ is not dependent on $\theta$ when $X _ { t } ^ { i } \neq [ M ]$ .

Complementary Masking. Prior diffusion language models (e.g., LLaDa, Dream) apply a stochastic estimator to Equation 2, masking tokens independently across samples in a batch. However, for visionlanguage tasks, this leads to inefficiencies: (1) only ${ \sim } 5 0 \%$ of tokens contribute to the loss on average, and (2) critical answer tokens—often short and sparse in vision tasks like VQA—may not be masked, resulting in misaligned gradients for the vision encoder. For example, in "The answer is dog." the key token "dog" might be unmasked in $X _ { t }$ and thus ignored in loss computation. To address this, we introduce complementary masking: for each sample, we generate two masked versions $X _ { t }$ and $X _ { t } ^ { C }$ with disjoint corrupted spans (e.g., one masks "The [M] [M] dog .", the other "[M] answer is [M] [M]", ensuring all tokens are eventually used in training and improving sample efficiency and gradient flow. When computing the loss over $X _ { t }$ and $X _ { t } ^ { C }$ , we copy the encoded vision embeddings to further boost training efficiency. This process is illustrated in Figure 3a.

# 3.3 Inference Algorithms

At inference time, we first create a sequence of $L$ mask tokens as $X _ { 1 }$ , where $L$ is the response generation length. Then we gradually unmask them through $K$ discrete timestamps $t _ { 1 } . . t _ { K }$ , where $t _ { 1 } = 1$ and $t _ { K } = 0$ , until we reach a clean, mask-free sequence $X _ { 0 }$ . At each timestamp $t _ { i }$ , we sample a fully unmasked sequence through $p _ { \theta } ( X _ { 0 } | X _ { t _ { i } } )$ and re-mask $L \times t _ { i + 1 }$ tokens to obtain $X _ { t _ { i + 1 } }$ . Both $L$ and $K$ are hyperparameters for inference. Additionally, we define $\frac { K } { L }$ as "fraction of the number of functional evaluations (NFE)" to measure sample efficiency. For example, when , the diffusion model generates one token per forward pass; at $\mathrm { N F E } = 5 0 \%$ , it generates an average of two tokens per forward pass. Overall, the inference process of LaViDa is similar to prior DMs such as LLaDa, with two key exceptions:

Prefix-DLM. While DLMs theoretically offer superior speed–quality tradeoffs at inference, they are often slower than AR models in practice because they cannot leverage KV caching [57]. This issue is particularly evident for multimodal prompts containing many visual tokens. To avoid recomputing keys and values for the visual embeddings and text prompts, we propose a novel Prefix-DLM scheme inspired by the autoregressive prefix-LM. Prefix-DLM adopts a specialized attention mask in which visual and prompt tokens can only attend to other visual and prompt tokens, while answer tokens can attend to all tokens. Figure 3b illustrates this setup. With this design, we can cache the keys and values of the visual and prompt tokens. Empirically, this leads to a speedup of up to $3 . 9 \times$ on COCO captioning tasks. Further details are provided in Section 4.5.

Schedule Shift. Diffusion language models (DLMs) allow trading speed for quality via the number of discretization steps $K$ . Prior models like LLaDa and Dream use a linear schedule, unmasking $\textstyle { \frac { L } { K } }$ tokens uniformly over $t \in [ 0 , 1 ]$ . However, we find this leads to performance degradation at low sampling steps. Inspired by SD3 [21], we adopt a shifting schedule:

$$
t _ { i } ^ { \prime } = s _ { \alpha } ( t _ { i } ) = \frac { \alpha t _ { i } } { 1 + ( \alpha - 1 ) t _ { i } }
$$

Here, $s _ { \alpha } ( t )$ is a monotonic map with $t _ { 0 } = t _ { 0 } ^ { \prime } = 0$ , $t _ { K } = t _ { K } ^ { \prime } = 1$ . When $\alpha < 1$ (we use $\begin{array} { r } { \alpha = \frac { 1 } { 3 } . } \end{array}$ ), the schedule is convex—leading to more tokens being unmasked earlier. We found that this setup outperforms alternatives. Notably, this conclusion differs from that of continuous diffusion models like SD3 and previous masked diffusion models for image generation [11], which showed concave schedules $( \alpha > 1 )$ ) are more preferable. We ensure at least one token is unmasked per step. Further details are provided in Section 4 and Appendix A.2.
