# Energy Constrained Geometric Diffusion Transformers

## [s1] Energy Constrained Geometric Diffusion Transformers



### [s2] Figure caption (what the figure must convey)

\looseness=-1 An illustration of the general idea behind \model which takes a whole dataset (or a batch) of instances as input and encodes them into hidden states through a diffusion process aimed at minimizing a regularized energy. This design allows feature propagation among arbitrary instance pairs at each layer with optimal inter-connecting structures for informed prediction on each instance.

### [s3] Method section

\section{Energy Constrained Geometric Diffusion Transformers}\label{sec:model}
\vspace{-4pt}



Consider a set of partially labeled instances $\{\mathbf x_i\}_{i=1}^N$, whose labeled portion is $\{(\mathbf x_j, y_j)\}_{j=1}^M$ (often $M \ll N$). In some cases there exist relational structures that connect
instances as a graph $\mathcal G = (\mathcal V, \mathcal E)$, where the node set $\mathcal V$ contains all the instances and the edge set $\mathcal E=\{e_{ij}\}$ consists of observed relations. Without loss of generality, the main body of this section does \emph{not} assume graph structures as input, but we will later discuss how to trivially incorporate them if they are available. 





    


\vspace{-4pt}

\subsection{Geometric Diffusion Model}
\vspace{-4pt}








The starting point of our model is a diffusion process that treats a dataset of instances as a whole and produces instance representations through information flows characterized by an anisotropic diffusion process, which is inspired by an analogy with heat diffusion on a Riemannian manifold~\citep{rosenberg1997laplacian}. We use a vector-valued function $\mathbf z_i(t): [0, \infty) \rightarrow \mathbb R^d$ to define an instance's state at time $t$ and location $i$. The anisotropic diffusion process describes the evolution of instance states (i.e., representations) via a PDE with boundary conditions~\citep{freidlin1993diffusion,medvedev2014nonlinear}:
\begin{equation}\label{eqn-diffuse}
    \frac{\partial \mathbf Z(t)}{\partial t} = \nabla^*\left(\mathbf S(\mathbf{Z}(t), t) \odot \nabla \mathbf Z(t)\right), ~~~ \mbox{s. t.} ~~ \mathbf Z(0) = [\mathbf x_i]_{i=1}^N, ~~ t\geq 0, %+ f(\mathbf z_u^{(0)}; W_F),
\end{equation}
where $\mathbf Z(t) = [\mathbf z_i(t)]_{i=1}^N \in \mathbb R^{N\times d}$, $\odot$ denotes the Hadamard product, and the function $\mathbf S(\mathbf Z(t), t): \mathbb R^{N\times d} \times [0, \infty) \rightarrow [0, 1]^{N\times N}$ defines the \emph{diffusivity} coefficient controlling the diffusion strength between any pair at time $t$. The diffusivity is specified to be dependent on instances' states.
The gradient operator $\nabla$ measures the difference between source and target states, i.e., $(\nabla \mathbf Z(t))_{ij} = \mathbf z_j(t) - \mathbf z_i(t)$, and the divergence operator $\nabla^*$ sums up information flows at a point, i.e., $(\nabla^*)_i = \sum_{j=1}^N \mathbf S_{ij}(\mathbf Z(t), t) \left(\nabla \mathbf Z(t)\right)_{ij}$. Note that both operators are defined over a discrete space consisting of $N$ locations. The physical implication of Eq.~\ref{eqn-diffuse} is that the temporal change of heat at location $i$ equals to
the heat flux that spatially enters into the point. %Notice that we do not assume ground-truth dependence is available or the diffusivity functions reflect the correct data dependence, and instead, we expect the diffusion process can propagate useful information for yielding informative representation/prediction, which can be achieved by learning with labeled data in the dataset.
Eq.~\ref{eqn-diffuse} can be explicitly written as
\begin{equation}\label{eqn-diffuse2}
    \frac{\partial \mathbf z_i(t)}{\partial t} = \sum_{j=1}^N \mathbf S_{ij}(\mathbf Z(t), t) (\mathbf z_j(t) - \mathbf z_i(t)).
\end{equation} 
Such a diffusion process can serve as an inductive bias that guides the model to use other instances' information at every layer for learning informative instance representations. 
We can use numerical methods to solve the continuous dynamics in Eq.~\ref{eqn-diffuse2}, e.g., the explicit Euler scheme involving finite differences with step size $\tau$, which after some re-arranging gives:
\begin{equation}\label{eqn-diffuse-iter}
    \mathbf z_i^{(k+1)} = \left (1 - \tau \sum_{j=1}^N \mathbf S_{ij}^{(k)} \right ) \mathbf z_i^{(k)} + \tau \sum_{j=1}^N \mathbf S_{ij}^{(k)} \mathbf z_j^{(k)}.
\end{equation}
The numerical iteration can stably converge for $\tau\in(0, 1)$. We can adopt the state after a finite number $K$ of propagation steps  and use it for final predictions, i.e., $\hat y_i = \mbox{MLP}(\mathbf z_i^{(K)})$.



\looseness=-1\textbf{\emph{Remark.}} The diffusivity coefficient in Eq.~\ref{eqn-diffuse} is a measure of the rate at which heat can spread over the space~\citep{rosenberg1997laplacian}. Particularly in Eq.~\ref{eqn-diffuse2}, $\mathbf S(\mathbf Z(t), t)$ determines how information flows over instances and the evolutionary direction of instance states. Much flexibility remains for its specification. For example, a basic choice is to fix $\mathbf S(\mathbf Z(t), t)$ as an identity matrix which constrains the feature propagation to self-loops and the model degrades to an MLP that treats all the instances independently. One could also specify $\mathbf S(\mathbf Z(t), t)$ as the observed graph structure if available in some scenarios. In such a case, however, the information flows are restricted by neighboring nodes in a graph. An ideal case could be to allow $\mathbf S(\mathbf Z(t), t)$ to have non-zero values for arbitrary $(i, j)$ and evolve with time, i.e., the instance states at each layer can efficiently and adaptively propagate to all the others. %\modify{This is exactly what we will adopt in this paper (see Section~\ref{sec:model}.3 and \ref{sec:inst} for details), contributing to superior flexibility and capacity of our diffusion model. We also compare the performance of using different $\mathbf S$'s in Section~\ref{sec:exp}.4.}










\vspace{-4pt}
\subsection{Diffusion Constrained by a Layer-wise Energy}
\vspace{-4pt}
As mentioned previously, the crux is how to define a proper diffusivity function to induce a desired diffusion process that can maximize the information utility and accord with some inherent consistency. Since we have no prior knowledge for the explicit form or the inner structure of $\mathbf S^{(k)}$, we consider the diffusivity as a time-dependent latent variable and introduce an \emph{energy function} that measures the presumed quality of instance states at a given step $k$:
\begin{equation}\label{eqn-energy}
    E(\mathbf Z, k; \delta) = \|\mathbf Z - \mathbf Z^{(k)}\|_{\mathcal F}^2 + \lambda\sum_{i,j} \delta(\|\mathbf z_i - \mathbf z_j\|_2^2),
\end{equation}
where $\delta:\mathbb R^+ \rightarrow \mathbb R$ is defined as a function that is \emph{non-decreasing} and \emph{concave} on a particular interval of our interest, and promotes robustness against large differences~\citep{RWLS-icml21} among any pair of instances. Eq.~\ref{eqn-energy} assigns each state in $\mathbb R^d$ with an energy scalar which can be leveraged to regularize the updated states (towards lower energy desired). The weight $\lambda$ trades two effects: 1) for each instance $i$, the states not far from the current one $\mathbf z_i^{(k)}$ have low energy; 2) for all instances, the smaller differences their states have, the lower energy is produced. 

\textbf{\emph{Remark.}} Eq.~\ref{eqn-energy} can essentially be seen as a robust version of the energy introduced by \cite{globallocal-2003}, inheriting the spirit of regularizing the global and local consistency of representations. %The `robust' 
``Robust" here particularly implies that the $\delta$ adds uncertainty to each pair of the instances and could \emph{implicitly} filter the information of noisy links (potentially reflected by proximity in the latent space). %The second term of Eq.~\ref{eqn-energy} also serves as a generalized version of the graph-based regularization~\cite{graphkernel} which has no uncertainty on edges, i.e., $\delta(x) = x$, and only sums up the penalty for linked nodes, i.e., $(i,j)\in \mathcal E$. In contrast, our model does not rely on input graphs and could uncover new structure.  %across spurious potential links.\footnote{We use `potential' here to emphasize that the pairwise interaction is allowed for any node pair in our model beyond the observed topology.} 


\textbf{Energy Constrained Diffusion.} The diffusion process describes the \emph{microscopic} behavior of instance states through evolution, while the energy function provides a \emph{macroscopic} view for quantifying the consistency. In general, we expect that the final states could yield a low energy, which suggests that the physical system arrives at a steady point wherein the yielded instance representations have absorbed enough global information under a certain guiding principle. 
Thereby, we unify two schools of thoughts into a new diffusive system where instance states would evolve towards producing lower energy, e.g., by finding a valid diffusivity function.
Formally, we aim to find a series of $\mathbf S^{(k)}$'s whose dynamics and constraints are given by 
\begin{equation}\label{eqn-diffuse-appx}
    \begin{split}
    &\mathbf z_i^{(k+1)} = \left (1 - \tau \sum_{j=1}^N \mathbf S_{ij}^{(k)} \right ) \mathbf z_i^{(k)} + \tau \sum_{j=1}^N \mathbf S_{ij}^{(k)} \mathbf z_j^{(k)} \\
    &\mbox{s. t.}~~\mathbf z_i^{(0)} = \mathbf x_i, \quad E(\mathbf Z^{(k+1)}, k; \delta) \leq E(\mathbf Z^{(k)}, k-1; \delta), \quad k\geq 1.
    \end{split}
\end{equation}
The formulation induces a new class of geometric flows on latent manifolds whose dynamics are \emph{implicitly} defined by optimizing
a time-varying energy function (see Fig.~\ref{fig:model} for an illustration). 

\vspace{-4pt}
\subsection{Tractability of Solving Diffusion Process with Energy Minimization}
\vspace{-4pt}

Unfortunately, Eq.~\ref{eqn-diffuse-appx} is hard to solve since we need to infer the value for a series of coupled $\mathbf S^{(k)}$'s that need to satisfy $K$ inequalities by the energy minimization constraint.
The key result of this paper is the following theorem that reveals the underlying connection between the geometric diffusion model and iterative minimization of the energy, which further suggests an explicit closed-form solution for $\mathbf S^{(k)}$ based on the current states $\mathbf Z^{(k)}$ that yields a rigorous decrease of the energy.
\begin{theorem}\label{thm-main}
    For any regularized energy defined by Eq.~\ref{eqn-energy} with a given $\lambda$, there exists $0<\tau<1$ such that the diffusion process of Eq.~\ref{eqn-diffuse-iter} with the diffusivity between pair $(i,j)$ at the $k$-th step given by
    \begin{equation}\label{eqn-optimal-diffuse}
        \mathbf{\hat S}_{ij}^{(k)} = \frac{\omega_{ij}^{(k)}}{\sum_{l=1}^N \omega_{il}^{(k)}}, \quad \omega_{ij}^{(k)} = \left. \frac{\partial \delta(z^2)}{\partial z^2} \right |_{z^2 = \|\mathbf z_i^{(k)} - \mathbf z_j^{(k)}\|_2^2},
    \end{equation}
    yields a descent step on the energy, i.e., $E(\mathbf Z^{(k+1)}, k; \delta) \leq E(\mathbf Z^{(k)}, k-1; \delta)$ for any $k\geq 1$.
\end{theorem}

Theorem~\ref{thm-main} suggests the existence for the optimal diffusivity in the form of a function over the $l_2$ distance between states at the current step, i.e., $\|\mathbf z_i^{(k)} - \mathbf z_j^{(k)}\|_2$. The result enables us to unfold the implicit process and compute $\mathbf S^{(k)}$ in a feed-forward way from the initial states. We thus arrive at a new family of neural model architectures with layer-wise computation specified by:
{\small
\vspace{-5pt}
\begin{center}
\fcolorbox{black}{gray!10}{\parbox{0.97\linewidth}{
\vspace{-5pt}
\begin{equation}\label{eqn-model}
    \begin{split}
        & \mbox{Diffusivity Inference:} \quad \mathbf {\hat S}_{ij}^{(k)} = \frac{f(\|\mathbf z_i^{(k)} - \mathbf z_j^{(k)}\|_2^2)}{\sum_{l=1}^N f(\|\mathbf z_i^{(k)} - \mathbf z_l^{(k)}\|_2^2)}, \quad 1 \leq i, j \leq N,\\
        & \mbox{State Updating:} \quad \mathbf z_i^{(k+1)} = \underbrace{\left (1 - \tau \sum_{j=1}^N \mathbf {\hat S}_{ij}^{(k)} \right ) \mathbf z_i^{(k)} }_{\mbox{state conservation}} + \underbrace{\tau \sum_{j=1}^N \mathbf {\hat S}_{ij}^{(k)} \mathbf z_j^{(k)} }_{\mbox{state propagation}}, \quad 1 \leq i \leq N.
    \end{split}
\end{equation}
\vspace{-10pt}
}
}
\end{center} }
\vspace{-5pt}
\textbf{\emph{Remark.}} The choice of function $f$ in above formulation is not arbitrary, but needs to be a non-negative and decreasing function of $z^2$, so that the associated $\delta$ in Eq.~\ref{eqn-energy} is guaranteed to be non-decreasing and concave w.r.t. $z^2$. Critically though, there remains much room for us to properly design the specific $f$, %(that is essentially connected to the regularized energy with particular $\delta$, given by the result of Theorem~\ref{thm-main}), 
so as to provide adequate capacity and scalability. Also, in our model presented by Eq.~\ref{eqn-model} we only have one hyper-parameter $\tau$ in practice, noting that the weight $\lambda$ in the regularized energy is implicitly determined through $\tau$ by Theorem \ref{thm-main}, which reduces the cost of hyper-parameter searching.


\vspace{-4pt}
