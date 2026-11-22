# 3.2 RMA-score for non-overlapping multiclass segmentation

## Figure caption (what the figure must convey)

Figure 1: Comparison of Argmax-prob and RankSEG-RMA. (a) Argmax-prob: each pixel is predicted to the class with the highest probability. (b) RankSEG-RMA: segmentation masks $\hat { \overline { { \mathcal { I } } } } _ { c } ^ { + }$ for each class are obtained independently; non-overlapping parts $\widehat { \cal T } _ { c }$ are accepted, while overlaps ${ \widehat { \cal T } } ^ { \mathrm { o v e r l a p } }$ are resolved by applying argmax over RMA-scores.

## Method section

# 3.2 RMA-score for non-overlapping multiclass segmentation

To extend RankSEG to non-overlapping multiclass segmentation, a natural approach is first applying binary RankSEG to each class independently, and then address any overlaps. As discussed in the introduction, perfectly addressing overlaps is currently beyond the capabilities of RankSEG, as the non-overlapping constraint leads to a nonlinear assignment problem [Kuhn, 1955], which is generally computationally intractable. Therefore, the focus of this section is on utilizing RMA to solve overlapping pixels provided by RankSEG, ultimately producing non-overlapping segmentation.

Figure 1: Comparison of Argmax-prob and RankSEG-RMA. (a) Argmax-prob: each pixel is predicted to the class with the highest probability. (b) RankSEG-RMA: segmentation masks $\hat { \overline { { \mathcal { I } } } } _ { c } ^ { + }$ for each class are obtained independently; non-overlapping parts $\widehat { \cal T } _ { c }$ are accepted, while overlaps ${ \widehat { \cal T } } ^ { \mathrm { o v e r l a p } }$ are resolved by applying argmax over RMA-scores.

Our solution draws inspiration from Argmax-prob method, which efficiently resolves non-overlapping constraint by assigning pixels to their highest-probability classes, that is,

$$
\widehat { \delta } _ { j } = \underset { c \in [ C ] } { \operatorname { a r g m a x } } \widehat { p } _ { c , j } \quad \forall j \in [ d ] ,
$$

where $\widehat { p } _ { c , j }$ is the estimated probability of pixel $j$ belonging to class $c$ . This approach is computationally befficient but does not guarantee optimal performance. One reason is that merely examining probability values does not accurately reflect how individual pixel assignments contribute to segmentation metrics. To address this issue, we extend the probability in the argmax framework to a Dice/IoU-related score. Unlike the probability score, our proposed score function is grounded on the Bayes rule in Theorem 1 and can be efficiently computed by RMA. We refer to the score function as RMA-score.

# Algorithm 2 RankDice-RMA-Multiclass

Input: Estimated probability map $\widehat { \mathbf { p } } \in [ 0 , 1 ] ^ { C \times d }$ .

bOutput: The predicted segmentation mask ${ \widehat { \delta } } \in [ C ] ^ { d }$

1: $^ { \prime * }$ Obtain overlapping segmentation mask $^ { * / }$   
2: for $c = 1$ to $C$ do 3: $\widehat { \psi } _ { c } =$ RankDice-RMA-Binary $( \widehat { \mathbf { p } } _ { c } ) , \widehat { \mathcal { T } } _ { c } ^ { + } = \{ j : \widehat { \psi } _ { c , j } = 1 \} .$   
4: end for   
5: $^ { \prime * }$ Resolve overlapping by argmax over RMA-scores \*/ 6: Identify overlapping indices, $\begin{array} { r } { \widehat { \mathcal { T } } ^ { \mathrm { o v e r l a p } } = \bigcup _ { c \neq c ^ { \prime } } ( \widehat { \mathcal { T } } _ { c } ^ { + } \cap \widehat { \mathcal { T } } _ { c ^ { \prime } } ^ { + } ) } \end{array}$ . 7: for $c = 1$ to $C$ do 8: Discard assignments for overlapping pixels, Ic = I+c \ Ioverlap.   
9: Accept prediction for not overlapping pixels, $\widehat { \delta } _ { j } = c$ for $j \in \widehat { \mathcal { I } } _ { c }$ .   
10: end for   
11: Compute RMA-scores, $\widehat { \Delta } _ { c , j }$ via (7) for $j \in \widehat { \mathcal { I } }$ overlap and $c \in [ C ]$ .   
12: Resolve overlapping by argmax, $\widehat { \delta } _ { j } = \mathrm { a r g m a x } _ { c \in [ C ] } \widehat { \Delta } _ { c , j }$ for $j \in \widehat { \mathcal { T } } ^ { \mathrm { o v e r l a p } }$ .   
13: Return $\widehat { \delta }$

To proceed, let $\widehat { \cal T } _ { c } ^ { + }$ denote the index set of pixels assigned to class $c$ by RankSEG, ${ \widehat { \cal T } } ^ { \mathrm { o v e r l a p } } =$ $\cup _ { c \neq c ^ { \prime } } ( \widehat { \underline { { \tau } } } _ { c } ^ { + } \cap \widehat { \underline { { \tau } } } _ { c ^ { \prime } } ^ { + } )$ the index set of overlapping pixels, and $\widehat { \mathcal { T } } _ { c } = \widehat { \mathcal { T } } _ { c } ^ { + } \setminus \widehat { \mathcal { T } } ^ { \mathrm { o v e r l a p } }$ the non-overlapping part, as illustrated in Figure 1. We resolve $\widehat { \mathcal { T } } ^ { \mathrm { o v e r l a p } }$ to ensure segmentation masks are non-overlapping:

$$
\widehat { \delta } _ { j } = \underset { c \in [ C ] } { \mathrm { a r g m a x } } \widehat { \Delta } _ { c , j } , \quad \forall j \in \widehat { \mathcal { T } } ^ { \mathrm { o v e r l a p } } ,
$$

where $\widehat { \Delta } _ { c , j }$ is increment of Dice-RMA by adding pixel $j$ for class $c$ , which is defined as:

$$
\widehat { \Delta } _ { c , j } = \widehat { \pi } _ { \mathrm { R M A } } ( \widehat { T } _ { c } \cup \{ j \} ) - \widehat { \pi } _ { \mathrm { R M A } } ( \widehat { T } _ { c } ) = \frac { 2 \left( \widehat { p } _ { c , j } + \sum _ { i \in \widehat { \mathcal { X } } _ { c } } \widehat { p } _ { c , i } \right) } { | \widehat { T } _ { c } | + \widehat { \mu } _ { c } + 2 } - \frac { 2 \sum _ { i \in \widehat { \mathcal { X } } _ { c } } \widehat { p } _ { c , i } } { | \widehat { T } _ { c } | + \widehat { \mu } _ { c } + 1 } ,
$$

where $\begin{array} { r } { \widehat { \mu } _ { c } = \sum _ { j = 1 } ^ { d } \widehat { p } _ { c , j } } \end{array}$ represents the estimated mean volume of class $c$ . Intuitively, (6) maximizes the immediate improvement by choosing the class that yields the highest marginal gain in the DiceRMA objective. While this greedy solution does not guarantee a globally optimal assignment over all overlapping pixels simultaneously, it is computationally efficient and empirically effective for reducing overlap and improving final segmentation performance.

To summarize, the procedure of RankDice-RMA for multiclass segmentation is presented in Algorithm 2. After applying binary RankDice-RMA, the predicted set $\widehat { \cal T } _ { c } ^ { + }$ of each class $c$ is obtained. The overlapping pixels ${ \widehat { \cal T } } ^ { \mathrm { o v e r l a p } }$ are then identified, and the assignments for these pixels are discarded. The non-overlapping pixels $\widehat { \cal T } _ { c }$ are assigned to their respective classes. Finally, we compute the RMA-scores for the overlapping pixels and resolve overlaps by selecting the class with the highest score. The complexity for addressing overlapping is $\mathcal { O } ( C d )$ , which is no worse than Argmax-prob.
