# 3 Method

## Figure caption (what the figure must convey)

Figure 2: Overview of the proposed PANDA. As shown in the figure, upon receiving a user-defined query, PANDA first performs environment perception and plans a scene-adaptive detection strategy. PANDA then executes the plan with goal-driven heuristic reasoning. When encountering ambiguous cases, PANDA enters a reflection phase, revising its plan and invoking external tools to refine the decision. Throughout the process, PANDA maintains both short-term and long-term Chain-of-Memory (CoM), enabling it to accumulate experience and continually improve over time.

## Method section

# 3 Method

In this section, we present the core architecture and reasoning process of PANDA, an agentic AI engineer for generalized VAD. PANDA is designed to dynamically perceive diverse environments and perform progressive, tool-enhanced reasoning and self-refinement, as shown in Fig. 2. It achieves this through four synergistic modules: (1) self-adaptive scene-aware strategy planning, (2) goal-driven heuristic reasoning, (3) tool-augmented self-reflection, and (4) self-improving chain-of-memory.

# 3.1 Self-adaptive Scene-aware Strategy Planning

To achieve VAD in general and unconstrained environments, it is essential to dynamically perceive the current video context and construct targeted detection strategies. Given the scene-dependence of many real-world anomalies and the variability in visual conditions, PANDA first performs self-adaptive perception of the input video to extract high-level environment contextual information.

Environmental Perception. Given a user-defined detection query $\mathtt { U s e r } _ { \mathtt { q u e r y } }$ and an input video sequence $V = \{ f _ { 1 } , f _ { 2 } , \dots , f _ { N } \}$ containing $N$ frames, PANDA uniformly samples $M$ keyframes $F = \{ f _ { 1 } , f _ { 2 } , \dots , f _ { M } \}$ and constructs a perception prompt $\mathtt { P r o m p t } _ { \mathrm { p e r c e p t i o n } }$ combining $F$ with the Userquery. This prompt is fed to a VLM, which returns structured environmental information:

$$
\begin{array} { r } { \mathbf { E n v I n f o } = \mathbf { V L M } ( F , \mathbf { P r o m p t } _ { \mathrm { p e r c e p t i o n } } ) \phantom { x x x x x x x x x x x x x x x x x x x x x x x x x x x x x x x x x x x x x x x x x x x x x x x x x x x x x x x x x } } \\ { = \{ \mathbf { S c e n e } \mathbf { \Pi } \mathbf { \Pi } \mathbf { \Pi } \mathbf { \Pi } \mathbf { \Pi } \mathrm { e n e r v a r i e w } , \mathbf { P o t e n t i a l } \mathbf { \Pi } \mathbf { \Pi } \mathrm { A n o m a l i e s } , \mathbf { P o t e n e r a l i a l } \mathbf { \Pi } \mathbf { \Pi } \mathrm { e s } , \mathbf { \Pi } \mathbf { \Pi } ) } \\ { \mathbf { W e a t h e r } \mathbf { \Pi } \mathbf { \Pi } \mathbf { C o n d i t i o n } , \mathbf { V i d e o } \mathbf { \Pi } \mathbf { \Pi } \mathbf { q } \mathbf { u a l i t y } \} \phantom { x x x x x x x x x x x x x x x x } } \end{array}
$$

Here, Scene Overview provides a high-level summary of the scene, including location type (e.g., street, shop, parking lot) and observed activities. Potential Anomalies refers to types of suspicious behaviors that may plausibly occur in the current scene context. Weather Condition captures attributes such as time of day (day/night) and weather (e.g., sunny, rainy). Video Quality summarizes resolution and clarity (e.g., low-resolution, blurred, noisy).

Figure 2: Overview of the proposed PANDA. As shown in the figure, upon receiving a userdefined query, PANDA first performs environment perception and plans a scene-adaptive detection strategy. PANDA then executes the plan with goal-driven heuristic reasoning. When encountering ambiguous cases, PANDA enters a reflection phase, revising its plan and invoking external tools to refine the decision. Throughout the process, PANDA maintains both short-term and long-term Chain-of-Memory (CoM), enabling it to accumulate experience and continually improve over time.

RAG-Based Strategy Planning. With the structured environment context in hand, PANDA proceeds to plan its detection strategy. To avoid hallucinations and improve reliability, this planning is performed via retrieval-augmented generation (RAG) [33], driven by a multimodal large language model (MLLM). First, based on ${ \tt U s e r } _ { \tt q u e r y }$ , PANDA constructs a knowledge base prompt Promptknow and then generates a structured general anomaly knowledge base using the MLLM:

κ $\mathrm { i } _ { a } = \mathrm { M L L M } ( \mathrm { U s e r } _ { \mathrm { q u e r y } } , \mathrm { P r o m p t } _ { \mathrm { t n o w } } ) = \{ \mathrm { E v e n t ~ T y p e } , \mathrm { A n o m a l y ~ \mathrm { R u l e s } } , \mathrm { A p p l i c a t i o n ~ S c e n e s } \} .$ (2)

Here, Event Type indicates anomaly categories specified by the user. Anomaly Rules are detection rules associated with each anomaly type. Application Scenes are contextual environments where anomalies are likely to occur.

For each anomaly type, we predefine $H$ rule-scene pairs to form the knowledge base. PANDA then uses the perceived EnvInfo as a query to retrieve the top- $k$ most relevant anomaly rules:

$$
\mathtt { R u l e s } _ { a } = \mathtt { R e t r i e v e T o p K } ( \mathtt { E n v I n f o } , \kappa _ { a } ) .
$$

Finally, PANDA integrates the ${ \tt U s e r } _ { \tt q u e r y }$ , EnvInfo, and $\mathtt { R u l e s } _ { a }$ to construct a planning prompt $\mathtt { P r o m p t } _ { \mathtt { p l a n } }$ , which is passed to the MLLM to generate the detection strategy plan:

$$
\begin{array} { r l } & { \mathrm { P l a n } _ { \mathrm { s t r a t e g y } } = \mathrm { M L L M } ( \mathrm { P r o m p t } _ { \mathrm { p l a n } } ) } \\ & { \qquad = \{ \mathrm { P r e p r o c e s s i n g , P o t e n t i a l ~ \mathrm { A n o m a l i e s } , } } \\ &  \qquad \mathrm { H e u r i s t i c ~ \mathrm { P r o m p t } \} . } \end{array}
$$

Here, Preprocessing specifies optional visual enhancement steps (e.g., brightness adjustment, denoising, super-resolution). Potential Anomalies refines the anomaly list based on rule relevance and scene understanding. Heuristic Prompt includes step-by-step reasoning instructions for each potential anomaly, enabling the downstream inference module to perform structured, chain-of-thought analysis.

By integrating self-adaptive environment perception and RAG-enhanced strategy planning, PANDA ensures that subsequent anomaly reasoning is goal-driven and context-aware, significantly improving robustness in open-world settings.

# 3.2 Goal-Driven Heuristic Reasoning

The reasoning module serves as the core component of PANDA for analyzing video anomaly events. PANDA supports both offline and online inference modes. In this section, we focus on the offline setting, while the implementation details section will describes the online mode settings.

Under the guidance of the detection strategy plan constructed in subsection 3.1, PANDA performs goal-driven heuristic reasoning using a VLM. Given the Userquery, a clip-level video segment $V _ { \mathrm { c l i p } } = \{ c _ { 1 } , c _ { 2 } , \ldots , c _ { T } \}$ (each video clip $c _ { t }$ contains $s$ video frames), and the Planstrategy, PANDA first applies the preprocessing tools specified in Planstrategy to obtain an enhanced video clip:

$$
\widetilde V _ { \mathrm { c l i p } } = \mathrm { P r e p r o c e s s i n g } ( V _ { \mathrm { c l i p } } ) = \{ \widetilde c _ { 1 } , \widetilde c _ { 2 } , \dots , \widetilde c _ { T } \} .
$$

Next, PANDA constructs a reasoning prompt based on the Planstrategy:

Promptreasoning $=$ {Memo ryl-stepstext , Potential Anomalies, Rulesa, Heuristic Prompt, Enhancement and Reflection Info}.

The fields Potential Anomalies, $\mathtt { R u l e s } _ { a }$ , and Heuristic Prompt are directly inherited from the planning stage. The Enhancement and Reflection Info field incorporates information produced during the self-reflection stage (To be described in subsection 3.3), including tool-based refinements and updated anomaly rules and heuristic prompts. To enhance temporal awareness, PANDA equips a short-term memory component Memor yl-stepstext , which records the past l reasoning steps as textual memory. In addition to textual memory, PANDA also maintains a corresponding visual memory stream Memoryl-stepsvisual , which stores visual frames aligned with the latest $l$ steps, allowing the model to access fine-grained visual cues during inference.

Finally, driven by the potential anomaly targets and enriched contextual knowledge, PANDA performs heuristic reasoning with the following formulation:

$$
\begin{array} { r l } & { \mathtt { R e s u l t } _ { \mathrm { r e a s o n i n g } } = \mathbf { V L M } ( \widetilde { c } _ { t } , \mathtt { M e m o r y } _ { \mathrm { v i s u a l } } ^ { l \mathrm { - s t e p s } } , \mathtt { P r o m p t } _ { \mathrm { r e a s o n i n g } } ) } \\ & { \phantom { a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a } } \\ & { \phantom { a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a } } \\ & { \phantom { a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a } } \\ & { \phantom { a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a } } \\ & { \phantom { a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a } } \\ & { \phantom { a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a } } \\ &  \mathtt { S c o o m e a } \mathtt { a c o m e a } [ 0 , 1 ] , \mathtt { R e a a a s a o a s o n } : ( \mathrm { a b a a a a a a s o n } : \mathrm  a b a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a a \end{array}
$$

Here, Status indicates the result of the VLM judgment: Normal indicates the clip is confidently classified as non-anomalous, Abnormal denotes strong evidence of anomaly, and Insufficient suggests the current information is inadequate to make a definitive judgment. Score is the probability of the existence of an abnormal event for the clip corresponding to each status. Reason is the reason for the status judgment given by the VLM. When the result is Insufficient, PANDA will trigger the reflection mechanism to gather additional context or observations before re-entering the reasoning loop.

# 3.3 Tool-Augmented Self-Reflection

In complex scenarios, PANDA may not be able to make a clear decision on whether a video segment is normal or abnormal. In such ambiguous cases, it returns an Insufficient status, which triggers the reflection module. PANDA adopts a tool-augmented self-reflection mechanism enhanced by a specialized set of tools $\tau = \{ \ t { \circ } { \circ } 1 _ { 1 } , \mathsf { t o o l } _ { 2 } , \ldots , \mathsf { t o o l } _ { n } \}$ for visual content enhancement and auxiliary analysis, including image deblurring, denoising, brightness enhancement, image retrieval, object detection, and web search, etc. These tools assist in gathering additional evidence to support the decision-making process.

Experience-Driven Reflection. Given an Insufficient Reason from the current reasoning step, PANDA first queries its long chain-of-memory (Long CoM, will be introduced in 3.4) to retrieve the most similar history reflection cases:

Experiencereflection $=$ RetrieveTop1(Insufficient Reason, Long CoM).

PANDA then constructs a reflection prompt using video context information, including the Userquery, EnvInfo, Planstrategy, $\mathtt { R u l e s } _ { a }$ , short chain-of-memory (short CoM), Insufficient Reason, and Experiencereflection: $\ddot { \mathrm { P r o m p t } } _ { \mathrm { r e f l e c t i o n } } = \{ \mathrm { U s e r } _ { \mathrm { q u e r y } }$ , EnvInfo, Planstrategy, $\mathtt { R u l e s } _ { a }$ , short CoM, Insufficient Reason, Experiencereflection}. This prompt is fed into the MLLM to analyze the cause of uncertainty and recommend an appropriate reflection plan:

$$
\begin{array} { r l } & { \mathtt { R e s u l t \_ f r e f i e c t i o n } = \mathtt { M L L M } ( \mathtt { P r o m p t \_ t e f i e c t i o n } ) } \\ & { \ = \{ ^ { \mathfrak { n } } \mathrm { I n s u f f i c i e n t \_ } \mathtt { R e a s o n } ^ { \mathfrak { n } } : \langle \cdot \rangle , } \\ & { \ \mathfrak { n } _ { \mathtt { O O } 1 } \mathtt { S \_ t o } \mathtt { U s e } ^ { \mathfrak { n } } : [ \left\{ \mathtt { t o o l } _ { 1 } , \mathtt { p a r a m s } \right\} , \dots , \left\{ \mathtt { t o o l } _ { n } , \mathtt { p a r a m s } \right\} ] , } \\ & { \ \overset { \mathfrak { n } } { \underset { \mathtt { V } \in \mathbb { W } } { \sim } } \ \mathtt { A n o m a l y } \ \mathtt { R u l e } ^ { \mathfrak { n } } : \langle \cdot \rangle , } \\ & { \ \mathfrak { n } _ { \mathtt { V e W \_ H \ e u r i s t i c \_ P r o m p t } } \mathfrak { n } : \langle \cdot \rangle \} . } \end{array}
$$

Here, Insufficient Reason refers to the underlying cause of decision uncertainty, inferred by the MLLM in conjunction with VLM output and contextual information such as environmental cues and anomaly rules. Tools to Use specifies the names of tools used for information enhancement and their corresponding parameters. New Anomaly Rule and New Heuristic Prompt represent the updated anomaly rule and the reformulated heuristic prompt, respectively.

Tool Invocation. PANDA executes the tool functions suggested in the reflection result to enhance both visual and semantic information. The tool invocation process is formulated as:

$$
\begin{array} { r l } & { \mathtt { R e s u l t _ { t o o l \_ \mathrm { a u g m e n t e d } } } = \mathtt { T o o l I n v o k e } \big ( \mathtt { t o o l _ { 1 } } , \dots , \mathtt { t o o l } _ { n } \big ) } \\ & { \phantom { { \mathtt { T e s u l t _ { \mathtt { m e n t } } } } \mathtt { T n f o o l _ { - } } } = \big \{ \mathtt { T e x t _ { \tau } \ E n h a n c e m e n t _ { \tau } } \mathtt { I n f o } , } \\ &  \phantom { { \mathtt { T e s u l t _ { \tau } \ E n u m e n t _ { \tau } } } \mathtt { T n f o } = \widehat { c } _ { t } \cup c _ { s } \big \} . } \end{array}
$$

Here, Text Enhancement Info includes summaries from tool outputs (e.g., detected objects, web search results), while Visual Enhancement Info includes processed video clip $\widehat { c } _ { t }$ and retrieved historical keyframe set $c _ { s } = \{ f _ { 1 } , f _ { 2 } , . . . , f _ { s } \}$ .

Refined Reasoning. PANDA updates the reasoning prompt with the newly acquired textual cues:

$$
\mathrm { P r o m p t } _ { \mathrm { r e a s o n i n g } } ^ { \mathrm { r e f i n e d } } = \mathrm { P r o m p t } _ { \mathrm { r e a s o n i n g } } \cup \left\{ \begin{array} { l l } { \begin{array} { r l r l r l } \end{array} } \end{array} \right.
$$

and re-reasoning the enhanced video clip input:

$$
\begin{array} { r } { \mathtt { R e s u l t } _ { \mathtt { r e a s o n i n g } } ^ { \mathtt { r e f l e c t i o n } } = \mathtt { V L M } ( \widehat { c } _ { t } \cup c _ { s } , \ \mathtt { M e m o r y } _ { \mathrm { v i s u a l } } ^ { l \mathrm { - s t e p s } } , \ \mathtt { P r o m p t } _ { \mathrm { r e a s o n i n g } } ^ { \mathtt { r e f i n e d } } ) . } \end{array}
$$

If the returned status is Normal or Abnormal, PANDA resumes reasoning at the next timestep. If the status remains Insufficient, reflection is re-triggered. To prevent infinite loops, we limit the number of reflection rounds to $r$ . If after $r$ rounds the result is still Insufficient, PANDA assigns a default anomaly score corresponding to the Insufficient status and skips the current segment and continues next timestep.

# 3.4 Self-Improving Chain-of-Memory

To enable PANDA to become increasingly "smarter" over time by accumulating experience through the iterative cycle of reasoning, reflection, and refined reasoning, PANDA equips a self-improving chain-of-memory (CoM) mechanism as shown in Fig. 3. This mechanism enhances both long-term context awareness and consistency in decision-making across video sequences. The CoM comprises two components: short chain-of-memory (short CoM) and long chain-of-memory (long CoM).

Short CoM. In the reasoning stage, short CoM includes both the textual reasoning trace Memorytext l-step s and its visual counterpart Memoryl-stepsvisual , as described in subsection 3.2. In the re{Result1reflection, Result2reflection, . . . , Resultlreflection}. flection stage, short CoM is represented by the set of past reflection outputs: Resulthistoryreflection $=$

Figure 3: Illustration of Self-Improving Chain-of-Memory.

Long CoM. PANDA also maintains a temporally evolving long CoM: Long-CoM $=$ $\{ M _ { 1 } , \bar { M } _ { 2 } , \dots , M _ { T } \}$ where each memo, Resultreflection, $M _ { t }$ me step . This str $t$ encapsulates three key outputs:cture ensures that PANDA retains $M _ { t } = \mathrm { \{ R e s u l t _ { r e a s o n i n g } } $ $\mathtt { R e s u l t } _ { \mathrm { r e a s o n i n g } } ^ { \mathrm { r e f i n e d } } \Big \}$   
a complete trace of all decision stages—initial reasoning, reflective analysis, and post-reflection decisions. At the start of a video, LongCoM is empty by design, and PANDA relies on ShortCoM’s local window memory for initial reasoning and reflection. As more clips are processed, LongCoM gradually accumulates traces, supporting memory-consistent reasoning and reflection planning. With this self-improving chain-of-memory, PANDA leverages accumulated historical experience to inform both reasoning and reflection, leading to progressively more stable and accurate anomaly detection over time.

# 4.2 Comparison with State-of-the-Art Methods

Table 1 compares the performance of PANDA against state-of-the-art specialized VAD methods, including both training-dependent and training-free methods. As shown, PANDA significantly outperforms all existing training-free baselines across all four datasets, even under online settings.

On the UBnormal dataset, which adopts an open-set evaluation protocol where test-time anomalies are unseen during training, PANDA surpasses both training-dependent and training-free approaches. This highlights PANDA’s strong generalization capabilities.

PANDA also exhibits notable advantages on CSAD, the complex-scene benchmark introduced in this work, where traditional methods tend to fail under low-quality or temporally extended anomalies. PANDA’s superior performance across diverse datasets and conditions demonstrates its robustness and effectiveness as a general-purpose solution for real-world video anomaly detection.

# 4.3 Analytic Results

Analysis of reflection round $r$ . Table 2(a) shows the effect of varying the number of reflection rounds $r$ on PANDA’s performance. We observe that performance improves gradually when increasing $r$ from 1 to 5. Although $r \ = \ 5$ yields a slight additional improvement compared to $r \ = \ 3$ , it introduces more computational overhead due to repeated tool invocation and reasoning steps. To balance efficiency and effectiveness, we adopt $r = 3$ as the default setting in all experiments.

Analysis of rules number $k$ . Table 2(b) analyses the influence of the number of retrieved rules $k$ used during RAG-based anomaly strategy planning. When too few rules are retrieved (e.g., $k = 1 ,$ ), the system lacks diverse contextual cues to support robust reasoning, resulting in performance degradation.

Table 2: Key hyperparameter analyses on the UCF-Crime dataset. (a) Analysis of reflection round $r$ . (b) Analysis of rules number $k$ . (c) Analysis of short   
Table 3: Ablation study on the capability of PANDA. Planning refers to the self-adaptive scene-aware detection strategy planning, which contains detection planning, adaptive environment perception, and RAG with anomaly knowledge. Reflection denotes the tool-augmented self-reflection mechanism. Memory corresponds to the chain-of-memory module, encompassing both short-term and long-term components.   
Conversely, setting $k$ too high may introduce noisy or irrelevant rules that dilute reasoning quality.   
Finally, PANDA achieves optimal performance when setting $k = 5$ .

Analysis of short CoM length $l .$ . Table 2(c) analyzes the impact of varying the short CoM length $l$ during the reasoning phase. The best performance is achieved when $l = 5$ . When the memory length is reduced to $l = 1$ , performance drops noticeably due to insufficient temporal information, which limits the model’s ability to leverage recent reasoning traces. On the other hand, increasing the memory length to $l = 9$ also leads to performance degradation, likely because excessive memory introduces historical noise that distracts from the current decision-making process.

Ablation Study. Table 3 presents an ablation study examining the contribution of each core capability in PANDA, including self-adaptive scene-aware strategy planning (Planning), tool-augmented self-reflection (Reflection), and chain-of-memory (Memory). The third row serves as the baseline, where PANDA performs direct reasoning solely based on the user-defined query, without planning, reflection, and memory modules. As shown, the performance is relatively poor, with an AUC of $7 5 . 2 5 \%$ . Equipping PANDA with the planning capability yields a substantial improvement of $+ 5 . 1 2 \%$ in AUC. This demonstrates the effectiveness of scene perception, rule retrieval via RAG, and contextaware strategy plans in inspiring the potential of PANDA. Adding the reflection module further improves performance by $+ 2 . 2 6 \%$ , suggesting that the self-reflection mechanism, enhanced by the integration of external tools, expands PANDA’s capability to resolve challenging and ambiguous cases. Finally, incorporating the memory mechanism results in another $+ 2 . 2 6 \%$ gain, validating the effectiveness of the chain-of-memory design. This module enables PANDA to accumulate experience across time and use it to refine decisions. In summary, each of PANDA’s capabilities plays a vital role in enabling generalizable and reliable anomaly detection. The synergistic integration of all modules empowers PANDA as a highly capable agentic AI engineer for generalized VAD. For the ablation study on the key components corresponding to each capability, please refer to the Subsection C.1 in the supplementary material.

# 4.4 Qualitative Results

Figure 4 shows a visualized example from the UCF-Crime test set to illustrate PANDA’s reasoningreflection process. The left side of the figure shows the anomaly score curve over time. On the right, we visualize PANDA’s internal reasoning and reflection process. When the model encounters uncertainty and cannot confidently determine whether an anomaly is present, it transitions into the reflection phase. PANDA first analyzes the reason behind the insufficient status from the reasoning stage, and then invokes external tools to acquire complementary information to support decisionmaking. This case highlights PANDA’s capacity for progressive self-refinement and dynamic tool invocation, demonstrating its effectiveness in tackling complex, real-world video anomaly detection scenarios. For more visualization samples, please refer to the Supplementary Material.

Figure 4: Visualization of qualitative results on UCF-Crime. On the left is a visualization of the anomaly score curve. The right side shows the specific reasoning and reflection process of PANDA.

# B Additional Methodological and Experimental Details

# B.1 Visualization of the PANDA Detailed Pipeline

Figure 5 presents a visualized case study on a test example from the UCF-Crime dataset, illustrating the detailed execution process of PANDA across its core components: anomaly knowledge base construction, self-adaptive scene-aware strategy planning, goal-driven heuristic reasoning, tool-augmented self-reflection, and the self-improving chain-of-memory mechanism.

# B.2 Clarification on Evaluation Modes and SOTA Comparison

In Table 1 of the main paper, we distinguish between offline and online settings based on whether future information is utilized when reasoning over a given frame or clip. If future information is accessed, the method is considered offline; otherwise, it falls under the online setting. For offline evaluation, we follow the SOTA methods AED-MAE, LAVAD, and AnomalyRuler, which are compared in Table 1 of the main paper, and apply temporal smoothing (mean filtering, window ${ \mathrm { s i z e } } { = } 1 0 $ ) on the final anomaly scores.

Among the compared methods, Holmes-VAU is a fine-tuned VLM-based approach that leverages detailed anomaly annotations via instruction tuning. It was originally evaluated only on UCF-Crime and XD-Violence. Its results on UBnormal and CSAD are reproduced by us, without any re-training, using its publicly released model. As seen in Table 1 of the main paper, PANDA significantly outperforms Holmes-VAU on UBnormal, an open-set dataset that includes unseen anomaly types. While Holmes-VAU slightly surpasses PANDA in online mode on CSAD, this is primarily due to CSAD including a large number of videos derived from UCF-Crime and XD-Violence—the original training sets of Holmes-VAU. Notably, PANDA still achieves superior performance under the offline setting, underscoring its strong generalization capability. These results demonstrate the limitations of relying solely on fine-tuned VLMs when facing domain shift and complex real-world conditions. Additionally, we report new evaluation results for three prominent training-free baselines: ZS-CLIP, LLaVA-1.5, and LAVAD, on UBnormal and CSAD. PANDA consistently and substantially outperforms all of them across both datasets. Together, these experimental results reinforce the strength of PANDA as a generalist, fully automated VAD agent, capable of adapting its reasoning to scene-specific conditions without supervision or hand-crafted engineering.
