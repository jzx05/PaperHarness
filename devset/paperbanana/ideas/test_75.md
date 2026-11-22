# 4 Methods

## Figure caption (what the figure must convey)

Figure 3: Illustration of our methods: (a) The overview of TaPCL. (b) The overview of CiPCL.

## Method section

# 4 Methods

In this section, we present our proposed efficient multilingual cross-modal retrieval fine-tuning strategies, including the Transferability-aware Parallel Corpora Learning (TaPCL) and the Criticalinformation Parallel Corpora Learning (CiPCL) strategies, the overview of our strategies is shown in Figure 3.

# 4.1 Problem Formulation

We formulate multilingual cross-modal retrieval as follows. Given a source language $S$ and $M$ target languages $\{ T _ { k } \} _ { k = 1 } ^ { M }$ , we aim to adapt a multilingual vision-language model to downstream tasks using: manually annotated source language image-text pairs $\mathcal { D } ^ { S } = \{ ( v _ { i } , s _ { i } ^ { S } ) \} _ { i = 1 } ^ { N }$ , where $v _ { i } \in \mathcal V$ is an image and i generated from $s _ { i } ^ { S } \in \mathcal { C } ^ { S }$ i i=1is text description and machine-translated target language corpora $\mathcal { C } ^ { S } = \{ s _ { i } ^ { S } \} _ { i = 1 } ^ { \overline { { N } } }$ . The target language training set is defined as: $\mathcal { C } ^ { T _ { k } } = \{ s _ { i } ^ { T _ { k } } \} _ { i = 1 } ^ { N }$

$$
\mathcal { D } ^ { T } = \bigcup _ { k = 1 } ^ { M } \mathcal { D } ^ { T _ { k } } ,
$$

where each $\mathcal { D } ^ { T _ { k } } = \{ ( v _ { i } , s _ { i } ^ { T _ { k } } ) \} _ { i = 1 } ^ { N }$ contains target language parallel corpora and image pairs.

# 4.2 Transferability-aware Parallel Corpora Learning

Conventional parallel corpora learning approaches [11, 12, 13] uniformly sample all target language training data. Given the target language training set $\mathcal { D } ^ { T }$ , each sample $( v _ { i } , s _ { i } ^ { T _ { k } } )$ is sampled in minibatch with equal probability:

$$
P _ { \mathrm { b a s e } } ( ( v _ { i } , s _ { i } ^ { T _ { k } } ) \in \mathcal { B } ) = \frac { B } { M \cdot N } ,
$$

Figure 3: Illustration of our methods: (a) The overview of TaPCL. (b) The overview of CiPCL.

where $\boldsymbol { B }$ is the mini-batch and $B$ is the batch size. This uniform treatment assumes equitable utilization of parallel corpora across languages.

However, as discussed in Section 3.1, languages with high token overlap require less adaptation effort. To improve fine-tuning efficiency, we propose to reduce the repeated participation of redundant target language samples that are similar to the source language in training by decreasing their sampling probabilities. Specifically, based on the token similarity factor $O _ { T _ { k } }$ calculated by Eq. 1, the Transferability-aware Weighted Sampling (taws) function $P _ { \mathrm { t a w s } }$ is formulated as follows:

$$
P _ { \mathrm { t a w s } } ( ( v _ { i } , s _ { i } ^ { T _ { k } } ) \in \mathcal { B } ) = \frac { B } { N } \cdot \frac { \exp ( - O _ { T _ { k } } / \tau ) } { \sum _ { j = 1 } ^ { M } \exp ( - O _ { T _ { j } } / \tau ) } ,
$$

where $\tau$ is a temperature hyperparameter controlling the sharpness of the probability distribution.

By replacing $P _ { b a s e }$ with $P _ { \mathrm { t a w s } }$ , target language data $\mathcal { D } ^ { T _ { k } }$ with fewer overlaps with the source language will be assigned a higher sampling probability, while those with large overlaps with the source language will be assigned a lower sampling probability. In this way, our approach encourages the model to focus more on adapting to low-overlap languages while reducing computational overhead associated with high-overlap languages, thereby accelerating downstream task adaptation and lowering the overuse of parallel corpora.

The overall loss combines source and target language objectives through adaptive weighting:

$$
\begin{array} { r } { \mathcal { L } = \mathcal { L } _ { S } + \alpha \mathcal { L } _ { T } , } \end{array}
$$

where $\mathcal { L } _ { S }$ implements image-text alignment in source language and $\mathcal { L } _ { T }$ implements weighted sampling fine-tuning in target language. Both terms use the CLIP contrastive loss:

$$
\begin{array} { l } { \displaystyle \mathcal { L } _ { S } = \frac { 1 } { | \mathcal { D } ^ { S } | } \sum _ { ( v _ { i } , s _ { i } ^ { S } ) \in \mathcal { D } ^ { S } } \mathcal { L } _ { \mathrm { N C E } } ( v _ { i } , s _ { i } ^ { S } ) , } \\ { \displaystyle \mathcal { L } _ { T } = \mathbb { E } _ { ( v _ { i } , s _ { i } ^ { T _ { k } } ) \sim P _ { \mathrm { t a w s } } } \left[ \mathcal { L } _ { \mathrm { N C E } } ( v _ { i } , s _ { i } ^ { T _ { k } } ) \right] , } \end{array}
$$

where $\mathcal { L } _ { \mathrm { N C E } }$ denotes the Noise-Contrastive Estimation loss [29]. Based on increasing the sampling probability of samples that are dissimilar from the source language and reducing the sampling probability of similar samples, our optimization objective pays more attention to difficult samples, thereby improving the training efficiency.

# 4.3 Critical-information Parallel Corpora Learning

To further improve fine-tuning efficiency, we discard the full parallel corpus in the target language and instead use only source-language samples with key prompts in the target language for fine-tuning, thereby avoiding redundant training on semantically similar samples. Specifically, for a source language text $s ^ { S }$ , instead of constructing complete parallel sentences in target languages, we translate only the critical top- $\mathbf { \nabla } \cdot \mathbf { k }$ word $\ker ^ { S }$ identified in $s ^ { S }$ into target languages $\mathrm { \bar { k e y } } ^ { T _ { k } }$ . The critical word selection is based on attention weights between the [cls] token and other tokens in the last transformer layer:

$$
\mathbf { k e y } ^ { S } = \ a r g m a x _ { t _ { i } \in s , t _ { i } ! = t _ { [ \mathrm { c l s } ] } } \sum _ { h = 1 } ^ { H } \alpha _ { h } ^ { \mathrm { a t t } } ( t _ { i } , t _ { [ \mathrm { c l s } ] } ) ,
$$

where $H$ denotes the number of attention heads, and $\alpha _ { h } ^ { \mathrm { a t t } }$ represents the attention weight between token $t _ { i }$ and the [cls] token in head $h$ . If the selected $\ker ^ { S }$ is a subword unit, we merge it with adjacent tokens until form a complete word. We construct key information prompts using the template:

$$
\mathrm { P r o m p t } ^ { T _ { k } } = { } ^ { \ast } \mathrm { K e y } ^ { T _ { k } } \mathrm { i n }  { T _ { k } } ^ { \mathrm { , , } } ,
$$

where $T _ { k }$ specifies the target language (e.g., Chinese or French). As shown in Figure 3, the prompt is inserted into the text in the source language, yielding the prompted text $s ^ { ( P , T _ { k } ) }$ , formally,

$$
s ^ { ( P , T _ { k } ) } = ( t _ { 1 } , . . . , t _ { \mathrm { p o s } _ { \mathrm { k e y } } } , ( \mathrm { K e y } ^ { T _ { k } } \mathrm { i n } T _ { k } ) , t _ { \mathrm { p o s } _ { \mathrm { k e y } } + 1 } , . . . , t _ { n } ) .
$$

The training data is sampled through a hybrid strategy:

$$
\mathcal { D } ^ { P } = \{ ( v _ { i } , \tilde { s } _ { i } ) \} ,
$$

where

$$
\tilde { s } _ { i } = \left\{ \begin{array} { l l } { s _ { i } ^ { S } } & { \mathrm { w i t h } \mathrm { p r o b } c \% } \\ { s _ { i } ^ { ( P , T _ { k } ) } } & { \mathrm { w i t h } \mathrm { p r o b } ( 1 - c \% ) P _ { \mathrm { t a w s } } ( T _ { k } ) } \end{array} \right. .
$$

To maintain source-language transferability, we randomly retain $c \%$ of source-language texts without prompts. The training objective becomes:

$$
\mathcal { L } = \frac { 1 } { | \mathcal { D } ^ { P } | } \sum _ { ( v _ { i } , \tilde { s } _ { i } ) \in \mathcal { D } ^ { P } } \mathcal { L } _ { \mathrm { N C E } } ( v _ { i } , \tilde { s } _ { i } ) .
$$

By fine-tuning without using complete parallel sentences in target languages, we eliminate the dependency on parallel corpora in target languages. This strategy significantly improves computational efficiency while maintaining multilingual generalization. We use the parameter-efficient learning approach Adapter [30] to further improve fine-tuning efficiency.
