# 3 The Framework of SRA-CL

## Figure caption (what the figure must convey)

Figure 2: Overview of the proposed SRA-CL Framework.

## Method section

# 3 The Framework of SRA-CL

In this section, we provide a detailed introduction to SRA-CL, which is shown in Figure 2. SRA-CL integrates inter-user contrastive learning via user semantic retrieval and intra-user contrastive learning via item semantic retrieval. To further enhance the framework, we introduce a learnable sample synthesizer that optimizes the contrastive sample generation process during model training.

# 3.1 Inter-User Contrastive Learning via User Semantic Retrieval

SRA-CL employs semantic retrieval to generate reliable supervision signals for inter-user contrastive learning. Leveraging the advanced reasoning capabilities of LLMs, we first derive a comprehensive representation of user preferences, which are then encoded as semantic embeddings. Based on the similarity of these embeddings, we introduce a semantic-based retrieval mechanism to construct a candidate sample pool. Subsequently, a learnable contrastive sample synthesis method is employed to generate effective contrastive pairs.

User Preference Understanding with LLMs. Textual data (e.g., product categories, brands, and descriptions) plays a pivotal role in recommender systems by encoding rich semantic signals that reflect user preferences. Given user $u$ ’s interaction sequence $\mathcal { S } _ { u }$ , we extract textual attributes for each item in chronological order, preserving both content and sequential context. These features are structured into a prompt $\mathcal { P } _ { u }$ , where item attributes and their order explicitly guide the LLM in inferring user preferences $\mathcal { A } _ { u } = \mathrm { L L M } ( \mathcal { P } _ { u } )$ . The prompt template is detailed in Figure 6.

Next, we employ a pretrained text embedding model $\mathcal { M }$ to extract and convert the semantic information contained in the textual responses of LLMs into embeddings, which is formatted as:

$$
\tilde { \mathbf { h } } _ { u } = \mathcal { M } ( \mathcal { A } _ { u } ) ,
$$

where $\tilde { \mathbf { h } } _ { u } \in \mathbb { R } ^ { \tilde { d } }$ represents the semantic embedding of user preferences and $\tilde { d }$ is the embedding size of the text embedding model $\mathcal { M }$ . Specifically, $\mathcal { M }$ indicates SimCSE-RoBERTa [8] in this paper due to its open-source availability and excellent sentence semantic extraction capabilities. The generated semantic embeddings are cached and remain fixed throughout the whole training process.

Semantic-based User Retrieval. Once the semantic embeddings of user sequences are obtained, similar users can be retrieved based on semantic similarity. For a given user sequence $\mathcal { S } _ { u }$ , we calculate the cosine similarity between its semantic embedding $\tilde { \mathbf { h } } _ { u }$ and the semantic embeddings of other users. Users are then ranked in descending order according to the computed semantic similarity. The top $k$ users are retrieved to construct the homogeneous user pool for user $u$ , denoted as $\mathcal { N } _ { u }$ .

$$
{ \mathcal { N } } _ { u } = \{ u ^ { \prime } \in { \mathcal { U } } \setminus \{ u \} \ | \ \mathrm { r a n k } ( \mathrm { c o s i n e \_ s i m i l a r i t y } ( \tilde { \mathbf { h } } _ { u } , \tilde { \mathbf { h } } _ { u ^ { \prime } } ) ) \leq k \} ,
$$

where $\boldsymbol { \mathcal { U } } \setminus \{ \boldsymbol { u } \}$ denotes the set of all users except $u$

Learnable Contrastive Sample Synthesis. Sole reliance on hard rules, such as selecting a user from the current user’s dedicated candidate pool as the positive sample, often yields suboptimal solutions (as shown in Table 2). To enhance contrastive sample construction, we introduce a learnable sample synthesizer that optimizes the contrastive sample generation process during model training. Specifically, we first map the semantic representations of user sequences through a learnable adapter. Then, in the mapped space, we employ an attention mechanism, where the current user serves as a query to compute the probability $p _ { u , u ^ { \prime } }$ that each candidate user $u ^ { \prime } \in \mathcal { N } _ { u }$ is suitable as the positive sample for the current user $u$ . This process is formulated as:

$$
\begin{array} { r l } & { w _ { u , u ^ { \prime } } = \mathrm { L e a k y R e L U } ( \mathbf { a } ^ { \top } [ \mathbf { W } \tilde { \mathbf { h } } _ { u } \lVert \mathbf { W } \tilde { \mathbf { h } } _ { u ^ { \prime } } ] ) , } \\ & { p _ { u , u ^ { \prime } } = \mathrm { s o f t m a x } _ { u ^ { \prime } } ( w _ { u , u ^ { \prime } } ) = \frac { \exp ( w _ { u , u ^ { \prime } } ) } { \sum _ { u _ { k } \in \mathcal { N } _ { u } } \exp ( w _ { u , u _ { k } } ) } , } \end{array}
$$

where $\mathbf { W } \in \mathbb { R } ^ { d \times \tilde { d } }$ is a learnable weight matrix, and $\parallel$ denotes the concatenation operation. $\mathbf { a } \in \mathbb { R } ^ { 2 d }$ represents a single-layer neural network used to generate the attention score, with the LeakyReLU activation function adopted [29]. The softmax function is employed to transform the coefficients into probabilities. Based on this, we generate the composite positive contrastive sample $\mathbf { h } _ { u } ^ { + }$ for $\mathbf { h } _ { u }$ by:

$$
\mathbf { h } _ { u } ^ { + } = \sum _ { u ^ { \prime } \in \mathcal { N } _ { u } } p _ { u , u ^ { \prime } } \mathbf { h } _ { u ^ { \prime } } ,
$$

where $\mathbf { h } _ { u ^ { \prime } } \in \mathbb { R } ^ { d }$ is the recommendation model’s output sequence representation for $u ^ { \prime }$ , as defined in Equation (2). This operation enables a fine-grained learnable selection of contrastive samples.

Inter-User Contrastive Loss. For each user $u$ , $\mathbf { h } _ { u }$ is the sequence representation obtained from the recommendation model. The synthetic representation $\mathbf { h } _ { u } ^ { + }$ is regarded as the positive sample for $\mathbf { h } _ { u }$ , while the remaining $N - 1$ synthetic representations within the same batch are treated as negative samples for $\mathbf { h } _ { u }$ , where $N$ is the batch size. We compute the inter-user contrastive loss ${ \mathcal { L } } _ { \mathrm { C S } }$ as follows:

$$
\mathcal { L } _ { \mathrm { C S } } = - \log \frac { \exp \left( \mathbf { h } _ { u } \cdot \mathbf { h } _ { u } ^ { + } \right) } { \exp \left( \mathbf { h } _ { u } \cdot \mathbf { h } _ { u } ^ { + } \right) + \sum _ { \mathbf { h } _ { u } ^ { - } \in \mathbf { H } _ { u } ^ { - } } \exp \left( \mathbf { h } _ { u } \cdot \mathbf { h } _ { u } ^ { - } \right) } ,
$$

where (·) represents the inner product operation, $\mathbf { H } _ { u } ^ { - }$ denotes the set of negative samples for $\mathbf { h } _ { u }$

# 3.2 Intra-User Contrastive Learning via Item Semantic Retrieval

For intra-user contrastive learning, most existing methods apply predefined random perturbations to the original sequence to generate augmented views, which are treated as a pair of positive samples [34, 24]. A significant limitation of them is the introduction of considerable uncertainty in the semantic similarity between positive samples. This substantial variation in user sequence semantics among positive samples undermines the reliability of the contrastive learning process. To address this issue, we leverage a comprehensive understanding of both the semantic information of the item itself and the typical contexts in which the item appears. Based on this understanding, we replace certain items in the sequence with similar ones, resulting in semantic-consistent positive samples.

Item Understanding with LLMs. To enhance the LLM’s comprehension of items, we provide two types of input information: (1) textual attributes of the item, including category, brand, and description, which supply fundamental information and enable the LLM to perform a coarse-grained assessment of item similarity; and (2) user sequences containing the given item. By analyzing the typical contexts in which an item appears, the LLM can infer the characteristics of its potential audience. This methodology facilitates more accurate evaluations of the relationships between items in the context of sequential recommendation. Given the token limit for LLM input, we have constrained the maximum number of item-related sequences in the prompt to 10, leaving the exploration of this value for future research. Next, these two types of information for item $v$ are integrated into a structured prompt $\mathcal { P } _ { v }$ , which is processed by the language model to generate the item summary $\mathcal { A } _ { v } = \mathrm { L L M } ( \mathcal { P } _ { v } )$ . The detailed prompt template is illustrated in Figure 6. Then, the pretrained text embedding model $\mathcal { M }$ is used to convert the textual responses of LLMs into embeddings: $\tilde { \mathbf { e } } _ { v } = \mathcal { M } ( \mathcal { A } _ { v } )$ .

Semantic-based Item Retrieval. Similar to user retrieval, we compute the cosine similarity between the semantic embedding of an item and those of other items. Next, Top- $k$ most semantically relevant items for item $v$ are retrieved, which is formulated as:

$$
\mathcal { N } _ { v } = \{ v ^ { \prime } \in \mathcal { V } \setminus \{ v \} \mid \mathrm { r a n k } ( \mathrm { c o s i n e \_ s i m i l a r i t y } ( \tilde { \mathbf { e } } _ { v } , \tilde { \mathbf { e } } _ { v ^ { \prime } } ) ) \leq k \} ,
$$

Contrastive Sample Selection. For intra-user contrastive learning, generating two semanticconsistent augmented views of the same user sequence is crucial. Here, we employ a semantic-based item substitution approach. Specifically, for each sequence $\mathcal { S } _ { u }$ , we randomly select $20 \%$ of the items. For each selected item $v$ , we substitute it with a semantically similar item sampled from its candidate pool $\mathcal { N } _ { v }$ . This operation yields an augmented sequence $ { \boldsymbol { S } } _ { u } ^ { \prime }$ derived from the original $\mathcal { S } _ { u }$ . By repeating this process, we obtain two augmented views, denoted as $ { \boldsymbol { S } } _ { u } ^ { \prime }$ and $ { \boldsymbol { S } } _ { u } ^ { \prime \prime }$ , which form a positive sample pair. Critically, the substitution is not entirely random but is guided by semantic similarity, which accounts for both item attribute similarity and contextual relevance in the recommendation scenario. This reduces uncertainty and enhances semantic consistency between augmented views.

Our preliminary experiments also explored the use of learnable synthesizers (analogous to intercontrastive learning approaches) for generating substitute items, yet yielded no measurable performance improvements (shown in Table 4). This can be attributed to the inherently higher interpretability and quantifiability of item semantics relative to user preferences. Therefore, directly identifying appropriate substitutes from semantically similar candidate pools is simpler and more reliable compared to matching users with analogous preference patterns. A more detailed analysis is provided in Appendix C.1.

Intra-User Contrastive Loss. For the two augmented sequences $ { \boldsymbol { S } } _ { u } ^ { \prime }$ and $ { \boldsymbol { S } } _ {  { \boldsymbol { u } } } ^ { \prime \prime }$ , we obtain their hidden vectors $\mathbf { h } _ { u } ^ { \prime }$ and $\mathbf { h } _ { u } ^ { \prime \prime }$ using the sequence encoder defined in Equation (2). Then the intra-user contrastive loss can be calculated as:

$$
\mathcal { L } _ { \mathrm { I S } } = - \log \frac { \exp \left( \mathbf { h } _ { u } ^ { \prime } \cdot \mathbf { h } _ { u } ^ { \prime \prime } \right) } { \exp \left( \mathbf { h } _ { u } ^ { \prime } \cdot \mathbf { h } _ { u } ^ { \prime \prime } \right) + \sum _ { \mathbf { h } _ { u } ^ { \mathrm { n e g } } \in \mathbf { H } _ { u } ^ { \mathrm { n e g } } } \exp \left( \mathbf { h } _ { u } ^ { \prime } \cdot \mathbf { h } _ { u } ^ { \mathrm { n e g } } \right) }
$$

In a batch with a size of $N$ , we have $2 N$ augmented sequences. Among these, $\mathbf { h } _ { u } ^ { \prime }$ and $\mathbf { h } _ { u } ^ { \prime \prime }$ are positive samples of each other and are interchangeable. The remaining $2 ( N - 1 )$ samples excluding $\mathbf { h } _ { u } ^ { \prime }$ and $\mathbf { h } _ { u } ^ { \prime \prime }$ are considered negative samples $\mathbf { H } _ { u } ^ { \mathrm { n e g } }$ .

# Algorithm 1 Training for SRA-CL

Require: Training data $\{ S _ { u } \}$ for all $u \in \mathcal { U }$ ; hyperparameters $\alpha$ , $\beta$ , $k$

1: Obtain user semantic embeddings $\{ \tilde { \mathbf { h } } _ { u } \}$ for all $u \in \mathcal { U }$ ; obtain item semantic embeddings $\{ \tilde { \bf e } _ { v } \}$   
for all $v \in \mathcal V$ .   
2: Freeze the embeddings $\{ \tilde { \mathbf { h } } _ { u } \}$ and $\{ \tilde { \bf e } _ { v } \}$ , and initialize the model parameters.   
3: for each iteration do   
4: Compute $\mathbf { h } _ { u }$ using Equation (2).   
5: Calculate $\hat { \mathbf { y } } = \operatorname { s o f t m a x } ( \mathbf { h } _ { u } \mathbf { M } ^ { \mathrm { T } } )$ .   
6: Compute $\mathcal { L } _ { \mathrm { R e c } }$ using Equation (3).   
7: Retrieve $\mathcal { N } _ { u }$ for each $u \in \mathcal { U }$ using Equation (5).   
8: Synthesize $\mathbf { h } _ { u } ^ { + }$ for each $u$ using Equations (6), (7), and (8).   
9: Compute ${ \mathcal { L } } _ { \mathrm { C S } }$ using Equation (9).   
10: Retrieve $\mathcal { N } _ { v }$ for each $v \in \mathcal V$ using Equation (10).   
11: Generate $ { \boldsymbol { S } } _ { u } ^ { \prime }$ and $ { \boldsymbol { S } } _ { u } ^ { \prime \prime }$ , along with the corresponding $\mathbf { h } _ { u } ^ { \prime }$ and $\mathbf { h } _ { u } ^ { \prime \prime }$ .   
12: Compute ${ \mathcal { L } } _ { \mathrm { I S } }$ using Equation (11).   
13: Calculate the total loss $\mathcal { L } = \mathcal { L } _ { \mathrm { R e c } } + \alpha \mathcal { L } _ { \mathrm { C S } } + \beta \mathcal { L } _ { \mathrm { I S } }$ .   
14: Update the model parameters using the gradient of $\mathcal { L }$ .
