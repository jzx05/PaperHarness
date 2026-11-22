# 4 Hadamax Encoder

## Figure caption (what the figure must convey)

Figure 2: Encoder architectures of DQN, PQN , the proposed Hadamard max-pooling (Hadamax) encoder and the Impala ResNet-15 encoder (from left to right). In the Hadamax encoder, downsampling is facilitated by max-pooling operators. Furthermore, we apply a Hadamard product between parallel representation layers. The implementation is straightforward and can be found in Appendix B. These changes allow for a substantial increase in algorithm performance, while keeping general encoder structure, convolutional depth and algorithmic hyperparameters unchanged.

## Method section

# 4 Hadamax Encoder

The first human-level performance in the Atari-57 domain was achieved with the ’Nature’ DQN encoder design [38]. The general effectiveness of this architecture, as well as the problems with scaling in deep RL, has led to this architecture’s use even in the modern state-of-the-art algorithms such as PQN [17]. In this section, we provide the reasoning and implementation of the proposed Hadamard max-pooling augmentation of the original DQN encoder. For reproducibility purposes, we refer the reader to a detailed implementation of the proposed architecture in Appendix B.

Figure 2: Encoder architectures of DQN, PQN , the proposed Hadamard max-pooling (Hadamax) encoder and the Impala ResNet-15 encoder (from left to right). In the Hadamax encoder, downsampling is facilitated by max-pooling operators. Furthermore, we apply a Hadamard product between parallel representation layers. The implementation is straightforward and can be found in Appendix B. These changes allow for a substantial increase in algorithm performance, while keeping general encoder structure, convolutional depth and algorithmic hyperparameters unchanged.

# 4.1 Design Choice 1: Down-sampling by Max-pooling

As pixel-based observations are high-dimensional, the encoder must effectively compress the state representation to enable the downstream RL algorithm to converge within a reasonable number of updates. In the conventional DQN encoder, this compression is achieved by the convolutional operations (See Fig. 2), where the compression is determined by the convolutional kernel size and stride. In contrast, when examining the well-known and widely used Impala ResNet-15 encoder in RL [13], max-pooling is responsible for the bulk of feature compression. The resulting effect is that minimizing convolutional strides and adding max-pooling allows for the selection of a more dense representation of convolutional features, and subsequently emphasizes the strongest signals. Additionally, the use of max-pooling adds a slight translation invariance to the important features. We therefore hypothesize that the use of max-pooling in RL is, although widely implemented in supervised learning, relatively overlooked. In the Hadamax encoder, convolutional down-sampling is therefore replaced by max-pooling operators. Furthermore, in contrast to the average-pooling used by the original supervised learning ResNet architecture [25], the Hadamax encoder max-pools the final features before flattening to the linear layer. Since value functions in RL should be able to show strong correlations with the most important features, average-pooling before the linear layer will achieve the opposite, as it smoothens out feature importance.

The max-pooling design choices; max-pooling and downsampling instead of convolutional downsampling, followed by max-pooling without down-sampling before flattening, are thus respectively influenced by the ResNet-15 (Impala) RL encoder and the original ResNet. However, in stark contrast to both residual encoders mentioned, the Hadamax encoder remains shallow (3 convolutional layers), and therefore no residual connections need to be applied.

# 4.2 Design Choice 2: Application of Hadamard Representations

Although multiplicative interactions have been commonly used in Deep Learning architecture [52, 56, 11], their application in RL remains limited. Recent work however has shown that the effective rank (ER [32, 18]) and downstream performance improved when training deep RL in the Atari domain, by defining hidden layers as Hadamard products [31]. Hadamard products between hidden layers enable richer high-dimensional interactions within the representation space, without increasing hidden layer dimensionality. This leads to more network capacity without explicitly scaling the network, which is often unstable in RL. Specifically, any hidden layer $z ^ { j } \in { \mathcal { Z } }$ , with layer depth $j$ , will be the Hadamard product of two parallel layers connected to the preceding hidden layer $z ^ { j - 1 }$ :

$$
z ^ { j } = f ( z ^ { j - 1 } A _ { 1 } ^ { j - 1 } ) \odot f ( z ^ { j - 1 } A _ { 2 } ^ { j - 1 } ) ,
$$

where $A$ is a weight matrix, $f ( * )$ is a nonlinear activation and the bias layers are left out for simplicity. As PQN employs layer normalization for training stability, and every representation is max-pooled, the final Hadamax representation layers can be defined as:

$$
z ^ { j } = M P \bigg ( f \big ( L N ( z ^ { j - 1 } A _ { 1 } ^ { j - 1 } ) \big ) \odot f \big ( L N ( z ^ { j - 1 } A _ { 2 } ^ { j - 1 } ) \big ) \bigg ) .
$$

Where LN and MP represent layer normalization and max-pooling, respectively. It is worth noting that contrary to recent work on Hadamard representations [31], we show the possibility of successfully applying Hadamard products to zero-saturating activation functions such as ReLU or GELU [26]. We believe this is possible due to the relative training stability increase of PQN over DQN, as a result of applying LayerNorm and the removal of the target network and replay buffer. This training stability correlates with a minimal amount of dead neurons in the representation [51], which even leads to the ability to do element-wise multiplication of zero-saturating (sparse) neurons without increasing dead neurons.

# 4.3 Design Choice 3: Gaussian Error Linear Unit

The Gaussian Error Linear Unit (GELU) is used in various neural network architectures, the most notable applications being in transformer-based architectures such as BERT [12] and GPT [44].

It is defined as:

$$
\mathrm { G E L U } ( x ) = x \Phi ( x )
$$

where $\Phi ( x )$ is the cumulative distribution function of the standard normal distribution. Equivalently, it can be expressed using the error function as:

$$
\mathrm { G E L U } ( x ) = 0 . 5 x \left( 1 + \mathrm { e r f } \left( { \frac { x } { \sqrt { 2 } } } \right) \right)
$$

In contrast to the ReLU, which converts negative inputs to zero, GELU permits small negative values to pass through in a softened form (See Fig. 3), allowing more stable gradient flow for negative inputs. Overall, GELU has been shown to improve performance in various deep learning tasks, including computer vision and natural language processing [26]. In the

Figure 3: ReLU and GELU.

Hadamax encoder, we therefore replace all the original ReLU activation functions with the GELU.

# B Hadamax Encoder Code

We provide the full JAX-based code of the Hadamax encoder for reproducibility purposes.

# Input $=$ input_obs , a frame - stacked Atari observation $\mathrm { ~  ~ { ~ 2 ~ } ~ } \textbf { x } = \mathrm { ~ \ j ~ n ~ p ~ }$ . transpose ( input_obs , (0 , 2 , 3 , 1) ) $\mathrm { ~ 3 ~ } \textbf { X } = \textbf { X } / \ : \ : 2 5 5 . 0$ 4 # First block $\mathrm { ~ \bf ~ x ~ } 1 = \mathrm { ~ \bf ~ n ~ n ~ }$ . Conv (32 , kernel_siz $\boldsymbol { \mathsf { e } } = ( 8 \ , \ \ 8 )$ , stride $\mathbf { s } = ( \ 1 \ , \ \ \ \ 1 )$ , paddin $. g = "$ SAME ", 6 kernel_init $= \mathbf { n n }$ . initializers . xavier_normal () ) $\mathtt { ( x }$ ) x2 = nn . Conv (32 , kernel_si $\Xi \in = ( 8 \ , \quad 8 )$ , strides $=$ (1 , 1) , paddin $\zeta = "$ SAME ", 8 kernel_init $= \mathbf { n n }$ . initializers . xavier_normal () ) ( x ) 9 $\begin{array} { r l } { \mathbf { x } 1 } & { { } = } \end{array}$ normalize ( x1 ) # Normalize before activation   
10 $\begin{array} { r l } { \mathbf { x } 2 } & { { } = } \end{array}$ normalize ( x2 ) # Normalize before activation   
11 x1 = nn . gelu ( x1 ) # Apply activation   
12 x2 = nn . gelu ( x2 ) # Apply activation   
13 $\mathrm { ~ \bf ~ x ~ } = \mathrm { ~ \bf ~ x ~ } 1 * \mathrm { ~ \bf ~ x ~ } 2$ # Hadamard product   
14 x = max_pool (x , window_shape $=$ (4 , 4) , strides $=$ (4 , 4) , padding $= "$ SAME ")   
15 # Second block   
16 $\begin{array} { r l } { \mathbf { x } 1 } & { { } = } \end{array}$ nn . Conv (64 , kernel_size $=$ (4 , 4) , strides $=$ (1 , 1) , paddin $. g = "$ SAME ",   
17 kernel_init $= \mathbf { n n }$ . initializers . xavier_normal () ) $\mathtt { ( x }$ )   
18 x2 = nn . Conv (64 , kernel_size $=$ (4 , 4) , strides $=$ (1 , 1) , paddin $\pmb { \mathrm { g } } = "$ SAME ",   
19 kernel_init $= \mathbf { n n }$ . initializers . xavier_normal () ) ( x )   
20 $\begin{array} { r l } { \mathbf { x } 1 } & { { } = } \end{array}$ normalize ( x1 ) # Normalize before activation   
21 $\begin{array} { r l } { \mathbf { x } 2 } & { { } = } \end{array}$ normalize ( x2 ) # Normalize before activation   
22 x1 = nn . gelu ( x1 ) # Apply activation   
23 x2 = nn . gelu ( x2 ) # Apply activation   
24 x = x1 \* x2 # Hadamard product   
25 x = max_pool (x , window_shape $=$ (2 , 2) , strides $=$ (2 , 2) , padding =" SAME ")   
26 # Third block   
27 x1 = nn . Conv (64 , kernel_si $\mathtt { z e } = ( 3 , \ 3 )$ , strides $=$ (1 , 1) , padding $= "$ SAME ",   
28 kernel_init $= \mathbf { n n }$ . initializers . xavier_normal () ) $\mathtt { ( x }$ )   
29 x2 = nn . Conv (64 , kernel_size $=$ (3 , 3) , strides $=$ (1 , 1) , paddin $\pmb { \mathrm { g } } = \mathbb { 1 }$ SAME ",   
30 kernel_init $= \mathbf { n n }$ . initializers . xavier_normal () ) ( x )   
31 $\begin{array} { r l } { \mathbf { x } 1 } & { { } = } \end{array}$ normalize ( x1 ) # Normalize before activation   
32 $\begin{array} { r l } { \mathbf { x } 2 } & { { } = } \end{array}$ normalize ( x2 ) # Normalize before activation   
33 $\begin{array} { r l r } { \mathbf { x } 1 } & { { } = } & { \mathbf { n } \mathbf { n } \cdot \mathbf { g e l u } \left( \mathbf { x } 1 \right) } \end{array}$ # Apply activation   
34 $\mathbf { x } 2 \ \mathbf { \theta } = \ \mathbf { \eta } _ { \mathrm { n } \mathrm { n } } \mathbf { \cdot g e l u } \left( \mathbf { x } 2 \right)$ # Apply activation   
35 $\mathrm { ~ \bf ~ x ~ } = \mathrm { ~ \bf ~ x ~ } 1 * \mathrm { ~ \bf ~ x ~ } 2$ # Hadamard product   
36 $\begin{array} { r l } { \mathbf { x } } & { { } = } \end{array}$ max_pool (x , window_shape $=$ (3 , 3) , strides $=$ (1 , 1) , padding $= "$ SAME ")   
37 # Flatten for MLP layer   
38 $\mathrm { ~ \bf ~ x ~ } = \mathrm { ~ \bf ~ x ~ }$ . reshape (( x . shape [0] , -1) )   
39 $\begin{array} { r l } { \mathbf { x } } & { { } = } \end{array}$ nn . Dense (512 , kernel_init $= \mathbf { n n }$ . initializers . he_normal () ) ( x )   
40 $\begin{array} { r l } { \mathbf { x } } & { { } = } \end{array}$ normalize ( x )   
41 $\begin{array} { r l } { \mathbf { x } } & { { } = } \end{array}$ nn . gelu ( x )   
42 $\begin{array} { r l } { \mathbf { x } } & { { } = } \end{array}$ nn . Dense ( self . action_dim , name $= "$ action_dense ") ( x ) # Final Q- Value
