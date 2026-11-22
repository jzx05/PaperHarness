# 3 Method

## Figure caption (what the figure must convey)

Figure 2: The overview of our proposed CroPe. The CPTG module receives image features $[ \bar { P _ { 2 } } , P _ { 3 } , P _ { 4 } ]$ from the visual encoder and global text features $T$ from the text encoder. It processes them through Domain-Specific Perception, Domain-Invariant Regularization, and Gated Complementary Fusion to generate multi-level complementary-perceptive text embeddings $\widehat { T } = [ \widehat { T } _ { 1 } , \widehat { T } _ { 2 } , \widehat { T } _ { 3 } ]$ . Next, the RCTVF module fuses $\widehat { T }$ into the multi-scale visual features $[ F _ { 1 } , F _ { 2 } , F _ { 3 } , F _ { 4 } ]$ through Unified Attention and Reverse Decoding Chain, outputs the multi-scale semantic compensated visual features $Q ^ { * } = [ Q _ { 1 } ^ { * } , Q _ { 2 } ^ { * } , Q _ { 3 } ^ { * } , Q _ { 4 } ^ { * } ]$ , which are then passed into the segmentation head to obtain the final segmentation predictions.

## Method section

# 3 Method

In this section, we first give the task formulation of an unsupervised domain adaptation (UDA) scene understanding in adverse scenes in $\ S 3 . 1$ and then describe our method in detail. As shown in Figure 2, our proposed CroPe consists of two components, a Complementary-Perceptive Text Generation $\ S 3 . 2$ and a Reverse Chain Text-Visual Fusion $\ S 3 . 3$ .

# 3.1 Task Formulation

Given a training sample $( I ^ { S } , I ^ { T } , y ^ { S } )$ , where $( I ^ { S } , I ^ { T } ) \in \mathbb { R } ^ { 3 \times H \times W }$ represents the input images of the training set from the source domain $S$ and the target domain $T$ , and $y ^ { S ^ { \star } } \in \mathbb { R } ^ { H \times W }$ is the corresponding image label from the source domain, $H$ and $W$ represent the resolution. The goal of the UDA scene understanding task is to use $I ^ { S } , y ^ { S }$ , and $I ^ { T }$ for training a model with good segmentation performance in the target domain test set.

# 3.2 Complementary-Perceptive Text Generation

The Complementary-Perceptive Text Generation (CPTG) aims to obtain a set of multi-level complementary-perceptive text embeddings to provide more effective completion and alignment for cross-modal semantic compensation from textual to visual modality. A key challenge of CPTG is the design of textual prompts, as using learnable or hand-crafted text prompts alone poses the risks of overfitting and limited flexibility, respectively. Therefore, we propose to use learnable prompts as the core and combine them with hand-crafted prompts in the Domain-Invariant Regularization to complement each other.

Figure 2: The overview of our proposed CroPe. The CPTG module receives image features $[ \bar { P _ { 2 } } , P _ { 3 } , P _ { 4 } ]$ from the visual encoder and global text features $T$ from the text encoder. It processes them through Domain-Specific Perception, Domain-Invariant Regularization, and Gated Complementary Fusion to generate multi-level complementary-perceptive text embeddings $\widehat { T } = [ \widehat { T } _ { 1 } , \widehat { T } _ { 2 } , \widehat { T } _ { 3 } ]$ . Next, the RCTVF module fuses $\widehat { T }$ into the multi-scale visual features $[ F _ { 1 } , F _ { 2 } , F _ { 3 } , F _ { 4 } ]$ through Unified Attention and Reverse Decoding Chain, outputs the multi-scale semantic compensated visual features $Q ^ { * } = [ Q _ { 1 } ^ { * } , Q _ { 2 } ^ { * } , Q _ { 3 } ^ { * } , Q _ { 4 } ^ { * } ]$ , which are then passed into the segmentation head to obtain the final segmentation predictions.

Specifically, we first input the learnable text prompt of each category $[ V ] _ { 1 } [ V ] _ { 2 } \dots [ V ] _ { M } [ \mathrm { c l a s s } ]$ into the text encoder to generate the corresponding raw text embeddings $\bar { T } \in \bar { \mathbb { R } } ^ { C \times D }$ , where $V$ , [class], $M , C$ , and $D$ denote the context word, category name, the number of context words, the number of categories, and the dimension of text embedding, respectively.

Decoupling Strategy. Instead of direct optimization of $T$ , we propose a decoupling strategy to learn two independent structures of textual prompts, i.e., generality and domain awareness. Specifically, we use two identical multi-layer perceptrons (MLPs) (with non-shared weights) to decouple $T$ into the domain-specific embedding $\mathbf { \bar { \boldsymbol { T } } } _ { S } \in \mathbb { R } ^ { C \times D }$ and the domain-invariant embedding $\boldsymbol { T _ { I } } ^ { \bullet } \in \mathbb { R } ^ { C \times D }$ . Meanwhile, to ensure clear semantic independence between these two decoupled feature embeddings, we apply an orthogonality constraint on $T _ { S }$ and $T _ { I }$ . The orthogonal loss is defined as follows:

$$
L _ { o r t h } = \left\| \langle T _ { S } , T _ { I } \rangle \right\| ^ { 2 } ,
$$

where $\langle . , . \rangle$ represents the cosine similarity. By explicitly decoupling $T _ { S }$ and $T _ { I }$ , we can establish optimization objectives for domain invariance and domain perception independently.

Domain-Specific Perception. To enhance the domain-awareness ability of $T _ { S }$ , we propose a domainspecific perception module where the correlation of $T _ { S }$ and the visual representation is explored and mined. To balance computational efficiency and the richness of domain-specific information, we use the last three level features $[ P _ { 2 } , P _ { 3 } , P _ { 4 } ]$ from the visual encoder as the visual clues with the domain perception. Then, both $T _ { S }$ and $[ P _ { 2 } , P _ { 3 } , P _ { 4 } ]$ are projected from $D$ to the channel dimension $D _ { d }$ through linear layers, with $T _ { S }$ mapped to the query tokens $Q _ { T _ { S } }$ , and $P _ { i }$ mapped to the key tokens $K _ { P _ { i } }$ and value tokens $V _ { P _ { i } }$ , where $i \in \{ 2 , 3 , 4 \}$ . Through attention interactions, $T _ { S }$ can capture multi-level domain-specific information, the process is expressed as:

$$
Q _ { T _ { i } ^ { * } } = Q _ { T _ { i - 1 } ^ { * } } + \mathrm { S o f t m a x } \left( \frac { Q _ { T _ { i - 1 } ^ { * } } K _ { P _ { i + 1 } } ^ { \top } } { \sqrt { D _ { d } } } \right) V _ { P _ { i + 1 } } , i \in \left\{ 1 , 2 , 3 \right\} ,
$$

where $T _ { 0 } ^ { * } = T _ { S }$ . Finally, each output $Q _ { T _ { i } ^ { * } }$ is restored from $D _ { d }$ to $D$ dimension through a linear layer, obtaining $T ^ { * } = [ T _ { 1 } ^ { * } , T _ { 2 } ^ { * } , T _ { 3 } ^ { * } ] \in \mathbb { R } ^ { 3 \times C \times { \bar { D } } }$ as the multi-level perception output. By aligning $T _ { S }$ and the visual space, we obtain the domain-specific perceptive embedding $T ^ { * }$ which captures the local and global context.

Domain-Invariant Regularization. To enable the domain-invariant embedding $T _ { I }$ to effectively generalize across different domains, we utilize manually designed prompts that provide general representations and maintain invariance. Concretely, by creating a general text prompt and obtaining the corresponding text embedding $T _ { C } ~ \in ~ \mathbb { R } ^ { C \times D }$ through the text encoder, we exploit a cosine similarity soft constraint $L _ { a l i g n }$ between $T _ { I }$ and $T _ { C }$ , ensuring that $T _ { I }$ does not deviate excessively from $T _ { C }$ , thereby maintaining the domain robustness. The soft constraint $L _ { a l i g n }$ is defined as follows:

$$
L _ { a l i g n } = 1 - \left. T _ { I } , T _ { C } \right. .
$$

By minimizing the $L _ { a l i g n }$ in Equation (3), we can both prevent $T _ { I }$ from overfitting to a specific domain and allow $T _ { I }$ to learn more generalized representations.

Gated Complementary Fusion. To generate complementary-perceptive text embedding, we propose a gated complementary fusion that integrates domain-specific and domain-invariant text embeddings through dynamically adjusting the contribution of each embedding. Primarily, a Gating Unit is designed. In this unit, $\check { T _ { I } } \in \mathbb { R } ^ { \check { C } \times D }$ is broadcasted and concatenated with $T ^ { * } \in \mathbf { \dot { \mathbb { R } } ^ { 3 \times C \times D } }$ along the dimension of the feature as the input, and then passed through a linear layer to obtain the fused feature $T _ { f u s e } \in \mathbb { R } ^ { 3 \times C \times D }$ . Meanwhile, we fed the input into a single hidden layer multilayer perceptron (MLP) and a Sigmoid activation function to learn class-specific gating weights $\{ \alpha , \beta \} \in \mathbb { R } ^ { 1 \times C \times 1 }$ for $T _ { I }$ and $T _ { f u s e }$ . Finally, we obtain the multi-level complementary-perceptive text embeddings $\widehat { T } = [ \widehat { T } _ { 1 } , \widehat { T } _ { 2 } , \widehat { T } _ { 3 } ] \in \mathbb { R } ^ { 3 \times C \times D }$ as followings:

$$
\begin{array} { r } { \widehat { T } = T ^ { * } + \alpha \cdot T _ { I } + \beta \cdot T _ { f u s e } . } \end{array}
$$

The gated complementary fusion mechanism dynamically adjusts the fusion weights between domain perception and generalization information, enabling the complementary integration of the text semantics. This mechanism effectively enriches text cross-domain representations, providing a robust basis for enhancing the semantic density of visual features.

# 3.3 Reverse Chain Text-Visual Fusion

To fully integrate multi-level complementary-perceptive text embedding semantics into the visual modality and achieve cross-modal semantic compensation, we propose a Reverse Chain Text-Visual Fusion (RCTVF) module. As shown in Figure 2 (Upper), RCTVF receives $\widehat { T }$ generated by the CPTG module and the multi-scale features $[ F _ { 1 } , \bar { F } _ { 2 } , F _ { 3 } , \bar { F } _ { 4 } ]$ generated by the FPN [20]. The resolution of the multi-scale features is $[ \textstyle { \frac { 1 } { 4 } } \times , \textstyle { \frac { 1 } { 8 } } \times , \textstyle { \frac { 1 } { 1 6 } } \times , \textstyle { \frac { 1 } { 3 2 } } \times ]$ of $( H , W )$ , respectively. RCTVF consists of Unified Attention and Reverse Decoding Chain components.

Unified Attention. The Unified Attention integrates multi-scale deformable attention [21] and crossmodal attention, allowing the model to concentrate on key areas at various scales while maintaining text semantic guidance. Then, we fuse the channel information through a feedforward network (FFN) to enhance the semantic density of visual features.

Specifically, we input one of the scales of $F _ { i } ( i \in \{ 1 , 2 , 3 , 4 \} )$ into the Unified Attention module at a time, initially capturing both detail and global information via the multi-scale deformable attention. Next, we interact the output visual information with the corresponding $\widehat { T } _ { i - 1 }$ using the cross-modal attention, and then further integrate the cross-modal semantics through the FFN. We also map $F _ { i }$ and $\widehat { T } _ { i - 1 }$ to a dimension $D _ { d }$ to create $Q _ { F _ { i } }$ , $K _ { \widehat { T } _ { i - 1 } }$ , and $V _ { \widehat { T } _ { i - 1 } }$ . The specific calculations are as follows:

$$
Q _ { i } ^ { * } = \mathrm { F F N } ( \mathrm { C r o s s \mathrm { A t t n } ( D e f o r m \mathrm { - } A t t n } ( Q _ { F _ { i } } ) , K _ { \widehat { T } _ { i - 1 } } , V _ { \widehat { T } _ { i - 1 } } ) ) , i = 4 , 3 , 2 .
$$

Among them, the semantic compensated visual features $[ Q _ { 2 } ^ { * } , Q _ { 3 } ^ { * } , Q _ { 4 } ^ { * } ]$ of each scale can be generated using Equation (5). Due to $Q _ { F _ { 1 } }$ having the largest resolution, we control the computational complexity by processing $Q _ { F _ { 1 } }$ with $1 \times 1$ convolution to obtain $Q _ { 1 } ^ { * }$ .

Reverse Decoding Chain. To maximize semantic compensation, we propose the Reverse Decoding Chain. It utilizes a reverse chain from deep to shallow layers for decoding compensation, addressing semantic isolation among the current $Q _ { i } ^ { * }$ . Specifically, $F _ { 4 }$ has the densest semantic information in

$[ F _ { 1 } , F _ { 2 } , F _ { 3 } , F _ { 4 } ]$ , while in the multi-level text embedding $[ \widehat { T } _ { 1 } , \widehat { T } _ { 2 } , \widehat { T } _ { 3 } ]$ , the image region perceived by $\widehat { T } _ { 3 }$ is more global. Therefore, we first calculate the Unified Attention of $F _ { 4 }$ and $\hat { T } _ { 3 }$ (not parallel processing $[ F _ { 1 } , F _ { 2 } , F _ { 3 } , F _ { 4 } ] )$ , and pass it through the following formula:

$$
Q _ { F _ { i - 1 } }  Q _ { F _ { i - 1 } } + \mathrm { U p } ( Q _ { i } ^ { * } , Q _ { F _ { i } } ) , i = 4 , 3 , 2 ,
$$

where $\operatorname { U P } ( x , y )$ aims to upsample $x$ to the same scale of $y$ .

After utilizing semantic compensation through the RCTVF module, we generate multi-scale semantic compensated visual features $Q ^ { * } = [ Q _ { 1 } ^ { * } , Q _ { 2 } ^ { * } , Q _ { 3 } ^ { * } , Q _ { 4 } ^ { * } ]$ . Finally, $Q ^ { * }$ is fed into the segmentation head [22] to produce predictions $p \in \mathbb { R } ^ { C \times H \times W }$ , which are compared with the labels or pseudo-labels to calculate the cross-entropy segmentation loss $L _ { c e }$ . The overall loss function for the training phase is expressed as follows, where $\lambda$ represents the training weight.

$$
{ \cal L } = { \cal L } _ { o r t h } + { \cal L } _ { a l i g n } + \lambda { \cal L } _ { c e } .
$$

Further details about our method and algorithm can be found in Appendix A.2.

# 4.2 Comparison with State-of-the-art Methods

Table 1 presents a comprehensive performance comparison between our CroPe and existing methods on seven datasets across ten challenging scenarios.

Cityscapes to Foggy Scenes: As shown in Table 1, we compare three foggy scenes, ACDC-Fog, FZ, and FD. Among them, we use CS as the source domain, ACDC-All or FZ as the target domain for training, and FD uses the model trained on FZ for direct generalization testing. CroPe achieves the SOTA performance on all three scenes. On the FD dataset, CroPe improves by 6.2 mIoU over DAEN and 4.2 mIoU over SAM-EDA. These improvements are probably attributed to CroPe’s cross-modal semantic compensation strategy, which enhances the semantic density of visual features, enabling it to address the challenging conditions such as dense and light fog. It is worth noting that on the ACDC-Fog dataset, CroPe outperforms DAFormer by 10.7 mIoU and DAEN by 5.0 mIoU. These demonstrate that CroPe’s cross-modal semantic compensation has effective adaptation and scalability abilities to this foggy scene.

Cityscapes to Night Scenes: The nighttime scenes pose the greatest low-visibility challenges. Our CroPe still outperforms nighttime-specific and scene-agnostic models on four nighttime scenes, as shown in Table 1. Specifically, CroPe achieves 62.3 mIoU on the $\mathrm { C S } \to \mathrm { D Z }$ , improving by 19.8 mIoU compared with MCGDA. In addition, the model trained on DZ shows excellent generalization ability when tested on the ND and BD datasets, improving by 4.6 mIoU and 4.5 mIoU over PASS, respectively. On ACDC-Night, CroPe also achieves the best performance, with 66.8 mIoU when trained on the $\mathrm { C S }  \mathrm { A C D C } .$ -All dataset and tested on ACDC-Night. These results indicate that CroPe is better at overcoming the ambiguity of category boundaries in night scenes.

Table 1: Comparison of mIoU $( \% )$ across four adverse scenarios: Foggy, Night, Rainy, and Snowy. The best accuracy in each column is marked in bold, and the second highest is marked in underlined. ‘–’ indicates experiments that cannot be implemented using a scene-specific models, or the results were not clear for the scene-agnostic models.   
Figure 3: Visualization results comparison with SOTA methods across four adverse scenarios, white dashed boxes and zoomed-in boxes highlighting the different regions.

Comparison on Rainy, Snowy, and All Scenes: As shown in Table 1, our CroPe trained on ACDCAll outperforms other methods in rainy, snowy, and all scenarios. On the ACDC-Rain dataset, CroPe achieved $7 4 . 4 ~ \mathrm { m I o U }$ , which is comparable to PASS. On the ACDC-Snow dataset, the CroPe even surpasses PASS by $1 . 4 ~ \mathrm { m I o U }$ , setting a new best benchmark. This performance showcases CroPe’s ability to handle challenges such as blurry visual features and occlusions in rainy and snowy scenes while maintaining accurate modeling of both global semantics and small targets. On the ACDC-All dataset, CroPe achieved $7 2 . 0 \mathrm { m I o U }$ , leading the SOTA method PASS by $1 . 2 \mathrm { m I o U }$ . Finally, when the performance of ten datasets is averaged, CroPe surpasses PASS by 2.1 mIoU. The above results demonstrate the stable and comprehensive adaptability of CroPe.

Visualization Results: To clearly demonstrate the effectiveness of our method, we provide a visualization comparison with different methods across night, rain, snow, and fog scenes in Figure 3. As illustrated, the existing methods often produce hallucinations in adverse scenes, such as misclassifying the sky as trees or blurring sidewalk boundaries, as emphasized by the rectangular box. In contrast, our CroPe generates more consistent representations by leveraging abstract semantic information from the text modality. Additional visualization results are in Appendices A.7 and A.8.

Table 2: Ablation studies of proposed key components on $\mathrm { C S } {  } \mathrm { D Z }$ .   
Figure 4: Convergence curve comparison.

Table 3: Internal ablation study of the CPTG module on the ACDC-All validation set.   
Table 4: The ablation study of the Reverse Decoding Chain in RCTVF. The "Mean" column represents the average mIoU on the ACDC-All and DZ validation sets.   
# 4.3 Ablation Studies

Effectiveness of Individual Module. Table 2 shows the ablation study of the key components of CroPe. The column “RCTVF” uses the RCTVF module and takes “a typical driving scenario with a [class]" fixed prompt and image as input, which improves 1.1 mIoU compared to pure vision methods. The column “Prompt” substitutes the invariant prompt with a learnable prompt, leading to an increase of 1.5 mIoU. The column “CPTG” leverages both the complementarity of invariance and domain awareness, achieving $6 2 . 3 \mathrm { \ m I o U }$ . These results suggest that the proposed modules can produce synergistic effects, and additional ablation studies are detailed in the Appendix A.4.

Furthermore, Figure 4 illustrates the comparison of the convergence curve between Crope and the existing methods. Crope exhibits faster convergence speed, better stability, and higher accuracy.

Component Analysis of the CPTG Module. This section presents an ablation study of the CPTG module to assess the impact of each prompt, with results detailed in Table 3. The first row illustrates the performance of directly inputting $T$ into the RCTVF module. The column “Inva” applies Domain-Invariant Regularization to $T$ , resulting in a decrease of $0 . 3 \mathrm { \ m I o U }$ . This reduction occurs because it overlooks the coupling between the domaininvariant and domain-specific semantic structures in $T$ , leading to blind constraints. The column “Spec” employs Domain-Specific Perception on $T$ , effectively aligning the modalities and enabling $T$ to learn domain perception, which improves performance by $0 . 5 ~ \mathrm { m I o U }$ . The column “Comp” introduces a decoupling strategy to address the blind constraint issue. Implementing Gated Complementary Fusion after decoupling enhances text embedding more effectively. Other ablation experiments of CPTG can be found in Appendix A.5.

Figure 5: Visualization comparison of $F _ { 1 }$ and $Q _ { 1 } ^ { * }$ in the ACDC validation set.

Component Analysis of the RCTVF Module. This section presents a qualitative and quantitative analysis of the correctness and effectiveness of RCTVF. First, to confirm that multi-scale visual features can aggregate the semantics of $\widehat { T }$ , we visualize the features $F _ { 1 }$ and $Q _ { 1 } ^ { * }$ in the first stage of the reverse chain text-visual fusion, as shown in Figure 5. Prior to RCTVF processing, the features of $F _ { 1 }$ exhibited significant sparsity and window tracking issues. However, after fusing multi-level complementary-perceptive text embeddings and performing reverse decoding chain, the visual semantic information is effectively compensated and propagated (as shown in the second row of the figure). This proves that RCTVF achieves cross-modal semantic compensation as described in the method.

Table 5: Ablation results of $L _ { o r t h }$ and $L _ { a l i g n }$   
Table 6: Ablation results of CroPe on normal scene understanding tasks. For the training resolution, LR represents $5 1 2 \times 5 1 2$ , while HR represents $1 0 2 4 \times 1 0 2 4$ .   
Secondly, the ablation experiment of the reverse decoding chain for transferring deep dense semantics is presented in Table 4. "No-Chain" indicates that only the Unified Attention of each layer is computed for semantic compensation, with no transmission between different scales. "Forward-Chain" refers to the transmission of semantics from the shallowest to the deepest layer. The performance of Forward-Chain is worse than No-Chain, with an average decrease of $0 . 6 \mathrm { m I o U }$ . This is because the semantic information in the shallow layers lacks the quality and density necessary to enhance the expression of deeper features effectively. Additionally, when using the segmentation head to process visual features across multiple scales, shallow semantic information may fail to integrate effectively with deep features. In contrast, Reverse-Chain prioritizes the utilization of high-level features that carry rich semantic information, enhancing the overall semantic fusion effect. Additional ablation experiments related to RCTVF are detailed in Appendix A.6.

Effectiveness of Loss Functions. In our CroPe, two loss functions: $L _ { o r t h }$ and $L _ { a l i g n }$ are proposed. $L _ { o r t h }$ serves as the core of the decoupling strategy, enabling the MLP to effectively decompose the text embedding $T$ into domain-invariant and domain-specific components. Removing this loss may cause the decoupling process to fail. Meanwhile, $L _ { a l i g n }$ improves the generalizability of learnable prompts during training through generalizable hand-crafted templates (e.g., “a photo of a [class]”); removing $L _ { a l i g n }$ would eliminate this crucial supervision signal. To verify the effectiveness of these two losses, we further conducted experiments to confirm the essential roles of $L _ { o r t h }$ and $L _ { a l i g n }$ , as shown in Table 5. The results demonstrate that removing $L _ { o r t h }$ leads to a 2.8 mIoU drop on the ACDC-All dataset, as MLPs fail to decouple, causing redundant and ineffective parameter learning. Likewise, removing $L _ { a l i g n }$ eliminates the generalization constraint provided by hand-crafted prompts (e.g., “a photo of a [class]"), resulting in a 1.4 mIoU drop. These findings validate the critical role of our design.

Effectiveness under Normal Scenes. Although CroPe is primarily designed for adverse conditions such as fog or nighttime, it can also be applied to normal scene understanding. To verify this, we conducted experiments on two standard domain adaptation tasks $( \mathrm { G T A } 5  1 $ Cityscapes and SYNTHIA Cityscapes). In these experiments, we adopted a general prompt “a photo of a [class]” instead of “a typical driving scenario with a [class]." As shown in Table 6, the results show that CroPe achieves improvements of 6.4 mIoU and 6.7 mIoU over the baseline (DAFormer), respectively. These findings are particularly encouraging, as they highlight the robust performance of CroPe even in scenarios with smaller domain gaps and less severe visual degradation, where the impact of our modules may be weakened. While CroPe demonstrates strong performance in adverse scenarios, these new experiments further validate the generalization ability and scalability of the proposed prompt-based adaptation framework in normal scenes.

Table 7: Analysis of model complexity, training cost, and inference speed.   
Table 8: Comparison of the parameters in each module of the method.   
Complexity Comparison and Optimization. Although the CroPe shows significant performance advantages, the increase in training parameters caused by its multi-modal design still raises concerns about deployment feasibility. This section quantitatively analyzes the efficiency of the CroPe through systematic experiments and introduces a lightweight adaptation strategy to optimize scalability. Table 7 shows the trainable parameters (Params), training time (Time), GPU memory usage (GPU Usage), inference speed, and mIoU performance comparison on the ACDC dataset. The experiment covers four types of models: 1) traditional SegFormer [34] variants; 2) CroPe variants with frozen backbones; 3) CroPe with full fine-tuning; 4) CroPe with LoRA [35] parameter-efficient fine-tuning.

We conduct all experiments on a single RTX4090. It can be seen that methods based on the SegFormer (lines 1-3) generally occupy nearly 24GB of memory, have an average training time of more than 20h, and an inference speed of less than $2 \ : \mathrm { i m g / s }$ . This is mainly due to its use of large-resolution training and multi-branch forward strategy to ensure performance. All forms of CroPe can better achieve the balance between efficiency and performance. For example, CroPe achieves certain performance with less than $1 0 \mathrm { G B }$ of memory and less than $1 0 \mathrm { h }$ of training time when the backbone network is frozen (lines 4 and 7). The fully fine-tuned CroPe further maximizes the performance (lines 5 and 8) without significantly increasing the training cost. However, the increase in its parameter raises a key question: Is CroPe still competitive under the same parameter adjustment? Therefore, we introduce the LoRA strategy to apply low-rank projections with rank $r = 6 4$ , scaling factor $\alpha = 2 r$ , and dropou $= 0 . 1$ to the $q$ and $v$ branches in ViT (lines 6 and 9), achieving a better performance-efficiency balance under limited limits. The specific parameter analysis of each module within CroPe are shown in Table 8.
