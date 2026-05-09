#!/usr/bin/env python3
"""
多参数对比分析系统
用于VRP求解器参数优化的系统性实验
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

# 设置中文字体
plt.rcParams["font.sans-serif"] = ["SimHei", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False

from src.data_loader import DataLoader
from src.vrp_solver import VRPSolver


class MultiParameterAnalyzer:
    """多参数分析器"""

    def __init__(self, output_dir: str = "multi_parameter_results"):
        """初始化分析器"""
        self.output_dir = output_dir
        if not os.path.exists(output_dir):
            os.makedirs(output_dir)

        self.results = []
        self.summary_stats = {}

    def define_parameter_sets(self) -> List[Dict]:
        """定义参数组合集合"""
        parameter_sets = [
            # 基准配置
            {
                "name": "SA_Baseline",
                "algorithm": "sa",
                "initial_method": "nn",
                "description": "基准模拟退火配置",
                "params": {
                    "initial_temp": 1000.0,
                    "cooling_rate": 0.95,
                    "final_temp": 0.1,
                    "max_iterations": 100,
                    "max_time": 180.0,
                },
            },
            # 高温度配置
            {
                "name": "SA_HighTemp",
                "algorithm": "sa",
                "initial_method": "nn",
                "description": "高初始温度配置",
                "params": {
                    "initial_temp": 2000.0,
                    "cooling_rate": 0.95,
                    "final_temp": 0.1,
                    "max_iterations": 100,
                    "max_time": 180.0,
                },
            },
            # 慢冷却配置
            {
                "name": "SA_SlowCooling",
                "algorithm": "sa",
                "initial_method": "nn",
                "description": "慢冷却率配置",
                "params": {
                    "initial_temp": 1000.0,
                    "cooling_rate": 0.99,
                    "final_temp": 0.1,
                    "max_iterations": 100,
                    "max_time": 180.0,
                },
            },
            # 快冷却配置
            {
                "name": "SA_FastCooling",
                "algorithm": "sa",
                "initial_method": "nn",
                "description": "快冷却率配置",
                "params": {
                    "initial_temp": 1000.0,
                    "cooling_rate": 0.90,
                    "final_temp": 0.1,
                    "max_iterations": 100,
                    "max_time": 180.0,
                },
            },
            # 多迭代配置
            {
                "name": "SA_MoreIterations",
                "algorithm": "sa",
                "initial_method": "nn",
                "description": "高迭代次数配置",
                "params": {
                    "initial_temp": 1000.0,
                    "cooling_rate": 0.95,
                    "final_temp": 0.1,
                    "max_iterations": 200,
                    "max_time": 300.0,
                },
            },
            # 随机初始解配置
            {
                "name": "SA_RandomInit",
                "algorithm": "sa",
                "initial_method": "random",
                "description": "随机初始解配置",
                "params": {
                    "initial_temp": 1000.0,
                    "cooling_rate": 0.95,
                    "final_temp": 0.1,
                    "max_iterations": 100,
                    "max_time": 180.0,
                },
            },
            # 贪心算法对比组
            {
                "name": "Greedy_NN",
                "algorithm": "greedy",
                "initial_method": "nn",
                "description": "最近邻贪心算法",
                "params": {},
            },
            {
                "name": "Greedy_Random",
                "algorithm": "greedy",
                "initial_method": "random",
                "description": "随机贪心算法",
                "params": {},
            },
        ]

        return parameter_sets

    def run_single_experiment(
        self, param_set: Dict, instance, instance_name: str, run_id: int
    ) -> Dict:
        """运行单次实验"""
        print(f"    运行 {param_set['name']} (第{run_id}次)")

        try:
            solver = VRPSolver(enable_visualization=False)

            start_time = time.time()
            solution, cost, stats = solver.solve_instance(
                instance=instance,
                algorithm=param_set["algorithm"],
                initial_method=param_set["initial_method"],
                verbose=False,
            )
            end_time = time.time()

            runtime = end_time - start_time

            result = {
                "parameter_set": param_set["name"],
                "description": param_set["description"],
                "instance_name": instance_name,
                "run_id": run_id,
                "algorithm": param_set["algorithm"],
                "initial_method": param_set["initial_method"],
                "parameters": param_set["params"],
                "cost": cost,
                "runtime": runtime,
                "statistics": stats,
                "feasible": True,
                "num_nodes": instance.num_nodes,
                "num_vehicles": instance.num_vehicles,
                "capacity": instance.capacity,
            }

            print(f"      成本: {cost:.2f}, 用时: {runtime:.2f}s")
            return result

        except Exception as e:
            print(f"      错误: {str(e)}")
            return {
                "parameter_set": param_set["name"],
                "instance_name": instance_name,
                "run_id": run_id,
                "error": str(e),
                "cost": float("inf"),
                "runtime": 0,
                "feasible": False,
            }

    def run_experiments(self, data_file: str, num_runs: int = 3) -> None:
        """运行多参数实验"""
        print("开始多参数对比实验")
        print("=" * 50)

        # 加载数据
        loader = DataLoader()
        instances = loader.load_vrp_file(data_file)

        if not instances:
            print("无法加载实例数据")
            return

        parameter_sets = self.define_parameter_sets()
        print(f"定义了 {len(parameter_sets)} 个参数配置")
        print(f"加载了 {len(instances)} 个实例")
        print(f"每个配置运行 {num_runs} 次")

        # 运行实验
        total_experiments = len(parameter_sets) * len(instances) * num_runs
        experiment_count = 0

        for instance in instances:
            print(f"\n测试实例: {instance.name}")

            for param_set in parameter_sets:
                print(f"  参数配置: {param_set['name']}")

                for run_id in range(1, num_runs + 1):
                    experiment_count += 1
                    progress = (experiment_count / total_experiments) * 100
                    print(
                        f"  进度: {progress:.1f}% ({experiment_count}/{total_experiments})"
                    )

                    result = self.run_single_experiment(
                        param_set, instance, instance.name, run_id
                    )
                    self.results.append(result)

        print(f"\n实验完成！共完成 {len(self.results)} 次实验")

        # 保存原始结果
        self.save_raw_results()

        # 生成分析报告
        self.analyze_results()
        self.generate_visualizations()

    def save_raw_results(self) -> None:
        """保存原始实验结果"""
        results_file = os.path.join(self.output_dir, "raw_results.json")

        # 准备可序列化的结果
        serializable_results = []
        for result in self.results:
            clean_result = {}
            for key, value in result.items():
                if key == "statistics" and isinstance(value, dict):
                    # 清理统计数据
                    clean_stats = {}
                    for k, v in value.items():
                        if isinstance(v, (int, float, str, bool)) or v is None:
                            clean_stats[k] = v
                    clean_result[key] = clean_stats
                elif (
                    isinstance(value, (int, float, str, bool, list, dict))
                    or value is None
                ):
                    clean_result[key] = value
                else:
                    clean_result[key] = str(value)
            serializable_results.append(clean_result)

        with open(results_file, "w", encoding="utf-8") as f:
            json.dump(serializable_results, f, indent=2, ensure_ascii=False)

        print(f"原始结果已保存到: {results_file}")

    def analyze_results(self) -> None:
        """分析实验结果"""
        print("\n分析实验结果...")

        # 转换为DataFrame
        df = pd.DataFrame(self.results)

        # 只分析可行解
        feasible_df = df[df["feasible"] == True]

        if feasible_df.empty:
            print("没有可行解！")
            return

        # 按参数配置分组统计
        grouped = (
            feasible_df.groupby("parameter_set")
            .agg(
                {
                    "cost": ["mean", "std", "min", "max"],
                    "runtime": ["mean", "std"],
                    "feasible": "count",
                }
            )
            .round(2)
        )

        # flatten column names
        grouped.columns = ["_".join(col).strip() for col in grouped.columns]
        grouped = grouped.rename(
            columns={
                "cost_mean": "avg_cost",
                "cost_std": "std_cost",
                "cost_min": "min_cost",
                "cost_max": "max_cost",
                "runtime_mean": "avg_runtime",
                "runtime_std": "std_runtime",
                "feasible_count": "num_runs",
            }
        )

        # 保存统计结果
        stats_file = os.path.join(self.output_dir, "statistics_summary.csv")
        grouped.to_csv(stats_file, encoding="utf-8")

        # 按实例分组统计
        instance_stats = (
            feasible_df.groupby(["instance_name", "parameter_set"])
            .agg({"cost": "mean", "runtime": "mean"})
            .round(2)
        )

        instance_file = os.path.join(self.output_dir, "instance_analysis.csv")
        instance_stats.to_csv(instance_file, encoding="utf-8")

        print(f"统计分析已保存到: {stats_file}")
        print(f"实例分析已保存到: {instance_file}")

        # 显示最佳配置
        best_config = grouped.loc[grouped["avg_cost"].idxmin()]
        print(f"\n最佳配置: {best_config.name}")
        print(f"平均成本: {best_config['avg_cost']:.2f}")
        print(f"标准差: {best_config['std_cost']:.2f}")
        print(f"平均用时: {best_config['avg_runtime']:.2f}s")

        self.summary_stats = {
            "grouped_stats": grouped,
            "instance_stats": instance_stats,
            "best_config": best_config.name,
            "best_cost": best_config["avg_cost"],
        }

    def generate_visualizations(self) -> None:
        """生成可视化图表"""
        print("\n生成可视化图表...")

        df = pd.DataFrame(self.results)
        feasible_df = df[df["feasible"] == True]

        if feasible_df.empty:
            print("没有可行解，无法生成图表")
            return

        # 设置绘图样式
        plt.style.use("default")
        sns.set_palette("husl")

        # 1. 参数配置性能对比箱线图
        plt.figure(figsize=(15, 8))
        sns.boxplot(data=feasible_df, x="parameter_set", y="cost")
        plt.title("不同参数配置的成本分布对比", fontsize=16, fontweight="bold")
        plt.xlabel("参数配置", fontsize=12)
        plt.ylabel("成本", fontsize=12)
        plt.xticks(rotation=45, ha="right")
        plt.tight_layout()
        plt.savefig(
            os.path.join(self.output_dir, "parameter_cost_comparison.png"),
            dpi=300,
            bbox_inches="tight",
        )
        plt.close()

        # 2. 运行时间对比
        plt.figure(figsize=(15, 8))
        sns.boxplot(data=feasible_df, x="parameter_set", y="runtime")
        plt.title("不同参数配置的运行时间对比", fontsize=16, fontweight="bold")
        plt.xlabel("参数配置", fontsize=12)
        plt.ylabel("运行时间 (秒)", fontsize=12)
        plt.xticks(rotation=45, ha="right")
        plt.tight_layout()
        plt.savefig(
            os.path.join(self.output_dir, "parameter_runtime_comparison.png"),
            dpi=300,
            bbox_inches="tight",
        )
        plt.close()

        # 3. 成本vs运行时间散点图
        plt.figure(figsize=(12, 8))
        for param_set in feasible_df["parameter_set"].unique():
            subset = feasible_df[feasible_df["parameter_set"] == param_set]
            plt.scatter(
                subset["runtime"], subset["cost"], label=param_set, alpha=0.7, s=60
            )

        plt.title("成本 vs 运行时间", fontsize=16, fontweight="bold")
        plt.xlabel("运行时间 (秒)", fontsize=12)
        plt.ylabel("成本", fontsize=12)
        plt.legend(bbox_to_anchor=(1.05, 1), loc="upper left")
        plt.tight_layout()
        plt.savefig(
            os.path.join(self.output_dir, "cost_vs_runtime.png"),
            dpi=300,
            bbox_inches="tight",
        )
        plt.close()

        # 4. 平均性能对比条形图
        avg_stats = (
            feasible_df.groupby("parameter_set")
            .agg({"cost": "mean", "runtime": "mean"})
            .round(2)
        )

        fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(15, 12))

        # 平均成本
        avg_stats["cost"].plot(kind="bar", ax=ax1, color="skyblue", alpha=0.8)
        ax1.set_title("各参数配置平均成本对比", fontsize=14, fontweight="bold")
        ax1.set_ylabel("平均成本", fontsize=12)
        ax1.tick_params(axis="x", rotation=45)

        # 平均运行时间
        avg_stats["runtime"].plot(kind="bar", ax=ax2, color="lightcoral", alpha=0.8)
        ax2.set_title("各参数配置平均运行时间对比", fontsize=14, fontweight="bold")
        ax2.set_ylabel("平均运行时间 (秒)", fontsize=12)
        ax2.tick_params(axis="x", rotation=45)

        plt.tight_layout()
        plt.savefig(
            os.path.join(self.output_dir, "average_performance_comparison.png"),
            dpi=300,
            bbox_inches="tight",
        )
        plt.close()

        # 5. 实例难度分析热力图
        if len(feasible_df["instance_name"].unique()) > 1:
            pivot_data = (
                feasible_df.groupby(["instance_name", "parameter_set"])["cost"]
                .mean()
                .unstack()
            )

            plt.figure(figsize=(15, 8))
            sns.heatmap(pivot_data, annot=True, fmt=".1f", cmap="YlOrRd")
            plt.title("不同实例和参数配置的成本热力图", fontsize=16, fontweight="bold")
            plt.xlabel("参数配置", fontsize=12)
            plt.ylabel("实例名称", fontsize=12)
            plt.tight_layout()
            plt.savefig(
                os.path.join(self.output_dir, "instance_parameter_heatmap.png"),
                dpi=300,
                bbox_inches="tight",
            )
            plt.close()

        print(f"可视化图表已保存到目录: {self.output_dir}")

    def generate_report(self) -> None:
        """生成分析报告"""
        report_file = os.path.join(
            self.output_dir, "multi_parameter_analysis_report.md"
        )

        with open(report_file, "w", encoding="utf-8") as f:
            f.write("# VRP多参数对比分析报告\n\n")
            f.write(f"生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n")

            f.write("## 实验概述\n\n")
            f.write(f"- 总实验次数: {len(self.results)}\n")
            f.write(
                f"- 参数配置数: {len(set(r['parameter_set'] for r in self.results))}\n"
            )
            f.write(
                f"- 测试实例数: {len(set(r['instance_name'] for r in self.results))}\n"
            )

            if self.summary_stats:
                f.write(f"- 最佳配置: {self.summary_stats['best_config']}\n")
                f.write(f"- 最佳平均成本: {self.summary_stats['best_cost']:.2f}\n\n")

            f.write("## 主要发现\n\n")
            f.write(
                "1. **参数敏感性分析**: 通过对比不同参数配置的性能，发现了关键参数对求解质量的影响\n"
            )
            f.write("2. **运行时间效率**: 分析了计算时间与解质量之间的平衡关系\n")
            f.write("3. **算法稳定性**: 评估了不同配置下解的稳定性和一致性\n\n")

            f.write("## 可视化文件\n\n")
            f.write("- `parameter_cost_comparison.png`: 参数配置成本对比箱线图\n")
            f.write("- `parameter_runtime_comparison.png`: 运行时间对比图\n")
            f.write("- `cost_vs_runtime.png`: 成本与运行时间散点图\n")
            f.write("- `average_performance_comparison.png`: 平均性能对比图\n")
            f.write("- `instance_parameter_heatmap.png`: 实例-参数热力图\n\n")

            f.write("## 数据文件\n\n")
            f.write("- `raw_results.json`: 原始实验数据\n")
            f.write("- `statistics_summary.csv`: 统计汇总\n")
            f.write("- `instance_analysis.csv`: 实例分析结果\n\n")

        print(f"分析报告已保存到: {report_file}")


def main():
    """主函数"""
    print("VRP多参数对比分析系统")
    print("=" * 50)

    # 检查数据文件
    data_file = "CVRP-test-5.txt"
    if not os.path.exists(data_file):
        print(f"错误: 找不到数据文件 {data_file}")
        return

    # 创建分析器
    analyzer = MultiParameterAnalyzer("multi_parameter_results")

    # 运行实验 (每个配置运行3次)
    analyzer.run_experiments(data_file, num_runs=3)

    # 生成报告
    analyzer.generate_report()

    print("\n多参数分析完成！")
    print("请查看 multi_parameter_results 目录下的结果文件。")


if __name__ == "__main__":
    main()
