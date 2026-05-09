# CVRP模拟退火求解器配置文档

## 使用方法

1. **基本使用**：
   ```bash
   python pure_simulated_annealing_cvrp.py
   ```
   默认使用 `pure_sa_config.ini` 配置文件

2. **使用特定配置文件**：
   修改代码中SAConfig构造函数的参数：
   ```python
   config = SAConfig("config_templates/fast_config.ini")  # 快速模式
   config = SAConfig("config_templates/high_quality_config.ini")  # 高质量模式
   ```

## 配置参数详解

### [ALGORITHM] - 算法核心参数
- `max_iterations`: 最大迭代次数
  - 小值(5000): 快速但可能质量较低
  - 大值(30000): 慢但质量可能更高
  
- `initial_temp_ratio`: 初始温度比例 (0.1-0.5)
  - 小值(0.1-0.2): 保守搜索，偏局部优化
  - 大值(0.3-0.5): 激进搜索，全局优化能力强
  
- `cooling_rate`: 降温系数 (0.99-0.9999)
  - 接近1.0: 降温慢，搜索时间长
  - 远离1.0: 降温快，搜索时间短

### [INITIALIZATION] - 初始化参数
- `num_initial_solutions`: 初始解数量 (3-10)
  - 更多初始解会增加找到好起点的概率
  
- `strategies`: 初始解策略组合
  - `nearest`: 最近邻策略，通常效果好
  - `farthest`: 最远邻策略，增加多样性
  - `random`: 随机策略，增加随机性

### [NEIGHBORHOOD] - 邻域操作参数
- 温度阈值决定使用哪种操作组合：
  - 高温: 破坏性强的操作，适合全局搜索
  - 中温: 平衡的操作组合
  - 低温: 精细的局部调整操作

### [OPTIMIZATION] - 优化策略参数
- `adaptive_cooling_threshold`: 自适应降温阈值 (0.5-0.8)
  - 前期使用慢速降温，后期加速降温
  
- `early_stop_enabled`: 是否启用早停
  - true: 达到最低温度时提前结束
  - false: 运行完所有迭代

## 调参建议

### 快速测试
- max_iterations: 5000-10000
- initial_temp_ratio: 0.15
- cooling_rate: 0.998
- num_initial_solutions: 3

### 高质量求解
- max_iterations: 20000-50000
- initial_temp_ratio: 0.25-0.3
- cooling_rate: 0.9997-0.9999
- num_initial_solutions: 5-10

### 针对不同问题规模
- 小规模(< 50客户): 可以用更激进的参数
- 大规模(> 100客户): 需要更保守的参数和更多迭代

## 配置文件模板

1. `pure_sa_config.ini` - 标准配置
2. `config_templates/fast_config.ini` - 快速模式
3. `config_templates/high_quality_config.ini` - 高质量模式

您可以复制这些模板并根据需要调整参数。
