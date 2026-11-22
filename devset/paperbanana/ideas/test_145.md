# 3 MLE-STAR

## Figure caption (what the figure must convey)

Figure 2: Overview of MLE-STAR. (a) Using search as a tool, MLE-STAR retrieves task-specific models and uses them to generate an initial solution. (b) In each refinement step, MLE-STAR performs an ablation study to extract the code block that has the greatest impact. Previously modified code blocks are also provided as feedback for diversity. (c) The extracted code block is iteratively refined based on plans suggested by the LLM, which explores various plans using previous experiments as feedback (i.e., inner loop), and the target code block is also selected repeatedly (i.e., outer loop, where the improved solution of (c) becomes the previous solution in (b)).

## Method section

# MLE-STAR: Machine Learning Engineering Agent via Search and Targeted Refinement

Jaehyun $\mathbf { N a m ^ { 1 } \ ^ { 2 } \ ^ { * } }$ , Jinsung $\mathbf { V o o n } ^ { 1 }$ , Jiefeng Chen1 Jinwoo Shin2, Sercan Ö. $\mathbf { A } \mathbf { r } \mathbf { u } \mathbf { k } ^ { 1 }$ , Tomas Pfister1 1Google Cloud, 2KAIST jaehyun.nam@kaist.ac.kr, jinsungyoon@google.com

# Abstract

Agents based on large language models (LLMs) for machine learning engineering (MLE) can automatically implement ML models via code generation. However, existing approaches to build such agents often rely heavily on inherent LLM knowledge and employ coarse exploration strategies that modify the entire code structure at once. This limits their ability to select effective task-specific models and perform deep exploration within specific components, such as experimenting extensively with feature engineering options. To overcome these, we propose MLESTAR, a novel approach to build MLE agents. MLE-STAR first leverages external knowledge by using a search engine to retrieve effective models from the web, forming an initial solution, then iteratively refines it by exploring various strategies targeting specific ML components. This exploration is guided by ablation studies analyzing the impact of individual code blocks. Furthermore, we introduce a novel ensembling method using an effective strategy suggested by MLE-STAR. Our experimental results show that MLE-STAR achieves medals in $64 \%$ of the Kaggle competitions on the MLE-bench, significantly outperforming the best alternative.1

# 3 MLE-STAR

We introduce the proposed framework for MLE agents, MLE-STAR, that effectively leverages the coding and reasoning capabilities of LLMs to solve ML tasks. In a nutshell, our approach is based on first generating an initial solution by using web search as a tool (Section 3.1), and then refining solutions via nested loops. The outer loop targets one code block, which corresponds to the specific ML component extracted through an ablation study. The inner loop iteratively refines only this block until the outer loop moves to the next target (Section 3.2). We propose a novel ensemble method that improves the performance using the plan proposed by LLMs, which is iteratively refined (Section 3.3). To mitigate potential undesirable behaviors from LLMs, such as using test sample statistics for missing value imputation, we introduce specific modules (detailed in Section 3.4). The prompts and algorithms used in each step can be found in Appendix A and B, respectively.

Problem setup. Formally, our goal is to find an optimal solution $s ^ { * } = \arg \operatorname* { m a x } _ { s \in \mathcal { S } } h ( s )$ , where $s$ is the space of possible solutions (i.e., Python scripts) and $h : { \mathcal { S } }  \mathbb { R }$ is a score function (e.g., validation accuracy) [12]. To obtain $s ^ { * }$ , we propose a multi-agent framework $\mathcal { A }$ , which takes datasets $\mathcal { D }$ (that might contain multiple files) and a task description $\tau _ { \tt t a s k }$ (which includes task types, data modalities, score functions, etc.) as input.2 Here, $\mathcal { A }$ consists of $n$ LLM agents $( { \mathcal { A } } _ { 1 } , \cdots , { \mathcal { A } } _ { n } )$ . Each agent $\mathbf { \mathcal { A } } _ { i }$ possesses specific functionalities, which are elaborated upon in following sections.

# 3.1 Generating an initial solution using web search as a tool

Candidate model search. MLE-STAR starts by generating an initial solution. For high performance in ML tasks, selecting the appropriate model is paramount. However, relying solely on an LLM for model suggestions can lead to suboptimal choices. For instance, we observe that LLMs propose models like logistic regression [15] even for competitions like jigsaw-toxic-comment-classification, which is a text classification task, potentially because LLMs favor familiar patterns from their pretraining data over up-to-date information. To mitigate this, we propose using web search as a tool for MLE-STAR first to retrieve $M$ effective, state-of-the-art models for the given task. This retrieved context is then used to guide the LLM in generating a more informed initial solution. Formally:

$$
\{ T _ { \mathrm { m o d e l } } ^ { i } , T _ { \mathrm { c o d e } } ^ { i } \} _ { i = 1 } ^ { M } = A _ { \mathrm { r e t r i e v e r } } ( T _ { \mathrm { t a s k } } ) ,
$$

where $\mathcal { T } _ { \mathrm { m o d e 1 } }$ represents the description of a retrieved model, while $\tau _ { \mathrm { c o d e } }$ provides corresponding example code. This example code is needed since the LLM can be unfamiliar with the model and cannot generate the executable code without proper guidance. Then, MLE-STAR involves evaluating of the performance of model $i$ . To achieve this, candidate evaluation agent $A _ { \mathrm { i n i t } }$ first generates code, $s _ { \mathrm { i n i t } } ^ { i }$ , using the retrieved model to solve the given ML task. This process is formally defined as:

$$
s _ { \mathrm { i n i t } } ^ { i } = \mathcal { A } _ { \mathrm { i n i t } } \big ( \mathcal { T } _ { \mathrm { t a s k } } , \mathcal { T } _ { \mathrm { m o d e l } } ^ { i } , \mathcal { T } _ { \mathrm { c o d e } } ^ { i } \big ) .
$$

We evaluate the performance of each $s$ using a task-specific metric $h$ on dataset $\mathcal { D }$ . We denote the resulting score by $h ( s )$ , which encapsulates the entire process done in $s$ : splitting $\mathcal { D }$ into training and validation sets, training the model specified in $s$ using the training data, and calculating $h$ on rformance for and their perfo $s _ { \mathrm { i n i t } } ^ { i }$ is thus ce score $h ( \bar { s } _ { \mathrm { i n i t } } ^ { i } )$ t of code scriptsare obtained. $S _ { \mathrm { i n i t } } = \{ s _ { \mathrm { i n i t } } ^ { 1 } , \cdot \cdot \cdot , s _ { \mathrm { i n i t } } ^ { M } \}$ $\{ h ( s _ { \mathrm { i n i t } } ^ { 1 } ) , \cdot \cdot \cdot , h ( s _ { \mathrm { i n i t } } ^ { M } ) \}$

Merging candidate models for initial solution. After the evaluation of the $M$ retrieved models, a consolidated initial solution $s _ { 0 }$ is constructed through an iterative merging procedure. Specifically, we first define $\pi$ be a permutation of the indices such that the scores are sorted in descending order: $h ( s _ { \mathrm { i n i t } } ^ { \pi ( 1 ) } ) \ge h ( s _ { \mathrm { i n i t } } ^ { \pi ( 2 ) } ) \ge \cdots \ge h ( s _ { \mathrm { i n i t } } ^ { \pi ( M ) } )$ Then, we initialize the initial solution $s _ { 0 }$ with the topperforming script, and record the current best score, i.e., $s _ { 0 } \gets s _ { ( 1 ) }$ , $h _ { \mathsf { b e s t } }  h ( s _ { 0 } )$ , where $s _ { ( k ) }$ denote the script $s _ { \mathrm { i n i t } } ^ { \pi ( k ) }$ for simplicity. Finally, we sequentially attempt to incorporate the remaining scripts $s _ { ( k ) }$ for $k = 2 , \cdots , M$ into $s _ { 0 }$ . For each $k$ , MLE-STAR creates a candidate merged script by leveraging an agent $\mathcal { A } _ { \sf m e r g e r }$ that attempts to integrate $s _ { ( k ) }$ into the current $s _ { 0 }$ . Formally,

$$
s _ { 0 } \gets \mathcal { A } _ { \mathtt { m e r g e r } } ( s _ { 0 } , s _ { ( k ) } ) , \ h _ { \mathtt { b e s t } }  h ( s _ { 0 } )
$$

where, $\mathcal { A } _ { \sf m e r g e r }$ is guided to introduce a simple average ensemble to merge multiple models. Finally, we merge the models until the validation score $h _ { \mathrm { b e s t } }$ no longer improves (see Appendix B).

# 3.2 Refining a code block for solution improvement

The iterative refinement phase begins with an initial solution $s _ { 0 }$ and proceeds for a predetermined number of $T$ outer loop steps, indexed by $t = 0 , 1 , \cdots , T - 1$ . At each step $t$ , the goal is to improve the current solution $s _ { t }$ to obtain $s _ { t + 1 }$ , optimizing for a performance metric $h$ . This process involves two main stages: targeted code block extraction and code block refinement.

Targeted code block extraction. To effectively explore specialized improvement strategies, MLESTAR identifies and targets specific code blocks within the ML pipeline represented by $s _ { t }$ . This selection is guided by an ablation study performed by an agent $\mathcal { A } _ { \sf a b l }$ . Specifically, the agent $\mathcal { A } _ { \sf a b l }$ generates a code $a _ { t }$ designed to perform an ablation study on $s _ { t }$ . This script creates variations of $s _ { t }$ by modifying or disabling specific components. To encourage exploration of different pipeline parts across iterations, $\mathcal { A } _ { \mathtt { a b l } }$ receives the summaries of previous ablation studies $\{ \mathcal { T } _ { \mathsf { a b 1 } } ^ { i } \} _ { i = 0 } ^ { t - 1 }$ as input:

$$
a _ { t } = \mathcal { A } _ { \mathrm { a b 1 } } ( s _ { t } , \{ \mathcal { T } _ { \mathrm { a b 1 } } ^ { i } \} _ { i = 0 } ^ { t - 1 } ) .
$$

Figure 3: Ensembling solutions. MLE-STAR iteratively proposes effective ensemble strategies based on previous attempts, integrating multiple solutions generated in parallel into a single solution.

Then, $a _ { t }$ is executed, producing output results $r _ { t }$ (see examples in Appendix C). A summarization module $\mathcal { A } _ { \tt s u m m a r i z e }$ processes the script and its results to generate a concise ablation summary $\mathcal { T } _ { \mathtt { a b l } } ^ { t }$ :

$$
\mathcal { T } _ { \mathrm { a b 1 } } ^ { t } = \mathcal { A } _ { \mathrm { s u m m a r i z e } } ( a _ { t } , r _ { t } ) .
$$

Finally, MLE-STAR selects a critical block which has the most significant impact on performance. To achieve this, an extractor module $\mathcal { A } _ { \sf e x t r a c t o r }$ analyzes the $\mathcal { T } _ { \mathtt { a b l } } ^ { t }$ to identify the code block $c _ { t }$ within $s _ { t }$ whose modification had the most significant impact on performance. To prioritize refinement of blocks not previously targeted, the set of already refined blocks $\{ \boldsymbol { c } _ { i } \} _ { i = 0 } ^ { t - 1 }$ is provided as context:

$$
c _ { t } , p _ { 0 } = \mathcal { A } _ { \mathrm { e x t r a c t o r } } ( \mathcal { T } _ { \mathrm { a b 1 } } ^ { t } , s _ { t } , \{ c _ { i } \} _ { i = 0 } ^ { t - 1 } ) .
$$

Here, MLE-STAR also generates the initial plan $p _ { 0 }$ for code block refinement at the same time, since $\mathcal { T } _ { \mathtt { a b l } }$ can provide a good starting point by analyzing the modification of corresponding component.

Code block refinement. Once the targeted code block $c _ { t }$ is defined, MLE-STAR explores various refinement strategies to improve the metric $h$ . This involves an inner loop exploring $K$ potential refinement for $c _ { t }$ . An agent $\mathcal { A } _ { \sf c o d e r }$ first implements $p _ { 0 }$ , transforming $c _ { t }$ into a refined block $c _ { t } ^ { 0 }$ , i.e., $c _ { t } ^ { 0 } = \mathcal { A } _ { \mathrm { c o d e r } } ( c _ { t } , p _ { 0 } )$ . A candidate solution $\bar { s } _ { t } ^ { 0 }$ is formed by substituting $c _ { t } ^ { 0 }$ into $s _ { t }$ :

$$
s _ { t } ^ { 0 } = s ^ { t } . \tt r e p l a c e (  c _ { t } , c _ { t } ^ { 0 } ) ,
$$

where, replace denotes the code replacement operation. Finally, the performance $h ( s _ { t } ^ { 0 } )$ is evaluated.

To discover potentially more effective or novel refinement strategies, MLE-STAR iteratively generates and evaluates further plans. For $k = 1 , \cdots , K - 1$ , a planning agent $\mathcal { A } _ { \mathtt { p l a n n e r } }$ proposes the next plan $p _ { k }$ . This agent leverages the previous attempts within the current outer step $t$ as feedback:

$$
p _ { k } = { \mathcal { A } } _ { \sf p l a n n e r } \big ( c _ { t } , \{ ( p _ { j } , h ( s _ { t } ^ { j } ) ) \} _ { j = 0 } ^ { k - 1 } \big ) .
$$

For each plan $p _ { k }$ , the coding agent generates the corresponding refined block, i.e., $c _ { t } ^ { k } = \mathcal { A } _ { \mathrm { c o d e r } } ( c _ { t } , p _ { k } )$ , creates the candidate solution $s _ { t } ^ { k } = s _ { t } . \mathbf { r e p l a c e } ( c _ { t } , c _ { t } ^ { k } )$ , and evaluates its performance $h ( s _ { t } ^ { k } )$ . After exploring $K$ refinement strategies (indexed $k = 0 , \cdots , K - 1 )$ , the best-performing candidate solution is identified: $k ^ { * } = \arg \operatorname* { m a x } _ { k \in \{ 0 , \cdots , K - 1 \} } h ( s _ { t } ^ { k } )$ . The solution for the next outer step, $s _ { t + 1 }$ , is updated to $s _ { t } ^ { k ^ { * } }$ only if an improvement over $s _ { t }$ is found. This iterative process continues until $t = T$ .

# 3.3 Further improvement by exploring ensemble strategies

To further improve upon the best single solution generated, we introduce a novel ensembling procedure (Figure 3). Standard practice might involve generating multiple candidate solutions and selecting the one with the highest score [42] according to metric $h$ . However, analogous to model ensembling, we posit that suboptimal solutions might contain complementary strengths, and combining multiple solutions could lead to superior performance compared to relying on any single one. Therefore, we employ the planning capabilities of MLE-STAR to automatically discover effective strategies for ensembling. Specifically, let $\{ s _ { l } \} _ { l = 1 } ^ { L }$ be a set of $L$ distinct solutions obtained (e.g., from parallel runs of the process described earlier). Our goal is to find an effective ensemble plan $e$ that merges these solutions, which mirrors the structure of the targeted code block refinement stage. We start with an initial ensemble plan $e _ { 0 }$ (e.g., a simple strategy like averaging the final predictions obtained from the models trained using each solution $s _ { l }$ ), proposed by MLE-STAR itself. After the performance $h ( s _ { \mathrm { e n s } } ^ { 0 } )$ for the initial plan $e _ { 0 }$ is calculated, for a fixed number of iterations, $r = 1 , \cdots , R$ , the planning agent $\mathcal { A } _ { \sf e n s \_ p l a n n e r }$ , specialized in suggesting ensemble plans, proposes subsequent ensemble plans $e _ { r }$

This agent uses the history of previously attempted ensemble plans and their resulting performance as feedback, i.e., $e _ { r } \ = \ \mathcal { A } _ { \mathrm { e n s \_ p l a n n e r } } \big ( \dot { \{ s _ { l } \} } _ { l = 1 } ^ { L } , \{ ( e _ { j } , h ( s _ { \mathrm { e n s } } ^ { j } ) ) \bar  \} _ { j = 0 } ^ { r - 1 } \big )$ . Each $e _ { r }$ is implemented via $\scriptstyle A _ { \mathrm { e n s e m b l e r } }$ to obtain $s _ { \mathrm { e n s } } ^ { r }$ :

$$
s _ { \mathrm { e n s } } ^ { r } = \mathcal { A } _ { \mathrm { e n s e m b l e r } } \mathopen { } \mathclose \bgroup \left( e _ { r } , \{ s _ { l } \} _ { l = 1 } ^ { L } \aftergroup \egroup \right) .
$$

Finally, after exploring $R$ ensemble strategies, the ensemble result that achieves the highest performance is selected as the final output, yielding the final ensembled result $s _ { \mathrm { e n s } } ^ { * } ~ = ~ s _ { \mathrm { e n s } } ^ { r ^ { * } }$ $r ^ { * } \ = \ \arg \operatorname* { m a x } _ { r \in \{ 0 , \ldots , R \} } h ( s _ { \mathrm { e n s } } ^ { r } )$ . This procedure allows MLE-STAR to autonomously explore and identify potentially novel and effective ways to combine multiple complex solutions.

# 3.4 Additional modules for robust MLE agents

Debugging agent. We detail the design of our debugging agent within MLE-STAR. If the execution of a Python script $s$ triggers an error, resulting in a record $\mathcal { T } _ { \mathtt { b u g } }$ (e.g., a traceback), MLE-STAR employs a debugging module $\mathcal { A } _ { \sf d e b u g g e r }$ to attempt correction. This process iteratively updates the script:

$$
s  { \mathcal { A } } _ { \sf d e b u g g e r } ( s , { \mathcal { T } } _ { \sf b u g } ) .
$$

The debugging step is repeated until either the script executes successfully, or a predefined maximum number of debugging rounds is reached. If the bug cannot be resolved, MLE-STAR proceeds to the next task using the latest version of the script that is known to be executable.

Data leakage checker. We observe that LLM-generated Python scripts might have the risk of introducing data leakage, for example, by improperly accessing information from a test dataset during training dataset preparation (see Figure 6). To address this, we introduce a checker agent, $\scriptstyle A _ { 1 \mathrm { e a k a g e } }$ which analyzes the solution script $s$ prior to its execution. Recognizing that full-script analysis can be inefficient for lengthy code, we adopt a targeted approach. First, we extract the code block $c _ { \tt d a t a }$ where data preprocessing is done. Second, $c _ { \tt d a t a }$ is passed to the checker. If $\mathcal { A } _ { \tt l e a k a g e }$ detects potential data leakage, it generates a corrected version $c _ { \mathrm { d a t a } } ^ { * }$ : $c _ { \tt d a t a } ^ { * } = \mathcal { A } _ { \tt d e a k a g e } ( c _ { \tt d a t a } )$ . Finally, the original script $s$ is updated by replacing the identified segment with its corrected version: $s \gets s . \mathsf { r e p l a c e } ( c _ { \tt d a t a } , c _ { \tt d a t a } ^ { * } )$ If no leakage is detected in $c _ { \tt d a t a }$ by $\scriptstyle A _ { 1 \mathrm { e a k a g e } }$ , the script $s$ remains unmodified. All generated solutions are passed through a data leakage checker, $\scriptstyle A _ { \mathrm { 1 e a k a g e } }$ , prior to their execution for evaluation.

Data usage checker. We observe that LLM-generated scripts sometimes neglect using provided data sources, focusing solely on simple formats like CSVs (see Figure 7). To ensure the utilization of all relevant provided data, MLE-STAR introduces a data usage checker agent, $\mathcal { A } _ { \sf d a t a }$ . Specifically, before MLE-STAR starts refinement, $\boldsymbol { A } _ { \mathrm { d a t a } }$ checks the initial solution $s _ { 0 }$ along with the task description $\mathcal { T } _ { \mathtt { t a s k } }$ . If relevant provided data is not adequately used, $\boldsymbol { A } _ { \mathrm { d a t a } }$ revises the initial script as:

$$
s _ { 0 } \gets \mathcal { A } _ { \sf d a t a } ( s _ { 0 } , \mathcal { T } _ { \sf t a s k } ) .
$$
