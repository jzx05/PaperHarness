# 3 Method

## Figure caption (what the figure must convey)

Figure 2: An overview framework of Caco data generation, including unifying Code CoT, scaling Code CoT with CodeGen, and instruction reversal and language CoT generation.

## Method section

# 3 Method

Overview. Figure 2 presents the overall framework of Caco. We begin by abstracting each problem’s solution into an executable code template. Based on this, we fine-tune a problem generation model (CodeGen) to learn diverse reasoning strategies by extending these templates. Sampling from the trained model yields a large number of new programs, each representing a unique solution pattern for a particular family of problems. Each code pattern is back-translated into concrete mathematical problems and corresponding step-by-step solutions. Only the instances where the natural language answer matches the code output are retained. Details regarding the prompt formulations, model specifications, and the criteria for filtering Code CoTs are provided in Appendix A.

# 3.1 Unifying Code CoT

To improve the quality, consistency, and verifiability of CoT reasoning for math problems, we explore a unified Code CoT representation. Motivated by prior findings that code data can enhance mathematical reasoning in language models [4, 46], we collect and standardize Code CoTs from both mathematical and algorithmic domains. Specially, we use a general LLM $G _ { p  c } : \mathcal { P }  \mathcal { C }$ to map each problem $p$ to code $c$ and an executor $F$ that returns the correct answer $a ^ { * }$ upon running $c$ . We retain only verified traces; namely, the seed set is $\mathcal { C } _ { \mathrm { s e e d } } = \{ G _ { p \to c } ( p ) \ | \ F ( c ) = \bar { a } ^ { * } \}$ . This unified representation not only improves interpretability and execution fidelity but also lays the groundwork for scalable data generation and model training.

Mathematical Problems. We collected a broad set of mathematical problems from multiple sources to ensure diversity, such as the MATH dataset [14] (7.5K), DeepScaleR [26] (40K), and BigMath [2] (251K). These problems vary in complexity and format; some are accompanied by natural language CoT explanations, while others are not. To unify their representation, we convert each solution into a structured Python program following a generic template (See Prompt 1). This template encodes problem inputs as dictionaries and defines problem-solving logic through explicit function calls. It supports a wide range of reasoning types—arithmetic, algebraic, geometric, probabilistic—while enabling direct execution for correctness verification.

For example, consider the problem:

George has an unfair six-sided die. The probability that it rolls a 6 is $\textstyle { \frac { 1 } { 2 } }$ , and the probability that it rolls any other number is this die is rolled? $\frac { 1 } { 1 0 }$ . What is the expected value of the number shown when

We transform its solution into the following code representation:

def expected_value ( probabilities , values ): return sum (p \* v for p , v in zip ( probabilities , values ))   
probabilities $=$ [1/10 , 1/10 , 1/10 , 1/10 , 1/10 , 1/2] # Probabilities for 1, 2, 3 , 4 , 5 , 6   
values $=$ [1 , 2, 3, 4 , 5, 6] # Values on the die   
input $=$ {" probabilities ": probabilities , " values ": values }   
output $=$ expected_value ( $^ { \ast \ast }$ input )   
print ( output )

This standardized representation ensures structural consistency across different problem types and facilitates easier interpretation by both models and humans.

Algorithmic Problems. In parallel, we incorporate algorithmic problems as an additional source of structured reasoning. We sample 40K problems from the Kodcode [43] dataset, covering key algorithmic domains such as sorting, searching, and dynamic programming. These problems typically come with code-level solutions and brief natural language comments, providing a native form of Code CoT. To ensure consistency across data sources, we normalize all algorithmic solutions into the same Python-based template used for mathematical problems. This standardization enables joint training and evaluation under a single format. The conversion prompts are described in Prompt 2.

Unified Seed Code CoTs. After Code CoT generation, we perform rigorous post-processing to ensure quality. Following the procedure described in Section A.4, we validate each code sample through execution: only programs that run successfully, produce correct outputs, and conform to the standardized format are retained. This filtering yields a curated seed corpus of 146K highquality Code CoT instances (122K Math $+ 2 4 \mathrm { K }$ Code). Among these, 109K problems originally had solutions, which we refer to as Seed109K in the experiments. The resulting dataset provides a robust foundation for training models to enable effective generation of verifiable and scalable CoT reasoning in executable form in Section 3.2.

# 3.2 Scaling Code CoT with CodeGen

To scale the generation of high-quality code-based reasoning chains, we leverage the seed Code CoT dataset introduced previously to train a dedicated Code CoT generation model, CodeGen, so as to enable automated synthesis of executable, diverse, and logically coherent Code CoTs at scale. By training a model to internalize the structure and logic of our unified format, we facilitate the creation of new reasoning traces without relying on costly human annotations or handcrafted solutions.

Figure 3: A case of one problem with its Code CoT. We demonstrate two augmentations, where problem-level augmentation refers to the original Code CoT can be back-translated into multiple question variants, and pattern-level augmentation means our CodeGen is capable of generating novel Code CoTs that generalize beyond the original seed patterns.

Training CodeGen on Unified Code CoTs. We fine-tune a unconditional CodeGen $U _ { \theta }$ on $\mathcal { C } _ { \mathrm { s e e d } }$ to model the distribution of valid reasoning programs.

$$
\operatorname* { m i n } _ { \theta } \mathcal { L } ( \theta ) = \sum _ { c \in \mathcal { C } _ { \mathrm { s e e d } } } \sum _ { t = 1 } ^ { | c | } \log p _ { \theta } \big ( c _ { t } \big | c _ { < t } \big ) .
$$

The resulting model, CodeGen, is designed to generalize the reasoning patterns embedded in our dataset and produce structurally consistent code-based CoTs for both mathematical and algorithmic problems. Fine-tuning is conducted using a pretty simple prompt described in Appendix Table 3. Notably, training uses only Code CoTs, without problem contexts or requirements, focusing on internalizing the reasoning trace space rather than specific problem-solution pairs. In this way, we aim to largely explore the diverse Code CoTs in the generation phase.

Large-Scale CoT Generation via Sampling. After fine-tuning, we employ CodeGen to generate a large number of new Code CoT samples $\bar { \mathcal { C } } _ { \mathrm { s a m p } } = \{ c ^ { \prime } \sim U _ { \theta } \}$ . Using temperature sampling, we generate multiple candidate programs use prompt in Appendix Table 4 (same as training CodeGen). This sampling-based approach introduces stochasticity into the decoding process, allowing the model to explore a diverse set of reasoning paths and solution strategies. The result is a scalable and flexible pipeline for synthesizing varied Code CoTs.

As illustrated in Figure 3, even for problem types the model has seen during training—such as calculating the expected value of a biased die—the model is capable of restructuring the logic, e.g., by decomposing the problem into multiple rolls and aggregating expected outcomes. This demonstrates that CodeGen supports two complementary modes of augmentation:

Problem-level Augmentation arises when natural language problems are synthesized from code by varying the situational context or rephrasing the same underlying logic in different stylistic forms. This introduces diversity in surface formulations (implemented in Section 3.3).

Pattern-level Augmentation arises when the CodeGen explores novel reasoning structures—such as problem decompositions or alternative solution strategies—thereby enriching the pool of underlying logic templates.

Together, these modes yield both surface-level diversity and deeper structural variability in the synthesized dataset. Additional representative samples along with training settings and sampling configurations are provided in Appendix A.

Code CoT Filtration. To ensure the quality of generated Code CoTs, we apply the execution-based filtering criteria similar to the unified seed Code CoTs. The only difference is that at this stage, we do not enforce output matching with known answers, as consistency verification is deferred to the later back-translation stage. In total, we synthesize approximately 5.3M Code CoT samples. After filtering, we retain a high-quality subset of around 4.6M executable and structurally valid programs.

This large-scale dataset forms the basis for the subsequent stage of problem synthesis, enabling us to bootstrap new question–solution pairs and further expand the reach of code-based reasoning.

# 3.3 Instruction Reversal and Language CoT Generation

Following the generation of a substantial set of executable code templates, we distill their underlying logic to synthesize natural language problems alongside their corresponding solutions, derived from the combined set $\mathcal { C } _ { \mathrm { s e e d } } \cup \mathcal { C } _ { \mathrm { s a m p } }$ . As shown in Figure 3, this process significantly expands our dataset by producing diverse and high-quality problem-answer pairs.

Two-Stage QA Generation. For quality control, we adopt a two-stage method to generate problem and language CoT instead of one-step generation for both. In our preliminary experiments, we find that jointly generating the instruction and language CoT together based on the Code CoT is easy to lead to low quality or incorrect language solutions, perhaps due to the ‘lazy’ mode [39] by LLMs since it sees the correct Code CoT as ‘guidance’. Therefore, each code snippet is paired with representative input-output examples (code-instruction pair) and provided as input to the LLM (see Prompt 5), which generates a natural language problem at the first stage. Secondly, we prompt the generated problem to the LLM (see Prompt 6) for natural language CoT synthesis, which largely forces the LLM to think and generate correct language CoTs.

Dual Verification. Two filtration and verification ways are processed to ensure the correctness of the instruction and natural language CoT.

(1) Answer Consistency: We execute the code and compare its output to the answer inferred from the LLM’s CoT reasoning. Any mismatches are discarded to maintain high precision.

(2) CoT Consistency: We remove samples where the language CoT and Code CoT for the same problem are not aligned, based on the consistency judgment in Prompt 7. This process ensures the correctness of the reasoning steps in the language CoT.

Only tuples $( p ^ { \prime } , s ^ { \prime } , c ^ { \prime } )$ that simultaneously satisfy both conditions are retained. This filtering process can be formally expressed as:

$$
\begin{array} { r } { \mathcal { D } _ { \mathrm { f i n a l } } = \{ ( p ^ { \prime } , s ^ { \prime } , c ^ { \prime } ) ~ | ~ p ^ { \prime } = G _ { c \to p } ( c ^ { \prime } ) , ~ s ^ { \prime } = G _ { p \to s } ( p ^ { \prime } ) , ~ \mathrm { ( A n s ( } s ^ { \prime } ) = \mathrm { E x e c } ( c ^ { \prime } ) ) \land \mathrm { C o n } ( s ^ { \prime } , c ^ { \prime } ) \} , } \end{array}
$$

where $G$ denotes a general-purpose LLM used for instruction reversal and answer generation; $\operatorname { A n s } ( s ^ { \prime } )$ extracts the final answer from the solution $s ^ { \prime }$ and compares it with the execution result of the code $\mathrm { E x e c } ( c ^ { \prime } )$ ; and $\mathrm { C o n } ( s ^ { \prime } , c ^ { \prime } )$ represents the CoT consistency check between the natural language solution and the code. After this pipeline, we obtain approximately 1.3M validated instruction-answer pairs in $\mathcal { D } _ { \mathrm { f i n a l } }$ , which significantly enhance the diversity and reliability of the training data and serve as a valuable resource for downstream reasoning tasks.
