# Method

## [s1] Method



### [s2] Figure caption (what the figure must convey)

An illustration of our NC-FSCIL. $\vh_i$ is the intermediate feature from the backbone network $f$. $\hat{\vmu}_i$ is the normalized output feature after the projection layer $g$. $\hat{\rmW}_{\rm ETF}$ is the ETF classifier that contains prototypes of the whole label space and serves as a fixed target throughout the incremental training. $\gL$ denotes the dot-regression loss function. $f$ is frozen in the incremental sessions ($1\le t\le T$). A small memory of old-class features is widely adopted in prior studies such as \citet{cheraghian2021semantic}, \citet{chen2021incremental}, \citet{akyurek2021subspace}, and \citet{hersche2022constrained}.

### [s3] Method section

\section{Method}
\label{methods}
Neural collapse tells us an optimal geometric structure for classification problems where the last-layer features and classifier prototype of the same class are aligned, and those of different classes are {\color{red}\textbf{maximally separated}}. However, this structure will be broken in imperfect training conditions, such as imbalanced training data \citep{fang2021exploring,yang2022we}. As illustrated in Figure \ref{fig1} (a), training in an incremental fashion will also break the neural collapse optimality. Inspired by this perspective, what we should do for FSCIL is to keep the neural collapse inspired feature-classifier alignment as sound as possible. Concretely, we adopt a fixed classifier and a novel loss function as described in Section \ref{etf_classifier} and Section \ref{dr_loss}, respectively. We introduce our framework for FSCIL in Section \ref{framework}. Finally, in Section \ref{theoretical}, we conduct theoretical analysis to show how our method better holds the neural collapse optimality in an incremental fashion.





\subsection{ETF Classifier}
\label{etf_classifier}

Assume that the base session contains a label space of $K_0$ classes, each incremental session has $p$ classes, and we have $T$ incremental sessions in total. The whole label space of this FSCIL problem has $K_0+K'$ classes, where $K'=Tp$, \emph{i.e.,} we need to learn a model that can recognize samples from $K_0+K'$ classes. We denote a backbone network as $f$, and then we have $\vmu=f(\vx, \theta_{f})$, where $\vmu\in\R^{d}$ is the output feature of input $\vx$, and $\theta_f$ is the backbone network parameters. 

A popular choice in current studies learns $f$ and $\rmW^{(0)}$ using the base session data, where $\rmW^{(0)}\in\R^{d\times K_0}$ is the classifier prototypes for base classes. In incremental sessions $t>0$, $f$ is fixed as a feature extractor and only $\rmW^{(t)}\in\R^{d\times p}$ for novel classes is learnable. As shown in Figure~\ref{fig1} (a), one need to adjust $\{ \rmW^{(0)}, \cdots, \rmW^{(t)}\}$ via sophisticated loss or regularizer to ensure separation among these prototypes \citep{akyurek2021subspace,hersche2022constrained}. But it will inevitably introduce misalignment between the adjusted prototypes and the fixed features of old classes. It is an underlying reason for the catastrophic forgetting problem \citep{joseph2022energy}. 

Since neural collapse describes an optimal geometric structure of the last-layer feature and classifier, we pre-assign such an optimality by fixing a learnable classifier as the structure instructed by neural collapse. Following \citet{yang2022we}, we adopt an ETF classifier that initializes a classifier as a simplex ETF and fixes it during training. The difference lies in that we use it in an incremental fashion. Concretely, we randomly initialize classifier prototypes $\hat{\rmW}_{\rm ETF}\in\R^{d\times (K_0+K')}$ by Eq. (\ref{ETF_M}) for the whole label space, \emph{i.e.,} the union of classes in all session, $\cup_{i=0}^{T}\gC^{(i)}$. We have $K_0=|\gC^{(0)}|$ and $K'=\sum^T_{i=1}|\gC^{(i)}|=Tp$. Then any pair ($k_1,k_2$) of classifier prototypes in $\hat{\rmW}_{\rm ETF}$ satisfies:
\begin{equation}\label{k1k2}
	\hat{\mathbf{w}}^T_{k_1}\hat{{\rvw}}_{k_{2}}=\frac{K_0+K'}{K_0+K'-1}\delta_{k_1,k_2}-\frac{1}{K_0+K'-1},\ \ \forall k_1, k_2\in[1,K_0+K'],
\end{equation}
where $\hat{\rvw}_{k_1}$ and $\hat{\rvw}_{k_2}$ are two column vectors in $\hat{\rmW}_{\rm ETF}$. Our ETF classifier ensures that the prototypes of the whole label space have the maximal pair-wise separation. It serves as a fixed target along the incremental training to avoid conflict among sessions. We only need to learn a model whose output features are aligned with this pre-assigned structure. 





\subsection{Dot-Regression Loss}
\label{dr_loss}

The gradient of cross entropy (CE) loss with respect to the last-layer feature is composed of a \verb|pull| term that drives the feature into its classifier prototype of the same class, and a \verb|push| term that pushes it away from the prototypes of different classes. As pointed out by \citet{yang2022we}, when the classifier prototypes are fixed as an optimality, the \verb|pull| term is always accurate towards the solution, and we can drop the \verb|push| gradient that may be inaccurate. Accordingly, we adopt a novel loss named dot-regression (DR) loss that can be formulated as \citep{yang2022we}:
\begin{equation}\label{dr}
	\gL\left(\hat{\vmu}_i,\hat{\rmW}_{\rm ETF}\right)=\frac{1}{2}\left(\hat{\mathbf{w}}^T_{y_i}\hat{\vmu}_i - 1\right)^2,
\end{equation}
where $\hat{\vmu}_i$ is the normalized feature, \emph{i.e.,} $\hat{\vmu}_i={\vmu}_i/\|{\vmu}_i\|$, ${\vmu}_i=f(\vx_i, \theta_{f})$, $y_i$ is the label of input $\vx_i$, $\hat{\mathbf{w}}_{y_i}$ is the fixed prototype in $\hat{\rmW}_{\rm ETF}$ for class $y_i$, and we have $\| \hat{\mathbf{w}}_{y_i} \|=1$ by Eq. (\ref{k1k2}). The total loss is an average over a batch of input $\vx_i$. The gradient of Eq. (\ref{dr}) with respect to $\hat{\vmu}_i$ takes the form of: $\partial \gL / \partial \hat{\vmu}_i=-(1-\cos\angle(\hat{\vmu}_i, \hat{\mathbf{w}}_{y_i}))\hat{\mathbf{w}}_{y_i}$. It is shown that the gradient pulls feature $\hat{\vmu}_i$ towards the direction of $\hat{\mathbf{w}}_{y_i}$, which is a pre-assigned target prototype. Finally, the converged features will be aligned with $\hat{\rmW}_{\rm ETF}$, and thus the geometric structure instructed by neural collapse is attained. The theoretical advantage of the DR loss has been proved in \citet{yang2022we}. In experiments, we will compare the DR loss with the CE loss to show its effectiveness in FSCIL. 





\subsection{NC-FSCIL}
\label{framework}








Based on the ETF classifier and the DR loss, we now introduce our neural collapse inspired framework for few-shot class-incremental learning (NC-FSCIL). As shown in Figure~\ref{fig2}, our model is composed of two components, a backbone network $f$ and a projection layer $g$. The backbone network $f$ takes the training data $\vx_i$ as input, and outputs an intermediate feature $\vh_i$. The projection layer $g$ can be a linear transformation or an MLP block following \citet{hersche2022constrained,peng2022few}. It projects the intermediate feature $\vh_i$ into $\vmu_i$. Finally, we perform an $\ell_2$ normalization on $\vmu_i$ to get the output feature $\hat{\vmu}_i$, \emph{i.e.,}
\begin{equation}
	\label{muhat}
	\hat{\vmu}_i={\vmu}_i/\|{\vmu}_i\|,\quad \vmu_i=g(\vh_i, \theta_{g}),\quad \vh_i=f(\vx_i, \theta_{f}),
\end{equation}
where $\theta_f$ and $\theta_g$ denote the parameters of the backbone network and the projection layer, respectively. We use the normalized output feature $\hat{\vmu}_i$ to compute error signal by Eq. (\ref{dr}).

In the base session $t=0$, we jointly train both $f$ and $g$ using the base session data. The empirical risk to minimize in the base session can be formulated as:
\begin{align}
	\min_{\theta_f, \theta_g}\quad &\frac{1}{|\gD^{(0)}|}\sum_{(\vx_i,y_i)\in\gD^{(0)}}\gL\left(\hat{\vmu}_i,\hat{\rmW}_{\rm ETF}\right),
\end{align}
where $\hat{\rmW}_{\rm ETF}$ is the pre-assigned ETF classifier as introduced in Section \ref{etf_classifier}, $\gL$ is the DR loss as introduced in Section \ref{dr_loss}, and $\hat{\vmu}_i$ is a function of $f$ and $g$ as shown in Eq. (\ref{muhat}). 


In each incremental session $1\le t\le T$, we fix the backbone network $f$ as a feature extractor, and only finetune the projection layer $g$. As a widely adopted practice in FSCIL studies, a small memory of samples or features of old classes can be retained to relieve the overfitting on novel classes \citep{cheraghian2021semantic,chen2021incremental,akyurek2021subspace,hersche2022constrained}. Following \citet{hersche2022constrained}, we only keep a memory $\gM^{(t)}$ of the mean intermediate feature $\vh_c$ for each old class $c$. Concretely, we have, 
\begin{equation}
	\gM^{(t)}=\{\vh_c| c\in \cup_{j=0}^{t-1}\gC^{(j)}\},\quad  \vh_c = {\rm Avg}_i \{ f(\vx_i, \theta_{f}) | y_i = c\},\quad 1\le t\le T,
\end{equation}
where $f$ has been fixed after the base session. Then we use $\gD^{(t)}$ as the input of $f$, and $\gM^{(t)}$ as the input of $g$ to finetune the projection layer $g$. The empirical risk to minimize in incremental sessions can be formulated as:
\begin{align}
	\min_{\theta_g}\quad &\frac{1}{|\gD^{(t)}|+|\gM^{(t)}|}\left(\sum_{(\vx_i,y_i)\in\gD^{(t)}}\gL\left(\hat{\vmu}_i,\hat{\rmW}_{\rm ETF}\right) + \sum_{(\vh_c,y_c)\in\gM^{(t)}}\gL\left(\hat{\vmu}_c,\hat{\rmW}_{\rm ETF}\right) \right),
\end{align}
where $\hat{\vmu}_i,$ and $\hat{\vmu}_c$ are the output features of $\vx_i$ and $\vh_c$, respectively, $|\gD^{(t)}|$ is the number of training samples in session $t$, and we have $|\gM^{(t)}|=\sum^{t-1}_{j=0}|\gC^{(j)}|$. \textbf{Thanks to our pre-assigned alignment, we do not rely on any regularizer in our training}.


In the evaluation of session $t$, we predict an input $\vx$ based on the inner product between its output feature $\hat{\vmu}$ and the ETF classifier prototypes:
$\argmax_k\langle\hat{\vmu}, \hat{\rvw}_k\rangle,\ \forall 1\le k \le K_0+K'.$










\subsection{Theoretical Supports}
\label{theoretical}
We perform our theoretical work based on a simplified model that drops the backbone network and only keeps the last-layer features and classifier prototypes as independent optimization variables. This simplification has been widely adopted in prior studies to facilitate analysis \citep{graf2021dissecting,fang2021exploring,zhu2021geometric}. We investigate the neural collapse optimality of an incremental problem of $T$ sessions with our ETF classifier. Concretely, we consider the following problem,
\begin{align}
	\label{obj}
	\min_{\rmM^{(t)}}\quad & \frac{1}{N^{(t)}}\sum^{K^{(t)}}_{k=1}\sum^{n_k}_{i=1} \gL\left(\rvm^{(t)}_{k,i},\hat{\rmW}_{\rm ETF}\right), \ 0\le t \le T, \\
	s.t. \quad & \| \rvm^{(t)}_{k,i} \|^2 \le 1, \quad \forall 1\le k \le K^{(t)},\ 1\le i \le n_k, \notag
\end{align}
where $\rvm^{(t)}_{k,i}\in\R^d$ denotes a feature variable that belongs to the $i$-th sample of class $k$ in session $t$, $n_k$ is number of samples in class $k$, $K^{(t)}$ is number of classes in session $t$, $N^{(t)}$ is the number of samples in session $t$, \emph{i.e.,} $N^{(t)}=\sum_{k=1}^{K^{(t)}}n_k$, and $\rmM^{(t)}\in\R^{d\times N^{(t)}}$ denotes a collection of $\vm^{(t)}_{k,i}$. $\hat{\rmW}_{\rm ETF}\in\R^{d\times K}$ refers to the ETF classifier for the whole label space as introduced in Section \ref{etf_classifier}, and we have $K=\sum_{t=0}^TK^{(t)}$. $\gL$ can be both the cross entropy and the dot regression loss functions. %Then we have the following result.
\begin{theorem}
	\label{theorem}
Let $\hat{\rmM}^{(t)}$ denote the global minimizer of Eq. (\ref{obj}) by optimizing the model incrementally from $t=0$, and we have $\hat{\rmM}=[\hat{\rmM}^{(0)}, \cdots, \hat{\rmM}^{(T)}]\in\R^{d\times \sum_{t=0}^T N^{(t)}}$. When $\gL$ in Eq. (\ref{obj}) is CE or DR loss, for any column vector $\hat{\rvm}_{k,i}$ in $\hat{\rmM}$ whose class label is $k$, we have:
\begin{equation}
	\label{theorem_eq}
	\|\hat{\rvm}_{k,i}\|=1,\ \ \hat{\rvm}^T_{k,i}\hat{\rvw}_{k'}=\frac{K}{K-1}\delta_{k,k'}-\frac{1}{K-1},\ \ \forall k, k'\in[1,K],\ 1\le i \le n_k,
\end{equation}
where $K=\sum_{t=0}^TK^{(t)}$ denotes the total number of classes of the whole label space, $\delta_{k,k'}=1$ when $k=k'$ and 0 otherwise, and $\hat{\rvw}_{k'}$ is the prototype of class $k'$ in $\hat{\rmW}_{\rm ETF}$. 
\end{theorem}
The proof of Theorem \ref{theorem} can be found in Appendix \ref{proof}. Eq. (\ref{theorem_eq}) indicates that the global minimizer $\hat{\rmM}$ of Eq. (\ref{obj}) satisfies the neural collapse condition, \emph{i.e.,} features of the same class collapse into a single vertex, and the vertices of all classes are aligned with $\hat{\rmW}_{\rm ETF}$ as a simplex ETF. It is shown that the feature space is equally separated by prototypes of all classes. More importantly, in problem Eq. (\ref{obj}), the number of classes $K^{(t)}$ among $T+1$ sessions and the number of samples $n_k$ among $K$ classes can be imbalanced, which corresponds to the challenging demand of FSCIL.
