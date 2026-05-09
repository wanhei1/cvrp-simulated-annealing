# CVRP项目使用指南

## 快速开始

### 1. 基本环境检查
```bash
# 检查Python版本
python --version

# 安装依赖
pip install numpy matplotlib scipy

# 验证安装
python -c "import numpy, matplotlib; print('依赖安装成功')"
```

### 2. 功能验证
```bash
# 验证数据解析
python -c "
import sys; sys.path.append('src')
from utils.data_parser import CVRPDataParser
p = CVRPDataParser()
instances = p.parse_file('CVRP-test-5.txt')  
print(f'成功解析 {len(instances)} 个实例')
"

# 验证算法运行
cd src/algorithms
python genetic_algorithm.py
```

### 3. 单算法测试
```bash
# 遗传算法
cd src/algorithms && python genetic_algorithm.py

# 模拟退火算法  
cd src/algorithms && python simulated_annealing.py

# 禁忌搜索算法
cd src/algorithms && python tabu_search.py
```

### 4. 完整求解
```bash
# 使用主程序求解指定实例
cd src && python main.py --instance 0 --algorithms genetic

# 求解所有实例
cd src && python main.py

# 不保存结果，快速测试
cd src && python main.py --instance 0 --no-save
```

## 项目结构说明

```
zuiyouhua/
├── CVRP-test-5.txt           # 测试数据文件
├── README.md                 # 项目说明
├── requirements.txt          # 依赖包列表
├── src/                      # 源代码目录
│   ├── main.py              # 主程序入口
│   ├── cvrp_solver.py       # CVRP求解器
│   ├── algorithms/          # 算法实现
│   │   ├── genetic_algorithm.py      # 遗传算法
│   │   ├── simulated_annealing.py    # 模拟退火
│   │   └── tabu_search.py           # 禁忌搜索
│   └── utils/               # 工具模块
│       ├── data_parser.py           # 数据解析器
│       ├── distance_calculator.py   # 距离计算器
│       └── visualizer.py           # 可视化工具
├── tests/                   # 测试文件
│   └── test_algorithms.py   # 算法测试
└── results/                 # 结果输出目录
    ├── plots/              # 图表文件
    └── solutions/          # 解决方案文件
```

## 算法参数说明

### 遗传算法 (Genetic Algorithm)
- `population_size`: 种群大小 (默认: 100)
- `generations`: 进化代数 (默认: 500)
- `mutation_rate`: 变异率 (默认: 0.1)
- `crossover_rate`: 交叉率 (默认: 0.8)

### 模拟退火 (Simulated Annealing)
- `initial_temp`: 初始温度 (默认: 1000.0)
- `final_temp`: 终止温度 (默认: 0.1)
- `cooling_rate`: 降温速率 (默认: 0.95)
- `max_iterations`: 最大迭代次数 (默认: 1000)

### 禁忌搜索 (Tabu Search)
- `tabu_tenure`: 禁忌长度 (默认: 10)
- `max_iterations`: 最大迭代次数 (默认: 1000)
- `aspiration_criterion`: 渴望准则 (默认: True)

## 输出文件说明

### 1. 解决方案文件 (results/solutions/)
- `instance_X_results.txt`: 实例X的详细求解结果
- `summary_report.txt`: 所有实例的汇总报告

### 2. 可视化图表 (results/plots/)
- `instance_X.png`: 实例X的节点分布图
- `solution_X_algorithm.png`: 实例X的算法解决方案图
- `convergence_X_algorithm.png`: 算法收敛过程图

## 常见问题

### Q1: 程序运行慢怎么办？
A: 可以调整算法参数，减少种群大小、迭代次数等：
```python
# 快速测试参数
population_size=20
generations=50
max_iterations=200
```

### Q2: 如何只求解特定实例？
A: 使用命令行参数指定实例ID：
```bash
python main.py --instance 0  # 只求解实例0
```

### Q3: 如何添加新的算法？
A: 在 `algorithms/` 目录下创建新的算法类，参考现有算法的接口实现。

### Q4: 数据格式说明
测试数据文件格式：
```
instance X
节点数 车辆数
CAPACITY : 容量值
NODE_COORD_SECTION
节点ID X坐标 Y坐标
...
DEMAND_SECTION  
节点ID 需求量
...
```

## 性能基准

基于实例0的测试结果（16节点，8车辆，容量35）：
- 遗传算法: ~100秒，距离约80-90
- 模拟退火: ~30秒，距离约85-95  
- 禁忌搜索: ~20秒，距离约82-92

*注：实际性能可能因硬件和参数设置而异*

## 技术支持

如果遇到问题：
1. 检查Python版本 (推荐3.8+)
2. 确认依赖包已正确安装
3. 验证数据文件路径和格式
4. 查看错误日志和异常信息
