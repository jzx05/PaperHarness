# The Proposed Method

## [s1] The Proposed Method



### [s2] Figure caption (what the figure must convey)

Example of self-verification. In the step one, LLM generates candidate answers and forms different conclusions. Then, in the step two, LLM verifies these conclusions in turn and computes the verification score.

### [s3] Method section

\section{The Proposed Method}
The proposed method can be used to verify prediction results. As shown in Figure \ref{method}, the process mainly consists of two steps. The first step, forward reasoning, is similar to the normal CoT, except that multiple candidate answers are generated through sampling decoding. In the second step, we calculate the verification scores for each candidate's answer by the self-verification method, and the answer with the highest score is selected as the final answer.


\subsection{Forward Reasoning}
In forward reasoning, the LLM reasoners generate candidate answers with the chain of thought prompting. We augment the input with several CoT prompts similar to the original query and then send it to the LLM. The LLM then performs sampling decoding to generate multiple candidates for verification.

As shown in Figure \ref{method}, for a reasoning task, the large language model $\mathcal{LLM}$ is given a question $\mathcal{X}$ which is accompanied by a chain of thought set $\mathrm{C}$. In few-shot setting, the whole prompt also contains other question-CoT prompt-answer tuples. The input $\mathcal{X}$ can be further subdivided into $\mathcal{X} = \{f_1, f_2,\dots, f_R, q\}$, where each $f_i$ is a condition (fact), and $q$ is a question, both represented as natural language clause or sub-sentences. 

Specifically, in order to generate step-by-step solutions with CoT, we followed \citet{wei2022chain} and designed CoT prompt set $\mathrm{C}$ for the reasoning dataset (e.g., the GSM8K dataset), which contains $n$ samples, each sample has the question $\mathcal{\dot{X}}$, chain of thout $\dot{t}$, and the answer $\dot{y}$. These samples are used as the input of test-time. Each example in $\mathrm{C}$ is concatenated as a prompt:
\setlength\arraycolsep{1pt}\begin{eqnarray*}
\mathrm{C} = (\mathcal{\dot{X}}_0,\mathbf{\dot{t}}_0,\mathbf{\dot{y}}_0); (\mathcal{\dot{X}}_1,\mathbf{\dot{t}}_1,\mathbf{\dot{y}}_1);\dots;(\mathcal{\dot{X}}_n,\mathbf{\dot{t}}_n,\mathbf{\dot{y}}_n)
\end{eqnarray*}

Therefore, $\mathcal{LLM}$ is required to follow the prompt of $\mathrm{C}$ to generate the chain of thought $\mathbf{t_{CoT}}$ before generating the final answer $\mathbf{y}$:

\setlength\arraycolsep{1pt}\begin{eqnarray*}
\mathcal{P}(\mathbf{y}|\mathrm{C},\mathcal{X}) = \mathcal{P}(\mathbf{t_{CoT}}|\mathrm{C},\mathcal{X}) \times \mathcal{P})(\mathbf{y}|\mathrm{C},\mathcal{X},\mathbf{ t_{CoT}})
\end{eqnarray*}


To ensure the diversity of different answers, we adapt sampling decoding \citep{radford2019language} to generate multiple $\mathbf{y}$ for $K$ times. Specifically, sampling decoding is a random decoding method, which can select the next word by sampling from a probability distribution over the possible words at each step. Multiple candidate answers can be obtained when repeatedly using sampling decoding. For example, we generate \textit{``18''} and \textit{``2''} as candidate answers in the example of Figure \ref{method}. 


\subsection{Backward Verification} % 第一步，把问题和答案形成conclusion；第二步，轮流选择原来条件中的事实，通过正则提取属性值，形成新的待预测对象；第三步，推理并比较。

Step 1 may generate multiple different answers, this step is used to verify and select the best answer. Backward verification involves several sub-steps. First, the original question with each candidate's answer is rewritten as a conclusion and then supplemented as a new condition (incarnadine color in Figure \ref{method}). Then, we considered two methods to construct new questions. In the general QA task, the True-False Item Verification is given based on all the conditions, asking the LLM whether these conditions are mutually satisfied, it has a broad applicability. In Arithmetic reasoning tasks, as the definite condition masks can indicate the reasoning direction of the language model, we propose the Condition Mask Verification method to design questions for the verification stage. Finally, we perform multiple experiments to compute the verification score by comparing the consistency between the predicted condition value and the original masked condition value, and select the candidate answer with the highest score as the final answer.

\subsubsection{Rewritten Candidate Conclusion}


Besides, we rewrite the original question with the candidate's answer as a conclusion and then supplement it as a new condition in the backward verification step. Specifically, we use the instruction prompt \textit{``Please change the questions and answers into complete declarative sentences [$q$] The answer is [$\mathbf{y}$]''} to change $q$ and $\mathbf{y}$ into new declarative sentence $f_\mathcal{Y}$ by $\mathcal{LLM}$. As shown in Figure \ref{method}, we can rewrite the question and conclusion as \textit{``Jackie has 18 apples more than Adam''}.


\subsubsection{Condition Masking}
For question generation, the diversity of the problems makes it difficult to balance the need for coherence and fact consistency between questions and answers in practical operation \cite{sun-etal-2018-answer, TianboJi2022QAScoreA}. To tackle this issue, we included clear questions asking the language model to accurately predict.

\textbf{True-False Item Verification (TFV).} This approach can be applied to a wide range of reasoning QA tasks. We directly add "Do it is correct (True or False)?" after all the conditions, requiring the LLM to self-evaluate the correctness of these conditions.


\textbf{Condition Mask Verification (CMV).} Further, we use regular expressions to filter out specific conditions, such as numbers, and then mask them in turn. If we do not mask all conditions but randomly select a condition, unnecessary conditions may be masked, which will significantly impact the verification answer. For example, ``\textit{Dana worked 9 hours on Friday, 10 hours on Saturday, and 3 hours on Sunday. She earns \$13 per hour. How much money did Dana earn in weekend?}'', since condition 1 (9 hours) does not affect the conclusion, it is difficult to predict it correctly. We replace all occurrences of $f$ in the original $\mathcal{X}$ with \textit{``X''} in turn, and ask $\mathcal{LLM}$ to re-predict it. Then we rewrite the question. For example, we might find a value in $f_1$ and replace it with \textit{``X''}. We can then add \textit{``What is the answer of `X'?''} to the end of the new question, effectively turning it into an equation. This technique helps to guide the language model towards the correct answer.


\subsubsection{Verification Score Calculation}
This backward verification chain of thought is similar to solving an equation. We design a chain of thought prompt, like forward reasoning, to guide LLM in generating a solving process. We input the newly constructed sentences into $\mathcal{LLM}$. For TFV, we can directly count the number of answers that are True as the score, and for CMV, we will match its final result with the masked condition.



Due to the limited performance of LLM itself, if the condition is verified only once in the backward verification step, it is easy to have the same score, resulting in a lack of differentiation. To address this, we repeat the sampling decoding process $P$ times, so that the verification score can more accurately reflect the model's confidence for a given conclusion \citep{erd1970new}.

The verification score is calculated as follows:
\setlength\arraycolsep{2pt}

\begin{eqnarray*}
\resizebox{0.45\textwidth}{!}{%
$\text{Score}_\mathbf{y} = 
\left\{\begin{array}{l}

\sum_{p=1}^P(\sum_{r=1}^R1_{(\mathcal{LLM}_p(\mathcal{X}-{f_r}+{f_\mathcal{Y}}) = f_r)}) \quad \text{TFV} \\


\sum_{p=1}^P(1_{(\mathcal{LLM}_p(\mathcal{X}+{f_\mathcal{Y}}))}) \quad \text{CMV}
\end{array}\right.$}
\end{eqnarray*}

Where $1_{(\bullet)}$ is an indicator function. 

Finally, we select the one with the highest verification score from the K candidate answers generated as a result.
\setlength\arraycolsep{2pt}\begin{eqnarray*}
\mathbf{Output} = \mathop{\mathrm{argmax}}_{k \in [0,K]} (\mathbf{Score}_k)
\end{eqnarray*}
\par For example for CMV, in Figure \ref{method}.3)Verification, we match the results generated by the self-verification of LLM with the masked conditions. There is one \textit{``10''} in the conclusion of $A_1$, so the verification score is $1$. There are four correct results in $A_2$, so the verification score is $4$, and we finally choose $A_2$, which has the highest verification score, as the final conclusion.



\begin{table*}[h]
\centering

\renewcommand\arraystretch{1.5}
\resizebox{\textwidth}{!}{%
\begin{tabular}{cc|llllll|ll}

 \bottomrule \bottomrule
 &&\multicolumn{6}{|c|}{Arithmetic Tasks}&\multicolumn{2}{|c}{General Tasks} \\
\multicolumn{2}{c|}{Method} &GSM8K&SingleEq&AddSub&MultiArith&AQUA-RAT&SVAMP&CSQA&DU  \\
  \bottomrule
  \multicolumn{2}{c|}{Previous SOTA (Fine-tune)} &$35^a$/$57^b$&$32.5^c$&$94.9^d$&$60.5^e$&$37.9^f$&$57.4^g$&$91.2^h$& - \\
 \multicolumn{2}{c|}{9–12 year olds}   &$60^i$&-&-&-&-&-&-&- \\ 
 \multicolumn{2}{c|}{GPT-3 Standard}&19.7&86.8&90.9&44.0&29.5&69.9&82.3&49.0 \\
  \bottomrule
  \multirow{2}{3.1cm}{\centering GPT-3 (175B)\\{\tt{}code-davinci-001}}&CoT&13.84&60.20&58.55&45.85&18.90&38.42&46.75&38.72   \\
  &CoT+\textbf{Self-Verification}&$\textbf{13.92}_{\textcolor[RGB]{34,139,34}{(+0.08)}}$&$\textbf{60.61}_{\textcolor[RGB]{34,139,34}{(+0.41)}}$&$\textbf{59.07}_{\textcolor[RGB]{34,139,34}{(+0.52)}}$&$\textbf{46.19}_{\textcolor[RGB]{34,139,34}{(+0.34)}}$&$\textbf{27.04}_{\textcolor[RGB]{34,139,34}{(+8.14)}}$&$\textbf{38.96}_{\textcolor[RGB]{34,139,34}{(+0.54)}}$&$\textbf{47.68}_{\textcolor[RGB]{34,139,34}{(+0.93)}}$&$\textbf{39.03}_{\textcolor[RGB]{34,139,34}{(+0.31)}}$

   \\




   
  \bottomrule
  \multirow{2}{3.1cm}{\centering Instruct-GPT (175B)\\{\tt{}code-davinci-002}}&CoT&60.81&91.01&82.78&96.13&45.30&75.87&77.42&65.43	   \\
  &CoT+\textbf{Self-Verification}&$\textbf{65.14}_{\textcolor[RGB]{34,139,34}{(+4.33)}}$&$\textbf{93.40}_{\textcolor[RGB]{34,139,34}{(+2.39)}}$&$\textbf{86.33}_{\textcolor[RGB]{34,139,34}{(+3.55)}}$&$\textbf{99.15}_{\textcolor[RGB]{34,139,34}{(+3.02)}}$&$\textbf{47.95}_{\textcolor[RGB]{34,139,34}{(+2.65)}}$&$\textbf{76.99}_{\textcolor[RGB]{34,139,34}{(+1.12)}}$&$\textbf{77.83}_{\textcolor[RGB]{34,139,34}{(+0.41)}}$&$\textbf{66.57}_{\textcolor[RGB]{34,139,34}{(+1.14)}}$   \\

       \bottomrule
  \bottomrule 
\multicolumn{10}{c}{Self-Consistency Decoding \cite{XuezhiWangSelfConsistencyIC} For Forward Reasoning}\\
  \bottomrule
       \bottomrule
\multirow{2}{3.1cm}{\centering GPT-3 (175B)\\{\tt{}code-davinci-001}}&SC&23.40&70.25&68.65&79.82&25.60&54.58&54.92&49.26  \\
  &SC+ \textbf{Self-Verification}&$\textbf{23.59}_{\textcolor[RGB]{34,139,34}{(+0.19)}}$&$\textbf{70.50}_{\textcolor[RGB]{34,139,34}{(+0.25)}}$&$\textbf{68.71}_{\textcolor[RGB]{34,139,34}{(+0.06)}}$&$\textbf{80.01}_{\textcolor[RGB]{34,139,34}{(+0.19)}}$&$\textbf{28.98}_{\textcolor[RGB]{34,139,34}{(+3.38)}}$&$\textbf{54.68}_{\textcolor[RGB]{34,139,34}{(+0.1)}}$&$\textbf{55.09}_{\textcolor[RGB]{34,139,34}{(+0.17)}}$&$\textbf{49.72}_{\textcolor[RGB]{34,139,34}{(+0.46)}}$\\

  \bottomrule


  \multirow{2}{3.1cm}{\centering Instruct-GPT (175B)\\{\tt{}code-davinci-002}}&SC&78.00&96.78&91.64&100.0&52.01&86.77&81.43&71.58\\
  &SC+\textbf{Self-Verification}&$\textbf{78.32}_{\textcolor[RGB]{34,139,34}{(+0.32)}}$&$\textbf{96.85}_{\textcolor[RGB]{34,139,34}{(+0.07)}}$&$\textbf{92.03}_{\textcolor[RGB]{34,139,34}{(+0.39)}}$&$100.0_{\textcolor[RGB]{34,139,34}{(+0.0)}}$&$\textbf{52.25}_{\textcolor[RGB]{34,139,34}{(+0.24)}}$&$\textbf{86.94}_{\textcolor[RGB]{34,139,34}{(+0.17)}}$&$\textbf{81.53}_{\textcolor[RGB]{34,139,34}{(+0.1)}}$&$\textbf{71.89}_{\textcolor[RGB]{34,139,34}{(+0.31)}}$
   \\

       \bottomrule
     \bottomrule 
\multicolumn{10}{c}{PAL \cite{gao2023pal} For Forward Reasoning}\\
  \bottomrule
       \bottomrule
\multirow{2}{3.1cm}{\centering GPT-3 (175B)\\{\tt{}code-davinci-001}}&PAL&31.82&63.98&63.15&61.52&30.56&42.69&-&-  \\
  &PAL+\textbf{Self-Verification}&$\textbf{32.87}_{\textcolor[RGB]{34,139,34}{(+1.05)}}$&$\textbf{65.45}_{\textcolor[RGB]{34,139,34}{(+1.47)}}$&$\textbf{64.15}_{\textcolor[RGB]{34,139,34}{(+1.0)}}$&$\textbf{61.76}_{\textcolor[RGB]{34,139,34}{(+0.24)}}$&$\textbf{30.90}_{\textcolor[RGB]{34,139,34}{(+0.34)}}$&$\textbf{42.78}_{\textcolor[RGB]{34,139,34}{(+0.09)}}$&-&-\\

  \bottomrule


  \multirow{2}{3.1cm}{\centering Instruct-GPT (175B)\\{\tt{}code-davinci-002}}&PAL&72.02&96.08&92.64&99.15&59.75&79.45&-&-\\
  &PAL+\textbf{Self-Verification}&$\textbf{72.89}_{\textcolor[RGB]{34,139,34}{(+0.87)}}$&$\textbf{96.52}_{\textcolor[RGB]{34,139,34}{(+0.44)}}$&$\textbf{93.78}_{\textcolor[RGB]{34,139,34}{(+1.14)}}$&$\textbf{99.87}_{\textcolor[RGB]{34,139,34}{(+0.72)}}$&$\textbf{60.21}_{\textcolor[RGB]{34,139,34}{(+0.46)}}$&$\textbf{80.24}_{\textcolor[RGB]{34,139,34}{(+0.79)}}$&-&-
   \\
     \bottomrule
       \bottomrule
\end{tabular}}
\caption{Problem solve rate (\%) on reasoning datasets. The previous SoTA results (baselines) are respectively obtained from: (a) GPT-3 175B finetuned \citep{cobbe2021training}; (b) GPT-3 175B finetuned plus an additional 175B verifier \citep{cobbe2021training}; (c) \citet{MinghaoHu2019AMM}; (d) \citet{SubhroRoy2016SolvingGA}; (e) \citet{SubhroRoy2016SolvingGA}; (f) \citet{AidaAmini2019MathQATI}; (g) \citet{XinyuPi2022ReasoningLP}; (h) \citet{YichongXu2022HumanPO}; (i) \citep{cobbe2021training}. In addition, we also attempted to use self-consistency (SC) \citep{XuezhiWangSelfConsistencyIC} or PAL \cite{gao2023pal} (Since this method uses extra programs to replace the results of numerical calculations, we mainly compare it in Arithmetic Tasks.) Decoding to generate candidate answers during the Forward Reasoning stage and combine it with Self-Verification.} 
\label{table2}
\end{table*}
