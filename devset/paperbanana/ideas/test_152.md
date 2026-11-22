# 3 Methods

## Figure caption (what the figure must convey)

Figure 1: The overview of MemSim framework and MemDaily dataset.

## Method section

# 3 Methods

# 3.1 Overview of MemSim

In order to construct reliable QAs from generated user messages, we propose a Bayesian simulator named MemSim shown in Figure 1. First, we develop the Bayesian Relation Network to model the probability distribution of users’ relevant entities and attributes, enabling the sampling of diverse hierarchical user profiles. Then, we introduce a causal mechanism to generate user messages and construct reliable QAs. We design various types of QAs for comprehensive memory evaluation, incorporating different noises to simulate real-world environments. Based on the constructed QAs and generated user messages, researchers can objectively and automatically evaluate the memory capability of LLM-based personal assistants on factual information from previous messages.

# 3.2 Bayesian Relation Network

We introduce Bayesian Relation Network (BRNet) to model the probability distribution of users’ relevant entities and attributes, where we sample hierarchical profiles to represent simulated users (see Figure 1(a)). Specifically, we define a two-level structure in BRNet, including the entity level and the attribute level. The entity level represents user-related entities, such as relevant persons, involved events, and the user itself. At the attribute level, each entity comprises several attributes, such as age, gender, and occupation. Here, BRNet actually serves as a predefined meta-user. Formally, let $\mathcal { A } ^ { 1 } , \ldots , \bar { \mathcal { A } } ^ { N }$ represent different entities, and each entity $\mathcal { A } ^ { i }$ comprises several attributes $\{ A _ { 1 } ^ { i } , A _ { 2 } ^ { i } , \ldots , A _ { N ^ { i } } ^ { i } \}$ , where $N$ is the number of entities, and $N ^ { i }$ is the number of attributes belonging to the entity $\mathcal { A } ^ { i }$ . Each attribute $A _ { j } ^ { i }$ corresponds to a random variable $X _ { j } ^ { i }$ , which can be sampled in a value space. For example, the college’s (entity $\mathcal { A } ^ { i }$ ) age (attribute $A _ { j } ^ { i } )$ ) is 28 years old (value $x _ { j } ^ { i } \sim X _ { j } ^ { i } )$ .

We denote BRNet as a directed graph $G = \langle V , E \rangle$ at the attribute level, where the vertex set $V$ includes all attributes, i.e., $V = \bigcup _ { i = 1 } ^ { N } \{ A _ { 1 } ^ { i } , A _ { 2 } ^ { i } , . . . , A _ { N ^ { i } } ^ { i } \}$ . The edge set $E$ captures all the direct causal relations among these attributes, defined as $E = \{ \langle A _ { j } ^ { i } , A _ { l } ^ { k } \rangle \mid \forall X _ { j } ^ { i } , X _ { l } ^ { k } \in \mathcal { X } , X _ { j } ^ { i }  X _ { l } ^ { k } \}$ , where $\mathcal { X } = \bigcup _ { i = 1 } ^ { N } \{ X _ { 1 } ^ { i } , X _ { 2 } ^ { i } , . . . , X _ { N ^ { i } } ^ { i } \}$ . For better demonstration, in this subsection, we simplify the subscripts of the variables in $\mathcal { X }$ as $\begin{array} { r } { 1 , 2 , . . . , \sum _ { i = 1 } ^ { N } N _ { i } } \end{array}$ . The conditional probability distribution among them can either be explicitly predefined or implicitly represented by LLM’s generation with conditional prompts. It is important to note that we assume the causal structure is loop-free, ensuring that BRNet forms a directed acyclic graph (DAG), which is typical in most scenarios [37]. Additionally, the vertices (i.e., attributes), edges (i.e., causal relations), and conditional probability distributions (i.e., prior knowledge) can be easily scaled to different scenarios.

So far, we have constructed the BRNet, where the joint probability distribution $P ( X _ { 1 } , X _ { 2 } , \ldots , X _ { | x | } )$ over all attributes can represent the user distribution in the given scenario. Then, we can sample different values of attributes on entities from BRNet to represent various user profiles. One straightforward approach is to compute the joint probability distribution and sample from it.

Assumption 1 (Local Markov Property). BRNet satisfies the local Markov property, which states that

$$
X _ { t } \perp \perp X _ { \overline { { \mathit { d e s } } } ( X _ { t } ) } | p a r ( X _ { t } ) , \forall X _ { t } \in \mathcal { X } ,
$$

where $\overline { { d e s } } ( X _ { t } )$ denotes the non-descendant set of $X _ { t }$ , par $( X _ { t } )$ denotes the parent set of $X _ { t }$ , and the notation $\cdot$ ⊥⊥ $\cdot \vert$ · indicates the variables are conditionally independent.

Because the parents of an attribute can be extended to any non-descendant attributes of it by adding a new edge if they have a direct causal relation. Given these parent attributes, other non-descendent attributes are conditionally independent of that attribute according to Pearl [38].

Theorem 1 (Factorization). The joint probability distribution of BRNet can be expressed as

$$
P ( X _ { 1 } , X _ { 2 } , . . . , X _ { | { \mathcal X } | } ) = \prod _ { X _ { t } \in { \mathcal X } } P ( X _ { t } | p a r ( X _ { t } ) ) ,
$$

where $p a r ( X _ { t } )$ denotes the set of parent attributes of $X _ { t }$ .

The proof of this theorem is provided in Appendix A.1. However, calculating the joint probability distribution and sampling from it may be impractical in our scenarios. First, the joint probability distribution is often high-dimensional, making its calculation and sampling costly. Second, some conditional probability distributions are difficult to represent in explicit forms, particularly when using LLMs for value generation through conditional prompts. To address these issues, we introduce the ancestral sampling process to obtain the values of attributes.

Assumption 2 (Conditional Sampling). In BRNet, an attribute can be sampled from the conditional probability distribution given its parent attributes. Specifically, we have

$$
\tilde { { \boldsymbol { x } } } _ { t } \sim P \left( { \boldsymbol { X } } _ { t } | p a r \left( { \boldsymbol { X } } _ { t } \right) \right) , \forall { \boldsymbol { X } } _ { t } \in \mathcal { X } ,
$$

where the conditional probability distribution can be expressed in either explicit or implicit forms.

The ancestral sampling algorithm is outlined as follows. First, we obtain the topological ordering of BRNet using Kahn’s algorithm [39]. Next, we sample all attributes according to this ordering. For top-level attributes without parents, the sampling is performed based on their marginal probability distributions. For other variables like $X _ { t }$ , we sample their values using the conditional probability distribution $\tilde { x } _ { t } \sim P \left( X _ { t } | p a r \left( X _ { t } \right) \right)$ as specified in Assumption 2. Finally, we consider each sampling result $\{ \tilde { x } _ { 1 } , \tilde { x } _ { 2 } , \dots , \tilde { x } _ { | \mathcal { X } | } \}$ as the attribute-level profiles of a user, which constitute different entities as the entity-level profiles of the user. These two levels represent the user in different grains, which are important to generate user messages and QAs subsequently.

Theorem 2 (Ancestral Sampling). For BRNet, the result of ancestral sampling is equivalent to that of sampling from the joint probability distribution. Specifically, we have

$$
P ( \tilde { x } _ { 1 } , \tilde { x } _ { 2 } , . . . , \tilde { x } _ { | \mathcal { X } | } ) = P ( x _ { 1 } , x _ { 2 } , . . . , x _ { | \mathcal { X } | } ) ,
$$

where $x _ { 1 } , x _ { 2 } , . . . , x _ { | \mathcal { X } | } \sim P ( X _ { 1 } , X _ { 2 } , . . . , X _ { | \mathcal { X } | } )$ are sampled from the joint probability distribution.

The proof can be found in Appendix A.2. By employing ancestral sampling [38], we eliminate the need to compute the joint probability distribution, making the sampling process more efficient and practical. By utilizing BRNet, we introduce prior knowledge of the specific scenario into the graphical structure and sampling process, which can improve the diversity and scalability of user profiles, thereby enhancing the diversity and scalability of whole datasets.

# 3.3 Causal Generation Mechanism

Based on hierarchical user profiles, we propose a causal generation mechanism to generate user messages, and construct reliable QAs corresponding to them. Here, causal indicates that the generation of user messages and the construction of QAs are causally dependent on the same informative hints that are also causally derived from hierarchical user profiles. Specifically, we define a piece of hint as a triple $( \mathcal { A } ^ { i } , \mathcal { A } _ { j } ^ { i } , \overset { \cdot } { x } _ { j } ^ { i } )$ that provides factual information in a structural format. In other words, the hierarchical user profiles provide a structural foundation to get different hints, which then provide a set of relevant information as the causation of both user messages and QAs, shown in Figure 1(b).

Construction of Informative Hints. We construct the hints of factual information based on hierarchical user profiles before creating the user messages and QAs. We select a target entity $\mathcal { A } ^ { t }$ at the entity-level, and choose $l ^ { t }$ attributes $\{ K _ { 1 } ^ { t } , K _ { 2 } ^ { t } , \ldots , K _ { l ^ { t } } ^ { t } \} \subseteq \mathcal { A } ^ { t }$ along with their corresponding values $\{ v _ { 1 } ^ { t } , v _ { 2 } ^ { t } , \ldots , v _ { l ^ { t } } ^ { t } \}$ from the attribute-level profiles. Then, we reformulate them into a list of triple hints $H ^ { t } = [ ( \mathcal { A } ^ { t } , K _ { i } ^ { t } , v _ { i } ^ { t } ) ] _ { i = 1 } ^ { l ^ { t } }$ . For some complex types of QAs, we choose more than one target entities,sts of hints. For better demonstration, we re-index the final list of hints as $H = \left[ ( A _ { ( j ) } , K _ { ( j ) } , v _ { ( j ) } ) \right] _ { j = 1 } ^ { l }$ , where $l$ is the number of hints in the final list.

Table 1: Overview of comprehensive questions and answers.   
Table 2: Summary of the MemDaily dataset.   
Construction of User Messages. Based on the $j$ -th hint $( \mathcal { A } _ { ( j ) } , K _ { ( j ) } , v _ { ( j ) } ) \in H$ , we construct the corresponding user message $m _ { ( j ) }$ with LLM, where we have $m _ { ( j ) } = L L M ( A _ { ( j ) } , K _ { ( j ) } , v _ { ( j ) } )$ . Here, the LLM only serves the purpose of rewriting structural hints, without any reasoning process. For example, if the hint is (my uncle $B o b$ , occupation, driver), the generated user message might be “The occupation of my uncle Bob is a driver". We generate user messages for all the hints in $H$ , and we finally get the list of user messages $M = \left[ m _ { ( j ) } \right] _ { j = 1 } ^ { l }$ .

Construction of Questions and Answers. In order to evaluate the memory capability of LLM-based personal assistants more comprehensively, we propose to construct five representative types of QAs to cover various complexities in real-world scenarios, as detailed in Table 1. For each question $q$ , we provide three forms of ground truths: (1) the textual answer $a$ that can correctly respond to $q$ , (2) the correct choice $a$ among confusing choices $a ^ { \prime }$ (generated by LLM) as a single-choice format, and (3) the correct retrieval target $h \subseteq M$ that contains the required factual information to the question.

$( i . )$ Single-hop $Q A$ . Single-hop QA is the most basic type of QAs, relying on a single piece message to directly answer the question. In constructing QA, we randomly select the $j$ -th hint $( \mathcal { A } _ { ( j ) } , K _ { ( j ) } , v _ { ( j ) } )$ and generate the question $q = L L M ( \mathcal { A } _ { ( j ) } , K _ { ( j ) } )$ through LLM rewriting, where the answer is $a = v _ { ( j ) }$ . Correspondingly, the retrieval target is $\dot { h } = \{ m _ { ( j ) } \}$ .

(ii.) Multi-hop $Q A$ . Multi-hop QA necessitates the use of multiple messages to determine the correct answer, making it more complex than single-hop QA. In constructing Multi-hop QA, we first sample two hints $( \mathcal { A } _ { ( j ) } , K _ { ( j ) } , v _ { ( j ) } )$ and $( \mathcal { A } _ { ( k ) } , K _ { ( k ) } , v _ { ( k ) } )$ from the same bridge entity $\mathcal { A } ^ { t }$ (i.e., $\begin{array} { r } { \mathcal { A } ^ { t } = \mathcal { A } _ { ( j ) } = } \end{array}$ $\boldsymbol { \mathcal { A } } _ { ( k ) } )$ . We then mask this bridge entity and generate the question $q = L L M ( K _ { ( j ) } , v _ { ( j ) } , \bar { K } _ { ( k ) } )$ through LLM rewriting, where the answer is $\ a = v _ { ( k ) }$ . The target message set is $h = \{ m _ { ( j ) } , m _ { ( k ) } \}$ By incorporating additional entities, the questions can be easily extended to more hops.

(iii.) Comparative $Q A$ . Comparative QA is an extensive type of multi-hop QA, which involves comparing two entities based on a shared attribute. We first select two hints $( \mathcal { A } _ { ( j ) } , K _ { ( j ) } , v _ { ( j ) } )$ and $( \mathcal { A } _ { ( k ) } , K _ { ( k ) } , v _ { ( k ) } )$ from different entities with the same meaning attribute $K$ (i.e., $\mathcal { A } _ { j } \neq \mathcal { A } _ { k }$ and $K \cong$

$K _ { ( j ) } \cong K _ { ( k ) } )$ . We then rewrite the question $q = L L M ( \mathcal { A } _ { ( j ) } , \mathcal { A } _ { ( k ) } , K )$ by LLM, where the answer $a = f ( K , v _ { ( j ) } , v _ { ( k ) } )$ is derived from the function $f ( \cdot )$ . The retrieval target is $h = \{ m _ { ( j ) } , m _ { ( k ) } \}$ .

$( i \nu . )$ Aggregative $Q A$ . Aggregative QA is a general type of comparative QA, which requires aggregating messages from more than two entities on a shared attribute. For construction, we choose $d$ hints $\{ ( \mathsf { \bar { A } } _ { ( j _ { k } ) } , \breve { K } , v _ { ( j _ { k } ) } ) \} _ { k = 1 } ^ { d }$ from different entities with the same meaning attribute $K$ . Then, we construct the question $q = L L M ( \{ \mathcal { A } _ { ( j _ { k } ) } \} _ { j = 1 } ^ { d } , K )$ , where we obtain the answer $a = f ( K , \{ v _ { ( j _ { k } ) } \} _ { k = 1 } ^ { d } )$ . The target message set should include all these related references, that is, $h = \{ m _ { ( j _ { k } ) } \} _ { k = 1 } ^ { d }$ .

$( \nu . )$ Post-processing $Q A$ . Post-processing QA addresses situations where personal questions require additional reasoning steps for agents to answer, based on the retrieved messages. We first select two hints $( \mathcal { A } _ { ( j ) } , K _ { ( j ) } , v _ { ( j ) } )$ and $( \mathcal { A } _ { ( k ) } , K _ { ( k ) } , v _ { ( k ) } )$ from the same bridge entity $\mathcal { A } ^ { t }$ . We then design a reasoning factor $\psi$ to generate the question $q \doteq L L M ( K _ { ( j ) } , v _ { ( j ) } , K _ { ( k ) } , \psi )$ , and derive the answer $a = f ( K _ { ( k ) } , v _ { ( k ) } , \psi )$ , where $\psi$ specifies the reasoning process. For example, it could be “the sum of the last five digits of the phone number $v _ { ( k ) } ,$ ". Similarly, the retrieval target will be $h = \{ m _ { ( j ) } , m _ { ( k ) } \}$

Infusion of Noise in User Messages. We integrate two types of noise in user messages by concatenation, in order to simulate real-world circumstances. The first type is entity-side noise, which refers to noisy messages that contain the selected attributes from unselected entities. The second type is attribute-side noise, which involves noisy messages that describe unselected attributes of the selected entities. Both types of noise can impact agents’ ability to retrieve messages and generate answers.

Eventually, we formulate the trajectory $\xi = ( M , q , a , a ^ { \prime } , h )$ by discarding all hints, where each trajectory serves as a test instance for evaluating the memory capability of LLM-based personal assistants. There are two insights into the causal generation mechanism. First, the factual information of messages and QAs are causally constructed from the shared hints that are sampled from user profiles, where LLMs are only responsible for rewriting based on the given information, rather than imagining or reasoning. This pipeline mitigates the impact of LLM hallucination on the factual information, keeping the reliability of QAs. It can also prevent contradictions among user messages from the same trajectory, because their hints are derived from the same user profile. Second, our method focuses on designing the asymmetric difficulty between constructing QAs (i.e., profiles hints messages, question and answer) and solving QAs (i.e., messages|question answer), which is critical for the automatic generation of evaluation datasets.

# 3.4 MemDaily: A Dataset in the Daily-life Scenario

Based on MemSim, we create a dataset in the daily-life scenario, named MemDaily, which can be used to evaluate the memory capability of LLM-based personal assistants, shown in Figure 1(c). Specifically, MemDaily incorporates 11 entities and 73 attributes (see details in Appendix G.1), all of which are representative and closely related to users’ daily lives. We create 6 sub-datasets of different QA types mentioned previously: (1) Simple (Simp.): single-hop QAs. (2) Conditional (Cond.): multi-hop QAs with conditions. (3) Comparative (Comp.): comparative QAs. (4) Aggregative (Aggr.): aggregative QAs. (5) Post-processing (Post.): post-processing QAs. (6) Noisy: multi-hop QAs with additional irrelevant noisy texts inside questions. The summary of MemDaily is shown in Table 2, where we present the number of trajectories, user messages, questions, and TPM (tokens per message). More details and examples can be found in Appendix G.
