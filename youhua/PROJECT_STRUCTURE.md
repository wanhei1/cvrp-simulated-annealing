# VRP项目结构说明 - 模拟退火算法版本

## 项目文件组织

### 核心代码文件
- `demo.py` - 主演示脚本，展示模拟退火算法的求解和可视化功能
- `run_sa_optimal.py` - 使用最优配置参数运行模拟退火VRP求解
- `parameter_experiments.py` - 多参数分析实验脚本
- `multi_parameter_analysis.py` - 多参数分析主程序
- `generate_report_figures.py` - 生成报告图表

### 核心模块 (src/)
- `vrp_solver.py` - VRP求解器主类（仅模拟退火算法）
- `simulated_annealing.py` - 模拟退火算法实现
- `data_loader.py` - 数据加载器
- `batch_test.py` - 批量测试工具（仅模拟退火对比）
- `visualization.py` - 可视化工具
- `utils.py` - 工具函数
- `__init__.py` - 包初始化文件

### 数据文件
- `data/CVRP-test-5.txt` - 测试数据集
- `requirements.txt` - Python依赖包

### 结果文件夹
- `results/` - 演示和测试结果图片
- `parameter_experiments/` - 参数实验结果和分析图表
- `optimal_config_results/` - 最优配置实验结果
- `multi_parameter_results/` - 多参数分析结果（如果有）

### 文档文件
- `vrp_readme.md` - 项目说明文档
- `MULTI_PARAMETER_ANALYSIS_COMPLETE_REPORT.md` - 多参数分析完整报告
- `OPTIMAL_CONFIG_LATEST_UPDATE.md` - 最优配置最新更新
- `OPTIMAL_CONFIG_PROGRESS_REPORT.md` - 最优配置进展报告
- `PROJECT_COMPLETION_REPORT.md` - 项目完成报告
- `PROJECT_STRUCTURE.md` - 本文件，项目结构说明

## 已删除的文件
以下文件已被清理，因为它们是重复或不必要的：
- `src/vrp_solver.py` (旧版多算法版本) - 已替换为仅模拟退火版本
- `src/visualization_old.py` - 旧版可视化模块
- `src/visualization_fixed.py` - 可视化模块修复版
- `src/visualization_backup.py` - 可视化模块备份
- `test_simple.py` - 简单测试文件
- `test_vrp.py` - VRP测试文件
- `quick_test.py` - 快速测试文件
- `simple_demo.py` - 简单演示文件
- `complete_demo.py` - 完整演示文件
- `demo.py` (旧版多算法版本) - 已替换为仅模拟退火版本
- `run_optimal_config.py` - 旧版最优配置运行器
- `optimal_config_runner.py` - 最优配置运行器（重复）
- `CVRP-test-5.txt` - 根目录重复的测试文件
- `src/__pycache__/` - Python缓存文件夹

## 算法说明
本项目专注于使用模拟退火算法求解车辆路径问题(VRP)：

### 主要算法特点
- **模拟退火算法**：主要优化算法，包含多种邻域操作
- **初始解生成**：支持最近邻和随机两种方法
- **邻域操作**：2-opt、客户重定位、客户交换、Or-opt等
- **参数优化**：通过多参数分析确定最优配置

### 算法配置对比
- **模拟退火 + 最近邻初始化**：通常效果更好，收敛更快
- **模拟退火 + 随机初始化**：提供对比基准，验证算法稳定性

## 使用说明
1. 运行演示：`python demo.py`
2. 运行最优配置：`python run_sa_optimal.py`
3. 进行参数实验：`python parameter_experiments.py`
4. 多参数分析：`python multi_parameter_analysis.py`
5. 批量测试（仅模拟退火）：`python src/batch_test.py data/CVRP-test-5.txt`
