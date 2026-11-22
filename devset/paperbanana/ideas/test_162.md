# 4 Visual Tokens Scaling Dataset Construction

## Figure caption (what the figure must convey)

Figure 2: Pipeline for Synthetic Data Generation and Curation in VTS-V. Our data construction process consists of three stages: (1) generating multi-step reasoning trajectories with visual tool calls, (2) filtering out incorrect trajectories using an LLM-as-a-judge framework, and (3) creating contrastive (correct vs. incorrect) trajectory pairs for multi-step DPO training.

## Method section

# 4 Visual Tokens Scaling Dataset Construction

As discussed in Section 3, our goal is to train a reasoner capable of performing visual token scaling—namely, learning to invoke visual understanding tools throughout the reasoning process to generate intermediate images rich in detailed visual token information. At the same time, we aim to train a verifier that can distinguish between two reasoning trajectories of similar structure for the same task, identifying the one that more effectively scales visual information. This collaborative setup enables the verifier to guide and refine the reasoner’s visual reasoning process.

However, a major challenge lies in the absence of existing datasets that contain long-chain, toolgrounded reasoning traces with rich intermediate visual states. In particular, no existing datasets provide both detailed visual CoT-style supervision and curated accepted–rejected trajectory pairs required for DPO training. To address this, we construct a dedicated dataset by building upon the single-image dataset of the LLaVA-OneVision dataset (LLaVA-OV) [14], which contains 3.2M vision-language examples covering a broad range of tasks.

In this section, we describe our dataset construction pipeline in detail. Section 4.1 introduces how we collect and preprocess visual reasoning examples from LLaVA-OV to produce structured tool-based trajectories. Section 4.2 then explains how we derive both the SFT and DPO datasets from these verified trajectories.

# 4.1 Visual Token Scaling Dataset Collection and Preprocessing

We begin our dataset construction by sampling image-question pairs from the single-image portion of the LLaVA-OV dataset, which covers a wide range of vision-language tasks such as grounding, chart understanding, OCR, and mathematical reasoning. To ensure sufficient task diversity, we uniformly sample across all 83 task types included in the dataset.

For each sampled example, we employ Qwen-2.5-VL-72B in a few-shot prompting setting to generate a visual token scaling trajectory. This trajectory is composed of a sequence of tool-based operations drawn from our predefined action space $\mathcal { A }$ (as described in Section 3.1). In line with prior work [8, 11], the action space comprises ten visual tools: GroundingAction, DepthAction, ZoomInAction, VisualSearchAction, Crop, OCR, ImageSegment, ImageCaptioner, SimilarityComputing, and Overlay. These tools allow the model to iteratively perceive, transform, and enrich the visual content throughout the multi-step reasoning process.

Generated trajectories may include errors, invalid tool use, or inconsistent reasoning. We apply a preprocessing pipeline to flatten nested structures, merge related turns, remove malformed examples, and ensure metadata consistency. We also filter out trivial cases with no tool use and those exceeding 20,000 tokens due to memory limits. To guarantee the correctness of each trajectory, we employ the same $\mathtt { Q w e n } { - } 2 . 5 { - } \mathtt { V L - } 7 2 \mathtt { B }$ model as an LLM-based verifier (llm_as_a_judge) to filter out those whose final answers are deemed incorrect. Starting from over 650K generated trajectories, this process results in a curated set of 315K high-quality visual token scaling examples, which serve as the basis for supervised fine-tuning and preference training.

Figure 2: Pipeline for Synthetic Data Generation and Curation in VTS-V. Our data construction process consists of three stages: (1) generating multi-step reasoning trajectories with visual tool calls, (2) filtering out incorrect trajectories using an LLM-as-a-judge framework, and (3) creating contrastive (correct vs. incorrect) trajectory pairs for multi-step DPO training.

# 4.2 VTS-SFT and VTS-DPO Dataset Construction

Starting from the 315K verified visual token scaling trajectories described above, we construct two datasets: one for supervised fine-tuning (VTS-SFT) and one for direct preference optimization (VTS-DPO).

VTS-SFT Dataset Construction. To construct the VTS-SFT dataset, we transform each verified trajectory into a supervised training instance. Each trajectory $\tau$ follows the reasoning path format defined in Equation 1, consisting of a sequence of textual states, tool actions, and visual observations, concluding with a final answer. We retain trajectories where the final answer satisfies $t _ { H _ { \tau } + 1 } = t ^ { * }$ , where $t ^ { * }$ is the ground-truth label associated with the input $s _ { 1 }$ . The resulting supervised dataset is defined as:

$$
{ \mathcal D } _ { \mathrm { S F T } } = \{ ( s _ { 1 } , \tau ) | t _ { H _ { \tau } + 1 } = t ^ { * } , 1 \} \mathtt { l } \mathtt { l } \mathtt { m } _ { - } \mathtt { a } \mathtt { s } _ { - } \mathtt { a } _ { - } \mathtt { j } \mathtt { u } \mathtt { d } \mathtt { g } \mathtt { e } ( \tau ) = \mathrm { c o r r e c t } \} .
$$

Each trajectory in $\mathcal { D } _ { \mathrm { S F T } }$ is tool-grounded and preserves all intermediate reasoning states, providing rich supervision for training. After processing, the dataset contains approximately 315K high-quality examples.

VTS-DPO Dataset Construction. To construct the preference dataset $\mathcal { D } _ { \mathrm { D P O } }$ , we generate suboptimal reasoning trajectories as contrastive pairs. For each $\bar { ( } s _ { 1 } , \tau ^ { w } ) \in \mathcal { D } _ { \mathrm { S F T } }$ , where $\tau ^ { w }$ is a correct trajectory, we design prompts that instruct the model to begin from an intermediate point and then proceed with incorrect reasoning steps, yielding a wrong final answer, which is also the Error Induction step in Figure 4. The resulting suboptimal trajectory $\tau ^ { l }$ is paired with $\tau ^ { w }$ to form a preference tuple $( s _ { 1 } , \bar { \tau ^ { w } } , \tau ^ { l } )$ .

We format these pairs into the standard DPO training structure and remove any example where either $\tau ^ { w }$ or $\tau ^ { l }$ contains empty or missing image inputs. After filtering, the final dataset $\mathcal { D } _ { \mathrm { D P O } }$ comprises 301K preference pairs for training the verifier to assess and guide visual token scaling quality.
