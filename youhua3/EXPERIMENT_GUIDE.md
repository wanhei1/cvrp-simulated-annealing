# CVRP模拟退火算法实验参数指南

## 🎯 核心实验参数（经常调整）

### 温度控制参数
- `initial_temp`: 初始温度 (10-200)
  - 低值(10-30): 保守搜索，快速收敛
  - 中值(30-100): 平衡搜索
  - 高值(100-200): 全局搜索，慢收敛

- `final_temp`: 最终温度 (0.001-0.1)
  - 0.001: 精细搜索
  - 0.01: 标准设置
  - 0.1: 快速收敛

- `cooling_rate`: 降温速率 (0.99-0.999)
  - 0.99: 快速降温
  - 0.995: 标准降温
  - 0.999: 慢速降温

### 迭代控制参数
- `max_iterations`: 最大迭代次数 (5000-50000)
  - 小规模问题: 5000-15000
  - 中等规模: 15000-30000
  - 大规模问题: 30000-50000

### 初始化参数
- `num_initial_solutions`: 初始解数量 (3-10)
  - 3-5: 快速启动
  - 5-7: 标准设置
  - 8-10: 高质量起始解

## 🔧 次要实验参数（偶尔调整）

### 温度重启参数
- `temp_restart_ratio`: 重启温度比例 (0.1-0.3)
- `temp_restart_interval_ratio`: 重启间隔比例 (0.2-0.5)

### 邻域操作参数
- `high_temp_threshold`: 高温阈值 (5.0-20.0)
- `mid_temp_threshold`: 中温阈值 (0.5-2.0)

## 🔒 固定参数（建议不变）

### 系统参数
- `history_record_interval`: 50
- `early_stop_enabled`: true
- `image_dpi`: 300
- `save_images`: true
- `save_convergence`: true

### 输出参数
- `result_dir`: "results_pure_sa"
- `verbose`: true
- `random_seed`: 42 (除非测试随机性)

## 📊 实验建议

### 基础实验组
1. **快速收敛组**:
   - initial_temp: 30, cooling_rate: 0.99, max_iterations: 10000
   
2. **标准平衡组**:
   - initial_temp: 50, cooling_rate: 0.995, max_iterations: 15000
   
3. **深度搜索组**:
   - initial_temp: 100, cooling_rate: 0.999, max_iterations: 30000

### 参数敏感性实验
- 固定其他参数，单独调整一个参数
- 建议顺序: initial_temp → cooling_rate → max_iterations

### 性能对比实验
- 记录求解时间、最优解质量、收敛速度
- 多次运行取平均值（改变random_seed）
