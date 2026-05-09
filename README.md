# 最优化方法大作业 - 车辆路径规划问题 (CVRP)

## 问题描述

本项目是关于解决**有容量限制的车辆路径规划问题 (Capacitated Vehicle Routing Problem, CVRP)**。

### 问题特点
- **问题类型**: 有容量约束的车辆路径问题
- **目标**: 最小化车辆行驶总距离
- **约束条件**: 
  - 每辆车有固定的容量限制
  - 每个客户点有特定的需求量
  - 所有车辆从同一个仓库出发并返回
  - 每个客户点只能被访问一次

## 测试数据分析

根据 `CVRP-test-5.txt` 文件，我们有6个测试实例（instance 0-5）:

### Instance 0
- **节点数**: 16个（包含1个仓库 + 15个客户点）
- **车辆数**: 8辆
- **车辆容量**: 35
- **客户需求总量**: 19+30+16+23+11+31+15+28+8+8+7+14+6+19+11 = 246

### Instance 1
- **节点数**: 32个（包含1个仓库 + 31个客户点）
- **车辆数**: 5辆
- **车辆容量**: 100
- **客户需求总量**: 较大规模问题

### Instance 2
- **节点数**: 53个（包含1个仓库 + 52个客户点）
- **车辆数**: 7辆
- **车辆容量**: 100

### Instance 3
- **节点数**: 80个（包含1个仓库 + 79个客户点）
- **车辆数**: 10辆
- **车辆容量**: 100

### Instance 4
- **节点数**: 45个（包含1个仓库 + 44个客户点）
- **车辆数**: 5辆
- **车辆容量**: 100

### Instance 5
- **节点数**: 63个（包含1个仓库 + 62个客户点）
- **车辆数**: 10辆
- **车辆容量**: 100

## 数据格式说明

每个实例包含：
1. **基本信息**: 节点数和车辆数
2. **容量信息**: `CAPACITY : X`
3. **节点坐标**: `NODE_COORD_SECTION` - 每个节点的(x,y)坐标
4. **需求信息**: `DEMAND_SECTION` - 每个节点的需求量（仓库需求为0）

## 解决方案设计

### 1. 算法选择
我们将实现以下算法来解决CVRP问题：

#### 主要算法
- **遗传算法 (Genetic Algorithm)**
- **模拟退火算法 (Simulated Annealing)**
- **禁忌搜索算法 (Tabu Search)**

#### 辅助算法
- **最近邻算法**: 构造初始解
- **2-opt改进**: 局部搜索优化
- **Or-opt改进**: 路径内优化

### 2. 技术实现
- **编程语言**: Python
- **主要库**: numpy, matplotlib, random, math
- **可视化**: matplotlib 绘制路径图

### 3. 解决步骤
1. **数据读取与预处理**
2. **距离矩阵计算**
3. **初始解生成**
4. **算法优化求解**
5. **结果可视化**
6. **性能评估**

## 项目结构

```
zuiyouhua/
├── README.md                          # 项目说明文档
├── CVRP-test-5.txt                   # 测试数据
├── 2025-最优化方法-大作业评分标准.pdf  # 评分标准
├── 报告模版.docx                      # 报告模板
├── src/                               # 源代码目录
│   ├── cvrp_solver.py                # 主求解器
│   ├── algorithms/                    # 算法实现
│   │   ├── genetic_algorithm.py      # 遗传算法
│   │   ├── simulated_annealing.py    # 模拟退火
│   │   └── tabu_search.py            # 禁忌搜索
│   ├── utils/                        # 工具函数
│   │   ├── data_parser.py            # 数据解析
│   │   ├── distance_calculator.py    # 距离计算
│   │   └── visualizer.py             # 结果可视化
│   └── main.py                       # 主程序入口
├── results/                          # 结果输出
│   ├── solutions/                    # 解的输出
│   └── plots/                        # 可视化图片
└── tests/                            # 测试文件
    └── test_algorithms.py            # 算法测试
```

## 关键技术要点

### 1. 距离计算
```python
# 欧几里得距离
def euclidean_distance(p1, p2):
    return math.sqrt((p1[0] - p2[0])**2 + (p1[1] - p2[1])**2)
```

### 2. 容量约束检查
```python
def is_feasible_route(route, demands, capacity):
    total_demand = sum(demands[i] for i in route)
    return total_demand <= capacity
```

### 3. 目标函数
```python
def calculate_total_distance(solution, distance_matrix):
    total_distance = 0
    for route in solution:
        route_distance = 0
        for i in range(len(route)):
            current = route[i]
            next_node = route[(i + 1) % len(route)]
            route_distance += distance_matrix[current][next_node]
        total_distance += route_distance
    return total_distance
```

## 预期结果

对于每个测试实例，我们将输出：
1. **最优路径方案**
2. **总行驶距离**
3. **车辆利用率**
4. **算法收敛过程**
5. **路径可视化图**

## 评估指标

1. **解的质量**: 总距离最小化
2. **算法效率**: 运行时间
3. **收敛性**: 算法稳定性
4. **可行性**: 满足所有约束条件

## 项目状态

✅ **已完成的工作**:
1. ✅ 数据解析模块 (`src/utils/data_parser.py`)
2. ✅ 距离计算模块 (`src/utils/distance_calculator.py`)
3. ✅ 可视化模块 (`src/utils/visualizer.py`)
4. ✅ 遗传算法实现 (`src/algorithms/genetic_algorithm.py`)
5. ✅ 模拟退火算法实现 (`src/algorithms/simulated_annealing.py`)
6. ✅ 禁忌搜索算法实现 (`src/algorithms/tabu_search.py`)
7. ✅ 主求解器 (`src/cvrp_solver.py`)
8. ✅ 主程序入口 (`src/main.py`)
9. ✅ 测试模块 (`tests/test_algorithms.py`)
10. ✅ 快速演示程序 (`demo.py`, `quick_test.py`)

## 使用方法

### 1. 环境配置
```bash
# 安装依赖
pip install -r requirements.txt
```

### 2. 数据格式验证
```bash
# 测试数据解析
cd src/utils
python data_parser.py
```

### 3. 算法测试
```bash
# 测试遗传算法
cd src/algorithms
python genetic_algorithm.py

# 测试模拟退火算法
python simulated_annealing.py

# 测试禁忌搜索算法
python tabu_search.py
```

### 4. 完整求解
```bash
# 求解所有实例的所有算法
cd src
python main.py

# 求解指定实例
python main.py --instance 0 --algorithms genetic

# 只求解不保存结果
python main.py --instance 0 --no-save

# 显示图表
python main.py --instance 0 --show-plots
```

### 5. 快速演示
```bash
# 运行快速功能测试
python quick_test.py

# 运行完整演示（包含可视化）
python demo.py
```

### 6. 运行测试
```bash
cd tests
python test_algorithms.py
```

## 算法性能特点

| 算法 | 优点 | 缺点 | 适用场景 |
|------|------|------|----------|
| **遗传算法** | 全局搜索能力强，鲁棒性好 | 收敛速度慢，参数敏感 | 大规模问题，长时间优化 |
| **模拟退火** | 实现简单，避免局部最优 | 参数调节复杂 | 中等规模问题，快速求解 |
| **禁忌搜索** | 局部搜索效率高，有记忆机制 | 初始解依赖性强 | 精细化优化，改进已有解 |

## 技术特色

1. **模块化设计**: 各功能模块独立，易于维护和扩展
2. **多算法支持**: 实现三种主流元启发式算法
3. **完整可视化**: 实例图、解决方案图、收敛曲线图
4. **结果验证**: 自动验证解的可行性
5. **性能比较**: 自动生成算法性能对比报告
6. **灵活配置**: 支持命令行参数和多种运行模式

## 测试结果

项目已通过以下测试：
- ✅ 数据解析正确性测试（6个实例全部解析成功）
- ✅ 距离计算准确性测试
- ✅ 算法功能性测试（所有算法正常运行）
- ✅ 解决方案可行性验证
- ✅ 单元测试和集成测试

---

**项目完成时间**: 2025年6月10日  
**开发环境**: Windows + Python 3.10  
**依赖库**: numpy, matplotlib, scipy
