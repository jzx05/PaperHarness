# 3 Method

## Figure caption (what the figure must convey)

Figure 2: InstructHOI involves two interaction prediction branches: the multi-modal reasoning branch and the visual interaction decoder. The former includes Context-aware Instruction Generator (CIG), Interest Token Selector (ITS), and Multi-Modal Reasoning (MMR). CIG combines visual context with linguistic instructions to generate context-aware instructions $T _ { i n }$ (Sec. 3.3). ITS then adaptively filters image tokens and reorganizes the reasoning token sequences $T _ { f }$ to align the reasoning process with interaction regions (Sec. 3.4). Finally, the LFM’s language model in MMR, fine-tuned with LoRA, uses $T _ { f }$ to conduct multi-modal reasoning, generating pair-level interaction texts (Sec. 3.5). Meanwhile, the visual interaction decoder utilizes pair and global image features to perform interaction decoding (Sec. 3.5).

## Method section

# 3 Method

# 3.1 Overall Architecture

The overall architecture of InstructHOI is illustrated in Fig. 2. Given an image $I$ , an off-the-shelf object detector (i.e., DETR [49]) is first employed to localize human and object instances $( B _ { h } , B _ { o } )$ , and then obtain the Human-Object (H-O) pair features $V _ { h \& o }$ by concatenating the instance features from DETR for each H-O pair. Meanwhile, following the dynamic image encoding strategy in [50], we dynamically split the image $I$ and obtain the global and local images $( I _ { g l o b a l } , I _ { l o c a l } )$ , which are then separately encoded into the global and local image features $( V _ { g } , V _ { l } )$ , using the pretrained image encoder of LFM (i.e., InternVL2 [50]).

InstructHOI involves two interaction prediction branches: the multi-modal reasoning branch and the visual interaction decoder. The former branch mainly includes three components: Context-aware Instruction Generator (CIG), Interest Token Selector (ITS), and Multi-Modal Reasoning (MMR). To direct LFM in facilitating multi-modal reasoning and achieving pair-level interaction prediction, CIG first extracts the appearance and spatial context embedding $T _ { v }$ of each H-O pair, which is then inserted into linguistic instructions, forming pair-specific context-aware instructions $T _ { i n }$ (Sec. 3.3). Furthermore, to align reasoning process with interaction regions, ITS filters informative tokens from local image tokens $T _ { l }$ based on the instructions $T _ { i n }$ , and then reorganizes them into reasoning token sequences $T _ { f }$ (Sec. 3.4). The LFM’s language model in MMR, fine-tuned with LoRA, utilizes the filtered token sequences $T _ { f }$ to achieve pair-level interaction reasoning and acquire interactionreasoning probability distribution $S _ { 2 }$ (Sec. 3.5). Meanwhile, in the visual interaction decoder, the pair features $V _ { h \& o }$ act as Query, while the global image features $V _ { g }$ act as Key and Value, performing interaction decoding and yielding interaction-decoding probability distribution $S _ { 1 }$ (Sec. 3.5). Finally, both distributions $S _ { 1 }$ and $S _ { 2 }$ are combined to yield the final interaction score.

# 3.2 HOI-domain Fine-tuning

Different from task-specific models, Large Foundation Models (LFMs) are typically pretrained on vast and diverse datasets, acquiring general-domain knowledge across both visual and linguistic modalities. However, such general models often struggle to achieve accurate zero-shot interaction prediction, due to the gap between general knowledge and that specific to HOI domain [25]. To bridge the knowledge gap and enhance the interaction reasoning capability for HOI detection, we introduce a multi-modal LFM (i.e., InternVL2) and conduct HOI-domain fine-tuning on a generated high-quality dataset.

Figure 3: The illustration of Interest Token Selector. It contains three steps: token selection, matrix construction and sequence reorganization.

Specifically, we employ a light-weight adaptation strategy (i.e., LoRA) to facilitate efficient and low-consumption fine-tuning. As shown in Fig. 2, we freeze the entire pretrained LFM model, including the image encoder, the Vision-Language MLP (V-L MLP), and the language model, while only training a few injectable parameters (about $0 . 8 \%$ of the pretrained model’s parameters) for the language model of InternVL2, acquiring fine-tuned model $\pi _ { \theta } ^ { l o r a }$ . Additionally, due to the limited availability of HOI reasoning data [25], we aggregate five existing image-only HOI datasets [51, 52, 53, 54, 55] and build a high-quality dataset containing $\mathbf { 1 4 0 K }$ image-text pairs across 1K object categories, 600 action categories, and 15K HOI categories. To acquire interaction reasoning texts, we transform original one-hot labels into Question&Answer conversations. E.g., for a human-bike pair with ‘sit’ and ‘ride’ interactions, the conversation is formulated as: {Question: Reason the interaction relationships between humans and objects in the image; Answer: Human is sitting on and riding a bike}. Moreover, to avoid potential data leakage during evaluation, all testing data used in the experiments are excluded from the fine-tuning dataset. The visualization of the dataset is presented in the Supplementary Material.

# 3.3 Context-aware Instruction Generator (CIG)

Recent studies [56, 57] explore the potential reasoning capabilities of LFMs for tackling complex visual tasks using different strategies, e.g., chain-of-thought language instruction [27]. However, reasoning about the ambiguous interactions in complex scenarios needs accurate guidance to assist LFM in understanding the spatial relationship and instance appearance of each H-O pair, while language-only instructions can hardly provide these visual context clues. To remedy this, we develop a Context-aware Instruction Generator (CIG), which incorporates the informative visual context of each H-O pair in linguistic instructions, providing multi-modal guidance for pair-level interaction reasoning.

As shown in Fig. 2, we first derive the pair features $V _ { h \& o }$ by combining the instance features for each H-O pair, which are extracted from the hierarchical backbone of the object detector and contain discriminative characteristics of each instance. Then, the multi-level $V _ { h \& o }$ are flattened and concatenated, serving as the visual appearance representations of each H-O pair. To further encourage LFM to be aware of spatial relationships, we encode H-O spatial context based on the localization boxes $B _ { h } \& B _ { o }$ . Following the previous works [58, 21], we extract spatial features from $B _ { h } \& B _ { o }$ , by calculating the intersection-over-union, scaled distance, spatial direction, etc. Subsequently, both appearance and spatial features are mapped to a dimensionality of $d$ , forming the visual context embedding $T _ { v }$ . The process can be formulated as:

$$
T _ { v } = \mathrm { M a p } \left( \mathrm { S P E n c } \left( B _ { h } , B _ { o } \right) , V _ { h \gimel o } \right) ,
$$

where $\operatorname { S P E n c } ( \cdot )$ represents spatial feature encoding, and $\mathrm { M a p } ( \cdot )$ indicates feature mapping operation. Meanwhile, the linguistic instructions are also encoded into linguistic context embedding $T _ { s }$ using the tokenizer of InternVL2.

Inspired by the $\mathrm { ^ { \circ } V i T }  \mathrm { V \mathrm { - } L M L P }  \mathrm { L L M ^ { \circ } }$ architecture in the existing studies (e.g., LLaVA [59]), we leverage a two-layer instruction projector to map the visual context embedding $T _ { v }$ into the linguistic embedding space, eliminating the knowledge gap between visual and linguistic modalities. Finally, the pair-level visual context embedding $T _ { v }$ is fused with the linguistic context embedding $T _ { s }$ , forming pair-level context-aware instructions $T _ { i n }$ . Overall, the process can be formulated as:

$$
T _ { i n } = \mathrm { C o n c a t } \left( \mathrm { P r o j } _ { I } \left( T _ { v } \right) , T _ { s } \right) ,
$$

where $\mathrm { P r o j } _ { I } ( \cdot )$ indicates the instruction projector, which consists of a two-layer MLP followed by a GeLU layer and $\mathrm { C o n c a t } ( \cdot )$ denotes the concatenation operation.

# 3.4 Interest Token Selector (ITS)

According to the dynamic image encoding strategy [50], input image $I$ is typically dynamically split, acquiring global and local images $( I _ { g l o b a l } , I _ { l o c a l } )$ , where the global image $I _ { g l o b a l }$ provides a holistic image context, and the local images $I _ { l o c a l }$ offer region-level context information. Considering that, within an image, the interactive regions of H-O pairs also dynamically vary based on their locations and interaction categories. E.g., for ⟨human, hold, apple⟩, the interactive region mainly focuses on the hand regions, while for ⟨human, kick, football⟩, the interactive region shifts to the leg regions. To align pair-level reasoning with the corresponding interaction regions, we develop an Interest Token Selector (ITS), which evaluates the interaction relevance of local images $I _ { l o c a l }$ for each H-O pair, based on the context-aware instructions $T _ { i n }$ . Thus, ITS can adaptively select the informative image tokens and then reorganizes the reasoning token sequence for each H-O pair.

Following the multi-modal reasoning mechanism in InternVL2, the image features $( V _ { l } , V _ { g } )$ are projected into linguistic space using the V-L MLP of InternVL2, acquiring image tokens $( \bar { T _ { l } } , T _ { g } )$ . Additionally, as depicted in Fig. 3, the Interest Token Selector contains three steps: token selection, matrix construction and sequence reorganization. Firstly, to extract the representative tokens from the instructions $T _ { i n }$ , we calculate the cosine similarity between $T _ { i n }$ and global image tokens $T _ { g }$ , and select the top- $n$ most similar ones as representative instruction tokens $\overline { { T } } _ { i n }$ , as follows:

$$
\boldsymbol { \overline { { T } } } _ { i n } = \operatorname { M a t c h } { ( T _ { i n } , T _ { g } ) } \in \mathbb { R } ^ { N _ { p } \times n \times d } ,
$$

where Match $( \cdot )$ represents the cosine similarity operation and selection, $N _ { p }$ and $d$ indicate the number of H-O pairs and token dimension, respectively. Afterwards, a self-attention layer is employed to facilitate feature fusion and context propagation between $\overline { { T } } _ { i n }$ and the local image tokens $T _ { l }$ . An MLP is then applied to predict the interaction relevance of local images for each H-O pair, constructing interaction-relevance matrix $M _ { i r }$ , as follows:

$$
\begin{array} { r } { M _ { i r } = \mathrm { M L P } ( \mathrm { S e l f A t t n } ( Q , K , V : \mathrm { c o n c a t } ( \overline { T } _ { i n } , T _ { l } ) ) ) \in \mathbb { R } ^ { N _ { p } \times N _ { l } } , } \end{array}
$$

where ${ \mathrm { S e l f A t t n } } ( \cdot )$ represents a self-attention layer and $N _ { l }$ indicates the number of local images.

Finally, we use softmax operation to calculate the relevance probability distribution based on the matrix $M _ { i r }$ , subsequently selecting the informative tokens from $T _ { l }$ and reorganizing the reasoning token sequence $T _ { f }$ for each H-O pair in the format of [⟨selected local images tokens⟩, ⟨global image tokens⟩, ⟨instruction tokens⟩], as follows:

$$
T _ { f } = \mathrm { C o n c a t } ( \widetilde { T } _ { l } , T _ { g } , T _ { i n } ) , \quad \mathrm { w h e r e } \ \widetilde { T } _ { l } = \mathrm { F i l t e r } \left( T _ { l } , M _ { i r } \right) ,
$$

$\widetilde { T } _ { l }$ represents the selected local images tokens and Filter $( \cdot )$ indicates the image token filtering operation based on the interaction-relevance matrix. The visualization of ITS are provided in the Supplementary Material.

# 3.5 Inference and Training

Inference. The inference process is illustrated in Fig. 2. InstructHOI involves two interaction prediction branches: the visual interaction decoder and the multi-modal reasoning branch. In the visual interaction decoder, the interaction decoding is performed based on the visual representations, taking pair features $V _ { h \& o }$ as Query and global image features $V _ { g }$ as Key and Value, and yields interaction-decoding probability distribution $S _ { 1 }$ :

$$
S _ { 1 } = \mathrm { P r o j } _ { d } ( \mathrm { C r o s s A t t n } ( Q : V _ { h \& o } ; K , V : V _ { g } ) ) \in \mathbb { R } ^ { N _ { p } \times N _ { c } } ,
$$

where $\mathrm { { C r o s s A t t n } ( \cdot ) }$ indicates the cross-attention operation, and $\mathrm { P r o j } _ { d } ( \cdot )$ represents the distribution projector, which consists of a MLP followed by a sigmoid operation, and $N _ { c }$ represents the number of interaction categories.

For the multi-modal reasoning branch, the fine-tuned InternVL2, $\pi _ { \theta } ^ { l o r a }$ , utilizes the refined reasoning token sequence $T _ { f }$ to conduct multi-modal reasoning and generate pair-level interaction text descriptions. Next, we calculate textual cosine similarity between $L _ { p }$ and textual HOI labels $L _ { t }$ , and then compute interaction-reasoning probability distribution $S _ { 2 }$ , following [43]:

$$
S _ { 2 } = \mathrm { S o f t m a x } \left( \mathrm { F } _ { \mathrm { c o s } } \left( L _ { p } , L _ { t } \right) \right) , \quad \mathrm { w h e r e } L _ { p } = \pi _ { \theta } ^ { l o r a } \left( T _ { f } \right)
$$

where $\mathrm { F _ { c o s } ( \cdot ) }$ indicates the cosine similarity operation, and $S _ { 2 } ~ \in ~ \mathbb { R } ^ { N _ { p } \times N _ { c } }$ . Finally, the total interaction prediction score is obtained by combining distributions $S _ { 1 }$ and $S _ { 2 }$ :

$$
S _ { h o i } = \left( S _ { h } \right) ^ { \lambda } \cdot \left( S _ { o } \right) ^ { \lambda } \cdot S _ { 1 } \cdot S _ { 2 } ,
$$

where $S _ { h }$ and $S _ { o }$ indicate the detection scores of human and object instances from the object detector, respectively.

Training. To supervise the visual interaction decoder, we employ the following Focal Loss:

$$
\mathcal { L } _ { v } = \frac { 1 } { \sum _ { i = 1 } ^ { N _ { p } } \sum _ { c = 1 } ^ { N _ { c } } \mathbf { y } ^ { i , c } } \sum _ { i = 1 } ^ { N _ { p } } \sum _ { c = 1 } ^ { N _ { c } } \mathrm { F o c a l L o s s } ( \mathbf { y } ^ { i , c } , S _ { 1 } ^ { i , c } ) ,
$$

where $\mathbf { y } ^ { i , c } \in \{ 0 , 1 \}$ in $\mathbf { y }$ indicates whether the groundtruth of the $i$ -th human-object pair contains the $c$ -th interaction class and $S _ { 1 } ^ { i , c }$ in $S _ { 1 }$ is the corresponding predicted probability. In addition, to supervise the multi-modal reasoning branch, we adopt similarity constraint loss, as follows:

$$
\mathcal { L } _ { s i m } = - \frac { 1 } { N _ { p } } \sum _ { i = 1 } ^ { N _ { p } } \log \frac { \sum _ { c = 1 } ^ { N _ { c } } \mathbf { y } ^ { i , c } \cdot \mathbf { Z } ( i , c ) } { \sum _ { j = 1 } ^ { N _ { c } } \mathbf { Z } ( i , j ) } , \quad \mathrm { w h e r e } \ \mathbf { Z } ( i , j ) = \mathrm { e x p } ( \mathrm { F } _ { \mathrm { c o s } } ( L _ { p } ^ { i } , L _ { t } ^ { j } ) ) .
$$

Overall, the total loss function is formulated as: $\mathcal { L } = \mathcal { L } _ { v } + \alpha \mathcal { L } _ { s i m }$ .
