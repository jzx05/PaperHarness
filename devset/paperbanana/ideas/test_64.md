# 3 Extractive Summarization via Conformal Importance

## Figure caption (what the figure must convey)

Figure 1: (a) Steps to compute the conformal score for a labeled datapoint. Ground-truth important sentences are coloured in green. $S _ { \beta = 1 }$ is the smallest value of $R ( c ; x )$ for any important sentence. (b) The conformal threshold $\hat { q }$ is computed as a quantile of the sorted conformal scores over the calibration set. (c) At inference, only sentences with importance score $R ( c ; x ) \ge \hat { q }$ are retained in the summary.

## Method section

# 3 Extractive Summarization via Conformal Importance

We take inspiration from conformal factuality to go beyond question-answering and provide statistical guarantees on extractive summarization. By calibrating a threshold on an importance score, we ensure that the final summary preserves the most salient information while maintaining a bounded risk of omitting critical content.

Formally, our goal is to produce a shorter version $y$ of the long-text $x$ which, with high probability, retains all important information. We take the long-text $x \in \mathcal { X }$ to consist of multiple sentences, $\boldsymbol { x } = \{ c _ { 1 } , \ldots , { \bar { c } } _ { p } \}$ , and let $y ^ { * } \subseteq x$ be the ground-truth set of important sentences from $x$ .2 We then filter out sentences from $x$ based on a calibrated threshold $\hat { q }$ leaving a subset $y \subseteq x$ which retains all important information with high probability,

$$
\mathbb { P } [ y ^ { \ast } \subseteq y ] \geq 1 - \alpha .
$$

We note a key difference between Eq. (3) and Eq. (4): conformal factuality aims for high precision that retained claims are factual, while conformal importance aims for high recall that important sentences are retained. As long as high recall is ensured, shorter summaries are preferable which allows us to measure the quality of $y$ as the proportion of sentences removed. In the remainder of this section we develop a more general framework for error control than used in conformal factuality, describe our method to extract summaries, and theoretically prove that it obeys a coverage guarantee.

Generalizing the Coverage Guarantee. One limitation of the conformal factuality framework is that Eq. (3) rigidly considers a response with any number of non-factual claims to be a failure case. A more general framework would allow the user to set their own tolerance on how many non-factual claims could appear in an acceptable response [4]. Hence, for conformal importance we relax the coverage guarantee Eq. (4) so that summaries are acceptable if they retain at least a fraction $\beta$ of the important sentences. Let

$$
B ( y ; y ^ { * } ) = { \frac { | y \cap y ^ { * } | } { | y ^ { * } | } }
$$

Figure 1: (a) Steps to compute the conformal score for a labeled datapoint. Ground-truth important sentences are coloured in green. $S _ { \beta = 1 }$ is the smallest value of $R ( c ; x )$ for any important sentence. (b) The conformal threshold $\hat { q }$ is computed as a quantile of the sorted conformal scores over the calibration set. (c) At inference, only sentences with importance score $R ( c ; x ) \ge \hat { q }$ are retained in the summary.

be the recall, i.e. the fraction of important sentences retained by $y$ . Then the relaxed coverage guarantee is

$$
\mathbb { P } [ B ( y ; y ^ { * } ) \ge \beta ] \ge 1 - \alpha .
$$

Of course, this recovers Eq. (4) when $\beta = 1$ .

Conformal Importance Summarization. Given the long-text $x$ we assign an importance score to each sentence $c$ as $R ( c ; x )$ such that $R ( c ; x ) \ge 0$ with larger scores indicating higher estimated importance. In practice, the design of the importance score is key to the performance of our method, and we discuss various options below. Similar to [45], we define a filtering function based on importance scores

$$
F _ { q } ( x ) = \{ c \in x \mid R ( c ; x ) \geq q \} .
$$

This function satisfies both $F _ { 0 } ( x ) = x$ and $F _ { \infty } ( x ) = \emptyset$ so that $F _ { q }$ filters out more sentences as $q$ increases, and satisfies a nesting property: $F _ { q } ( x ) \subseteq F _ { q ^ { \prime } } ( x )$ for $q \geq q ^ { \prime }$ [31].

To determine the appropriate threshold $\hat { q }$ we use CP calibration with conformal scores over a labeled calibration dataset. For each pair of long-text $x _ { i }$ and ground-truth summary $y _ { i } ^ { * }$ we compute

$$
S _ { \beta } ( x _ { i } , y _ { i } ^ { * } ) : = \operatorname* { m a x } \{ q \in \mathbb { R } ^ { + } \mid B ( F _ { q } ( x _ { i } ) ; y _ { i } ^ { * } ) \geq \beta \} .
$$

We note that the maximum always exists by the definition of $F _ { q } ( x )$ . This score computes the largest threshold $q$ such that at least a fraction $\beta$ of the important sentences are retained after filtration. A larger $q$ (and hence larger $S _ { \beta }$ ) is preferable as it will produce a more concise summary $y _ { i } = F _ { q } ( x _ { i } )$ .

Noting that $B ( F _ { q } ( x ) ; y ^ { * } )$ is a non-increasing function of $q$ , we have the following observation.

Lemma 1. For a fixed $\hat { q }$ , we have

$$
S _ { \beta } ( x , y ^ { * } ) \geq \hat { q } \Longleftrightarrow B ( F _ { \hat { q } } ( x ) ; y ^ { * } ) \geq \beta .
$$

Proof. First, assume that $S _ { \beta } ( x , y ^ { * } ) \ge \hat { q }$ . By the definition in Eq. (8), there exists $q ^ { \prime } \geq \hat { q }$ such that $B ( F _ { q ^ { \prime } } ( x ) ; y ^ { * } ) \ge \beta$ . Since $B ( F _ { q } ( x ) ; y ^ { * } )$ is non-increasing in $q$ , and $q ^ { \prime } \geq \hat { q }$ , it follows that $B ( F _ { \hat { q } } ( x ) ; y ^ { \ast } ) \ge \beta$ . On the other hand, now assume $B ( F _ { \hat { q } } ( x ) ; y ^ { \ast } ) \ge \beta$ . By the definition of maximum, we have $S _ { \beta } ( x , y ^ { * } ) \ge \hat { q }$ directly from Eq. (8). □

With all conformal scores $S _ { \beta } ( x _ { i } , y _ { i } ^ { * } )$ computed on the calibration set, we choose the overall conformal threshold qˆ as the ⌊α(n+1)⌋ quantile.3 Given a new long-text $x _ { \mathrm { t e s t } }$ we score each sentence’s importance as $R ( c ; x _ { \mathrm { t e s t } } )$ , and filter out any sentence with importance less than $\hat { q }$ , returning $y _ { \mathrm { t e s t } } = F _ { \hat { q } } ( { \bar { x } } _ { \mathrm { t e s t } } )$ , as shown in Figure 1. This procedure satisfies our generalized coverage guarantee in Eq. (6).

Theorem 1. of the scores $\{ x _ { i } , y _ { i } ^ { * } \} _ { i = 1 } ^ { n + 1 }$ be exchangeable and , which we assume to $0 < \beta \le 1$ . Let witho $\hat { q }$ be the t loss of $\textstyle { \frac { \lfloor \alpha ( n + 1 ) \rfloor } { n } }$ -t $^ { t h }$ quantile Then for $\{ S _ { \beta } ( x _ { i } , y _ { i } ^ { * } ) \} _ { i = 1 } ^ { n }$   
$\textstyle \alpha \in [ { \frac { 1 } { n + 1 } } , 1 ]$ , we have

$$
1 - \alpha \leq \mathbb { P } [ B ( F _ { \hat { q } } ( x _ { n + 1 } ) ; y _ { n + 1 } ^ { * } ) \geq \beta ] < 1 - \alpha + \frac { 1 } { n + 1 } .
$$

Proof. Let $s _ { i } = S _ { \beta } ( x _ { i } , y _ { i } ^ { * } )$ for $i = 1 , \ldots , n$ , and $s _ { \mathrm { t e s t } } = S _ { \beta } ( x _ { n + 1 } , y _ { n + 1 } ^ { * } )$ . Without loss of generality, we assume the scores are sorted $s _ { 1 } < s _ { 2 } \ldots < s _ { n }$ . By exchangeability of the $x _ { i }$ ’s, and for any $k = 1 , \dots , n$ , we have

$$
\mathbb { P } [ s _ { \mathrm { t e s t } } \geq s _ { k } ] = 1 - \frac { k } { n + 1 } .
$$

$\hat { q } = s _ { \lfloor \alpha ( n + 1 ) \rfloor }$ by definition of the quantile, and that $\textstyle \alpha \geq { \frac { 1 } { n + 1 } }$

$$
\mathbb { P } \big [ s _ { \mathrm { t e s t } } \geq \hat { q } \big ] = 1 - \frac { \lfloor \alpha ( n + 1 ) \rfloor } { n + 1 } \geq 1 - \alpha .
$$

By Lemma 1 we then have

$$
\mathbb { P } [ B ( F _ { \hat { q } } ( x _ { n + 1 } ) ; y _ { n + 1 } ^ { * } ) \ge \beta ] \ge 1 - \alpha .
$$

On the other hand, from Eq. (12) we see that

$$
\mathbb { P } [ s _ { \mathsf { t e s t } } \geq \hat { q } ] = 1 - \frac { \lfloor \alpha ( n + 1 ) \rfloor } { n + 1 } < 1 - \frac { \alpha ( n + 1 ) - 1 } { n + 1 } = 1 - \alpha + \frac { 1 } { n + 1 } ,
$$

which shows that

$$
1 - \alpha \leq \mathbb { P } [ B ( F _ { \hat { q } } ( x _ { n + 1 } ) ; y _ { n + 1 } ^ { * } ) \geq \beta ] < 1 - \alpha + \frac { 1 } { n + 1 } .
$$

Design Choices. Beyond the free parameters $\alpha$ and $\beta$ which can be set according to the user’s error tolerances, our method involves design choices around the ground-truth $y ^ { * }$ and the importance score function $R ( c ; x )$ . We defined important sentences as those sentences appearing in $y ^ { * }$ , but the source of ground truth remains flexible. On benchmark datasets for extractive summarization, $y ^ { * }$ may be provided at the sentence level as a subset of $x$ . For other datasets, a summary may be given, but not as verbatim sentences selected from $x$ , in which case we assume sentences in $y ^ { * }$ can be matched to a unique source from $x$ . When $y ^ { * }$ is unavailable, and cannot be collected from domain experts, automated generation techniques using prompted LLMs can select important sentences. However, we note the strong possibility of bias if the same LLM is used for $R ( c ; x )$ [49, 20]. We describe concrete methods for sentence matching and ground truth generation in Section 4.1.

Even for the same long-texts $x$ , different users may consider different parts important. For example, when summarizing clinical notes produced over the course of a patient’s hospital stay, a doctor and an administrator may have different views on which details are important. Conformal Importance Summarization can accommodate these different viewpoints; for the same data $x$ , each user can indicate their preferences $y ^ { * }$ on the calibration set, and receive a threshold $\hat { q }$ tailored to their needs. It may also be beneficial to guide the meaning of importance via $R ( c ; x )$ , for instance by describing within an LLM prompt the type of information which should be scored highly. Indeed, designing $R ( c ; x )$ is the most direct way to influence the ultimate performance of our method, so we offer and experimentally compare several possibilities that can be grouped into two classes.

LLM Scoring - An LLM is prompted to return a score between 0 and 1 of how important $c$ is, given $x$ as context. We test five different LLMs, GPT-4o mini [47], Gemini 2.0 Flash-Lite [6], Gemini 2.5 Flash [28], Llama3-8B [29], and Qwen3-8B [65], all with the same prompt given in Appendix B. The first three used public APIs, while the latter two were hosted locally on a 48 GB A6000 GPU.

Embedding Similarity Scoring - Sentence-level embeddings are commonly used in extractive summarization, and we demonstrate how they can be leveraged to give coverage guarantees. Using a sentence-level embedding model (e.g. SBERT [54]), distances between all embeddings are computed to form a graph. Then, one of four aggregation methods is used to produce importance scores: Cosine Similarity Centrality [53] builds a fully connected similarity graph and assigns importance as the weighted centrality of a node; Sentence Centrality [27] creates a directed graph where each sentence’s importance is computed based on similarity to later sentences only; GUSUM [26] creates an undirected graph where edges are cosine similarities, and the importance score is augmented with sentence-level features like position and length; LexRank [22] uses a similar undirected graph construction, but filters out weak connections, and then applies a PageRank-like algorithm [48] over node centrality to rank the importance of sentences.

Table 1: Dataset Details   
Abstractive Post-processing. Extractive summarization limits the possibility of hallucination, but may produce text which does not flow smoothly. On the other hand, using LLMs for direct abstractive summarization does not give precise control over coverage and recall. Abstractive summarization essentially contains two subtasks: identifying important information, and synthesizing it into a concise and grammatically correct summary [13, 24]. Direct prompting forces the LLM to perform both tasks at once. We argue that disentangling these subtasks can lead to better information retention, similar to how retrieval-augmented generation [38] splits question-answering into the two subtasks of information retrieval and answer generation.

We propose a hybrid extractive-abstractive pipeline which first identifies important information, then synthesizes it. First, Conformal Importance Summarization extracts important information from $x$ as $y = F _ { \hat { q } } ( x )$ with guarantees on coverage and recall. Then, extracted sentences $y$ are passed to an LLM which is prompted to preserve all information, and only improve conciseness and flow. While there is no guarantee the LLM will maintain coverage, below we test how successful it can be in practice, and compare it to pure abstractive summarization. The prompts used are given in Appendix B.
