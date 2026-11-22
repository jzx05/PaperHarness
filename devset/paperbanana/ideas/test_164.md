# 5 Building a Real-world Multiverse Reasoning Model

## Figure caption (what the figure must convey)

Figure 6: Multiverse co-design data (Multiverse $1K$ ), algorithm (Multiverse Attention), and system (Multiverse Engine) to enable real-world reasoning capabilities through a rapid shift from AR-LLMs.

## Method section

# 5 Building a Real-world Multiverse Reasoning Model.

To deploy Multiverse in real-world scenarios, we present a comprehensive suite consisting of Multiverse Curator as the data generator, Multiverse Attention as the model architecture, and Multiverse Engine as the serving system. This suite enables a seamless and rapid transition from leading AR models to Multiverse models. In particular, we apply this suite in complex reasoning tasks, leading to a Multiverse model that exhibits strong reasoning capabilities using remarkably low training cost.

# 5.1 Data Curation: Multiverse 1K.

To address the absence of MapReduce structures in existing sequential reasoning data, we introduce Multiverse-1K. While these long CoT trajactories often inherently contains such structures, explicitly generating them is difficult, as detailed in Section 3. Thus, we develop an automated LLM-assisted pipeline that transforms sequential reasoning chains into parallel MapReduce structures. This convert is guided by a five-stage prompting protocol powered by Gemini 2.5 Pro [14] as shown in Figure 6a.

Q: Given a rational number, write it as a fraction in lowest terms and calculate the product of the resulting numerator ? and denominator $b$ . For how many rational numbers between 0 and 1 will $2 0 ! = a \times b$ be the resulting product?

# (a) Multiverse Curator automatically generated Multiverse-1K using an LLM-assisted data curation pipeline.

Figure 6: Multiverse co-design data (Multiverse $I K ,$ ), algorithm (Multiverse Attention), and system (Multiverse Engine) to enable real-world reasoning capabilities through a rapid shift from AR-LLMs.

Generating a Summary Tree. First, we iteratively decompose and outline the original reasoning chain into a two-level tree structure. In the first round, the entire reasoning chain is broken down into Seq Seq Path Path Pathmultiple steps. In the second round, each step is examined by the LLM for further decomposition KV1 KV2 KV1 KV2 KV3into substeps. Each resulting step or substep will be labeled and outlined with a concise description.

Identifying Parallel Groups. Second, we instruct the LLM to analyze each reasoning step, identifySchedulering which steps or groups of steps can be executed in parallel without violating logical dependencies.

Reformating into Parallel Structures. Third, the summary tree is converted into a parallel structure based on the previous analysis. To explicitly signal parallel execution, parallelizable steps or step groups are enclosed within the control tags <Parallel> and </Parallel>, forming a parallel block.

Refilling Original Details. Fourth,we prompt the LLM to repopulate the detailed content for each step and substep. This is achieved by retrieving and copying the related original reasoning trajectories.

<Path> For Prime 2 …</Path>Adding MapReduce Structures. Finally, we further convert the parallel structures into MapReduce <Path> For Prime 3 …</Path>structures as defined in Section 4.3. For each parallel block, the LLM generates both the Map and Reduce stages by outlining the specific goals and results for each individual path. Moreover, all paths are rewritten to avoid words implying sequential relations (e.g., similarly) and to prevent including or referencing content from other paths, thereby ensuring each path’s completeness and independence.

To further refine our data, two supplementary validation stages are incorporated. After the fourth stage, a content check will filter out data if its edit distance ratio is above 0.2. Next, after the fifth stage, a grammar check will confirm strict adherence to our MapReduce structures. Data failing either case will be iteratively regenerated through our pipeline until both standards are met. The application of this automated pipeline to the s1K-1.1 dataset has yielded Multiverse 1K, a new dataset consisting of 1,000 high-quality, structured reasoning trajectories across a range of math and science problems.

# 5.2 Algorithm Design: Multiverse Attention.

Next, we introduce Multiverse Attention to replace the causal attention [39] in AR-LLMs. Causal attention computes the $i$ -th token’s output with query $\pmb q _ { i }$ , and keys $k _ { j }$ , values ${ \pmb v } _ { j }$ from positions $j \le i$

$$
a _ { i j } = \mathrm { S o f t m a x } \left( ( \pmb q _ { i } ^ { \top } + P ( i ) ) \cdot ( \pmb k _ { j } + P ( j ) ) + M _ { i j } \right) ,
$$

where $M _ { i j } = \left\{ { \begin{array} { l l } { 0 , } & { j \leq i } \\ { - \infty , } & { { \mathrm { o t h e r w i s t } } } \end{array} } \right.$ is the causal mask, and $P ( i )$ is the embedding for the $i$ -th position. However, this formulation poses challenges for parallel generation, as the computation of later paths depend on both (i) the key-value (KV) pairs and (ii) the positional indices produced by earlier paths. To address this issue, we modify both the attention masks and position indices following APE [44], as illustrated in Figure 6b. In Multiverse Attention, each path within the same Process block starts from an identical position and executes independently without accessing others. During the Reduce stage, all paths converge to the same position, which is set to the maximum position reached by any path to ensure non-negative relative distances, while accommodating variable-length paths.

Moreover, its structural similarity to causal attention brings two key efficiency benefits: (i) Hardware Efficiency: it can preserve training parallelism by using customized attention kernel in FlexAttention [43], and (ii) Data Efficiency: it can be rapidly adapted via post-training on a few samples.

# 5.3 System Implementation: Multiverse Engine.

To enable truly parallel generation in practical deployments, we introduce Multiverse Engine, an extension of existing inference engines designed for AR models. Specifically, we employ SGLang [50] due to its support for continuous batching and radix attention. These features allow dynamic batch scheduling and flexible KV-cache reuse, two scenarios frequently occur in the Map and Reduce stages.

The Map stage is automatically triggered when a <Parallel> token is generated. Next, the scheduler counts the number of <Outline> encountered to decide the degree of parallelism until reaching </Goal>. Based on this count, the engine creates multiple paths executed in parallel as distinct samples within the same batch. Leveraging radix attention, these paths share the prefix KV cache from the current context. Each path is identified and initiated with “<Path> i” according to its order i in the <Outline> list. After prefilling, all paths are added to the decoding queue for parallel generation. When a path finishes, either by reaching </Path> or the maximum length, it enters a “zombie” state that releases all resources and waits for the completion of other paths before continuing.

The Reduce stage begins once all processing paths have completed. In this stage, the engine merges the KV states from all paths along with the preceding context to form a new sequence. Thanks to the flexible memory layout of the radix cache, indices of KV cache can be seamlessly merged without any padding, thereby avoiding both physical data copying and subsequent redundant computation. The token <Conclusion>, prefixed by this combined KV cache, is then added to the prefilling queue. Once finished, the task is moved to the decoding queue to resume generation along the new sequence.
