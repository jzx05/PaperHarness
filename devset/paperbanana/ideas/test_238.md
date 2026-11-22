# 3. Proposed Approach

## Figure caption (what the figure must convey)

Figure 1: Overview of Reference SRG Generation. Given the textual description of question, an expert-designed textual rubric for student sketch performance evaluation, and golden standard reference sketches; Agent 1 processes the information and extracts SRG components and builds Level 4 Bloom’s taxonomy ordered SRG (Bloom level ) to set the Gold standard for further evaluation and sketch modification.

## Method section

# 3 Proposed Approach

We present SKETCHMIND, a cognitively grounded, multi-agent framework for evaluating and improving scientific sketches through iterative, feedback-driven modification. SKETCHMIND is anchored in Bloom’s Taxonomy [13], a hierarchical model of cognitive processes ranging from recall to creative synthesis. By modeling sketches as semantic structures called SRGs, SKETCHMIND align student-generated content with domain rubrics and provide interpretable, formative feedback across cognitive levels.

# 3.1 Cognitive Framework: Bloom’s Taxonomy in Sketch Understanding

Bloom’s Taxonomy structures learning objectives into six ascending levels of cognitive complexity [6]:

$$
\mathcal { B } = \{ \mathrm { R e m e m b e r } , \mathrm { U n d e r s t a n d } , \mathrm { A p p l y } , \mathrm { A n a l y z e } , \mathrm { E v a l u a t e } , \mathrm { C r e a t e } \} .
$$

These range from basic recall of knowledge (REMEMBER) to the synthesis of novel ideas (CREATE). This cognitive hierarchy has long served as a foundation in science education for designing assessments and scaffolding learning [13]. Prior work further shows that aligning instructional technologies with Bloom’s levels supports measurable gains in higher-order thinking [8]. In SKETCHMIND, scientific sketches are not merely visual representations but are conceptualized as cognitive artifacts that externalize learners’ mental models. To operationalize this, we annotate each node (concept) and edge (relation) in the SRG with a Bloom level, a process we call Bloom-Level Annotation. This provides a fine-grained measure of the depth of conceptual engagement demonstrated by the student.

To implement this systematically, rubric statements are parsed to extract key verbs and criteria, which are then mapped to Bloom levels using a curated lexicon [24]. The resulting numeric levels (1 for REMEMBER through 6 for CREATE) are encoded as attributes on SRG nodes and edges. These attributes directly support semantic similarity scoring, nuanced evaluation, and feedback generation.

Pedagogical Integration. Each gold-standard SRG is labeled at the level of its highest Bloom demand. Student sketches are then evaluated by comparing the Bloom-level annotations of their SRGs against this reference. This supports both diagnostics (identifying the highest level achieved) and adaptive feedback. For example, if a student’s sketch demonstrates UNDERSTAND, the system can generate targeted textual feedback or visual hints nudging them toward APPLY. Such progressionoriented scaffolding is consistent with educational research showing that adaptive support aligned with Bloom’s hierarchy fosters deeper learning in STEM domains [13, 8].

A schematic illustration (see Fig. 1) depicts this process: a rubric statement (e.g., “Develop a model to explain the transfer of thermal energy”) maps to an SRG nodes of (FASTER_MOTION) and (WATER_PARTICLE_HOT), which are then assigned a Bloom level (UNDERSTAND). This visual link between task, rubric, SRG structure, and Bloom’s hierarchy enhances transparency for both learners and instructors.

# 3.2 Sketch Reasoning Graphs (SRGs)

We define an SRG as a cognitively annotated semantic graph extracted from a sketch:

$$
f _ { \mathrm { S R G } } ( x ) = G = ( V , E , \ell , \lambda ) ,
$$

where $x \in \mathcal { Z }$ is a sketch image, $V \subseteq C$ are concepts from ontology $\mathcal { O } = ( C \mathrm { o n c e p t } , R e l a t i o n )$ , $E \subseteq V \times V$ are directed relations such as causality, and $\ell : V \to B$ maps each node to a Bloom level. The annotation function $\lambda : V \cup E \to \mathcal { E }$ captures visual and textual evidence $( \mathcal { E } )$ supporting the cognitive label.

We treat both the representative gold standard reference sketch for given task $r$ and the student drawn sketch $x$ as inputs to this mapping, producing a reference graph $G _ { o }$ and a student graph $G _ { s }$ respectively. Importantly, the Bloom level annotations are central to how these graphs are constructed and interpreted throughout the system.

# 3.3 Agent Roles

SKETCHMIND comprises four agents, each of which contributes to the construction, interpretation, or refinement of SRGs for a Bloom-aligned assessment prediction:

Agent 1: Rubric Parser. Agent 1 in SKETCHMIND performs a static analysis of the representative gold standard reference sketch and rubric for given task $r$ to construct $G _ { o }$ , the gold-standard SRG. This process includes explicit mapping of each rubric concept to a Bloom level using expert annotations. For example, components that recall facts are labeled REMEMBER, while those requiring functional understanding or multi-step reasoning are labeled APPLY or ANALYZE. This Bloom-informed rubric becomes the benchmark for evaluating conceptual depth. Figure 1 delineates the SRG creation from the given question, textual rubric and gold standard reference sketch. Agent 1 not only generates gold-standard $G _ { o }$ but also provides reverse mappings $\phi$ to create visuals from cognitive concepts for the target question. These reverse mappings will be used by subsequent agents to provide visual support and sketch modification for improved learning.

# Red dye diffusion (ID#:042.03-e02)

Figure 1: Overview of Reference SRG Generation. Given the textual description of question, an expert-designed textual rubric for student sketch performance evaluation, and golden standard reference sketches; Agent 1 processes the information and extracts SRG components and builds Level 4 Bloom’s taxonomy ordered SRG (Bloom level ) to set the Gold standard for further evaluation and sketch modification.

Agent 2: Perception. Agent 2 in SKETCHMIND applies a MLLM to infer the student SRG $G _ { s }$ from the sketch image $x$ . Beyond identifying visual elements, it infers semantic roles and Bloom levels using MLLM directly. For instance, correctly labeling a diagram element might reflect UNDERSTAND, whereas indicating a dynamic interaction (e.g., force, flow) might reflect APPLY or higher. Thus, Agent 2 directly constructs the cognitive structure of the student’s mental model. Figure 2 delineates the sample student drawn sketch and Agent 2’s perceived SRG, which is then further used for cognitive alignment by Agent 3.

Figure 2: Sample sketch drawn by student and Agent 2 to extract perceived SRG. (a) student’s drawn sketch, (b) Agent 2’s perceived SRG based on the given sketch.

Agent 3: Cognitive Alignment Evaluator. Agent 3 in SKETCHMIND compares $G _ { s }$ to $G _ { o }$ , computing structural and semantic similarity while analyzing Bloom-level mismatches. To get the similarity score, it first computes the ontology-based node alignment in such a way that for each pair $( v _ { s } , v _ { o } ) \in V _ { s } \times V _ { o }$ , it calculates weight $w ( \bar { v _ { s } } , v _ { o } )$ as:

$$
\begin{array} { r } { w ( v _ { s } , v _ { o } ) = \alpha \cdot \mathrm { s i m } _ { \mathcal { O } } ( v _ { s } , v _ { o } ) + ( 1 - \alpha ) \cdot \mathbb { I } [ \ell ( v _ { s } ) = \ell ( v _ { o } ) ] , } \end{array}
$$

where $\mathrm { s i m } _ { \mathscr { O } }$ is semantic similarity from ontology $\mathcal { O }$ . The summation of these weights is then normalized by the number of total nodes in both graphs to get the overall semantic similarity:

$$
f _ { O A } ( V _ { s } , V _ { o } ) = \frac { 1 } { | V _ { s } + V _ { o } | } \sum _ { ( v _ { s } , v _ { o } ) \in \mathrm { a l i g n } } w ( v _ { s } , v _ { o } ) .
$$

The similarity score $S \in [ 0 , 1 ]$ is defined as:

$$
S ( G _ { s } , G _ { o } ) = 1 - \left( \gamma _ { 1 } \cdot \frac { f _ { G E D } ( G _ { s } , G _ { o } ) } { Z } + \gamma _ { 2 } \cdot ( 1 - f _ { O A } ( V _ { s } , V _ { o } ) ) \right) ,
$$

where $f _ { G E D }$ is function to calculate graph-edit distance (node/edge insertions, deletions, substitutions) noramlized by $Z$ (total number of edges and nodes in both graphs), $f _ { O A }$ measures semantic alignment via ontology-based node similarity, and weights $\gamma _ { 1 } , \gamma _ { 2 }$ are calibrated on a training set. Notably, both the edit and alignment components consider Bloom-level mismatches as part of the error cost, penalizing regressions in cognitive complexity. It then computes the dominant Bloom level expressed in the sketch as:

$$
\hat { y } = \mathrm { m o d e } \{ \ell ( v ) \mid v \in V _ { s } \cap V _ { o } \iff S ( G _ { s } , G _ { o } ) > \tau \} ,
$$

where $\tau$ is the minimum similarity threshold pre-defined to extract overlapping features. This highlights any regression in complexity (e.g., if a concept expected at ANALYZE is represented at only REMEMBER). These mismatches guide the diagnosis of underdeveloped concepts, forming the basis for targeted, Bloom-aligned feedback.

# Similarity Score from Agent 3 and Textual Feedback from Agent 4

Figure 3: Cognitive alignment score and feedback for the perceived SRG (See Figure 2) generated by Agent 3 after similarity score calculations.

Agent 4: Feedback Generator and Sketch Modification. Agent 4 in SKETCHMIND initiates a feedback loop when the similarity score $S ( G _ { s } , G _ { o } )$ falls below a threshold $\tau$ (pre-defined to determine skecth proficiency). In our case, the curriculum expert defined three levels of proficiencies (Beginning, Developing, and Proficient) as can be seen in Figure 1b. $\tau$ value is carefully calculated for each level and used by the agent. The agent identifies missing or misaligned nodes and edges, and traces each to its expected Bloom level. Using a trained reverse mapping $\phi \colon ( v , e ) $ VisualHint, Agent 4 generates cognitively aligned suggestions. For instance, if a student omits a causal interaction labeled ANALYZE, the system may overlay an arrow with a textual prompt like “What causes this effect?”. Below is the step-wise procedure of the sketch revision loop: Given $G _ { o }$ and $x ^ { ( 0 ) }$ :

1. Compute $G _ { s } ^ { ( t ) } = f _ { \mathrm { S R G } } ( x ^ { ( t ) } )$ .

2. If $S ( G _ { s } ^ { ( t ) } , G _ { o } ) \ge \tau$ , exit loop.

3. Identify deficient elements:

$$
\Delta ^ { ( t ) } = \left\{ v \in V _ { s } \ | \ v \notin \mathrm { a l i g n e d } \mathrm { n o d e s } \right\} \cup \left\{ e \in E _ { s } \ | \ e \notin E _ { o } ^ { ( t ) } \right\} .
$$

4. Use reverse mapping $\phi : ( v , e ) \to$ visual hint generated by Agent 1 to provide visual suggestions H (t).

5. Render $H ^ { ( t ) }$ on sketch canvas and generate Python code to modify the canvas and run locally.

6. Modify the canvas with updated overlay and prompting student to revise $x ^ { ( t ) }  x ^ { ( t + 1 ) }$ .

7. Repeat until $S \geq \tau$ or maximum iterations $T _ { \mathrm { m a x } }$ reached.

This sketch revision loop directly scaffolds the student toward higher-order cognitive tasks, iterating until the revised sketch meets conceptual fidelity (Modified SRG with additional node and updated sketch using the Python toolkit for the sample image given in Fig. 4). SKETCHMIND is designed to adaptively scaffold students across diverse ability levels. If a sketch yields an incoherent or low-complexity SRG (e.g., all nodes at REMEMBER), Agent 4 shifts focus to guided reconstruction, layering in increasingly complex prompts. The evaluator distinguishes perceptual errors from conceptual ones by analyzing visual evidence $\lambda$ , ensuring the feedback remains diagnostic rather than punitive. By explicitly modeling Bloom’s cognitive hierarchy at each stage of analysis—from rubric parsing to feedback generation SKETCHMIND transforms sketch-based assessment into a learning-oriented, interpretable, and cognitively aligned process. SKETCHMIND positions sketching not just as a representational task but as an active, assessable pathway for scientific reasoning and growth.

Figure 4: Sample modified SRG based on the given score from Agent 3 and feedback from Agent 4 and updated sketch with embedded python toolkit.

(b) Agent 4’s updated sketch for perceived feedback
