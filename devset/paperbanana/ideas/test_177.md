# 3 Omni Federated Clustering (OmniFC)

## Figure caption (what the figure must convey)

Figure 2: An overview of the proposed OmniFC. The architecture comprises three main steps: 1) Local Lagrange-Encoded Sharing. Each client $j$ $( j \in [ m ] )$ encodes its private data using Lagrange polynomial interpolation and distributes the encoded data to all peers, enabling each client to construct a global encoded dataset while preserving data privacy. 2) Global Distance Reconstruction. Each client $j$ computes pairwise distances within its global encoded dataset and transmits the results to the central server, which leverages them to reconstruct the global distance matrix. 3) Cluster Assignment. A centralized clustering method (e.g., $\mathbf { k }$ -means) is applied to the global distance matrix to produce the final clustering result $\pi ^ { * }$ .

## Method section

# 3 Omni Federated Clustering (OmniFC)

This section begins with an overview of the problem definition and the OmniFC framework, followed by a detailed description of OmniFC, and concludes with its privacy analysis and complexity analysis.

Figure 2: An overview of the proposed OmniFC. The architecture comprises three main steps: 1) Local Lagrange-Encoded Sharing. Each client $j$ $( j \in [ m ] )$ encodes its private data using Lagrange polynomial interpolation and distributes the encoded data to all peers, enabling each client to construct a global encoded dataset while preserving data privacy. 2) Global Distance Reconstruction. Each client $j$ computes pairwise distances within its global encoded dataset and transmits the results to the central server, which leverages them to reconstruct the global distance matrix. 3) Cluster Assignment. A centralized clustering method (e.g., $\mathbf { k }$ -means) is applied to the global distance matrix to produce the final clustering result $\pi ^ { * }$ .

# 3.1 Overview

Problem Definition. Consider a real world dataset $\ b { X } \in \mathbb { R } ^ { n \times d }$ comprising $\textit { n d }$ -dimensional samples $\{ { \pmb x } _ { i } \} _ { i = 1 } ^ { n }$ , which are distributed among $m$ clients, i.e., $\textstyle X = \bigcup _ { j = 1 } ^ { m } X _ { j }$ . FC aims to partition $\boldsymbol { X }$ into $k$ clusters with high intra-cluster similarity and low inter-cluster similarity while retaining $X _ { j }$ $( j \in [ m ] = \{ 1 , 2 , \cdots , m \} )$ locally. A more detailed summary of notations is presented in Table 3 of the appendix.

Framework Overview. As shown in Fig. 2, OmniFC comprises three main steps: local Lagrangeencoded sharing, global distance reconstruction, and cluster assignment. Each client $j ~ ( j \in [ m ] )$ initially encrypts its local data using Lagrange coded computing (LCC) [12], shares the encoded data with peers for pairwise distance computation, and subsequently transmits the resulting distances to the central server for constructing the global distance matrix. Finally, the global distance matrix can serve as input to centralized clustering methods for performing cluster assignment.

# 3.2 OmniFC

Local Lagrange-encoded Sharing. First, each sample $\pmb { x } _ { i } \in \pmb { X } \ ( i \in [ n ] )$ —regardless of the client to which it is distributed to—is independently transformed from the real domain $\mathbb { R } ^ { d }$ to the finite field $\mathbb { F } _ { p } ^ { d }$ to ensure numerical stability in secure computation [12], with $p$ denoting a prime. The transformation is defined as:

$$
\tilde { \mathbf { x } } _ { i } = r o u n d ( 2 ^ { q } \cdot \mathbf { x } _ { i } ) + p \cdot \frac { | s i g n ( \mathbf { x } _ { i } ) | - s i g n ( \mathbf { x } _ { i } ) } { 2 } ,
$$

where $q \in \mathbb { Z }$ regulates the quantization loss. round $\left. { \cdot } \right.$ and $s i g n ( \cdot )$ represent element-wise rounding and sign functions, respectively. Rounding discretizes continuous values to ensure finite field compatibility, while the sign function facilitates correct mapping of negative values [28]. We denote the transformed form of $\ b { X } \in \mathbb { R } ^ { n \times d }$ as $\tilde { \boldsymbol { X } } \in \mathbb { F } _ { p } ^ { n \times d }$ .

Then, each sample $\tilde { \pmb { x } } _ { i } \in \tilde { \pmb { X } } ( i \in [ n ] )$ is independently encoded via Lagrange polynomial interpolation by the client (Fig. 3), enabling secret sharing among clients. Specifically, $\tilde { \pmb { x } } _ { i } \in \mathbb { F } _ { p } ^ { d }$ is partitioned into $l$ segments $\{ s _ { i , o } \} _ { o = 1 } ^ { l }$ , i.e., $\tilde { \pmb { x } } _ { i } = [ \pmb { s } _ { i , 1 } ^ { T } , \pmb { s } _ { i , 2 } ^ { T } , \cdot \cdot \cdot , \pmb { s } _ { i , l } ^ { T } ] ^ { T }$ , and combined with $t$ random noises to construct a polynomial that serves to encode $\tilde { \mathbf { x } } _ { i }$ . The noises are introduced to ensure privacy protection against potential client collusion [12]. Assuming that $d$ is divisible by $l$ , the client holds data segments $s _ { i , o } \in \mathbb { F } _ { p } ^ { \frac { d } { l } }$ $( o \in [ l ] )$ ), and samples $t$ additional noises $\mathbf { \Delta } ^ { s _ { i , l + o } }$ $( o \in [ t ] )$ uniformly from $\mathbb { F } _ { p } ^ { \frac { d } { l } }$ . Based on the segments $\{ s _ { i , o } \} _ { o = 1 } ^ { l + t }$ , the Lagrange interpolation polynomial $\pmb { f } _ { \tilde { \pmb { x } } _ { i } } : \mathbb { F } _ { p }  \mathbb { F } _ { p } ^ { \frac { d } { l } }$ of degree $l + t - 1$ can be constructed as follows:

Figure 3: An illustration of the Lagrange encoding. Each sample $\tilde { \mathbf { x } } _ { i }$ ( $i \in [ n ] ,$ ) is initially divided into $l$ segments $\{ s _ { i , o } \} _ { o = 1 } ^ { l }$ . Incorporating $t$ additional noises $\{ s _ { i , l + o } \} _ { o = 1 } ^ { t }$ , Lagrange interpolation is then conducted as per Equation (2) to yield ${ f } _ { \tilde { x } _ { i } } ( \alpha )$ . Subsequently, the encoded representations $\{ z _ { i , j } \} _ { j = 1 } ^ { m }$ of $\tilde { \mathbf { x } } _ { i }$ are computed according to Equation (3).

$$
\pmb { f } _ { \pmb { \tilde { x } } _ { i } } ( \alpha ) = \sum _ { o = 1 } ^ { l + t } \pmb { s } _ { i , o } \cdot \prod _ { o ^ { \prime } \neq o } \frac { \alpha - \alpha _ { o ^ { \prime } } } { \alpha _ { o } - \alpha _ { o ^ { \prime } } } ,
$$

where $\{ \alpha _ { o } \} _ { o = 1 } ^ { l + t }$ denotes a set of $l + t$ distinct hyperparameters from $\mathbb { F } _ { p }$ , pre-specified through agreement among all clients and the central server. Particularly, each data segment $s _ { i , o }$ $( o \in [ l ] )$ can be recovered by setting $\alpha = \alpha _ { o }$ , i.e., $\pmb { f } _ { \tilde { \pmb { x } } _ { i } } ( \alpha _ { o } ) = s _ { i , o }$ . Beyond the $\{ \alpha _ { o } \} _ { o = 1 } ^ { l + t }$ employed in constructing the polynomial $\pmb { f } _ { \tilde { \pmb { x } } _ { i } }$ , all clients and the central server also pre-select $m$ distinct public hyperparameters $\{ \beta _ { j } \} _ { j = 1 } ^ { m }$ for encoding, where $\beta _ { j } \in \mathbb { F } _ { p }$ and $\{ \alpha _ { o } \} _ { o = 1 } ^ { l + t } \cap \{ \beta _ { j } \} _ { j = 1 } ^ { m } = \emptyset$ . Based on $\{ \beta _ { j } \} _ { j = 1 } ^ { m }$ , the client encodes its local data $\tilde { \mathbf { x } } _ { i }$ into $m$ distinct representations $\{ z _ { i , j } \} _ { j = 1 } ^ { m }$ for secret sharing, with each representation

$$
z _ { i , j } = f _ { \tilde { x } _ { i } } ( \beta _ { j } )
$$

delivered to the $j$ -th client.

As these operations are defined per sample, they are universally applicable to local data across all clients. Hence, each client j (j ∈ [m]) will possess a global encoded dataset Zj ∈ Fn× dlp c˜ n×d T orresponding to , where .

Global Distance Reconstruction. For each client $j$ $( j \in [ m ] )$ , pairwise distances between all encoded representations $z _ { i , j }$ and $z _ { i ^ { \prime } , j }$ in $Z _ { j }$ $( i , i ^ { \prime } \in [ n ] )$ are calculated and subsequently sent to the central server for constructing the global distance matrix. Specifically, the pairwise distance between $z _ { i , j }$ and $z _ { i ^ { \prime } , j }$ can be calculated as:

$$
\begin{array} { r } { d i s ( z _ { i , j } , z _ { i ^ { \prime } , j } ) = \| z _ { i , j } - z _ { i ^ { \prime } , j } \| _ { 2 } ^ { 2 } . } \end{array}
$$

Based on the $m$ distances $\{ d i s ( z _ { i , j } , z _ { i ^ { \prime } , j } ) \} _ { j = 1 } ^ { m }$ provided by the clients, the server can accurately recover the pairwise distance between the corresponding samples $\tilde { \mathbf { x } } _ { i }$ and $\tilde { \mathbfit { x } } _ { i ^ { \prime } }$ , as demonstrated in Theorem 1.

Theorem 1. Let ${ f _ { \tilde { x } _ { i } , \tilde { x } _ { i } } } , ( \beta ) : \mathbb { F } _ { p }  \mathbb { F } _ { p }$ denote the Lagrange interpolation polynomial interpolated from the set $\{ ( \beta _ { j } , d i s ( z _ { i , j } , z _ { i ^ { \prime } , j } ) \} _ { j = 1 } ^ { m }$ :

$$
{ \pmb f } _ { { \tilde { x } } _ { i } , { \tilde { x } } _ { i ^ { \prime } } } ( \beta ) = \sum _ { j = 1 } ^ { m } d i s ( z _ { i , j } , z _ { i ^ { \prime } , j } ) \cdot \prod _ { j ^ { \prime } \neq j } \frac { \beta - \beta _ { j ^ { \prime } } } { \beta _ { j } - \beta _ { j ^ { \prime } } } ,
$$

where $z _ { i , j }$ and $z _ { i ^ { \prime } , j }$ denote the encoded representations of arbitrary samples $\tilde { \mathbf { x } } _ { i }$ and $\tilde { \mathbf { x } } _ { i ^ { \prime } }$ distributed among clients. When $m \geq 2 l + 2 t - 1$ , the distance ${ l i s } ( \tilde { { \pmb x } } _ { i } , \tilde { { \pmb x } } _ { i ^ { \prime } } )$ can be precisely recovered:

$$
d i s ( \tilde { { \pmb x } } _ { i } , \tilde { { \pmb x } } _ { i ^ { \prime } } ) = \sum _ { o = 1 } ^ { l } { \pmb f } _ { \tilde { { \pmb x } } _ { i } , \tilde { { \pmb x } } _ { i ^ { \prime } } } ( { \pmb \alpha } _ { o } ) ,
$$

irrespective of how data is distributed among clients.

Remark 1. The condition $m \geq 2 l + 2 t - 1$ imposes minimal practical constraint, given that $m$ is predefined by the system while $l$ and $t$ are tunable hyperparameters. This flexibility allows the condition to be met easily, ensuring the theorem’s practical applicability and highlighting its relevance to real-world implementations.

Then, by converting $d i s ( \tilde { { \pmb x } } _ { i } , \tilde { { \pmb x } } _ { i ^ { \prime } } )$ from the finite field $\mathbb { F } _ { p }$ back to the real domain $\mathbb { R }$ , the server recovers:

$$
d i s ( { \pmb x } _ { i } , { \pmb x } _ { i ^ { \prime } } ) = \left\{ \begin{array} { l l } { \frac { 1 } { 2 ^ { q } } \cdot d i s ( \tilde { { \pmb x } } _ { i } , \tilde { { \pmb x } } _ { i ^ { \prime } } ) } & { \mathrm { i f } \quad 0 \leq d i s ( \tilde { { \pmb x } } _ { i } , \tilde { { \pmb x } } _ { i ^ { \prime } } ) < \frac { p - 1 } { 2 } } \\ { } & { } \\ { \frac { 1 } { 2 ^ { q } } \cdot ( d i s ( \tilde { { \pmb x } } _ { i } , \tilde { { \pmb x } } _ { i ^ { \prime } } ) - p ) } & { \mathrm { i f } \quad \frac { p - 1 } { 2 } \leq d i s ( \tilde { { \pmb x } } _ { i } , \tilde { { \pmb x } } _ { i ^ { \prime } } ) < p } \end{array} \right. .
$$

Based on the recovered distances, we denote the global distance matrix as $\ b { D } \in \mathbb { R } ^ { n \times n }$ , with each entry defined as $D _ { i i ^ { \prime } } = d i s ( { \pmb x } _ { i } , { \pmb x } _ { i ^ { \prime } } )$ for $i , i ^ { \prime } \in [ n ]$ .

Cluster Assignment. With the recovered global distance matrix $\ b { D } \in \mathbb { R } ^ { n \times n }$ , the server can directly perform clustering without requiring any modification to existing centralized clustering methods. This characteristic demonstrates the simplicity and flexibility of the proposed OmniFC framework.

Specifically, pairwise-distance-dependent centralized clustering methods—such as spectral clustering (SC) [10], DBSCAN [15], hierarchical clustering (HC) [17], and k-medoids (KMed) [29]—can seamlessly utilize $_ { D }$ for model training, owing to their intrinsic reliance on pairwise sample distances during the clustering process. For methods that do not explicitly depend on pairwise relationships—such as $\mathbf { k }$ -means (KM) [8], fuzzy c-means (FCM) [9], and nonnegative matrix factorization (NMF) [11]—the server employs $_ { D }$ as a proxy for the raw features $\ b { X } \in \mathbb { R } ^ { n \times d }$ to perform clustering, i.e., the distance values become the new features of the samples. This allows these algorithms to operate as if on centralized data, while implicitly leveraging the global structure encoded in $_ D$ . These federated extensions of centralized methods built upon OmniFC are denoted as OmniFC-SC, OmniFC-DBSCAN, OmniFC-HC, OmniFC-KMed, OmniFC-KM, OmniFC-FCM, and OmniFCNMF, respectively. Algorithm 1 in the appendix delineates the pseudocode of OmniFC.

# 3.3 Privacy Analysis

OmniFC adopts LCC encryption to enhance clustering performance while fortifying data privacy. Although LCC enables clients to obtain global awareness via inter-client sharing of Lagrange-encoded data, it also poses emerging privacy threats, as colluding clients may leverage the shared information to infer others’ private data [12]. Hence, evaluating OmniFC’s resistance to client collusion is essential for delineating its practical applicability. Theorem 2 provides a formal guarantee that each data point $\tilde { \mathbf { x } } _ { i }$ maintains information-theoretic security in the presence of up to $t$ colluding clients, thereby affirming the practical applicability of OmniFC.

Theorem 2. Given the number of noises $t$ , a t-private OmniFC is achievable if $m \geq 2 l + 2 t - 1$ , i.e.,

$$
I ( \tilde { \mathbf { x } } _ { i } ; \{ z _ { i , j } \} _ { j \in \mathcal { C } } ) = 0 ,
$$

where $I ( \cdot ; \cdot )$ denotes the mutual information function, $c \subset [ m ]$ and $| c | \leq t$ .

Remark 2. Mutual information essentially measures how much one piece of information reveals about another—when it equals zero, it means one reveals nothing about the other, thereby preserving privacy. Furthermore, mutual information is not an isolated privacy-preserving metric; it can be compared with other privacy measures (such as differential privacy) within a unified framework [30].

Remark 3. The condition for achieving $t { \cdot }$ -private security in Theorem 2 coincides with that for exact distance reconstruction in Theorem 1, i.e., $m \geq 2 l + 2 t - 1$ . Consequently, by adhering to this constraint, we can increase the number of noises $t$ to strengthen privacy protection without compromising the precision of distance reconstruction.

# 3.4 Complexity Analysis

Recall that reconstructing the global pairwise distance matrix involves two main stages: local encoding and distance computation on the client side, followed by server-side decoding to recover the global matrix. For each client $j$ , fast polynomial interpolation and evaluation [31] yield an encoding comple O( dnjm log xity of , leadi , while distanc complexity of e. ded data incurs a complexity ofis the number of samples held $\scriptstyle { \mathcal { O } } ( { \frac { d n ^ { 2 } } { l } } )$ $\begin{array} { r } { \mathcal { O } ( \frac { d ( n ^ { 2 } + n _ { j } m \log ^ { 2 } m ) } { l } ) } \end{array}$ $n _ { j }$ by client $j$ . For the server side, the decoding operation has a complexity of $\mathcal { O } ( n ^ { 2 } ( l + t ) \log ^ { 2 } ( l + t ) )$ .

The analysis indicates that, on the client side, increasing the number of data segments $l$ substantially reduces computational complexity, thereby facilitating the calculation of pairwise distances in a $\frac { d } { l }$ -dimensional space, where the feature count $\textstyle { \binom { d } { l } }$ involved in pairwise comparisons decreases as $l$ rises. On the server side, however, a larger $l$ results in greater computational complexity. As for the impact of $l$ on the overall complexity of the reconstruction process, a theoretical analysis is challenging due to the differing hyperparameters involved on both sides.

To handle this, we presented the runtime for reconstructing the global pairwise distance matrix across varying data scales on $1 0 \mathrm { x } \_ 7 3 \mathrm { k }$ . As shown in Table 4, one can observe that: Although the runtime exhibits a marked increase as $n$ grows, enhancing the number of data segments $l$ can considerably boost computational efficiency when $n$ is fixed. For instance, processing $7 0 \mathrm { k }$ samples takes 4352 seconds with $l = 8 .$ , demonstrating that our method remains computationally feasible on large-scale datasets. Importantly, as long as the constraints $m \geq 2 ( l + t - 1 ) + 1$ holds, increasing $l$ have no effect on the reconstruction effectiveness of the global pairwise distance matrix (Theorem 1 and Fig. 5).
