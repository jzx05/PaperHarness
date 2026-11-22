# 3 Methodology

## Figure caption (what the figure must convey)

Figure 2: System overview of the KARMA multi-agent architecture. Each agent is an LLM-driven module tasked with specific roles such as ingestion, summarization, entity recognition, relationship extraction, conflict resolution, and final evaluation.

## Method section

# 3 Methodology

In this section, we introduce KARMA, a hierarchical multi-agent system (see Figure 2) that leverages specialized LLMs to perform end-to-end KG enrichment. Our approach decomposes the overall task into modular sub-tasks, ranging from document ingestion to final KG integration, each handled by an independent LLM-based agent. We first present a formal problem formulation and then detail the design and mathematical foundations of each agent within the pipeline.

# 3.1 Problem Formulation

Let $\mathcal { G } = ( V , E )$ denote an existing KG, where $V$ is the set of entities (e.g., genes, diseases, drugs) and $E$ the set of directed edges representing relationships. Each relationship is defined as a triplet $t = ( e _ { h } , r , e _ { t } )$ with $e _ { h } , e _ { t } \in V$ and $r$ specifying the relation type (e.g., treats, causes). We are provided with a corpus of unstructured publications $\mathcal { P } = p _ { 1 } , \ldots , p _ { n }$ . The objective is to automatically extract novel triplets $t \not \in E$ from each document $p _ { i }$ and integrate them into $\mathcal { G }$ to form an augmented graph $\mathcal { G } _ { \mathrm { n e w } }$ .

$$
{ \mathcal { G } } _ { \mathrm { n e w } } = { \mathcal { G } } \cup \bigcup _ { i = 1 } ^ { n } { \mathcal { K } } _ { i } , { \mathrm { w h e r e } } { \mathcal { K } } _ { i } = { \mathrm { E x t r a c t } } ( p _ { i } ) ,
$$

where $\operatorname { E x t r a c t } ( p _ { i } )$ is the set of valid triplets obtained from publication $p _ { i }$ . To maintain consistency and accuracy, each candidate triplet is evaluated by an LLM-based verifier prior to integration.

# 3.2 System Overview

KARMA comprises multiple LLM-based agents operating in parallel under the orchestration of a Central Controller. Each agent uses specialized prompts, hyper-parameters, and domain knowledge to optimize its performance. In KARMA, we define a set of agents (B):

• Ingestion Agents (IA): Retrieve and normalize input documents (B.3).   
• Reader Agents (RA): Parse and segment relevant text sections (B.4).   
• Summarizer Agents (SA): Condense relevant sections into shorter domain-specific summaries (B.5).   
• Entity Extraction Agents (EEA): Identify and normalize topic-related entities (B.6).   
• Relationship Extraction Agents (REA): Infer relationships between entities (B.7).   
• Schema Alignment Agents (SAA): Align entities and relations to KG schemas (B.8).   
• Conflict Resolution Agents (CRA): Detect and resolve logical inconsistencies with existing knowledge (B.9).   
• Evaluator Agents (EA): Aggregate multiple verification signals and decide on final integration (B.10,B.11,B.12).

# 3.3 Ingestion Agents (IA)

The Ingestion Agents are LLM-based modules specialized in document retrieval, format normalization, and metadata extraction. Let $p _ { i }$ be a raw publication. IA includes:

$$
\operatorname { I A } ( p _ { i } ) = { \Big ( } { \mathrm { n o r m a l i z e } } ( p _ { i } ) , { \mathrm { m e t a d a t a } } ( p _ { i } ) { \Big ) } ,
$$

where normalize $\left( { p _ { i } } \right)$ uses an LLM prompt $P _ { \mathrm { i n g e s t } }$ to handle complexities like OCR errors, or structural inconsistencies. The output is a standardized textual representation plus key metadata (journal, date, authors, etc.). This representation is then placed into a data queue for Reader Agents.

# 3.4 Reader Agents (RA)

Reader Agents parse normalized text into coherent segments (abstract, methods, results, ect.) and filter out irrelevant content. Let $p _ { i } ^ { \prime }$ be the normalized document. RA splits $p _ { i } ^ { \prime }$ into $\{ s _ { 1 } , s _ { 2 } , \ldots , s _ { m _ { i } } \}$ . Each segment $s _ { j }$ is assigned a relevance score $R ( s _ { j } )$ by:

$$
R ( s _ { j } ) = \operatorname { L L M } _ { \operatorname { r e a d e r } } \left( s _ { j } , \mathcal { G } \right) ,
$$

where $\mathrm { L L M } _ { \mathrm { r e a d e r } }$ is prompted with domain-specific instructions to assess the segment’s biomedical significance relative to the current KG $\mathcal { G }$ . RA discards segments if $R ( s _ { j } ) < \delta$ , where $\delta$ is a domaincalibrated threshold. Surviving segments are passed along to Summarizer Agents.

# 3.5 Summarizer Agents (SA)

To reduce computational overhead, each RA segment $s _ { j }$ is condensed by Summarizer Agents into a concise representation $u _ { j }$ . Formally, we define:

$$
u _ { j } = \mathrm { L L M } _ { \mathrm { s u m m } } \left( s _ { j } , P _ { \mathrm { s u m m } } \right) ,
$$

where $P _ { \mathrm { s u m m } }$ is a prompt for LLM to retain critical entities, relations, and domain-specific terms. This summarization ensures Entity Extraction Agents and Relationship Extraction Agents receive textual inputs that are both high-signal and low-noise.

# 3.6 Entity Extraction Agents (EEA)

LLM-Based NER. Each summary $u _ { j }$ is routed to an LLM-based NER pipeline that identifies mentions of topic-related entities. Define:

$$
E ( u _ { j } ) = \mathrm { L L M } _ { E } \left( u _ { j } , P _ { E } \right) \odot D _ { E } ,
$$

where $\mathrm { L L M } _ { E }$ is an specialized entity-extraction LLM with prompt $P _ { E }$ , and $\odot D _ { E }$ indicates a dictionary/ontology-based filtering. This step filters out false positives and normalizes entity mentions to canonical forms (e.g., mapping “acetylsalicylic acid” to “Aspirin”).

Entity Normalization. Let $e$ be a raw entity mentioned from $E ( u _ { j } )$ . We map $e$ to a normalized entity $\hat { e } \in V$ by minimizing a distance function in a joint embedding space:

$$
\hat { e } = \underset { v \in V } { \arg \operatorname* { m i n } } \ d \big ( \phi ( e ) , \psi ( v ) \big ) ,
$$

where $\phi$ maps textual mentions to embeddings (using, e.g., a BERT-based model), and $\psi$ maps known KG entities to the same embedding space. The distance metric $d ( \cdot , \cdot )$ can be cosine distance or a domain-specific measure. Any entity with $\operatorname* { m i n } _ { v \in V }$ $d ( \phi ( e ) , \psi ( v ) ) > \rho$ is flagged as new and added to the set of candidate vertices $V ^ { + }$ .

# 3.7 Relationship Extraction Agents (REA)

After entity normalization, each pair $( \hat { e } _ { i } , \hat { e } _ { j } )$ within summary $u _ { j }$ is fed to an LLM-based classifier:

$$
\begin{array} { r } { p ( r \mid \hat { e } _ { i } , \hat { e } _ { j } , u _ { j } ) = \mathrm { L L M } _ { R } \big ( \hat { e } _ { i } , \hat { e } _ { j } , u _ { j } , P _ { R } \big ) , } \end{array}
$$

where $p ( r | \cdot )$ is the probability distribution over possible relationships $r \in \{ r _ { 1 } , \ldots , r _ { K } \}$ . The prompt $P _ { R }$ instructs the LLM to focus on domain relationship candidates. We select any relationship $r$ for which $p ( r | \hat { e } _ { i } , \hat { e } _ { j } ) \geq \theta _ { r }$ and form a triplet $( \hat { e } _ { i } , r , \hat { e } _ { j } )$ . In certain passages, more than one relationship can be implied. We allow multi-label predictions by setting an indicator variable:

$$
I ( r ) = \mathbb { I } \{ p ( r \mid { \hat { e } } _ { i } , { \hat { e } } _ { j } ) \geq \theta _ { r } \} ,
$$

Hence, $\mathcal { R } ( u _ { j } )$ is the set of triplets $( \hat { e } _ { i } , r , \hat { e } _ { j } )$ such that $I ( r ) = 1$ .

# 3.8 Schema Alignment Agents (SAA)

If a new entity $v \in V ^ { + }$ or a new relation $r$ does not match existing KG types, the Schema Alignment Agent performs a domain-specific classification. For entities, the SAA solves:

$$
\tau ^ { * } = \underset { \tau \in \mathcal { T } } { \arg \operatorname* { m a x } } ~ \mathrm { L L M } _ { \mathrm { S A A } } \left( v , \tau , P _ { \mathrm { a l i g n } } \right) ,
$$

where $\tau$ is the set of valid entity types (Disease, Drug, Gene, etc.), and LLMSAA estimates the probability that $v$ belongs to type $\tau$ . A similar approach is used for mapping new relation $r$ to known KG relation types. If no suitable match exists, the SAA flags $v$ or $r$ as candidate additions for review.

# 3.9 Conflict Resolution Agents (CRA)

New triplets can contradict previously established relationships. Let $\boldsymbol { t } = \left( \boldsymbol { \hat { e } } _ { h } , r , \boldsymbol { \hat { e } } _ { t } \right)$ be a newly extracted triplet, and let $t ^ { \prime } = ( \hat { e } _ { h } , r ^ { \prime } , \hat { e } _ { t } )$ be a conflicting triplet in $\mathcal { G }$ if $r$ is logically incompatible with $r ^ { \prime }$ . We define:

$$
{ \mathrm { c o n f i c t } } ( t , \mathcal { G } ) = \ \left\{ 1 , \quad \mathrm { i f } \exists t ^ { \prime } { \mathrm { t h a t } } { \mathrm { c o n t r a d i c t s } } t , \right.
$$

The CRA uses an LLM-based debate prompt:

$$
\mathrm { L L M } _ { \mathrm { C R A } } ( t , t ^ { \prime } ) ~ \to ~ \{ \mathrm { A g r e e , C o n t r a d i c t } \} ,
$$

If $\mathrm { L L M _ { C R A } }$ yields Contradict, $t$ is then discarded or queued for manual expert review, depending on the system’s confidence.

# 3.10 Evaluator Agents (EA)

Finally, the Evaluator Agents aggregate multiple verification signals and compute global confidence $C ( t )$ , clarity $C l ( t )$ , and relevance $R ( t )$ for each triplet $t$ .

$$
\begin{array} { r l r } & { } & { \mathrm { C o n f i d e n c e : ~ } C ( t ) = \sigma \Bigl ( \sum \alpha _ { i } v _ { i } ( t ) \Bigr ) , } \\ & { } & { \mathrm { C l a r i t y : ~ } C l ( t ) = \sigma \Bigl ( \sum \beta _ { j } c _ { j } ( t ) \Bigr ) , } \\ & { } & { \mathrm { R e l e v a n c e : ~ } R ( t ) = \sigma \Bigl ( \sum \gamma _ { k } r _ { k } ( t ) \Bigr ) , } \end{array}
$$

where $\begin{array} { r } { \sigma ( x ) = \frac { 1 } { 1 + e ^ { - x } } } \end{array}$ and $\{ \alpha _ { i } , \beta _ { j } , \gamma _ { k } \}$ reflect the trustworthiness of each verification source, and $v _ { i } , c _ { j } , r _ { k }$ are verification signals for confidence, clarity, and relevance respectively. We finalize $t$ for integration using the mean score:

$$
{ \mathrm { i n t e g r a t e } } ( t ) = { \left\{ \begin{array} { l l } { 1 , } & { { \mathrm { i f ~ } } { \frac { C ( t ) + C l ( t ) + R ( t ) } { 3 } } \geq \Theta } \\ { 0 , } & { { \mathrm { o t h e r w i s e } } . } \end{array} \right. }
$$

Altogether, this multi-agent pipeline, fully powered by specialized LLMs in each stage, enables robust, scalable, and accurate enrichment of large-scale KG. Future extensions can easily incorporate new domain ontologies, additional specialized agents, or updated LLM prompts as tasks continues to evolve.
