# 3 Method Overview

## Figure caption (what the figure must convey)

Figure 2: Overview of UniDomain. See detailed descriptions in Section 3.

## Method section

# 3 Method Overview

UniDomain (Figure 2) is a three-phase framework for vision-language-conditioned task planning with symbolic structure. In the first phase, Domain Pretraining, atomic PDDL domains are extracted from visual-language robot demonstrations using keyframe extraction (Figure 2a), VLM-based domain construction, and LLM-based closed-loop refinement (Figure 2b). These domains collectively form a unified domain capturing broad manipulation knowledge. In the second phase, Domain Fusion (Figure 2c), task-class-relevant atomic domains are retrieved and hierarchically merged into a compact meta-domain by aligning functionally-overlapping predicates and operators. In the final phase, Online Planning, a task instruction and scene image are used to construct a grounded PDDL problem (Figure 2d), which is solved with a classical planner (Figure 2e) using the fused meta-domain to generate executable plans (Figure 2f).
