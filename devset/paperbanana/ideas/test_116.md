# 3 Methodology

## Figure caption (what the figure must convey)

Figure 1: Visualization of HME framework. It consists of three modules: Pre-Processing Module, Hyper-Modality Representation Generation Module and Multimodal Hyper-Modality Fusion Module.

## Method section

# 3 Methodology

The overall structure of the proposed HME is shown in Figure 1. It consists of three modules, the Pre-Processing module processes the multimodal input to extract the modality-specific representations (introduced in Section 3.2), the Hyper-Modality Representation Generation Module provides enhanced hyper-modality information (introduced in Section 3.3), and Multimodal HyperModality Fusion module fuses the enhanced representations with original representations based on the uncertainty of the enhanced representations (introduced in Section 3.4).

# 3.1 Problem Definition

Given the multimodal input $D = \{ X _ { L } ^ { i } , X _ { A } ^ { i } , X _ { V } ^ { i } \} _ { i = 1 } ^ { N }$ , each representation $X _ { m } ^ { i } \in \mathbb { R } ^ { T _ { m } \times d _ { m } }$ is characterized by a sequence length $T _ { m }$ and feature dimensionality $d _ { m }$ , where $m \in \{ L , V , A \}$ denotes modality and $N$ is the length of the dataset. For simplicity, we omit the superscript $i$ and use $X _ { m }$ to denote the representation of modality $m$ . In real-world scenarios, some modalities may be missing for individual samples. To model this, missing modality representations are replaced with zero vectors [16, 13, 14]. For simplicity, we use $X _ { m } ^ { \prime }$ to uniformly represent the modality $m$ regardless of whether it is present or not. The goal of MSA with missing modalities is to predict the sentiment $\hat { y }$ using incomplete modalities $\{ \bar { X } _ { L } ^ { \prime } , X _ { V } ^ { \prime } , X _ { A } ^ { \prime } \}$ .

# 3.2 Pre-Processing Module

Representations of each sample are firstly extracted to form the initial modality representation $\{ X _ { L } , X _ { V } , X _ { A } \}$ . To simulate real-world scenarios with incomplete data, random modality dropout is applied to generate inputs with missing modalities, denoted as $\{ X _ { L } ^ { \prime } , X _ { V } ^ { \prime } , X _ { A } ^ { \prime } \}$ . For each input modality $X _ { m } ^ { \prime } , \bar { m } \in \{ L , \bar { V } , A \}$ , following prior research [16, 22], we then use a 1D temporal convolutional layer with a kernel size of $3 \times 3$ to standardize all modalities to the same dimension $( d )$ and sequence length $( T )$ . Position embeddings [30] are added to encode temporal information, resulting in: $\hat { X } _ { m } = W _ { 3 \times 3 } ( X _ { m } ^ { \prime } ) + P E ( T , d )$ , where $P E ( T , d )$ denotes position embeddings. These representations are passed through a transformer encoder [30], $\mathcal { F } _ { \phi _ { m } } ^ { p } ( \cdot )$ , to capture dynamic modality-specific information. Finally, the Global Average Pooling (GAP) layer is applied to produce compact modality representations: $\dot { H _ { m } } = G A P ( \mathcal { F } _ { \phi _ { m } } ^ { p } ( \bar { \hat { X } } _ { m } ) )$ , where $H _ { m } \in \mathbb { R } ^ { d }$ , $\phi _ { m }$ is the network parameter.

Figure 2: The pipeline of Modality Enhancement (a) and Hyper-Modality Generation (b) module (e.g. using language modality). Here $\mathbf { \hat { Q } }$ , K, $\mathbf { V } '$ denote the query, key and value in attention, respectively.

# 3.3 Hyper-Modality Representation Generation Module

The Hyper-Modality Representation Generation Module generates the enriched modality representation by injecting sentiment-relevant information from other samples. Given modality-specific representations $H _ { m }$ , the module sequentially applies three components: Modality Enhancement, Hyper-Modality Generation and Variational Information Bottleneck, respectively. First, Modality Enhancement strengthens each modality’s and each sample’s representations via a few learnable prompts, enabling prompts to dynamically gather informative signals from samples in current batch. Then, Hyper-Modality Generation fuses the enhanced modality specific and shared information, selectively integrating cross-sample sentiment cues into a richer, hyper-modality representation. Finally, Variational Information Bottleneck filters noise and redundancy, distilling compact, high-quality representations. We next detail each sub-module.

Modality Enhancement. For each modality $m$ , a similarity matrix is first computed using samples in the current batch, denoted as $S _ { m } ~ \in ~ \bar { \mathbb { R } ^ { B \times B } }$ , where $B$ is the batch size. Taking modality $L$ as an example in Figure 2 (a), the similarity between representations is measured using cosine similarity [16, 31]: $\begin{array} { r } { s i m ( h _ { i } , h _ { j } ) = \frac { h _ { i } ^ { \top } h _ { j } } { \vert \vert h _ { i } \vert \vert \cdot \vert \vert h _ { j } \vert \vert } } \end{array}$ , where $h _ { i }$ and $h _ { j }$ denote different samples within the same modality $m$ in current batch. To better handle missing modalities and to reduce the reliance on individual representations—which can introduce noise—while ensuring that the selected representations remain meaningful, we simultaneously apply a similarity threshold and averaging strategy. Specifically, a similarity threshold $t _ { s }$ is set: representations with similarity scores exceeding $t _ { s }$ are selected and then averaged to form an enhanced representation. If no representation satisfies the threshold $t _ { s }$ , or if the modality is missing, we instead average all available representations of the current modality within the batch to capture the modality-specific information. This process is formulated as:

$$
H _ { m , i } ^ { \prime } = \left\{ A v g ( H _ { m } ( I d x ) ) , \quad i f I d x \neq \emptyset \atop { A v g ( H _ { m , j } \neq 0 ) , } \quad o t h e r w i s e  \right. ,
$$

where $I d x = [ S _ { m } ( i , j ) > t _ { s } ]$ denotes the indexes of the representations, of which the similarities with $i$ -th representation are higher that $t _ { s }$ . And $H _ { m , j } \neq 0$ denotes the non-missing representations of modality $m$ . $A v g ( \cdot )$ denotes averaging the representations.

After obtaining the enhanced representations $H _ { m } ^ { \prime }$ , Perceiver model [32, 21, 14] is employed to refine these representations. Specifically, the Perceiver model uses learnable prompts to learn from the representations by using cross-modal transformer blocks and transformer blocks. In the crossmodal transformer, the input representations $H _ { m } ^ { \prime }$ serve as keys and values, while learnable prompts $E _ { m } ^ { \prime } \in \mathbb { R } ^ { l _ { p } \times d }$ act as queries. Here $l _ { p }$ is the length of the prompt. And the attention [30] is defined as:

$$
E _ { m } = A T T N _ { \phi _ { m , m } } ( E _ { m } ^ { \prime } , H _ { m } ^ { \prime } ) = \mathrm { S o f t m a x } ( \frac { E _ { m } ^ { \prime } W _ { Q _ { e } } W _ { h } ^ { \top } ( H _ { m } ^ { \prime } ) ^ { \top } } { \sqrt { d } } ) H _ { m } ^ { \prime } W _ { V _ { h } } ,
$$

where $W _ { Q _ { e } } , W _ { h } ^ { \top } , W _ { V _ { h } } \in \mathbb { R } ^ { d \times d }$ are trainable weights. Subsequent layers apply a standard transformer structure with identical input for the query, key, and value. The final enhanced modality representation $E _ { m } \in \mathbb { R } ^ { d }$ is obtained by averaging the output of the last transformer layer.

To capture common information across modalities and facilitate hyper-modality interaction, we introduce another set of learnable prompts $E _ { S } ^ { \prime } \in \mathbb { R } ^ { l _ { p } \times d }$ . These prompts are designed to aggregate features from all available modalities for each sample, even when some modalities are missing. The computation of $E _ { S }$ follows a similar procedure to Eq. 2, with three key modifications: (i) replacing $E _ { m } ^ { \prime }$ with $E _ { S } ^ { \prime }$ ; (ii) replacing $H _ { m } ^ { \prime }$ with the concatenated features $[ H _ { L } , H _ { V } , H _ { A } ]$ ; and (iii) adjusting the dimensions of the associated trainable weights accordingly. The final representation $E _ { S } \in \mathbb { R } ^ { d }$ is also obtained by averaging the output of the last transformer layer.

Hyper-Modality Generation. This module generates the representation of each modality of the current sample by integrating sentiment-relevant information from other samples, thus obtaining the hyper-modality representation, which can be seen in Figure 2 (b). Taking modality $L$ as an example, we compute the enhanced representations of modality $L$ with modalities $V$ and $A$ using Eq. 2 by setting queries to $E _ { L }$ , keys and values to $E _ { A }$ and $E _ { V }$ . These are defined as $E _ { L , V } =$ $A \bar { T } T \bar { N _ { \phi _ { L , V } } } ( E _ { L } ^ { - } , \bar { E _ { V } } )$ and $E _ { L , A } = A T T N _ { \phi _ { L , A } } ( E _ { L } , E _ { A } )$ . The sentiment-relevant information are then distilled into the overall representation of each sample through setting $E _ { S }$ as query: $R _ { L } =$ $A T T N _ { \phi _ { S , L } } ( E _ { S } , [ E _ { L , V } , E _ { L , A } ] )$ . Through performing on all three modalities, we obtain $R _ { m } =$ $A T T N _ { \phi _ { S , m } } ( E _ { S } , [ E _ { m , m _ { 1 } } , E _ { m , m _ { 2 } } ] )$ , where $m , m _ { 1 } , m _ { 2 } \in \{ L , V , A \} , m \neq m _ { 1 } \neq m _ { 2 }$ .

Variational Information Bottleneck. Selecting representations based solely on similarity can introduce errors, as samples with similar features may have different labels. Furthermore, the uncertain availability of modalities can also lead to redundancy when integrating information. To address these challenges, we employ the Variational Information Bottleneck (VIB) [19] to reduce noise and redundancy in the representations. VIB approximates the information bottleneck [33–35] by learning an encoding $Z$ that is maximally expressive about target $Y$ while being maximally compressive about input $X$ through optimizing the following function:

$$
\mathcal { L } _ { V I B } = I ( Z , Y ) - \beta I ( Z , X ) .
$$

Here $I ( \cdot )$ is the mutual information, $\beta$ is the Lagrange multiplier. Specifically, we follow the previous ways that use the $\mathcal { L } _ { T A S K }$ (introduced in Eq. 9) and Kullback Leibler divergence [19, 36] to measure the $I ( Z , Y )$ and $I ( Z , X )$ through:

$$
\mathcal { L } _ { V I B } = \frac { 1 } { N } \sum _ { i = 1 } ^ { N } \mathcal { L } _ { T A S K } ( \hat { y } _ { i } ^ { i b } , y _ { i } ) + \beta K L ( p ( z _ { i } | x _ { i } ) | | \mathcal { N } ( 0 , \mathbf { I } ) ) ,
$$

where: $p ( z _ { i } | x _ { i } ) \sim \mathcal { N } ( \mu _ { i } , \sigma _ { i } ^ { 2 } \mathbf { I } )$ , and $\mu _ { i } = f _ { \theta _ { 1 } } ( x _ { i } )$ , $\sigma _ { i } = f _ { \boldsymbol { \theta } _ { 2 } } ( x _ { i } )$ . Here two MLP layers $f _ { \theta _ { 1 } }$ and $f _ { \theta _ { 2 } }$ are used to encode the mean $u _ { i }$ and standard deviation $\sigma _ { i }$ of $z _ { i }$ , and another MLP layer $f _ { \boldsymbol { \theta _ { 3 } } }$ is used to map the $z _ { i }$ into the logits $\hat { y } _ { i } ^ { i b }$ using $\hat { y } _ { i } ^ { i b } = f _ { \theta _ { 3 } } ( z _ { i } )$ . And the re-parameterization trick [37] is also adapted as: $z _ { i } = \mu _ { i } + \epsilon \sigma _ { i } , \epsilon \in \mathcal { N } ( 0 , \mathbf { I } )$ . Here $z _ { i }$ is the compressed denoised representation of $x _ { i }$ , and the whole representation of each modality can be denoted as $F _ { m } \in \mathbb { R } ^ { d }$ . Through assigning $X = R _ { m }$ and $Z = F _ { m }$ in Eq. 3, we obtain the compressed hyper-modality enhanced representations $F _ { m }$ and their corresponding standard deviation $\sigma _ { m }$ for each modality $m$ .

# 3.4 Multimodal Hyper-Modality Fusion Module

The effectiveness of multimodal fusion depends on the reliability of the representations from each modality. As the representation power of compressed representations can vary, it is essential to account for this variability during the fusion process. Drawing inspiration from the EAU framework [36], which uses variance as a measure of uncertainty in representations that higher variance indicates more scattered representations, we incorporate the standard deviation of hyper-modality representations to guide their fusion with the original representations.

Specifically, we compute the reciprocal of the standard deviation, expressed as $\begin{array} { r } { \zeta _ { m } = \frac { 1 } { \sigma _ { m } + e p s } } \end{array}$ , where $e p s = 1 0 ^ { - 8 }$ prevents division by zero. Additionally, since the difference of the standard deviation may very high, we limit the influence of uncertainties using thresholds $t _ { l }$ and $t _ { u }$ , constraining $\zeta _ { m }$ to lie within $[ t _ { l } , t _ { u } ]$ . Besides, the contribution of the enhanced hyper-modality should not exceed the original modality representation, thus we define the uncertainty weights as: $U _ { m } ^ { 2 } = [ 1 . 0 , \zeta _ { m } ]$ to fuse the $H _ { m }$ and $F _ { m }$ . Furthermore, the interactions between the hyper-modality enhanced representations $F _ { m }$ may also provide sentiment-relevant information, thus we define the uncertain weights of these three representations as:

$$
U _ { m } ^ { 3 } = \frac { e ^ { \zeta _ { m } } } { \sum _ { m \in \{ L , V , A \} } e ^ { \zeta _ { m } } } .
$$

Then the uncertainty weights are combined with attention weights [30] for further fusion through:

$$
A _ { m } ^ { 2 } = \frac { [ H _ { m } , F _ { m } ] W _ { a , m } W _ { h , m } ^ { \top } } { \sqrt { d } } ,
$$

and

$$
A _ { m } ^ { 3 } = { \frac { F _ { l a v } W _ { a } W _ { a , h } ^ { \top } } { \sqrt { d } } } ,
$$

where $W _ { a , m } , W _ { h , m } ^ { \top } , W _ { a } , W _ { a , h } ^ { \top }$ are trainable parameters, and $F _ { l a v } = [ F _ { L } , F _ { V } , F _ { A } ]$

The integrated representation of each modality is then fused with $A _ { m } ^ { 2 }$ through: $\begin{array} { r l } { S _ { m } } & { { } = } \end{array}$ $S o f t m a x ( U _ { m } ^ { 2 } A _ { m } ^ { 2 } ) [ H _ { m } , F _ { m } ]$ , and the fused representations of three hyper-modality enhanced representations is calculated as: $S _ { H } = S o f t m a \bar { x } ( U _ { m } ^ { 3 } A _ { m } ^ { 3 } ) F _ { l a v }$ . The fused representations are then concatenated across modalities to form $S _ { \mathrm { a l l } } = [ S _ { L } , S _ { V } , S _ { A } , S _ { H } ]$ , where $S _ { \mathrm { a l l } } \in \mathbb { R } ^ { 4 \times d }$ . $S _ { a l l }$ is then fed into a transformer encoder, denoted as $\mathcal { F } _ { \sigma } ( \cdot )$ for further fusion. And the output, $H _ { \mathrm { f i n a l } }$ , is flattened into $\mathbb { R } ^ { 4 d }$ and passed through a two-layer MLP $f _ { \theta _ { 4 } }$ . The MLP reduces the representation first to $\mathbb { R } ^ { 2 d }$ and then to $\mathbb { R } ^ { k }$ , producing the final prediction $\hat { y }$ . Here, $k$ represents the dimensionality of the task labels. The process can be formulated as: $\hat { y } = f _ { \theta _ { 4 } } ( \mathcal { F } _ { \sigma } ( S _ { a l l } ) )$ .

Overall Loss. The overall loss for the HME framework is defined as:

$$
\mathcal { L } _ { a l l } = \mathcal { L } _ { T A S K } ( \hat { y } , y ) + \alpha \mathcal { L } _ { V I B } .
$$

Here the $\mathcal { L } _ { V I B }$ is averaged over the three modalities, and $\mathcal { L } _ { T A S K }$ for regression and classification tasks is defined as:

$$
\mathcal { L } _ { T A S K } = \left\{ \begin{array} { l l } { C r o s s E n t r o p y ( \hat { y } , y ) } & { C l a s s i f i c a t i o n } \\ { \left| \hat { y } - y \right| } & { R e g r e s s i o n } \end{array} . \right.
$$
