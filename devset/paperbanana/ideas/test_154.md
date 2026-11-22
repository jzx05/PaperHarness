# 3.2 Learning Disentangled Semantic and Visual Representations

## Figure caption (what the figure must convey)

Figure 4: Overview of the proposed architecture for disentangling semantic and visual features from a frozen diffusion backbone $\Phi$ . Inconsistent regions between the input image pairs are indicated by binary masks (left). The semantic branch (blue) encourages the features of corresponding semantic points in both images, $P _ { 1 }$ and $P _ { 2 }$ , to align. In the visual branch (yellow), we bring visually consistent points outside the inpainted regions, $P _ { 1 } ^ { \mathrm { o u t } }$ and $P _ { 2 } ^ { \mathrm { o u t } }$ , closer together, while pushing apart features at inconsistent points inside the inpainted regions, $P _ { 1 } ^ { \mathrm { i n } }$ and $P _ { 2 } ^ { \mathrm { i n } }$ .

## Method section

# 3.2 Learning Disentangled Semantic and Visual Representations

Given an inconsistent image pair $I _ { 1 } ^ { \prime }$ and $I _ { 2 } ^ { \prime }$ , which were generated with our automated pipeline in Section 3.1, where the inconsistent regions are defined by the masks $R _ { 1 }$ and $R _ { 2 }$ , we aim to disentangle semantic and visual features of the diffusion model backbone. We start by extracting multi-layer features for both images using the diffusion model backbone $\Phi$ , yielding feature maps $F _ { 1 } = \Phi ( I _ { 1 } ^ { \prime } )$ and $F _ { 2 } = \Phi ( I _ { 2 } ^ { \prime } )$ that include features from multiple decoder layers $l \in L$ . To aggregate features from the different layers, we follow the approach of [22], but instead of using a single aggregation network, we employ two separate networks, $\Psi _ { s } ^ { l }$ and $\Psi _ { v } ^ { l }$ , to aggregate semantic and visual representations separately. Each aggregation network encompasses a ResNet [11] block per decoder layer that are

Figure 4: Overview of the proposed architecture for disentangling semantic and visual features from a frozen diffusion backbone $\Phi$ . Inconsistent regions between the input image pairs are indicated by binary masks (left). The semantic branch (blue) encourages the features of corresponding semantic points in both images, $P _ { 1 }$ and $P _ { 2 }$ , to align. In the visual branch (yellow), we bring visually consistent points outside the inpainted regions, $P _ { 1 } ^ { \mathrm { o u t } }$ and $P _ { 2 } ^ { \mathrm { o u t } }$ , closer together, while pushing apart features at 1inconsistent points inside the inpainted regions, $P _ { 1 } ^ { \mathrm { i n } }$ and $P _ { 2 } ^ { \mathrm { i n } }$ .

combined using trainable scalar weights $w ^ { l }$ :

$$
S _ { i } = \sum _ { l } ^ { L } w _ { s } ^ { l } \ \Psi _ { s } ^ { l } ( F _ { i } ^ { l } ) \ , \qquad V _ { i } = \sum _ { l } ^ { L } w _ { v } ^ { l } \ \Psi _ { v } ^ { l } ( F _ { i } ^ { l } ) \ , \qquad S _ { i } , V _ { i } \in { \mathrm R } ^ { d \times q } \ ,
$$

where $S _ { i } , V _ { i }$ are the semantic and visual features respectively, $i \in \{ 1 , 2 \}$ , $d = w \times h$ denotes the flattened spatial dimensions, and $q$ is the feature dimensionality. This architecture allows for flexible selection of features that capture either semantic content or visual appearance. An overview of the architecture is provided in Figure 4.

Next, we compute cyclic similarity matrices between the aggregated semantic and visual features of the two images using dot products:

$$
\begin{array} { r l r l r l } & { \mathcal { D } _ { 1 2 } ^ { s } = S _ { 1 } S _ { 2 } ^ { T } \enspace , } & & { \mathcal { D } _ { 2 1 } ^ { s } = S _ { 2 } S _ { 1 } ^ { T } \enspace , } & & { \mathcal { D } _ { 1 2 } ^ { s } , \mathcal { D } _ { 2 1 } ^ { s } \in \mathrm { R } ^ { d \times d } \enspace , } \\ & { \mathcal { D } _ { 1 2 } ^ { v } = V _ { 1 } V _ { 2 } ^ { T } \enspace , } & & { \mathcal { D } _ { 2 1 } ^ { v } = V _ { 2 } V _ { 1 } ^ { T } \enspace , } & & { \mathcal { D } _ { 1 2 } ^ { v } , \mathcal { D } _ { 2 1 } ^ { v } \in \mathrm { R } ^ { d \times d } \enspace , } \end{array}
$$

Our objective is to encourage semantic features to be similar across all point correspondences, while visual features should be similar only outside the inconsistent regions $R _ { i }$ and dissimilar within them. To achieve this, we adopt a contrastive learning framework that brings similar features closer and pushes dissimilar ones apart. As a first step, we partition the set of pre-computed correspondences $C _ { i }$ from Section 3.1 into two subsets: points that fall inside and outside the inconsistent regions:

$$
\begin{array} { r } { P _ { i } ^ { \mathrm { i n } } = \left\{ ( x _ { i } ^ { j } , y _ { i } ^ { j } ) \ \middle | \ ( x _ { i } ^ { j } , y _ { i } ^ { j } ) \in C _ { i } , \ R _ { i } ( x _ { i } ^ { j } , y _ { i } ^ { j } ) = 1 \right\} \ , } \\ { P _ { i } ^ { \mathrm { o u t } } = \left\{ ( x _ { i } ^ { j } , y _ { i } ^ { j } ) \ \middle | \ ( x _ { i } ^ { j } , y _ { i } ^ { j } ) \in C _ { i } , \ R _ { i } ( x _ { i } ^ { j } , y _ { i } ^ { j } ) = 0 \right\} \ . } \end{array}
$$

Then, inspired by the contrastive objective used in CLIP [29], we define a semantic correspondence loss as follows:

$$
\mathscr { L } _ { s } = \mathrm { C r o s s E n t r o p y } \left( \mathscr { D } _ { 1 2 } ^ { s } ( P _ { 1 } ) , P _ { 2 } \right) ~ , ~ P _ { i } = P _ { i } ^ { \mathrm { i n } } \cup P _ { i } ^ { \mathrm { o u t } } ~ .
$$

This semantic loss encourages matched points, whether inside or outside the inconsistent region, to exhibit similar semantic feature representations.

To disentangle appearance-specific features, we define a visual loss that explicitly separates consistent from inconsistent regions. For inconsistent regions, we use a negative similarity objective:

$$
\mathcal { L } _ { v } ^ { \mathrm { i n } } = \mathtt { C r o s s E n t r o p y } \big ( - \mathcal { D } _ { 1 2 } ^ { v } ( P _ { 1 } ^ { \mathrm { i n } } ) , P _ { 2 } ^ { \mathrm { i n } } \big ) \ .
$$

This term penalizes similarity in appearance features for points known to be visually inconsistent. For consistent regions, we retain the standard contrastive loss to encourage matching:

$$
\mathcal { L } _ { v } ^ { \mathrm { o u t } } = \mathtt { C r o s s E n t r o p y } \left( \mathcal { D } _ { 1 2 } ^ { v } ( P _ { 1 } ^ { \mathrm { o u t } } ) , P _ { 2 } ^ { \mathrm { o u t } } \right) \ .
$$

Additionally, visually corresponding points inside the inpainted regions of the original consistent pairs $I _ { 1 }$ and $I _ { 2 }$ can be incorporated into Equation (10) to provide additional supervision; however, we omit the formal definition of this part for simplicity. All loss terms are also computed in the reverse direction as well using $\mathcal { D } _ { 2 1 } ^ { s }$ and $\mathcal { D } _ { 2 1 } ^ { v }$ , and each loss term is averaged over both directions. The final training objective combines semantic and visual losses as follows:

$$
\mathcal { L } = \mathcal { L } _ { s } + \alpha ( \mathcal { L } _ { v } ^ { \mathrm { i n } } + \mathcal { L } _ { v } ^ { \mathrm { o u t } } )
$$

where $\alpha$ is a scaling factor used to prioritize the visual branch, since the semantic branch can already be extracted reliably even without any aggregation, as shown in [42, 39].

# 3.3 A Metric for Evaluating Subject-Driven Image Generation

Having disentangled visual and semantic features from the backbone of pre-trained diffusion models in the previous section, we now aim to leverage these features to estimate and localize visual consistency in subject-driven image generation. Given two test images $I _ { 1 }$ and $I _ { 2 }$ generated by a subject-driven generation method, our goal is to evaluate the visual consistency of the subject across the two images.

We begin by passing both images through our architecture to extract semantic and visual feature maps, denoted as $F _ { i } ^ { s }$ and $F _ { i } ^ { v }$ , respectively, following the aggregation described in Equation (3). As in the previous section, we compute pairwise similarities between features to obtain semantic and visual similarity matrices, denoted by $\mathcal { D } ^ { s }$ and $\mathcal { D } ^ { v }$ , respectively. We then take the maximum similarity score for each point to obtain $\hat { \mathcal { D } } ^ { s } = \operatorname* { m a x } ( \mathcal { D } ^ { s } )$ and $\hat { \mathcal { D } } ^ { v } = \operatorname* { m a x } ( \mathcal { D } ^ { v } )$ , representing the best per-point match in the semantic and visual domains.

Semantic correspondences are identified by selecting points whose semantic similarity exceeds a predefined threshold $\mathcal { T } _ { s }$ , i.e., $\hat { \mathcal { D } } ^ { s } > \mathcal { T } _ { s }$ , resulting in a set of confident semantic matches indexed by $\mathcal { I } _ { s }$ . This filtering ensures that we only consider regions that are both visible and semantically coherent. We set $\mathcal { T } _ { s } = 0 . 7$ in all experiments.

To assess visual consistency at these semantically matched locations, we use the same index set $\mathcal { I } _ { s }$ to retrieve the corresponding visual similarity scores from $\hat { \mathcal { D } } ^ { v }$ . Given a visual similarity threshold $\mathcal { T } _ { v }$ , we define the Visual Semantic Match (VSM) metric as:

$$
\mathbf { V S M } ( \mathcal { T } _ { v } ) = \frac { 1 } { | \mathcal { T } _ { s } | } \sum _ { j \in \mathcal { I } _ { s } } \delta \left[ \hat { D } _ { j } ^ { v } > \mathcal { T } _ { v } \right]
$$

where $\delta [ \cdot ]$ is the indicator function, equal to 1 if the condition holds and 0 otherwise.

This metric captures the proportion of semantically aligned regions that are also visually consistent, providing a quantitative measure of consistency between the two generated images. Inconsistent regions can be identified by subtracting visually matched locations from the semantically matched ones, or by examining regions in $\hat { \mathcal { D } } ^ { v }$ with low visual similarity scores.
