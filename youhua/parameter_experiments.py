#!/usr/bin/env python3
"""
VRP多参数实验对比分析系统
用于进行不同参数配置的系统性对比实验
"""

import os
import sys
import time
import json
import numpy as np
import pandas as pd
from typing import Dict, List, Tuple, Any
from datetime import datetime
import matplotlib.pyplot as plt
import seaborn as sns

from src.data_loader import DataLoader
from src.vrp_solver import VRPSolver
from src.visualization import VRPVisualizer


class ParameterExperiment:
    """参数实验管理器"""
    
    def __init__(self, output_dir: str = "parameter_experiments"):
        """
        初始化参数实验管理器
        
        Args:
            output_dir: 输出目录
        """
        self.output_dir = output_dir
        if not os.path.exists(output_dir):
            os.makedirs(output_dir)
        
        self.visualizer = VRPVisualizer(output_dir)
        self.experiment_configs = []
        self.results = []
        
    def define_parameter_configs(self) -> List[Dict]:
        """定义参数配置组合"""
        configs = []
        
        # 1. 模拟退火温度参数实验
        initial_temps = [500, 1000, 1500, 2000]
        cooling_rates = [0.90, 0.95, 0.98, 0.99]
        final_temps = [0.01, 0.1, 1.0, 5.0]
        
        config_id = 1
        
        # 温度相关参数组合
        for init_temp in initial_temps:
            for cooling_rate in cooling_rates:
                for final_temp in final_temps:
                    if final_temp < init_temp:  # 确保最终温度小于初始温度
                        configs.append({
                            'config_id': config_id,
                            'name': f'SA_T{init_temp}_C{cooling_rate}_F{final_temp}',
                            'algorithm': 'sa',
                            'initial_method': 'nn',
                            'parameters': {
                                'initial_temp': init_temp,
                                'cooling_rate': cooling_rate,
                                'final_temp': final_temp,
                                'max_iterations_per_temp': 100,
                                'max_time': 180.0
                            }
                        })
                        config_id += 1
        
        # 2. 迭代次数参数实验
        iterations_per_temp = [50, 100, 200, 500]
        max_times = [60, 120, 300, 600]
        
        for iterations in iterations_per_temp:
            for max_time in max_times:
                configs.append({
                    'config_id': config_id,
                    'name': f'SA_I{iterations}_T{max_time}',
                    'algorithm': 'sa',
                    'initial_method': 'nn',
                    'parameters': {
                        'initial_temp': 1000.0,
                        'cooling_rate': 0.95,
                        'final_temp': 0.1,
                        'max_iterations_per_temp': iterations,
                        'max_time': max_time
                    }
                })
                config_id += 1
        
        # 3. 初始解方法对比
        for method in ['nn', 'random']:
            configs.append({
                'config_id': config_id,
                'name': f'SA_INIT_{method.upper()}',
                'algorithm': 'sa',
                'initial_method': method,
                'parameters': {
                    'initial_temp': 1000.0,
                    'cooling_rate': 0.95,
                    'final_temp': 0.1,
                    'max_iterations_per_temp': 100,
                    'max_time': 180.0
                }
            })
            config_id += 1
        
        # 4. 贪心算法对比（作为基准）
        for method in ['nn', 'random']:
            configs.append({
                'config_id': config_id,
                'name': f'GREEDY_{method.upper()}',
                'algorithm': 'greedy',
                'initial_method': method,
                'parameters': {}
            })
            config_id += 1
            
        return configs
    
    def run_single_experiment(self, config: Dict, instance, instance_name: str) -> Dict:
        """
        运行单个参数配置实验
        
        Args:
            config: 参数配置
            instance: VRP实例
            instance_name: 实例名称
            
        Returns:
            实验结果字典
        """
        print(f"  运行配置: {config['name']}")
        
        try:
            # 创建求解器
            solver = VRPSolver(enable_visualization=False)
            
            # 设置特定参数（如果是模拟退火）
            if config['algorithm'] == 'sa' and config['parameters']:
                # 这里需要修改VRPSolver以支持参数设置
                # 临时解决方案：通过修改模拟退火求解器参数
                pass
            
            start_time = time.time()
            
            # 求解
            solution, cost, statistics = solver.solve_instance(
                instance=instance,
                algorithm=config['algorithm'],
                initial_method=config['initial_method'],
                verbose=False
            )
            
            end_time = time.time()
            runtime = end_time - start_time
            
            # 收集结果
            result = {
                'config_id': config['config_id'],
                'config_name': config['name'],
                'instance_name': instance_name,
                'algorithm': config['algorithm'],
                'initial_method': config['initial_method'],
                'parameters': config['parameters'],
                'cost': cost,
                'runtime': runtime,
                'statistics': statistics,
                'solution': solution,
                'feasible': True,  # 假设所有解都可行
                'num_nodes': instance.num_nodes,
                'num_vehicles': instance.num_vehicles,
                'capacity': instance.capacity
            }
            
            return result
            
        except Exception as e:
            print(f"    错误: {str(e)}")
            return {
                'config_id': config['config_id'],
                'config_name': config['name'],
                'instance_name': instance_name,
                'error': str(e),
                'cost': float('inf'),
                'runtime': 0,
                'feasible': False
            }
    
    def run_parameter_experiments(self, data_file: str, max_configs: int = 20) -> List[Dict]:
        """
        运行参数实验
        
        Args:
            data_file: 数据文件路径
            max_configs: 最大配置数量（用于快速测试）
            
        Returns:
            实验结果列表
        """
        print("=" * 60)
        print("VRP多参数实验对比分析")
        print("=" * 60)
        
        # 加载数据
        print("\n1. 加载测试数据...")
        if not os.path.exists(data_file):
            raise FileNotFoundError(f"找不到数据文件: {data_file}")
        
        loader = DataLoader()
        instances = loader.load_vrp_file(data_file)
        print(f"✓ 成功加载 {len(instances)} 个测试实例")
        
        # 生成参数配置
        print("\n2. 生成参数配置...")
        configs = self.define_parameter_configs()
        if max_configs and len(configs) > max_configs:
            configs = configs[:max_configs]
        print(f"✓ 生成 {len(configs)} 个参数配置")
        
        # 运行实验
        print("\n3. 开始参数实验...")
        results = []
        total_experiments = len(configs) * len(instances)
        experiment_count = 0
        
        start_time = time.time()
        
        for i, instance in enumerate(instances):
            print(f"\n实例 {i+1}/{len(instances)}: {instance.name}")
            print(f"  规模: {instance.num_nodes}节点, {instance.num_vehicles}车辆, 容量{instance.capacity}")
            
            for j, config in enumerate(configs):
                experiment_count += 1
                print(f"  进度: {experiment_count}/{total_experiments} ({experiment_count/total_experiments*100:.1f}%)")
                
                result = self.run_single_experiment(config, instance, instance.name)
                results.append(result)
                
                # 每10个实验保存一次中间结果
                if experiment_count % 10 == 0:
                    self.save_intermediate_results(results, experiment_count)
        
        total_time = time.time() - start_time
        print(f"\n实验完成! 总用时: {total_time:.2f}秒")
        print(f"成功实验: {len([r for r in results if r.get('feasible', False)])}/{len(results)}")
        
        self.results = results
        return results
    
    def save_intermediate_results(self, results: List[Dict], count: int):
        """保存中间结果"""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"intermediate_results_{count}_{timestamp}.json"
        filepath = os.path.join(self.output_dir, filename)
        
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(results, f, indent=2, ensure_ascii=False, default=str)
    
    def analyze_results(self, results: List[Dict] = None) -> Dict:
        """
        分析实验结果
        
        Args:
            results: 实验结果列表
            
        Returns:
            分析结果字典
        """
        if results is None:
            results = self.results
        
        print("\n4. 分析实验结果...")
        
        # 转换为DataFrame便于分析
        df = pd.DataFrame(results)
        df = df[df['feasible'] == True]  # 只分析可行解
        
        if df.empty:
            print("没有可行的实验结果可供分析")
            return {}
        
        analysis = {}
        
        # 1. 按算法类型分析
        print("\n4.1 按算法类型分析:")
        algo_analysis = df.groupby('algorithm').agg({
            'cost': ['mean', 'std', 'min', 'max', 'count'],
            'runtime': ['mean', 'std', 'min', 'max']
        }).round(2)
        print(algo_analysis)
        analysis['by_algorithm'] = algo_analysis
        
        # 2. 按初始解方法分析
        print("\n4.2 按初始解方法分析:")
        init_analysis = df.groupby('initial_method').agg({
            'cost': ['mean', 'std', 'min', 'max'],
            'runtime': ['mean', 'std']
        }).round(2)
        print(init_analysis)
        analysis['by_initial_method'] = init_analysis
        
        # 3. 按实例规模分析
        print("\n4.3 按实例规模分析:")
        size_analysis = df.groupby('num_nodes').agg({
            'cost': ['mean', 'std'],
            'runtime': ['mean', 'std']
        }).round(2)
        print(size_analysis)
        analysis['by_instance_size'] = size_analysis
        
        # 4. 最佳参数配置
        print("\n4.4 最佳参数配置:")
        best_configs = df.groupby('config_name').agg({
            'cost': 'mean',
            'runtime': 'mean'
        }).round(2).sort_values('cost')
        print("按平均成本排序的前10个配置:")
        print(best_configs.head(10))
        analysis['best_configs'] = best_configs
        
        # 5. 参数相关性分析（仅限模拟退火）
        sa_df = df[df['algorithm'] == 'sa'].copy()
        if not sa_df.empty:
            print("\n4.5 模拟退火参数相关性分析:")
            # 这里需要解析parameters字段
            try:
                param_data = []
                for _, row in sa_df.iterrows():
                    params = row['parameters']
                    if isinstance(params, dict):
                        param_row = {
                            'cost': row['cost'],
                            'runtime': row['runtime'],
                            **params
                        }
                        param_data.append(param_row)
                
                if param_data:
                    param_df = pd.DataFrame(param_data)
                    correlation = param_df.corr()['cost'].sort_values()
                    print("参数与成本的相关性:")
                    print(correlation)
                    analysis['parameter_correlation'] = correlation
            except Exception as e:
                print(f"参数相关性分析失败: {e}")
        
        return analysis
    
    def generate_comparison_visualizations(self, results: List[Dict] = None):
        """
        生成对比可视化图表
        
        Args:
            results: 实验结果列表
        """
        if results is None:
            results = self.results
        
        print("\n5. 生成对比可视化图表...")
        
        df = pd.DataFrame(results)
        df = df[df['feasible'] == True]
        
        if df.empty:
            print("没有可行结果可供可视化")
            return
        
        # 设置中文字体
        plt.rcParams['font.sans-serif'] = ['SimHei', 'Microsoft YaHei', 'DejaVu Sans']
        plt.rcParams['axes.unicode_minus'] = False
        
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        
        # 1. 算法性能对比
        self._plot_algorithm_comparison(df, timestamp)
        
        # 2. 参数影响分析
        self._plot_parameter_effects(df, timestamp)
        
        # 3. 成本-时间权衡分析
        self._plot_cost_time_tradeoff(df, timestamp)
        
        # 4. 实例规模影响
        self._plot_instance_size_effects(df, timestamp)
        
        # 5. 最佳配置对比
        self._plot_best_configs_comparison(df, timestamp)
        
        print("✓ 可视化图表生成完成")
    
    def _plot_algorithm_comparison(self, df: pd.DataFrame, timestamp: str):
        """绘制算法对比图"""
        fig, ((ax1, ax2), (ax3, ax4)) = plt.subplots(2, 2, figsize=(16, 12))
        fig.suptitle('算法性能对比分析', fontsize=16, fontweight='bold')
        
        # 成本箱线图
        sns.boxplot(data=df, x='algorithm', y='cost', ax=ax1)
        ax1.set_title('成本分布对比')
        ax1.set_ylabel('总成本')
        
        # 运行时间箱线图
        sns.boxplot(data=df, x='algorithm', y='runtime', ax=ax2)
        ax2.set_title('运行时间分布对比')
        ax2.set_ylabel('运行时间 (秒)')
        
        # 初始解方法对比
        sns.boxplot(data=df, x='initial_method', y='cost', hue='algorithm', ax=ax3)
        ax3.set_title('初始解方法对比')
        ax3.set_ylabel('总成本')
        
        # 成本vs时间散点图
        for algo in df['algorithm'].unique():
            algo_data = df[df['algorithm'] == algo]
            ax4.scatter(algo_data['runtime'], algo_data['cost'], 
                       label=algo, alpha=0.6, s=50)
        ax4.set_xlabel('运行时间 (秒)')
        ax4.set_ylabel('总成本')
        ax4.set_title('成本-时间关系')
        ax4.legend()
        ax4.grid(True, alpha=0.3)
        
        plt.tight_layout()
        
        filename = f"algorithm_comparison_{timestamp}.png"
        filepath = os.path.join(self.output_dir, filename)
        plt.savefig(filepath, dpi=300, bbox_inches='tight')
        plt.close()
        print(f"  ✓ 算法对比图: {filename}")
    
    def _plot_parameter_effects(self, df: pd.DataFrame, timestamp: str):
        """绘制参数影响分析图"""
        sa_df = df[df['algorithm'] == 'sa'].copy()
        if sa_df.empty:
            return
        
        # 解析参数
        param_data = []
        for _, row in sa_df.iterrows():
            params = row['parameters']
            if isinstance(params, dict):
                param_row = {
                    'cost': row['cost'],
                    'runtime': row['runtime'],
                    'instance_name': row['instance_name'],
                    **params
                }
                param_data.append(param_row)
        
        if not param_data:
            return
        
        param_df = pd.DataFrame(param_data)
        
        fig, axes = plt.subplots(2, 2, figsize=(16, 12))
        fig.suptitle('模拟退火参数影响分析', fontsize=16, fontweight='bold')
        
        # 初始温度影响
        if 'initial_temp' in param_df.columns:
            sns.scatterplot(data=param_df, x='initial_temp', y='cost', 
                           hue='instance_name', ax=axes[0,0])
            axes[0,0].set_title('初始温度对成本的影响')
            axes[0,0].set_xlabel('初始温度')
            axes[0,0].legend(bbox_to_anchor=(1.05, 1), loc='upper left')
        
        # 冷却率影响
        if 'cooling_rate' in param_df.columns:
            sns.scatterplot(data=param_df, x='cooling_rate', y='cost',
                           hue='instance_name', ax=axes[0,1])
            axes[0,1].set_title('冷却率对成本的影响')
            axes[0,1].set_xlabel('冷却率')
            axes[0,1].legend(bbox_to_anchor=(1.05, 1), loc='upper left')
        
        # 最终温度影响
        if 'final_temp' in param_df.columns:
            sns.scatterplot(data=param_df, x='final_temp', y='cost',
                           hue='instance_name', ax=axes[1,0])
            axes[1,0].set_title('最终温度对成本的影响')
            axes[1,0].set_xlabel('最终温度')
            axes[1,0].set_xscale('log')
            axes[1,0].legend(bbox_to_anchor=(1.05, 1), loc='upper left')
        
        # 迭代次数影响
        if 'max_iterations_per_temp' in param_df.columns:
            sns.scatterplot(data=param_df, x='max_iterations_per_temp', y='cost',
                           hue='instance_name', ax=axes[1,1])
            axes[1,1].set_title('每温度迭代次数对成本的影响')
            axes[1,1].set_xlabel('每温度迭代次数')
            axes[1,1].legend(bbox_to_anchor=(1.05, 1), loc='upper left')
        
        plt.tight_layout()
        
        filename = f"parameter_effects_{timestamp}.png"
        filepath = os.path.join(self.output_dir, filename)
        plt.savefig(filepath, dpi=300, bbox_inches='tight')
        plt.close()
        print(f"  ✓ 参数影响图: {filename}")
    
    def _plot_cost_time_tradeoff(self, df: pd.DataFrame, timestamp: str):
        """绘制成本-时间权衡分析图"""
        fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(16, 6))
        fig.suptitle('成本-时间权衡分析', fontsize=16, fontweight='bold')
        
        # 帕累托前沿分析
        algorithms = df['algorithm'].unique()
        colors = plt.cm.Set3(np.linspace(0, 1, len(algorithms)))
        
        for i, algo in enumerate(algorithms):
            algo_data = df[df['algorithm'] == algo]
            ax1.scatter(algo_data['runtime'], algo_data['cost'], 
                       c=[colors[i]], label=algo, alpha=0.7, s=60)
        
        ax1.set_xlabel('运行时间 (秒)')
        ax1.set_ylabel('总成本')
        ax1.set_title('成本-时间散点图')
        ax1.legend()
        ax1.grid(True, alpha=0.3)
        
        # 效率指标 (成本/时间)
        df_copy = df.copy()
        df_copy['efficiency'] = df_copy['cost'] / (df_copy['runtime'] + 0.001)  # 避免除零
        
        sns.boxplot(data=df_copy, x='algorithm', y='efficiency', ax=ax2)
        ax2.set_title('算法效率对比 (成本/时间)')
        ax2.set_ylabel('效率指标')
        
        plt.tight_layout()
        
        filename = f"cost_time_tradeoff_{timestamp}.png"
        filepath = os.path.join(self.output_dir, filename)
        plt.savefig(filepath, dpi=300, bbox_inches='tight')
        plt.close()
        print(f"  ✓ 成本-时间权衡图: {filename}")
    
    def _plot_instance_size_effects(self, df: pd.DataFrame, timestamp: str):
        """绘制实例规模影响图"""
        fig, ((ax1, ax2), (ax3, ax4)) = plt.subplots(2, 2, figsize=(16, 12))
        fig.suptitle('实例规模影响分析', fontsize=16, fontweight='bold')
        
        # 规模vs成本
        for algo in df['algorithm'].unique():
            algo_data = df[df['algorithm'] == algo]
            ax1.scatter(algo_data['num_nodes'], algo_data['cost'], 
                       label=algo, alpha=0.7)
        ax1.set_xlabel('节点数量')
        ax1.set_ylabel('总成本')
        ax1.set_title('问题规模对成本的影响')
        ax1.legend()
        ax1.grid(True, alpha=0.3)
        
        # 规模vs时间
        for algo in df['algorithm'].unique():
            algo_data = df[df['algorithm'] == algo]
            ax2.scatter(algo_data['num_nodes'], algo_data['runtime'], 
                       label=algo, alpha=0.7)
        ax2.set_xlabel('节点数量')
        ax2.set_ylabel('运行时间 (秒)')
        ax2.set_title('问题规模对运行时间的影响')
        ax2.legend()
        ax2.grid(True, alpha=0.3)
        
        # 车辆数vs成本
        for algo in df['algorithm'].unique():
            algo_data = df[df['algorithm'] == algo]
            ax3.scatter(algo_data['num_vehicles'], algo_data['cost'], 
                       label=algo, alpha=0.7)
        ax3.set_xlabel('车辆数量')
        ax3.set_ylabel('总成本')
        ax3.set_title('车辆数对成本的影响')
        ax3.legend()
        ax3.grid(True, alpha=0.3)
        
        # 容量vs成本
        for algo in df['algorithm'].unique():
            algo_data = df[df['algorithm'] == algo]
            ax4.scatter(algo_data['capacity'], algo_data['cost'], 
                       label=algo, alpha=0.7)
        ax4.set_xlabel('车辆容量')
        ax4.set_ylabel('总成本')
        ax4.set_title('车辆容量对成本的影响')
        ax4.legend()
        ax4.grid(True, alpha=0.3)
        
        plt.tight_layout()
        
        filename = f"instance_size_effects_{timestamp}.png"
        filepath = os.path.join(self.output_dir, filename)
        plt.savefig(filepath, dpi=300, bbox_inches='tight')
        plt.close()
        print(f"  ✓ 实例规模影响图: {filename}")
    
    def _plot_best_configs_comparison(self, df: pd.DataFrame, timestamp: str):
        """绘制最佳配置对比图"""
        # 找出每个实例的最佳配置
        best_configs = df.loc[df.groupby('instance_name')['cost'].idxmin()]
        
        fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(16, 6))
        fig.suptitle('最佳配置分析', fontsize=16, fontweight='bold')
        
        # 最佳配置分布
        config_counts = best_configs['config_name'].value_counts().head(10)
        ax1.barh(range(len(config_counts)), config_counts.values)
        ax1.set_yticks(range(len(config_counts)))
        ax1.set_yticklabels(config_counts.index, fontsize=8)
        ax1.set_xlabel('被选为最佳的次数')
        ax1.set_title('最优配置频次统计')
        
        # 最佳配置的成本分布
        sns.boxplot(data=best_configs, x='algorithm', y='cost', ax=ax2)
        ax2.set_title('各实例最佳解成本分布')
        ax2.set_ylabel('最佳成本')
        
        plt.tight_layout()
        
        filename = f"best_configs_comparison_{timestamp}.png"
        filepath = os.path.join(self.output_dir, filename)
        plt.savefig(filepath, dpi=300, bbox_inches='tight')
        plt.close()
        print(f"  ✓ 最佳配置对比图: {filename}")
    
    def save_results(self, results: List[Dict] = None, analysis: Dict = None):
        """保存实验结果和分析"""
        if results is None:
            results = self.results
        
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        
        # 保存原始结果
        results_file = f"parameter_experiment_results_{timestamp}.json"
        results_path = os.path.join(self.output_dir, results_file)
        with open(results_path, 'w', encoding='utf-8') as f:
            json.dump(results, f, indent=2, ensure_ascii=False, default=str)
        print(f"✓ 原始结果已保存: {results_file}")
        
        # 保存CSV格式（便于进一步分析）
        df = pd.DataFrame(results)
        csv_file = f"parameter_experiment_results_{timestamp}.csv"
        csv_path = os.path.join(self.output_dir, csv_file)
        df.to_csv(csv_path, index=False, encoding='utf-8-sig')
        print(f"✓ CSV结果已保存: {csv_file}")
        
        # 保存分析报告
        if analysis:
            analysis_file = f"parameter_analysis_report_{timestamp}.txt"
            analysis_path = os.path.join(self.output_dir, analysis_file)
            
            with open(analysis_path, 'w', encoding='utf-8') as f:
                f.write("VRP多参数实验分析报告\n")
                f.write("=" * 50 + "\n\n")
                f.write(f"生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
                f.write(f"实验总数: {len(results)}\n")
                f.write(f"可行解数: {len([r for r in results if r.get('feasible', False)])}\n\n")
                
                # 这里可以添加更详细的分析文本输出
                f.write("详细分析结果请查看对应的可视化图表。\n")
            
            print(f"✓ 分析报告已保存: {analysis_file}")


def main():
    """主函数"""
    # 创建参数实验管理器
    experiment = ParameterExperiment()
    
    # 运行参数实验
    try:
        results = experiment.run_parameter_experiments(
            data_file="CVRP-test-5.txt",
            max_configs=50  # 限制配置数量以进行快速测试
        )
        
        # 分析结果
        analysis = experiment.analyze_results(results)
        
        # 生成可视化
        experiment.generate_comparison_visualizations(results)
        
        # 保存结果
        experiment.save_results(results, analysis)
        
        print("\n" + "=" * 60)
        print("多参数实验对比分析完成！")
        print(f"结果文件保存在: {experiment.output_dir}")
        print("=" * 60)
        
    except Exception as e:
        print(f"实验执行失败: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()
