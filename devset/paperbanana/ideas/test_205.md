# 3 CalibRAG: RAG for Decision Calibration

## Figure caption (what the figure must convey)

Figure 2: Comparison between CalibRAG and other reranking methods during inference. In contrast to conventional methods that rely on relevance scores to rerank retrieved documents, CalibRAG leverages a confidence score derived from the user’s risk tolerance $t$ to guide the reranking process.

## Method section

# 3 CalibRAG: RAG for Decision Calibration

Overview. When LLMs support user decision-making using RAG, the ability to predict the reliability of those decisions in advance can significantly improve the safety and trustworthiness of the overall experience. Given a task $x$ on which a user must make a decision, we assume an associated open-ended query $q$ . The retriever then selects a relevant document $d$ from an external database. Conditioned on $q$ and $d$ , the LLM $\mathcal { M }$ produces a long-form guidance $z$ to support the decision. In addition to this guidance, we must also provide a confidence score $c$ . This score can be obtained in two ways: (i) by asking $\mathcal { M }$ to verbalize its own confidence, or (ii) by predicting it using a separately trained forecasting function $f$ . In our framework, because verbalized confidences from $\mathcal { M }$ are often poorly calibrated, we adopt the latter. The forecasting function outputs $c = f ( t , q , d )$ , a probability that the user’s decision will be correct, conditioned on a temperature parameter $t$ of the decision-making user, $q$ , and $d$ . While prior work defines $f ( x , z )$ over LLM outputs [6], our formulation $f ( t , q , d )$ predicts correctness before $z$ is generated. This enables reranking and simplifies supervision. The user ultimately consults $z$ and $c$ to make a decision, and our goal is to ensure that the predicted confidence $c$ is well aligned with the empirical accuracy of decision-making scenarios. Fig. 2 right illustrates the overall usage process of CalibRAG.

# 3.1 Problem setup

To train and evaluate the forecasting function $f$ , we introduce an LLM-based surrogate user model $U$ that can simulate human decision-making without requiring costly human annotations [6]. We construct prompts such that $U$ makes decisions by referencing both the guidance $z$ and the confidence score $c$ , deciding whether to accept the guidance based on the confidence (see Sec. G for prompt details). Since the output of the surrogate user model $U$ is long-form text rather than a class label, we utilize the $\mathsf { G P T } \mathsf { - } 4 \mathsf { O } \mathsf { - }$ mini model (denoted by $\mathcal { G }$ ) to automatically evaluate whether the user’s response matches the correct answer $y$ .

To construct supervision signals for $f$ , we sample responses from $U$ across various decoding temperatures $t \in \tau$ to simulate a range of user behaviors. This temperature reflects behavioral traits of the user $U$ , such as risk tolerance or decision urgency. For instance, if the user needs to make a decision quickly and prefers reliability, they can choose a lower $t$ . On the other hand, if the user has more time and is open to exploring diverse alternatives, they may opt for a higher $t$ . For each combination $( t , q , d )$ , we collect $R$ responses and use the proportion of correct ones as a soft label for training $f$ . As a result, the label is represented as a probability between [0, 1], used as a soft label for binary modeling or extended to a multi-class histogram to support finer-grained calibration.

Then, our final goal is to satisfy the following binary calibration condition:

$$
\operatorname* { P r } \left[ y = U ( x , z , f ( t , q , d ) ) \mid f ( t , q , d ) = \beta \right] = \beta , \quad \forall \beta \in [ 0 , 1 ] ,
$$

which means that the predicted confidence $\beta$ should match the actual accuracy of user decisions.

As discussed in Sec. 1 and illustrated in Fig. 1c, asking the RAG model to provide its own confidence often leads to excessively high confidence scores, which can cause users to overtrust inaccurate information. In this work, to overcome this limitation, we train a forecasting function $f ( t , q , d )$ instead to satisfy the calibration condition in Eq. 1, using supervision signals derived from selfconsistency sampling guided by $U$ . This approach enables better modeling of real user behavior and allows for more effective confidence calibration, ultimately resulting in a safer and more trustworthy decision-making system.

# 3.2 Modeling and Training

To model the forecasting function $f$ , it is essential to have the capacity to sufficiently analyze the impact of the generated guidance $z$ on the actual decision. For this reason, we use a pre-trained LLM $\mathcal { M }$ , responsible for generating $z$ , as the base feature extractor model $f _ { \mathrm { f e a t } }$ . For details of the feature-extraction process, please refer to Sec. B.4. To incorporate the temperature parameter $t$ , we apply a Fourier positional encoding [33] that maps the scalar $t \in \mathbb { R }$ to a $2 N$ -dimensional vector as follows:

$$
\operatorname { P E } ( t ) = \big [ \sin ( \omega _ { 1 } t ) , \cos ( \omega _ { 1 } t ) , \ldots , \sin ( \omega _ { N } t ) , \cos ( \omega _ { N } t ) \big ] , \quad \omega _ { n } = 2 ^ { n } \frac { 2 \pi } { t _ { \operatorname* { m a x } } - t _ { \operatorname* { m i n } } } .
$$

where $N$ is the number of frequencies in the encoding. The resulting $ { \mathrm { P E } } ( t ) \in \mathbb { R } ^ { 2 N }$ is projected with a learnable matrix $W _ { p } \in \mathbb { R } ^ { h \times 2 N }$ and then added element-wise to the base feature $f _ { \mathrm { f e a t } } ( \boldsymbol { q } , \boldsymbol { d } )$ . Additionally, to model the probability that $U ( x , z , f ( t , q , d ) )$ leads to a correct decision, we place a linear classification head on top of the extractor $f _ { \mathrm { f e a t } }$ derived from the frozen LLM $\mathcal { M }$ . For parameter-efficient fine-tuning and to avoid abrupt representation shifts, we keep $\mathcal { M }$ frozen and train only the LoRA adapters [LoRA; 34] and the lightweight head.

The resulting forecasting function is defined as:

$$
\begin{array} { r } { f ( t , q , d ) : = \sigma \left( W _ { \mathrm { h e a d } } ^ { \top } \left( f _ { \mathrm { f e a t } } ( \mathrm { c o n c a t } [ q , d ] ; W _ { \mathrm { L o R A } } ) + W _ { p } \mathrm { P E } ( t ) \right) + b _ { \mathrm { h e a d } } \right) , } \end{array}
$$

where $\sigma ( x ) = 1 / ( 1 + \exp ( - x ) )$ is the sigmoid function. Here, $W _ { \mathrm { h e a d } } , \ : b _ { \mathrm { h e a d } } , \ : W$ $W _ { p }$ , and the LoRA parameters $W _ { \mathrm { L o R A } }$ are all learnable. This formulation allows $f$ to condition its prediction on both the semantic compatibility of the $\scriptstyle q - d$ pair and the user-specific behavior encoded by $t$ , providing an uncertainty-aware estimate of decision correctness. Then we train $f$ by minimizing the following log-likelihood loss:

$$
\mathcal { L } = - \frac { 1 } { | S | } \sum _ { ( t , q , d , b ) \in S } [ b \log f ( t , q , d ) + ( 1 - b ) \log ( 1 - f ( t , q , d ) ) ]
$$

where $s$ is the training dataset and $b \in [ 0 , 1 ]$ is the soft label derived from self-consistency sampling. This objective encourages the predicted confidence $f ( t , q , d )$ to match the empirical correctness probability, enabling the model to generalize across varying decision behaviors encoded by $t$ , while leveraging the LLM’s latent representations for calibrated prediction. Although the primary formulation uses soft binary labels, we also investigate a multi-class variant where the correctness distribution is discretized into histogram bins and train $f$ using a categorical objective. Full experimental results and comparisons are provided in Sec. 4.

Remark. Among various scoring rules [35, 36, 6] used to measure the forecast quality of functions predicting the true probability $p$ , the strictly proper scoring rule has the advantage that its unique maximizer is the true probability $p$ . Consequently, training a forecast function using a strictly proper scoring rule as the training objective ensures that the forecasts are learned to be as close as possible to the true probability $p$ as the number of training examples increases. Note that the loss in Equation 4 to train our forecast function $f$ is an example of a strictly proper scoring rule, the logarithmic score. This makes our loss function crucial for training $f$ to produce well-calibrated predictions.

# 3.3 Synthetic Supervision Data Generation

To conduct the supervised learning discussed in Sec. 3.2, it is essential to construct an appropriate synthetic training dataset $s$ consisting of the triples $( t , q , d , b )$ . We first extract the $( x , y )$ decisionmaking task pairs from the following three Question Answering datasets: 1) TriviaQA [37], 2) SQuAD2.0 [38], and 3) WikiQA [39] datasets. Then, for every $x$ in the training dataset, we generate an open-ended query $q$ based on each $x$ , using the GPT-4o-mini model. At this point, it is important to note that instead of retrieving only the single top document $d$ with the highest similarity score from the retriever model for each query $q$ , we retrieve the top 20 documents. There are two reasons for this. First, as illustrated in Fig. 1a, a large number of low-ranked documents actually help the surrogate user make a correct decision. If we only include the top-1 documents, many of which would be labeled as incorrect, the synthetic dataset would be highly biased to negative samples. Second, using only one $d$ per $( x , y )$ pair for labeling and training could result in the model overfitting to the label without learning the relationship between $q$ and $d$ adequately. By pairing the same $q$ with various $d ^ { \prime }$ ’s, the model can learn from positive and negative samples, improving its ability to generalize. After retrieving multiple documents, we provide each $( q , d )$ pair to the RAG model $\mathcal { M }$ , which generates the guidance $z$ based on $d$ .

Then, the user model $U$ receives the task $x$ and guidance $z$ , and samples responses with the decoding temperature $t$ , which reflects behavioral variation during sampling. To estimate the reliability of the generated decision, we sample $R = 1 0$ from $U$ at the same temperature and evaluate each using the correctness function $\mathcal { G }$ , which compares the decision with the ground truth answer $y$ . The soft label $b \in [ 0 , 1 ]$ is then computed as the proportion of correct responses among the $R$ samples. Thus, for each $( x , y )$ pair, we generate multiple training quadruples $( t , q , d , b )$ , each corresponding to a different $t$ setting and document retrieved. Refer to Sec. E for examples of our synthetic data.

# 3.4 Inference

After finishing the training of the forecasting function $f$ , we perform inference for a new decision task $x ^ { * }$ through the following four stage process:

Stage 1: Initial retrieval of documents. Given an open-ended query $q ^ { * }$ , derived from the original question $x ^ { * }$ , we begin the document retrieval process using the retrieval model. Similarly to the training data generation process, we retrieve the top $K$ relevant documents from the external database, denoted by ${ \mathcal { D } } ^ { * } : = \{ d _ { i } ^ { * } \} _ { i = 1 } ^ { K }$ . The goal of this stage is to construct a diverse set of candidate documents that may contain valuable information for producing the correct answer $y$ .

Stage 2: Scoring and selection of documents. Once the $K$ candidate documents are retrieved, we estimate the decision confidence of each document with our trained $t$ -conditioned forecasting function $f$ . At inference time, the user may choose $\$ 1$ to reflect their decision preference, with lower values for cautious, consistent decisions and higher values for exploratory reasoning. Regardless of the original retrieval similarity score, each document is then reranked by its predicted confidence. Concretely, we sort the documents in descending order of the probabilities $\{ f ( t , q ^ { * } , d _ { i } ^ { * } ) \} _ { i = 1 } ^ { K }$ , which represent the chance that the user will reach a correct decision if guidance $z$ is generated from each document. The top-ranked document is selected for the next stage. Here, if the predicted probability for the highest-ranked document $d ^ { * }$ falls below a predefined threshold $\epsilon$ (defaulted to 0.5, with further details provided in $\ S \ D . 1 \big |$ ), we consider the guidance $z$ insufficient for a reliable decision at temperature $t$ . In this case, we move on to Stage 3, where we retrieve a new set of $K$ candidate documents to search for documents that provide higher confidence. If this condition is not met, we move forward to Stage 4.

Stage 3: Reformulating the query (Optional). If the predicted probability for the highest-ranked document $d ^ { * }$ is lower than a pre-defined threshold $\epsilon$ in Stage 2, to retrieve a new set of $K$ candidate documents, we reformulate our open-ended query $q ^ { * }$ into $q ^ { * * }$ by emphasizing more important content from the question $x$ . This reformulation focuses on extracting key aspects of the original task, ensuring that the next retrieval attempt targets more relevant and helpful documents. After reformulating the query, we repeat Stage 1 and Stage 2 once again. Examples of query reformulation are shown in $\ S \subset$ .

Stage 4: Final decision. After retrieving the document $d ^ { * }$ , we generate the guidance $z ^ { * }$ using the RAG model $\mathcal { M }$ . Then, the user model $U$ makes a decision $\bar { U } ( x ^ { * } , z ^ { * } , f ( q ^ { * } , d ^ { * } , t ) )$ , with the decoding temperature $t$ selected in Stage 2. This decision is compared with the correct answer $y ^ { * }$ by $\mathcal { G }$ to determine its accuracy.

Figure 3: Evaluation results of the baselines and CalibRAG using two retriever models: BM25 and Contriever on NQ and WebQA. We report four metrics—1-AUROC, 1-ACC, ECE, and BS—where lower values indicate better performance.
