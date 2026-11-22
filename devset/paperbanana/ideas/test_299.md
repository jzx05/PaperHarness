# 3 metaTextGrad: Automatically Optimizing Language Model Optimizers

## Figure caption (what the figure must convey)

Figure 2: Illustration of metaTextGrad. metaTextGrad combines a meta prompt optimizer and a meta structure optimizer. Given a set of optimizers, metaTextGrad performs optimization in two steps. First, it individually refines each optimizer by optimizing its prompts to better align with the task. Then, it combines the different prompt-optimized optimizers to construct the final optimizer.

## Method section

# metaTextGrad: Automatically optimizing language model optimizers

Guowei Xu Tsinghua University

Mert Yuksekgonul Stanford University

Carlos Guestrin Stanford University

James Zou Stanford University

# Abstract

Large language models (LLMs) are increasingly used in learning algorithms, evaluations, and optimization tasks. Recent studies have shown that using LLM-based optimizers to automatically optimize model prompts, demonstrations, predictions themselves, or other components can significantly enhance the performance of AI systems, as demonstrated by frameworks such as DSPy and TextGrad. However, optimizers built on language models themselves are usually designed by humans with manual design choices; optimizers themselves are not optimized. Moreover, these optimizers are general purpose by design, to be useful to a broad audience, and are not tailored for specific tasks. To address these challenges, we propose metaTextGrad, which focuses on designing a meta-optimizer to further enhance existing optimizers and align them to be good optimizers for a given task. Our approach consists of two key components: a meta prompt optimizer and a meta structure optimizer. The combination of these two significantly improves performance across multiple benchmarks, achieving an average absolute performance improvement of up to $6 \%$ compared to the best baseline.

# 3 metaTextGrad: Automatically Optimizing Language Model Optimizers

In this section, we first introduce the theoretical insights behind the meta optimizer. Next, we further analyze and illustrate our motivation through concrete examples. Finally, we present the metaTextGrad pipeline, which consists of the meta prompt optimizer and the meta structure optimizer.

# 3.1 Theoretical Insight

We present the theoretical motivation for meta optimization, highlighting the importance of aligning the optimizer with the target task. In particular, it is shown that when both the training and test sets are sampled from the same underlying data distribution, an optimizer properly aligned via meta-learning on the training set will, with high probability, produce programs on the test set whose accuracy closely approaches that of the optimal optimizer. In contrast, an optimizer that has not been optimized on the training set lacks such theoretical guarantee.

We begin by introducing the necessary notation. Let $\mu : \mathcal { X } \to [ 0 , 1 ]$ denote the accuracy metric, where $\mathcal { X }$ is the space of natural language outputs. Let $D$ be a distribution over natural language inputs $x$ . Let $\Phi _ { \theta }$ be an optimizer parameterized by $\theta \in \Theta$ . Given input $x$ and access to $\mu$ , $\Phi _ { \theta }$ makes $T$ zeroth-order queries and returns an optimized output $x _ { T }$ .

Define the loss of the optimizer on input $x$ as $L ( \theta , x ) = 1 - \mu ( x _ { T } ) = 1 - \mu ( \Phi _ { \theta } ( x , T ) )$ . The population loss is given by $R ( \theta ) = \mathbb { E } _ { x \sim D } [ L ( \theta , x ) ]$ . Let $S = \{ x _ { 1 } , . . . , x _ { n } \} \sim D ^ { n }$ denote a dataset sampled from $D$ , and define the empirical loss on $S$ as $\begin{array} { r } { R _ { S } ( \theta ) = \frac { 1 } { n } \sum _ { i = 1 } ^ { n } \dot { L } ( \theta , x _ { i } ) } \end{array}$ .

Let ${ \widehat { \theta } } _ { S } = \arg \operatorname* { m i n } _ { \theta \in \Theta } R _ { S } ( \theta )$ be the optimizer parameters obtained via meta-learning on the training set $S$ , and let $\theta ^ { * } = \arg \operatorname* { m i n } _ { \theta \in \Theta } R ( \theta )$ be the globally optimal optimizer under distribution $D$ . We can now state the following theorem:

Theorem 1. Let $S _ { 1 }$ and $S _ { 2 }$ be two datasets sampled independently from distribution $D$ , with sizes $n$ and $m$ , respectively. Then, with probability at least $1 - \delta$ , the optimizer $\widehat { \theta } _ { S _ { 1 } }$ trained on $S _ { 1 }$ satisfies:

$$
\begin{array} { r } { R _ { S _ { 2 } } ( \widehat \theta ) \leq R ( \theta ^ { * } ) + \sqrt { \frac { 2 \log ( 6 / \delta ) } { n } } + \sqrt { \frac { \log ( 6 / \delta ) } { 2 m } } . } \end{array}
$$

The proof of Theorem 1 is based on Hoeffding’s inequality, and the full derivation is provided in Appendix B. The theorem highlights the necessity of performing meta-optimization.

In contrast, an optimizer $\theta _ { 0 }$ that hasn’t been optimized on the training dataset has no theoretical guarantee. We can still guarantee that $R _ { S _ { 2 } } ( \theta _ { 0 } )$ is similar to $R ( \theta _ { 0 } )$ , but the guarantee says nothing about how large $R ( \theta _ { 0 } )$ is. If the optimizer is bad on average for this task, it will still be bad on $S _ { 2 }$ with high probability. This provides a theoretical foundation for the design of metaTextGrad.

# 3.2 Motivating Example

Existing optimizers such as TextGrad and DSPy are manually designed by humans with the goal of performing well across a broad distribution of tasks, and they indeed demonstrate strong average performance.

Figure 2: Illustration of metaTextGrad. metaTextGrad combines a meta prompt optimizer and a meta structure optimizer. Given a set of optimizers, metaTextGrad performs optimization in two steps. First, it individually refines each optimizer by optimizing its prompts to better align with the task. Then, it combines the different prompt-optimized optimizers to construct the final optimizer.

For example, the prompt used by the TextGrad TGD optimizer is as follows:

# TextGrad TGD optimizer Prompt

You are part of an optimization system that improves text (i.e., variable). You will be asked to creatively and critically improve prompts, solutions to problems, code, or any other text-based variable.

As can be seen, this prompt is indeed highly general, with phrasing such as ‘improve prompts, solutions to problems, code, or any other text-based variable’.

However, in some cases, such general-purpose prompt fails to effectively optimize model performance. While the optimizers in both TextGrad and DSPy can obtain learning signals from task-specific evaluators, these signals tend to be noisy and sparse.

First, when feedback is provided solely in the form of scalar scores rather than textual guidance, it becomes sparse, making optimization substantially more challenging. Second, although optimizers such as TextGrad’s TGD can accept textual gradient feedback, such feedback is often highly noisy, making it difficult for the optimizer to learn effectively. For example, the evaluator feedback received by the TGD optimizer may look like the following:

# Feedback Received by the TGD optimizer

To improve the prompt for the executer and enhance the objective function, consider the following feedback: 1. $^ { * * }$ Explicit Criteria Definition\*\*: The prompt should explicitly instruct the executer to define the criteria for optical activity at the beginning of the response. This can prevent ambiguity and ensure that the executer uses the correct scientific principles. For example, the prompt could include a directive to "List the criteria for optical activity before analyzing each compound." 2. \*\*Data Verification Directive\*\*: Incorporate a step in the prompt that requires the executer to verify the input data against reliable sources. This could be phrased as "Cross-check the properties of each compound with a trusted chemical database before proceeding with the analysis." 3. \*\*Structured Logical Reasoning\*\*: Encourage a structured approach to reasoning by breaking down the analysis into distinct steps. The prompt could suggest a format like "For each compound, first identify chiral centers, then assess symmetry, and finally determine optical activity".

# Feedback Received by the TGD optimizer (continued)

4. \*\*Cross-Referencing Encouragement\*\*: By incorporating these elements into the prompt, the executer can be guided to produce more accurate and reliable responses, thereby improving alignment with the ground truth answer and enhancing the objective function.

Here, the evaluator feedback includes suggestions such as ‘List the criteria for optical activity before analyzing each compound’, which are specific to a single problem instance. Such feedback is clearly noisy. Since a generic optimizer relies solely on feedback to guide its updates, it is likely to incorporate such suggestions into the optimized LLM program prompt, which can be detrimental to the overall performance of the program.

Yet, in reality, we can choose to let the LLM optimizer adapt to a specific task distribution in order to achieve better performance. This is because if the distribution of programs generated by the task-specific optimizer is more aligned with the task requirements, the difficulty of finding the optimal program will be significantly reduced, and the impact of noise in the evaluator’s signal will be greatly mitigated, even when the feedback is noisy.

We illustrate this using the BBH Dyck Languages task as an example, showing that aligning the LLM optimizer to a specific task distribution can lead to improved performance. For instance, consider the following task-specific optimizer prompt:

# A Task-specific Optimizer Prompt

You are part of an optimization system specialized in improving prompts for bracket matching and sequence completion tasks. Your role is to enhance prompts that help solve Dyck language problems, which involve proper nesting and closure of different types of brackets (, <>, ()). When improving prompts, focus on these critical aspects: (1) maintaining accurate bracket pair matching, (2) preserving the LIFO (Last In First Out) order of nested structures, (3) handling multiple bracket types simultaneously, and (4) ensuring complete closure of all open brackets. You should critically analyze how the prompts can better guide the model to track open brackets, maintain proper nesting order, and systematically complete sequences. Consider incorporating pattern recognition strategies and explicit validation rules in the improved prompts. Your improvements should lead to more reliable and accurate bracket sequence completions.

It can be observed that the task-specific optimizer leads to a shift in the distribution of LLM programs it tends to optimize, making it more likely to generate content that aligns with key task requirements, such as producing programs that satisfy the requirement of preserving the LIFO (Last In First Out) order, etc. As a result, even if the evaluator feedback is somewhat noisy or sparse, the LLM program optimized by the optimizer can still perform well, and is more likely to generate critical statements such as: Explicitly push each opening symbol onto the stack and pop it when a corresponding closing symbol is encountered. After processing each symbol, describe the current state of the stack, focusing on unmatched opening symbols. In contrast, if a generic optimizer is used, it becomes difficult to generate effective prompts under noisy or sparse feedback conditions.

This demonstrates that adapting to a new task distribution is meaningful. To avoid adapting to each new task distribution by hand, we meta-learn how to adapt, which is the core motivation of metaTextGrad.

# 3.3 Pipeline

# 3.3.1 Meta Prompt Optimizer

LLM optimizers are usually designed by humans with manual design choices. As a result, the optimizers themselves are not optimized or aligned with a given task. We aim to optimize the prompts of LLM optimizers to further enhance their effectiveness and align them with tasks.

Below is a brief introduction to the implementation method of the meta prompt optimizer. The detailed pseudocode can be found in Appendix A.1. To Initialize, the meta prompt optimizer runs a round of optimization on the validation dataset to evaluate and record the initial performance of the optimizer. To Propose, the meta prompt optimizer randomly samples data examples from the training dataset and analyzes the general characteristics of the task type. Based on the current best optimizer prompt, it proposes an improved prompt that is more aligned with the task. To Update, the optimized optimizer undergoes an inner loop optimization test on the validation dataset. If the test results outperform those of the previously best optimizer, the optimizer is updated. To ExtractOptimizedOptimizer, the meta prompt optimizer returns the best optimizer learned so far. Among these steps, Propose is the core of the meta prompt optimizer and the only stage where LLM calls are invoked. For detailed prompts, refer to Appendix D.1.

# 3.3.2 Meta Structure Optimizer

A variety of LLM optimizers have been proposed to optimize program structures, prompts, and other components. The meta structure optimizer is designed to automatically optimize the combination and ordering of different optimizers based on the characteristics of the task.

Below, we briefly introduce the working principles of the meta structure optimizer. The detailed pseudocode implementation can be found in Appendix A.2. To Initialize, the meta structure optimizer runs one round of optimization for each input optimizer on the validation dataset, selects the highest score and the corresponding optimizer as the initial best value. To Propose, we provide the meta structure optimizer with a set of reference optimizers. If previously optimized, better-performing optimizers exist, they are also included. Based on this, the meta structure optimizer integrates and proposes an improved optimizer. To Update, the meta structure optimizer evaluates whether the proposed optimizer shows improved performance on the validation dataset and updates the current best optimizer and score. To ExtractOptimizedOptimizer, the meta structure optimizer returns the best optimizer learned so far. The Propose stage is the only stage with LLM calls. For detailed prompts, please refer to Appendix D.2.

# 3.3.3 metaTextGrad

In the previous two sections, we introduced the meta prompt optimizer and the meta structure optimizer. metaTextGrad is composed of these two components. Specifically, after receiving a set of input optimizers, metaTextGrad first performs prompt optimization for each optimizer individually and then explores the combination of different optimizers to form a better composite optimizer.
