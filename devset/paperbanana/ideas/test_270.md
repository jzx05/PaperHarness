# 3 Methods

## Figure caption (what the figure must convey)

Figure 2: Overview of our approach. (a) Segmentation modeling: the mask token embedding retrieves similar image features to generate masks (shown with matching colors). (b) Upsampling masks by multiple mask tokens, retrieving more details by more tokens. We use $N { = } 2$ to illustrate while using $N { = } 4$ in implementation. (c) We output open-ended text sequences with textual numbers for detection.

## Method section

# 3 Methods

As our method is applicable to various multimodal architectures, we first present a unified architectural abstraction in Section 3.1. Then, in Sections 3.2 and 3.3, we explain how to integrate box and mask representations into the open-ended language interface. Finally, in Section 3.4, we describe our multi-task data template for joint training.

Table 1: We abstract current multimodal architectures into three components: (1) Image tokenizer, converting images into visual tokens; (2) Text tokenizer, outputting text tokens; (3) Multimodal transformer, jointly processing visual and text tokens. We construct three variants by this formulation.   
# 3.1 Preliminary

Our goal is to unify fine-grained perception tasks into the open-ended language interface, thereby ensuring compatibility with any multimodal architecture that supports the same interface. We abstract existing multimodal architecture into three components based on the modalities they process: image tokenizer, text tokenizer and multimodal transformer, as shown in Table 1. For example, in LLaVA [43], the image tokenizer includes a vision encoder and MLP connector that extract visual features and map them into the LLM’s input space, while the multimodal transformer corresponds to the LLM. This abstraction applies not only to MLLMs with various image tokenizers [43, 40, 20] but also to vision generalist models with similar architectures [69], significantly broadening the scope of our method. To avoid confusion, we will refer to MLLMs by default in the following sections.

# 3.2 Bounding Box Representation

To align with the open-ended language interface while avoiding the addition of extra location tokens, we directly translate boxes into textual numbers. Each box is represented by the coordinates of its top-left $( x _ { 1 } , y _ { 1 } )$ and bottom-right $( x _ { 2 } , y _ { 2 } )$ corners. The continuous values of these coordinates are discretized into integers within [0, range], enclosed by $- \mathtt { b o x } >$ and $< / { \tt b o x } >$ tokens. If a class label is required, we simply prepend the textual class before the <box> token. For example, a box of a person can be represented as: person, $< \mathtt { b o x } > 4 6 5$ ,268,589, $3 4 4 < / \tt { b o x } >$ . This method converts boxes to open-ended sequences, effectively aligning with vision-language tasks.

Figure 2: Overview of our approach. (a) Segmentation modeling: the mask token embedding retrieves similar image features to generate masks (shown with matching colors). (b) Upsampling masks by multiple mask tokens, retrieving more details by more tokens. We use $N { = } 2$ to illustrate while using $N { = } 4$ in implementation. (c) We output open-ended text sequences with textual numbers for detection.

# 3.3 Mask Representation

Representing masks via the language interface is more challenging because masks contain more detailed information than boxes. Previous methods either use polygon formats, which sacrifice details, or assign textual classes to each pixel, resulting in overly long sequences. Therefore, a more efficient method to represent detailed masks is needed.

We observe that in MLLMs, the language interface is actually multimodal, where projected image features and text features are combined and jointly processed by the LLM. However, most existing methods ignore the output image features processed by the LLM. We argue that since MLLMs can express where and what objects are in text form, the mask information is already encoded in the image features. We just need to teach the model to decode this information. Therefore, we design a representation method based on image features and text embeddings. Instead of storing mask information in text embeddings, we use the text embeddings as query embeddings to extract mask information from the image features. The detailed approach is described below.

Segmentation by Embedding Retrieval. To incorporate the segmentation task using only the language interface, we reformulate it as an embedding retrieval problem. We first augment the basic vocabulary of the model with a ${ < M A S K > }$ token, which serves as the indicator for mask generation. When performing segmentation, the model is trained to output the ${ < M A S K > }$ token, as shown in Figure 2 (a). Formally, given an input image $\mathbf { x _ { v } }$ and a segmentation prompt $\mathbf { x _ { t } }$ , the model $\mathcal { F }$ generates the text response $\mathbf { y _ { t } }$ and corresponding output embeddings $\mathbf { h _ { t } }$ , image features $\mathbf { h } _ { \mathbf { v } }$ as:

$$
\begin{array} { r } { \mathbf { h } _ { \mathbf { v } } , \mathbf { y } _ { \mathbf { t } } , \mathbf { h } _ { \mathbf { t } } = \mathcal { F } ( \mathbf { x } _ { \mathbf { v } } , \mathbf { x } _ { \mathbf { t } } ) . } \end{array}
$$

We extract the mask token embedding $\mathbf { e _ { m } }$ corresponding to the ${ < } \tt { M A S K } >$ token from $\mathbf { h _ { t } }$ . To generate the segmentation mask, we compute the similarity between the mask token embedding $\mathbf { e _ { m } }$ and the image features $\mathbf { h } _ { \mathbf { v } }$ via a scaled dot product. Positive scores are retrieved to form the binary mask $\hat { \textbf { M } }$ This process is expressed as:

$$
\pmb { \mathscr { s } } = \frac { \mathbf { e _ { m } } \mathbf { h _ { v } } ^ { \top } } { \sqrt { d } } , \quad \hat { \mathbf { M } } = \mathbb { I } ( \pmb { \mathscr { s } } > 0 ) ,
$$

where $d$ is the embedding dimension, $\pmb { s }$ represents the similarity scores, and $\mathbb { I }$ is the indicator function that converts the similarity scores into a binary mask. By computing the dot product similarity between the mask token embedding and image features, we retrieve the most relevant image features corresponding to the mask token, thereby producing a mask aligned with the original image.

Our approach leverages MLLMs’ inherent capabilities for segmentation without task decoders. We hypothesize that, in well-encoded image features, features with the same semantics will group into clusters. Therefore, generating a mask token embedding equates to identifying the center of the relevant image feature cluster, while computing the similarity reflects this relationship. This approach can easily apply to other pixel-level tasks, such as depth estimation (see Table 20 in the appendix).

Upsampling by Multiple Mask Tokens. Due to the redundancy in visual information, it is common to process visual features at reduced resolutions. For example, the CLIP-L/14 [56] downsamples image features by a factor of 14. In above method, similarities are computed using downsampled image features, resulting in low-resolution masks. However, directly upsampling by interpolation leads to coarse results and suboptimal performance due to the high interpolation factor.

To address this issue, we propose an upsampling method by predicting multiple mask tokens. For an image $\mathbf { x } _ { \mathbf { v } } \in \mathbb { R } ^ { H \times W \times 3 }$ , we obtain image features $\mathbf { h } _ { \mathbf { v } } \in \mathbf { \breve { R } } ^ { \mathbf { \breve { H } } _ { p } \times W _ { p } \times \mathbf { \breve { d } } }$ downsampled by the patch size $p$ , where $d$ represents the feature dimension. Our target is to upsample the generated mask by $N$ times, producing $\hat { \mathbf { M } } _ { \mathrm { u p } } \in \mathbb { R } ^ { ( H _ { p } N ) \times ( W _ { p } N ) }$ from image features $\mathbf { h } _ { \mathbf { v } } \in \mathbb { R } ^ { H _ { p } \times W _ { p } \times d }$ . This requires decoding an $N \times N$ mask for each position in the image features. To achieve this, we train the model to autoregressively predict $N ^ { 2 } < \mathtt { M A S K } >$ tokens with embeddings $\{ { \bf e _ { m _ { i } } } \} _ { i = 1 } ^ { N ^ { 2 } }$ . Each token corresponds to a single position in the $N \times N$ upsampling grid, as illustrated in Figure 2 (b). For each mask token embedding $\mathbf { e _ { m _ { i } } }$ , we compute the similarity with the visual features $\mathbf { h } _ { \mathbf { v } }$ :

$$
s _ { i } = \frac { \mathbf { e } _ { \mathbf { m } _ { \mathrm { i } } } \mathbf { h } _ { \mathbf { v } } ^ { \mathrm { ~ T ~ } } } { \sqrt { d } } ,
$$

where $\mathbf { e _ { m _ { i } } } \in \mathbb { R } ^ { 1 \times d }$ , $\mathbf { h _ { v } } ^ { \top } \in \mathbb { R } ^ { d \times H _ { p } \times W _ { p } }$ , and $\pmb { s } _ { i } \in \mathbb { R } ^ { 1 \times H _ { p } \times W _ { p } }$ . These similarity scores $\{ s _ { i } \} _ { i = 1 } ^ { N ^ { 2 } }$ are then concatenated and reshaped into an upsampled similarity map:

$$
\begin{array} { r l } { \pmb { s } _ { \mathrm { c o n c a t } } = \mathrm { c o n c a t } ( \{ \pmb { s } _ { i } \} _ { i = 1 } ^ { N ^ { 2 } } ) , \ } & { \pmb { s } _ { \mathrm { c o n c a t } } \in \mathbb { R } ^ { N ^ { 2 } \times H _ { p } \times W _ { p } } , } \\ { \pmb { s } _ { \mathrm { u p } } = \mathrm { r e s h a p e } ( \pmb { s } _ { \mathrm { c o n c a t } } ) , \ } & { \pmb { s } _ { \mathrm { u p } } \in \mathbb { R } ^ { ( H _ { p } N ) \times ( W _ { p } N ) } . } \end{array}
$$

Figure 3: Multi-task data template examples. Red dots represent sampled grid point features, acting as local visual prompts for generating text sequences for nearby objects.

Finally, we retrieve positive scores in $ { s } _ { \mathrm { u p } }$ to generate the upsampled binary mask $\hat { \mathbf { M } } _ { \mathrm { u p } }$ . By default, we set $N = 4$ , predicting $1 6 < M \mathrm { { A S K } > }$ tokens, which upsamples the output mask by a factor of 4. The mask is then aligned with the original image resolution through interpolation.

Our method effectively leverages mask token embeddings as upsampling parameters, offering greater flexibility than traditional methods like bilinear interpolation and transposed convolution. Bilinear interpolation uses non-learnable parameters, while transposed convolution allows for learnable parameters, the same parameters are applied to all images after training. In contrast, we use embeddings generated by the network as the parameters, which can be customized for each image. This approach enables the model to generate optimal upsampling parameters dynamically, enhancing flexibility while achieving better performance (see Table 6).

Note that our method is fully compatible with open-ended language interfaces. We refer “open-ended" as the capability to generate variable-length text sequences terminated by an end-of-sequence token. In our approach, while we require fixed-length ${ < M A S K > }$ tokens for segmentation, the text generation itself remains open-ended. Only after the generation is complete, we check if the output contains <MASK> segments of the required length. Furthermore, the interaction with image features is also performed after text generation is finished.

# 3.4 Multi-Task Data Template

Based on the above designs, we construct multi-task data templates for joint training. We classify tasks into two categories based on prediction number: single-prediction tasks like grounding produce one box or mask, and multi-prediction tasks like object detection generate several boxes. Merging multiple outputs into a long sequence is inefficient and the order among them is hard to define, making autoregressive learning of the sequence difficult [8]. Therefore, we adopt a parallel decoding approach that splits multi-prediction tasks into independent subtasks, each handling one prediction in parallel. This strategy effectively accelerates inference and enhances task scalability.

Single prediction. For tasks only require a single prediction, our task template is: <Text Prompt><Image><Text Response>. As shown in Figure 3, we follow previous methods to construct text prompts and use our unified box and mask representation for text responses.

Multiple predictions. To efficiently support multi-prediction tasks, we split complex tasks into independent subtasks with single prediction, enabling parallel decoding within a batch. The key to achieving parallelism is to ensure all subtasks are independent. Typically, multiple boxes and masks correspond to different locations. Therefore, we introduce local image features in the input to differentiate these sub-tasks, serving as visual prompts. The template is structured as follows: <Text Prompt><Image><Local><Text Response>, where <Local> refers to local image features interpolated by grids sampled on the image. The core idea is that each grid point is responsible for detecting its spatially nearest objects. During training, each ground-truth object is assigned to its nearest grid point, while the remaining grid points are assigned to predict end-of-sequence tokens. During inference, as illustrated in Figure 3, we sample points over the image, typically of size $K \times K$ , resulting in a total of $M = K ^ { 2 }$ points. We then interpolate the image features at each of the $M$ grid locations to extract distinct grid features. These grid features, along with the global image features and the text prompt, are fed into the LLM. The example input sequence is structured as follows:

$$
\mathrm { { n , d u c k . < I m a g e > < L o c a l _ { 1 } > < L o c a l _ { 2 } > . . . < L o c a l _ { \cal M } > } }
$$

Table 2: Results on GiT [69]’s multi-task benchmark. “⋆” denotes the model is capable of the task but no number is reported. “-” means incapability. We highlight joint training improvements with bold font and follow [69] to list modules for specific functions.   
To enforce the independence of predictions for each grid point, we modify the self-attention mask to isolate each grid feature from the others. This ensures that the generation for one point does not influence another. Then we start generating in an autoregressive manner, with the difference that we predict $\mathbf { M }$ tokens at each forward step instead of just one. The generation process looks like this:

$$
< \mathrm { L o c a l } _ { 1 } > \ldots < \mathrm { L o c a l } _ { M } > \vert < T _ { 1 } ^ { 1 } > \ldots < T _ { M } ^ { 1 } > \vert < T _ { 1 } ^ { 2 } > \ldots < T _ { M } ^ { 2 } > \vert \ldots + T _ { M } ^ { 1 } > \vert \ .
$$

where $T _ { i } ^ { j }$ denotes the $j$ -th generated token for the $i$ -th grid sequence, and | distinguishes the tokens produced in each forward pass. This decoding strategy shares the same philosophy as blockwise prediction [65] in LLMs, accelerating inference by generating multiple tokens simultaneously.

After decoding, we obtain $M$ output sequences. For detection, some might identify objects (Duck, <box>... or $\complement \mathsf { o w }$ , $< \infty 0 x > \ldots )$ , while others corresponding to empty regions will predict end-ofsequence tokens. For instance segmentation, the process is identical, with the textual box representations $( < \mathtt { b o x } > \dots )$ being replaced by mask tokens (<MASK>...). This approach not only enhances efficiency but also simplifies the problem by breaking it down into simple, localized prediction tasks.
