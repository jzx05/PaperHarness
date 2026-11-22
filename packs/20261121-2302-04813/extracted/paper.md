# Proxy Metrics for Finding Promising Combinations

## [s1] Proxy Metrics for Finding Promising Combinations



### [s2] Figure caption (what the figure must convey)

Silver labeling of unlabeled test example given several sampled combinations. This example is for a binary task with True or False labels (e.g., StrategyQA).

### [s3] Method section

\section{Proxy Metrics for Finding Promising Combinations}
\label{sec:strategy}


Owning to the high cost, we only evaluate a small number (tens of combinations) of combinations against development set using $\mathcal{O}$ (Eq~(\ref{eq:obj_dev})). %, among the large space %(typically $8^8$ candidates)
We first extract a set of promising combinations according to two proxy metrics, then evaluate those using our silver data. % We propose two proxy metrics for identifying identify such candidates.

\subsection{One-shot Silver Accuracy}
To optimize the silver accuracy of a combination of explanations (our objective $\mathcal{O}$), we hypothesize that \emph{the prediction of a combination can be approximated with the prediction of each explanation used one-shot.} That is, we expect $p(a\mid \{(q_i,e_i,a_i)\}_{i=1:K},q;\theta)$ to be higher when $\sum_{i=1:K}p(a\mid (q_i,e_i,a_i),q;\theta)$ is higher. We draw this hypothesis based on recent work on example selection for ICL, which shows that combining examples that individually perform well will yield better performance from the combination \cite{ye2022comp,rubinlearning}.

\noindent We define the average one-shot silver accuracy as a proxy metric $\mathcal{S}_{\mathrm{OSAcc}}$:

\small
\begin{multline}
    \mathcal{S}_{\mathrm{OSAcc}}(C=\{e_i\}_{i=1:K})=\sum_{i=1:K} \sum_{q_j\in V} \mathbbm{1}[ \hat{a}_j =  \\ \argmax_{\bar{a}} p(\bar{a} \mid (q_i,e_i,a_i),q_j;\theta)]
\end{multline}
\normalsize

\noindent By computing the one-shot silver performance for $ \forall \hat{e}^{(i)}_j\in \hat{E}^{(i)}$ for $\forall i=1:K$, we can efficiently compute the proxy metric $\osacc$ for any combination $C$.\footnote{While this involves $NK$ evaluations on the silver set, note that these evaluations are one-shot and significantly less computationally expensive than using higher numbers of shots.}


\subsection{One-shot Log Likelihood}
Besides using silver accuracy, another principle is to optimize the held-out log likelihood of the exemplar set:


\small
$$\sum_{j=1:K} \log p(a_j\mid \{(q_i,e_i,a_i)\}_{i=1:K \land i\neq j},q_j;\theta).$$
\normalsize

\noindent We apply a similar hypothesis and use the one-shot performance $\sum_{i=1:K\land i\neq j} p(a_j, \mid (q_i,e_i,a_i),q_j;\theta) $ as the surrogate of $ p(a_j \mid \{(q_i,e_i,a_i)\}_{i=1:K \land i\neq j},q_j;\theta)$. We can then score a candidate combination by:

\small
$$\sum_{j=1:K}\sum_{i=1:K\land i\neq j} \log \sum_e p(a_j,e \mid (q_i,e_i,a_i),q_j;\theta).$$
\normalsize

\noindent Since summing over explanations is intractable, we approximate this sum using the single sample of $e$ to estimate the one-shot performance, leading to:

\small
\begin{equation}
\label{eq:pplscore}
\osppl =  \sum_{j=1:K}\sum_{i=1:K\land i\neq j} \log  p(e_j,a_j \mid (q_i,e_i,a_i),q_j;\theta).
\end{equation}
\normalsize



We can compute $\osppl$ for any $C$ by only computing all the pairwise probabilities, $p(e_j,a_j \mid (q_i,e_i,a_i),q_j;\theta)$, for $\forall e_i \in \hat{E}_i,e_j\in \hat{E}_j\forall i=1:K,j=1:K \land i\neq j  $, which is computationally feasible. Note that this metric does not require a development set.

\subsection{Ensemble of $\osacc$ and $\osppl$}
We have described the two proxy metrics using either the unlabeled set $V$ or the labeled few-show exemplars $T$. Our further analysis (which we will describe later in Section~\ref{sec:strategy}) shows the choice of the most effective metric is task-specific. We additionally propose a strategy, {\sc Ensemble} of the $\osppl$ and $\osacc$. Specifically, we first construct two sets of combinations that are preferred by these two proxy metrics individually, and then select the best one, from the union of these two sets, according to $\mathcal{O}$. %We note that this {\sc Ensemble} happens by unioning the candidate combination sets instead of summing up the scores of these two metrics which have distinct nature. \xy{I dont know how to describe, I mean one is acc one is pplx.}}\gd{I kinda get it, but I'm surprised that it's a union?}


\begin{table*}[t]
\begin{center}
\begin{sc}
\footnotesize
\begin{tabular}{lcccccccc}
\toprule
     & \multicolumn{2}{c}{GSM} & \multicolumn{2}{c}{ECQA} & \multicolumn{2}{c}{ESNLI} & \multicolumn{2}{c}{STRATEGYQA}\\
     Metrics & Max@8 & Max@16 & Max@8 & Max@16 & Max@8 & Max@16 & Max@8 & Max@16 \\
\midrule
Naive & 65.1 & 66.0 & 78.6 & 78.6 & 79.5 & 80.1 & 76.2 & 76.5 \\
\cmidrule{1-1}
$\osacc$ & \bf 66.4 & \bf 67.0 & 79.7 & 80.5 & \bf 80.4 & \bf 81.2 & 74.3 & 74.9\\
$\osppl$ & 65.7 & 65.9 & \bf 80.2 & \bf 80.6 & 75.8 & 76.5 & \bf 77.1 & \bf 77.4 \\
\bottomrule
\end{tabular}
\end{sc}
\caption{Oracle maximum accuracies achievable with 8 or 16 candidate combinations using different selection strategies. Using log likelihood-based or silver accuracy-based proxy metrics can find more promising candidate combinations than random candidates.}
\label{tab:comp_stg}
\vspace{-0.1in}
\end{center}
\end{table*}
