# 3 Methodology

## Figure caption (what the figure must convey)

Figure 3: Overview of the Magical. (a) Illustrates the target audience of expert-lay language and the heterogeneity of multi-source datasets. (b) Depicts Magical employs probing techniques to identify semantic-relevant layers for subsequent Semantic Contrastive Learning. (c) Shows Magical applies Semantic Contrastive Learning on matrix $A$ to enforce semantic invariance, and utilizes an external Recommendation Agent to switch between different matrices $B$ for Layperson-tailored Adaptation.

## Method section

# 3 Methodology

# 3.1 Framework of Magical

We present Magical, a novel framework inspired by HydraLoRA [28] that employs asymmetric structure for MLLG. The framework operates on a collection of datasets $\mathcal { D } = \{ \bar { D } _ { 1 } , \bar { D } _ { 2 } , \dots , \bar { D } _ { N } \}$ , where each $\mathcal { D } _ { i }$ corresponds to training data for a specific lay-style and $N$ is the number of datasets.

Magical utilizes a shared matrix $A \in \mathbb { R } ^ { r \times k }$ for abstractive summarization and multiple isolated matrices $B = \{ B _ { 1 } , B _ { 2 } , . . . , B _ { N } \}$ , where each $B _ { i } \ \in \ \mathbb { R } ^ { d \times r }$ is dedicated to a specific lay-style generation. The parameter $r$ represents the low-rank dimension, $k$ is the input dimension, and $d$ is the output dimension. The process can be mathematically formulated as follows:

$$
y = W _ { 0 } x + \sum _ { i = 1 } ^ { N } \alpha _ { i } \cdot B _ { i } A x
$$

where $\alpha _ { i }$ is a branch control variable that controls the degree of branch participation.

As illustrated in Fig. 3, Magical further employs Semantic Invariance Constraint on matrix A and Layperson-tailored Adaption on matrix $\mathbf { B }$ to enable more robust medical lay language generation.

# 3.2 Semantic Invariance Constraint on $A$

Semantic-Relevant Layer Identification. Prior work [29] has shown that different layers of LLMs capture distinct functional representations. Accordingly, Magical employs probing techniques [30– 32] to identify layers that are more semantically relevant and applies customized LoRA fine-tuning specifically to those layers. To achieve this, Magical utilizes expert–lay language pairs with aligned semantics and determines the semantic relevance of each layer based on its probing accuracy on a semantic classification task.

ecifi ly, for the paired expert–lay language dataset $\mathcal { D } = \{ ( x _ { o } ^ { ( 1 ) } , x _ { s } ^ { ( 1 ) } ) , \cdot \cdot \cdot , ( x _ { o } ^ { ( N ) } , x _ { s } ^ { ( N ) } ) \}$ , where $x _ { o }$ $x _ { s }$

$N$ represents the number of samples in the dataset. Magical constructs a semantic consistency classification task by aggregating expert and lay language, and creates a probing dataset $\mathbfcal { D } ^ { * } =$ $\{ [ \boldsymbol { x } _ { o } ^ { ( i ) } ; \boldsymbol { x } _ { s } ^ { ( j ) } ] , \cdot \cdot \cdot \}$ . A pair is considered a positive sample if $i = j$ , and a negative sample otherwise. Let $x ^ { * } = [ x _ { o } ^ { ( i ) } ; x _ { s } ^ { ( j ) } ]$ , Magical defines the probe $p _ { l } ( x ^ { * } ) = \mathrm { S i g m o i d } ( \langle \theta _ { 0 \to l } , x ^ { * } \rangle )$ for each layer $l$ of the LLM to detect the semantic-relevance of the activations, where $\theta _ { 0  l }$ denotes the parameters of the first $l$ layers of the LLM.

Next, Magical randomly splits the dataset into a 4:1 ratio of training to testing sets and fits a binary linear classifier $p ( \cdot )$ on the training set. The layers achieving the top- $K$ validation accuracy are identified as semantic-relevant layers, and subsequent Semantic Contrastive Learning is applied specifically to these layers.

Semantic Contrastive Learning. Based on the earlier Observation III, Magical encourages LoRA to project input representations through matrix $A$ into a semantic-relevant low-rank subspace, in order to preserve semantic fidelity during the low-rank projection process. To achieve this, contrastive learning [33] is applied to representations in this space. Specifically, Magical seeks to establish a clear boundary between samples with different semantics in the semantic space, and contrastive learning is a well-established approach for this purpose [18, 34]. For the expert–lay language dataset $\mathcal { D } = \{ ( x _ { o } ^ { ( 1 ) } , x _ { s } ^ { ( 1 ) } ) , \cdot \cdot \cdot , ( x _ { o } ^ { ( N ) } , \bar { x } _ { s } ^ { ( N ) } ) \}$ , Magical treats $x _ { s } ^ { ( i ) }$ as the positive sample for $\bar { x } _ { o } ^ { ( i ) }$ , and $x _ { s } ^ { ( j ) }$ $( j \neq i )$ as a negative sample. Contrastive learning aligns the representations by minimizing the distance between $\boldsymbol { x } ^ { ( i ) }$ and $x _ { + } ^ { ( i ) }$ , while maximizing the distance between $\boldsymbol { x } ^ { ( i ) }$ and $\boldsymbol { x } _ { - } ^ { ( i ) }$ . Magical denotes the set of positive samples for $x$ as $\chi ^ { + }$ , and the set of negative samples as $\chi ^ { - }$ , then the training objective can be formally defined as:

$$
\mathcal { L } _ { c o n t r a } ( x , \chi ^ { + } , \chi ^ { - } ) = - \log \frac { \sum _ { x ^ { \prime } \in \chi ^ { + } } \exp ( s i m ( x , x ^ { ' } / \tau ) } { \sum _ { x ^ { \prime } \in ( \chi ^ { + } , \chi ^ { - } ) } \exp ( s i m ( x , x ^ { ' } ) / \tau ) } .
$$

where $s i m ( \cdot )$ refers to cosine similarity between representations, and $\tau$ is the temperature.

Regarding implementation details, since Magical receives only expert language as input in the MLLG task, we construct a cached key dictionary to leverage lay language as contrastive targets. Specifically, during each training iteration, we use the matrix $A$ retained from the previous iteration to encode the lay language into representations, which are then stored as a key dictionary and cached for use in the current iteration’s Semantic Contrastive Learning.

# 3.3 Layperson-tailored Adaptation on $B$

Router-Controlled vs. Switch-Controlled. Magical explores two mechanisms for branch control variable $\alpha _ { i }$ in Eq. 2 to aggregate matrices $B$ : Router-Controlled Selection and Switch-Controlled Selection. In this research, Magical defines them as follows:

• Router-Controlled Selection: Router-Controlled Selection defines $\alpha$ as a continuous probability distribution, leveraging a Soft Selection mechamatrices. Specifically, this can be formulated as ate the performance of mult. Typically, multiple matrices e $B$ $\textstyle \sum _ { i = 1 } ^ { N } \alpha _ { i } = 1$ $B$

• Switch-Controlled Selection: Switch-Controlled Selection defines $\alpha$ as a one-hot vector, employing a Hard Selection mechanism to choose a specific branch. Specifically, this entails that $\alpha _ { i } = 1$ while $\alpha _ { j } = 0$ for all $i \neq j$ . In this setting, the LLM typically does not autonomously identify the task. Only a single matrix $B$ is activated, which reduces interference from other $B$ matrices.

Recommendation-guided Switch. Unlike existing mainstream approaches [28, 35, 36] that employ Router-Controlled Selection to enable LoRA for multi-task learning, Magical adopts SwitchControlled Selection for MLLG task to mitigate the interference caused by the heterogeneity of multi-source lay language dataset. This design is motivated by the observation that, in typical multitask learning frameworks, the differences between tasks are often easily distinguishable, allowing simple prefix prompts [37, 38] and the in-context learning ability [39] of LLMs to effectively combine multiple $B$ matrices. However, in the heterogeneous data setting of the MLLG task, such simple prompts become ineffective. This is because overly simplistic instructions fail to comprehensively articulate the target lay-style, and demonstrations [40] may significantly increase sequence length, thereby raising the risk of lost-in-the-middle [41]. In subsequent experiments, we validated the dilemma faced by Router-Controlled Selection in the MLLG task and demonstrated the rationality of Switch-Controlled Selection.

Table 2: Performance comparison of Prompt, various LoRA variants, and Magical across three backbone LLMs on three MLLG datasets. All evaluation metrics are defined such that higher values indicate better performance $( \uparrow )$ . The best results are highlighted in bold, while the second-best results are underlined. The Impro $( \% )$ indicates the relative improvement of Magical over the second-best performance.   
Due to the limitations of LLMs in autonomously selecting appropriate lay-style, Magical adopts a divide-and-conquer principle [23] by employing an external Recommendation Agent to handle lay-style selection. It further introduces an open Interface to bridge the Switch mechanism with the Recommendation Agent, enabling dynamic switching to the most suitable matrix $B$ for the target lay-style generation. The core insight of Magical lies in avoiding the excessive accumulation of redundant optimization objectives within a single low-rank subspace, which would otherwise compromise the quality of lay language generation.
