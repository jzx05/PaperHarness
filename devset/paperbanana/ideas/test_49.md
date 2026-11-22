# 3 Proposed DSRF

## Figure caption (what the figure must convey)

Figure 2: Overview of proposed DSRF-Small. Visual features are mapped into multiple views, and a DDCP block highlights the domain differences and dynamically encapsulates the underlying rules through GARBs in each view. The MRM explores rule combinations across different levels of granularity. All the views are fused and passed to the next pyramid level, progressively refining rules.

## Method section

# 3 Proposed DSRF

# 3.1 Overview of Proposed DSRF

Formally, the RPM problem is defined as $\langle Q ; A \rangle$ , where $Q$ is the question matrix, typically consisting of $3 \times 3$ or $2 \times 3$ images of size $H \times W$ excluding the last slot, and $\pmb { A }$ is the set of candidate answers. We take the most popular AVR task, the RAVEN problem [6] of $3 \times 3$ images as an example, where ${ \cal Q } = \{ Q _ { 1 } , Q _ { 2 } , \dots , Q _ { 8 } \}$ and $A = \left\{ A _ { 1 } , A _ { 2 } , . . . , A _ { 8 } \right\}$ . The target is to select one image from $\pmb { A }$ to fill in the missing slot of the question panel, $\hat { \pmb { y } } = \mathcal { R } _ { \Theta _ { r } } ( \mathcal { P } _ { \Theta _ { p } } ( \langle \pmb { Q } ; \pmb { A } \rangle ; \Theta _ { p } ) ; \Theta _ { r } )$ , where $\hat { y }$ is the predicted answer, $\mathcal { R } _ { \Theta _ { r } } ( \cdot )$ and $\mathcal { P } _ { \Theta _ { p } } ( \cdot )$ are the reasoning module and perception module, respectively.

The overview of DSRF is shown in Fig. 2. We utilize four ResNet blocks [15] as the perception module. Other backbones can also be applied as shown in Sec. 4.3. For scalable reasoning, the proposed MVRP incorporates a layered pyramid to encapsulate the composition structure of complex rules, and a multi-view mapping to provide a convenient mechanism to map features into different views, easily widening the network to cover tremendous complex rules. To handle the domain drift between context and target images, a DDCP block is designed in each view, where a GARB encapsulates the abstract rules under the “predict-and-verify” paradigm [18], and highlight the domain difference through dynamic gating and dynamic domain contrast. Additionally, a convolution gate [28] is designed to dynamically highlight the most relevant rules in a view. To better comprehend complex rules, a multi-granularity rule mixer (MRM) is designed to explore rule combinations through channel-wise, token-wise, sample-wise and row-wise feature mixing.

Figure 2: Overview of proposed DSRF-Small. Visual features are mapped into multiple views, and a DDCP block highlights the domain differences and dynamically encapsulates the underlying rules through GARBs in each view. The MRM explores rule combinations across different levels of granularity. All the views are fused and passed to the next pyramid level, progressively refining rules.

# 3.2 Multi-View Reasoning Pyramid

Multi-View Mapping: The MVRP is structured as a layered reasoning pyramid, where each layer employs a multi-head mechanism to map the features into different views, each representing a different group of attributes. As a result, different views focus on distinct combinations of attributes, and complex rules can be constructed layer-by-layer through the reasoning pyramid. More importantly, by mapping into more views, the proposed method can easily enlarge the network to capture rich rules. Specifically, consider layer $l$ in the pyramid with $H$ views, the mapping $\mathcal { M }$ is defined as,

$$
\{ V _ { 1 } ^ { l } , V _ { 2 } ^ { l } , . . V _ { H } ^ { l } \} = \mathcal { M } ( X ^ { l } ) , { X } ^ { l } \in \mathbb { R } ^ { T \times C ^ { l } } , V _ { h } ^ { l } \in \mathbb { R } ^ { T \times C ^ { h } } ,
$$

where $X ^ { l }$ represents the input features of layer $l$ and $V _ { h } ^ { l }$ represents the $h$ -th view of layer $l$ , $T$ is the token size, $C ^ { l }$ and $C ^ { h }$ denote the number of channels at layer $l$ and the $h$ -th view, respectively.

Reasoning Pyramid: The layered pyramid built from multi-view features aims to encapsulate the complex reasoning rules. Formally, denote $\mathcal { F } _ { \mathrm { D D C P } } ^ { l , h } ( \cdot )$ as the function of DDCP for the $h$ -th view at layer $l$ , which dynamically analyzes the domain difference between context and target features in each view. Denote $\mathcal { F } _ { \mathrm { { M R M } } } ^ { l , h } ( \cdot )$ as the function of MRM, which investigates rule combinations via multi-granular feature mixing. The output features for the $h$ -th view at the $l$ -th layer are obtained as,

$$
\hat { V } _ { h } ^ { l } = \mathcal { F } _ { \mathrm { M R M } } ^ { l , h } ( \mathcal { F } _ { \mathrm { D D C P } } ^ { l , h } ( V _ { h } ^ { l } ) ) .
$$

We aggregate the featweight matrix for the es from all view-th view at layer for layer . By agg $l$ as ga $\begin{array} { r } { { \cal P } ^ { l } = \sum _ { h = 1 } ^ { H } W _ { h } ^ { l } \hat { V } _ { h } ^ { l } } \end{array}$ , where atures, $\boldsymbol { W } _ { h } ^ { l }$ represents themodel captures $h$ $l$   
a rich set of rule combinations from different views. Then, as the features pass through consecutive   
layers, the model gradually improves its understanding of complex rules.

Figure 3: Block diagram of GARB. Techniques including Gram matrix for modeling feature distribution, learnable weights, gating mechanism and attention mechanism enhance dynamic reasoning.

Discussion of Scalability: Deep networks, while powerful, are prone to overfitting [29, 30]. Typically as abstract rules are concise and intuitively defined for reasoning tasks, deep reasoning networks may easily overfit [15, 19]. Instead of common practice of deepening the network in visual recognition, the MVRP expands the network by scaling up the number of views to encompass a broad set of attribute combinations. As shown later in the experiments, the model generalizes better on Out-Of-Distribution (OOD) settings and reasons better over the complex rules in many datasets.

Specifically, we design three pyramids with small, medium and large configurations, with a pyramid structure of $" 2 \ – 1 "$ , “4-2-1", and “8-4-1", where each number represents the number of views in each layer. This progressive increase of views enables scalability by covering more combinations of attributes. As shown in experiments, all three models, DSRF-S, DSRF-M, and DSRF-L, achieve excellent reasoning accuracy across various settings on different datasets. The large model DSRF-L performs best without overfitting, but at a higher computational cost.

# 3.3 Dynamic Domain-Contrast Prediction Block

The proposed DDCP block is built on the “predict-and-verify” paradigm [18]. Given features $\{ F _ { i } \in$ $\mathbb { R } ^ { T \times C ^ { h } } \} _ { i = 1 } ^ { 3 }$ for the three images, we treat the first two $F _ { 1 } , F _ { 2 }$ as the context and ${ \pmb F } _ { 3 }$ as the target, the goal is to derive a prediction function $\mathcal { R }$ that minimizes the prediction error, $F _ { 3 } ^ { E } = F _ { 3 } - \mathcal { R } ( F _ { 1 } , F _ { 2 } )$

$$
\underset { \mathcal { R } } { \arg \operatorname* { m i n } } \ : | | F _ { 3 } - \mathcal { R } ( F _ { 1 } , F _ { 2 } ) | | ^ { 2 } .
$$

By doing so, $\mathcal { R }$ could progressively capture the underlying rules. Fig. 2 shows that Gated Attention Reasoning Block (GARB) serves as the core reasoning module, which leverages self-correlation to model the distributions of context and target features for dynamic reasoning. Note that for RAVEN problems [6], the same reasoning network $\mathcal { R } ( \cdot )$ is applied across three rows to ensure the rule consistency. Inspired by [28], to further highlight the critical rule information, we employ a convolutional gate as shown in Fig. 2 to selectively emphasize relevant features while suppressing noisy or irrelevant rules. As a result, DDCP enhances the model’s adaptability and generalization by allowing dynamic rule hypothesis and validation, effectively handling complex and diverse rule sets.

# 3.4 Gated Attention Reasoning Block

The proposed GARB is the core reasoning module to dynamically reason over a large number of rules. As shown in Fig. 3, we resort to the attention mechanism [31–33] and gate mechanism [31, 28] to enhance the dynamic nature of the reasoning module. For illustration, we use the first row as an example. We first linearly project the target features and context features as in [28],

$$
\begin{array} { r } { \pmb { F } ^ { q } = \mathcal { F } _ { l } ^ { q } ( \pmb { F } _ { 3 } ) , \quad \pmb { F } ^ { d } = \mathcal { F } _ { \mathrm { D S } } ( \{ \pmb { F } _ { 1 } , \pmb { F } _ { 2 } \} ) , \quad \pmb { F } ^ { k } = \mathcal { F } _ { l } ^ { k } ( \pmb { F } ^ { d } ) , \quad \pmb { F } ^ { v } = \mathcal { F } _ { l } ^ { v } ( \pmb { F } ^ { d } ) , } \end{array}
$$

where $F ^ { q } , F ^ { k }$ , and $\pmb { F } ^ { v }$ are query, key, and value matrices, respectively, $\mathcal { F } _ { l } ^ { q } , \mathcal { F } _ { l } ^ { k }$ and $\mathcal { F } _ { l } ^ { v }$ are three corresponding linear projections, and $\mathcal { F } _ { \mathrm { D S } }$ is a Down-Sample function.

Following [34], we utilize the Gram matrix derived from the self-correlation to model the distribution of context features and target features, and derive the domain-difference features $A ^ { d } \in \mathbb { R } ^ { T \times T }$ as,

$$
\boldsymbol { A } ^ { d } = \frac { 1 } { \sqrt { C ^ { h } } } \left( \sigma ( \boldsymbol { W } ^ { q } ) \odot ( \boldsymbol { F } ^ { q } \boldsymbol { F } ^ { q T } ) - \sigma ( \boldsymbol { W } ^ { k } ) \odot ( \boldsymbol { F } ^ { k } \boldsymbol { F } ^ { k ^ { T } } ) \right) ,
$$

where $\odot$ denotes Hadamard product, $W ^ { q }$ and $\pmb { W } ^ { k }$ denote learnable weights, $\sigma ( \cdot )$ denotes a sigmoid function to scale the learnable weights into $[ 0 , 1 ]$ for learning stability. We use two Gram matrices $F ^ { q } F ^ { q } { } ^ { T }$ and $F ^ { k } F ^ { k ^ { T } }$ derived from the self-correlation for modeling the feature domain [35], and hence effectively capture the context and target feature distributions. Moreover, we introduce learnable parameters $W ^ { q }$ and $\pmb { W } ^ { k }$ to be applied on the Gram matrices to dynamically highlight the most relevant context and target features, improving efficiency and avoiding overfitting as illustrated in [29]. The domain difference $A ^ { d }$ captures the distinctions between context features and target features, which is applied on $\pmb { F } ^ { v }$ at a later stage to highlight variations that are essential for distinguishing contextual dependencies from target-specific characteristics. To further capture finer-grained domain differences between context and target features, we introduce two auxiliary branches $A ^ { t d }$ and $A ^ { c d }$ ,

$$
A ^ { t d } = A ^ { d } \odot \sigma ( F ^ { q } M ^ { t } ) ; A ^ { c d } = A ^ { d } \odot \sigma ( F ^ { k } M ^ { c } ) ,
$$

where $M ^ { t } \in \mathbb { R } ^ { C ^ { h } \times T }$ and $M ^ { c } \in \mathbb { R } ^ { C ^ { h } \times T }$ are learnable matrices, which helps highlight the important domain-difference features relating to ${ \pmb F } ^ { q }$ and $\pmb { F } ^ { k }$ , respectively. $\sigma ( { \cal F } ^ { q } M ^ { t } )$ and $\partial \mathbf { \bar { ( } } F ^ { k } M ^ { c } )$ can be treated as gating matrices. As they depend on the input features, their dynamic nature helps the model to modulate its focus effectively to capture subtle relational patterns specific to each input which would be missed otherwise, as pointed out in [31]. Finally, the predicted features $\pmb { F } ^ { p }$ are obtained as,

$$
\pmb { F } ^ { p } = \mathcal { F } _ { \mathrm { L i n e a r } } \big ( \big ( \underbrace { \sigma ( \widehat { A } ^ { d } ) } _ { d y n a m i c } + \underbrace { \sigma ( \widehat { A } ^ { t d } ) } _ { d y n a m i c } + \underbrace { \sigma ( \widehat { A } ^ { c d } ) } _ { d y n a m i c } \big ) \pmb { F } ^ { v } \big ) .
$$

The three terms are all dynamic and adaptable to the inputs so that the model could flexibly adapt to task-specific reasoning rules, thereby equipping it with enhanced reasoning capabilities compared to merely learning static mapping relationships [18, 19]. However, relying solely on dynamic parameters may lead to training instability, as the parameters continuously drift. We hence incorporate static linear and convolutional layers to ensure that the features are mapped into a relatively stable space.

# 3.5 Multi-granularity Rule Mixer

To better establish the reasoning rules, we propose the MRM to explore combinations of rules through multi-granular rule mixing, thereby enhancing the feature interaction. Specifically, denote the features after DDCP in the $h$ -th view of layer $l$ as $F _ { h } ^ { \breve { l } }$ . To mix $F _ { h } ^ { l }$ on multiple levels of granularity, we first adopt a channel-wise mapping $\mathcal { F } _ { c } ^ { l , h }$ and a token-wise mapping $\mathcal { F } _ { t } ^ { l , h }$ in parallel at the fine-grained feature level to capture rule combinations across channels and tokens, respectively,

$$
M _ { h } ^ { l } = \mathcal { F } _ { c } ^ { l , h } ( F _ { h } ^ { l } ) + \mathcal { F } _ { t } ^ { l , h } ( F _ { h } ^ { l } ) .
$$

We then apply a coarser row-wise mapping $\mathcal { F } _ { r } ^ { l , h }$ and a sample-wise mapping $\mathcal { F } _ { s } ^ { l , h }$ to further refine the rules, yielding an integrated feature map $\hat { V } _ { h } ^ { l } = \mathcal { F } _ { \mathrm { C o n v } } ( \mathcal { F } _ { s } ^ { l , h } ( \mathcal { F } _ { r } ^ { l , h } ( M _ { h } ^ { l } ) ) )$ , where the convolution $\mathcal { F } _ { \mathrm { { C o n v } } }$ combines these relationships. By utilizing multi-granularity mapping, the model refines the complex rules from various perspectives and granularity and hence captures more rule combinations.
