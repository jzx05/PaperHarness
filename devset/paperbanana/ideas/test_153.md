# 4 Method

## Figure caption (what the figure must convey)

Figure 1: Overview of our method and its differences from standard FFT and rFFT implementations. The green section depicts the Butterfly Operation Diagram using a 16-point FFT (16-FFT) as an example. The orange section illustrates the storage formats of different FFT implementations, shown on an 8-point FFT (8-FFT). Two representative butterfly computation paths in the 16-FFT are highlighted in red, and expanded into: (i) the blue section showing Complex-to-Complex FFT and IFFT operations, and (ii) the red section showing Float-to-Float FFT and IFFT operations—both derived from the red paths in the 16-FFT diagram. This figure summarizes the key computational flows and memory layouts addressed by our in-place real-domain FFT design.

## Method section

# 4 Method

# 4.1 In-place FFT with Real-valued Input

While the Cooley–Tukey algorithm enables efficient in-place computation of the Fast Fourier Transform (FFT), it operates inherently in the complex domain. However, in modern neural networks, the vast majority of model parameters are real-valued. Transitioning between real and complex representations introduces unnecessary memory overhead, especially in memory-constrained training settings. To address this issue, we propose new strategies to reduce the memory footprint of Fourier-based transformations at the layer level.

Conjugate Symmetry in Cooley–Tukey Sub-FFTs. The Cooley–Tukey algorithm recursively decomposes a length- $N$ FFT into smaller FFTs. If the original input sequence $\boldsymbol { x } \in \mathbb { R } ^ { N }$ is real-valued, then each recursively computed sub-FFT also receives a real-valued input (or a linear combination of real values). Since the FFT is a linear operation and conjugate symmetry is preserved under linear combinations, each sub-FFT applied to real-valued data also satisfies the conjugate symmetry property:

$$
y _ { r - k } = { \overline { { y _ { k } } } } , \quad { \mathrm { f o r ~ a l l ~ } } k = 1 , \ldots , \left\lfloor { \frac { r } { 2 } } \right\rfloor ,
$$

where $y$ denotes the output of a size- $_ r$ FFT block. Thus, conjugate symmetry is preserved at every level of the Cooley–Tukey decomposition. This property enables memory-efficient computation in real-input FFTs throughout the recursive stages.

Squeeze $N + 2$ into $N$ . Although the rFFT reduces memory usage of complex-valued FFT by exploiting conjugate symmetry, it stores $N / 2 + 1$ complex numbers in the memory space of $N + 2$ real numbers, which is different from the the original real-valued input of length $N$ . This result does not allow for true in-place computation within the original real-valued buffer. We further analyze the structure of the sub-FFTs in the Cooley–Tukey decomposition. For any $r$ -point FFT of real-valued input, the output satisfies:

$$
y _ { 0 } , y _ { r / 2 } \in \mathbb { R } , \quad \mathrm { a n d } \quad y _ { k } = \overline { { y _ { r - k } } } , \mathrm { f o r } k = 1 , \dots , r / 2 - 1 .
$$

This implies that only the real parts of $y _ { 0 }$ and $y _ { r / 2 }$ need to be stored. For remaining $r - 2$ complex values, we only store the real and imaginary parts of $y _ { 1 } , \ldots , y _ { r / 2 - 1 }$ , and the rest can be reconstructed via conjugation. As a result, we successfully reduce the memory space of $N + 2$ real values to the size of $N$ real values.

Memory Layout Design. Based on aforementioned observation, we propose a data layout design where each complex coefficient $y _ { k }$ $( 1 \leq k < r / 2 )$ stores its real part at index $k$ and stores its imaginary part at the conjugate-symmetric index $r - k$ . In this way, the entire frequency-domain representation fits into a real-valued buffer of size $r$ , without requiring any complex-valued memory. The special cases $y _ { 0 }$ and $y _ { r / 2 }$ , which are always real, each occupy a single real-valued slot. The “Storage Format of Different FFTs” in Fig.1 illustrates our layout design in comparison to standard FFT and rFFT formats.

Proposition 1. In the Cooley–Tukey FFT algorithm on real-valued input, at each stage of the recursive decomposition, every conjugate-symmetric pair and its butterfly counterparts form a symmetric fourelement group. This structural symmetry ensures that the butterfly operations preserve conjugate symmetry and can be performed entirely in-place.

Proof. Consider two conjugate-symmetric outputs $x ( a _ { 1 } )$ and $x ( b _ { 1 } )$ from an $m$ -point FFT stage, where their indices are given by

$$
\begin{array} { r } { a _ { 1 } = 2 k m + \frac { m } { 2 } - i , \quad b _ { 1 } = 2 k m + \frac { m } { 2 } + i } \end{array}
$$

for some integers $k$ and $i$ . In the next $2 m$ -point FFT stage, these values participate in butterfly operations with their counterparts at

$$
\begin{array} { r } { a _ { 2 } = ( 2 k + 1 ) m + \frac { m } { 2 } - i , \quad b _ { 2 } = ( 2 k + 1 ) m + \frac { m } { 2 } + i . } \end{array}
$$

Define the center of the $2 m$ -point FFT block as $c = ( 2 k + 1 ) m$ . Then, the offsets from the center are:

$$
\begin{array} { l l } { { c - a _ { 1 } = \frac { m } { 2 } + i , ~ } } & { { c - b _ { 1 } = \frac { m } { 2 } - i , } } \\ { { { c - a _ { 2 } } = - \frac { m } { 2 } + i , ~ } } & { { c - b _ { 2 } = - \frac { m } { 2 } - i . } } \end{array}
$$

This confirms that the set $\{ a _ { 1 } , b _ { 1 } , a _ { 2 } , b _ { 2 } \}$ is symmetric with respect to the center index $c$ , and forms two conjugate-symmetric pairs placed at symmetric offsets.Since the FFT butterfly operations preserve conjugate symmetry when applied to conjugate inputs, the output values at this stage also maintain the same symmetry.

Therefore, all computations involving these four values can be performed in-place, and the symmetric layout remains valid in the next FFT stage. □

This symmetry ensures that at every level of the decomposition, each butterfly involving a conjugate pair produces another conjugate pair. As a result, conjugate symmetry is recursively preserved across all stages of the Cooley–Tukey FFT algorithm.

As a concrete example, consider the case shown in Fig. 1 (Float-to-Float FFT), where an 8-point FFT stage has a conjugate pair located at indices $a = 2$ and $b = 6$ . In the following 16-point FFT stage, these values participate in butterfly operations with elements at indices 10 and 14. The resulting index pairs $( 2 , 1 4 )$ and $( 6 , 1 0 )$ are symmetric with respect to the center of the 16-point block and thus also form conjugate pairs.

Consequently, the interleaved memory layout—where the real part of $y _ { k }$ is stored at index $k$ and the imaginary part at index $r - k$ —remains consistent throughout the entire FFT computation. This enables the algorithm to be executed entirely in-place within a real-valued buffer, eliminating the need to explicitly store redundant conjugate components.

Based on the recursive structure and symmetry, we summarize our in-place real-domain FFT algorithm:

1. Store real and imaginary parts of conjugate pairs in an interleaved layout within the input real-valued memory space; 2. Perform all butterfly operations entirely in-place without auxiliary buffers; 3. Reconstructs the complex frequency spectrum from a real input of length $N$ .

Overall, our design enables fully in-place FFT computation for real-valued input, with zero memory overhead and compatible with the Cooley–Tukey algorithm.

# 4.2 In-place IFFT with Symmetric Complex-valued Input

While the FFT benefits from conjugate symmetry in real-valued inputs, the inverse transform receives conjugate-symmetric complex values as input. However, unlike FFT computation, the outputs of sub-IFFTs in the Cooley–Tukey recursion are not guaranteed to be real-valued or conjugate-structured. This makes it difficult to directly apply the aforementioned in-place memory sharing mechanism.

To overcome the input difference in IFFT, we exploit the linearity of the FFT. Since each butterfly operation is a linear combination of its inputs, we can reverse the forward FFT computation structure to recover the original real-valued signal. Specifically, we compute the inverse using the same butterfly graph but reverse the direction of data flow and scale the results appropriately.

As illustrated in Fig.1 (Float-to-Float IFFT section), we compute intermediate outputs from the complex input $Y$ as follows:

$$
\begin{array} { l l } { { x _ { 2 } = \displaystyle \frac { y _ { 2 } + y _ { 1 0 } } { 2 } , } } & { { x _ { 6 } = \displaystyle \frac { y _ { 6 } + y _ { 1 4 } } { 2 } , } } \\ { { x _ { 1 0 } = \displaystyle \frac { y _ { 2 } - y _ { 1 0 } } { 2 W _ { N } ^ { 2 } } , } } & { { x _ { 1 4 } = \displaystyle \frac { y _ { 6 } - y _ { 1 4 } } { 2 W _ { N } ^ { 6 } } , } } \end{array}
$$

where $W _ { N } ^ { k } = \exp \left( - 2 \pi i k / N \right)$ denotes the $k$ -th twiddle factor.

In this formulation, we split each conjugate pair into symmetric and anti-symmetric components, enabling recovery of the original signal through only real-domain operations. By carefully reusing buffer locations during this process, we implement the in-place IFFT computation without auxiliary memory for intermediate complex arrays.

Table 1: Peak GPU memory usage (in MB) measured during single layer training (up to the end of the backward pass) for different methods under varying input shapes. For inputs of shape $D = 4 0 9 6$ , LoRA uses rank 64; for $D = 1 0 2 4$ , the rank is 32. Entries marked as “N/A” indicate that the specified block size (e.g., 4096) is incompatible with the given input shape (e.g., 1024). Values in parentheses denote how many times memory is reduced compared to full fine-tuning.   
Symmetry in Circulant Matrix based Training. According to Eq. 4, even though the FFT results are naturally symmetric for real-valued inputs, there is elementwise multiplication between two FFT results. Given that ${ \overline { { A \cdot B } } } = { \overline { { A } } } \cdot { \overline { { B } } }$ , it follows that the elementwise multiplication result maintains the symmetry property as in FFT results of input and circulant weight vector. Therefore, the IFFT operation input in Eq. 4 and Eq. 5 are with symmetric complex-valued input.
