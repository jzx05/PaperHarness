# 4 Dataset Construction

## Figure caption (what the figure must convey)

Figure 4: Overview of our annotation pipeline. Given CAD command sequences and natural language descriptions from the Text2CAD dataset, we use DeepSeek-V3 to synthesize multiple CadQuery code candidates. These candidates are executed and compared to the ground-truth 3D models using the Chamfer Distance (CD). Scripts that execute successfully and achieve the lowest CD are retained. Finally, we construct a dataset comprising text–CadQuery–3D model triplets.

## Method section

# 4 Dataset Construction

We build our dataset based on the Text2CAD dataset [13], which contains 178K natural language descriptions $L$ paired with ground-truth 3D geometries $M _ { g t }$ . However, Text2CAD lacks executable CadQuery code aligned with $M _ { g t }$ , which poses a major obstacle for training models that generate script-based CAD representations.

To address this, we design a CadQuery data annotation pipeline, as shown in Fig. 4. For each sample, we take the CAD command sequence $S$ provided by Text2CAD (which is structurally aligned with $M _ { g t . }$ ) and prompt a code-generation LLM (DeepSeek-V3 [24]) to generate multiple candidate CadQuery scripts. We attempt to execute each candidate using the CadQuery engine and discard failures. The successfully executed models $M _ { \mathrm { c a n d } }$ are compared against $M _ { \mathrm { { g t } } }$ using CD, and we select the candidate with the lowest CD as the final $C _ { \mathrm { g t } }$ . Note that the mapping from a command sequence (or $M _ { g t }$ ) to CadQuery code is one-to-many: multiple syntactically different scripts can produce geometrically equivalent shapes. Our selection by minimum CD explicitly preserves geometric equivalence while allowing script diversity; thus $C _ { \mathrm { g t } }$ is a verified executable surrogate aligned to $M _ { g t }$ rather than a unique textual ground truth.

In total, this pipeline produces 110K valid triplets $( L , C _ { \mathrm { g t } } , M _ { \mathrm { g t } } )$ . We further divide them into three subsets based on geometric quality: $^ \mathrm { 8 k }$ high-quality samples with $\mathrm { C D } _ { \mathrm { g t } } < 1 \times 1 0 ^ { - 4 }$ ; $7 0 \mathrm { k }$ mediumquality samples with $\mathrm { C D } _ { \mathrm { g t } } < 1 \times 1 0 ^ { - 3 }$ ; and the remaining $3 2 \mathrm { k }$ hard cases with $\mathrm { C D } _ { \mathrm { g t } } > 1 \times 1 0 ^ { - 3 }$ .

Figure 3: Qualitative comparison between baseline methods and different model variants under various training strategies.Text2CAD is a command-sequence-based baseline; Deepseek-V3 and Claude-3.7 represent open-source and proprietary LLMs, respectively. The right columns show our ablations and ull model, which best preserve structure and geometry.

To bootstrap reinforcement learning and enhance structured reasoning, we further construct a set of CoT-formatted samples on complex shapes. Specifically, we select the hard cases from the dataset, use their description $L$ to prompt DeepSeek-V3 for CoT-style CadQuery code. We leverage the same filtering strategy as Fig. 4, retaining samples that are executable and exhibit high geometric accuracy based on CD. Each valid candidate is further manually refined for correctness. The final CoT dataset contains 1.5K high-quality CoT samples.
