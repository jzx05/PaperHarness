# 4 Predictive Task-aware Self-supervised Learning

## Figure caption (what the figure must convey)

Figure 2: Construction of task vectors from relational schema. From schema graph, we derive a schema traversal graph, where edges represent valid join keys. For each reachable table $R$ in $k$ -hop from the source node $v$, we apply a set function $S$ to the set of next-window values $\mathbf { \Sigma } _ { R } ^ { k } \mathbf { X } _ { v } ^ { ( t _ { v } , t _ { v } + \Delta t ] }$ reachable via the traversal path, where only paths contributing to the prediction task are retained. The task vector concatenates outputs from these set functions. A null indicator (purple cell) is activated when all other entries are absent (i.e., zero-valued).

## Method section

# 4 Predictive Task-aware Self-supervised Learning

In this section, we would like to shed light on the downstream label generation process, then propose our SSL method, namely Task Vector Estimation (TVE), based on the label generation insights. Finally, we establish the benefits of this SSL objective over other methods from an informationtheoretic perspective.

Figure 2: Construction of task vectors from relational schema. From schema graph, we derive a schema traversal graph, where edges represent valid join keys. For each reachable table $R$ in $k$ -hop from the source node reachable via the trave $v$ , we apply a set function al path, where only paths $S$ to the set of next-window values ntributing to the prediction task are $\mathbf { \Sigma } _ { R } ^ { k } \mathbf { X } _ { v } ^ { ( t _ { v } , t _ { v } + \Delta t ] }$ task vector concatenates outputs from these set functions. A null indicator (purple cell) is activated when all other entries are absent (i.e., zero-valued).

# 4.1 Label Generation Process as a Set Function

Given the nature of labels defined in the training table introduced in Section 2, we make the following observations regarding label generation process. First, the training process is entity-centric—where we aim to perform predictive modeling for entities in the root table. Second, downstream tasks span across multiple tables in the RDB, and are conditioned on a set of nodes connected to the root table. Third, because the root table is often a dimension table, assigning a cutoff timestamp $t _ { v }$ requires joining it with fact tables. For example, tasks related to the customer table are timestamped via interactions with the review table, which is one hop away in the schema graph as shown in Fig. 2.

The set of next-window values depends not only on temporality, but also the schema graph structure and SQL logics. For example, predicting the number of reviews a customer will submit in the next window requires a one-hop join between the customer and review tables, with the COUNT aggregation. Likewise, computing the average price of products reviewed by a customer in that same window involves a two-hop join spanning customer, review, and product, coupled with the AVERAGE aggregation. For the sake of simplicity, assume we only consider the $k$ -hop neighbors with the same entity-type, given an entity $v$ and the timestamp $t$ , its label $y _ { v } ^ { ( t ) }$ is the output of a set function $l$ defined over the features of its set of $k$ -hop neighbors $\mathbf { X } _ { v } ^ { ( t + 1 ) }$ in the next timestamp $t + 1$ :

$$
y _ { v } ^ { ( t ) } = l ( \mathbf { X } _ { v } ^ { ( t + 1 ) } ) , \quad \mathbf { X } _ { v } ^ { ( t + 1 ) } = \big \{ f \nu ( u ) \ | \ u \in \mathcal { N } _ { k } ^ { ( t + 1 ) } ( v ) \big \} .
$$

The formal definition of Eq. 3, where we additionally differentiate sets of neighbors conditioned based on their entity type $R$ , is included in Appendix B. Importantly, the traversal graph permits self-joins, e.g., joining entries in review by both customer_id and product_id. When the labeling function $\it l$ is an identity function and sets contain a single element, Eq. 3 reduces to standard cell prediction, as often studied in Tabular Deep Learning [9, 27, 47, 49, 55].

# 4.2 Task Vector Estimation

As demonstrated in Section 4.1, there are three key factors governing the label generation process: schema graphs, temporal dependencies, and SQL logics. While these three factors can complicate possible tasks, all tasks depend on $\mathbf { \Sigma } _ { R } ^ { k } \mathbf { X } _ { v } ^ { ( \bar { t } _ { v } , t _ { v } + \Delta \bar { t } ] }$ , which are represented by all pos

Figure 3: Markov Chain of Labels.

sible rows, possibly with different entity types $R$ , that are $k$ -hop from the root tables and associated with the next-window period $( t _ { v } , t _ { v } + \Delta t ]$ .

TVE’s goal is to model task heterogeneity via estimating statistics representing $\mathbf { \Sigma } _ { R } ^ { k } \mathbf { X } _ { v } ^ { ( t _ { v } , t _ { v } + \Delta t ] }$ . Generally, let $\mathbf { Y }$ represent a next-window set of values (e.g. $\mathbf { \Lambda } _ { R } ^ { k } \mathbf { X } _ { v } ^ { ( t _ { v } , t _ { v } + \Delta t ] } )$ . Our goal is to capture the distributional properties of $\mathbf { Y }$ , parameterized by $\Theta$ , as illustrated in Fig. 3. Here, $T ( \mathbf { Y } )$ denotes a sufficient statistic of $\mathbf { Y }$ for $\Theta$ . If the latent representation fully captures $T ( \mathbf { Y } )$ during pre-training, then the latent representation has all information regarding $\mathbf { Y }$ for $\Theta$ [20]. Finally, the downstream labels $l ( \mathbf { Y } )$ depend on $\mathbf { Y }$ as illustrated in Fig. 3 and formally defined in Section 4.1. Thus, pre-training model to estimate $T ( \mathbf { Y } )$ yields a task-aware knowledge for downstream tasks.

TVE consists of two steps:

1. Generate a pre-training table by performing a CROSS JOIN between entity rows and candidate timestamps, then filtering out timestamps prior to the entity’s first fact entry (e.g., first review). 2. Attach pretext labels by computing normalized set-level statistics $S$ (mean, count, etc.) per column across all reachable kRX(tv,tv+∆t]v , using SQL aggregation.

Regarding the first step, the intuition is that non-events entries are also important for downstream tasks such as churn prediction. The second step is illustrated in Fig. 2. Specifically, given a relational schema graph, we construct a schema traversal graph based on joinability between two tables via PK or FK, in which edges denote which key is used for joining. Paths in this graph possess semantic meanings. Given a customer, we can find the set of next-window reviews made by the customer S( 1review $S ( \operatorname { \rho } _ { \operatorname { r e v i e w } } 1 _ { \operatorname { W } } \mathbf { X } _ { v } ^ { ( t _ { v } , t _ { v } + \Delta t ] } )$ , the set of next-window products $S ( _ { \mathrm { p r o d u c t } } ^ { \mathrm { ~ 2 ~ } } \mathbf { X } _ { v } ^ { ( t _ { v } , t _ { v } + \Delta t \mathrm { ] } } )$ , the set of reviews for all products made by the customer $S \big ( \boldsymbol { \mathbf { \rho } } _ { \mathrm { r e v i e w \_ 1 } } 2 \mathbf { X } _ { v } ^ { ( t _ { v } , t _ { v } + \Delta t \big ) } \big )$ , and the set of reviews made by other customers for next-window products that the customer reviewed $S ( \boldsymbol { \mathbf { \rho } } _ { \mathbf { r e v i e w - 2 } } 2 ^ { 2 } \mathbf { X } _ { v } ^ { ( t _ { v } , t _ { v } + \Delta t ] } )$ . Importantly, the extracted set must be causal, which means that the joined entries in the next hop must have the timestamp less than or equal to that of the entries in the previous hop. Then, we aggregate values in sets by simple SQL aggregators to get predictive pretext tasks. Note that we adopt the simple statistic $S ( \mathbf { Y } )$ for computational efficiency, while approximating $T ( \mathbf { Y } )$ is challenging. For further discussion regarding the sufficiency of simple statistics and future works on designing better approximations of sufficient statistics, please kindly refer to Appendix D. Our proposed task vector construction operates similarly to Breadth First Search, and tasks extracted from a schema path is concatenated to the final task vector, leading to a variable-length task vector depending on the traversal paths. The task vector summarizes statistics for every column of tables reachable within $k$ -hops of the root table in the schema traversal graph, estimating this vector ensures that no column is prematurely excluded during pre-training. It is an important design choice because downstream tasks may depend on any columns of any table. Optionally, the vector can be compressed via dimensionality reduction techniques such as PCA [8] or MCA [1]. The pre-training loss is the Scaled Cosine Error [31]:

$$
\mathcal { L } _ { \mathrm { S C E } } = \frac { 1 } { \left| T _ { \mathrm { t r a i n } } \right| } \sum _ { v \in T _ { \mathrm { t r a i n } } } \left( 1 - \frac { \hat { y } _ { v } ^ { T } y _ { v } } { \left| \left| \hat { y } _ { v } \right| \right| \cdot \left| \left| y _ { v } \right| \right| } \right) ^ { \alpha } , \quad \alpha \ge 1 ,
$$

where $y _ { v }$ is the ground-truth task vector, $\hat { y } _ { v }$ is the estimation of $y _ { v }$ , and $\alpha$ is a scaling factor. Additionally, to account for the potential imbalance due to null task vectors outnumbering others—we reweight each group’s contribution to the loss inversely proportional to its relative frequency.

Optionally, to mitigate the potential loss of input-specific information during pre-training, we extend our objective beyond the TVE loss (Eq. 4) by combining a traditional self-supervised loss:

$$
\begin{array} { r } { \mathcal { L } = \mathcal { L } _ { \mathrm { T V E } } + \beta \mathcal { L } _ { \mathrm { S S L } } , } \end{array}
$$

where $\beta$ is a balancing coefficient, and ${ \mathcal { L } } _ { \mathrm { S S L } }$ denotes a standard self-supervised loss—either a reconstruction objective or a contrastive loss. This formulation encourages the model to retain both predictive information (captured via task vectors) and general input features.

# 4.3 Theoretical Evidence of Task Vector Estimation

In this section, we would like to characterize relationship between the latent representation of a pre-trained model and downstream tasks, and then we justify our design choice which can be proved to contain more task-relevant information than vanilla SSL methods.

Task heterogeneity introduces a unique challenge: how to design a predictive task-aware SSL method for pre-training so that the model can generalize across a combinatorially large set of potential downstream tasks? Each task is conditioned on different column subsets of kRX(tv,tv+∆t]v , and these tasks may or may not be correlated. This raises a natural question: how much task-relevant information must a latent representation encode to fully capture the entire set of tasks?

Remark 4.1. Suppose we have a set of tasks whose labels are denoted by $\mathbf { y _ { 1 } } , \mathbf { y _ { 2 } } , \cdots , \mathbf { y _ { n } }$ . The lower bound of latent coding length $L$ is:

$$
L \geq H ( \mathbf { y _ { 1 } } , \mathbf { y _ { 2 } } , \cdots , \mathbf { y _ { n } } ) = \left[ \sum _ { i = 1 } ^ { n } H ( \mathbf { y _ { i } } ) \right] - T C ( \mathbf { y _ { 1 } } , \mathbf { y _ { 2 } } , \cdots , \mathbf { y _ { n } } ) ,
$$

where $H ( \mathbf { y } _ { i } )$ is the entropy of $\mathbf { y _ { i } }$ and $T C ( \bf y _ { 1 } , \bf y _ { 2 } , \cdot \cdot \cdot \delta , \bf y _ { n } )$ is total correlation of all tasks. Additionally, $T C ( \mathbf { y _ { 1 } } , \mathbf { y _ { 2 } } , \cdot \cdot \cdot , \mathbf { y _ { n } } ) \geq 0$ effectively becomes zero once all tasks are independent.

The lower-bound of code length is covered in [20], and the relationship between joint entropy and total correlation is studied in [54]. Remark 4.1 underscores an important property of any generalizable latent representation: the more uncorrelated tasks to support, the longer the required latent code.

Some tasks may degrade model performance. For example, if spending behavior is independent of gender, then training on gender-conditioned spending prediction tasks introduces noise. By the Data Processing Inequality, information can only decrease or remain the same through processing:

Remark 4.2. Given the Markov chain $\mathbf { y } \to \mathbf { x } \to \mathbf { x } ^ { \prime }$ where y is label, x is original data, and $\mathbf { x } ^ { \prime }$ is the filtered data, then $I ( \mathbf { y } ; \mathbf { x } ) \ge I ( \mathbf { y } ; \mathbf { x } ^ { \prime } )$ by Data Processing Inequality.

Next, we provide an information-theoretic justification for TVE. Specifically, we would like to characterize how guiding models toward a predictive task-aware objective can benefit downstream tasks compared with vanilla contrastive separation or mask reconstruction from input data only.

Let $\mathbf { x }$ denote input features, $\mathbf { t }$ be a random variable representing side-channel information (which includes task vector proposed in Section 4.2), and y denote downstream labels. Let $\mathbf { z } _ { 1 }$ be a latent representation learned from both $\mathbf { x }$ and $\mathbf { t }$ , and $\mathbf { z } _ { 2 }$ be learned from x alone.

Prior literature [22] defines sufficiency of representation $\mathbf { z _ { 2 } }$ of $\mathbf { x }$ for y, in which $\mathbf { z _ { 2 } }$ must be as predictive as $\mathbf { x }$ to predict y. Similarly, we can define a condition for a sufficient representation of inputs and side channels for a downstream task.

Definition 4.1 (Sufficient representation given inputs and side-channel information). A representation $\mathbf { z _ { 1 } }$ is sufficient for predicting y given input features x with side-channel information t if and only if $I ( \mathbf { x t } ; \mathbf { y } \mid \mathbf { z _ { 1 } } ) = 0$ .

We can prove that a representation of $\mathbf { x }$ with additional knowledge of $\mathbf { t }$ shares as least as much information with the downstream task than that of $\mathbf { x }$ without t does (see proof in Appendix A.1).

Theorem 4.1. Let x, t, y be random variables with joint distribution $p ( \mathbf { x } , \mathbf { t } , \mathbf { y } )$ . Assume that $\mathbf { z _ { 1 } }$ is sufficient representation of x with side-channel information t for y, and $\mathbf { z _ { 2 } }$ is sufficient representation of x for y. Then mutual information between $\mathbf { z _ { 1 } }$ and y is at least as much as that between $\mathbf { z _ { 2 } }$ and y:

$$
I ( \mathbf { z _ { 1 } } ; \mathbf { y } ) \ge I ( \mathbf { z _ { 2 } } ; \mathbf { y } ) .
$$

The theorem justifies the construction of the task vector, introduced in Section 4.2. In other words, whenever side-channel signals actually carry extra task-relevant cues, using them in pre-training can equip the model with task-aware representations. The task vector is task-relevant, as it serves as the proxy representation of a set of values that are used during label generation process (as demonstrated in Eq. 3), thus improving fine-tuning. In contrast, standard SSL learns noise-invariant embeddings and only later fits a direct input–label mapping in the fine-tuning stage, without ever modeling the underlying set distribution in the pre-training stage.
