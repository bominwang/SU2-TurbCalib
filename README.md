# SU2-TurbCalib

基于 SU2 v8.4.0 的修改版本，支持在配置文件中**运行时指定 SA 和 SST 湍流模型的闭合系数**，用于湍流模型贝叶斯校准研究。

## 项目背景

在湍流模型贝叶斯校准（Bayesian calibration）中，需要反复修改湍流模型的闭合系数并重新求解 RANS 方程。原版 SU2 的闭合系数硬编码在源码中，每次修改都需要重新编译，极大限制了自动化校准流程的效率。

本项目对 SU2 v8.4.0 进行了最小化修改，新增两个配置选项 `SA_COEFFICIENTS` 和 `SST_COEFFICIENTS`，使用户可以在 `.cfg` 文件中直接指定闭合系数，**无需重新编译**即可切换不同的系数组合。若不指定这两个选项，求解器行为与原版 SU2 完全一致。

## 下载与安装

### 离线安装包（推荐）

完整的离线安装包（含修改后的 SU2 源码、编译环境、依赖库）可从 [GitHub Releases](https://github.com/bominwang/SU2-TurbCalib/releases) 下载：

```
su2-turbcalib-offline.tar.gz  (~206 MB)
```

包含内容：
- `su2code/` — 修改后的 SU2 v8.4.0 完整源码（含所有子模块和依赖）
- `su2build_env.tar.gz` — 自包含 Python 3.11 编译环境（meson + ninja + numpy）
- `build.sh` — 一键编译脚本

### HPC 部署

```bash
# 1. 上传并解压
tar xzf su2-turbcalib-offline.tar.gz
cd su2-turbcalib-offline

# 2. 加载编译器和 MPI
module load gcc openmpi    # 或 intelmpi

# 3. 一键编译安装
chmod +x build.sh
./build.sh                 # 默认安装到 ~/su2-turbcalib

# 4. 设置环境变量
export SU2_RUN=$HOME/su2-turbcalib/bin
export PATH=$SU2_RUN:$PATH

# 5. 运行
mpirun -n 4 SU2_CFD your_case.cfg
```

## 源码修改说明

共修改 6 个源文件，新增两个配置选项：

| 文件 | 修改内容 |
|------|----------|
| `Common/include/option_structure.hpp` | SA/SST ParsedOptions 结构体中新增系数字段 |
| `Common/include/CConfig.hpp` | 新增系数数组存储和 getter 方法 |
| `Common/src/CConfig.cpp` | 注册 `SA_COEFFICIENTS` 和 `SST_COEFFICIENTS` 配置选项，后处理校验 |
| `SU2_CFD/include/numerics/turbulent/turb_sources.hpp` | CSAVariables 构造函数参数化，读取自定义 SA 系数 |
| `SU2_CFD/src/solvers/CTurbSASolver.cpp` | 替换 3 处硬编码常量为配置值 |
| `SU2_CFD/src/solvers/CTurbSSTSolver.cpp` | `constants[]` 数组覆盖为自定义 SST 系数 |

## 配置文件用法

### SA 模型

在 `.cfg` 文件中添加一行即可指定 SA 模型的 9 个闭合系数：

```ini
% ============================================================
% SA 模型闭合系数
% 格式: (cb1, cb2, sigma, kappa, cv1, cw2, cw3, ct3, ct4)
% 标准默认值: (0.1355, 0.622, 0.6667, 0.41, 7.1, 0.3, 2.0, 1.2, 0.5)
% 如果不写这一行，自动使用上述默认值
% ============================================================
SA_COEFFICIENTS= (0.1355, 0.622, 0.6667, 0.41, 7.1, 0.3, 2.0, 1.2, 0.5)
```

各系数含义：

| 序号 | 系数 | 默认值 | 说明 |
|------|------|--------|------|
| 1 | cb1 | 0.1355 | 生成项系数 |
| 2 | cb2 | 0.622 | 扩散项二阶系数 |
| 3 | sigma | 0.6667 | 扩散项分母系数 (2/3) |
| 4 | kappa | 0.41 | von Kármán 常数 |
| 5 | cv1 | 7.1 | 涡粘性阻尼函数参数 |
| 6 | cw2 | 0.3 | 壁面破坏函数参数 |
| 7 | cw3 | 2.0 | 壁面破坏函数指数 |
| 8 | ct3 | 1.2 | 转捩项参数 |
| 9 | ct4 | 0.5 | 转捩项参数 |

### SST 模型

```ini
% ============================================================
% SST 模型闭合系数
% 格式: (sigma_k1, sigma_k2, sigma_w1, sigma_w2, beta_1, beta_2, beta_star, a1, kappa)
% 标准默认值: (0.85, 1.0, 0.5, 0.856, 0.075, 0.0828, 0.09, 0.31, 0.41)
% 如果不写这一行，自动使用上述默认值
% ============================================================
SST_COEFFICIENTS= (0.85, 1.0, 0.5, 0.856, 0.075, 0.0828, 0.09, 0.31, 0.41)
```

各系数含义：

| 序号 | 系数 | 默认值 | 说明 |
|------|------|--------|------|
| 1 | sigma_k1 | 0.85 | k 方程扩散系数（内层） |
| 2 | sigma_k2 | 1.0 | k 方程扩散系数（外层） |
| 3 | sigma_w1 | 0.5 | omega 方程扩散系数（内层） |
| 4 | sigma_w2 | 0.856 | omega 方程扩散系数（外层） |
| 5 | beta_1 | 0.075 | omega 方程耗散系数（内层） |
| 6 | beta_2 | 0.0828 | omega 方程耗散系数（外层） |
| 7 | beta_star | 0.09 | k 方程耗散系数 |
| 8 | a1 | 0.31 | 涡粘性限制器参数 |
| 9 | kappa | 0.41 | von Kármán 常数 |

### 完整配置文件示例（NACA0012 SA）

```ini
% ============================================================
%   NACA0012  M=0.15, AoA=10°, Re=6e6
%   SA 模型，自定义闭合系数（±15% 随机扰动）
% ============================================================

SOLVER= RANS
KIND_TURB_MODEL= SA
MATH_PROBLEM= DIRECT
RESTART_SOL= NO

% --- SA 闭合系数（在默认值基础上施加 ±15% 扰动）---
SA_COEFFICIENTS= (0.1559, 0.5287, 0.5667, 0.3485, 8.165, 0.345, 1.70, 1.38, 0.575)

% --- 自由来流条件 ---
MACH_NUMBER= 0.15
AOA= 10.0
FREESTREAM_TEMPERATURE= 300.0
REYNOLDS_NUMBER= 6.0E6
REYNOLDS_LENGTH= 1.0

% --- 参考值 ---
REF_ORIGIN_MOMENT_X= 0.25
REF_ORIGIN_MOMENT_Y= 0.00
REF_ORIGIN_MOMENT_Z= 0.00
REF_LENGTH= 1.0
REF_AREA= 1.0

% --- 边界条件 ---
MARKER_HEATFLUX= ( airfoil, 0.0 )
MARKER_FAR= ( farfield )
MARKER_PLOTTING= ( airfoil )
MARKER_MONITORING= ( airfoil )

% --- 数值方法 ---
NUM_METHOD_GRAD= WEIGHTED_LEAST_SQUARES
CFL_NUMBER= 10.0
ITER= 5000
CONV_NUM_METHOD_FLOW= JST
TIME_DISCRE_FLOW= EULER_IMPLICIT
CONV_NUM_METHOD_TURB= SCALAR_UPWIND
TIME_DISCRE_TURB= EULER_IMPLICIT
CONV_RESIDUAL_MINVAL= -12

% --- 输出 ---
OUTPUT_FILES= RESTART, PARAVIEW, SURFACE_CSV
HISTORY_OUTPUT= ITER, RMS_RES, AERO_COEFF
CONV_FILENAME= history
SURFACE_FILENAME= surface_flow
```

### 完整配置文件示例（ONERA M6 SST）

```ini
% ============================================================
%   ONERA M6 三维跨声速机翼
%   M=0.8395, AoA=3.06°, Re=11.72e6
%   SST 模型，自定义闭合系数
% ============================================================

SOLVER= RANS
KIND_TURB_MODEL= SST
MATH_PROBLEM= DIRECT
RESTART_SOL= NO

% --- SST 闭合系数（±15% 随机扰动）---
SST_COEFFICIENTS= (0.7395, 1.14, 0.455, 0.9245, 0.084, 0.07369, 0.0963, 0.2666, 0.4633)

% --- 自由来流条件 ---
MACH_NUMBER= 0.8395
AOA= 3.06
SIDESLIP_ANGLE= 0.0
FREESTREAM_TEMPERATURE= 288.15
REYNOLDS_NUMBER= 11.72E6
REYNOLDS_LENGTH= 0.64607

% --- 气体模型 ---
FLUID_MODEL= STANDARD_AIR
GAMMA_VALUE= 1.4
GAS_CONSTANT= 287.058

% --- 粘性模型 ---
VISCOSITY_MODEL= SUTHERLAND
MU_REF= 1.716E-5
MU_T_REF= 273.15
SUTHERLAND_CONSTANT= 110.4

% --- 导热模型 ---
CONDUCTIVITY_MODEL= CONSTANT_PRANDTL
PRANDTL_LAM= 0.72
PRANDTL_TURB= 0.90

% --- 参考值 ---
REF_ORIGIN_MOMENT_X= 0.25
REF_ORIGIN_MOMENT_Y= 0.00
REF_ORIGIN_MOMENT_Z= 0.00
REF_LENGTH= 0.64607
REF_AREA= 0
REF_DIMENSIONALIZATION= FREESTREAM_VEL_EQ_ONE

% --- 边界条件 ---
MARKER_HEATFLUX= ( WING, 0.0 )
MARKER_FAR= ( FARFIELD )
MARKER_SYM= ( SYMMETRY )
MARKER_PLOTTING= ( WING )
MARKER_MONITORING= ( WING )

% --- 数值方法 ---
NUM_METHOD_GRAD= GREEN_GAUSS
CFL_NUMBER= 100.0
ITER= 5000
CONV_NUM_METHOD_FLOW= JST
JST_SENSOR_COEFF= ( 0.5, 0.02 )
TIME_DISCRE_FLOW= EULER_IMPLICIT
CONV_NUM_METHOD_TURB= SCALAR_UPWIND
TIME_DISCRE_TURB= EULER_IMPLICIT

% --- 收敛准则 (Cauchy) ---
CONV_FIELD= DRAG
CONV_CAUCHY_ELEMS= 100
CONV_CAUCHY_EPS= 1E-6

% --- 多重网格 ---
MGLEVEL= 3
MGCYCLE= W_CYCLE

% --- 输出 ---
OUTPUT_FILES= RESTART, PARAVIEW, SURFACE_CSV
HISTORY_OUTPUT= ITER, RMS_RES, AERO_COEFF
CONV_FILENAME= history
SURFACE_FILENAME= surface_flow
```

## 验证结果

对三个标准验证算例进行了测试，每个算例使用默认系数 + 3 组随机扰动系数（±15%），验证修改后的求解器能正确响应系数变化。

### NACA0012 翼型 (M=0.15, AoA=10°, Re=6×10⁶)

| 算例 | 模型 | CD | CL |
|------|------|----|----|
| SA default | SA | 0.01733 | 1.1033 |
| SA random 1 | SA | 0.01531 | 1.1197 |
| SA random 2 | SA | 0.01719 | 1.1011 |
| SA random 3 | SA | 0.01781 | 1.1021 |
| SST default | SST | 0.01651 | 1.1060 |
| SST random 1 | SST | 0.01713 | 1.1059 |
| SST random 2 | SST | 0.01422 | 1.1126 |
| SST random 3 | SST | 0.01640 | 1.1111 |

壁面 Cp 分布对比（左: SA 红色，右: SST 蓝色，灰色: 默认系数）：

![NACA0012 Cp](validation/figures/naca0012_cp.png)

### RAE2822 翼型 (M=0.729, AoA=2.31°, Re=6.5×10⁶)

| 算例 | 模型 | CD | CL |
|------|------|----|----|
| SA default | SA | 0.01349 | 0.7250 |
| SA random 1 | SA | 0.01322 | 0.7472 |
| SA random 2 | SA | 0.01371 | 0.6960 |
| SA random 3 | SA | 0.01437 | 0.7097 |
| SST default | SST | 0.01326 | 0.7118 |
| SST random 1 | SST | 0.01063 | 0.6663 |
| SST random 2 | SST | 0.01496 | 0.7396 |
| SST random 3 | SST | 0.01261 | 0.7071 |

![RAE2822 Cp](validation/figures/rae2822_cp.png)

### ONERA M6 机翼 (M=0.8395, AoA=3.06°, Re=11.72×10⁶)

| 算例 | 模型 | CD | CL |
|------|------|----|----|
| SA default | SA | 0.01574 | 0.2526 |
| SA random 1 | SA | 0.01574 | 0.2544 |
| SA random 2 | SA | 0.01563 | 0.2497 |
| SA random 3 | SA | 0.01557 | 0.2559 |
| SST default | SST | 0.01533 | 0.2485 |
| SST random 1 | SST | 0.01273 | 0.2153 |
| SST random 2 | SST | 0.01538 | 0.2564 |
| SST random 3 | SST | 0.01333 | 0.2272 |

7 个展向截面 Cp 级联图（灰色: AGARD 实验数据，彩色: CFD）：

**SA 模型:**

![ONERA M6 SA](validation/figures/oneram6_cp_sa.png)

**SST 模型:**

![ONERA M6 SST](validation/figures/oneram6_cp_sst.png)

## validation 目录结构

```
validation/
├── config/          # 全部 24 个配置文件（3 算例 × 2 模型 × 4 系数组）
├── mesh/            # 计算网格（NACA0012, RAE2822, ONERA M6）
├── exp/             # ONERA M6 实验数据 (AGARD AR-138 Test 2308)
├── scripts/         # 后处理绘图脚本
│   ├── plot_cp_naca0012.py
│   ├── plot_cp_rae2822.py
│   └── plot_cp_m6_cascade.py
├── naca0012/        # NACA0012 计算结果 (surface_flow.csv)
├── rae2822/         # RAE2822 计算结果
├── oneram6/         # ONERA M6 计算结果
└── figures/         # 验证图
```

## 系统要求

- Linux x86_64
- GCC >= 7 (C++17)
- MPI (OpenMPI 或 Intel MPI)
- 无需联网（离线包包含所有依赖）

## 许可证

本项目基于 SU2 v8.4.0 修改，遵循 [LGPL v2.1](https://www.gnu.org/licenses/old-licenses/lgpl-2.1.html) 许可证。
