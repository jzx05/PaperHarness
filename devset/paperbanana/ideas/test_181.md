# 4 Methodology

## Figure caption (what the figure must convey)

Figure 2: Illustration of Performance Law. Parts A, B, and C in the figure correspond to Section 4.2.1, Section 4.2.2, and Section 4.3 respectively.

## Method section

# 4 Methodology

# 4.1 Outline of Performance Law

Overall, we identify two main challenges in applying Scaling Laws: the deficiency of data quality evaluation and the loss-performance discrepancy of model overfitting. To clearly illustrate the entire process, we present the complete pipeline of the Performance Law in Figure 2. Specifically, as shown in Part A, we first collected model performance data across a wide range of different model parameters for analysis. Regarding challenge (1), we measure the data scale $D ^ { \prime }$ utilizing the Minimum Encoding Length $C _ { m i n }$ with $D ^ { \prime } = | U | C _ { m i n }$ , as it represents the minimal token pattern constraint sufficient to encode the entire dataset sequence, accommodating the analytical needs of different vocabularies across various datasets. We then offer a theoretical proof on the lower bound of data scale in Theorem A.2, establishing that the data scale $D ^ { \prime }$ is constrained by $D ^ { \prime } \geq \# T o k e n s \cdot S ^ { \prime r e a l }$ which is shown on Lemma 3.1 and illustrated in Part B Figure 2. For challenge (2), we incorporate a decay term $\textstyle { \frac { 1 } { . } } + \log ( \cdot )$ when the model layer $H$ , embedding dimension $d _ { e m b }$ and data scale $D$ are scaled up, as demonstrated in Theorem A.4 and illustrated in Part C Figure 2. Building upon the theorems outlined, we will complete the construction of the Performance Law.

# 4.2 Scaling Parameters

# 4.2.1 Scaling Model Parameters

We first construct the Scaling Transformer Framework to scale up the model-side parameters: the number of layers $H$ and the embedding dimension $d _ { \mathrm { e m b } }$ , which is shown in Part (A) in Figure 2. Following the prior empirical study HSTU (10), for all experiments, we adopt the decoder-only transformer models as the backbone. Specifically, for each user $u$ , items in the user behavior sequence $S _ { u } = [ i _ { 1 } , i _ { 2 } , . . . , i _ { | S _ { u } | } ]$ are firstly encoded into embeddings, forming $\mathbf { e } _ { u } = [ \mathbf { e } ^ { i _ { 1 } } , \mathbf { e } ^ { i _ { 2 } } , \ldots , \mathbf { e } ^ { i _ { | S _ { u } | } } ]$ with embedding dimension $| { \bf e } ^ { \mathbf { i } } | = d _ { e m b }$ . After the embedding layer, we stack multiple Transformer decoder blocks. At each layer $l \in \{ 1 , 2 , \dots , H \}$ , query $Q$ , key $K$ , and value $V$ are projected from the same input hidden representation matrix $R _ { l }$ . We modified the $S i L U$ activation module and the $R a b$ positional encoding module within the transformer block to ensure effectiveness. Specifically, the Spatial Aggregation Layer is defined as: $A t t n _ { l } ( \cdot ) V _ { l } = S i L U ( Q _ { l } K _ { l } ^ { T } + R a b _ { l } ) V _ { l }$ . Upon deriving matrices $Q , K$ , and $V$ , the spatial aggregation layer utilizes an attention mechanism to adjust value $V$ . This layer is distinguished by two key features: the SiLU activation function and a relative attention bias, enriching the model with positional and temporal information, thus enhancing its ability to discern contextual interrelations and capture dependencies within the data. Subsequently, the Pointwise Transformation Layer is defined as follows: $e _ { l + 1 } = N o r m ( A t t n _ { l } ( e _ { l } ) V _ { l } \odot G a t e _ { l } ( e _ { l } ) )$ . Following the spatial aggregation layer, the pointwise transformation layer independently transforms each individual data point. Here, the gating weights $G a t e _ { l } ( \cdot )$ are combined with the normalized values $N o r m ( A t t n _ { l } ( \cdot ) V _ { l } ( \cdot ) )$ via a Hadamard product, effectively gating the transformed representations and allowing the model to selectively emphasize relevant entries while weakening less significant ones. The results are then transformed by a single-layer MLP. Finally, we then calculate the similarity of this item ${ { \bf { e } } ^ { \prime } } ^ { i _ { k + 1 } }$ with those in the entire item pool $I$ , retrieving the most similar item and storing it in the candidate set for each user as $\mathcal { T } ^ { u }$ . The loss function for the retrieval task is defined as:

Figure 2: Illustration of Performance Law. Parts A, B, and C in the figure correspond to Section 4.2.1, Section 4.2.2, and Section 4.3 respectively.

$$
\mathcal { L } _ { u } = - \log \frac { \exp ( \langle \mathbf { e } _ { H } ^ { i } \lvert s _ { u } \rvert } , \mathbf { e } ^ { i } \lvert s _ { u } \rvert \rangle )  { \exp ( \langle \mathbf { e } _ { H } ^ { i } \lvert s _ { u } \rvert } , \mathbf { e } ^ { i } \lvert s _ { u } \rvert \rangle ) + \sum _ { \mathbf { v } ^ { - } \in N e g _ { u } ^ { - } } \exp ( \langle \mathbf { e } ^ { \prime i \lvert s _ { u } \rvert } , \mathbf { v } ^ { - } \rangle )  ,
$$

where $\langle \cdot , \cdot \rangle$ denotes the dot product, which measures similarity and negative samples $N e g _ { u } ^ { - }$ are randomly drawn from the item pool $I \setminus \{ i _ { | S _ { u } | } \}$ , distinguishing the positive item from irrelevant ones.

After constructing the Scaling Transformer model, as shown in Part A, Figure 2, we investigated the impact of varying model parameters on performance by adjusting the number of model layers, $H$ , and the embedding dimension, $d _ { e m b }$ . However, beyond model parameters, the scale and quality of the data are also crucial factors influencing performance. In the following sections, we will detail the construction methodology of the data parameter $D$ and its quantitative analysis.

# 4.2.2 Scaling Data Parameters

To fit the Performance Law formula mentioned in Section 3.1, we have collected performance data under different model parameters. However, we still face significant vocabulary differences across datasets and issues of quality measure deficiency. First, we evaluate the Data Scale $D$ using the minimum encoding length $D ^ { \prime } = | U | C _ { m i n }$ with user count $| U |$ , aiming to minimize encoding redundancy on specific datasets, enabling adaptive research across different encoding vocabularies. We then assess data quality using the Real Entropy $S ^ { r e a l }$ in Section 3.2. Through our analysis, these two factors exhibit the following relationship:

Theorem 4.1. Assuming that the user sequence can be modeled as a first-order aperiodic stationary Markov chain (50). If the user sequence $\bar { S } = \{ S _ { u } , u \in U \}$ , then the relationship between the sum of minimum encoding length $| U | C _ { m i n }$ and Real Entropy $S ^ { ' r e a l }$ is given by:

$$
D \sim D ^ { \prime } = | U | C _ { m i n } \geq ( \Sigma _ { u } | S _ { u } | ) \cdot S ^ { \prime r e a l } .
$$

The detailed proof of Theorem 4.1 is elaborated in Appendix A.1. At a high level, we establish our results by proving the following two key equations:

$$
| U | C _ { m i n } \geq \sum _ { \forall S _ { u } } p ( S _ { u } ) \log _ { 2 } { \frac { 1 } { p ( S _ { u } ) } } \geq \ { \frac { 1 } { l n 2 } } \sum _ { \forall S _ { u } } p ( S _ { u } ) { \frac { 2 ( 1 - p ( S _ { u } ) ) } { p ( S _ { u } ) + 1 } } \geq \ { \frac { \Sigma _ { u } | S _ { u } | ( \Sigma _ { u } | S _ { u } | + 2 ) } { 4 | U | \ln \Sigma _ { u } | S _ { u } | } } .
$$

$$
\begin{array} { r l } & { \frac { 1 } { S ^ { \prime } r e a l } \geq \left( \frac { 1 } { \sum _ { u } \left| S _ { u } \right| } \displaystyle \sum _ { j } \Lambda _ { j } \right) ^ { - 1 } \ln \Sigma _ { u } \left| S _ { u } \right| \geq \left( \frac { 2 } { \left| U \right| \Sigma _ { u } \left| S _ { u } \right| } \displaystyle \sum _ { j / 2 } ( \frac { \Sigma _ { u } \left| S _ { u } \right| } { 2 } - j ) \right) ^ { - 1 } \ln \Sigma _ { u } \left| S _ { u } \right| } \\ & { \qquad = \left( \frac { \sum _ { u } \left| S _ { u } \right| \left( \Sigma _ { u } \left| S _ { u } \right| + 2 \right) } { 4 \left| U \right| \Sigma _ { u } \left| S _ { u } \right| } \right) ^ { - 1 } \ln \Sigma _ { u } \left| S _ { u } \right| = \frac { 4 \left| U \right| \ln \Sigma _ { u } \left| S _ { u } \right| } { ( \Sigma _ { u } \left| S _ { u } \right| + 2 ) } , } \end{array}
$$

The product of Inequality (3) and Inequality (4) completes the proof of the theorem, while the detailed derivations are provided in Appendix A.1, Inequality (19) and Inequality (17).

Overall, the theory allows us to achieve adaptive adjustments for different vocabularies through minimum encoding length $C _ { m i n }$ and to introduce Real Entropy $S ^ { ' r e a l }$ for analyzing the collaborative distribution across different datasets. This, in turn, enables a more quantitative analysis of the data scale $D = | U | C _ { m i n } = \left( \Sigma _ { u } | S _ { u } | \right) \cdot S ^ { ' r e a l }$ in SR models, which is shown in Part (B) in Figure 2. Ultimately, by integrating model depth $H$ and embedding dimension $d _ { e m b }$ from Section 4.2.1, we obtained model loss and performance across various scaled parameters. This integration allows for a quantitative measurement of Scaling Law $L ( H , d _ { e m b } , D )$ and Performance Law $\mathsf { \bar { P } } ( H , d _ { e m b } , D )$ .

# 4.3 Model Performance Prediction

After obtaining the model’s loss and performance under different data and model parameters, we need to construct a fitting function for the final model performance. Specifically, we introduce the Squeeze Theorem of Performance Fitting to establish a function for understanding the relationship between model configurations and performance. According to the definition of the Squeeze Theorem, we will identify a reasonable fitting function for model performance evaluation. The whole process is shown in Part (C) in Figure 2. Through our analysis, model performance $P ( H , d _ { e m b } , D )$ is squeezed with the functions below:

Theorem 4.2. Squeeze Theorem of Performance Fitting There exist $\hat { w } _ { 3 } , w _ { 3 } ^ { \prime } , \hat { w } _ { 4 } , w _ { 4 } ^ { \prime }$ such that

$$
\begin{array} { l } { { l o g ( d _ { e m b } ^ { \hat { w _ { 3 } } } D ^ { \hat { w _ { 4 } } } ) + \displaystyle \frac { 1 } { d _ { e m b } ^ { \hat { w _ { 3 } } } D ^ { \hat { w _ { 4 } } } } + \log H + \frac { 1 } { H } - \delta \le P ( H , d _ { e m b } , D ) } } \\ { { \le l o g ( d _ { e m b } ^ { w _ { 3 } ^ { \prime } } D ^ { w _ { 4 } ^ { \prime } } ) + \displaystyle \frac { 1 } { d _ { e m b } ^ { w _ { 3 } ^ { \prime } } D ^ { w _ { 4 } ^ { \prime } } } + \log H + \frac { 1 } { H } + \delta , } } \end{array}
$$

where $\delta$ is a small constant shift. The detailed proof of Theorem4.2 is elaborated in Appendix A.2. At a high level, we establish our results with Lemma A.3 and employing loss-metric consistency:

$$
\begin{array} { r l r } {  { 1 < P ( H , d _ { e m b } , D ) = \log Z _ { t } + \frac { 1 } { Z _ { t } } + \log H + \frac { 1 } { H } - \frac { \Delta _ { F } } { \sqrt { \Delta _ { \phi } } } \cdot \sqrt { \Phi ( L _ { \mathrm { M e t i r c } } ) - \Phi ( L _ { t e s t } ) } - \delta , } } \\ & { } & { \frac { D \cdot \Psi _ { d _ { I n } } \bigl ( \sqrt { \frac { d _ { I n } } { 2 \pi e } } \bigr ) } { \exp \bigl ( \sqrt { \frac { d _ { I n } } { 2 \pi e } } \bigr ) } \le Z _ { t } \le D \cdot \Psi _ { d _ { I n } } \bigl ( \sqrt { \frac { d _ { I n } } { 2 \pi e } } \bigr ) , \ } \end{array}
$$

where $L _ { t e s t }$ denotes testing loss, $L _ { \mathrm { M e t i r c } }$ denotes the specific metric (NDCG, HR) loss. $\Psi _ { d _ { I n } } ( r ) =$ $\pi ^ { \frac { d _ { I n } } { 2 } } r ^ { d _ { I n } } / \Gamma ( 1 + \frac { d _ { I n } } { 2 } )$ , $d _ { I n } = | S _ { u } | _ { m a x } \times d _ { e m b }$ In is the dimension of input sequence. Building upon the theorems outlined, the model’s performance is encapsulated in the following equation:

# Final Formula of Performance Law $P ( H , d _ { e m b } , D )$ :

$$
\begin{array} { r l r } & { } & { P ( H , d _ { e m b } , D ) \sim w _ { 1 } ( \log H ^ { w _ { 3 } } + \frac { p _ { 1 } } { H ^ { w _ { 3 } } } ) + w _ { 2 } ( \log d _ { e m b } ^ { w _ { 4 } } + \frac { p _ { 1 } } { d _ { e m b } ^ { w _ { 4 } } } ) + \log D + \frac { p _ { 2 } } { D ^ { w _ { 5 } } } . } \\ & { } & { D = \Sigma _ { u } | S _ { u } | \cdot S ^ { ' R e a l } = \# T o k e n s \cdot S ^ { ' R e a l } ~ } \end{array}
$$

Ultimately, we will collate the performance matrices obtained by altering various parameters in Section 4.2.1. These matrices will be used to fit the performance model using the specified formula in conjunction with the least squares method. Finally, we will compare the differences with the Scaling Law fitting approach by evaluating their correlation coefficient $R ^ { 2 }$ to determine the quantitative effectiveness and accuracy of our method.
