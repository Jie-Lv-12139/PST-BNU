# 含移相器的DistFlow模型标准公式清单
（适配配电网优化论文/作业引用格式，含无移相、含移相两种形式及建模说明）

---

## 一、符号定义
| 符号 | 含义 |
|------|------|
| $i,j$ | 配电网节点索引，支路为$(i,j)$ |
| $v_i$ | 节点$i$的电压模平方：$v_i = |\dot{V}_i|^2$ |
| $P_{ij}, Q_{ij}$ | 支路$(i,j)$首端传输的有功/无功功率 |
| $l_{ij}$ | 支路$(i,j)$电流模平方：$l_{ij} = |\dot{I}_{ij}|^2$ |
| $r_{ij}, x_{ij}$ | 支路$(i,j)$的电阻/电抗 |
| $P_i, Q_i$ | 节点$i$的净有功/无功负荷（负荷减发电） |
| $\theta_{ij}$ | 支路$(i,j)$移相器的相移角 |
| $S_{ij,\alpha}$ | 0-1变量，移相器$(i,j)$处于档位$\alpha$时为1，否则为0 |

---

## 二、基础约束（无移相器，通用DistFlow）
### 1. 节点功率平衡约束
$$
\begin{cases}
\displaystyle \sum_{h:(h,i)\in E} \left(P_{hi} - r_{hi} l_{hi}\right) - \sum_{j:(i,j)\in E} P_{ij} = P_i \\[6pt]
\displaystyle \sum_{h:(h,i)\in E} \left(Q_{hi} - x_{hi} l_{hi}\right) - \sum_{j:(i,j)\in E} Q_{ij} = Q_i
\end{cases}
$$

### 2. 支路功率-电流关系
$$
P_{ij}^2 + Q_{ij}^2 = v_i l_{ij}
$$

### 3. 电压降方程（核心）
$$
v_j = v_i - 2\left(r_{ij} P_{ij} + x_{ij} Q_{ij}\right) + \left(r_{ij}^2 + x_{ij}^2\right) l_{ij}
$$

### 4. 变量上下界约束
$$
\begin{cases}
V_{\min}^2 \le v_i \le V_{\max}^2 \\
P_{ij}^{\min} \le P_{ij} \le P_{ij}^{\max} \\
Q_{ij}^{\min} \le Q_{ij} \le Q_{ij}^{\max} \\
0 \le l_{ij} \le \left(I_{ij}^{\max}\right)^2
\end{cases}
$$

---

## 三、含移相器的DistFlow模型
### 1. 相移器档位建模（离散控制）
移相器的参数（阻抗、相移角）由档位决定，用0-1变量线性化表示：
$$
\begin{cases}
\displaystyle r_{ij} = \sum_{\alpha \in \mathcal{A}} S_{ij,\alpha} \cdot r_{ij,\alpha} \\[6pt]
\displaystyle x_{ij} = \sum_{\alpha \in \mathcal{A}} S_{ij,\alpha} \cdot x_{ij,\alpha} \\[6pt]
\displaystyle \theta_{ij} = \sum_{\alpha \in \mathcal{A}} S_{ij,\alpha} \cdot \theta_{ij,\alpha} \\[6pt]
\displaystyle \sum_{\alpha \in \mathcal{A}} S_{ij,\alpha} = 1 \quad (\text{单档位选择约束})
\end{cases}
$$
其中$\mathcal{A}$为移相器的档位集合，典型控制角范围为$\theta_{ij,\alpha} \in [-15^\circ, 15^\circ]$，分辨率为$2.5^\circ$。

### 2. 节点功率平衡约束（形式不变）
移相器会改变网络潮流分布，但不改变节点KCL的代数形式，因此功率平衡约束与无移相模型形式一致：
$$
\begin{cases}
\displaystyle \sum_{h:(h,i)\in E} \left(P_{hi} - r_{hi} l_{hi}\right) - \sum_{j:(i,j)\in E} P_{ij} = P_i \\[6pt]
\displaystyle \sum_{h:(h,i)\in E} \left(Q_{hi} - x_{hi} l_{hi}\right) - \sum_{j:(i,j)\in E} Q_{ij} = Q_i
\end{cases}
$$

### 3. 含相移的电压降方程（核心修改）
移相器引入相移角$\theta_{ij}$后，电压降方程变为复数形式的模平方展开：
$$
v_j = v_i - 2\operatorname{Re}\left[ z_{ij}^* S_{ij} e^{-j\theta_{ij}} \right] + |z_{ij}|^2 l_{ij}
$$
展开实部并利用$S_{ij} = P_{ij} + jQ_{ij} = \dot{V}_i \dot{I}_{ij}^*$，可得：
$$
v_j = v_i - 2\left(r_{ij}P_{ij} + x_{ij}Q_{ij}\right)\cos\theta_{ij} - 2\left(r_{ij}Q_{ij} - x_{ij}P_{ij}\right)\sin\theta_{ij} + \left(r_{ij}^2 + x_{ij}^2\right)l_{ij}
$$
当$\theta_{ij}=0$时，该方程退化为无移相器的标准电压降形式。

### 4. 含相移的功率-电流关系
$$
P_{ij}^2 + Q_{ij}^2 = v_i l_{ij}
$$
（该约束不受相移角影响，保持不变）

---

## 四、模型线性化/凸松弛说明（论文常用拓展）
1.  **二阶锥松弛（SOCP）**：将$P_{ij}^2 + Q_{ij}^2 = v_i l_{ij}$松弛为$P_{ij}^2 + Q_{ij}^2 \le v_i l_{ij}$，将非凸模型转化为凸优化问题。
2.  **相移项线性化**：当$\theta_{ij}$较小时，可近似$\cos\theta_{ij} \approx 1$、$\sin\theta_{ij} \approx \theta_{ij}$，将非线性相移项线性化，简化求解。

---

## 五、推导校正说明

按本文采用的支路功率约定

$$
S_{ij} = P_{ij} + jQ_{ij} = V_i I_{ij}^*
$$

以及含移相器支路电压关系

$$
V_j = V_i e^{-j\theta_{ij}} - z_{ij} I_{ij}
$$

上文的复数形式已按该约定校正为

$$
v_j = v_i - 2\operatorname{Re}\left[ z_{ij}^* S_{ij} e^{-j\theta_{ij}} \right] + |z_{ij}|^2 l_{ij}
$$

或等价地，用电流表示为

$$
v_j = v_i - 2\operatorname{Re}\left[ z_{ij}^* I_{ij}^* V_i e^{-j\theta_{ij}} \right] + |z_{ij}|^2 l_{ij}
$$

旧稿中的 $\operatorname{Re}[z_{ij} I_{ij} V_i^* e^{-j\theta_{ij}}]$ 与 $S_{ij}=V_i I_{ij}^*$ 的约定不一致，会给出相移正弦项的相反符号。

第 80 行展开式本身是正确的：

$$
\begin{aligned}
v_j =& \; v_i - 2\big[(r_{ij} P_{ij} + x_{ij} Q_{ij}) \cos\theta_{ij} \\
    &\; + (r_{ij} Q_{ij} - x_{ij} P_{ij}) \sin\theta_{ij}\big] \\
    &\; + (r_{ij}^2 + x_{ij}^2) l_{ij}
\end{aligned}
$$

因此需要校正的是复数中间式，而不是最终的实数展开式。
