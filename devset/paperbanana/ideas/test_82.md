# 3 Proposed Method

## Figure caption (what the figure must convey)

Figure 2: The overview of EFB-EMVC

## Method section

# 3 Proposed Method

The proposed EFB-EMVC follows the process of the existing evolutionary multi-view classification (EMVC) method. The only difference is that EFB-EMVC alleviates fitness evaluation bias (FEB) by introducing evolutionary navigators (ENs) for each multi-view model (MVM) while existing methods do not. Our EFB-EMVC overview is illustrated in Fig. 2.

# 3.1 The Alleviation of Fitness Evaluation Bias

In the field of EMVC, we are the first to identify and formally define the FEB issue, which exerts a systematic impact on the entire evolutionary process. To alleviate FEB, we equip each view branch in MVM with an EN and guide it by drawing on the knowledge distillation (KD) mechanism. However, traditional KD can only model corresponding category, while recent studies [11] have shown that rich cross-category information is crucial for the distillation process. Inspired by this, we design EN to distill both corresponding category and cross-category information simultaneously, thereby guiding the optimization of view branches more effectively.

Specifically, the EN is defined as a pre-trained teacher model. Taking the $v$ -th view as an example: First, the EN corresponding to this view is decoded into a two-layer fully connected deep neural network (DNN), where the dimension of the first layer is the fused view dimension, the dimension of the second layer is the number of categories $C$ , and a softmax layer is attached at the end of the network. Subsequently, the training data and test data are input into the DNN to complete the training and testing processes. After training, the optimal DNN parameters are frozen. For a given dataset, we pre-train ENs for all views and store the results in an EN set for subsequent retrieval. During the individual training process, according to the views corresponding to leaf nodes, the ENs required by the individual are retrieved from the EN set to serve as the knowledge source for that individual. The above process is shown in Fig. 2 (b) and is achieved via three steps.

Step 1 aims to extract the category interrelations from the EN. Taking the $v$ -th view as an example: $\textcircled{4}$ Obtain the predicted probability distribution outputs of all the training data by passing them into the corresponding EN; $\textcircled { \bullet }$ Divide the training data into $C$ category groups according to the resulting predicted probability distribution outputs; $\textcircled { \bullet }$ For the $c$ -th category divided by the EN, assuming it contains $b _ { c }$ training samples, we collect their logits, and then concatenate them into a feature matrix $X _ { v } ^ { c } \in \mathbb { R } ^ { C \times b _ { c } }$ ; $\textcircled { \bullet }$ Construct the kernel matrix $K _ { v } ^ { c } = X _ { v } ^ { c } ( X _ { v } ^ { c } ) ^ { \top } \in \mathbb R ^ { C \times C }$ . Notably, in some datasets, the EN corresponding to certain views may end up classifying fewer than $C$ categories — this indicates that the EN judges there to be no samples belonging to some categories. For the sake of convenient description, we uniformly consider the number of its classified categories as still $C$ . For the aforementioned categories with no corresponding samples, the elements in their kernel matrices are replaced with extremely small positive numbers; $\bullet$ After obtaining the kernel matrices $\{ K _ { v } ^ { c } \} _ { c = 1 } ^ { C }$ for all categories, we measure the category interrelations using the HSIC score, and then construct the mutual information matrix $M _ { v }$ for the $v$ -th view as follows: for any two elements $K _ { v } ^ { c _ { 1 } }$ and

$K _ { v } ^ { c _ { 2 } }$ from $\{ K _ { v } ^ { c } \} _ { c = 1 } ^ { C }$ , one computes $\begin{array} { r } { \mathrm { H S I C } ( K _ { v } ^ { c _ { 1 } } , K _ { v } ^ { c _ { 2 } } ) = \frac { 1 } { C ^ { 2 } } \mathrm { t r } \left( \tilde { K } _ { v } ^ { c _ { 1 } } \tilde { K } _ { v } ^ { c _ { 2 } } \right) } \end{array}$ , where $\tilde { K } _ { v } ^ { c _ { 1 } } = H K _ { v } ^ { c _ { 1 } } H$ , $\tilde { K } _ { v } ^ { c _ { 2 } } = H K _ { v } ^ { c _ { 2 } } H$ , and $\begin{array} { r } { H = I - \frac { 1 } { C } \mathbf { 1 } \mathbf { 1 } ^ { \top } } \end{array}$ , with $I$ as the identity matrix and 1 a column vector of ones. The resulting mutual information matrix quantifies the statistical correlations between categories in the $v$ -th view, where larger values indicate stronger associations between their feature distributions.

Step 2 aims to effectively guide the training of each view branch by leveraging EN, thereby alleviating FEB. To this end, we have designed an optimization objective referred to as EN guidance loss (ENL). The core idea of ENL is as follows: during the training process, each view branch not only needs to learn information of their corresponding category from EN, but also should capture knowledge of cross-category relationships provided by EN—this enables the achievement of better optimization effects. The ENL loss function consists of two components: The first component is the cross-entropy loss between a view branch and EN with respect to the target category; The second component is the wasserstein distance (WD) between the output distributions of the two (i.e., a view branch and EN) with respect to non-target categories.

The loss function for the first part is $L _ { t } = - ( p ^ { T } ) _ { t } \cdot \log ( p ^ { S } ) _ { t }$ , where $t$ denotes the target category, $p ^ { \mathcal { T } } = \operatorname { s o f t m a x } ( z ^ { \mathcal { T } } )$ and $p ^ { S } = \operatorname { \dot { s o f t m a x } } ( z ^ { S } )$ represent the output probability distributions of the EN and the view branch. $z ^ { \mathcal { T } }$ and $z ^ { S }$ denote the logits outputs of the EN and the view branch, respectively.

The second part is to calculate the WD between EN and view branches with respect to the probability distributions of non-target categories. For two discrete distributions $P$ and $Q$ , WD is defined as:

$$
W ( P , Q ) = \operatorname* { m i n } _ { \gamma \in \Gamma } \sum _ { i } \sum _ { j } \gamma _ { i j } \cdot c _ { i j } ,
$$

where $\textstyle \sum _ { j } \gamma _ { i j } = p _ { i } , \sum _ { i } \gamma _ { i j } = q _ { j }$ , and $\gamma _ { i j } \geq 0$ . Here, $\gamma _ { i j }$ denotes the transport plan from $p _ { i }$ to $q _ { j } , c _ { i j }$ is the transportation cost, and $\Gamma$ is the set of feasible couplings that satisfy the marginal constraints.

Since both the EN and the view branch output discrete probability distributions over non-target categories, we adopt the discrete WD formulation. Specifically, we first mask the target category in the logits of both models to obtain the non-target feature vectors $\hat { z } ^ { \mathcal { T } }$ and $\hat { z } ^ { S }$ , and apply the same masking to the mutual information matrix to derive the masked mutual information matrix $\hat { M } _ { v }$ . Then, we apply temperature-scaled softmax to $\hat { z } ^ { \mathcal { T } }$ and $\hat { z } ^ { S }$ , yielding the non-target categories probability distributions $\bar { \hat { p } } ^ { \mathcal T }$ and $\hat { p } ^ { S }$ .

To efficiently approximate WD, we employ the entropy-regularized Sinkhorn algorithm[18]. The kernel matrix is defined as $K = \exp ( - \hat { M } _ { v } / \epsilon )$ , where $\epsilon = 0 . 0 5$ is the regularization parameter. The iteration matrix $U$ is initialized as: $\begin{array} { r } { U = \frac { 1 } { C - 1 } \cdot { \bf 1 } } \end{array}$ . Then, the updates are performed iteratively as:

$$
V  \frac { \hat { p } ^ { T } } { K ^ { \top } U } , \quad U  \frac { \hat { p } ^ { S } } { K V } ,
$$

and after 10 iterations, the optimal transport plan is obtained as:

$$
\gamma ^ { \star } = \mathrm { d i a g } ( U ) K \mathrm { d i a g } ( V ) .
$$

The WD is then computed as:

$$
L _ { w d } = \sum _ { i } \sum _ { j } \gamma _ { i j } ^ { \star } \cdot ( \hat { M } _ { v } ) _ { i j } .
$$

Finally, the ENL loss is defined as:

$$
L _ { E N L } = \alpha L _ { t } + \beta L _ { w d } ,
$$

where $\alpha$ and $\beta$ are hyperparameters used to balance the contributions of the target-category crossentropy loss and the non-target categories WD.

Step 3 aims to combine the proposed ENL loss function with the traditional cross-entropy loss to jointly optimize the MVM and its individual view branches. This combined loss not only ensures the consistency of the overall training objective but also makes full use of the critical information from each view, thereby effectively alleviating the FEB problem.

When considering $\nu$ views, the whole loss function WDOLF is formulated as follows:

$$
{ \cal L } _ { W D O L F } = \gamma _ { 1 } { \cal L } _ { C E } + \gamma _ { 2 } \sum _ { v = 1 } ^ { \mathcal { V } } { \cal L } _ { E N L } ^ { ( v ) } = \gamma _ { 1 } { \cal L } _ { C E } + \gamma _ { 2 } \alpha \sum _ { v = 1 } ^ { \mathcal { V } } { \cal L } _ { t } ^ { ( v ) } + \gamma _ { 2 } \beta \sum _ { v = 1 } ^ { \mathcal { V } } { \cal L } _ { w d } ^ { ( v ) } ,
$$

where labels, $L _ { C E }$ $L _ { E N L } ^ { ( v ) }$ ents the cross-entropy loss between therepresents the ENL loss between the $v$ tput of the MVM and the ground-truth-th view branch of the MVM and the corresponding EN.

# 3.2 The EMVC Method Driven by Unbiased Fitness Evaluation

The core steps of the EFB-EMVC method include population initialization, unbiased fitness evaluation, offspring generation, and selection.

Population initialization: First, in the search space composed of views and basic fusion operators, randomly initialize a population $P$ consisting of $k$ individuals encoded in the form of binary trees, where the leaf nodes consist of views and the branch nodes consist of basic fusion operators. In this paper, the basic fusion operators consists of concatenation, addition, multiplication, maximize and average [7]. For each individual, if the binary tree contains $\nu$ views, then it must contain $\nu - 1$ basic fusion operators. Each individual corresponds to MVM.

Unbiased fitness evaluation: First, according to the views corresponding to the leaf nodes of an binary tree, the ENs required by the individual are retrieved from the EN set of the current dataset. Next, the individual is decoded into an MVM. In this MVM, each view first passes through a fully connected layer (whose dimension is set to the dimension of the fused view). Subsequently, the data is processed through two streams: 1) one stream enters a fully connected layer (with the dimension equal to the number of categories) to generate a logits vector, and then the $l _ { E N L }$ distillation loss between this vector and the logits output by the EN corresponding to the view is calculated; 2) the other stream is fused with other views via a fusion operator, then passes through a fully connected layer (with the dimension equal to the number of categories) to generate the logits vector of the MVM, and finally enters the softmax layer to obtain a probability distribution, with which the cross-entropy loss is calculated against the true labels. Finally, all losses are combined into the $l _ { W D O L F }$ loss function, which is used to optimize the entire MVM and each view branch. Finally, the test accuracy at the optimal state during training is taken as the unbiased fitness value of the individual. The above process is detailed in Fig. 2 (b).

Crossover and mutation: The crossover rate is $r = r 1$ , and the mutation rate is $r = r 2$ . At this stage, following the principles of traditional evolutionary algorithms, the probability of the crossover operation is significantly higher than that of the mutation operation. For the crossover operation, a non-root node is first randomly selected from each of two randomly chosen binary trees to serve as the crossover point. The selected node along with its subtree is then pruned from the original tree and exchanged with the counterpart from the other tree. These subtrees are subsequently grafted onto the parent node of the original crossover point in the opposite tree, thereby generating two new individual structures. For the mutation operation, a node is randomly selected from the individual’s tree structure. If the selected node is a fusion operation node, a new fusion operation is randomly sampled from a predefined list to replace the original operation. If the selected node is a view node, a new view is randomly chosen from a set of views to replace the original one.

# Algorithm 1 EFB-EMVC Framework

1: Input: $D = ( X , Y )$ : training dataset; $\hat { D } = ( \hat { X } , \hat { Y } )$ : test dataset; $F$ : a set of basic fusion   
operators; $T$ : iteration number; evolutionary navigator set;   
2: Output: The satisfactory MVM and its corresponding accuracy;   
3: Population initialization: Generate an initial population $P _ { 0 }$ ;   
4: Fitness evaluation: Obtain the unbiased fitness values of all individuals in $P _ { 0 }$ ;   
5: for $t = 1$ to $T$ do   
6: Generate offspring $Q _ { t }$ using the crossover operator;   
7: Conduct mutation on each individuals in $Q _ { t }$ ;   
8: Obtain the unbiased fitness values of all individuals in $Q _ { t }$ ;   
9: Select next generation population $P _ { t + 1 }$ from $Q _ { t } \cup P _ { t }$ using a selection operator;   
10: end for   
11: return The satisfactory MVM and its corresponding accuracy.

Selection: Adopt the binary tournament selection method. Specifically, the selection operation has three application scenarios: (1) Crossover phase: Randomly select two individuals, compare their fitness values, and retain the better one as Parent 1. Repeat this operation to select Parent 2. Then, perform the crossover operation on the two parent individuals; (2) Mutation phase: Randomly select two individuals and directly choose the one with the better fitness value for mutation; (3) Generating the next generation population: Merge the current population with the offspring population, randomly select two individuals, and retain the better one to be added to the next generation. Repeat this operation $K$ times.

The algorithm framework of the EFB-EMVC method is shown in Algorithm 1.
