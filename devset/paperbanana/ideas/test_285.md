# 3 Method

## Figure caption (what the figure must convey)

Figure 2: Pipeline of Vgent, a novel framework for long-context video understanding in the proposed graph-based retrieval-reasoning-augmented generation paradigm. It consists of four key stages: (1) Offline video graph construction (Section 3.1): Builds a video graph by extracting knowledge from long videos. (2) Graph-based retrieval (Section 3.2): Retrieves relevant clips based on keywords extracted from the user query. (3) Structured reasoning (Section 3.3): Refines clips using structured queries and aggregates information. (4) Multimodal augmented generation (Section 3.4): Combines refined clips and reasoning results to generate the final response.

## Method section

# 3 Method

We introduce a novel, training-free framework, Vgent, for long-context video understanding. Unlike conventional Retrieval-Augmented Generation (RAG), our pipeline proposes a graph-based retrieval-reasoning-augmented generation paradigm, specifically designed to address complex video scenarios with improved contextual comprehension and structured reasoning. As illustrated in Figure 2, our proposed pipeline contains four stages: (1) Offline video graph construction (Section 3.1): Builds a video graph offline by extracting knowledge from long videos. (2) Graph-based retrieval (Section 3.2): Retrieves relevant video clips from graph based on the user query. (3) Structured Reasoning (Section 3.3): Refines the retrieved clips using structured queries and aggregates information across the filtered clips. (4) Multimodal Augmented Generation (Section 3.4): Combines refined clips and intermediate reasoning results to generate the final response.

Figure 2: Pipeline of Vgent, a novel framework for long-context video understanding in the proposed graph-based retrieval-reasoning-augmented generation paradigm. It consists of four key stages: (1) Offline video graph construction (Section 3.1): Builds a video graph by extracting knowledge from long videos. (2) Graph-based retrieval (Section 3.2): Retrieves relevant clips based on keywords extracted from the user query. (3) Structured reasoning (Section 3.3): Refines clips using structured queries and aggregates information. (4) Multimodal augmented generation (Section 3.4): Combines refined clips and reasoning results to generate the final response.

# 3.1 Video Graph Construction

To better capture the complex relationships and dependencies in long-context videos, we propose a graph-based representation to store video content and enhance semantic connections. Specifically, given a video $V$ with $F$ frames, we first partition it into a sequence of short video clips $\{ V _ { 1 } , V _ { 2 } , \dotsc , V _ { \lceil \frac { F } { K } \rceil } \}$ , where each video clip $V _ { i }$ consists of $K$ frames. We then dynamically construct the graph by a series of structured steps, as detailed below.

Visual Entity Extraction. For each video clip, we leverage the LVLM to extract the key semantic entities (i.e., the primary subjects, actions, or scenes) from both the spoken content (subtitles) $C _ { i }$ and video clip $V _ { i }$ .

$$
\{ ( e _ { 1 } ^ { i } , t _ { 1 } ^ { i } ) , ( e _ { 2 } ^ { i } , t _ { 2 } ^ { i } ) , \ldots \}  \mathtt { L V L M } ( C _ { i } , V _ { i } ) ,
$$

where the set of entity is denoted as $E _ { i } = \{ e _ { i } ^ { 1 } , e _ { i } ^ { 2 } , . . . \}$ and its corresponding description set is denoted as $T _ { i } = \{ t _ { i } ^ { 1 } , t _ { i } ^ { 2 } , . . . \}$ . In this step, the LVLM captures subjects, actions, and scene dynamics, seamlessly linking visual entities with spoken content to extract meaningful knowledge. Please refer to Appendix B.1 for illustrative examples.

Graph Construction. Based on extracted information, we construct a video knowledge graph $\mathcal { G } = ( \nu , \mathcal { E } )$ , where $\nu$ denotes the nodes set representing video clips, and edges in $\mathcal { E }$ represents the connectivity between nodes. Additionally, we define a global set of unique prototype entities $\mathcal { U } = \{ u \in E _ { i } , \dot { i } = 1 , \dots , \lceil \frac { F } { K } \rceil \}$ that spans across all nodes. As more video clips are processed, we will dynamically add newly extracted unique entity $u$ to the set or link it to an existing entity. We define $t ^ { u }$ as the description of each entity $u \in \mathcal { U }$ .

Entity Merging and Node Connection. Since LVLMs process video clips independently, it is essential to identify and unify semantically equivalent entities across clips. Given a newly extracted entity-description pair $( e _ { i } ^ { j } , t _ { i } ^ { j } )$ from video clip $V _ { i }$ , we determine whether it belongs to an existing entity in the global entity set $\mathcal { U }$ . Specifically, we compute the similarity score between the textual descriptions $\bar { t } _ { j } ^ { i }$ and descriptions of entities in $\mathcal { U }$ based on their respective text embeddings. If the similarity score $> \tau$ , the entity $e _ { j } ^ { i }$ is considered semantically equivalent to an existing entity and these two are merged into a single entity representation. Otherwise, $e _ { j } ^ { i }$ is treated as a distinct entity and added to $\mathcal { U }$ . This process is formulated as follows:

$$
s ^ { * } = \operatorname* { m a x } _ { u \in \mathcal { U } } s i m ( t _ { j } ^ { i } , t ) , u ^ { * } = \arg \operatorname* { m a x } _ { u \in \mathcal { U } } s i m ( t _ { j } ^ { i } , t ^ { u } ) , e _ { j } ^ { i } \to \{ \begin{array} { l l } { u ^ { * } , } & { \mathrm { i f ~ } s ^ { * } \geq \tau } \\ { \mathcal { U }  \mathcal { U } \cup \{ e _ { j } ^ { i } \} , } & { \mathrm { o t h e r w i s e } } \end{array}  .
$$

Once entity is merged, we then build edges from the node $v _ { i }$ associated with the video clip $V _ { i }$ to all the nodes that have the same entity $u ^ { * }$ , denoted as $\mathcal { \nu } ^ { ( u ^ { * } ) }$ .

$$
\mathcal { E }  \mathcal { E } \cup \{ ( v _ { i } , v ) \mid v \in \mathcal { V } ^ { ( u ^ { * } ) } \}
$$

As new video clips are processed, the graph is dynamically updated such that nodes containing the same entity are connected, which preserves semantic relationships and contextual dependencies. This forms a structured representation that facilitates effective video retrieval in subsequent processing stages.

# 3.2 Graph-based Retrieval

Keywords Extraction. Direct retrieval based on the original query may not provide sufficient context, especially when reasoning across multiple temporal clips is required. To address this, we extract keywords from the query for effective retrieval. Specifically, we prompt the LVLM to identify key semantic elements, denoted as $\kappa$ , from the query $Q$ . The detailed prompt is provided in Appendix B.2.

Graph-based Clip Retrieval. Next, we leverage these extracted keywords for graph-based retrieval. Specifically, for each keyword $k \in \mathcal { K }$ and each entity $u \in \mathcal { U }$ , we compute a similarity score $s i m ( k , t ^ { u } )$ to determine whether the entity matches the keyword. If $s i m ( k , t ^ { u } ) > \theta$ , we include all nodes associated with entity $u$ as the target retrieval node set $\mathcal { R }$ :

$$
\mathcal { R } = \bigcup _ { u \in \mathcal { U } , k \in \mathcal { K } } \{ v \in \mathcal { V } \mid u \in \mathcal { U } ( v ) , s i m ( k , t ^ { u } ) > \theta \}
$$

After obtaining the retrieval node set $\mathcal { R }$ , we refine the results by re-ranking the nodes based on the similarity between the query’s keywords and the extracted information of each node, including entities, corresponding textual descriptions, and subtitles if available. Finally, we select the Top- $N$ nodes with the highest average similarity scores across all associated information of each video clip.

# 3.3 Structured Reasoning

Feeding all relevant clips directly into LLMs can lead to information overload, diluting the focus on key details with irrelevant content [14]. Our empirical analysis also reveals that in roughly $40 \%$ of failure cases, the correct clip is successfully retrieved, yet the model still generates incorrect responses—even though it can answer correctly when provided with that clip alone. We then introduce structured reasoning in the post-retrieval stage that refines the retrieved clips and aggregates useful information towards final generation.

Structured Query Refinement. We introduce the divide-and-conquer strategy to refine the retrieval through structured query verification. Specifically, we prompt the LVLM to generate structured subqueries, denoted as $\mathcal { Q }$ , based on the original query $Q$ and extracted keywords $\kappa$ . These subqueries focus on verifying the presence of relevant entities or quantifying their occurrences, whose answers are expected to be binary (yes/no) or numerical value. Please refer to Appendix B.3 for the detailed prompt and Figure 3 for an example of generated subqueries.

After generating the subqueries, we process the Top- $N$ retrieved video clips using the LVLM, producing either binary (yes/no) or numerical responses for each subquery. As shown in Figure 2, this structured verification systematically assesses the relevance of each clip to the original query, filtering out irrelevant clips that were wrongly retrieved based on semantic embedding similarity. Denoting 1 to yes and 0 to no in binary questions, this refined clip set $\mathcal { R } ^ { \prime }$ can be formulated as:

$$
\mathcal { R } ^ { \prime } = \{ v _ { i } \in \mathcal { R } | \exists q _ { j } \in \mathcal { Q } , f ( v _ { i } , q _ { j } ) > 0 \}
$$

where $f ( v _ { i } , q _ { j } )$ denotes the response of retrieved clip $v _ { i }$ to subquery $q _ { j }$ . We keep at most $r$ clips after refinement. This refinement step ensures that only video clips satisfying the structured queries are retained, effectively eliminating hard negatives from the initial retrieval.

Information Aggregation. As shown in Figure 2, we then let LVLM aggregate and summarize all useful information from structured queries and their corresponding results for each video clip, providing an enriched auxiliary context that enhances the final inference.

# 3.4 Multimodal Augmented Generation.

We incorporate both the intermediate reasoning results and the filtered video clips as multimodal context inputs to the LVLM for the final response. This enriched input allows the model to leverage both structured reasoning and relevant visual information, enabling it to generate a more accurate and contextually grounded final response to the original question.
