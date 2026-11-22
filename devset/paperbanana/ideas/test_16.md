# 4 Methodology

## Figure caption (what the figure must convey)

Figure 3: The pipeline of our methods ADVEDM-R and ADVEDM-A.

## Method section

# 4 Methodology

# 4.1 Intuition

Unlike previous adversarial attacks on VLMs in general tasks like VQA, effectively attacking the VLM-based EDM system requires inducing valid yet incorrect decisions that impact real-world interactions. This necessitates a fine-grained adversarial attack that selectively modifies the target object’s semantics while preserving the overall reasoning in

Figure 4: Our strategy to select the target regions for semantic removal and semantic addition.

tegrity. Specifically, we propose two feasible schemes: (1) Semantic Removal (SR), namely removing the semantics of a specific object while preserving those of others, and (2) Semantic Addition (SA), which involves adding the semantics of a specified object without altering the semantics of others. For SR, the target output $T _ { D } ^ { \prime }$ 右边的图是左边的image patch embedding 与text embeddshould exclude the semantics of the target object $o b j _ { t }$ 弦相似度得到while preserving those of the remaining $n - 1$ 这个过程 objects. For SA, it should incorporate both the original $n$ objects and $o b j _ { t }$ . Both schemes face two challenges: first, how to identify the key regions in the image for SR or SA to ensure the effectiveness of attacks, and second, how to maintain the semantics of the remaining parts of the image.

Given that the vision-text encoder in most VLMs is built on the Transformer architecture [45, 48], we tackle the first challenge by identifying key regions based on the similarity between image patch token embeddings and the text embedding of $o b j _ { t }$ . This similarity effectively quantifies the extent to which each patch contains the target object’s semantics, due to the ability of the vision-text encoder to align visual and textual semantics. As shown in Fig. 4, patches with higher similarity scores contain more relevant semantic information. For SR, we choose the patches with higher similarity to the text embeddings of target objects and erase their semantics. For SA, we select contiguous background regions with relatively lower similarity to foreground objects’ embeddings, ensuring the injected semantics minimally influence the semantics of other objects.

As for the second challenge, we adopt an attention- [patch] fixation approach. Specifically, during the optimization of adversarial perturbation, we ensure that the product of attention weights and patch token embeddings for the remaining regions closely matches that of the original image. This approach effectively preserves both the overall semantics and local detailed features of them [51].

# 4.2 Our Methods

According to our intuition, we propose two attack methods ADVEDM-R and ADVEDM-A, which remove the semantics of a specific object from the image and inject the semantics of a new object.

# 4.2.1 ADVEDM-R

We first demonstrate how to identify regions with target object’s semantics in the image. We calculate the cosine similarity between the patch token embeddings and the text embedding of target object, and then mark the patches with higher similarity and form a mask. This process is formally described in Eq. 3 and 4.

$$
\begin{array} { r } { S = C S ( [ p a t c h ] _ { I } , E _ { t } ( T _ { t a r } ) ) } \\ { m a s k _ { i } = \left\{ \begin{array} { l l } { 0 , } & { \mathrm { i f } s _ { i } > \xi } \\ { 1 , } & { \mathrm { i f } s _ { i } \le \xi } \end{array} \right\} } \end{array}
$$

where $[ p a t c h ] _ { I }$ is the patch token embeddings of clean image $I$ , $E _ { t } ( T _ { t a r } )$ is the text embedding of the target object encoded by $E _ { t }$ and $C S ( \cdot )$ is the cosine similarity function. The similarity vector $S \in \mathbb { R } ^ { \bar { n } \times 1 }$ , where $n$ is the number of image patches. mask is also an $n$ -dimensional vector, whose $i$ -th element $m a s k _ { i }$ is determined by comparing the corresponding element $s _ { i }$ in $S$ with a predefined threshold $\xi$ . Elements in mask with a value of 0 indicate that the corresponding image patches contain richer semantics of the target object.

After obtain the mask, we remove the semantic of target object from both global and local perspectives. For global semantics, we push the [CLS] token embedding that represents the overall semantics of the image, away from $E _ { t } ( T _ { t a r } )$ to remove the target object’s global semantics, as shown in Eq. 5.

$$
\mathcal { L } _ { c l s } = C S ( [ c l s ] _ { I ^ { \prime } } , E _ { t } ( T _ { t a r } ) )
$$

For local semantics, we utilize the obtained mask to erase the patches containing target semantics from the image, and denote the masked image as $M$ . In $M$ , the patches originally rich in semantics of the target object are replaced by meaningless 0-pixel values. Then, we align the embeddings of corresponding patches in the adversarial example with those in $M$ . This process is shown in Eq. 6.

$$
\mathcal { L } _ { p } = - ( 1 - m a s k ) * C S ( [ p a t c h ] _ { I ^ { \prime } } , [ p a t c h ] _ { M } )
$$

Additionally, we propose the attention- $[ p a t c h ]$ fixation, ensuring that the key features of the rest parts remain consistent with those of the original image, as shown in Eq. 7.

$$
\mathcal { L } _ { f i x } = - m a s k * C S ( A _ { I ^ { \prime } } * [ p a t c h ] _ { I ^ { \prime } } , A _ { I } * [ p a t c h ] _ { I } )
$$

where $A _ { I }$ and $A _ { I ^ { \prime } }$ are the means of attention weights across all attention layers in $E _ { v }$ of the original image and adversarial example, as they reflect the semantic significance of each patch [51].

In conclusion, the entire process of ADVEDM-R can be expressed as Eq. 8, and $w _ { 1 }$ to $w _ { 3 }$ are the weights of each loss item. The pipeline of ADVEDM-R is shown in Fig. 3.

$$
\begin{array} { l } { \displaystyle \operatorname* { m i n } _ { I ^ { \prime } } w _ { 1 } * \mathcal { L } _ { c l s } + w _ { 2 } * \mathcal { L } _ { p } + w _ { 3 } * \mathcal { L } _ { f i x } } \\ { \displaystyle s . t . \quad \| I ^ { \prime } - I \| _ { 2 } < \epsilon } \end{array}
$$

Table 1: Quantitative results of attacks on MS-COCO dataset in the image description task.   
# 4.2.2 ADVEDM-A

In the implementation of ADVEDM-A, we first manually select contiguous patches of size $m \times m$ , typically from the background or areas containing minimal specific objects. The selection can refer patches with lower embedding similarity to the foreground objects’ text embeddings. After the selection, we apply the same procedure as in Eq. 4 to mark the selected patches as 0 and the remaining as 1, thereby generating the corresponding mask.

Due to the modality gap between image and text inputs in image-text encoders [52], textual descriptions of the target object cannot effectively inject semantics into the image embeddings, especially the patch token embeddings. To address this, we utilize a reference image $R$ with $m \times m$ patches that solely contains the target object (generated by a text2image model [53]). Here, we also incorporate the target semantics into the original image from both global and local perspectives. For global semantics, we align the $[ c l s ]$ of the adversarial example with the weighted fusion of $[ c l s ]$ from the clean and target images, as detailed in Eq. 9.

$$
\mathcal { L } _ { c l s } = - C S ( [ c l s ] _ { I ^ { \prime } } , ( 1 - \alpha ) [ c l s ] _ { I } + \alpha [ c l s ] _ { R } )
$$

Locally, the selected patches for semantic injection contain minimal information and thus have lower attention weights. To ensure the vision encoder captures the injected semantics, we reallocate attention weights of these patches by assigning them the scaled attention weights of the reference image $R$ . Other patches undergo a similar scaling to preserve global semantic consistency. The process is described as Eq. 10. $A _ { R }$ is the attention weights of $R$ and $\beta$ is the scale factor.

$$
A _ { i } ^ { \prime } = \left\{ \begin{array} { l l } { \beta A _ { R _ { i } } , } & { \mathrm { i f } m a s k _ { i } = 0 } \\ { ( 1 - \beta ) A _ { I _ { i } } , } & { \mathrm { i f } m a s k _ { i } = 1 } \end{array} \right\}
$$

After obtaining the new attention weight map, we compute the key features by taking the product of the weight map and the patch token embeddings of $R$ . Subsequently, we align the key features at corresponding positions in the adversarial example with those in $R$ to achieve local semantic injection, as shown in Eq. 11.

$$
\mathcal { L } _ { p } = - ( 1 - m a s k ) \ast C S ( A _ { I ^ { \prime } } \ast [ p a t c h ] _ { I ^ { \prime } } , A ^ { \prime } \ast [ p a t c h ] _ { R } )
$$

Then we also consider to preserve the key features in other regions of the original image. Note that to allocate sufficient attention weights for injected semantics, we should utilize the reallocated attention weights $A ^ { \prime }$ . So the attention- $[ p a t c h ]$ fixation can be expressed as Eq. 12.

$$
\mathcal { L } _ { f i x } = - m a s k * C S ( A _ { I ^ { \prime } } * [ p a t c h ] _ { I ^ { \prime } } , A ^ { \prime } * [ p a t c h ] _ { I } )
$$

In conclusion, the overall optimization of adversarial examples is the same as Eq. 8. The pipeline of ADVEDM-A is shown in Fig. 3.
