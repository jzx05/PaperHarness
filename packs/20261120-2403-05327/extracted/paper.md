# Proposed Method

## [s1] Proposed Method



### [s2] Figure caption (what the figure must convey)

The reverse process with detailed denoising block for scene flow estimation. The denoising block takes the current noisy input $\mathbf{V}_t$, the source point cloud $\mathbf{P}_\mathrm{source}$, and the target point cloud $\mathbf{P}_\mathrm{target}$ as input. The output $\hat{\mathbf{V}}_\mathrm{pred}$ is the denoised scene flow prediction. Shared weights for the feature extraction are indicated in the same color.

### [s3] Method section

\section{Proposed Method}
\subsection{Preliminaries}
\label{sec: preliminaries}
\paragraph{Scene Flow Estimation.}
Given a source point cloud $\mathbf{P}_\mathrm{source} \in \mathbb{R}^{N_1 \times 3}$ and a target point cloud $\mathbf{P}_\mathrm{target} \in \mathbb{R}^{N_2 \times 3}$, where $N_1$ and $N_2$ are the number of points in the source and the target point cloud respectively, the objective is to estimate a scene flow vector field $\mathbf{V} \in \mathbb{R}^{N_1 \times 3}$ that maps each source point to the correct position in the target point cloud.

\paragraph{Diffusion Models.}
Inspired by non-equilibrium thermodynamics, diffusion models~\cite{ho2020denoising, song2021denoising} are a class of latent variable ($x_1, ..., x_T$) models of the form 
$p_{\theta}(x_{0}) = \int p_{\theta}(x_{0:T}) d x_{1:T}$, 
where the latent variables are of the same dimensionality as the input data $x_0$ (any dimensionality). 
The joint distribution $p_{\theta}(x_{0:T})$ is also called the \textit{reverse process}
\begin{equation} \label{eq: reverse}
\begin{array}{cc}
    p_{\theta}(x_{0:T}) = p(x_T)\prod_{t=1}^{T} p_{\theta}(x_{t-1}|x_{t}), & p_{\theta}(x_{t-1}|x_{t}) = \mathcal{N}(x_{t-1};\mu_\theta(x_t,t),\Sigma_\theta(x_t,t))
    . 
\end{array}
\end{equation}
The approximate posterior $q(x_{1:T}|x_{0})$ is called the \textit{forward process}, which is fixed to a Markov chain that gradually adds noise according to a predefined noise scheduler $\beta_{1:T}$
\begin{equation} \label{eq: diffusion}
\begin{array}{cc}
    q(x_{1:T}|x_{0}) = \prod_{t=1}^{T} q(x_{t}|x_{t-1}), & q(x_{t}|x_{t-1}) = \mathcal{N}(x_{t};\sqrt{1-\beta_{t}}x_{t-1},\beta_{t}\mathbf{I}).
\end{array}
\end{equation}
The training is performed by minimizing a variational bound on the negative log-likelihood 
\begin{equation} \label{eq: elbo}
\begin{split}
    \mathbb{E}_{q}[-\log p_\theta(x_{0})] &\leq \mathbb{E}_{q}[-\log \tfrac{p_\theta(x_{0:T})}{q(x_{1:T}|x_0)}] \\
    &= \mathbb{E}_{q}[D_\mathrm{KL}(q(x_{T}|x_{0})\|p(x_{T})) \\
    &+ \textstyle\sum_{t>1}D_{\mathrm{KL}}(q(x_{t-1}|x_{t}, x_{0})\|p_\theta(x_{t-1}|x_{t})) - \log p_\theta(x_0|x_1)],
\end{split}
\end{equation}
where $D_\mathrm{KL}$ denotes the Kullback–Leibler divergence.

\subsection{Scene Flow Estimation as Diffusion Process}
\label{sec: method}
We formulate the scene flow estimation task as a conditional diffusion process that is illustrated in Figure~\ref{Diffusion}. 
The \textit{forward process} starts from the ground truth scene flow vector field $\mathbf{V}_0$ and ends at pure Gaussian noise $\mathbf{V}_T$ by gradually adding Gaussian noise to the input data as in Eq.~\eqref{eq: diffusion}. 
Given that $\beta_t$ is small, $q(\mathbf{V}_{t}|\mathbf{V}_{t-1})$ in Eq.~\eqref{eq: diffusion} has a closed form~\cite{ho2020denoising}
\begin{equation}
    q(\mathbf{V}_{t}|\mathbf{V}_{0}) = \mathcal{N}(\mathbf{V}_{t};\sqrt{\bar{\alpha}_{t}}\mathbf{V}_{0},(1-\bar{\alpha}_{t})\mathbf{I}),
\end{equation}
where $\bar{\alpha}_{t}:=\prod_{s=1}^{t}(1-\beta_s)$.
The \textit{reverse process} predicts the ground truth $\mathbf{V}_{0}$ from the noisy input $\mathbf{V}_{t}$ conditioned on both the source point cloud $\mathbf{P}_\mathrm{source}$ and the target point cloud $\mathbf{P}_\mathrm{target}$, 
\begin{equation} \label{eq: reverse diffsf}
    p_\theta(\mathbf{V}_{t-1}|\mathbf{V}_{t}, \mathbf{P}_\mathrm{source}, \mathbf{P}_\mathrm{target}) = \mathcal{N}(\mathbf{V}_{t-1};\mu_\theta(\mathbf{V}_t, \mathbf{P}_\mathrm{source}, \mathbf{P}_\mathrm{target}),\textbf{I}).
\end{equation}
The forward process posterior is tractable when conditioned on $\mathbf{V}_{0}$,
\begin{equation} \label{eq: forward posterior}
    q(\mathbf{V}_{t-1}|\mathbf{V}_{t},\mathbf{V}_{0}) = \mathcal{N}(\mathbf{v}_{t-1};\tilde{\mu}_{t}(\mathbf{V}_{t},\mathbf{V}_{0}),\tilde{\beta}_{t}\mathbf{I}),
\end{equation}
where $\tilde{\mu}_{t}(\mathbf{V}_{t},\mathbf{V}_{0}) := \tfrac{\sqrt{\bar{\alpha}_{t-1}}\beta_{t}}{1-\bar{\alpha}_{t}}\mathbf{V}_{0}+\tfrac{\sqrt{\alpha_{t}}(1-\bar{\alpha}_{t-1})}{1-\bar{\alpha}_{t}}\mathbf{V}_{t}$, and $\tilde{\beta}_{t} := \tfrac{1-\bar{\alpha}_{t-1}}{1-\bar{\alpha}_{t}}\beta_{t}$. 
Minimizing the variational bound in Eq.~\eqref{eq: elbo} breaks down to minimizing the difference between $\tilde{\mu}_{t}(\mathbf{V}_{t},\mathbf{V}_{0})$ and $\mu_\theta(\mathbf{V}_t, \mathbf{P}_\mathrm{source}, \mathbf{P}_\mathrm{target})$. Since $\mathbf{V}_t$ is constructed from $\mathbf{V}_0$ by a predefined fixed noise scheduler $\beta_{1:T}$, the training objective is further equivalent to learning $\mathbf{V}_{0}$ by a neural network $f_\theta(\mathbf{V}_t, \mathbf{P}_\mathrm{source}, \mathbf{P}_\mathrm{target})$. The training loss can be written as 
\begin{equation} \label{eq: diffusion objective}
    \mathcal{L} = \|f_\theta(\mathbf{V}_t, \mathbf{P}_\mathrm{source}, \mathbf{P}_\mathrm{target}) - \mathbf{V}_0\|,
\end{equation}
where the neural network $f_\theta(\mathbf{V}_t, \mathbf{P}_\mathrm{source}, \mathbf{P}_\mathrm{target})$ takes the current noisy input $\mathbf{V}_t$, the source point cloud $\mathbf{P}_\mathrm{source}$, and the target point cloud $\mathbf{P}_\mathrm{target}$ as input and output $\hat{\mathbf{V}}_\mathrm{pred}$, which is an prediction of $\mathbf{V}_{0}$. The detailed architecture of $f_\theta$ is presented in section~\ref{sec: architecture}. 
The reverse process in Eq.~\eqref{eq: reverse diffsf} can be rewritten by replacing $\mu_{\theta}$ with $f_{\theta}$ as
\begin{equation} \label{eq: reverse process}
    p_\theta(\mathbf{V}_{t-1}|\mathbf{V}_t, \mathbf{P}_\mathrm{source}, \mathbf{P}_\mathrm{target}) = \mathcal{N}(\mathbf{V}_{t-1};\tilde{\mu}_{t}(\mathbf{V}_{t},f_\theta(\mathbf{V}_t, \mathbf{P}_\mathrm{source}, \mathbf{P}_\mathrm{target})),\textbf{I}).
\end{equation}

During \textit{inference}, starting from randomly sampled Gaussian noise $\mathbf{V}_T$, $\mathbf{V}_0$ is reconstructed with the model $f_\theta$ according to the reverse process in Eq.~\eqref{eq: reverse process}. 
The detailed training and sampling algorithms are given in Algorithm \ref{algo:training} and Algorithm \ref{algo:sampling}.

\noindent
\begin{minipage}{0.5\linewidth}
\begin{algorithm}[H]
  \caption{Training}
  \label{algo:training}
  \scriptsize
  \SetAlgoNlRelativeSize{-1}
  \Repeat{converged}{
    $\mathbf{V}_0 \sim q(\mathbf{V}_0)$, $\mathbf{\epsilon} \sim \mathcal{N}(\mathbf{0}, \mathbf{I})$\;
    $t \sim \text{Uniform}(\{1,...,T\})$\;
    $\mathbf{V}_t = \sqrt{\Bar{\alpha}_t}\mathbf{V}_0 + \sqrt{1-\Bar{\alpha}_t}\mathbf{\epsilon}$\;
    estimate $\hat{\mathbf{V}}_\mathrm{pred} = f_\theta(\mathbf{V}_t, \mathbf{P}_\mathrm{source}, \mathbf{P}_\mathrm{target})$\;
    optimize loss: $\mathcal{L}_t = \text{loss}(\hat{\mathbf{V}}_\mathrm{pred}, \mathbf{V}_0)$\;
  }
\end{algorithm}
\end{minipage}
\begin{minipage}{0.5\linewidth}
\begin{algorithm}[H]
  \caption{Sampling}
  \label{algo:sampling}
  \scriptsize
  \SetAlgoNlRelativeSize{-1}
  $\mathbf{V}_T \sim \mathcal{N}(\textbf{0},\textbf{I})$\;
  \For{$t = T, ..., 1$}{
    estimate $\hat{\mathbf{V}}_\mathrm{pred} = f_\theta(\mathbf{V}_t, \mathbf{P}_\mathrm{source}, \mathbf{P}_\mathrm{target})$\;
    if $t>1$: $\textbf{z} \sim \mathcal{N}(\textbf{0}, \textbf{I})$\;
    else: $\textbf{z} = \textbf{0}$\;
    $\mathbf{V}_{t-1} =  \Tilde{\mu}_{t}(\mathbf{V}_t,\hat{\mathbf{V}}_\mathrm{pred}) + \textbf{z}$\;
  }
  \Return{$\mathbf{V}_0$}\;
\end{algorithm}
\end{minipage}

\subsection{Architecture}
\label{sec: architecture}
To train the diffusion process with Eq.~\eqref{eq: diffusion objective}, we need to design the neural network to predict $\mathbf{V}_0$, i.e. the ground truth scene flow vector field. 
The reverse process with the detailed architecture of $\hat{\mathbf{V}}_{\mathrm{pred}}=f_\theta(\mathbf{V}_t, \mathbf{P}_\mathrm{source}, \mathbf{P}_\mathrm{target})$ is given in Figure~\ref{Framework}. 
We take the state-of-the-art method GMSF~\cite{zhang2024gmsf} as our baseline. 
All the building blocks, Feature Extraction, Local-Global-Cross Transformer, and Global Correlation are the same as in GMSF~\cite{zhang2024gmsf}. 
We modify the model architecture of GMSF following the recent work~\cite{puy2020flot, gu2022rcp, kittenplon2021flowstep3d} of scene flow estimation by adding an initial estimation before the final prediction. 
More specifically, the source point cloud $\mathbf{P}_\mathrm{source} \in \mathbb{R}^{N_{1} \times 3}$ is first warped with $\mathbf{V}_{t} \in \mathbb{R}^{N_{1} \times 3}$. 
The warped source point cloud and the target point cloud are sent to the Feature Extraction block to expand the three-dimensional coordinate into higher-dimensional features for each point. 
Based on the similarities between point pairs in the warped source and the target point cloud, a Global Correlation is applied to compute an initial estimation $\hat{\mathbf{V}}_{\mathrm{init}} \in \mathbb{R}^{N_{1} \times 3}$. 
We then warp the source point cloud $\mathbf{P}_\mathrm{source} \in \mathbb{R}^{N_{1} \times 3}$ with the initial estimation $\hat{\mathbf{V}}_{\mathrm{init}} \in \mathbb{R}^{N_{1} \times 3}$. The same Feature Extraction block is applied on both the warped source point cloud and the target point cloud, but with different weights than the previous block. 
A Local-Global-Cross Transformer is then applied to the higher-dimensional features to get a more robust and reliable feature representation for each point. 
The output features are then sent into the Global Correlation block to get the final prediction $\hat{\mathbf{V}}_{\mathrm{pred}} \in \mathbb{R}^{N_{1} \times 3}$. 
The detailed architecture of Feature Extraction, Local-Global-Cross Transformer, and Global Correlation is given in the following paragraphs using the same notation as GMSF~\cite{zhang2024gmsf}.



\paragraph{Feature Extraction} The three-dimensional coordinate for each point is first projected into a higher feature dimension $\mathbf{x}_{i}^h \in \mathbb{R}^{1 \times d}$ by the off-the-shelf feature extraction backbone DGCNN~\cite{wang2019dynamic}. Each layer of the network can be written as
\begin{equation}
    \mathbf{x}_{i}^h = \max_{\mathbf{x}_{j} \in \mathcal{N}(i)} h(\mathbf{x}_i, \mathbf{x}_{j}-\mathbf{x}_{i}),
\end{equation}
where $i$ and $j$ denote the index of a single point in the point cloud. 
$\mathbf{x}_{j} \in \mathcal{N}(i)$ denotes the neighboring points of point $\mathbf{x}_{i}$ found by a $k$-nearest-neighbor (KNN) algorithm. The number of $k$ is set to 16. 
The point feature $\mathbf{x}_{i}$ and the edge feature $\mathbf{x}_{j}-\mathbf{x}_{i}$ are first concatenated together along the feature dimension and then passed through a neural network $h$. 
$h$ consists of a sequence of linear layer, batch normalization, and leaky ReLU layer. 
The output feature dimension $d$ is set to 128. 
The maximum value of the $k$ nearest neighbors is taken as the output. Multiple layers are stacked together to get the final feature representation $\mathbf{x}_{i}^h$. 

\paragraph{Local-Global-Cross Transformer} takes the output high-dimensional features $\mathbf{x}_{i}^{h} \in \mathbb{R}^{1 \times d}$ as input to learn more robust and reliable feature representations, 
\begin{equation} \label{eq: local transformer}
    \mathbf{x}_{i}^l = \textstyle\sum_{\mathbf{x}_j \in \mathcal{N}(i)}\gamma(\varphi_l(\mathbf{x}_i^h)-\psi_l(\mathbf{x}_j^h)+\delta) \odot (\alpha_l(\mathbf{x}_j^h)+\delta),
\end{equation}
\begin{equation} \label{eq: global transformer}
    \mathbf{x}_i^g = \textstyle\sum_{\mathbf{x}_j \in \mathcal{X}_1}\langle\varphi_g(\mathbf{x}_i^l), \psi_g(\mathbf{x}_j^l)\rangle \alpha_g(\mathbf{x}_j^l),
\end{equation}
\begin{equation} \label{eq: cross transformer}
    \mathbf{x}_{i}^c = \textstyle\sum_{\mathbf{x}_j \in \mathcal{X}_2}\langle\varphi_c(\mathbf{x}_i^g), \psi_c(\mathbf{x}_j^g)\rangle \alpha_c(\mathbf{x}_j^g),
\end{equation}
where local, global, and cross transformers are given in Eq.~\eqref{eq: local transformer}~\eqref{eq: global transformer}~\eqref{eq: cross transformer} respectively. 
$\varphi$, $\psi$, and $\alpha$ denote linear layers to generate the query, key, and value. 
The indices $\cdot_l$, $\cdot_g$, and $\cdot_c$ indicate local transformer, global transformer, and cross transformer, respectively. 
For the local transformer, 
$\gamma$ is a sequence of linear layer, ReLU, linear layer, and softmax. 
$\delta$ is the relative positional embedding that gives the information of the 3D coordinate distance between $\mathbf{x}_{i}$ and $\mathbf{x}_{j}$. 
$\odot$ denotes element-wise multiplication. 
The output $\mathbf{x}_{i}^{l}$ is further processed by a linear layer and a residual connection from the input before being sent to the global transformer. 
For the global and cross transformer, 
$\mathcal{X}_1 = \mathbf{P}_\mathrm{source} + (\mathbf{V}_{t}$ or $\hat{\mathbf{V}}_\mathrm{init}) \in \mathbb{R}^{N_{1} \times 3}$ and $\mathcal{X}_2 = \mathbf{P}_\mathrm{target} \in \mathbb{R}^{N_{2} \times 3}$ represent the warped source point cloud and the target point cloud, respectively. 
$\langle , \rangle$ denotes the scalar product. 
The output of the global and cross transformer is further processed by a linear layer, a layer normalization, and a residual connection from the input. 
A feedforward network with a multilayer perceptron and layer normalization is applied to the output of the cross transformer to aggregate information. 
To acquire more robust feature representations, the global-cross transformers are stacked and repeated multiple times ($14$ times in our experiment). 
For simplicity, we only give the equations for learning the features of $\mathcal{X}_1$. The features of $\mathcal{X}_2$ are computed by the same procedure. 
The output point features $\mathbf{x}_{i}^c$ and $\mathbf{x}_{j}^c$ for each point cloud are stacked together to form feature matrices $\mathbf{F}_1 \in \mathbb{R}^{N_{1} \times d}$ and $\mathbf{F}_2 \in \mathbb{R}^{N_{2} \times d}$. 

\paragraph{Global Correlation} predicts the scene flow vector solely based on two feature similarity matrices, cross feature similarity matrix $\mathbf{M}_\mathrm{cross} \in \mathbb{R}^{N_1 \times N_2}$ and self feature similarity matrix $\mathbf{M}_\mathrm{self} \in \mathbb{R}^{N_1 \times N_1}$. 
\begin{equation}
    \mathbf{M}_\mathrm{cross} = \text{softmax}(\mathbf{F}_1\mathbf{F}_2^T/ \sqrt{d}),% \in \mathbb{R}^{N_1 \times N_2},
\end{equation}
\begin{equation}
    \mathbf{M}_\mathrm{self} = \text{softmax}(W_q(\mathbf{F}_1)W_k(\mathbf{F}_1)^T/ \sqrt{d}),% \in \mathbb{R}^{N_1 \times N_1},
\end{equation}
where $W_q$ and $W_k$ are linear projections. 
$d$ is the feature dimensions. The softmax is taken over the second dimension of the matrices. 
The cross feature similarity matrix $\mathbf{M}_\mathrm{cross}\in \mathbb{R}^{N_1 \times N_2}$ encodes the feature similarities between all the points in the source point cloud $\mathbf{P}_\mathrm{source}$ and all the points in the target point cloud $\mathbf{P}_\mathrm{target}$. 
The self feature similarity matrix $\mathbf{M}_\mathrm{self}\in \mathbb{R}^{N_1 \times N_1}$ encodes the feature similarities between all points in the source point cloud $\mathbf{P}_\mathrm{source}$. 
The global correlation is performed by a matching process guided by the cross feature similarity matrix followed by a smoothing procedure guided by the self feature similarity matrix
\begin{equation}
   \hat{\mathbf{V}} = \mathbf{M}_\mathrm{self} (\mathbf{M}_\mathrm{cross} \mathbf{P}_\mathrm{target} - \mathbf{P}_\mathrm{source}).
\end{equation}
We follow GMSF~\cite{zhang2024gmsf} and employ a robust loss defined as
\begin{equation}
    \mathcal{L} = \textstyle\sum_{i}(\lVert\hat{\mathbf{V}}_{\mathrm{pred}}(i)-\mathbf{V}_{\mathrm{gt}}(i)\rVert_1+\epsilon)^q,
\end{equation}
where 
$\hat{\mathbf{V}}_{\mathrm{pred}}$ is the output prediction of the neural network, i.e. $f_\theta(\mathbf{V}_t, \mathbf{P}_\mathrm{source}, \mathbf{P}_\mathrm{target})$ in Eq.~\eqref{eq: diffusion objective}. 
$\mathbf{V}_{\mathrm{gt}}$ denotes the ground truth scene flow vector field i.e. $\mathbf{V}_0$ in Eq.~\eqref{eq: diffusion objective}. $i$ is the index of the points. $\epsilon$ is set to 0.01 and $q$ is set to 0.4.
