# 3 Method

## Figure caption (what the figure must convey)

Figure 3: The architecture of UniPixel. Given a video, a question, and visual prompts, the model encodes them into tokens via the visual encoder, prompt encoder, and tokenizer, respectively, then predicts a spatial-temporal mask for each visual prompt via the mask decoder. The masks are updated into the object memory bank, and subsequently injected into the prompt for pixel-level reasoning.

## Method section

# 3 Method

Problem Formulation We provide a unified definition for pixel-level reasoning tasks. Formally, the inputs are an image or a video $\mathcal { X }$ , a text prompt $\tau$ , and $N$ optional visual prompts $\{ \mathcal { P } _ { i } \} _ { i = 1 } ^ { N }$ where each $\mathcal { P } _ { i }$ could be a point, box, or mask on a specific frame. The outputs are textual responses to the prompt with $K$ grounded spatial-temporal masks $\{ \mathcal { M } _ { i } \} _ { i = 1 } ^ { K }$ . Here, both $N$ and $K$ could be zero (degenerating to a normal visual understanding task) and $K$ is not necessarily equal to $N$ , as the model may segment extra objects/regions that are not specified by the visual prompts.

Overview Fig. 3 presents an overview of UniPixel. It is built upon the Qwen2.5-VL [3] framework, consisting of an LLM backbone and a ViT-based visual encoder that supports dynamic resolution inputs. Given a video and a text prompt, the model first tokenizes them via the visual encoder and text tokenizer, then sends them into the LLM for response generation. To boost this framework from holistic-level to pixel-level, we introduce (1) a prompt encoder (Sec.3.1) supporting three types of visual prompts, (2) an object memory bank (Sec.3.2) for storing object information and injecting it into the response generation process, and (3) a mask decoder (Sec.3.3) for generating spatial-temporal masks. We also extend the LLM’s vocabulary by adding ${ \mathrm { < R E F > } }$ , <MEM>, and ${ \tt { < S E G > } }$ tokens. The former two serve as placeholders in the input prompt that would be replaced by visual prompt and memory tokens, respectively, while the ${ \tt < S E G > }$ token is utilized to trigger and guide the mask decoding process. Detailed designs and interactions among these components are illustrated as follows.

# 3.1 Prompt Encoder

This module aims to effectively encode each visual prompt into a single token that can be processed by the LLM. We denote a point prompt as a tuple $( x , y , t )$ containing its spatial coordinates $( x , y )$ and the corresponding frame index $t$ . For box prompts, it is extended to $( x _ { 1 } , y _ { 1 } , x _ { 2 } , y _ { 2 } , t )$ containing the positions of top-left and bottom-right corners. A mask prompt is densely represented by a 2D binary mask $\mathbf { m } _ { i j } \in \{ 0 , 1 \}$ with the same shape as the encoded target frame.

Figure 4: Joint positional $\pmb { \& }$ temporal encoding for point $( \mathrm { X } _ { 1 } \mathrm { Y } _ { 1 } \mathrm { T } )$ and box $\mathrm { ( X _ { 1 } Y _ { 1 } X _ { 2 } Y _ { 2 } T ) }$ prompts.

For sparse prompts (points and boxes), as shown in Fig. 4, we encode each position $( x _ { i } , y _ { i } )$ as the sum of a 2D Fourier embedding [73] and a learnable type embedding (indicating whether it is a single point, top-left corner, or bottom-right corner). For box prompts, we merge the two positional embeddings by concatenating them along the channel dimension and linearly projecting them back to the original size. Frame indices are also encoded similarly with 1D Fourier embeddings. The resulting positional and temporal embeddings are concatenated again, and then projected to the LLM’s embedding space via a $\tt G E L U $ Linear block, such that the sparse coordinates in a point/box are encoded into a compact high-dimensional token. This design is inspired by [31, 66] with two key differences: (1) the spatial-only embeddings are extended to include temporal information, and (2) the negative points are discarded. For dense prompts (masks), we directly resize the binary masks and apply masked pooling on the outputs of the visual encoder. An $\mathbf { M } { \to } \mathbf { L }$ projector (Linear GELU Linear) is leveraged to project the pooled visual features to the LLM’s embedding space.

# 3.2 Object Memory Bank

Although sparse prompts contain rich positional and temporal information indicating the objects that users are referring to, it is still hard for the model to focus on these important regions. Previous studies [12, 102, 103] also confirm that direct region cropping can generally provide better object awareness compared to positional pointers. To seamlessly integrate such a mechanism while preserving the flexibility of visual prompts (e.g., allow pointing on a single frame instead of drawing complete masks on all frames), we propose an object memory bank to bridge sparse visual prompts and dense object masks. This is a hashmap where the keys are object IDs and the values are the corresponding spatial-temporal masks. It is initialized as an empty storage for every chat session, and is dynamically updated on demand. We define two operations for the object memory bank, namely memory pre-filling and memory injection. Below is an example of memory-enhanced multi-round conversation.

Prompt 1: How does the behavior of [1] $\mathrm { \tt { < R E F > } }$ differ from [2] $\mathrm { \tt { < R E F > } }$ and [3] <REF>?

# <REF> detected, enhancing the prompt with object memory.

# Memory Pre-filling Response:

The relevant regions for this question are [1] <SEG> [2] <SEG> [3] <SEG> [4] <SEG>. ← 4 objects saved into the memory

# Memory Injected Prompt:

Here is a video with 4 frames denoted as ${ < } 1 >$ to ${ < } 4 >$ . The highlighted regions are as follows:   
[1]: <1> <MEM> ${ < } 2 >$ <MEM> ${ < } 3 >$ <MEM> $ T h i s$ object cannot be seen in the last frame   
[2]: <1> <MEM> ${ < } 2 >$ <MEM> ${ < } 3 >$ <MEM> ${ < } 4 >$ <MEM>   
[3]: ${ < } 1 >$ <MEM> ${ < } 2 >$ <MEM> ${ < } 3 >$ <MEM> ${ < } 4 >$ <MEM>   
[4]: <1> <MEM> <2> <MEM> <3> <MEM> <4> <MEM>   
How does the behavior of [1] differ from [2] and [3]? Response 1: [1] appears disinterested and focuses on nibbling on the ground, while [2] is engaging with [4], who is offering some food to [2] and [3].   
Prompt 2: What food is [4] offering? Users can directly refer to objects in the memory   
Response 2: [4] is offering carrots.

Memory Pre-filling This operation is triggered upon the detection of ${ \mathrm { \tt { < R E F > } } }$ tokens in the input prompt, aiming to thoroughly analyze the referred objects and predict their corresponding masks. In this stage, the model responds with object IDs and ${ \tt { < S E G > } }$ tokens for the relevant objects according to the context, and predicts their spatial-temporal masks accordingly. These object-mask pairs are then saved into the object memory bank.

Memory Injection We inject the features of the saved objects into the prompt to enhance objectawareness. Similar to the mask prompt encoder described in Sec. 3.1, each frame-level object mask is downsampled to match the resolution of visual tokens. We then apply masked pooling to aggregate object-centric features. Each frame-level mask is condensed into a single feature token, projected through the mask projector, and subsequently utilized to replace the corresponding ${ \tt { M E M } } >$ token in the memory-injected prompt. Through this pre-filling and injection mechanism, object-centric information is effectively integrated into the model inference process.

Why using object memory bank? An alternative is directly appending a ${ \tt { < S E G > } }$ token to each <REF> token, followed by masked pooled features obtained during inference. However, we do not adopt this approach for two reasons: (1) During mask prediction, the <SEG> tokens, due to the unidirectional nature of causal self-attention, are unable to aggregate the full context of the prompt, thereby compromising the quality of predicted masks. (2) By utilizing the object memory bank, we can effectively decouple regional understanding and mask prediction, allowing each to benefit from referring and segmentation data during training, thus enhancing both capabilities.

Table 1: Comparison with state-of-the-art methods on $\mathrm { R e V O S }$ [96] val split. The best and secondbest results are marked bold and underlined, respectively.   
# 3.3 Mask Decoder

We adopt SAM 2.1 [66] as the mask decoder to disentangle the discrete language modeling and continuous mask prediction capabilities. For each ${ \tt { < S E G > } }$ token, we extract its last-layer hidden states, downsample them via an $\mathbf { L } { \to } \mathbf { M }$ projector (architecturally identical to the $\mathbf { M } { \to } \mathbf { L }$ projector), and reshape them into two tokens. Using two tokens ensures better preservation of object information when downsampling from high- to low-dimensional channel space. These tokens prompt the mask decoder to predict the mask on the first frame, which is then propagated to the other frames.

# 3.4 Model Training

The training loss for UniPixel is a linear combination of language modeling loss and mask decoding losses [66], including a focal loss and dice loss for mask prediction, a mean-absolute-error (MAE) loss for IoU prediction, and a cross-entropy loss for objectness prediction. The loss weights are set to 1, 100, 5, 5, and 5, respectively. We train the model through a three-stage progressive alignment recipe. The datasets are listed in Tab. 12. In the first stage, we pre-train the sparse prompt encoder using 851K regional captioning data. Then, we align the LLM and mask decoder by training the $\mathrm { L } { \to } \mathbf { M }$ projector on 87K referring segmentation data. In the last stage, we further unfreeze the $\mathbf { M } { \xrightarrow { } } \mathbf { L }$ projector and mask decoder, and apply LoRA [26] on the visual encoder and LLM. The model is jointly trained on a large-scale corpus with around 1M samples for diverse tasks.
