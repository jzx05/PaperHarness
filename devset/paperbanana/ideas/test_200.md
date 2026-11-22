# 2 ReAgent-V

## Figure caption (what the figure must convey)

Figure 1: Overview of the ReAgent-V framework: The system first selects relevant video frames based on the input question through the entropy-calibrated frame selection module and invokes various tools from the tool factory to assist in reasoning. The target agent generates an initial answer using the selected tools and input context, which is then critically evaluated by the critic agent through questioning and scoring, ultimately producing a comprehensive feedback report. The target agent can then revise its answer from three perspectives—conservative, neutral, and aggressive—based on the report and updated context. In addition to generating standard reasoning outputs, high-scoring data identified during the reflection process based on the feedback report is stored for training algorithms such as SFT, DPO, and GRPO, thereby further enhancing model performance.

## Method section

# ReAgent-V: A Reward-Driven Multi-Agent Framework for Video Understanding

Yiyang Zhou1∗ Yangfan $\mathbf { H e } ^ { 1 * }$ Yaofeng $\mathbf { S u } ^ { 1 }$ Siwei Han1 Joel Jang2 Gedas Bertasius1 Mohit Bansal1 Huaxiu Yao1 1UNC-Chapel Hill, 2University of Washington yiyangai@cs.unc.edu, huaxiu@cs.unc.edu

# Abstract

Video understanding is fundamental to tasks such as action recognition, video reasoning, and robotic control. Early video understanding methods based on large vision-language models (LVLMs) typically adopt a single-pass reasoning paradigm without dynamic feedback, limiting the model’s capacity to self-correct and adapt in complex scenarios. Recent efforts have attempted to address this limitation by incorporating reward models and reinforcement learning to enhance reasoning, or by employing tool-agent frameworks. However, these approaches face several challenges, including high annotation costs, reward signals that fail to capture real-time reasoning states, and low inference efficiency. To overcome these issues, we propose ReAgent-V, a novel agentic video understanding framework that integrates efficient frame selection with real-time reward generation during inference. These reward signals not only guide iterative answer refinement through a multi-perspective reflection mechanism—adjusting predictions from conservative, neutral, and aggressive viewpoints—but also enable automatic filtering of high-quality data for supervised fine-tuning (SFT), direct preference optimization (DPO), and group relative policy optimization (GRPO). ReAgent-V is lightweight, modular, and extensible, supporting flexible tool integration tailored to diverse tasks. Extensive experiments on 12 datasets across three core applications—video understanding, video reasoning enhancement, and vision-language-action model alignment—demonstrate significant gains in generalization and reasoning, with improvements of up to $6 . 9 \%$ , $2 . 1 \%$ , and $9 . 8 \%$ , respectively, highlighting the effectiveness and versatility of the proposed framework. Our code are available at https://github.com/aiming-lab/ReAgent- $\mathtt { V }$ .

# 2 ReAgent-V

To improve video understanding and support dynamic reward feedback throughout the inference process, we propose a lightweight, general, and extensible agent framework, ReAgent-V. As illustrated in Figure 1, ReAgent-V enhances the reasoning process of the target agent through three key stages: entropy-calibrated frame selection, tool-augmented reasoning, and intelligent reflection with dynamically generated reward signals. First, the framework selects task-relevant video frames using an entropy-guided sampling strategy $( \ S 2 . 1 )$ , reducing redundancy and constructing a concise semantic context. Next, the target model performs initial reasoning by invoking appropriate external tools (§2.2). Finally, based on the reward signals provided by the critic agent, the target agent revises its initial answer from multiple perspectives—conservative, neutral, and aggressive—thereby improving the model’s adaptability and robustness (§2.3). Detailed descriptions of each component are provided in the following sections, and the overall process is outlined in Algorithm 1.

# 2.1 Entropy-Calibrated Frame Selection

In this subsection, we introduce the keyframe selection strategy adopted in ReAgent-V. Common methods typically rely on generating captions for each frame or directly querying LVLMs such as GPT-4o to select keyframes that are most relevant to the prompt [49, 40]. However, such approaches are inefficient and slow in practice. Others focuses on CLIPbased selection [30, 48], where frames are chosen based on the CLIP score between each frame and the prompt. While efficient, this approach often fails on questions like “Does

Figure 2: Frame selection analysis (VideoMME VideoID: 24i4ncHuf6A, QuestionID:005-2) shows entropy, CLIP score, and ECRS across frames; red lines highlight the most relevant frames.

the person wash their hands before or after placing the cup?”, where many frames contain a person, resulting in high CLIP scores even for irrelevant moments. This leads to the inclusion of redundant frames that are semantically unrelated to the question. We conducted a statistical analysis of this phenomenon, with detailed experiments reported in Appendix D. One example is shown in Figure 2, where the frames relevant to the question are manually annotated (as indicated by the red lines) after watching the video. We can observe that selecting frames solely based on the CLIP score tends to result in redundant frames.

To address this limitation, we propose a metric called the Entropy-Calibrated Relevance Score (ECRS), which jointly considers the semantic relevance of each frame to the query and the information entropy of each frame—i.e., the amount of information it contains—as illustrated by the orange line in Figure 2. Specifically, given a video $V = \{ f _ { 1 } , f _ { 2 } , \dots , f _ { N } \}$ consisting of $N$ frames and a query $Q$ , we first extract feature embeddings for each frame $f _ { i }$ and the query $Q$ using a shared CLIP encoder:

$$
{ \bf e } _ { i } = T _ { \mathrm { C L I P } } ( f _ { i } ) , \quad { \bf q } = T _ { \mathrm { C L I P } } ( Q ) ,
$$

where $\mathbf { e } _ { i }$ and $\mathbf { q }$ represent the embedding vectors of the $i$ -th frame and the query, respectively. The semantic similarity between each frame and the query is then computed by the cosine similarity e i q∥ei∥∥q∥ , quantifies how well each frame fi aligns with the query Q. To incorporate frame-level

Require: Video $V$ ; Query $Q$ ; Toolset $\tau$ ; Prompt for critics agent $Q _ { c }$ ; Reflection prompt for target   
agent $\{ t _ { c } , t _ { n } , t _ { a } \}$   
Ensure: Final answer $A _ { \mathrm { f i n a l } }$ ; Evaluation report $E$   
1: Stage 1: Frame Selection (§2.1)   
2: Compute ECRS using Eqn. (3).   
3: while there are frames meeting the threshold $\mathrm { E C R S } > k \cdot \alpha ^ { m } \cdot \tau$ do:   
4: Save the current round’s selected frames $F _ { m }$ .   
5: Recompute ECRS in set $F _ { m }$ .   
6: Obtain the selected frame set $F$   
7: Stage 2: Tool-Augmented Reasoning (§2.2)   
8: Target agent select tools $\mathcal { T } ^ { \prime } \subseteq \mathcal { T }$   
9: Obtain tool information $R$ via $T _ { i } ( Q , F )$ , where $T _ { i }$ in $\tau ^ { \prime }$   
10: Provide the target agent with $F$ , $Q$ , and $R$ to obtain the initial answer $A _ { 0 }$ .   
11: Stage 3: Evaluation and Reflection (§2.3)   
12: if Critic agent rejects $A _ { 0 }$ then   
13: Generate questions $\{ q _ { i } \} _ { i = 1 } ^ { N }$ .   
14: Select new tools from $\tau$ , update $R _ { u p d a t e } \gets R$ , and generate evaluation report $E$ .   
15: Target agent generate reflected answers and confidence score $( A ^ { ( t ) } , p ^ { ( t ) } )$ for $t \in \{ t _ { c } , t _ { n } , t _ { a } \}$   
from $R _ { u p d a t e }$ , $Q$ , $F$ and $E$   
16: if $\operatorname* { m i n } ( p ^ { ( c ) } , p ^ { ( n ) } , p ^ { ( a ) } ) > 0 . 6 \mathrm { { : } }$ :   
17: $A _ { \mathrm { f i n a l } } $ merged reliable parts of $A ^ { ( t ) }$ based on $E$ and $Q$ , where $t \in \{ t _ { c } , t _ { n } , t _ { a } \}$   
18: else: $A _ { \mathrm { f i n a l } }  A ^ { ( t ) }$ , where $t = \arg \operatorname* { m a x } _ { t \in \{ t _ { c } , t _ { n } , t _ { a } \} } p ^ { ( t ) }$   
19: end if   
20: return $A _ { \mathrm { f i n a l } } , E$

information entropy, we denote the entropy of the $i$ -th frame as $H _ { i }$ . For color images, we compute the entropy separately for each RGB channel and take the average across channels:

$$
H _ { i } = \frac { 1 } { 3 } \sum _ { c \in \{ R , G , B \} } \left( - \sum _ { j = 0 } ^ { 2 5 5 } p _ { j , c } ^ { ( i ) } \log _ { 2 } p _ { j , c } ^ { ( i ) } \right) ,
$$

where p j,c represents the probability of pixel value $j$ in channel $c$ of the $i$ -th frame. Finally, the ECRS for each frame is defined as:

$$
\mathrm { E C R S } _ { i } = \frac { s _ { i } \cdot H _ { i } } { \sum _ { k = 1 } ^ { N } H _ { k } } ,
$$

where $N$ is the total number of frames selected in the current frame set. This score jointly considers the similarity between each frame and $Q$ , as well as the amount of information contained in each frame. After obtaining $\operatorname { E C R S } _ { i }$ , frame selection is performed iteratively. We set a base threshold $\tau$ and an iteration index $m$ starting from 1, a frame $f _ { i }$ is selected if:

$$
\mathrm { E C R S } _ { i } > k \cdot \alpha ^ { m } \cdot \tau .
$$

The term $k { \cdot } \alpha ^ { m }$ serves as a scaling factor for the selection threshold. The scaling factor in each iteration allows the threshold to increase exponentially, thereby ensuring that frames selected in subsequent iterations have higher ECRS. In each iteration $m$ , a set of candidate frames $F _ { m } = \{ f _ { 1 } , f _ { 2 } , . . . , f _ { c } \}$ is selected, where $c$ denotes the number of frames chosen in the current round. For each frame in $F _ { m }$ , we recalculate its score $\operatorname { E C R S } _ { i }$ using Eqn. (3), and apply Eqn. (4) again to select new frames. This process continues until no additional frames meet the threshold, in which case we return the frame set selected from the previous iteration. If the number of frames is below 32, we select the non-repetitive frames with the highest $\operatorname { E C R S } _ { i }$ from the previous round’s frame set to complete the selection. As shown in the lower part of Figure 2, our method consistently increases the ECRS of key regions after iteration while suppressing those of irrelevant areas, leading to more accurate frame selection.

# 2.2 Tool-Augmented Reasoning

After selecting the key frames, to enhance the reasoning capability of ReAgent-V in video understanding tasks, we design a tool-augmented iterative reasoning mechanism. This mechanism allows target agent to dynamically select and apply tools based on task requirements, iteratively refining its understanding through multiple rounds of information exchange, resulting in higher accuracy and interpretability. Specifically, given the user query $Q$ , the selected key frame set $F$ , and a tool set $\tau$ , the target agent proactively selects a subset of tools $\mathcal { T } ^ { \prime } \subseteq \mathcal { T }$ based on its reasoning needs, and applies them to the user query $Q$ and the selected key frame set $F$ , for each tool $T _ { i }$ in $\tau ^ { \prime }$ , generating intermediate tool results $R _ { i } = T _ { i } ( Q , F )$ . These intermediate results, along with $Q$ and $F$ , are fed into the target model, producing an initial answer $A _ { 0 }$ .

# 2.3 Evaluation and Multi-Perspective Reflection

After the target agent generates an initial answer $A _ { 0 }$ based on the selected frames $F$ , query $Q$ , and tool outputs $R$ , the critic agent evaluates the quality of $A _ { 0 }$ . If the answer is deemed unsatisfactory, the critic agent first generates a set of sub-questions $\{ q _ { 1 } , q _ { 2 } , \ldots , q _ { l } \}$ based on the context to help localize potential errors. Using these sub-questions, the critic agent supplements the original toolset $\tau ^ { \prime }$ with additional tools as needed and applies them to $F$ to obtain updated tool outputs $R _ { \mathrm { u p d a t e } }$ . The critic agent then uses this updated information to produce a process reward for the initial answer in the form of an overall evaluation report $E$ , which includes both a scalar reward score and structured feedback on initial answer $A _ { 0 }$ (see Appendix C for examples of evaluation reports).

Based on the evaluation report, the target agent performs reflective reasoning from three strategic perspectives: conservative $\left( t _ { c } \right)$ , neutral $( t _ { n } )$ , and aggressive $\left( t _ { a } \right)$ . The conservative strategy focuses solely on adjusting the final answer, the neutral strategy updates the relevant entities in the scene (i.e., objects or elements related to the question) based on the given context, and the aggressive strategy revises both the reasoning steps and these entities. Prompt templates for each strategy are provided in Appendix B. Each strategy independently generates a revised answer $A ^ { ( t ) }$ and an associated confidence score $p ^ { ( t ) }$ , where $t \in \{ t _ { c } , t _ { n } , t _ { a } \}$ . The confidence score represents the model’s estimated probability of the revised answer given the context:

$$
p ^ { ( t ) } = P ( A ^ { ( t ) } \mid F , Q , R _ { \mathrm { u p d a t e } } , E ) .
$$

Finally, if all confidence scores $p ^ { ( t ) }$ exceed a predefined threshold, the target agent aggregates the three revised answers $\{ A ^ { ( t _ { c } ) } , A ^ { ( t _ { n } ) } , A ^ { ( t _ { a } ) } \}$ , extracts their common components, and removes inconsistencies to generate the final answer $A _ { \mathrm { f i n a l } }$ . Otherwise, the system selects the answer with the highest confidence.

# B.6 Implementation Workflow of ReAgent-V

Figure 6 illustrates the complete inference workflow of ReAgent-V, a modular agent system designed for video-based question answering. The pipeline begins with unified initialization via load_default, followed by ECRS-based keyframe selection to reduce redundancy while preserving semantic relevance. A dictionary-based tool selection mechanism dynamically activates symbolic extraction tools (e.g., OCR, ASR, DET) based on the input query. Extracted textual context is merged into modal_strings and composed into a multimodal prompt for LLaVA-based initial answering. If critical gaps are identified, the system enters a reflective reasoning stage to revise the answer. Finally, an evaluation report is generated to assess the quality of both the initial and refined responses.
