# 4 Method

## Figure caption (what the figure must convey)

Figure 2: We introduce TransGesture, a new framework for gesture target estimation under the guidance of human gaze. We first use a frozen DINOv2 to extract scene tokens and then project them to $Z _ { \mathrm { g a z e } }$ and $Z _ { \mathrm { g e s t u r e } }$ with two linear layers. After adding head or body patch encodings, $Z _ { \mathrm { g a z e } }$ and $Z _ { \mathrm { g e s t u r e } }$ are updated by two separate transformer-based decoders. The outputs are fused by a multiblock joint cross attention transformer module and finally upsampled and decoded by a convolution mask head.

## Method section

# 4 Method

# 4.1 Model Architecture

Figure 2 illustrates our transformer-based, gaze-aware gesture target estimation model TransGesture. The framework consists of a large-scale frozen visual encoder and two transformer-based decoders dedicated to gaze and gesture representation learning, respectively. Their outputs are subsequently fused through a gesture-gaze joint cross-attention module to produce a segmentation mask of the gesture target and a binary existence prediction.

Shared Backbone. Inspired by recent advances in VLMs [64, 65] and prior work on human pose and gaze estimation [66, 53], we utilize visual representations from a large-scale, frozen pretrained feature extractor as input to our downstream gesture target estimation model. While such extractors encode rich semantic information, gesture target estimation fundamentally relies on fine-grained spatial reasoning across instances. We empirically found that DINOv2 [67] outperforms CLIPbased encoders in preserving intra-instance token coherence, leading to more accurate gesture target estimation. While CLIP excels at semantic discrimination, its token embeddings are less spatially consistent across instances in our task setting.

Specifically, for an input RGB image $X \in \mathbb { R } ^ { H _ { \mathrm { i n } } \times W _ { \mathrm { i n } } \times 3 }$ , the frozen visual encoder provide the visual feature $Z = f _ { \phi } ( X )$ , where $Z \in \mathbb { R } ^ { \breve { H } \times W \times d _ { \mathrm { m o d e l } } }$ . $H$ and $W$ is the height and width of the output feature map, defined by $\dot { H } = H _ { \mathrm { i n } } / P$ and $W = W _ { \mathrm { i n } } / P$ , where $P$ is the patch size of the token.

Head and Body Patch Encoding. To incorporate the head position and body positions of a subject person who perform gestures, we construct two downsampled, binarized masks $M _ { \mathrm { h e a d } } \in \mathbb { R } ^ { H \times W }$ and $M _ { \mathrm { b o d y } } \in \mathbb { R } ^ { H \times W }$ . While $M _ { \mathrm { b o d y } }$ is extracted by the subject’s person bounding box $X _ { \mathrm { s u b j e c t } }$ , RetinaFace-ResNet50 [68] predicts $M _ { \mathrm { h e a d } }$ and uses the eye key points $X _ { \mathrm { l e y e } }$ and $X _ { \mathrm { r e y e } }$ to match the head to extracted subject bounding boxes. Two learnable patch encoding $\mathbf { P E _ { h e a d } } \in d _ { \mathrm { g a z e } }$ and $\mathbf { P E _ { b o d y } } \in \ d _ { \mathrm { g e s t u r e } }$ are used to enhance selected region for downstream gaze and gesture decoders. Consequently, we have:

$$
{ \it Z } _ { \mathrm { g a r e } } = { \it Z } + M _ { \mathrm { h e a d } } \cdot \mathrm { P E } _ { \mathrm { h e a d } } \qquad ( 1 ) \qquad { \it Z } _ { \mathrm { g e s u r e } } = { \it Z } + M _ { \mathrm { b o d y } } \cdot \mathrm { P E } _ { \mathrm { b o d y } }
$$

where $Z _ { \mathrm { g a z e } } \in \mathbb { R } ^ { H \times W \times d _ { \mathrm { g a z e } } }$ and $Z _ { \mathrm { g e s t u r e } } \in \mathbb { R } ^ { H \times W \times d _ { \mathrm { g e s t u r e } } }$ are feature maps projected from $Z$ , additional absolute 2D sinusoidal position embeddings [69] are added to each visual feature before adding the position encoding.

Transformer-based Gaze Decoder. We employ a frozen gaze decoder, pre-trained on the GazeFollow dataset[23], to extract feature representations of gaze targets. The decoder consists of a stack of Transformer layers designed to model spatial dependencies relevant to gaze estimation. It takes as input the head-conditioned feature map $Z _ { \mathrm { g a z e } }$ , which encodes the positional and contextual visual information centered on the subject’s head. Leveraging self-attention, the decoder captures fine-grained relationships between different spatial regions in $Z _ { \mathrm { g a z e } }$ , enabling it to infer the likely direction and location of the person’s gaze. We freeze the decoder to preserve its pre-learned self-attention patterns and prevent overfitting during training on our gesture dataset.

Transformer-based Gesture Decoder. To refine the feature representation for gesture understanding, we introduce other lightweight learnable Transformer layers that capture spatial dependencies critical for gesture existence classification and target mask prediction. The input $Z _ { \mathrm { g e s t u r e } }$ is first reshaped from $H \times W \times d _ { \mathrm { g e s t u r e } }$ to $H W \times d _ { \mathrm { g e s t u r e } }$ , where $H W$ is the length of visual tokens and $d _ { \mathrm { g e s t u r e } }$ is a smaller feature dimension. Then a learnable gesture existence token $t _ { \mathrm { e x i s t } } \in \mathbb { R } ^ { d _ { \mathrm { g e s t u r e } } }$ is concatenated to $Z _ { \mathrm { g e s t u r e } }$ :

$$
\begin{array} { r } { Z _ { \mathrm { g e s t u r e } } ^ { \prime } = [ t _ { \mathrm { e x i s t } } , \underbrace { t _ { 1 } , t _ { 2 } , t _ { 3 } , \cdot \cdot \cdot , t _ { H \times W } } _ { Z _ { \mathrm { g e s u r e } } } ] \in \mathbb { R } ^ { H W \times d _ { \mathrm { g e s t u r e } } } } \end{array}
$$

$\boldsymbol { Z } _ { \mathrm { g e s t u r e } } ^ { \prime }$ is used as the input of the gesture transformer decoder. A 2-layer MLP takes $t _ { \mathrm { e x i s t } }$ of the last layer as the input and output the existence score of deictic gesture.

Gesture-Gaze Joint Cross Attention (JCA). To enhance the feature integration of gaze and gesture, we apply a joint cross attention layer to fuse tokens. Assume $F _ { \mathrm { g a z e } } ^ { \mathrm { ~ \tiny ~ \breve ~ { ~ } ~ } } \in \mathbb { R } ^ { H W \times d _ { \mathrm { g a z e } } }$ and ${ \cal F } _ { \mathrm { g e s t u r e } } \in \mathbb { R } ^ { H W \times d _ { \mathrm { g e s t u r e } } }$ are the output of the Transformer-based gaze and gesture decoder. A projection function $f ^ { g }$ is used to alignment dimension of $F _ { \mathrm { g a z e } }$ to $F _ { \mathrm { g e s t u r e } }$ . Thus, the gesture-gaze joint feature is defined by:

$$
\begin{array} { r } { F _ { \mathrm { j o i n t } } = \underbrace { \left[ s _ { 1 } , s _ { 2 } , s _ { 3 } , \cdots , s _ { H \times W } , \underbrace { t _ { 1 } , t _ { 2 } , t _ { 3 } , \cdots , t _ { H \times W } } _ { f ^ { g } ( F _ { \mathrm { g a r e } } ) } \right] } _ { f ^ { g } ( F _ { \mathrm { g a r e } } ) } \in \underbrace { \mathbb { R } ^ { 2 H \times W } } _ { F _ { \mathrm { g e s u r e } } } \in \mathbb { R } ^ { 2 H \times W \times d _ { \mathrm { g e s u r e } } } } \end{array}
$$

Then, the module performs cross-attention between $F _ { \mathrm { g e s t u r e } }$ and $F _ { \mathrm { j o i n t } }$

$$
\begin{array} { r } { Q = F _ { \mathrm { g e s u r e } } W _ { q } , K = F _ { \mathrm { j o i n t } } W _ { k } , V = F _ { \mathrm { j o i n t } } W _ { v } , } \\ { A = \mathrm { S o f t m a x } ( Q K ^ { T } / d _ { \mathrm { g e s u r e } } ) , J \mathrm { o i n t C r o s s A t t e n t i o n } ( F _ { \mathrm { g e s u r e } } , F _ { \mathrm { j o i n t } } ) = A V } \end{array}
$$

Figure 3: Baseline models for gesture target estimation.

Moreover, as in self-attention, we also use multiple heads when we apply gesture-gaze joint cross attention in the Transformer model. Layer Normalization and a feed-forward network is also connected after the joint cross attention. The design simplifies the fusion process without weakening the interaction between gaze tokens and gesture tokens.

Joint Learning Objective. We train our model using a joint multitask objective that combines pixelwise binary cross-entropy loss for gesture target segmentation and focal loss for gesture existence prediction. The ground truth for the segmentation task is a binary mask $Y _ { \mathrm { m a s k } } \in \Breve { \mathbb { R } } ^ { H \times W }$ , while the gesture existence is supervised with a binary label $Y _ { \mathrm { e x i s t } }$ . We use focal loss to address class imbalance in the existence prediction task. The overall training loss is defined as:

$$
{ \mathcal { L } } _ { \mathrm { t o t a l } } = ( 1 - \beta ) \cdot { \mathcal { L } } _ { \mathrm { B C E } } ( Y _ { \mathrm { m a s k } } , \hat { Y } _ { \mathrm { m a s k } } ) + \beta \cdot { \mathcal { L } } _ { \mathrm { f o c a l } } ( Y _ { \mathrm { e x i s t } } , \hat { Y } _ { \mathrm { e x i s t } } )
$$

# 4.2 Model Training

Stage 1: Pre-training for Gaze Decoder. We first pre-train the gaze decoder on the GazeFollow dataset[23] to precisely extract gaze-related features. Specifically, we modify the original model architecture by removing all gesture-related branches and appending a dedicated gaze prediction head after the gaze decoder. The training objective is formulated as minimizing the pixel-wise binary cross-entropy loss for gaze target heatmap prediction. An auxiliary head regression loss [52] for 2D spatial guidance is also used. During pre-training, we freeze the visual encoder parameters and exclusively optimize all weights associated with the gaze decoder, including the head positional encoding [53].

Stage 2: Fine-tuning End-to-End. In this stage, we always keep the visual encoder weights and gaze decoder frozen, and continue to update the weights in the gesture decoder and fusion modules. The training objective is the joint multitask loss function defined in Formula 6.

# 4.3 Baselines

Apart from the gesture-gaze joint cross attention fusion module, we also introduce several baseline fusion strategies designed for gesture target estimation. These baseline models serve as initial benchmarks and can be considered as different varient of TransGesture, providing insights into the effectiveness of incorporating multimodal information such as gaze direction and visual context. Each baseline employs a shared frozen visual encoder and separate decoders for gaze and gesture targets, but they differ in their approach to fusing gesture and gaze cues.

Direct Fusion. Direct fusion integrates gaze and gesture visual features via straightforward concatenation. Specifically, the visual encoder extracts visual features, and the gaze decoder provides gaze features. These two feature vectors are concatenated along the channel dimension and then passed to the gesture decoder. Formally, the fusion can be described as: $\boldsymbol { F } _ { \mathrm { f u s i o n } } = \mathbf { C o n c a t } ( F _ { \mathrm { g a z e } } , F _ { \mathrm { g e s t u r e } } )$ .

This simple concatenation facilitates the basic integration of multimodal information but does not explicitly model interactions between modalities.

Conv Fusion. Deep convolution fusion method employs a more sophisticated convolution-based fusion strategy designed to capture richer multimodal interactions. After obtaining visual features and gaze features , these features are concatenated and subsequently processed through convolutional layers (denoted as Conv) in residual blocks (ResBlock) [70] to better integrate and refine multimodal interactions. The single step fusion operation can be formally represented as:

The Conv Fusion approach thus explicitly learns interactions between gaze and visual contexts, enhancing the ability of the model to accurately predict gesture targets in complex scenes.
