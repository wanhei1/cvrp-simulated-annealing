# CVRP 模拟退火求解器（含可视化功能）

这是一个车辆路径问题(CVRP)的模拟退火算法求解器的工程化实现，包含完整的可视化功能。

## 项目结构

```
src/
├── __init__.py              # 包入口文件
├── instance.py              # CVRP问题实例类
├── solution.py              # CVRP解表示类
├── initial_solution.py      # 初始解生成器
├── local_search.py          # 局部搜索算子
├── restart_mechanisms.py    # 重启机制
├── simulated_annealing.py   # 模拟退火主算法
├── parser.py               # 测试文件解析器
└── visualizer.py           # 可视化模块
main.py                     # 主程序入口
test_visualization.py       # 可视化测试脚本
results/                    # 结果输出目录
└── figures/                # 图表保存目录
CVRP-test-5.txt            # 测试数据文件
requirements.txt           # 依赖文件
```

## 新增功能

### 🎯 可视化模块 (`visualizer.py`)
- **收敛曲线图**: 显示算法收敛过程，包含参考最优值对比
  - 每5次迭代记录一次数据点，确保收敛曲线完整详细
  - 典型情况下包含500+个数据点，显示完整的优化轨迹
- **路径图**: 可视化CVRP解决方案的车辆路径，不同颜色表示不同车辆
- **结果对比图**: 展示所有测试实例的算法结果与参考值对比
- **自动保存**: 图表自动保存到文件，不会弹出显示窗口

### 📊 增强的模拟退火算法
- 自动记录详细的收敛历史数据（每5次迭代记录一次）
- 跟踪每次找到更好解的迭代次数
- 支持可视化分析算法性能
- 完整的收敛轨迹记录，包含500+数据点用于绘制精细收敛曲线

## 依赖要求

```bash
pip install matplotlib numpy
```

或者使用 requirements.txt:
```bash
pip install -r requirements.txt
```

## 使用方法

### 完整运行（所有实例+可视化）
```bash
python main.py
```

### 测试可视化功能（仅第一个实例）
```bash
python test_visualization.py
```

## 输出文件

程序运行后会在 `results/figures/` 目录下生成以下图表：

1. **收敛图** (`convergence_instance_X.png`)
   - 显示算法收敛过程
   - 红色虚线：参考最优值
   - 绿色点线：算法最终结果
   - 蓝色实线：收敛曲线

2. **路径图** (`routes_instance_X.png`)
   - 红色方块：配送中心/仓库
   - 不同颜色圆点和线条：不同车辆的路径
   - 数字标注：客户节点编号

3. **结果对比图** (`results_comparison.png`)
   - 柱状图对比所有实例的结果
   - 蓝色：算法结果
   - 红色：参考最优值

## 模块说明

- **instance.py**: 定义CVRP问题实例，包含节点坐标、需求量、距离矩阵等
- **solution.py**: 定义CVRP解的表示方法和可行性检查
- **initial_solution.py**: 包含三种初始解生成方法：最近邻、Clarke-Wright节约算法、随机生成
- **local_search.py**: 包含三种局部搜索算子：2-opt、重定位、交换
- **restart_mechanisms.py**: 包含两种重启机制：随机重启、多样化重启
- **simulated_annealing.py**: 模拟退火算法主类，包含收敛历史记录
- **parser.py**: 解析测试文件格式
- **visualizer.py**: 可视化工具，生成收敛图和路径图

## 算法特点

1. **多种初始解生成策略**：提供多种启发式方法生成高质量初始解
2. **多样化邻域搜索**：结合多种局部搜索算子
3. **自适应重启机制**：避免陷入局部最优
4. **完整收敛跟踪**：记录算法收敛过程用于分析
5. **丰富可视化**：提供直观的图表分析工具
6. **模块化设计**：便于扩展和维护

## 参数配置

可以在 `SimulatedAnnealing` 类中调整以下参数：
- `initial_temp`: 初始温度 (默认: 5000.0)
- `final_temp`: 终止温度 (默认: 0.1)
- `cooling_rate`: 降温速率 (默认: 0.98)
- `max_iterations`: 最大迭代次数 (默认: 10000)
- `restart_threshold`: 重启阈值 (默认: 500)

## 示例结果

程序会输出详细的求解信息和性能分析：
- 初始解质量
- 收敛过程中的改进
- 最终解的详细路径信息
- 与参考最优值的对比
- 自动生成的可视化图表
