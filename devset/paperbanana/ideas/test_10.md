# 3 Method

## Figure caption (what the figure must convey)

Figure 2: Illustration of $\mathbf { A } ^ { * }$ -Thought, a long-CoT compression method. $\mathbf { A } ^ { * }$ -Thought leverages signals at both the step and path levels. At the step-level, a bidirectional importance score assesses relevance to both the question and the solution. At the path-level, an $\mathbf { A } ^ { * }$ search algorithm is employed, with cost functions designed to consider both current path quality and estimated future cost.

## Method section

# 3 Method

In this section, we first introduce the bidirectional importance score of each local thinking step, which is employed in the subsequent $\mathbf { A } ^ { * }$ search process for thought compression.

# 3.1 Step-Level Bidirectional Importance Score

As mentioned in Section 2, it is prohibitively costly to explore all potential subsets of the long CoT. We therefore propose an importance score to improve sampling efficiency for thought selection. A related approach is LongLLMLingua (Jiang et al., 2024), which employs conditional probabilities to estimate the question-aware importance of each token in a long document. In complex tasks that require long CoTs, the importance of an intermediate thought is not only related to the question but also to the final solution. Relevance to the solution may provide important information for identifying useful thoughts. We therefore propose a bidirectional importance score that considers both the question and the final solution when estimating the importance of each thinking step.

Specifically, we assess importance at two levels, including the attention and model levels. At the attention level, we use attention weights to represent the importance of $\mathbf { x }$ for $\mathbf { y }$ :

$$
\mathrm { A T T N } ( \mathbf { y } | \mathbf { x } ) = \frac { 1 } { H | \mathbf { y } | | \mathbf { x } | } \sum _ { h = 1 } ^ { H } \sum _ { j = 1 } ^ { | \mathbf { y } | } \sum _ { i = 1 } ^ { | \mathbf { x } | } a _ { h } \left( y _ { j } , x _ { i } \right) ,
$$

where $a _ { h } ( y _ { j } , x _ { i } )$ denotes the attention score of the query $y _ { j }$ to the key $x _ { i }$ for the $h$ -th head. $H$ represents the number of heads. A higher importance score indicates a more significant effect of $\mathbf { x }$ on $\mathbf { y }$ . At the model level, we use the negative log-likelihood to assess the importance score of $\mathbf { x }$ for y:

$$
\mathrm { N L L } ( \mathbf { y } | \mathbf { x } ) = - \frac { 1 } { | \mathbf { y } | } \sum _ { j = 1 } ^ { | \mathbf { y } | } \log P \left( y _ { j } | \mathbf { x } , \mathbf { y } _ { < j } \right) .
$$

To assess the contribution of each thinking step $\mathbf { t } ^ { ( n ) }$ in the overall thought t, we analyze its influence on both the question $\mathbf { q }$ and the solution s. Each thought is concatenated with the question and the solution, forming the sequences $\langle \mathbf { t } ^ { ( n ) } , \mathbf { q } \rangle$ and $\langle \mathbf { t } ^ { ( n ) } , \bar { \mathbf { s } } \rangle$ , respectively. Subsequently, we utilize a compact language model, specifically GPT- $2 ^ { 2 }$ , to quantify attention scores and NLL values. The selection of a smaller model enhances the efficiency of this importance estimation procedure.

Specifically, the bidirectional importance score of $\mathbf { t } ^ { ( n ) }$ is denoted as

$$
\mathrm { B I S } \left( \mathbf { t } ^ { ( n ) } \right) = \frac { \left( 1 - \alpha \right) \mathrm { A T T N } \left( \mathbf { q } | \mathbf { t } ^ { ( n ) } \right) + \alpha \mathrm { A T T N } \left( \mathbf { s } | \mathbf { t } ^ { ( n ) } \right) } { \left( 1 - \alpha \right) \mathrm { N L L } \left( \mathbf { q } | \mathbf { t } ^ { ( n ) } \right) + \alpha \mathrm { N L L } \left( \mathbf { s } | \mathbf { t } ^ { ( n ) } \right) } ,
$$

where $\alpha$ is a hyper-parameter to control the relative weighting of relevance to the question versus the solution. Figure 3 presents the distribution of BIS for a sequence of thought steps, where the thought steps are divided by $" \mathrm { \setminus \setminus " }$ . The figure illustrates that not all steps hold high importance concerning both the question and the solution. Only a limited subset offers significant contributions. Subsequently, these BIS values will be leveraged in conjunction with the $\mathbf { A } ^ { * }$ search algorithm to determine the pruned thought $\mathbf { t } ^ { \prime }$ .

Figure 3: Distribution of BIS values for individual thinking steps in Long CoT.

# 3.2 Path-Level $\mathbf { A } ^ { * }$ Search

Our objective is to extract an alternative thought trajectory $\mathbf { t } ^ { \prime }$ from an original trajectory t. For a trajectory t with $N$ thinking steps, the $2 ^ { N }$ candidate trajectories render exhaustive exploration computationally intractable for extended t. We therefore employ the $\mathbf { A } ^ { * }$ search algorithm for efficient traversal of this space. Following an initialization phase, the algorithm iteratively conducts verification and exploration. In the $k$ -th iteration, a verification model $\nu$ ascertains if the current candidate path $\mathbf { t } _ { k } ^ { \prime }$ can lead to the correct solution. During exploration, each path $\mathbf { t } _ { k } ^ { \prime }$ is evaluated using cost functions. The algorithm is detailed in the following subsections.

# 3.2.1 Overview

To enhance search efficiency, the thinking steps within the original long CoT $\begin{array} { r l } { \mathbf { t } } & { { } = } \end{array}$ $\left\{ \mathbf { t } ^ { ( 1 ) } , \mathbf { t } ^ { ( 2 ) } , \ldots , \mathbf { t } ^ { ( N ) } \right\}$ are first sorted in descending order based on their BIS values, yielding $\mathbf { t } _ { \mathrm { s o r t } } = \left\{ \mathbf { t } ^ { ( n _ { 1 } ) } , \mathbf { t } ^ { ( n _ { 2 } ) } , \ldots , \mathbf { t } ^ { ( n _ { N } ) } \right\}$ . Subsequently, the $\mathbf { A } ^ { * }$ search algorithm iteratively expands a search tree, denoted as $\tau$ , according to defined cost functions. In this tree, each node corresponds to a span centered on a specific thinking step, encompassing its immediately preceding and succeeding steps. Formally, a node associated with the thinking step $\mathbf { t } ^ { ( n ) }$ is represented as $\mathbf { r } ^ { ( n ) } = \langle \mathbf { t } ^ { ( n - 1 ) } , \mathbf { t } ^ { ( n ) } , \mathbf { t } ^ { \top ( n + 1 ) } \rangle$ . This approach aims to mitigate the adverse effects of fragmented information that can arise from thought segmentation.

Initialization By leveraging the bidirectional importance estimation mechanism detailed in Section 3.1, $\mathbf { A } ^ { * }$ -Thought identifies a logical starting point within the potentially redundant thinking trajectory, thereby enhancing both efficiency and performance. Initially, a thought queue, denoted as $\mathcal { Q }$ , is constructed using the sorted thought sequence $\mathbf { t } _ { \mathrm { s o r t } }$ . Subsequently, the first thought is dequeued from $\mathcal { Q }$ to form the root node of the search tree $\tau$ . This selection ensures the implementation of a best-first sampling strategy throughout the subsequent search iterations.

Verification To assess the efficacy of the current thinking path, denoted as $\mathbf { t } _ { k } ^ { \prime }$ , which encompasses the thinking spans from the root node to the current active leaf node within the search tree $\tau$ , a validation model $\nu$ is introduced. This model is employed to determine whether the current path $\mathbf { t } _ { k } ^ { \prime }$ successfully leads to the solution s:

$$
\begin{array} { r } { \mathcal { V } \left( \mathbf { q } + \mathbf { t } _ { k } ^ { \prime } \right) \left\{ \begin{array} { l l } { \neq \mathbf { s } , \quad \mathrm { e x p a n d } \ : \mathcal { T } } \\ { = \mathbf { s } , \quad \mathrm { r e t u r n } \ : \mathbf { t } ^ { \prime } = \mathbf { t } _ { k } ^ { \prime } } \end{array} \right. } \end{array}
$$

It has been observed that verification tends to be ineffective for extremely short thought sequences, thereby offering limited guidance for the search process. Consequently, a lower boundary, denoted as $k _ { \mathrm { m i n } }$ , is established for verification. Verification is performed exclusively when the depth of the search tree, $k$ , satisfies the condition $k \geq k _ { \mathrm { m i n } }$ .

Exploration If the current active leaf node does not pass verification, the first $W$ thoughts are dequeued from $\mathcal { Q }$ to function as next-level leaf nodes, denoted as $\{ \mathbf { r } _ { 1 } , \hdots , \mathbf { r } _ { W } \}$ . Each of these nodes is then appended to the current thinking path $\mathbf { t } _ { k } ^ { \prime }$ to construct a set of candidate thinking paths. we assign a cost function $f ( \cdot )$ to each candidate thinking path, where

$$
f \left( \mathbf { t } _ { k } ^ { \prime } + \mathbf { r } _ { w } \right) = g \left( \mathbf { t } _ { k } ^ { \prime } + \mathbf { r } _ { w } \right) + h \left( \mathbf { t } _ { k } ^ { \prime } + \mathbf { r } _ { w } \right) .
$$

The design of our cost function, $f ( \cdot )$ , is informed by the $\mathbf { A } ^ { * }$ search algorithm. Specifically, $g ( \cdot )$ denotes the cumulative cost incurred from the root node to the current node. Concurrently, $h ( \cdot )$ functions as a heuristic, providing an estimate of the prospective cost from the current node to the target solution. We select the node that with the minimal cost as the new active leaf node:

$$
\hat { \mathbf { r } } _ { w } = \operatorname * { a r g m i n } _ { w \in \{ 1 , \cdots , W \} } f \left( \mathbf { t } _ { k } ^ { \prime } + \mathbf { r } _ { w } \right) .
$$

The newly formed active thinking path, $\mathbf { t } _ { k + 1 } ^ { \prime } = \langle \mathbf { t } _ { k } ^ { \prime } , \hat { \mathbf { r } } _ { w } \rangle$ , subsequently proceeds to the next iteration of the process. Figure 2 shows an example for the search process. To prevent an excessively deep search tree, an upper bound, $k _ { \mathrm { m a x } }$ , is imposed on its depth. The search process is terminated, and t is directly returned when the current depth, $k$ , reaches or exceeds this limit, i.e., $k \geq k _ { \mathrm { m a x } }$ . The resulting compact responses can be leveraged to distill LRMs, fostering enhanced thinking efficiency.

# 3.2.2 Design of Cost Functions

To identify an effective and compact thought, denoted as $\mathbf { t } ^ { \prime }$ , the quality of each intermediate thought $\mathbf { t } _ { k } ^ { \prime }$ is assessed from two perspectives: (1) the quality of the current intermediate thought, which is quantified by $g ( \cdot )$ ; and (2) the estimated future cost associated with extending the current intermediate thought $\mathbf { t } _ { k } ^ { \prime }$ to the final thought sequence $\mathbf { t } ^ { \prime }$ .

Current Cost Function The function $g ( \cdot )$ measures the quality of the current intermediate thought $\mathbf { t } _ { k } ^ { \prime }$ . A verification model leveraging its reasoning capabilities is employed to estimate this quality:

$$
g \left( \mathbf { t } _ { k } ^ { \prime } \right) = - \frac { \beta } { | \mathbf { t } _ { k } ^ { \prime } | } \log P _ { \mathcal { V } } \left( \mathbf { t } _ { k } ^ { \prime } | \mathbf { q } \right) ,
$$

where $\beta$ is the weight controlling the effect of the current cost.

Future Cost Function The function $h ( n )$ estimates the cost from the current node to the goal, thereby influencing the efficiency of the search path. A higher estimated future cost suggests that a more extensive sequence of future thoughts will be required to reach the final solution from the current state. To quantify this, we employ the conditional self-information of the correct solution s, given the current thought $\mathbf { t } _ { k } ^ { \prime }$ and the input question q. Formally, it can be represented as:

$$
h ( \mathbf { t } _ { k } ^ { \prime } ) = \mathcal { T } \left( \mathbf { s } | \mathbf { q } , \mathbf { t } _ { k } ^ { \prime } \right) .
$$

Larger values of the conditional self-information $\boldsymbol { \mathcal { T } } ( \cdot )$ indicate a lower likelihood of generating the solution s. We quantify $\boldsymbol { \mathcal { T } } ( \cdot )$ as follows:

$$
\mathcal { T } \left( \mathbf { s } | \mathbf { q } , \mathbf { t } _ { k } ^ { \prime } \right) = - \frac { 1 } { \left| \mathbf { s } \right| } \log P _ { \mathcal { V } } \left( \mathbf { s } | \mathbf { q } , \mathbf { t } _ { k } ^ { \prime } \right) .
$$

In particular, $\mathbf { A } ^ { * }$ -Thought enhances reasoning efficiency by compressing the thought trajectory. This is achieved through the systematic reduction of redundant steps, thereby streamlining the path from the initial query to the final solution. Such targeted compression significantly improves the performance of LRMs, enabling them to deliver robust outcomes across diverse budgets.
