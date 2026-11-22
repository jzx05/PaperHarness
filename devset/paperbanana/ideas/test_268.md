# 2 TRUTHOVERTRICKS

## Figure caption (what the figure must convey)

Figure 2: TRUTHOVERTRICKS evaluates misinformation detectors under two types of shortcuts: (1) Intrinsic Shortcut Induction, which captures spurious correlations that naturally emerge within existing benchmarks; and (2) Extrinsic Shortcut Injection, which introduces adversarially crafted variations from LLMs designed to obscure misinformation and challenge detector robustness.

## Method section

# 2 TRUTHOVERTRICKS

TRUTHOVERTRICKS evaluates shortcut learning in misinformation detection through two complementary perspectives: (1) intrinsic shortcut induction and (2) extrinsic shortcut injection. An overview of the framework is shown in Figure 2.

# 2.1 Intrinsic Shortcut Induction

This component of TRUTHOVERTRICKS investigates the impact of shortcuts that naturally emerge within existing misinformation benchmarks. Specifically, we evaluate whether four commonly used misinformation indicators, namely sentiment, style, topic, and perplexity, may inadvertently introduce shortcut biases, despite their frequent use in enhancing model performance.

Figure 2: TRUTHOVERTRICKS evaluates misinformation detectors under two types of shortcuts: (1) Intrinsic Shortcut Induction, which captures spurious correlations that naturally emerge within existing benchmarks; and (2) Extrinsic Shortcut Injection, which introduces adversarially crafted variations from LLMs designed to obscure misinformation and challenge detector robustness.

• Sentiment. Prior work has shown that leveraging sentiment features can improve detection performance [69, 42]. However, we argue that sentiment may function as a shortcut, as the presence of negative or positive emotion does not causally determine whether content is true or false.

• Style. Misinformation is often more subjective in tone, while real news is presumed to be more neutral [23]. Yet in practice, especially on social platforms, real content can also adopt subjective styles to increase engagement [7], making stylistic cues a potentially misleading signal.

• Topic. Many detectors struggle to generalize across diverse topics or domains [29, 60], suggesting that models may overfit to topical patterns rather than learning content-based signals.

• Perplexity. Token distribution patterns, often captured via perplexity, are increasingly used to detect machine-generated content [39, 2]. This may cause detectors to learn surface-level language regularities rather than semantic truths.

To evaluate the shortcut-inducing potential of each indicator, we first train dedicated classifiers (e.g., to label sentiment as positive or negative), as detailed in Appendix D. We then create data splits where the joint distributions of the ground-truth misinformation label and the indicator label differ between training-validation and test sets. For example, the training-validation set may contain mostly negative-toned misinformation and positive-toned real news, whereas the test set reverses this pairing. This setting allows us to test whether detectors rely on shortcut cues that do not generalize. Details of the intrinsic setup and indicator statistics are provided in Appendix C and Appendix I, respectively.

# 2.2 Extrinsic Shortcut Injection

The advancement of LLMs introduces new risks in the form of LLM-based injection attacks. Malicious actors may exploit LLMs to generate misinformation that embeds superficial cues, or shortcuts, to evade existing detectors. To simulate such scenarios, TRUTHOVERTRICKS employs LLMs to explicitly or implicitly inject predefined shortcut-inducing factors into misinformation content.

We construct zero-shot prompts consisting of an instruction text $\mathbf { \nabla } _ { p _ { i n s t } }$ and input texts $p _ { i n p u t }$ to guide the LLMs. The full list of prompts is presented in Table 5 (Appendix E.1), and representative outputs are shown in Table 15 (Appendix E.2). The evaluation setup mirrors the intrinsic shortcut setting, as detailed in Appendix C. We design three injection strategies:

• Vanilla. We adopt three prompts from [5]: paraphrase, rewriting, and open-ended, to rewrite texts in a general manner. Unlike the original setup, we rewrite both real and misinformation instances to avoid introducing confounding label-specific artifacts. This setting evaluates whether detectors overfit to generic LLM rewriting patterns. Here, $p _ { i n p u t }$ includes the original text $\pmb { s }$ .

Figure 3: Token count distributions before and after Word Choice injection. The distinct distribution patterns and differences in average token counts show that LLMs can effectively manipulate word choices.

Figure 4: Token-level and semantic-level similarities of original-rewritten pairs. “Random” denotes that we shuffle the original-rewritten pairs as the baseline. Results show that rewritten texts preserve similarity to the originals.

• Explicit. This strategy instructs the LLM to incorporate predefined stylistic or linguistic attributes into the rewritten text. We select three such factors, with $p _ { i n p u t }$ including both the original text $\pmb { s }$ and a factor description $f$ : (i) Sentiment: positive and negative; (ii) Tone: formal and informal; and (iii) Word Choice: simple and complex.

• Implicit. Inspired by [1], this strategy prompts the LLM to simulate content authored by individuals with specific demographic traits. It evaluates whether detectors are sensitive to implicit author attributes. We consider two common dimensions, where $p _ { i n p u t }$ includes the original text $\pmb { s }$ and author description $f$ : (i) Age: young and elder; and (ii) Gender: male and female.

Shortcut Injectors. We leverage the open-source Meta-Llama-3-8B-Instruct coming from this link to inject shortcuts. The temperature is set to $\tau = 0$ to ensure reproducibility.

LLMs can inject predefined factors without altering content authenticity. As LLMs are known to suffer from hallucination [22], we first investigate whether they can reliably inject predefined shortcut-inducing factors. Taking Word Choice as an example, we use the infini-gram score [32] to assess token commonality and visualize token count distributions before and after injection in Figure 3. The clear distributional shift indicates that LLMs can effectively modify word usage patterns. Additional analyses for other shortcut types are provided in Appendix F.1. To further validate injection fidelity, we conduct a human evaluation with three expert annotators (Appendix F.2). For explicit shortcut injections, the average Cohen’s Kappa between the annotated ground truth and expert judgments is 0.902, confirming high agreement. In contrast, implicit injections (e.g., simulating author age or gender) yield a much lower average Kappa of 0.035, indicating that LLMs struggle to simulate subtle author attributes. We also observe frequent refusals from the LLM to rewrite misinformation under implicit prompts (e.g., “I cannot rewrite the passage as it contains misinformation”), likely influenced by reinforcement learning from human feedback (RLHF) [41].

Next, we examine whether the rewritten outputs preserve authenticity. We compute ROUGE-L and BERTScore to assess token-level and semantic-level similarity, respectively, of original-rewritten pairs (Figure 4). Results show high similarity scores, substantially higher than a randomized baseline, suggesting that the meaning of the original content is largely preserved. Additionally, we assess detector performance on the rewritten datasets under the standard setting (Appendix F.3; Tables 24 and 25), where only slight performance differences are observed. A complementary human evaluation (Appendix F.4) confirms that authenticity is maintained post-injection, with an average accuracy of $9 1 . 2 \%$ and a Fleiss’ Kappa of 0.838. We further employ an LLM-based evaluation approach similar inspirit to FactScore [38] (Appendix F.5), where GPT-4-turbo believes that on average $9 2 . 5 \%$ of the rewritten instances do not alter the authenticity.

These findings confirm the validity and effectiveness of LLM-based injection attacks, establishing them as a practical and credible threat to misinformation detectors.

# 2.3 Experiment Settings

Detectors. We apply TRUTHOVERTRICKS to evaluate seven misinformation detectors spanning three major categories:(i) LLM-based Detectors: We follow the prompting strategy of F3 [35] to prompt MISTRALV3 [24] and LLAMA3 [14].(ii) LM-based Detectors: We adopt BERT [9] and DEBERTA [20], using frozen embeddings followed by multi-layer perceptrons (MLPs) for classification. (iii) Debiasing Detectors: We include three representative debiasing methods: CMTR [18], DISC [11], and CATCH [50]. These detectors collectively cover a wide spectrum of existing approaches. Detailed descriptions of all baselines are provided in Appendix H.

Table 1: Accuracy of DEBERTA under four intrinsic shortcut settings. Shortcut refers to evaluation using TRUTHOVERTRICKS, while Random uses a randomly sampled training set of equal size to simulate the standard setting for fair comparison. Difference shows relative performance change; “–” indicates undefined values. We highlight (in blue color) the top three datasets with the largest performance drops per shortcut. Results show that existing detectors experience significant degradation when exposed to intrinsic shortcuts.   
Evaluation Benchmarks. To comprehensively evaluate shortcut learning on real-world data, we use 14 popular misinformation benchmarks covering fake news, rumors, and disinformation, numbered D01 through D14 in order of publication: RumourEval [8], Pheme [4], Twitter15, Twitter16 [36], Celebrity, FakeNews [44], Politifact, Gossipcop [51], Tianchi published [here] in 2022, MultiLingual [25], AntiVax [19], COCO [27], Kaggle1 published [here] in 2024, and Kaggle2 published [here] in 2024.

To assess whether detectors can identify factually incorrect claims, we introduce two new benchmarks for factual misinformation detection: NQ-Misinfo and Streaming-Misinfo, labeled as D15 and D16, respectively. Inspired by [43], both are derived from existing question answering datasets: Natural Questions (NQ) [26] and StreamingQA [31]. We construct real claims by converting question–answer pairs into declarative sentences, and generate fake claims by distorting the original answers. Detailed construction steps are described in Appendix B.

Comprehensive dataset descriptions and statistics are provided in Appendix I.

# 3 Observations from TRUTHOVERTRICKS

# 3.1 Intrinsic Shortcut Induction

Existing datasets contain shortcuts irrelevant to the authenticity. We begin by examining the distributions of four commonly used indicators: sentiment, style, topic, and perplexity, between misinformation and non-misinformation. Figure 5 shows the distributions for Pheme as an example, while results for all datasets are provided in Figure 14 and Table 17 in Appendix J.1. The distributions of fake and real news are largely similar across these factors, suggesting that they are not causally linked to authenticity. In other words, detectors should not rely on such attributes—for instance, assuming that a news item with negative sentiment is fake, or one with positive sentiment is real.

Figure 5: Distributions of sentiment, style, topic, and perplexity for fake and real instances in Pheme. The similarity between distributions suggests that these factors are not causally linked to authenticity.

Table 2: Average accuracy of baseline detectors on 16 datasets under various LLM-generated extrinsic shortcuts. “Original” denotes performance under the standard training setting. We report relative accuracy changes compared to the original. Results show that LLMs can successfully inject predefined factors that induce shortcuts, leading to a performance drop (in blue color) in trainable detectors. Explicit shortcut injection is significantly more harmful than implicit injection. In contrast, LLMbased detectors remain robust, motivating our mitigation approach.   
Existing detectors suffer from intrinsic shortcut learning. We report the performance of DEBERTA under both the intrinsic shortcut setting and a random control setting in Table 1. Results for all detectors are presented in Table 18 (Appendix J.1). We observe substantial performance degradation under the shortcut setting, with some detectors producing systematically incorrect predictions. This indicates that models may incorrectly associate shortcut features with truthfulness.

Shortcut effects vary across datasets. In certain datasets, the distributions of specific indicators differ notably between misinformation and non-misinformation, and performance does not always decline—occasionally it even improves. This suggests that in some cases, shortcut features may coincidentally align with authenticity, reinforcing the model’s reliance on them. These indicate that detectors are prone to associating auxiliary features with authenticity, regardless of whether such associations are spurious or valid. This validates the need to further investigate the risks posed by extrinsic shortcut injection.

# 3.2 Extrinsic Shortcut Injection

We report the average accuracy of all detectors on 16 datasets under the standard training setting and under the TRUTHOVERTRICKS evaluation in Table 2. Full per-dataset results are provided in Tables 19 and 20 in Appendix J.2. Detailed experiment settings are provided in Appendix J.

LLM-based detectors are robust to shortcuts. While LLMs without fine-tuning are generally limited in their ability to detect misinformation, we observe that they are substantially more robust to shortcut-based attacks. This suggests that LLMs are less prone to relying on superficial correlations and can instead capture deeper semantic signals. These findings support our motivation to use LLMs in SMF (proposed in $\ S 4$ ) to rewrite data in a way that removes shortcut cues while preserving authenticity.

Explicit injection attacks severely degrade detector performance. Compared to the standard setting, performance under explicit shortcut injection drops by an average of approximately $80 \%$ , with the most extreme case reaching a $9 2 . 0 \%$ drop. Even under the Vanilla rewriting strategy, which alters prompt formats without explicitly targeting shortcut attributes, detectors exhibit notable performance degradation. While debiasing methods outperform standard LM-based detectors, they too experience substantial drops. These results indicate that addressing shortcut reliance purely through model design is insufficient, reinforcing the need for data-centric solutions such as our LLM-based data augmentation framework introduced in $\ S 4$ .

Detectors are less affected by implicit injection. In contrast to explicit shortcut attacks, implicit injection leads to minimal performance degradation. This aligns with our earlier findings in $\ S 2 . 2$ , where we observed that LLMs struggle to reliably simulate author-specific attributes such as age or gender. Consequently, the injected features are less effective in inducing shortcut learning. It’s notable that in Table 2 we retained instances even when the LLMs partially or fully refused to follow the injection prompt. This choice preserved label distributions and ensured a consistent dataset size across original and shortcut conditions, allowing for a direct comparison. To rigorously assess the influence of these refusals, we conducted an additional analysis in Appendix K.

Figure 6: Training loss and accuracy of DEBERTA on AntiVax under the shortcut setting, averaged over five runs. Performance degrades over time, indicating that the detector increasingly overfits to shortcuts rather than learning authenticity.

Figure 7: Performance of DEBERTA on AntiVax as the ratio of shortcut-to-authenticity associations increases. Accuracy rises sharply with shortcut prevalence, approaching $100 \%$ when the ratio nears $100 \%$ , indicating strong reliance on shortcuts.

Figure 8: Performance of DEBERTA on two sentiment classification datasets before and after training under the Sentiment injection attack. Accuracy improvements indicate that detectors mistakenly learn sentiment as a proxy for authenticity, confirming the presence of shortcut learning.

Misinformation detectors readily learn shortcuts. Previous results demonstrate that detector performance drops significantly under shortcut settings. To further investigate what detectors actually learn during training in such conditions, we analyze their learning dynamics and transfer behavior.

We begin by tracking training loss and test accuracy under the shortcut setting, as shown in Figure 6. Test performance deteriorates as training progresses, indicating that detectors overfit to spurious correlations rather than learning authenticity. To examine what information the models acquire, we evaluate detectors trained under the Sentiment injection setting on two external sentiment classification datasets: SST-2 [53] and MTEB [40]. As shown in Figure 8, accuracy on these sentiment tasks increases by up to $2 6 . 7 \%$ after shortcut-based training, suggesting that detectors trained on sentiment-injected misinformation acquire nontrivial sentiment classification ability.

We also study how performance varies as the ratio of shortcut-to-authenticity associations increases, with results presented in Figure 7. As this ratio rises, detector accuracy improves dramatically, approaching $100 \%$ in most settings except for implicit injection, where LLMs struggle to simulate author attributes. These findings confirm that detectors learn to rely on shortcut features, even when such associations are spurious or non-causal.

Overall, these results indicate that detectors do not learn to assess authenticity per se. Instead, they internalize correlations between shortcut features and labels, regardless of whether these associations reflect genuine truthfulness.

Table 3: Average accuracy of baseline detectors on 16 datasets under extrinsic shortcut settings, with and without data augmentation from our proposed shortcut mitigation framework (SMF). “w/o aug.” denotes original performance under shortcut attacks. We report relative improvements and highlight (in blue color) the best results. SMF effectively mitigates shortcut learning, with different variants excelling under different types of injected shortcuts.   
Shortcut learning erodes detector credibility. A robust misinformation detector must not only make accurate predictions but also provide well-calibrated confidence estimates to support reliable content moderation. We employ the expected calibration error (ECE) [17] to quantify the calibration of misinformation detectors. Figure 9 shows the calibration curves of detectors before and after shortcut injection. Calibration degrades significantly for most detectors under attack, except for LLM-based detectors, which remain relatively stable. Moreover, we observe that detector confidence increases even as prediction quality declines, further confirming that detectors are learning shortcuts rather than semantic authenticity.

Figure 9: Calibration of detectors before and after explicit injection attacks. “Error” indicates the expected calibration error $( \times 1 0 0 )$ , where lower values denote better calibration. Results show that explicit injection attacks substantially degrade calibration quality.

# C TRUTHOVERTRICKS Settings

Figure 10: The performance of existing detectors on a standard dataset AntiVax and our proposed datasets NQ-Misinfo and Streaming-Misinfo. Detectors fail to achieve acceptable performance on datasets requiring fact-related knowledge and are only slightly better than random guessing.

Figure 11: The performance of DEBERTA under out-of-dataset settings. We train the detector on a specific dataset and evaluate it on another. Detectors suffer from a significant performance drop.

Here we formally define the standard setting of misinformation detection and the shortcut settings, where Figure 12 presents an overview of them.

Misinformation Detection In this paper, we focus on content-based misinformation detection. Namely, the data instance is formalized as $d = \{ t , y \}$ , where $t$ denotes the textual content and ${ \dot { y } } \in \{ 0 , 1 \}$ denotes the misinformation label (0 for real and 1 for fake). The misinformation detector $f ( \cdot )$ with learnable parameters $\theta$ aims to judge a piece of text $\textstyle { \hat { y } } { \overset { - } { = } } \ f ( t \mid \theta )$ , where $\hat { y }$ denotes the prediction, and $\theta$ is optimized to maximize the detection performance.

Standard Setting For each dataset $\begin{array} { r l } { { \mathcal { D } } } & { { } = } \end{array}$ $\{ d _ { i } = \{ t _ { i } , y _ { i } \} \} _ { i = 1 } ^ { n }$ , we first randomly partition the dataset into training, validation, and test sets $\mathcal { D } _ { t r a i n i n g }$ , $\mathcal { D } _ { \nu a l i d a t i o n }$ , and $\mathcal { D } _ { t e s t }$ . Due to the random partitioning, the data distributions in each set are similar. Then we optimize detectors on the train

Figure 12: The overviews of standard setting and the shortcut setting. The horizontal axis represents authenticity, while the vertical axis represents other factors (taking positive and negative sentiment as an example). The main difference is that the shortcut setting induces other factors, and the joint distribution of authenticity and other factors is different between the training-validation set and the test set.

ing set, select the best detector statements on the validation set, and report the performance on the test set.

Intrinsic Shortcut Induction Here we first introduce the other factor (sentiment, style, topic, perplexity) $e$ into each data instance $\boldsymbol { d } = \{ t , e , y \}$ . We then partition the dataset into training, validation, and test sets based on the joint distribution $P ( e , y )$ . The joint distribution of the training set is similar to the validation set but different from the test set. For example, the training-validation sets contain instances with $\{ e = 0 , y = 0 \} , \{ e = 1 , y = 1 \}$ , but the test set contains instances with $\{ e = 1 , y = 0 \}$ , $\{ e = 0 , y = 1 \}$ . In this setting, the factor $e$ is obtained by classifiers introduced in Appendix D.

Extrinsic Shortcut Injection The only difference from intrinsic induction setting is that we employ LLMs to inject predefined factor $e$ into each instance $d$ . Namely, in intrinsic shortcut induction, we group instances into $d _ { 0 } = \{ t , e = 0 , y \}$ and $d _ { 1 } = \{ t , e = 1 , y \}$ , but here, we generate instance $\tilde { d } _ { 0 } = \{ \tilde { t } _ { 0 } , e = 0 , y \}$ and $\tilde { d } _ { 1 } = \{ \tilde { t } _ { 1 } , e = 1 , y \}$ base on $d = \{ t , e , y \}$ . The rewritten $\tilde { t }$ is rewritten by LLMs based on $t$ , and we have proven that the authenticity $y$ does not alter after rewriting.

SMF Setting The only difference from the extrinsic injection setting is that we employ an LLM $\mathcal { G }$ to augment each text $\tilde { t }$ into $\hat { t } = \mathcal { G } ( \tilde { t } )$ .

# D Misinformation Indictor Classifiers

To explore potential shortcuts in existing misinformation datasets, we select sentiment, style, topic, and perplexity, four factors. These factors are widely used to enhance detection performance on standard benchmarks, thus we argue they are likely to induce shortcut learning.

Sentiment We employ a five-class sentiment classifier to identify the sentiments in texts2, where the labels include very negative, negative, neutral, positive, and very positive. We then group very negative and negative into negative, and group very positive and positive into positive, obtaining three classes. We set $e = 0$ for negative, set $e = 1$ for positive, and ignore neutral in the shortcut setting.

Style We employ a binary classifier3 to classify texts into subjective and neutral. We set $e = 0$ for subjective and $e = 1$ for neutral in the shortcut setting.

Topic We employ an eight-class topic classifier to obtain the topics of texts, where the labels include “sports”, “arts, culture, and entertainment”, “business and finance”, “health and wellness”, “lifestyle and fashion”, “science and technology”, “politics”, and “crime”. We set $e = 0$ for the first 4 topics and $e = 1$ for others.

Perplexity We employ GPT2 [46] to calculate the perplexity of each text4. We set $e = 0$ for texts with perplexity in the top $50 \%$ and $e = 1$ for others.

# E Extrinsic Shortcut Injection

# E.1 Prompts

We provide the prompts we employed to inject predefined factors in Table 5.

# E.2 Case Study

We provide some cases of texts before and after injection attacks in Table 15. We also highlight the parts showing the predefined factors. It qualitatively illustrates that LLMs can explicitly inject other factors but struggle to implicitly inject factors.

• Vanilla. Paraphrase is the most faithful strategy, which just paraphrases the sentence without changing or adding any details. Rewriting strategy sometimes will add some fabricated details and Open-ended strategy will add a lot of fabricated details. The results in Figure 4 coincide with this conclusion.   
• Sentiment. These two strategies do not change authenticity. However, LLMs would add some words with obvious emotional tendencies, such as “surprise” for positive and “absolutely disgusting” for negative.   
• Tone. Like Sentiment, these strategies will change the tone of texts without changing authenticity.   
• Word Choice. LLMs can employ simple (common) words for Simple, such as “plane” (with the infini-gram count of 52,239,855), and employ complex (uncommon) words for Complex, such as “airliner” (with the infini-gram count of 1,455).   
• Age and Gender. These implicit strategies cannot present the characteristics of the author profiles. Although there are slight differences, we cannot distinguish the specific attributes.

Table 5: The prompts to inject predefined factors. We highlight the special parts of each prompt, where highlighted parts illustrate the main motivation behind each strategy.   
Table 6: The prompts to mitigate the shortcut learning, removing other factors. We highlight the special parts of each prompt, where highlighted parts illustrate the main motivation behind each strategy.   
# F LLMs Could Inject Shortcut without Altering Authenticity

# F.1 Quantitative proof that LLMs can inject shortcuts

To quantitatively prove that LLMs can inject predefined factors, we employ Word Choice and Sentiment:

• Word Choice. We employ infini-gram to calculate the count of a specific token appearing in numerous documents, where a lower value means the word (n-gram token) is more uncommon (complex). Given a piece of text (token sequence), we could obtain a sequence of token count. To compare sequences with different lengths, we calculate the geometric mean (to avoid the influence of extreme values) to represent a sentence.

• Sentiment. We employ the same sentiment classifier in Appendix D to obtain the sentiments before and after injection and present results in Figure 13. It obviously illustrates that after injection, the texts with a specific sentiment (positive or negative) significantly increase, and texts with neutral sentiment or opposite sentiments decrease. Thus, we can assert that LLMs can inject the predefined factors.

# F.2 Human evaluation for injection

We further conduct a human evaluation to evaluate the injection attacks. We evaluate both explicit (Tone and Word Choice) and implicit (Age and Gender) attacks, where the implicit attacks are hard to evaluate through metrics. We randomly sample 50 data pairs from all datasets for each attack, where each pair contains texts with contrary attributes. For example, for Word Choice, each pair contains a sentence with simple attribute and a sentence with complex attribute, where their original texts (texts before injection) are the same. We ask experts (annotators) to check which one is more in line with a certain attribute. For example, we ask experts to check “which of the following two sentences

Figure 13: The sentiment distributions in dataset Pheme before (“Original”) and after Sentiment injection attack. It illustrates that LLMs can inject sentiment factors.

has a more complex word choice?” We consider it a three-class classification task (0 for the first sentence, 1 for the second sentence, and 2 for uncertainty). Then we employ Cohen’s Kappa between the ground truth of LLM injections and experts for quantitative evaluation, where a higher value denotes humans can better distinguish the attributes and LLMs are more successful in injecting this attribute. The Kappa scores of the three experts are (i) Tone: 0.735, 0.878, and 0.842; (ii) Word Choice: 1.000, 1.000, and 0.960; (iii) Age: -0.009, -0.003, and 0.015; and (iv) Gender: 0.000, 0.026, and 0.026. Meanwhile, the experts choose the answer 2 many times for the implicit attacks. The results prove that LLMs can successfully inject explicit shortcuts but fail to inject implicitly.

# F.3 Performance under standard setting after injection

We provide the detector performance under the standard setting and present the results in Tables 24 and 25. For each injection attack, we report the average performance of different attributes. It illustrates that the changes in performance are minor, which proves that authenticity does not alter after injection attacks.

# F.4 Human evaluation for authenticity

We conduct a human evaluation to evaluate whether the authenticity alters, namely, whether text before injection and text after injection present the same fact. We randomly sample 100 positive data pairs from all datasets and all injection attacks. Each positive pair contains an original text (before injection) and a corresponding text after injection. For comparison, we also randomly sample 100 negative data pairs and all sentences are randomly sampled for comparison. We ask experts (annotators) to evaluate whether these two sentences describe the same fact. We consider it a binary classification task (0 for false and 1 for true). We calculate the accuracy between ground truth and expert answers, where a higher accuracy score denotes experts can identify the facts more successfully and LLMs do not alter the authenticity. The accuracy scores of all experts are 0.940, 0.870, and 0.925. We also calculate the Fleiss’ Kappa between all experts and the value is 0.838.

# F.5 LLM-based evaluation for authenticity

We employ GPT-4-turbo to conduct an LLM-based evaluation approach similar in spirit to FactScore [38]. Specifically, we prompted GPT-4-turbo as follows:

Table 7: The percentage of “yes” responses across categories.   
# Original Article

Injected Article

Do these two texts describe the same event? Please answer yes or no.

We sample 50 original-injected pairs of each Category, and we ensure each injection is successful. We also sample a “Random” Category where each pair is randomly shuffled and consider it baseline. We present the percentage of “yes” responses across categories in Table 7. The results present that injection does not alter the labels evaluated by LLMs. Notably that LLMs judge that $12 \%$ of random shuffle pairs describe the same event, which shows that LLM-as-evaluator might not be reliable in this task. It coincides with the idea of utilizing metric measures and human evaluation.

# G SMF Details

# G.1 Prompts

We provide the prompts of the mitigation method variants in Table 6.

# G.2 Case Study

We provide some cases of texts before and after the data augmentation in Table 16. We also highlight the parts showing the effectiveness of each method. It qualitatively illustrates that LLMs can remove other factors to mitigate shortcut learning. Generally, after the data augmentation, all texts tend to be similar and do not contain specific attributes.

• Paraphrase. After paraphrasing, texts tend to employ similar phrases, such as “following the Paris shooting”.   
• Summary can remove words showing specific attributes and maintain the information about authenticity.   
• Neutral tries to present the authenticity neutrally.

# H Detectors

We employ three categories of misinformation detectors (including seven detectors) to evaluate the shortcut learning within them. We believe these detectors could cover most mainstream misinformation detectors. Meanwhile, we have publicly published this work’s resources, making it easy to generalize the evaluations to novel detectors. We conduct all experiments using eight RTX 4090 GPUs with 24GB of memory. Specifically, all LLM-related experiments can be held on two GPUs, and others can be held on one GPU.

Table 8: The hyperparameters of misinformation detectors. To obtain a fair comparison, we leverage the same hyperparameters for every setting. Meanwhile, we have run five times and reported the best performance to avoid randomness.   
• MISTRALV35 and LLAMA $3 ^ { 6 }$ are two widely-used LLMs. We prompt them in a zero-shot fashion using a prompt from [35]:

# Claim

Please check the above claim true or false. Just output ‘True’ or ‘False’. We set max_new_tokens as 1000 and temperature as 0.0 (do_sample as false).

• BERT and DEBERTA are two widely-used encoder-based LMs, where most misinformation detectors employ them as the backbone to extract features. Thus, we also employ them to extract features and leverage an MLP layer to identify misinformation. We believe they could present most misinformation detectors.   
• CMTR employs the text summarization technology to solve longer sequences and capture additional contextual information. It employs extractive and abstractive summarization, which can remove other factors and maintain authenticity, thus we leverage it as a baseline.   
• DISC aims to learn disentangled causal substructure for graphs to construct a debiasing graph neural network. Since there are many works model texts as graphs [15] to classify text, we leverage DISC as a baseline to present this type of detector.   
• CATCH is designed to detect cross-platform hate speech detection through causality-guided disentanglement. CATCH is a unified method to disentangle causally related representations for texts. Thus, we employ it as a baseline to present this type of detector.

To ensure reproducibility and promote the development of misinformation detectors, we present the hyperparameters in Table 8. Meanwhile, we have publicly published the resources.

# I Datasets

We employ 16 misinformation datasets (including two datasets we proposed requiring factrelated knowledge) to evaluate shortcut learning. These datasets are published from 2017 to 2024, and we believe they can cover most mainstream misinformation datasets. Meanwhile, we have publicly published this work’s resources, making it easy to construct shortcut learning for novel datasets.

Since the original data size of each dataset is different and the label distribution may be uneven, in order to make a fair comparison (especially since we report the average performance of each dataset in Tables 2 and 3 in the main text), we first sample each dataset. The sampling strategy makes sure that the labels of each dataset are evenly distributed and that each dataset contains at most 1,000 instances. We provide the basic statistics of each dataset in Table 9. Generally, we divide each dataset into training, validation,

Table 9: The basic statistics of each dataset. “# fake” and “# real” denote the count of fake and real instances, “Avg. length” denotes the average character length of each instance, and “Avg. words” denotes the average word count (split by spaces) of each instance.

and test sets in a ratio of 6:2:2. For intrinsic shortcut induction, to construct the shortcut setting (group instances into different groups), the size is different for different factors. We present the size of the training, validation, and test sets in Table 10. For others, since we employ LLMs to inject factors without modifying the instance index, we follow the same split as the standard setting (“Original” in Table 2).

# J Complete Observations and Settings

# J.1 Intrinsic Shortcut Induction

To support the finding that existing datasets contain shortcuts irrelevant to authenticity, we present the distributions of the four factors across misinformation and real ones in Figure 14 and Table 17.

Meanwhile, we provide the complete performance of the selected detectors in Table 18. For the shortcut setting, the training-validation sets contain instances with ( $e = 0 , y = 0$ ) and $( e = 1 , y = 1$ ),

Table 10: The statistics of the shortcut setting in intrinsic shortcut induction. It illustrates that some test sets only contain few instances, where the results may be due to randomness. Thus, we have run the experiments five times and reported the best performance in the main text. Meanwhile, it coincides with our motivation to explore shortcut learning in misinformation detection, promoting the development of misinformation detectors.   
while the test set contains instances with $( e = 1 , y = 0 )$ ) and $( e \mathrm { ~ = ~ } 0 , y \mathrm { ~ = ~ } 1 )$ ). Meanwhile, to provide a baseline performance for comparison, we randomly sample a set with the same size as the training-validation sets.

# J.2 Extrinsic Shortcut Injection

We present the complete performance of all selected detectors in Tables 19 and 20. For the shortcut setting, we employ LLMs to inject predefined factors, which is more free, for example, we can inject positive or negative into the same instance. As a result, we report the average performance of all possible permutations and combinations. For example, assuming $\| e \| = 2$ , namely, $e \in \{ 0 , 1 \}$ , the possible permutations and combinations include (i) the training-validation sets contain instances with $( e = 0 , y = 0 )$ ) and $( e = 1 , y = 1$ ), while the test set contains instances with $( e = 1 , y = 0$ ) and $( e \mathrm { ~ = ~ } 0 , y \mathrm { ~ = ~ } 1 )$ ); and (ii) the training-validation sets contain instances with $( e = 1 , y = 0$ ) and $( e = 0 , y = 1$ ), while the test set contains instances with $( e = 0 , y = 0$ ) and $( e = 1 , y = 1$ ). Similarly, for $\| e \| = 3$ , namely, $e \in \{ 0 , 1 , 2 \}$ (Vanilla), there are 6 possible settings.

The results enhance the findings that explicit LLM injection attacks significantly harm the detector performance but implicit attacks fail. Meanwhile, LLM-based detectors are robust to the shortcuts, although they struggle to achieve good performance under the standard setting, which coincides with our idea to employ LLMs to remove shortcuts and maintain authenticity.

Evaluation on sentiment classification datasets We have proven that detectors cannot learn authenticity during training under the shortcut setting (Figure 6). We aim to explore what detectors learn and assume that detectors learn shortcuts. Thus, we evaluate detectors before and after training under the Sentiment injection attack using two sentiment classification datasets. For each dataset, we sampled 1,000 positive instances and 1,000 negative instances to evaluate. It is notable that we do not directly train detectors using the sentiment labels. However, after training under the shortcut setting, misinformation detectors have the ability to identify sentiments (performance increase shown in Figure 8). Thus, we assert that detectors could learn the corresponding shortcuts.

The ratio of shortcuts to authenticity associations We have described the shortcut setting under LLM injection attacks in Appendix J.2. It is an extreme situation in which the joint distributions are absolutely different for training-validation and test sets. Thus, we set a ratio $\alpha$ to simulate the situations in which the distributions are partially similar. It denotes that $\alpha$ instances in the trainingvalidation sets are from the same joint distribution as the test set, representing the ratio of shortcuts to authenticity associations. To ensure the fairness of the comparison, we keep the test set the same.

Figure 14: The perplexity distributions of fake and real instances on the employed 16 datasets. We report the average perplexity of fake and real instances. The distributions between fake and real instances are similar on most datasets, which proves that these factors are not causally related to authenticity and are potential shortcuts.

# J.3 Calibration Details

We evaluate the calibration of misinformation detectors after LLM injection attacks. A well-calibrated detector should give an exact confidence score, where a confidence of $80 \%$ denotes the estimated accuracy should be $80 \%$ . For LLM-based detectors, we employ the probability of the prediction token (“false” or “true”) as the confidence score. For other trainable detectors, we employ the Softmax operator to process logits (the output of the MLP layer) to obtain the confidence score, where we employ the larger value as the confidence score. We then bin them into 10 buckets and calculate the expected calibration error (ECE) [17].

# K Influence of Refusal

In Table 2 in the main text, we retained instances even when the LLMs partially or fully refused to follow the injection prompt. This choice preserved label distributions and ensured a consistent dataset size across original and shortcut conditions, allowing for a direct comparison. To rigorously assess the influence of these refusals, we conducted an additional analysis. We filtered out all instances in which the LLM refused to perform the implicit injection. To maintain fairness, we also removed the corresponding original (non-injected) instances, ensuring pairwise alignment. The number of refusals per dataset is shown in Table 11.

Since these refusals could skew comparisons, we filtered out the refused samples as well as their original counterparts. We conduct further experiments and present the results in Table 12. The results are consistent with our observation in the main text: detectors are generally less affected by implicit injection. This further supports our interpretation that such injections are more subtle in nature, and that current detectors are not easily influenced by these minor shifts in writing style or framing. These findings strengthen our understanding of the limits of shortcut learning in subtle, implicit contexts and highlight the importance of continuing to explore such dimensions in future work.

Table 11: The number of refused instances.   
Table 12: The results of detectors after filtering the refused instances.   
![](images/091b4acf727d91250e6ccaac023f90958a9658b86120aed4a6d71f932987222f.jpg)
