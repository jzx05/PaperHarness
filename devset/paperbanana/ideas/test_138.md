# 3 Methodology

## Figure caption (what the figure must convey)

Figure 2: (a) Overview of the ReLoc framework. Starting from an initial draft code, ReLoc iteratively generates a neighborhood of candidate code samples around the current incumbent code. Each candidate is assessed by the EVALUATECANDIDATES, which utilizes an interpreter and our revision reward model. (b) Training the Revision Reward Model. A code tree is constructed by iteratively revising an initial incorrect code. Each code sample in the tree is labeled with its revision distance, i.e., the minimum number of revisions needed to reach a correct version. Pairwise comparisons in local region create preference data.

## Method section

# 3 Methodology

While existing improvement-based methods offer the advantage of iterative code revision through multi-turn interactions, they suffer from two critical limitations: (1) inefficient exploration due to complex revision workflows that consume excessive tokens, and (2) inaccurate reward functions that provide limited guidance for selecting promising candidates. To address these challenges, we introduce a lightweight and unified Revision Local Search (ReLoc) framework, which leverages simple-yet-efficient decision rules to perform step-by-step code revision (cf. Figure 2). In Section 3.1, we elaborate the essentials and key algorithmic components of ReLoc. To address the limitations of prior ad-hoc evaluation heuristics, we further introduce a revision reward model trained to rank code candidates according to their revision distance in Section 3.2. Finally, we show the flexibility and expressiveness of our ReLoc framework by implementing two well-known local search algorithms (i.e., Hill Climbing and Genetic Algorithm) in Section 3.3.

# 3.1 Local Search Framework

As shown in Algorithm 1, our ReLoc framework consists of four algorithmic components that can be instantiated with different decision rules: (1) DRAFTCODE, which generates an initial code sample population $P _ { 0 }$ based on the problem statement $x _ { i }$ and public test cases $u _ { i }$ of code generation task $\mathcal { T } _ { i }$ ; (2) GENERATENEIGHBORHOOD, which constructs a set of neighborhood code samples $P _ { t }$ by prompting the LLM $\pi$ to propose new code revisions based on the history and the execution feedback from the public test cases; (3) EVALUATECANDIDATES, which assigns each candidate in current neighborhood $P _ { t }$ with a score measuring its quality; and (4) UPDATEINCUMBENT, which implements the move strategy by selecting the next incumbent solution $a _ { t }$ from the neighborhood $P _ { t }$ . Finally, we maintain the best-so-far code sample $a ^ { * }$ with score $e ^ { * }$ to enforce the anytime property.

Figure 2: (a) Overview of the ReLoc framework. Starting from an initial draft code, ReLoc iteratively generates a neighborhood of candidate code samples around the current incumbent code. Each candidate is assessed by the EVALUATECANDIDATES, which utilizes an interpreter and our revision reward model. (b) Training the Revision Reward Model. A code tree is constructed by iteratively revising an initial incorrect code. Each code sample in the tree is labeled with its revision distance, i.e., the minimum number of revisions needed to reach a correct version. Pairwise comparisons in local region create preference data.

Input: Code generation task $\mathcal { T } _ { i }$ , LLM $\pi$ , iteration limit $T$   
Output: Code sample $a ^ { * }$   
1: $P _ { 0 } $ generate initial code sample population with DRAFTCODE   
2: $E _ { 0 } $ evaluate code samples $P _ { 0 }$ with EVALUATECANDIDATES   
3: $a _ { 0 } \gets$ select a code sample from $P _ { 0 }$ with UPDATEINCUMBENT, $a ^ { * }  a _ { 0 }$ , $e ^ { * } \gets E _ { 0 } [ a _ { 0 } ]$   
4: for $t = 1 , \dots , T$ do   
5: $P _ { t } \gets$ generate neighborhood code samples with GENERATENEIGHBORHOOD   
6: $E _ { t } \gets$ evaluate code samples $P _ { t }$ with EVALUATECANDIDATES   
7: $a _ { t } \gets$ select a code sample from $P _ { t }$ with UPDATEINCUMBENT   
8: if $E _ { t } [ a _ { t } ] > e ^ { * }$ then   
9: $a ^ { * }  a _ { t }$ , $e ^ { * } \gets E _ { t } [ a _ { t } ]$   
10: return $a ^ { * }$

# 3.2 Revision Reward Model

A key question in implementing ReLoc is how to evaluate the quality of the generated code candidates (cf. EVALUATECANDIDATES), which determines the search direction for each iteration. As we will show in Section 4.2, simple heuristics like pass rate on public test cases or LLM-based self-evaluation scores fail to effectively guide the search direction, since they often either collapse to binary signals or are prone to hallucinations. Outcome-based reward model (Shen and Zhang, 2024), on the other hand, solely focuses on the correctness of the code samples rather than how likely an incorrect candidate will be revised into a correct code in future steps, which is also not applicable to our scenario.

Instead of directly assessing the correctness, we train a specialized revision reward model to rank code samples according to their revision distance, i.e., the minimal number of revision steps required to transform it into the correct version. This way, in addition to prioritizing correct code samples, we also effectively differentiate incorrect ones and enable local search to focus on promising candidates with smaller revision distance, thus guaranteeing the overall search efficiency even when the correctness signals are uninformative (e.g., $0 \%$ pass rate on public test cases for all candidates).

To train our reward model, given a training task $\mathcal { T } _ { i }$ , we build a special code tree (cf. Figure 2(b)) where the root is an incorrect code $a _ { 0 } ^ { 1 }$ sampled from the LLM policy. Then we incrementally expand the tree in a breadth-first fashion up to a depth limit $d _ { \mathrm { m a x } }$ . That is, for each incorrect code sample $a _ { d - 1 } ^ { j }$ in the $( d - 1 )$ -th layer, we prompt the LLM $\pi$ to generate $K$ code revisions for $d$ -th layer:

$$
a _ { d } ^ { K ( j - 1 ) + k } \sim \pi \left( \cdot | R E V I S E _ { - } P T \left( x _ { i } , a _ { d - 1 } ^ { j } , f ( a _ { d - 1 } ^ { j } ; u _ { i } ) \right) \right) \qquad k \in \{ 1 , \ldots , K \} ,
$$

where $R E V I S E \_ P T$ is the prompt template instructing the LLM $\pi$ to revise the code sample $a _ { d - 1 } ^ { j }$ according to the problem statement $x _ { i }$ and execution feedback $f ( a _ { d - 1 } ^ { j } ; u _ { i } )$ on public test cases, and the generated code revision $a _ { d } ^ { K ( j - 1 ) + k }$ is then inserted to the tree as a child of $a _ { d - 1 } ^ { j }$ .

Once the code tree is built, we recursively label the revision distance of each code sample in the tree according to the following rule:

$$
\begin{array} { r } { \gamma ( a _ { d } ^ { j } ) = \left\{ \begin{array} { l l } { 0 , } & { a _ { d } ^ { j } \mathrm { i s ~ c o r r e c t } ; } \\ { \infty , } & { a _ { d } ^ { j } \mathrm { i s ~ i n c o r r e c t } \wedge C h ( a _ { d } ^ { j } ) = \emptyset ; } \\ { 1 + \operatorname* { m i n } _ { a \in C h ( a _ { d } ^ { j } ) } \gamma ( a ) , } & { \mathrm { o t h e r w i s e } , } \end{array} \right. } \end{array}
$$

where $C h ( a _ { d } ^ { j } )$ is the children of $a _ { d } ^ { j }$ in the code tree. Note that a code sample is considered correct if and only if it passes all public test cases $u _ { i }$ and private test cases $v _ { i }$ . After that, we proceed to build win/loss pairs of code samples and train our reward model with Bradley–Terry framework (Bradley and Terry, 1952; Ouyang et al., 2022). Particularly, we confine the comparison within a small region around a code sample in the code tree to reflect the locality of the local search. Specifically, for code sample $a _ { d } ^ { j }$ , we consider the following neighborhood code samples:

$$
\mathcal { N } ( a _ { d } ^ { j } ) = \{ P a ( a _ { d } ^ { j } ) \} \cup C h ( a _ { d } ^ { j } ) \cup S i b ( a _ { d } ^ { j } ) ,
$$

where $P a ( a _ { d } ^ { j } )$ is its parent and $S i b ( a _ { d } ^ { j } ) = \{ a | a \in C h ( P a ( a _ { d } ^ { j } ) ) \land a \neq a _ { d } ^ { j } \}$ is the siblings of $a _ { d } ^ { j }$ . Then for each code sample $a ^ { \prime } \in \mathcal { N } ( a _ { d } ^ { j } )$ with $\gamma ( a _ { d } ^ { j } ) < \gamma ( a ^ { \prime } )$ , we model the preference probability as

$$
\mathbb { P } ( a _ { d } ^ { j } \succ a ^ { \prime } | x _ { i } ) = \sigma \left( R _ { \phi } ( a _ { d } ^ { j } | x _ { i } ) - R _ { \phi } ( a ^ { \prime } | x _ { i } ) \right) ,
$$

where $\sigma ( \cdot )$ is the sigmoid function and $R _ { \phi } ( a | x _ { i } )$ represents the learned reward score for code samples $a$ given problem statement $x _ { i }$ . The learning objective of the reward model is to maximize the expected log-probability:

$$
\operatorname* { m a x } _ { \phi } \mathbb { E } _ { ( x _ { i } , a , a ^ { \prime } ) \sim \mathcal { D } } [ \log \mathbb { P } ( a \succ a ^ { \prime } | x _ { i } ) ] ,
$$

where the pair dataset $\mathcal { D }$ is constructed by collecting the pairs of code samples in each code tree.

# 3.3 Case Study

To demonstrate the flexibility and expressiveness of our ReLoc framework, we now present two well-known local search algorithms, i.e., Hill Climbing (HC) (Russell and Norvig, 2016) and Genetic Algorithm (GA) (Mitchell, 1998) for improvement-based code generation with LLMs by instantiating each algorithmic component with specific decision rules.

DRAFTCODE. It is widely acknowledged that the quality of the initial solution has a significant impact on the performance of local search (Lourenço et al., 2018). Therefore, to guarantee the quality of the initial code sample population $P _ { 0 }$ , we adopt a Plan-then-Generate paradigm by firstly prompting the LLM to enumerate $N$ diverse natural language plans that outline different algorithmic strategies. Then for each plan, we prompt the LLM to synthesize a corresponding code implementation, forming a candidate pool $P _ { 0 } = \mathsf { \bar { \{ } }  a _ { 0 } ^ { 1 } , \mathsf { \bar { \{ } }  \dots , a _ { 0 } ^ { N } \}$ .

GENERATENEIGHBORHOOD. For each iteration $t$ , we generate neighborhood code samples $P _ { t }$ according to the following rules.

• Hill Climbing. Given the incumbent code sample $a _ { t - 1 }$ and the feedback $f ( a _ { t - 1 } ; u _ { i } )$ from public test cases $u _ { i }$ , we generate the neighborhood code revisions by first prompting the

LLM to propose $K$ natural language revision strategies $Q _ { t } = \{ q _ { t } ^ { 1 } , \ldots , q _ { t } ^ { K } \}$ (e.g., “fix condition logic”, “refactor loop”). Then for each strategy $q _ { t } ^ { k }$ , we prompt the LLM $\pi$ to generate a candidate code revision:

$$
P _ { t } = \{ a _ { t } ^ { 1 } , \dots , a _ { t } ^ { K } \} , \quad a _ { t } ^ { k } \sim \pi \left( \cdot \mid H C _ { - } P T \left( x _ { i } , a _ { t - 1 } , f ( a _ { t - 1 } ; u _ { i } ) , q _ { t } ^ { k } \right) \right) ,
$$

where $H C \_ P T$ is the prompt template instructing the LLM to generate a code revision based on problem statement $x _ { i }$ , previous code $a _ { t - 1 }$ , execution feedback $f ( a _ { t - 1 } ; u _ { i } )$ and revision strategy $q _ { t } ^ { k }$ .

• Genetic Algorithm. For each iteration $t > 1$ , we select two parent code samples $a , a ^ { \prime }$ from the history $( a _ { 0 } , \ldots , a _ { t - 1 } )$ according to their fitness, i.e., the scores evaluated by EVALUATECANDIDATES. Particularly, we select parent code samples from $P _ { 0 }$ when $t = 1$ Then we prompt the LLM to generate $K$ new candidates:

$$
P _ { t } = \{ a _ { t } ^ { 1 } , \dots , a _ { t } ^ { K } \} , \quad a _ { t } ^ { k } \sim \pi \cdot | G A _ { - } P T \left( x _ { i } , a , f ( a ; u _ { i } ) , a ^ { \prime } , f ( a ^ { \prime } ; u _ { i } ) \right) ) ,
$$

where $G A \_ P T$ is the prompt template2 instructing the LLM to generate a code revision by combining the strengths or addressing the shared weaknesses of the parent code samples. To maintain diversity, we also implement an aging mechanism where each code sample is disqualified from being selected as a parent after it has been used in this role 3 times.

EVALUATECANDIDATES. To evaluate the candidate code samples $P _ { t }$ , we propose a synergistic approach that leverages both public test cases and the learned revision reward model. Let $P _ { \mathrm { p a s s } } =$ $\{ \bar { a } \in P _ { t } \mid f ( a ; u _ { i } ) = \mathtt { p a s s } \}$ be the subset of candidates that pass all public test cases. Then, the evaluation score of candidate $a$ is defined as:

$$
E _ { t } [ a ] = \left\{ { \begin{array} { l l } { R _ { \phi } ( a | x _ { i } ) , } & { { \mathrm { i f ~ } } P _ { \mathrm { p a s s } } = \emptyset ; } \\ { R _ { \phi } ( a | x _ { i } ) , } & { { \mathrm { i f ~ } } a \in P _ { \mathrm { p a s s } } ; } \\ { - \infty , } & { { \mathrm { o t h e r w i s e } } . } \end{array} } \right.
$$

That is, when no candidate passes all public tests, we fall back to using the reward model $R _ { \phi }$ to score all candidates. If there are successful candidates, we score them using $R _ { \phi }$ , while assigning the rest with a score of $- \infty$ . This way, we provide fine-grained preferences that guide the local search toward promising candidates by explicitly differentiating the candidates with the same correctness signal.

UPDATEINCUMBENT. Given the current code samples $P _ { t }$ and the corresponding evaluation scores, UPDATEINCUMBENT aims to select a code sample as the incumbent solution for iteration $t$ . Technically, decision rules like $\epsilon$ -greedy, Boltzmann distribution (Landau and Lifshitz, 2013) or more complex simulated annealing acceptance rule (Delahaye et al., 2018) can be applied. Here we choose to greedily select the one with the maximum evaluation score for simplicity and efficiency, i.e., $a _ { t } = \arg \operatorname* { m a x } _ { a \in P _ { t } } E _ { t } [ a ]$ , where ties are broken alphabetically.
