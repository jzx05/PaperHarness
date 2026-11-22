# 3 Methodology

## Figure caption (what the figure must convey)

Figure 2: The workflow of SPICED, a synaptic homeostasis-inspired framework for continual EEG decoding. (a) Synaptic network initialization: Constructing individual-specific nodes and initial feature-based synaptic connections. (b-e) Adaptive synaptic dynamics for novel subjects: (b) Synaptic node incorporation: Incremental integration of new individuals; (c) Critical memory reactivation: Replay of critical task-related memories; (d) Synaptic consolidation: Selective strengthening of task-relevant connections; (e) Synaptic renormalization: Global downscaling of synaptic strengths. (f) Expanded network evolution: Expanded synaptic network after continual individual adaptations.

## Method section

# 3 Methodology

# 3.1 Overview

To emulate synaptic homeostasis in the human brain, we consider each subject as a distinct domain and represent individuals as nodes with one-to-one correspondence to record their unique information (e.g., individual ID, initial feature (i.e., handcrafted features), corresponding model, replayed samples, and synaptic connections). Formally, given multiple labeled individual domains (i.e., source domain) $\mathcal { D } _ { S } \mathrm { = } \{ \mathcal { X } _ { S } ^ { i } , \mathcal { V } _ { S } ^ { i } \} _ { i = 1 } ^ { \mathcal { N } _ { S } }$ with $\mathcal { N } _ { S }$ subjects, we first utilize the labeled source domain data to pretrain an EEG model and initialize the synaptic network as illustrated in Fig. 2(a). Specifically, we calculate and store each individual’s initial feature by extracting features across the time, frequency, and time–frequency domains, with detailed descriptions provided in the Appendix A. We measure inter-nodes initial feature similarity via weighted cosine similarity described as follows:

$$
\mathcal { S } ( x _ { i } , x _ { j } ) = \frac { \omega _ { \mathrm { t } } \sin ( x _ { i } ^ { t } , x _ { j } ^ { t } ) + \omega _ { \mathrm { f } } \sin ( x _ { i } ^ { f } , x _ { j } ^ { f } ) + \omega _ { \mathrm { t f } } \sin ( x _ { i } ^ { t f } , x _ { j } ^ { t f } ) } { \omega _ { \mathrm { t } } + \omega _ { \mathrm { f } } + \omega _ { \mathrm { t f } } }
$$

where $x ^ { t }$ , $x ^ { f }$ , $x ^ { t f }$ denote the EEG features vectors in the time, frequency and time-frequency domains,respectively, and $\omega _ { \mathrm { t } } , \omega _ { \mathrm { f } } , \omega _ { \mathrm { t f } }$ denote their corresponding weights. We define a connection threshold $\xi$ , such that synaptic connections are established between nodes whose pairwise similarity exceeds $\xi$ , with initial synaptic strength $s _ { i j }$ set to 1. Based on inter-nodes similarity, we perform node-wise initialization of the source synaptic network. Then, given multiple unlabeled sequential individual target domains $\mathcal { D } _ { T } \mathbf { = } \{ \mathcal { X } _ { T } ^ { i } \} _ { i = 1 } ^ { \tilde { \mathcal { N } _ { T } } }$ comprising $\mathcal { N } _ { T }$ subjects, SPICED continuously adapts to unseen individual target domains by expanding its synaptic network through: (i) incremental node integration, (ii) critical memory reactivation, and (iii) balanced synaptic consolidation-renormalization, as illustrated in Fig. 2(b-e). Following BrainUICL [51], after each adaptation to a new individual, we store high-confidence pseudo-labels and its corresponding model in individual-specific synaptic nodes for further memory replay. Notably, we preserve all labeled samples from source-domain individuals in their corresponding synaptic nodes. Through continuous integration of new nodes and assimilation of novel knowledge, the synaptic network progressively enhances its robustness shown in Fig. 2(f). Meanwhile, with the interplay of synaptic consolidation and renormalization, critical memories are continuously consolidated while redundant noisy memories are progressively suppressed during continual decoding.

# 3.2 Synaptic Network Initialization

To validate the effectiveness of our SPICED framework, we utilize identical EEG-based model architectures for each downstream EEG task. Specifically, the model integrates a feature extractor for capturing EEG features, a temporal encoder for learning temporal dependencies from EEG sequences, and a classifier adapted to the output requirements of different downstream tasks. Prior to synaptic network initialization, we pre-train the task-specific EEG model on source domains. The detailed model architecture and pre-training process are described in the Appendix B. For each source domain individual, we initialize their synaptic nodes by storing their initial feature, labeled samples, and the pre-trained model. Subsequently, we selectively establish synaptic connections between nodes based on pairwise weighted cosine similarity, and store the synaptic information (e.g., similarity and synaptic strength) for subsequent processing.

# 3.3 Synaptic Node Incorporation

Upon the arrival of a new individual, we first initialize its personal synaptic node (i.e., ID and initial feature). It then traverses pre-existing nodes in the synaptic network to compute pairwise similarity between their initial feature. If the similarity exceeds a predefined connection threshold $\xi$ , we establish their inter-nodes connections with an initial strength of 1, and we update the node’s synaptic data (e.g., Synapses: {Node1: {similarity: 0.5, strength: 1}}).

# 3.4 Synaptic Consolidation

Human brain leverages its functional specificity to activate task-aligned neuronal ensembles during external stimulation [17, 18]. This neurobiological mechanism ensures cognitive efficiency while enabling adaptive flexibility to address novel environmental demands. Inspired by this mechanism, we introduce the Critical Memory Reactivation to activate task-relevant memory traces into ongoing individual-specific adaptation. To determine which nodes to reactivate, we introduce a synaptic importance coefficient to measure connection significance between nodes ${ \mathcal { N } } _ { i }$ and ${ \mathcal { N } } _ { j }$ as follows:

$$
\mathcal { Z } ( \mathcal { N } _ { i } , \mathcal { N } _ { j } ) = \alpha \mathcal { S } ( x _ { i } , x _ { j } ) + ( 1 - \alpha ) \bar { s } _ { j } ; \bar { s } _ { j } = \frac { 1 } { \mathcal { N } } \sum _ { k = 1 } ^ { \mathcal { N } } s _ { j k }
$$

Here, $\mathcal { T } ( \mathcal { N } _ { i } , \mathcal { N } _ { j } )$ denotes the importance of node ${ \mathcal { N } } _ { j }$ relative to node ${ \mathcal { N } } _ { i }$ . $S ( x _ { i } , x _ { j } )$ denotes the similarity between ${ \mathcal { N } } _ { i }$ and ${ \mathcal { N } } _ { j }$ . $\bar { s } _ { j }$ denotes the average synaptic connection strength of node ${ \mathcal { N } } _ { j }$ , reflecting the global activation status of its associated neural pathways within the synaptic network. And $\alpha$ denotes the importance weight of inter-nodes similarity.

# 3.4.1 Critical Data Replay

We calculate and rank the importance coefficient of synaptic connections for the current node in descending order. To prioritize the activation of the most relevant memories, we select top-K node samples via importance-weighted sampling for weighted replay.

# 3.4.2 Critical Model Fusion

In traditional continual learning paradigms, the incremental model $\mathcal { M } _ { i }$ at the $i$ -th step is derived from training on the prior model $\mathcal { M } _ { i - 1 }$ , exclusively dependent on knowledge consolidated during the terminal phase of prior training cycles. In contrast, the human brain selectively recruits taskaligned neuronal assemblies during cognitive processing, integrating information streams from all historical experiences without dependence on a single network state. This biological insight motivates the integration of synaptic networks to determine optimal activation strategies. Specifically, for the current $i$ -th individual, we select the top- $\mathbf { K }$ synaptic nodes based on importance coefficient ranking. Then we initialize the fusion model $\mathcal { M } _ { i }$ through weighted aggregation of corresponding top-K node model parameters, as detailed below:

$$
\mathcal { M } _ { i } = \sum _ { j = 1 } ^ { K } \frac { \mathcal { T } ( \mathcal { N } _ { i } , \mathcal { N } _ { j } ) } { \sum _ { k = 1 } ^ { K } \mathcal { T } ( \mathcal { N } _ { i } , \mathcal { N } _ { k } ) } \mathcal { M } _ { j }
$$

Following the BrainUICL, we clone a guidance model from the fused model $\mathcal { M } _ { i }$ and conduct selfsupervised training on newly added individual samples using this guidance model, as detailed in the Appendix C. The guidance model generates high-quality pseudo-labels with predicted probabilities surpassing a predefined threshold $\eta$ . Then, pseudo-labeled samples undergo joint training with incremental samples via cross-entropy loss, as formulated below:

$$
\mathcal { L } = - ( \beta \sum _ { c } \tilde { y } _ { c } \log \hat { y } _ { c } + ( 1 - \beta ) \sum _ { c } y _ { \mathcal { R } _ { c } } \log \hat { y } _ { \mathcal { R } _ { c } } )
$$

where $\beta$ is a hyper-parameter controlling the weight of the loss function, while $y _ { c }$ and $y _ { \mathcal { R } _ { c } }$ represent the pseudo-labels of incremental individual samples and the ground-truth labels of replayed top$\mathbf { K }$ node’s samples, respectively. Following joint training, the fusion model $\mathcal { M } _ { i }$ is used to predict incremental samples, and generates high-confidence pseudo-labeled samples. Both the pseudo-labeled samples and the fine-tuned model $\mathcal { M } _ { i }$ are stored in node ${ \mathcal { N } } _ { i }$ to for future memory replay. Notably, if no synaptic connections exist for a new node, during the model fusion phase, we perform fusion using the three most similar node models based on inter-nodes similarity. The fused model is then directly applied to self-supervised learning for adaptation without employing replay strategies.

# 3.4.3 Critical Connection Consolidation

Upon completion of incremental individual adaptation, the SPICED conducts synaptic consolidation to simulate activity-dependent long-term potentiation (LTP) mechanisms, stabilizing the task-relevant node memories reactivated in critical memory reactivation. Specifically, we only strengthen the synaptic strengths of the top- $\mathrm { K }$ activated nodes, as described below:

$$
s _ { i j } ^ { \prime } = \gamma { s _ { i j } } , \quad \forall i \in \mathcal { T } _ { K } , \forall j \in \mathcal { N } _ { i } ,
$$

Here, $i$ indexes the top- $\mathbf { \nabla } \cdot \mathbf { K }$ activated nodes, $j$ indexes all nodes connected to node ${ \mathcal { N } } _ { i }$ and $\gamma$ represents the consolidation coefficient governing synaptic strength amplification. In biological neural systems, synaptic strength does not increase indefinitely with repeated activation due to metabolic homeostasis constraints. Studies indicate that synaptic efficacy typically saturates at $1 5 0 { - } 3 0 0 \%$ of baseline levels [52–54]. In SPICED, we impose an upper limit of 3 on synaptic strength (with a baseline strength of 1) to align computational efficiency with biological plausibility.

# Algorithm 1: SPICED framework for Unsupervised Individual Continual Learning

Input: $\{ \mathcal { X } _ { S } ^ { i } , \mathcal { V } _ { S } ^ { i } \} _ { i = 1 } ^ { \mathcal { N } _ { S } }$ , $\{ \mathcal { X } _ { T } ^ { i } \} _ { i = 1 } ^ { \mathcal { N } _ { T } }$ Output: Synaptic Network $\mathcal { S } _ { \mathcal { N } }$

# Synaptic Network Initialization:

Pretrain the source model $\mathcal { M } _ { 0 }$ using $\{ \mathcal { X } _ { S } ^ { i } , \mathcal { Y } _ { S } ^ { i } \}$

Initialize the $\mathcal { S } _ { \mathcal { N } }$ using $\{ \mathcal { X } _ { S } ^ { i } , \mathcal { Y } _ { S } ^ { i } \}$ and $\mathcal { M } _ { 0 }$ , guided by inter-individual similarity Eq. (1).

Unsupervised Individual Continual Learning:

for $i \gets 1$ to $\mathcal { N } _ { T }$ do

Initialize the synaptic node ${ \mathcal { N } } _ { i }$ for incremental individual and incorporate it into $ { \boldsymbol { S } } _ {  { \mathcal { N } } }$ .   
Compute the top- $\mathbf { K }$ most critical nodes for all nodes relative to $\mathcal { N } _ { i }$ according to Eq. (2).   
Weightedly replay samples from the top-K nodes.   
Aggregate the top- $\mathbf { \nabla } \cdot \mathbf { K }$ models via weighted fusion to obtain model $\mathcal { M } _ { i }$ by Eq. (3).   
Generate the guiding model $\mathcal { M } _ { g }$ , copied from the model $\mathcal { M } _ { i }$ ;   
Optimize $\mathcal { M } _ { g }$ by minimizing Eq. (7) and generate confident pseudo labels Optimize $\mathcal { M } _ { i }$ by minimizing Eq. (4).   
Incorporate the high-confidence pseudo-labeled samples $( \tilde { \mathcal { X } } _ { T } ^ { i } , \tilde { \mathcal { Y } } _ { T } ^ { i } )$ and model $\mathcal { M } _ { i }$ into ${ \mathcal { N } } _ { i }$ .   
Strengthen the synaptic strength of top-K activated nodes according to Eq. (5).   
Weaken the synaptic strength of global nodes according to Eq. (6).

# end

# 3.5 Synaptic Renormalization

The proposed SPICED periodically triggers synaptic renormalization to simulate sleep-dependent long-term depression (LTD) mechanisms, globally weakening synaptic connection strengths. Inspired by the Ebbinghaus forgetting curve [55], which models the temporal decay of human memory retention, we formalize node-specific dynamic renormalization rates to regulate synaptic strength in a time-dependent manner, as detailed below:

$$
s _ { i j } ^ { \prime \prime } = e ^ { - \frac { t _ { i } } { \lambda } } \cdot s _ { i j } ^ { \prime } , \quad \forall i \in \mathcal { V } , \forall j \in \mathcal { N } _ { i } ,
$$

where $\nu$ denotes the set of all synaptic nodes, $j$ indexes all nodes connected to node ${ \mathcal { N } } _ { i }$ and $\lambda$ is the decay factor. Notably, upon initialization of the $i$ -th new node, the time step $t _ { i }$ is set to 1. During global synaptic renormalization Eq. (6), $t _ { i }$ is incremented by 1 for all nodes. However, when the current node is activated and undergoes synaptic consolidation Eq. (5) , $t _ { i }$ is reset to 1. This mechanism ensures that infrequently activated nodes exhibit accelerated forgetting (higher decay rates), while frequently stabilized nodes maintain lower forgetting rates, aligning with neurobiological learning principles. The homeostasis interplay between synaptic consolidation and renormalization effectively consolidates critical information and enhances model adaptability to novel individuals. Meanwhile, it suppresses the redundant information, thereby preventing catastrophic forgetting caused by error accumulation. The overall algorithm is illustrated in Algorithm 1.
