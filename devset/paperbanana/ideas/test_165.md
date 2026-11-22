# 3 Method

## Figure caption (what the figure must convey)

Figure 2: Overview of NegoCollab. Each agent shares features in the negotiated common representation space. Through the sender-receiver pairs, the features are mutually converted between local representation space and the common representation space, thereby enabling the mutual transformation of features across modalities and eliminating domain gaps.

## Method section

# 3 Method

# 3.1 Framework

NegoCollab achieves heterogeneous collaboration through the negotiated common representation. As is shown in Figure 2, by introducing plug-and-play sender-receiver pairs for each agent, the mutual conversion of features between the local representation space and the common representation space is achieved, thereby eliminating domain gap. Let $\mathcal { H } _ { * } ^ { ( m ) }$ (·) denote the model used by the agent with modality $m$ , where \* denotes the name of any module in the model, $m \in \{ 1 , 2 , . . . , M \}$ and $M$ is the total number of modalities (specific sensor and perception encoder constitute a modality). The structures of the sender and receiver, as well as the collaboration process, are described below:

Figure 2: Overview of NegoCollab. Each agent shares features in the negotiated common representation space. Through the sender-receiver pairs, the features are mutually converted between local representation space and the common representation space, thereby enabling the mutual transformation of features across modalities and eliminating domain gaps.

# 3.1.1 Sender

The sender’s role is to transform features from the local representation space to the common representation space, consisting of two modules: recombiner and aligner. The recombiner employs a ConvNeXtLiu et al. (2022) structure to enhance local features beneficial for collaboration. It also includes a size-channel alignment module to adjust the dimensions and channels of local features to standard settings. The aligner uses a fused axial attention $\mathrm { X u }$ et al. (2022) to capture both global and local dependencies within features, thereby mapping features from the local representation space to the common representation space.

its local observation During collaboration, for agent $O _ { i }$ is first encodes by a perception encoder $i$ with modality $m$ in the scene, where $\mathcal { H } _ { \mathrm { e n c o d e r } } ^ { ( m ) }$ $N$ is the total number of agents, to extract initial feature $F _ { i } ^ { ( m ) } = \mathcal { H } _ { \mathrm { e n c o d e r } } ^ { ( m ) } \left( O _ { i } \right)$ . Then the initial feature are transformed into the common representation space by the sender and shared with the collaborators, formalized process is as follows:

$$
\begin{array} { r l } & { R _ { i } ^ { ( m ) } = S _ { \mathrm { r e c o m b i n e r } } ^ { ( m ) } \left( F _ { i } ^ { ( m ) } \right) } \\ & { P _ { i } ^ { ( m ) } = S _ { \mathrm { a l i g n e r } } ^ { ( m ) } \left( R _ { i } ^ { ( m ) } \right) } \end{array}
$$

# 3.1.2 Receiver

The role of receiver is to transform the received features from collaborators from the common representation space back to the local representation space, consisting of two modules: converter and recombiner. The converter adopts a fused axial attention to transform features from the common representation space to the local representation space. The query vector $Q$ in its input comes from the output R(m)i o f the S(m)recombiner (·) in sender, providing local modality guidance information for the transformation of collaborative features. The recombiner employs a ConvNeXt architecture to further reorganize and adjust local feature information, enabling adaptation to the local fusion module.

Let $P _ { j  i } ^ { ( n ) }$ denote the features received from collaborator $j \in \mathcal N _ { i }$ with modality $n$ , where ${ \mathcal { N } } _ { i }$ represents the set of collaborators for agent $i$ . The formalized process of the receiver is as follows:

$$
\begin{array} { r l } & { T _ { j  i } ^ { ( m ) } = \mathcal { R } _ { \mathrm { c o n v e r t e r } } ^ { ( m ) } ( R _ { i } ^ { ( m ) } , P _ { j  i } ^ { ( n ) } ) , } \\ & { F _ { j  i } ^ { ( m ) } = \mathcal { R } _ { \mathrm { r e c o m b i n e r } } ^ { ( m ) } ( T _ { j  i } ^ { ( m ) } ) . } \end{array}
$$

Finally, the transformed featurefused to obtain the fused feature from the collaborator and the local initial feature The fused feature is then processed by the task head $F _ { i } ^ { ( m ) }$ aretain $G _ { i } ^ { ( m ) }$   
the task result D(m)i , completing the process of collaborative perception. Formalized process is as   
follows:

$$
\begin{array} { r l } & { G _ { i } ^ { ( m ) } = \mathcal { H } _ { \mathrm { f u s e } } ^ { ( m ) } ( F _ { i } ^ { ( m ) } , F _ { j  i } ^ { ( m ) } ) , } \\ & { D _ { i } ^ { ( m ) } = \mathcal { H } _ { \mathrm { h e a d } } ^ { ( m ) } ( G _ { i } ^ { ( m ) } ) . } \end{array}
$$

# 3.2 Training

In the heterogeneous collaboration method based on common representations, whether the domain converter can effectively achieve the mutual conversion of features between local representation space and the common representation space is of crucial importance to the collaboration performance. To address this, we introduce a negotiator that generates the common representation from each modality’s local representations, thereby reducing the inherent domain gap between the common representation and local representations and consequently decreasing the training difficulty for sender-receiver pairs. The training process consists of two stages: The objective of the first stage is to negotiate common representations and to enable the sender-receiver to transform features from the local representation to and from the common representation. The training loss includes two components: cyclic distribution consistency loss and multi-dimensional alignment loss. The objective of the second stage is to adapt the framework to downstream collaborative tasks. This is achieved by fine-tuning the receiver parameters using the collaborative task loss. Detailed training procedure is described below, diagram is provided in the appendix.

# 3.2.1 Pairwise Local Representation Extraction

Since both the distribution cycle-consistent loss and multi-dimensional alignment loss require paired representations for computation, we provide each modality’s observation encoder with observation data from the same perspective during training. Let $O = \{ O _ { 1 } , O _ { 2 } , . . . , O _ { N } \}$ denote the observation data from all $N$ perspectives in the scene. At the start of training, we first input the observation data $O$ into each modality’s perception encoder to obtain the initial local representations for each modality. Then, we use a resizer to align the sizes and channels of these representations to the standard configuration. The formalized process is as follows:

$$
\begin{array} { r l } & { { \boldsymbol F } ^ { ( m ) } = \mathcal { H } _ { \mathrm { e n c o d e r } } ^ { ( m ) } \left( { \boldsymbol O } \right) , } \\ & { { \boldsymbol U } ^ { ( m ) } = \mathcal { H } _ { \mathrm { r e s i z e r } } ^ { ( m ) } \left( { \boldsymbol F } ^ { ( m ) } \right) . } \end{array}
$$

# 3.2.2 Generates Common Representation by Negotiator

After obtaining the standardized local representations $U ^ { ( m ) }$ , we use the negotiator to generate the common representation from each modality’s local representations. The main structure of the negotiator is a feature pyramid network, where each level contains an estimator to evaluate the contribution of each modality’s representation to the common representation at that level, detailed illustrations is in appendix. Specifically, a pyramid network is first used to extract multi-level features $U _ { l } ^ { ( m ) }$ from $U ^ { ( m ) }$ , and the corresponding estimators at each level is used to evaluate their contribution weights to the common representation, producing an importance matrix $C _ { l } ^ { ( m ) }$ . Next, at each level, th e U(m ) and C (m)l from all modalities are multiplied and then averaged to obtain the common representations $P _ { l }$ for that level. Subsequently, all $P _ { l }$ are concatenated after alignment through upsampling. Afterward, their sizes and channels are restored to standard settings via a shrink header, yielding the common representation P. Let the input $U _ { 0 } ^ { ( m ) }$ at level 0 of the pyramid be $U ^ { ( m ) }$ . The

formalized process of the negotiator is as follows:

$$
\begin{array} { r l } & { \quad U _ { l } ^ { ( m ) } = \mathcal { N } _ { \mathrm { l a y e r } _ { l } } \left( U _ { l - 1 } ^ { ( m ) } \right) , \quad l = 1 , 2 , . . . , L , } \\ & { \quad C _ { l } ^ { ( m ) } = \mathcal { N } _ { \mathrm { e s t i m a t o r } _ { l } } \left( U _ { l } ^ { ( m ) } \right) , \quad l = 1 , 2 , . . . , L , } \\ & { \quad P _ { l } = \mathrm { s u m } \left( \left\{ U _ { l } ^ { ( m ) } \odot C _ { l } ^ { ( m ) } \right\} _ { m = 0 } ^ { M } \right) / M , } \\ & { \quad \quad P = \mathrm { c o n t a c t } \left( [ u _ { l } \left( P _ { l } \right) ] _ { l = 0 } ^ { L } \right) , } \\ & { \quad \quad P = \mathcal { N } _ { \mathrm { s h r i n k . ~ h e a d e r } } \left( P \right) , } \end{array}
$$

where $l$ denotes the pyramid level, $m$ represents the modality of the representation, $\odot$ indicates the Hadamard product, and $u _ { l } \left( \cdot \right)$ stands for the upsampling operation.

Next, the common representation $P$ is fed into each modality’s receiver and transformed back to the local representation $\bar { L } ^ { ( m ) }$ :

$$
\begin{array} { r } { T ^ { ( m ) } = \mathcal { R } _ { \mathrm { c o n v e r t e r } } ^ { ( m ) } \left( R ^ { ( m ) } , P \right) , } \\ { L ^ { ( m ) } = \mathcal { R } _ { \mathrm { r e c o m b i n e r } } ^ { ( m ) } \left( T ^ { ( m ) } \right) . } \end{array}
$$

At this stage, the cyclic distribution consistency loss can be computed as follows:

$$
\mathcal { L } _ { c y c l e } ^ { ( m ) } = \left. \boldsymbol { F } ^ { ( m ) } - \boldsymbol { L } ^ { ( m ) } \right. _ { 2 } ^ { 2 } + \beta \left. \boldsymbol { S t d } \left( \boldsymbol { F } ^ { ( m ) } \right) - \boldsymbol { S t d } \left( \boldsymbol { L } ^ { ( m ) } \right) \right. _ { 2 } ^ { 2 } .
$$

Through the constraint of cyclic distribution consistency loss, the information loss during mutual transformation between the common representation and local representations is minimized, thereby effectively reducing the inherent domain gap between them.

# 3.2.3 Multi-dimensional Information Alignment

We impose a multi-dimensional alignment loss constraint between the common representation output by senders and the negotiator. This constraint consists of three components: distribution consistency loss, structural alignment loss, and pragmatic alignment loss. Its purpose is to fully distill the representational information from the multimodal common representations into the sender, thereby facilitating the transformation from local representations to the common representation. The formulation process is as follows:

First, we use the sender to transform the local representations $F ^ { ( m ) }$ into common representation:

$$
\begin{array} { r } { R ^ { ( m ) } = \mathcal { S } _ { \mathrm { r e c o m b i n e r } } ^ { ( m ) } \left( F ^ { ( m ) } \right) , } \\ { P ^ { ( m ) } = \mathcal { S } _ { \mathrm { a l i g n e r } } ^ { ( m ) } \left( R ^ { ( m ) } \right) . } \end{array}
$$

Next, we compute the multi-dimensional alignment loss between common representations $P ^ { ( m ) }$ output by senders and the common representation $P$ output by the negotiator. This loss enforces distribution consistency, structural consistency, and pragmatic consistency between $P ^ { ( m ) }$ and $P$ . Here, distribution consistency ensures that the statistical characteristics of the representations match. This is achieved by applying a distribution alignment loss that constrains $P ^ { ( m ) }$ and $P$ to have identical means and standard deviations, computed as follows:

$$
\begin{array} { r } { \mathcal { L } _ { u n i - d i s } ^ { ( m ) } = \left. P ^ { ( m ) } - P \right. _ { 2 } ^ { 2 } + \alpha \left. S t d \left( P ^ { ( m ) } \right) - S t d \left( P \right) \right. _ { 2 } ^ { 2 } . } \end{array}
$$

Structural consistency ensures that the spatial relationships between scene components remain coherent across representations. This is achieved by enforcing consistent relative relationships between different parts of samples. Specifically, for each sample is the total number of samples, we consider the interrelationships a $s$ , where ong 9 k $s \in \{ 1 , 2 , . . . , S \}$ $S$ $\left\{ \left( x _ { i } , y _ { i } \right) \right\} _ { i = 1 } ^ { 9 }$ $P ^ { ( m ) }$ and $P$ , and the relative relation matrix of sample is obtained by calculate the similarity between keypoints:

$$
\begin{array} { c } { { M _ { i , j } ^ { P _ { s } ^ { ( m ) } } = \mathcal { C } \left( P _ { s } ^ { ( m ) } \left( x _ { i } , y _ { i } \right) , P _ { s } ^ { ( m ) } \left( x _ { j } , y _ { j } \right) \right) , } } \\ { { M _ { i , j } ^ { P _ { s } } = \mathcal { C } \left( P _ { s } \left( x _ { i } , y _ { i } \right) , P _ { s } \left( x _ { j } , y _ { j } \right) \right) , } } \end{array}
$$

where $1 \leqslant i , j \leqslant 9$ , and $\mathcal { C } \left( \cdot , \cdot \right)$ denotes the cosine similarity between elements. The relative relationship matrices of all sample pairs in $P ^ { ( m ) }$ and $P$ are made consistent to achieve structural consistency. The structural alignment loss is calculated as follows:

$$
\mathcal { L } _ { u n i - s t r u } ^ { ( m ) } = \sum _ { s = 1 } ^ { S } \left( \sum _ { 1 \leqslant i , j \leqslant 9 } | M _ { i , j } ^ { P _ { s } ^ { ( m ) } } - M _ { i , j } ^ { P _ { s } } | \right) / 8 1 .
$$

Pragmatic consistency refers to the consistent organization of foreground information in the representation space. It is achieved by training a shared 2D occupancy prediction network for the common representations $P ^ { ( m ) }$ and $P$ , which aligns the organization of foreground information through reverse alignment. Let $\mathcal { N } ( \cdot )$ denote the shared 2D occupancy prediction network, and $Y$ be the 2D occupancy labels corresponding to observation data $O$ . The pragmatic alignment losses for $P ^ { ( m ) }$ and $P$ are computed as follows, respectively:

$$
\begin{array} { r } { \mathcal { L } _ { u n i - p r a g m a } ^ { ( m ) } = L _ { f o c a l } \left( \mathcal { N } \Big ( P ^ { ( m ) } \Big ) , Y \right) , } \\ { \mathcal { L } _ { p r a g m a } ^ { ( p ) } = L _ { f o c a l } \left( \mathcal { N } ( P ) , Y \right) , \qquad } \end{array}
$$

where $L _ { f o c a l }$ is the focal loss Lin et al. (2017).

Then, the multi-dimensional alignment loss of modality $m$ is obtained by summing the distribution consistency loss, the structural consistency loss, and the pragmatic consistency loss:

$$
\begin{array} { r } { \mathcal { L } _ { u n i } ^ { ( m ) } = \lambda _ { d } \mathcal { L } _ { u n i - d i s } ^ { ( m ) } + \lambda _ { s } \mathcal { L } _ { u n i - s t r u } ^ { ( m ) } + \lambda _ { p } \mathcal { L } _ { u n i - p r a g m a } ^ { ( m ) } . } \end{array}
$$

Finally, the first-stage training loss is calculated as a weighted sum of the distribution cycle-consistent losses, the multi-dimensional alignment losses from all modalities, and the pragmatic alignment loss of the common representation $P$ :

$$
\mathcal { L } _ { s t a g e 1 } = \lambda _ { a } \mathcal { L } _ { p r a g m a } ^ { ( p ) } + \sum _ { m = 1 } ^ { M } \lambda _ { c } \mathcal { L } _ { c y c l e } ^ { ( m ) } + \lambda _ { u } \mathcal { L } _ { u n i } ^ { ( m ) } .
$$

# 3.2.4 Task Adaption

To enable the receiver to focus on restoring information beneficial for collaboration, we fine-tune the receivers of each modality using the downstream collaborative task loss for the second stage of training. During this process, the data loading method and feature flow are identical to those during inference (Section 3.1), the parameters of the senders are fixed, and the loss is calculated as follows:

$$
\mathcal { L } _ { s t a g e 2 } = \sum _ { i = 1 } ^ { N } \mathcal { L } _ { c o l l a b } \left( D _ { i } ^ { ( m ) } , Y _ { i } \right) .
$$

Here, $\mathcal { L } _ { c o l l a b }$ is the collaborative task loss, ${ D } _ { i } ^ { ( m ) }$ is derived from Equation 6 and represents the task prediction output by the collaborative model, while $Y _ { i }$ denotes the task label for agent $i$ .
