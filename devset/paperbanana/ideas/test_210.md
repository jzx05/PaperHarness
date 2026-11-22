# 3.3 RobustMerge: Parameter-Efficient Model Merging for MLLMs

## Figure caption (what the figure must convey)

Figure 4: Diagram of RobustMerge. Tasks are divided into seen and unseen ones. Checkpoints of seen tasks are trained employing the standard individual training and are merged following the pipeline of inter-parameter adaptation. During inference, the merged model is required to both enhance seen tasks and be generalizable to unseen tasks with an unknown distribution.

## Method section

# RobustMerge: Parameter-Efficient Model Merging for MLLMs with Direction Robustness

Fanhu Zeng1 Haiyang Guo1 Fei $\mathbf { Z } \mathbf { h } \mathbf { u } ^ { 2 * }$ Li Shen3 Hao Tang4∗

1MAIS, Institute of Automation, Chinese Academy of Sciences 2Centre for Artificial Intelligence and Robotics, HKISI-CAS 3School of Cyber Science and Technology, Shenzhen Campus of Sun Yat-sen University 4State Key Laboratory of Multimedia Information Processing, School of Computer Science, Peking University challengezengfh@gmail.com, guohaiyang2023@ia.ac.cn, zhfei2018@gmail.com, shenli6@mail.sysu.edu.cn, haotang@pku.edu.cn

# Abstract

Fine-tuning pre-trained models with custom data leads to numerous expert models on specific tasks. Merging models into one universal model to empower multi-task ability refraining from data leakage has gained popularity. With the expansion in data and model size, parameter-efficient tuning becomes the common practice for obtaining task-specific models efficiently. However, few methods are dedicated to efficient merging, and existing methods designed for full fine-tuning merging fail under efficient merging. To address the issue, we analyze from low-rank decomposition and reveal that direction robustness during merging is crucial for merging efficient modules. We furthermore uncover that compensating for the gap between stark singular values contributes to direction robustness. Therefore, we propose RobustMerge, a training-free parameter-efficient merging method with complementary parameter adaptation to maintain direction robustness. Specifically, we (1) prune parameters and scale coefficients from inter-parameter relations for singular values to maintain direction stability away from task interference, and (2) perform cross-task normalization to enhance unseen task generalization. We establish a benchmark consisting of diverse multimodal tasks, on which we conduct experiments to certify the outstanding performance and generalizability of our method. Additional studies and extensive analyses further showcase the effectiveness. Code is available at https://github.com/AuroraZengfh/RobustMerge.

# 3.3 RobustMerge: Parameter-Efficient Model Merging for MLLMs

Motivated by the observations, we introduce a novel model merging method for parameter-efficient components, which targets maintaining direction robustness and compensating for the gap between singular values by adaptively scaling tail singular values. As is illustrated in Fig. 4, our approach is divided into pruning and complementary parameter scaling and cross-task normalization.

Pruning and complementary parameter scaling. Due to significantly wider distributions, changing larger parameters are more likely to alter directions in low-rank space. Therefore, rather than electing parameters of the same sign [62, 18] with delicate design, we simplify the definition of ineffective parameters to be those with small values in magnitude. In this way, the direction of matrices is not greatly changed by reserving larger parameters, and knowledge of the specific task is therefore retained when mitigating interference between models of different tasks. Consequently, with $\mathcal { M } ( \cdot )$ as the binary operation matrix, the updated matrices can be formulated as:

$$
\widetilde { \mathbf { A } } = \mathcal { M } _ { \mathrm { A } } ( k ) \odot \mathbf { A } , \quad \widetilde { \mathbf { B } } = \mathcal { M } _ { \mathrm { B } } ( k ) \odot \mathbf { B } ,
$$

where $\odot$ stands for element-wise multiplication, and $k$ is the pruning rate of parameters. Formally, it sets $k$ percentage of parameters with small values sorted by magnitude to zero. Fig. 3a shows its utility in altering distribution and scaling tail singular values.

After pruning ineffective parameters, the remaining ones should be refined to scale tail singular values and complement the performance gap caused by task interference. Considering that explicitly operating on decomposed matrices is time-consuming, we directly adjust original low-rank matrices to achieve the same goal inspired by the asymmetry and correlation between two LoRA modules stated in Sec. 3.2 and that $\mathbf { A }$ is almost orthogonal in high-dimensional space. Specifically, we propose to adaptively adjust singular values through complementary parameter scaling for transforming $\mathbf { B }$ to compensate for performance deficiencies resulting from the gap between singular values. As A follows a uniform distribution, we construct scaling coefficients from the statistical characteristics of A for singular values. We define the scaling matrix $\mathbf { S }$ as a diagonal matrix, and the elements on the diagonal are:

$$
\mathbf { S } ^ { i } = \frac { \sum _ { j = 1 } ^ { d _ { i } } \mathrm { a b s } ( \mathbf { A } _ { [ i , j ] } ) } { \sum _ { j = 1 } ^ { d _ { i } } \mathrm { a b s } ( \mathcal { M } _ { \mathrm { A } [ i , j ] } \odot \mathbf { A } _ { [ i , j ] } ) } , \quad i = 1 , \cdots , r .
$$

This can be viewed as singular value adaptation in low-rank space, in which small values of each model are effectively increased in larger proportions (Fig. 3b), thereby contributing to minimizing task conflicts aroused by direction instability while refraining from explicit computation of decomposition.

Cross-task normalization. Complementary parameter scaling coefficient S is determined in a task-independent manner. On the one hand, the imbalance in data size between different seen tasks leads to overfitting for data-abundant tasks and underfitting for datascarce tasks. Additionally, it also poses a negative effect on the generalization to unseen tasks. Consequently, we conduct normalization on scaling matrices across all tasks to reduce the impact of coefficient imbalance, mathematically formulated as:

$$
\widetilde { \mathbf { S } } _ { n } ^ { i } = \mathbf { S } _ { n } ^ { i } / \sum _ { n = 1 } ^ { N } \mathbf { S } _ { n } ^ { i } , n = 1 , \cdots , N .
$$

The normalization provides more balance across diverse types of tasks and therefore achieves more stable performance. It also enhances the ability on unseen tasks, which is shown in Fig. 5c. The final efficient parameter can be rewritten as follows:

$$
\Delta \widetilde { \mathbf { W } } _ { n } = \widetilde { \mathbf { B } } _ { n } \cdot \widetilde { \mathbf { S } } _ { n } \cdot \widetilde { \mathbf { A } } _ { n } , n = 1 , \cdots , N ,
$$

and the merged model weights can be obtained by adding merged parameter-efficient

Input: Fine-tuned models $\{ \mathbf { A } _ { n } , \mathbf { B } _ { n } \} _ { i = 1 } ^ { n }$ , pruning rate $k$ , rank $r$ and $\lambda$   
Output: Merged Parameter-Efficient Model W   
$\triangleright$ Step 1: Pruning and Complementary Parameter Scaling. $\mathcal { M } _ { \mathrm { A } } ( k ) =$ binary(set_topk_nonzero $( \mathbf { A } , k )$ ) $\mathcal { M } _ { \mathrm { B } } ( k ) =$ binary(set_topk_nonzero $( \mathbf { B } , k )$ ) $\widetilde { \mathbf { A } } = \mathcal { M } _ { \mathrm { A } } ( k ) \odot \mathbf { A }$ $\widetilde { \mathbf { B } } = \mathcal { M } _ { \mathrm { B } } ( k ) \odot \mathbf { B }$   
forall $i = 1 , \cdots , r$ do   
$\begin{array} { r l } { \big | } & { { } \mathbf { S } ^ { i } = \sum _ { j = 1 } ^ { d _ { i } } \mathrm { a b s } ( \mathbf { A } _ { [ i , j ] } ) / \sum _ { j = 1 } ^ { d _ { i } } \mathrm { a b s } ( \mathcal { M } _ { \mathbf { A } [ i , j ] } \odot \mathbf { A } _ { [ i , j ] } ) } \end{array}$   
▷ Step 2: Cross-Task Normalization.   
forall $n = 1 , \cdots , N$ do   
$\begin{array} { r } { \widetilde { \bf S } _ { n } ^ { i } = { \bf S } _ { n } ^ { i } / \sum _ { n = 1 } ^ { N } { \bf S } _ { n } ^ { i } } \end{array}$   
end   
$\triangleright$ Obtain parameter-efficient modules.   
forall $n = 1 , \cdots , N$ do $\widetilde { \mathbf { S } } _ { n } = \mathrm { D i a g } ( \mathbf { S } _ { n } ^ { i } )$ $\Delta \widetilde { \bf W } _ { n } \gets \widetilde { \bf B } _ { n } \cdot \widetilde { \bf S } _ { n } \cdot \widetilde { \bf A } _ { n }$   
end   
$\triangleright$ Merge parameter-efficient modules.   
$\begin{array} { r } { \mathbf { W }  \mathbf { W _ { 0 } } + \lambda \sum _ { n = 1 } ^ { N } \Delta \widetilde { \mathbf { W } } _ { n } } \end{array}$   
return W

modules of all tasks. It should be emphasized that during the whole merging process, no validation data or extra information storage of seen tasks is required, certifying the superiority of the method.
