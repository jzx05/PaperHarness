# 3 Methodology

## Figure caption (what the figure must convey)

Figure 3: Our proposed method, Causal-aware In-Context Learning (CCL), utilizes causally related demonstration sets to enhance performance on out-of-distribution (OOD) datasets. (Phase 1) First, we optimize a novel VAE-based causal representation learning method to capture the causal representations of a given in-distribution dataset. After optimization, we store the causal representations, $c$ , produced by the optimized model for the in-distribution dataset. (Phase 2) Second, CCL captures the causal representation, $c ^ { * }$ , of the target query and selects the appropriate demonstration sets by comparing $c$ and $c ^ { * }$ .

## Method section

# 3 Methodology

# 3.1 Generative model and inference model

In CCL, we consider several key variables: the task variable $t$ represents the specific task being performed. The latent causal variable $c$ represents the fundamental context of the query. It is generated from the task variable $t$ and serves as a causal factor for both the input query $x$ and the (ground truth) answer $y$ . Additionally, we introduce the latent source variable $s$ , which influences components of $x$ that are unrelated to the task, such as the structure of the text. The environmental variable $e$ acts as an observable proxy for the latent source variable $s$ . It represents contextual attributes of the data, such as the dataset’s origin or the language used.

Note that both latent variables, $c$ and $s$ , generate $x$ , where $c$ represents task-specific information, and $s$ represents domain-specific information. That is, we assume that the domain shift in the observed data is induced by changes in $s$ , while $c$ remains invariant, as shown in Figure 2.

Figure 3: Our proposed method, Causal-aware In-Context Learning (CCL), utilizes causally related demonstration sets to enhance performance on out-of-distribution (OOD) datasets. (Phase 1) First, we optimize a novel VAE-based causal representation learning method to capture the causal representations of a given in-distribution dataset. After optimization, we store the causal representations, $c$ , produced by the optimized model for the in-distribution dataset. (Phase 2) Second, CCL captures the causal representation, $c ^ { * }$ , of the target query and selects the appropriate demonstration sets by comparing $c$ and $c ^ { * }$ .

We aim to model the joint distribution of observed variables $\{ x , y , t , e \}$ along with latent variables $\{ c , s \}$ . We assume the generative model

$$
\begin{array} { r } { p _ { \theta } ( x , y , t , e , c , s ) = p _ { \theta } ( x , t , e , c , s ) p _ { \theta } ( y \mid c ) , } \end{array}
$$

where $p _ { \theta } ( y \mid c )$ is an invariant causal mechanism. We let $\theta$ denote all parameters of the generative model. We denote the unknown true source-domain distribution as $p _ { \theta ^ { \ast } } ( x , y , t , e )$ , and we approximate it with $p _ { \theta } ( x , y , t , e )$ .

Figure 3 illustrates the overall workflow of CCL in two phases. In Phase 1, we learn causal representations from an in-distribution (ID) dataset using our VAE-based model: the inference networks $\phi _ { s }$ and $\phi _ { c }$ infer the latent variables $s$ (environment-related) and $c$ (task-related), respectively, while the decoders $\theta _ { \hat { e } } , \theta _ { \hat { x } } , \theta _ { \hat { y } }$ reconstruct the observed variables. This process yields the causal embeddings $c$ for the ID data. In Phase 2, given a target query $( x ^ { * } , t ^ { * } )$ , we apply $\phi _ { c }$ to obtain its causal embedding $c ^ { * }$ . Comparing $c ^ { * }$ with the stored causal embeddings $c$ , CCL then selects the most relevant demonstration examples, those with similar causal factors, to construct the prompt context. This causal representation approach ensures that our examples align with the true causal structure of the query, thereby improving model performance even under distribution shifts.

Figure 2: Graphical model of CCL. The generative model shows that $t$ influences the latent causal variable $c$ , which in turn directly affects both $x$ and $y$ .

# 3.2 Learning causal representations via variational inference

Since direct maximization of $\log p _ { \theta } ( x , y , t , e )$ is often intractable due to the latent variables, we employ variational inference. We introduce a tractable inference model $q _ { \phi } ( c , s \mid x , y , t , e )$ , where $\phi$ are the variational parameters. The standard Evidence Lower BOund (ELBO) on $\log p _ { \theta } ( x , y , t , e )$ is:

$$
\begin{array} { l } { \log p _ { \theta } ( x , y , t , e ) = \log \displaystyle \int p _ { \theta } ( x , y , t , e , c , s ) d c d s = \log \mathbb { E } _ { q _ { \phi } ( c , s \mid x , y , t , e ) } \Big [ \frac { p _ { \theta } ( x , y , t , e , c , s ) } { q _ { \phi } ( c , s \mid x , y , t , e ) } \Big ] } \\ { \geq \mathbb { E } _ { q _ { \phi } ( c , s \mid x , y , t , e ) } \Big [ \log \frac { p _ { \theta } ( x , y , t , e , c , s ) } { q _ { \phi } ( c , s \mid x , y , t , e ) } \Big ] : = L _ { \mathrm { E L B O } } } \end{array}
$$

Maximizing this ELBO with respect to both $\theta$ and $\phi$ yields a tight approximation when $q _ { \phi } ( c , s \ |$ $x , y , t , e ) \approx p _ { \theta } ( c , s \mid x , y , t , e )$ .

Since $\theta ^ { * }$ is unknown, we instead optimize the ELBO using the observed data distribution in the source domain, $p _ { D } ( x , y , t , e )$ :

$$
\operatorname* { m a x } _ { \theta , \phi } \mathbb { E } _ { ( x , y , t , e ) \sim p _ { D } ( x , y , t , e ) } \left[ L _ { \mathrm { E L B O } } \right]
$$

# 3.2.1 Reformulating variational inference for unobserved $y$

At test time, $y$ is always unobserved, as it is the target variable we aim to infer. While one common approach, such as in CEVAE [33], is to introduce an auxiliary model to explicitly predict $y$ , we instead modify the objective function to enable variational inference without conditioning on $y$ . Specifically, we factorize the inference model:

$$
q _ { \phi } ( c , s , y \mid x , t , e ) = q _ { \phi } ( c , s \mid x , t , e ) p _ { \theta } ( y \mid c ) ,
$$

which reflects the conditional independence $y \perp ( x , t , e , s ) \mid c .$ . This design is key, as it directly injects the generative model’s causal assumption $( c \to y )$ ) into the inference process. It serves to constrain the inference model $q _ { \phi }$ to find a $c$ that is consistent with $p _ { \theta } ( y \mid c )$ , the actual causal mechanism from the generator. This formulation allows us to marginalize out $y$ . By applying this factorization and Bayes’ rule to the standard ELBO, we analytically marginalize out the unobserved $y$ , reformulating the objective to depend only on $q _ { \phi } ( c , s \mid x , t , e )$ (see Appendix A for the full derivation). We define $\Phi _ { y | x , t , e } = \bar { \mathbb { E } } _ { q _ { \phi } ( c , s | x , t , e ) } [ p _ { \theta } ( y | c ) ]$ as the implicit predictive distribution of $y$ . The final objective of CCL is given by:

$$
\begin{array} { r l } { \underset { \theta , \phi } { \operatorname* { m a x } } \mathbb { E } _ { p _ { D } ( x , y , t , e ) } [ L _ { \operatorname { E L B O } } ] = \mathbb { E } _ { p _ { D } ( x , y , t , e ) } \Big [ \log \Phi _ { y | x , t , e } } & { } \\ { + \frac { 1 } { \Phi _ { y | x , t , e } } \mathbb { E } _ { q _ { \phi } ( c , s | x , t , e ) } [ p _ { \theta } ( y | c ) \times \log \frac { p _ { \theta } ( x , t , e , c , s ) } { q _ { \phi } ( c , s | x , t , e ) } ] \Big ] . } \end{array}
$$

We construct the reconstruction model $p _ { \theta }$ following the generative structure outlined in Figure 2b. Implementing Equation 2 requires this model, which is composed of decoders (e.g., $p _ { \theta } ( x \mid c , s )$ , $p _ { \theta } ( y \mid c )$ , $p _ { \theta } ( \bar { e } \mid \bar { s } ) )$ that reconstruct the observed variables from the latent variables. This reconstruction process, particularly the $p _ { \theta } ( y \mid c )$ mechanism, ensures that the learned causal representation $c$ effectively captures task-relevant information.

# 3.3 Regularization and conditional prior

In practice, to prevent unintended dependencies between $c$ and $s$ during training, we further employ Maximum Mean Discrepancy (MMD) [34] loss as a regularization term [9]. Additionally, the task variable $t$ (the parent of $c$ ) is treated as an observed input, not a latent variable requiring posterior inference. Instead, following the iVAE [35] framework, we define a conditional prior $p _ { \theta } ( c \mid t )$ for the generative model based on this observed $t$ . Our variational inference formulation follows the approach proposed in [32].

# 3.4 Theoretical analysis

Prioritizing demonstrations that are causally similar to the query yields provably better in-context learning (ICL) than prioritizing demonstrations that are merely input similar. We show that input nearest selection can induce large label discrepancies even when inputs are arbitrarily close in Theorem 3.3. Accordingly, the parameter updated by ICL is closer to the true causal parameter $w ^ { * }$ , and the resulting prediction error is smaller, both with high probability, established by Theorem 3.4.

Our analysis begins by assuming the data-generating process is modeled using an SCM $\mathcal { M } : = ( S , P _ { \varepsilon } )$ and a collection $s$ of assignment equations as follows [10]:

$$
t : = \varepsilon _ { t } , \quad c : = f _ { c } ( t , \varepsilon _ { c } ) , \quad s : = \varepsilon _ { s } , \quad e : = f _ { e } ( s , \varepsilon _ { e } ) , \quad x : = f _ { x } ( c , s , \varepsilon _ { x } ) , \quad y : = f _ { y } ( c , \varepsilon _ { y } ) .
$$

Here, $\varepsilon _ { t } , \varepsilon _ { c } , \varepsilon _ { s } , \varepsilon _ { e } , \varepsilon _ { x } \in \mathbb { R } ^ { d }$ are random vectors with $d \geq 2$ and $\varepsilon _ { y } \in \mathbb { R }$ is a random variable. We assume $\boldsymbol { \varepsilon } = \{ \varepsilon _ { t } , \varepsilon _ { c } , \varepsilon _ { s } , \varepsilon _ { e } , \varepsilon _ { x } , \varepsilon _ { y } \}$ satisfies joint independence. The parents of $x$ are $c$ and $s$ , while $y$ has only $c$ as its parent. The causal graph is achieved by drawing edges from RHS variables of Equation (3) to LHS variables except the noise variables $\varepsilon$ .

We adopt a linear setting in line with [36], who demonstrate that attention-based updates in LLMs can be approximated by steps of gradient descent with a convex loss on a linear parameter $w$ with respect to $\omega ^ { \top } x$ . Although real-world LLMs are more complex, the linear approximation provides a clear analytical framework.

Assumption 3.1 (Linear-causal assumption). We formalize a simplified data-generating process via the following linear-causal assumption:

$$
x _ { i } : = { \mathcal { B } } _ { 1 } c _ { i } + { \mathcal { B } } _ { 2 } s _ { i } + \varepsilon _ { x , i } , y _ { i } : = ( w ^ { * } ) ^ { \top } c _ { i } + \varepsilon _ { y , i } .
$$

Each coordinate of $\varepsilon _ { x , i }$ is $\sigma _ { x } ^ { 2 }$ -sub-Gaussian, and $\varepsilon _ { y , i }$ is $\sigma _ { y } ^ { 2 }$ -sub-Gaussian. $\boldsymbol { B } _ { 1 }$ and $B _ { 2 }$ denote coefficient matrices to $c _ { i }$ and $s _ { i }$ . $x _ { i } , c _ { i }$ , and $s _ { i }$ are $d$ -dimensional vectors and $y _ { i }$ is a scalar.

A prerequisite for ICL is to construct a demonstration set $\mathcal { D } _ { S } = \{ ( x _ { i } , y _ { i } ) \} _ { i \in S }$ from the training dataset $\bar { \mathcal { D } } _ { T } = \{ ( x _ { i } , y _ { i } ) \} _ { i \in \mathcal { I } }$ , where $S \subset \mathcal { Z }$ is the selected index set. A common strategy, forming the set $\mathcal { D } _ { x }$ , selects pairs $( x _ { i } , y _ { i } )$ by assessing how similar $x _ { i }$ is to the input query $x ^ { * }$ , with the expectation that $y ^ { * }$ will be similar to $y _ { i }$ [15]. Our method leverages latent causal variables: we associate the query $x ^ { * }$ with a causal variable $c ^ { * }$ , and each training pair $( x _ { i } , y _ { i } )$ with its own causal variable $c _ { i }$ . We then select pairs whose $c _ { i }$ lie close to $c ^ { * }$ , forming a causally similar set $\mathcal { D } _ { c }$ . All our theorems are based on Assumption 3.1.

Definition 3.2 (Demonstration sets by strategy). Let $s i m ( \cdot , \cdot )$ be a similarity measure and $N$ the size of the demonstration set. We define:

$$
\mathcal { D } _ { c } = \operatorname * { a r g m a x } _ { S \subset \mathcal { X } , | S | = N } \sum _ { i \in S } s i m ( c _ { i } , c ^ { * } ) , \quad \mathcal { D } _ { x } = \operatorname * { a r g m a x } _ { S \subset \mathcal { X } , | S | = N } \sum _ { i \in S } s i m ( x _ { i } , x ^ { * } )
$$

Theorem 3.3 (Input proximity can lead to prediction discrepancy). Let $( x ^ { * } , y ^ { * } )$ and $( x , y )$ be two samples potentially generated by different latent pairs $( c ^ { * } , s ^ { * } )$ and $( c , s )$ . Under Assumption B.1, B.2 in Appendix $B$ , for every $\epsilon > 0$ , there exists a $\kappa > 0$ such that

$$
\begin{array} { r } { \| c ^ { * } - c \| > \frac { \kappa } { \| \mathcal { B } _ { 1 } \| _ { \mathrm { o p } } } \quad \Longrightarrow \quad \| y ^ { * } - y \| > \kappa \frac { \gamma } { \| \mathcal { B } _ { 1 } \| _ { \mathrm { o p } } } \quad w h e r e \| \cdot \| _ { \mathrm { o p } } i s t h e o p e r a t o r n o r m } \end{array}
$$

for some constant $\gamma _ { i }$ , if $\| x ^ { * } - x \| < \epsilon .$ . In other words, one can make $\lVert x ^ { * } - x \rVert$ arbitrarily small while allowing $\| y ^ { * } - y \|$ to remain arbitrarily large, due to the interplay between $( c ^ { * } , s ^ { * } )$ and $( c , s )$ .

Theorem 3.3 shows that even when the distance between $x ^ { * }$ and $x$ is made arbitrarily small, the distance between the corresponding $y ^ { * }$ and $y$ can still be significant, as there is no upper bound on this gap. Consequently, the predicted value based on $x ^ { * }$ may coincide with $y$ , causing a discrepancy with the true $y ^ { * }$ . Furthermore, a discrepancy between $c$ and $c ^ { * }$ leads to a worse convergence rate toward the true causal parameter $w ^ { * }$ .

Picking demonstrations from $\mathcal { D } _ { c }$ yields better in-context learning than picking from $\mathcal { D } _ { x }$ . First, the learned parameter ends up closer to the true causal parameter $w ^ { * }$ by a positive margin. Second, the test prediction error is smaller by a positive margin. The parameter update in ICL, under a transformer architecture, is approximated by gradient descent on the demonstration set, following the formulation in [36]. Let $w _ { c } ^ { ( { \cal M } ) }$ be the weight updated via $M$ steps of gradient descent using the empirical risk on $\mathcal { D } _ { c }$ , and let $w _ { x } ^ { ( M ) }$ be the corresponding weight updated from $\mathcal { D } _ { x }$ .

Theorem 3.4 (Performance of the $c$ -similarity). For sufficiently large $N , M$ , with probability at least $1 - \delta _ { \mathrm { t a i l } }$ , the following holds under Assumption C.1-C.6 in Appendix $C$ :

1. Parameter Proximity: The learned parameter $w _ { c } ^ { ( M ) }$ is strictly closer to $w ^ { * }$ than $w _ { x } ^ { ( M ) }$ by at least some margin $\alpha > 0$ . Specifically, $\| w _ { c } ^ { ( M ) } - w ^ { * } \| \leq \| w _ { x } ^ { ( M ) } - w ^ { * } \| - \alpha .$ .

2. Smaller Test Error: For the test query $( x ^ { * } , y ^ { * } )$ with $\boldsymbol { y } ^ { * } ~ = ~ ( \boldsymbol { w } ^ { * } ) ^ { \top } \boldsymbol { c } ^ { * } + \varepsilon _ { y } ^ { * } ,$ we have $\begin{array} { r } { \left| ( w _ { c } ^ { ( M ) } ) ^ { \top } x ^ { * } - y ^ { * } \right| \leq \left| ( w _ { x } ^ { ( M ) } ) ^ { \top } x ^ { * } - y ^ { * } \right| - \alpha ^ { \prime } , } \end{array}$ , for some $\alpha ^ { \prime } > 0$ .

Here, $\delta$ is an upper bound of $\| c _ { i } - c ^ { * } \|$ . Theorem 3.4 establishes that the $\mathcal { D } _ { c }$ demonstration set strictly improves the convergence of in-context learning toward the true causal parameter $w ^ { * }$ under conditions such as when $\| x ^ { * } \|$ and $\operatorname* { m a x } _ { i \in { \mathcal { D } } _ { x } } \| x _ { i } - x ^ { * } \|$ are small. It highlights the theoretical significance of focusing on the latent causal dimension rather than mere surface-level input similarity.

In essence, when $\mathcal { D } _ { c }$ is used for demonstrations, the underlying design matrix becomes better conditioned with respect to $c$ , mitigating the confounding effect of $s$ and leading to faster and more accurate adaptation. Consequently, Theorem 3.4 provides both a theoretical explanation and a practical guideline: prioritizing causally similar examples is key to robust ICL, ensuring the learned parameters remain closer to $w ^ { * }$ and ultimately yielding better prediction performance on new queries.
