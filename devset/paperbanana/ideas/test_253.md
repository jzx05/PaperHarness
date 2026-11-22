# 3 Method

## Figure caption (what the figure must convey)

Figure 1: Structure of Mamba2 and the corresponding TF-MAS method. To emphasize the key points, we focus primarily on the components related to the computation of the proxy in the Mamba2 structure, while omitting variables such as $z$ and dt.

## Method section

# 3 Method

# 3.1 Proxy design

[18] has been shown that if multiple attention modules are concatenated without the inclusion of regularization layers, the rank of the output during forward propagation will converge to 1 as the number of attention modules approaches infinity, a phenomenon known as rank collapse. Furthermore, [13] points out that the forward process of the attention module is essentially consistent with that of the SSD module, differing only in the representation of each variable. Therefore, we can reason that stacking multiple SSD modules will also result in rank collapse. A theoretical proof is provided in Subsection C.1 of the technical appendix, and we also verify this by experiments in Subsection 4.4. This phenomenon will affect the expressiveness of the network. This can be regarded as a reason why the Mamba2 network necessitates the use of regularization layers (see Figure 1). However, as described in [18], regularization layers can only partially mitigate rank collapse and cannot entirely eliminate it. Therefore, inspired by the evaluation method for Multi-head Self-Attention (MSA) in ZeroLM [69], we consider designing a new proxy to evaluate the performance of different Mamba2 models by measuring the rank collapse magnitude.

ZeroLM states that rank collapse magnitude of outputs can be measured by calculating the rank of the weights after network initialization. To reduce the computational overhead of the proxy, further theoretical analysis has transformed this into computing the product of the nuclear norm of the weights and the nuclear norm of the gradients of the weights. In attention module, the weights are typically the transformation matrices from input to query/key/value via a fully connected layer, while in Mamba2 block, the operations from $U$ to $\boldsymbol { X }$ , $\textbf {  { B } }$ , and $C$ are not merely a fully connected layer; they also involve convolution and SiLU. Here, we represent the transformation matrices from $U$ to $X , B$ , and $C$ in Mamba2 block as $W _ { X }$ , $W _ { B }$ , and $W _ { C }$ , thus the sizes are $\mathsf { W } \times \mathsf { P }$ , $\mathsf { W } \times \mathsf { N }$ , and $\mathsf { W } \times \mathsf { N }$ , respectively. Due to the existence of convolution and SiLU, $W _ { X }$ , $W _ { B }$ , and $W _ { C }$ do not equal to the weight of the fully connected layer. Consequently, to compute the score of the network, we first need to determine $W _ { X } , W _ { B }$ , and $W _ { C }$ . Below, we illustrate the calculation of $W _ { X }$ as an example. We have

$$
U W _ { X } = X .
$$

The solution of Equation (2) depends on the shape of $U$ , i.e, the relationship between $\top$ and $\mathsf { W }$ , and for different cases, we will adopt different measures to determine $W _ { X }$ .

Case 1: ${ \mathsf { T } } = { \mathsf { W } }$ . In the absence of prior knowledge about the input data, we can assume that the elements in $U$ are independent and follow a normal distribution; the reasonableness of this assumption is elaborated in Subsection C.2 of the technical appendix. It can be proven that, in this case, the probability of the matrix being full rank is 1 (the proof is provided in Subsection C.3 of the technical appendix). Therefore, we can directly compute $\bar { \pmb { W } } _ { X } = \bar { \pmb { U } } ^ { - 1 } \pmb { X }$ .

Case 2: ${ \mathsf { T } } < { \mathsf { W } }$ . It can be shown that the probability of each column of $\boldsymbol { X }$ lying within the column space of $U$ is 1 (the proof is provided in Subsection C.4 of the technical appendix), leading to the conclusion that Equation (2) has infinitely many solutions. To minimize the structural risk of the model, we seek to find $W _ { X }$ that minimizes the 2-norm, i.e., solve

$$
\operatorname * { a r g m i n } _ { W _ { X } } \left\| W _ { X } \right\| _ { 2 } , \quad \mathrm { s . t . } \quad U W _ { X } = X .
$$

We employ the least squares method for this. First, we perform Singular Value Decomposition (SVD) on $U$ , obtaining $U = V _ { 1 } { \pmb { \sigma } } V _ { 2 } ^ { \top }$ , where $V _ { 1 }$ and $V _ { 2 }$ are orthogonal matrices, and $\sigma$ is a diagonal matrix. Based on this, the Moore-Penrose pseudoinverse of $U$ can be computed as $U ^ { + } = { { V } _ { 2 } } { { \pmb { \sigma } } ^ { + } } { { V } _ { 1 } } ^ { \top }$ , where $\pmb { \sigma } ^ { + }$ is the pseudoinverse of $\sigma$ . We ultimately obtain

$$
\operatorname * { a r g m i n } _ { W _ { X } } \| W _ { X } \| _ { 2 } = U ^ { + } X .
$$

Case 3: ${ \mathsf { T } } > { \mathsf { W } }$ . In contrast to Case 2, the probability of each column of $\boldsymbol { X }$ lying within the column space of $U$ is 0 (the proof is provided in Subsection C.5 of the technical appendix), leading to the conclusion that Equation (2) has no solutions. Thus, it is impossible to find a $W _ { X }$ that accurately substitutes for the mapping from $U$ to $\boldsymbol { X }$ . Therefore, we seek to find an approximate $W _ { X }$ such that the result of the linear mapping is as close as possible to $\boldsymbol { X }$ . That is, we solve

$$
\underset { { \pmb W } _ { X } } { \operatorname { a r g m i n } } \ : \| { \pmb U } { \pmb W } _ { X } - { \pmb X } \| _ { F } .
$$

We again utilize the least squares method, yielding the calculation process consistent with Case 2. Considering that $W _ { X }$ is obtained via the pseudoinverse approximation, we quantify how this error propagates and affects proxy reliability in Subsection C.6 of the technical appendix.

Now we finish the calculation of $W _ { X }$ . The calculations for $W _ { B }$ and $W _ { C }$ follow a similar process, except that all instances of $\mathsf { P }$ in the matrix sizes are replaced with N. It can be observed that the solutions for $W _ { X }$ , $W _ { B }$ , and $W _ { C }$ essentially resolve a set of matrix equations of the form $A W = B$ . To speed up the computation, we can concatenate all equations where $\pmb { A }$ and $\textbf {  { B } }$ have the same dimensions along the batch size dimension before computation, making full use of the parallel acceleration advantages offered by devices.

After obtaining $W _ { X }$ , $W _ { B }$ , and $W _ { C }$ for each Mamba2 block, we can compute the network score using the method described in [69]. However, unlike the approach in [69], these weights are not parameters of the network, and thus their gradients cannot be directly obtained through backpropagation. Nevertheless, via chain rule and matrix calculus, we can easily calculate their values by $\begin{array} { r } { \frac { \mathbf { \bar { \partial } } \mathbf { \mathcal { L } } } { \partial \mathbf { W } _ { X } } = \pmb { U } ^ { \top } \frac { \partial \mathcal { L } } { \partial \pmb { X } } } \end{array}$ = U ⊤ ∂L , ∂L $\begin{array} { r } { \frac { \partial \mathcal { L } } { \partial W _ { B } } = U ^ { \top } \frac { \partial \mathcal { L } } { \partial B } } \end{array}$ , and $\begin{array} { r } { \frac { \partial \mathcal { L } } { \partial W _ { \mathcal { C } } } = U ^ { \top } \frac { \partial \mathcal { L } } { \partial C } } \end{array}$ . Besides, there are also weights, $W _ { \mathrm { o u t } }$ , in output layer of Mamba2 blocks, which functions similarly to the subsequent linear layer in attention modules; thus, it participates in the score calculation as well. Specifically, the calculation formula for our proxy, TF-MAS, is

$$
\mathrm { T F \mathbf { \mathrm { \mathrm { - } } M A S } } = \sum _ { i = 1 } ^ { l } \left( \sum _ { x \in \{ X , B , C , \mathrm { o u t } \} } \left\| \frac { \partial \mathcal { L } } { \partial W _ { x } } \right\| _ { \mathrm { n u c } } \| W _ { x } \| _ { \mathrm { n u c } } \right) .
$$

It should be pointed out that although multiplying parameter-related terms and gradient-related terms has already been applied in existing methods [69, 38], none of these methods have provided theoretical proof. We believe that multiplication can amplify or suppress certain characteristics based on the magnitude of parameters and gradients. When both parameters and gradients are large, their product significantly increases, thereby highlighting this important information in the evaluation metric. This enables architecture search to prioritize network architectures with larger parameters and gradients, as these architectures may have stronger learning ability and adaptability during training.

We presents the pseudocode of our proxy computation process in Section D of the technical appendix.

# 3.2 Search space

The design of the search space generally follows the design principles outlined in [10]. Specifically, we have set the following 4 AHs:

• Depth (D): the number of Mamba2 blocks.   
• Width (W): the dimension of each token.   
• State dimension (N): the dimensionality of the state space.   
• Number of heads (H): the number of heads in each Mamba2 block.

All 4 AHs are positive integers. We set the dimension of each head to 64, which is consistent with the original Mamba2. This indicates that the number of columns in $\boldsymbol { X }$ is 64H. We denote this search space as SSMamba2 (Search Space of Mamba2). Moreover, to enhance the flexibility of the network architecture, and inspired by [10], we extend SSMamba2 to form VWSSMamba2 (Variable Width Search Space of Mamba2). The candidate networks within this search space differ from existing Mamba2; thus, we refer to them as VWMamba2 (Variable Width of Mamba2). This design permits the values of N and $\mathsf { H }$ to differ across layers, meaning that for a specific network, N and H are no longer solely positive integers but rather D-dimensional vectors, where the $i$ -th element represents the values of $\mathsf { N }$ and H in the $i$ -th layer. It should be noted that our work follows the same protocol as [18] and uniformly employs skip connections in all candidate networks.

The range of values for each AH is determined by the expected computational cost. Suppose the expected computational overhead is provided by an upper limit of parameter number, denoted by $c _ { 0 }$ . When constructing SSMamba2, we will reference an existing Mamba2 model, referred to as the reference model2, to construct a virtual benchmark model. This benchmark model must satisfy two conditions: (a) According to the scaling rule, we want this benchmark model to be a proportional scaling of the reference model. (b) The capacity of this benchmark model must equal $c _ { 0 }$ .

Let the AHs of the reference model be $\mathsf { D } _ { r }$ , $\mathsf { W } _ { r }$ , $\mathsf { N } _ { r }$ , and ${ \sf H } _ { r }$ , and the AHs of the benchmark model be $\mathsf { D } _ { b }$ , $\mathsf { W } _ { b }$ , $\mathsf { N } _ { b }$ , and $\mathsf { H } _ { b }$ . According to condition (a), the equations $\mathsf { D } _ { b } = k \mathsf { D } _ { r }$ , $\mathsf { W } _ { b } = k \mathsf { W } _ { r }$ , $\mathsf { N } _ { b } \ = \ k \mathsf { N } _ { r }$ , and $\mathsf { H } _ { b } \ = \ k \mathsf { H } _ { r }$ (where $k$ is a positive constant) should be satisfied. Besides, the parameter number of an existing Mamba2 model can be computed as $\mathsf { W } + 2 \mathsf { V W } + \mathsf { D W } + 1 0 \mathsf { D N } +$ $\mathrm { 3 8 7 D H + 2 D W N + 1 9 3 D W H }$ (calculation details can be found in Section E of the technical appendix), where $\vee$ is the dictionary length, a predetermined value. According to condition (b), we have $\mathsf { W } _ { b } + 2 \mathsf { W } \mathsf { W } _ { b } + \mathsf { D } _ { b } \mathsf { W } _ { b } + 1 0 \mathsf { D } _ { b } \mathsf { N } _ { b } + 3 8 7 \mathsf { D } _ { b } \mathsf { H } _ { b } + 2 \mathsf { D } _ { b } \mathsf { W } _ { b } \mathsf { N } _ { b } + 1 9 3 \mathsf { D } _ { b } \mathsf { W } _ { b } \mathsf { H } _ { b } = c _ { 0 }$ . By substituting $\mathsf { D } _ { b } = k \mathsf { D } _ { r }$ , $\mathsf { W } _ { b } = k \mathsf { W } _ { r }$ , ${ \Nu } _ { b } = k { \Nu } _ { r }$ , and $\mathsf { H } _ { b } = k \mathsf { H } _ { r }$ into the equation and rearranging, we obtain a cubic equation in terms of $k$ ,

$$
\left( 2 \mathsf { D } _ { r } \mathsf { W } _ { r } \mathsf { N } _ { r } + 1 9 3 \mathsf { D } _ { r } \mathsf { W } _ { r } \mathsf { H } _ { r } \right) k ^ { 3 } + \left( 2 \mathsf { W } \mathsf { W } _ { r } + \mathsf { D } _ { r } \mathsf { W } _ { r } + 3 8 7 \mathsf { D } _ { r } \mathsf { H } _ { r } + 1 0 \mathsf { D } _ { r } \mathsf { N } _ { r } \right) k ^ { 2 } + \mathsf { W } _ { r } k = c _ { 0 } .
$$

This equation can be solved using the quadratic formula (it is clear that the equation has a unique solution). Once $k$ is obtained, the AHs of the benchmark model can be determined. It is important to note that the AHs determined using this method are likely not integers; thus, we refer to this benchmark model as virtual. The benchmark model does not need to be physically constructed; it merely serves as a reference for determining the range of AHs. Ultimately, we will take $\begin{array} { r } { \lceil 0 . 6 \times \frac { x _ { b } } { I _ { x } } \rceil \cdot I _ { x } } \end{array}$ and $\begin{array} { r } { \lfloor 1 . 6 \times \frac { x _ { b } } { I _ { x } } \rfloor \cdot I _ { x } } \end{array}$ as the minimum and maximum values for the AHs, respectively, where the symbol $x$ can represent D, W, $\mathsf { N }$ , or H, and $I _ { x }$ is a positive integer. In colloquial terms, this means that each AH can take on all values between 0.6 times and 1.6 times the corresponding benchmark model AH. The choice of the limits are based on previous design experiences of search spaces [10, 51].

Table 1: Ranking correlation on VMSSMamba2Bench_2.7B. The names of the datasets LD, HS, OBQA, WG are abbreviations for LAMBADA, HellaSwag, OpenbookQA, and WinoGrande, respectively. The names of the proxies #Param, AC, HI, HC are abbreviations for Parameter Number, Attention Confidence, Head Importance, Head Confidence, respectively. For target, G, C, T, M means general, CNN, Transformer, Mamba, respectively. Best results in bold.   
Additionally, within the search space, we must ensure that the values are multiples of $I _ { x }$ . Considering the scales of each AH, we set $I _ { \mathsf { D } } = 1$ , $I _ { \mathsf { W } } = 3 2 $ , $I _ { \mathsf { N } } = 8$ , and $I _ { \mathsf { H } } = 1$ .

If the expected computational overhead is provided in terms of FLOPs or inference time, it becomes challenging to accurately determine the benchmark model using the aforementioned method. To estimate the rough range of AHs, we approximately assume that both FLOPs and inference time are proportional to the number of parameters.

Upon completing the construction of SSMamba2, we maintain the limits for each AH while extending the values of $\mathsf { N }$ and H from integers to D-dimensional vectors, resulting in VWSSMamba2.

Finally, a question worth investigating is how the time complexity of the proxy varies with different AHs. Encouragingly, we derive that when any of W, N, H, P approaches infinity, the time complexity grows linearly. A detailed analysis is provided in Subsection C.7 of the technical appendix. This demonstrates the practicality of our method.
