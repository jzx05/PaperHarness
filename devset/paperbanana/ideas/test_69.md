# 4 Methodology

## Figure caption (what the figure must convey)

Figure 1: Overview of our proposed DyG-Mamba with four redefined core parameters $\pmb { \Delta }$ , $\pmb { A }$ , $\textbf {  { B } }$ and $C$ . Pseudocodes are in Appendix C.

## Method section

# 4 Methodology

The overview of DyG-Mamba is shown in Figure 1. First, in Section 4.1, we introduce dynamic graph encoding and encoding alignment. Then, in Section 4.2, we introduce two main limitations of current SSMs, and DyG-Mamba can alleviate these issues by redefining four core parameters of SSMs. Finally, in Section 4.3, we apply DyG-Mamba on downstream tasks and show its complexity.

# 4.1 Dynamic Graph Encoding

In Figure 1, we first extract the first-hop interaction sequence $S _ { u } ^ { \tau }$ of node $u$ before timestamp $\tau$ from dynamic graph, where $S _ { u } ^ { \tau } = \{ ( u , k _ { 1 } , t _ { 1 } ) , \ldots , ( u , k _ { | u | } , t _ { | u | } ) \}$ with $| u |$ denoting the sequence length.

Figure 1: Overview of our proposed DyG-Mamba with four redefined core parameters $\pmb { \Delta }$ , $\pmb { A }$ , $\textbf {  { B } }$ and $C$ . Pseudocodes are in Appendix C.

Node and Edge Encoding. We directly adopt the node and edge features provided by datasets as node encoding $X _ { u , V } ^ { \tau } \in \mathbb { R } ^ { | u | \times d _ { N } }$ and edge encoding $X _ { u , E } ^ { \tau } \in \bar { \mathbb { R } } ^ { | u | \times d _ { E } }$ for $S _ { u } ^ { \tau }$ , respectively. If the graph is non-attributed, we simply set the node or edge encoding to zero vectors.

Absolute Temporal Encoding. We encode the absolute timespans between timestamp $t _ { j }$ and the final prediction timestamp $\tau$ by using an encoding function $\cos ( \omega ( \tau - t _ { j } ) )$ to obtain the absolute temporal encoding $X _ { u , T } ^ { \tau } \in \mathbb { R } ^ { | u | \times d _ { T } }$ , where $\omega = \{ \alpha ^ { - ( i - 1 ) / \beta } \} _ { i = 1 } ^ { d _ { T } }$ with $\alpha$ and $\beta$ as trainable parameters. Following [9], we keep $\omega$ constant during training to facilitate easier model optimization.

Co-occurrence Frequency Encoding. Two nodes that frequently interact with the same neighbors tend to have similar embeddings. Thus, we capture this feature by adopting co-occurrence frequency encoding. Formally, let the neighbors of $u$ and $v$ be $S _ { u } = \{ a , b \}$ and $S _ { v } = \{ b , b , c , a \}$ , the cooccurrence features of $u$ could be denoted by $C _ { u } ^ { \tau } = \left[ \left[ 1 , 1 \right] , \left[ 1 , 2 \right] \right]$ , where $[ 1 , 1 ]$ denotes the occurrence frequency of $a$ in $S _ { a }$ and $S _ { b }$ , respectively. Then, we define a function $\mathcal { \bar { f } } ( \cdot ) : \mathbb { R } ^ { 1 }  \mathbb { R } ^ { d _ { C } }$ to encode the co-occurrence features by:

$$
\begin{array} { r } { \pmb { X } _ { u , C } ^ { \tau } = ( f ( \pmb { C } _ { u } ^ { \tau } [ : , 0 ] ) + f ( \pmb { C } _ { u } ^ { \tau } [ : , 1 ] ) ) \pmb { W } _ { C } + \pmb { b } _ { C } , } \end{array}
$$

where $X _ { u , C } ^ { \tau } \in \mathbb { R } ^ { | u | \times d _ { C } }$ with $d _ { C }$ denotes dimensionality, $W _ { C }$ and $b _ { C }$ are trainable parameters. We implement $f ( \cdot ) : \mathbb { R } ^ { 1 }  \mathbb { R } ^ { d _ { C } }$ by two-layer perception with ReLU activation.

Encoding Alignment. We align the above-mentioned encoding to the same dimension $d$ :

$$
Z _ { u , * } ^ { \tau } = { X } _ { u , * } ^ { \tau } W _ { * } + b _ { * } , \mathrm { ~ w h e r e ~ * \in \{ \cal N , E , T , C \} , }
$$

where $W _ { \ast } \in \mathbb { R } ^ { d _ { \ast } \times d }$ and $b _ { * } \in \mathbb { R } ^ { d }$ are trainable parameters. Finally, we concatenate aligned encoding for $S _ { u } ^ { \tau }$ as $\begin{array} { r } { { \pmb { Z } } _ { u } ^ { \tau } = { \pmb { Z } } _ { u , N } ^ { \tau } \Vert { \pmb { Z } } _ { u , E } ^ { \tau } \Vert { \pmb { Z } } _ { u , T } ^ { \tau } \Vert { \pmb { Z } } _ { u , C } ^ { \tau } } \end{array}$ and $\bar { \boldsymbol { Z } } _ { u } ^ { \tau } \in \mathbb { R } ^ { | u | \times 4 d }$ .

# 4.2 DyG-Mamba: Dynamic Graph Mamba

# 4.2.1 Rethinking SSM on Dynamic Graph

To learn node embedding of $u$ , SSM first encodes $\boldsymbol { Z _ { u } ^ { \tau } }$ using a linear layer followed by a 1D convolution layer and SiLU activation function, which could be formulated by

$$
M _ { u } ^ { \tau } = \mathrm { S i L U } \left( \mathrm { C o n v 1 D } \left( \operatorname { L i n e a r } \left( Z _ { u } ^ { \tau } \right) \right) \right) \in \mathbb { R } ^ { \left| u \right| \times 8 d } .
$$

Then, SSM initializes four core trainable parameters: $\pmb { A } \in \mathbb { R } ^ { | u | \times 8 d \times 8 d }$ governs state transition, $B \in \mathbb { R } ^ { | u | \times 8 d }$ and $C \in \mathbb { R } ^ { | u | \times 8 d }$ governs input/output projections, and $\Delta t$ controls system’s update step size [19]. And the $k$ -th output of the SSM is given by:

$$
\begin{array} { c } { { { \pmb { h } } _ { k } = \overline { { { \pmb { A } } } } _ { k } { \pmb { h } } _ { k - 1 } + \overline { { { \pmb { B } } } } _ { k } { \pmb { m } } _ { k } , } } \\ { { \widehat { { \pmb { m } } } _ { k } ^ { \tau } = \overline { { { \pmb { C } } } } _ { k } { \pmb { h } } _ { k } , } } \end{array}
$$

where $\mathbf { \nabla } m _ { k }$ represents the $k$ -th input, $\overline { { \mathbf { A } } } _ { k } = \exp ( \Delta t _ { k } \pmb { A } _ { k } )$ , $\begin{array} { r } { \overline { { \pmb { B } } } _ { k } = ( \Delta t _ { k } \pmb { A } _ { k } ) ^ { - 1 } ( \overline { { \pmb { A } } } _ { k } - \pmb { I } ) ( \Delta t _ { k } \pmb { B } _ { k } ) , } \end{array}$ $\overline { { C } } _ { k } = C _ { k }$ , and $h _ { k }$ denotes node’s $k$ -th hidden state representation.

Finally, SSM adopts skip connection to avoid gradient vanishing and generates the sequential output:

$$
\widehat { Z } _ { u , \mathrm { o u t } } ^ { \tau } = ( \widehat { M } _ { u } ^ { \tau } \odot \mathrm { S i L U } ( \operatorname { L i n e a r } ( Z _ { u } ^ { \tau } ) ) ) W _ { \mathrm { o u t } } + b _ { \mathrm { o u t } } ,
$$

where $\odot$ denotes element-wise product, $W _ { \mathrm { o u t } } \in \mathbb { R } ^ { 8 d \times 4 d }$ and $b _ { \mathrm { o u t } } \in \mathbb { R } ^ { 4 d }$ are trainable parameters.

As shown in Eq.(8,9), SSM contains three core parameters, $\overline { { A } } _ { k }$ , $\overline { { B } } _ { k }$ and $\overline { { C } } _ { k }$ , which determine the effectiveness for long-term sequence modeling. Specifically, (i) $\overline { { A } } _ { k }$ controls the forgetting of historical information, determined by $\Delta t _ { k }$ and $\pmb { A } _ { k }$ . Existing SSMs, such as Hippo [39] and Mamba, typically initialize $\pmb { A } _ { k }$ randomly and either fix the step size $\Delta t$ as a constant or adopt a data-dependent strategy to set $\Delta t = \mathrm { S i L U } ( \operatorname { L i n e a r } ( Z _ { u } ^ { \tau } ) )$ . However, these SSMs do not account for the crucial role of irregular timespans in real-world sequential input, leading to suboptimal performance. Moreover, directly tying the input $\boldsymbol { Z _ { u } ^ { \tau } }$ to $\Delta t$ further weakens SSM’s effectiveness and inductiveness, as it will encounter a large variety of unseen input during testing. (ii) Existing SSMs struggle to effectively filter out noisy historical information. Although Mamba initializes $\textbf {  { B } }$ and $C$ as data-dependent parameters, allowing $\overline { { B } } _ { k }$ and $\overline { { C } } _ { k }$ to selectively copy important past information, input noise can still affect their initialization, thereby weakening their robustness [17]. To address these issues, we propose DyG-Mamba, a timespan-informed continuous SSM designed for dynamic graph modeling.

# 4.2.2 Timespan-Informed Continuous SSM

To better utilize irregular timespans and enhance the effectiveness and inductiveness of SSMs, we first redefine $\Delta t$ and $\pmb { A }$ . Ebbinghaus’s forgetting curve describes how memory retention decreases exponentially over time and can be formulated as $R = \exp ( - t / S )$ [40, 41], where $R$ denotes memory retention, $t$ is the time interval, and $S$ is a decay constant. Inspired by this formulation, we reinterpret $R$ as a timespan-dependent decay coefficient, enabling the model to apply temporal decay to historical states proportionally to the elapsed timespan. Accordingly, we design DyG-Mamba with a similar exponential forgetting mechanism, where the core parameter $\overline { { A } } _ { k }$ , which governs the degree of forgetting, decays exponentially as the $k$ -th timespan $\left( \boldsymbol { t } _ { k + 1 } - \boldsymbol { t } _ { k } \right)$ increases. Since $\overline { { A } } _ { k }$ is jointly determined by both $\Delta t$ and $\pmb { A }$ , this mechanism is realized by redefining these two variables.

Redefining Parameter $\Delta t$ . To establish the forgetting curve relationship between timespans and $\overline { { A } } _ { k }$ , we first define the connection between timespans and the step size $\Delta t$ . Since $\Delta t$ could directly influence $\overline { { A } } _ { k }$ . Specifically, we define a monotonically increasing, learnable timespan function to redefine the step size parameter $\Delta t$ as

$$
\Delta t _ { k } = { \pmb w } _ { 1 } \odot \left( { \bf 1 } - \exp \left( - { \pmb w } _ { 2 } \odot \frac { { t } _ { k + 1 } - { t } _ { k } } { \tau - t _ { 1 } } \right) \right) ,
$$

where $\Delta t _ { k }$ denotes the $k$ -th step size, $\left( \boldsymbol { t } _ { k + 1 } - \boldsymbol { t } _ { k } \right)$ denotes the $k$ -th timespan, ${ \pmb w } _ { 1 } \in \mathbb { R } ^ { 8 d }$ and $\pmb { w } _ { 2 } \in \mathbb { R } ^ { 8 d }$ are trainable vectors designed to capture fine-grained timespan features, with each element constrained to be positive. 1 is an all-ones vector, $\odot$ denotes element-wise multiplication, and $\tau$ and $t _ { 1 }$ are the last and first appearing timestamps, respectively.

This redefinition of $\Delta t$ establishes a direct relationship between timespan length and step size scaling. Its monotonically increasing property ensures that longer timespans induce stronger decay in $\overline { { \mathbf { A } } } _ { k } = \exp ( \Delta t _ { k } \pmb { A } _ { k } )$ . Consequently, careful initialization of $\pmb { A }$ is required to maintain a balance between effective forgetting and numerical stability.

Redefining Parameter $\pmb { A }$ . We consider two factors when redefining the initialization of $\pmb { A }$ . (i) $\pmb { A }$ should maintain the forgetting curve relationship, i.e., $\exp ( { \Delta t _ { k } A _ { k } } )$ should diminish exponentially as $\Delta t _ { k }$ increases. (ii) $\pmb { A }$ determines the stability of recurrent updating in long-term sequence modeling [42], i.e., it should prevent gradient vanishing or explosion over time. To satisfy these two requirements, we initialize $\pmb { A }$ as a diagonal matrix whose eigenvalues all have negative real parts. Theorem 4.1 confirms that this initialization strategy satisfies both conditions.

Theorem 4.1. Let $\pmb { A } _ { k } { = } \mathrm { d i a g } ( \lambda _ { 1 } , \ldots , \lambda _ { n } )$ , where the real parts of the eigenvalues satisfy $\mathrm { R e } ( \lambda _ { i } ) < 0$ . For any timespan $\Delta t _ { k }$ , we have $\overline { { A } } _ { k } = \mathrm { d i a g } ( e ^ { \lambda _ { 1 } \Delta t _ { k , 1 } } , \dots , e ^ { \lambda _ { n } \Delta t _ { k , n } } )$ and $\overline { { B } } _ { k } = \mathrm { d i a g } ( \lambda _ { 1 } ^ { - 1 } ( e ^ { \lambda _ { 1 } \Delta t _ { k , 1 } } -$ $1 ) B _ { k , 1 } , \ldots , \lambda _ { n } ^ { - 1 } ( e ^ { \lambda _ { n } \Delta t _ { k , n } } - 1 ) B _ { k , n } )$ , where $\Delta t _ { k , i }$ and $B _ { k , i }$ are the $i$ -th elements of $\Delta t _ { k }$ and $\scriptstyle B _ { k }$ . The $i$ -th coordinate of $h _ { k }$ is denoted as $h _ { k , i } \mathop { = } e ^ { \lambda _ { i } \Delta t _ { k , i } } h _ { k - 1 , i } + \lambda _ { i } ^ { - 1 } \bigl ( e ^ { \lambda _ { i } \Delta t _ { k , i } } - 1 \bigr ) B _ { k , i } m _ { k , i } .$ .

(i) Theorem 4.1 guarantees the forgetting curve relationship. When $\Delta t _ { k , i }$ is sufficiently small, then $e ^ { \lambda _ { i } \Delta t _ { k , i } } \approx 1$ , i.e., $h _ { k , i } \approx h _ { k - 1 , i }$ . This indicates that for small timespans, the model retains historical states and disregards the current input. On the other hand, as the timespan increases, $e ^ { \lambda _ { i } \Delta t _ { k , i } }$ gradually approaches 0 at a decreasing rate over time, causing the system to forget previous states and place greater emphasis on current input $m _ { k , i }$ . (ii) Since $\mathrm { R e } ( \lambda _ { i } ) < 0$ , the term $\lceil e ^ { \lambda _ { i } \Delta t _ { k , i } } \rceil$ is bounded by 1 and decreases as $\Delta t _ { k , i }$ increases. This prevents the hidden state from diverging over extended sequences and mitigates gradient explosion, ensuring the stability of recurrent updates.

Traditional SSMs struggle to effectively filter out noise from the input sequence. To solve this issue, we redefine $\textbf {  { B } }$ and $C$ as input-dependent parameters and introduce spectral norm constraints to enhance robustness. Specifically, Ebbinghaus’ review cycle indicates that periodic review of previously learned information helps counteract memory decay [20]. Inspired by this, we design DyG-Mamba to continuously review important node while forgetting irrelevant or noisy inputs.

Redefining Parameter $\textbf {  { B } }$ and $C$ . To align the SSM with the review cycle, we first define $\textbf {  { B } }$ and $C$ as input-dependent parameters, e.g., $B = \mathrm { L i n e a r } _ { \mathrm { B } } ( M _ { u } ^ { \tau } )$ . Then we can filter out noise by Theorem 4.2.

Theorem 4.2. Let $\textbf {  { B } }$ and $C$ be input-dependent parameters and $\mathbf { \nabla } m _ { k }$ denote the $k$ -th input in $M _ { u } ^ { \tau }$ Update process for SSMs, as shown in Eq.(8), could be further decomposed as

$$
\begin{array} { l } { { \displaystyle { \widehat { \pmb { m } } } _ { k } ^ { \tau } = { \overline { { \pmb { C } } } } _ { k } \prod _ { i = 0 } ^ { k - 2 } { \overline { { \pmb { A } } } _ { k - i } \overline { { \pmb { B } } } _ { 1 } } _ { 1 } _ { } m _ { 1 } + \cdot \cdot \cdot + { \overline { { \pmb { C } } } } _ { k } \overline { { \pmb { B } } } _ { k } { \pmb { m } } _ { k } } , \ ~ } \\ { { \displaystyle ~ = e ^ { ( \sum _ { i = 0 } ^ { k - 2 } \Delta t _ { k - i } { \pmb { A } } _ { k - i } ) } { \overline { { \pmb { C } } } } _ { k } \overline { { \pmb { B } } } _ { 1 } { \pmb { m } } _ { 1 } + \cdot \cdot \cdot + { \overline { { \pmb { C } } } } _ { k } \overline { { \pmb { B } } } _ { k } { \pmb { m } } _ { k } } . } \end{array}
$$

According to Theorem 4.2, $\overline { { C } } _ { k }$ can be interpreted as the query corresponding to the $k$ -th input, while $\overline { { B } } _ { k }$ and $\mathbf { \nabla } m _ { k }$ serve as the key and value, respectively. Thus, the product $\overrightarrow { C } _ { k } \overrightarrow { B } _ { j }$ represents the importance of the $j$ -th historical input $m _ { j }$ to the $k$ -th input. While Theorem 4.2 enables automatic filtering of irrelevant and noisy historical inputs, the construction of $\textbf {  { B } }$ and $C$ using only linear layers makes them susceptible to input noise. To address this issue, we introduce spectral norm constraints on the initialization of $\textbf {  { B } }$ and $C$ to achieve dual objectives, formulated by

$$
\begin{array} { r l r } & { } & { B = W _ { \mathrm { B } } M _ { u } ^ { \tau } + b _ { \mathrm { B } } , \quad C = W _ { \mathrm { C } } M _ { u } ^ { \tau } + b _ { \mathrm { C } } , } \\ & { } & { s . t . \quad \| W _ { \mathrm { B } } \| _ { 2 } \leq 1 , \quad \| W _ { \mathrm { C } } \| _ { 2 } \leq 1 , \quad } \end{array}
$$

where $W _ { \mathrm { B } }$ and $W _ { \mathrm { C } }$ are weight matrices, and $\| \cdot \| _ { 2 }$ is the spectral norm, i.e., the largest singular value of $W _ { \mathrm { B / C } }$ . The spectral norm constraints guarantee Lipschitz continuity, ensuring that $\textbf {  { B } }$ and $C$ remain stable under input perturbations. Overall, DyG-Mamba is robust to input noise, preventing irrelevant samples from being erroneously reinforced. This robustness is guaranteed by Theorem 4.3.

Theorem 4.3. Given $\| W _ { B } \| _ { 2 } \leq 1 , \| W _ { C } \| _ { 2 } \leq 1 , \gamma = \operatorname* { m a x } _ { i } \operatorname { R e } ( \lambda _ { i } ( A ) ) < 0 ,$ , and $T$ as the total sequence duration, the output perturbation satisfies:

$$
\| \Delta \widehat { \pmb { m } } _ { k } ^ { \tau } \| \leq \frac { 1 } { | \gamma | } \left( 1 - e ^ { \gamma T } \right) \| \Delta \pmb { M } _ { u } ^ { \tau } \| .
$$

# 4.3 DyG-Mamba for Downstream Tasks

For dynamic link prediction, we first process the first-hop interaction sequences of source node $u$ and destination node $v$ through two independent DyG-Mamba models. Based on Eq.(7-10), two models generate sequential output embeddings $\widehat { Z } _ { u , \mathrm { o u t } } ^ { \tau }$ and $\widehat { Z } _ { v , \mathrm { { o u t } } } ^ { \tau }$ , respectively. Then, we adopt readout function, i.e., MEAN pooling, to obtain their node embedding, defined as $\widehat { z } _ { \ast } ^ { \tau } = \mathrm { M E A N } ( \widehat { Z } _ { \ast , \mathrm { o u t } } ^ { \tau } )$ with $\ast \in \{ u , v \}$ . Finally, we concatenate two node embedding and adopt an MLP for link prediction:

$$
\begin{array} { r } { \hat { y } = \mathrm { S i g n o i d } ( \mathrm { L i n e a r } ( \operatorname { R e L U } ( \operatorname { L i n e a r } ( \widetilde { z } _ { u } ^ { \tau } \Vert \widetilde { z } _ { v } ^ { \tau } ) ) ) . } \end{array}
$$

We adopt binary cross-entropy loss for optimization

$$
\mathcal { L } _ { \mathrm { L P } } = - \frac { 1 } { | \mathcal { B } | } \sum _ { i = 1 } ^ { | \mathcal { B } | } \left[ y _ { i } \log \hat { y } _ { i } + ( 1 - y _ { i } ) \log ( 1 - \hat { y } _ { i } ) \right] ,
$$

where $| B |$ denotes the batch size containing both positive and negative samples, and $y _ { i }$ and $\hat { y } _ { i }$ represent the $i$ -th ground-truth and predicted label, respectively.

For dynamic node classification, we use one DyG-Mamba model and discard co-occurrence encoding, while keeping other components identical to the link prediction setup.

Computational Complexity. Given batch size $b$ , feature dimension $d$ , and sequence length $L$ . DyGMamba achieves linear memory and time complexity of $\mathcal { O } ( b d L )$ , while DyGFormer has quadratic complexity of $O ( b d L ^ { 2 } )$ . This highlights the efficiency of DyG-Mamba. Details in Appendix B.

Table 2: Transductive: AP for dynamic link prediction with random $( r n d )$ , historical (hist), and inductive (ind) negative edge sampling. bold and underlined emphasize best and 2nd-best results.   
![](images/8ef313939ea39bd24e59e1a9aab8bb3b20b9f761726e8d0f395bf512606a88cc.jpg)
