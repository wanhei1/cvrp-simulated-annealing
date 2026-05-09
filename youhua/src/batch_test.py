"""
批量测试脚本
用于测试多个VRP实例并比较不同算法的性能
"""

import os
import sys
import time
import json
from typing import List, Dict
import matplotlib.pyplot as plt

# 添加src目录到Python路径
sys.path.append(os.path.join(os.path.dirname(__file__), "src"))

from src.vrp_solver import VRPSolver


class BatchTester:
    """批量测试器"""

    def __init__(self):
        self.solver = VRPSolver()

    def run_comparison_test(self, test_file: str, output_dir: str = "results"):
        """
        运行对比测试，比较不同算法和初始化方法的性能

        Args:
            test_file: 测试文件路径
            output_dir: 输出目录
        """
        if not os.path.exists(output_dir):
            os.makedirs(output_dir)  # 测试配置 - 仅模拟退火算法
        configs = [
            {"algorithm": "sa", "initial": "nn", "name": "模拟退火+最近邻"},
            {"algorithm": "sa", "initial": "random", "name": "模拟退火+随机"},
        ]

        all_results = {}

        print(f"开始批量测试...")
        print(f"测试文件: {test_file}")
        print(f"输出目录: {output_dir}")
        print(f"测试配置数: {len(configs)}")

        for config in configs:
            print(f"\n{'=' * 60}")
            print(f"测试配置: {config['name']}")
            print(f"{'=' * 60}")

            start_time = time.time()

            try:
                results = self.solver.solve_file(
                    file_path=test_file,
                    algorithm=config["algorithm"],
                    initial_method=config["initial"],
                    output_file=os.path.join(
                        output_dir,
                        f"results_{config['algorithm']}_{config['initial']}.txt",
                    ),
                )

                config_time = time.time() - start_time

                # 计算统计信息
                if results:
                    costs = [r["cost"] for r in results]
                    runtimes = [r["statistics"].get("runtime", 0) for r in results]
                    feasible_count = sum(1 for r in results if r["feasible"])

                    summary = {
                        "config_name": config["name"],
                        "algorithm": config["algorithm"],
                        "initial_method": config["initial"],
                        "total_instances": len(results),
                        "feasible_instances": feasible_count,
                        "avg_cost": sum(costs) / len(costs) if costs else 0,
                        "min_cost": min(costs) if costs else 0,
                        "max_cost": max(costs) if costs else 0,
                        "avg_runtime": sum(runtimes) / len(runtimes) if runtimes else 0,
                        "total_config_time": config_time,
                        "detailed_results": results,
                    }

                    all_results[config["name"]] = summary

                    print(f"配置完成: {config['name']}")
                    print(f"  处理实例数: {len(results)}")
                    print(f"  可行解数: {feasible_count}")
                    print(f"  平均成本: {summary['avg_cost']:.2f}")
                    print(f"  平均运行时间: {summary['avg_runtime']:.2f}s")
                    print(f"  配置总用时: {config_time:.2f}s")
                else:
                    print(f"配置 {config['name']} 没有获得有效结果")

            except Exception as e:
                print(f"配置 {config['name']} 运行时出错: {str(e)}")
                continue

        # 生成对比报告
        self._generate_comparison_report(all_results, output_dir)

        # 生成图表
        self._generate_charts(all_results, output_dir)

        # 生成完整的可视化报告
        if all_results:
            self._generate_visualization_report(all_results, output_dir)

        return all_results

    def _generate_comparison_report(self, results: Dict, output_dir: str):
        """生成对比报告"""
        report_file = os.path.join(output_dir, "comparison_report.txt")

        try:
            with open(report_file, "w", encoding="utf-8") as f:
                f.write("VRP算法性能对比报告\n")
                f.write("=" * 60 + "\n\n")

                # 总体对比
                f.write("总体性能对比:\n")
                f.write("-" * 40 + "\n")
                f.write(
                    f"{'配置名称':<20} {'平均成本':<12} {'平均时间(s)':<12} {'可行解率':<10}\n"
                )
                f.write("-" * 60 + "\n")

                for config_name, data in results.items():
                    feasible_rate = data["feasible_instances"] / max(
                        1, data["total_instances"]
                    )
                    f.write(
                        f"{config_name:<20} {data['avg_cost']:<12.2f} "
                        f"{data['avg_runtime']:<12.2f} {feasible_rate:<10.2%}\n"
                    )

                f.write("\n\n")

                # 详细分析
                f.write("详细分析:\n")
                f.write("-" * 40 + "\n")

                for config_name, data in results.items():
                    f.write(f"\n{config_name}:\n")
                    f.write(f"  总实例数: {data['total_instances']}\n")
                    f.write(f"  可行解数: {data['feasible_instances']}\n")
                    f.write(f"  平均成本: {data['avg_cost']:.2f}\n")
                    f.write(f"  最小成本: {data['min_cost']:.2f}\n")
                    f.write(f"  最大成本: {data['max_cost']:.2f}\n")
                    f.write(f"  平均运行时间: {data['avg_runtime']:.2f}s\n")
                    f.write(f"  配置总用时: {data['total_config_time']:.2f}s\n")

                # 推荐算法
                f.write("\n\n算法推荐:\n")
                f.write("-" * 40 + "\n")

                if results:
                    # 按平均成本排序
                    sorted_by_cost = sorted(
                        results.items(), key=lambda x: x[1]["avg_cost"]
                    )
                    f.write(
                        f"成本最优: {sorted_by_cost[0][0]} (平均成本: {sorted_by_cost[0][1]['avg_cost']:.2f})\n"
                    )

                    # 按运行时间排序
                    sorted_by_time = sorted(
                        results.items(), key=lambda x: x[1]["avg_runtime"]
                    )
                    f.write(
                        f"速度最快: {sorted_by_time[0][0]} (平均时间: {sorted_by_time[0][1]['avg_runtime']:.2f}s)\n"
                    )

                    # 按可行解率排序
                    sorted_by_feasible = sorted(
                        results.items(),
                        key=lambda x: x[1]["feasible_instances"]
                        / max(1, x[1]["total_instances"]),
                        reverse=True,
                    )
                    feasible_rate = sorted_by_feasible[0][1][
                        "feasible_instances"
                    ] / max(1, sorted_by_feasible[0][1]["total_instances"])
                    f.write(
                        f"可行性最好: {sorted_by_feasible[0][0]} (可行解率: {feasible_rate:.2%})\n"
                    )

        except Exception as e:
            print(f"生成对比报告时出错: {str(e)}")

    def _generate_charts(self, results: Dict, output_dir: str):
        """生成性能对比图表"""
        try:
            import matplotlib.pyplot as plt

            plt.rcParams["font.sans-serif"] = [
                "SimHei",
                "Arial Unicode MS",
                "sans-serif",
            ]
            plt.rcParams["axes.unicode_minus"] = False

            if not results:
                return

            config_names = list(results.keys())
            avg_costs = [results[name]["avg_cost"] for name in config_names]
            avg_runtimes = [results[name]["avg_runtime"] for name in config_names]
            feasible_rates = [
                results[name]["feasible_instances"]
                / max(1, results[name]["total_instances"])
                for name in config_names
            ]

            # 创建子图
            fig, ((ax1, ax2), (ax3, ax4)) = plt.subplots(2, 2, figsize=(15, 12))
            fig.suptitle("VRP算法性能对比", fontsize=16, fontweight="bold")

            # 平均成本对比
            bars1 = ax1.bar(
                range(len(config_names)),
                avg_costs,
                color=["#FF6B6B", "#4ECDC4", "#45B7D1", "#96CEB4"],
            )
            ax1.set_title("平均成本对比")
            ax1.set_xlabel("算法配置")
            ax1.set_ylabel("平均成本")
            ax1.set_xticks(range(len(config_names)))
            ax1.set_xticklabels(
                [name.replace("+", "\n") for name in config_names],
                rotation=0,
                ha="center",
            )

            # 添加数值标签
            for i, bar in enumerate(bars1):
                height = bar.get_height()
                ax1.text(
                    bar.get_x() + bar.get_width() / 2.0,
                    height + height * 0.01,
                    f"{height:.1f}",
                    ha="center",
                    va="bottom",
                )

            # 平均运行时间对比
            bars2 = ax2.bar(
                range(len(config_names)),
                avg_runtimes,
                color=["#FF6B6B", "#4ECDC4", "#45B7D1", "#96CEB4"],
            )
            ax2.set_title("平均运行时间对比")
            ax2.set_xlabel("算法配置")
            ax2.set_ylabel("平均运行时间 (秒)")
            ax2.set_xticks(range(len(config_names)))
            ax2.set_xticklabels(
                [name.replace("+", "\n") for name in config_names],
                rotation=0,
                ha="center",
            )

            # 添加数值标签
            for i, bar in enumerate(bars2):
                height = bar.get_height()
                ax2.text(
                    bar.get_x() + bar.get_width() / 2.0,
                    height + height * 0.01,
                    f"{height:.2f}",
                    ha="center",
                    va="bottom",
                )

            # 可行解率对比
            bars3 = ax3.bar(
                range(len(config_names)),
                [rate * 100 for rate in feasible_rates],
                color=["#FF6B6B", "#4ECDC4", "#45B7D1", "#96CEB4"],
            )
            ax3.set_title("可行解率对比")
            ax3.set_xlabel("算法配置")
            ax3.set_ylabel("可行解率 (%)")
            ax3.set_xticks(range(len(config_names)))
            ax3.set_xticklabels(
                [name.replace("+", "\n") for name in config_names],
                rotation=0,
                ha="center",
            )
            ax3.set_ylim(0, 105)

            # 添加数值标签
            for i, bar in enumerate(bars3):
                height = bar.get_height()
                ax3.text(
                    bar.get_x() + bar.get_width() / 2.0,
                    height + 1,
                    f"{height:.1f}%",
                    ha="center",
                    va="bottom",
                )

            # 综合评分雷达图 (简化为条形图)
            # 计算综合评分 (成本越低越好，时间越短越好，可行解率越高越好)
            max_cost = max(avg_costs) if avg_costs else 1
            max_time = max(avg_runtimes) if avg_runtimes else 1

            scores = []
            for i, name in enumerate(config_names):
                cost_score = (1 - avg_costs[i] / max_cost) * 100 if max_cost > 0 else 0
                time_score = (
                    (1 - avg_runtimes[i] / max_time) * 100 if max_time > 0 else 0
                )
                feasible_score = feasible_rates[i] * 100

                # 综合评分 (权重: 成本50%, 时间30%, 可行性20%)
                overall_score = (
                    cost_score * 0.5 + time_score * 0.3 + feasible_score * 0.2
                )
                scores.append(overall_score)

            bars4 = ax4.bar(
                range(len(config_names)),
                scores,
                color=["#FF6B6B", "#4ECDC4", "#45B7D1", "#96CEB4"],
            )
            ax4.set_title("综合评分")
            ax4.set_xlabel("算法配置")
            ax4.set_ylabel("综合评分")
            ax4.set_xticks(range(len(config_names)))
            ax4.set_xticklabels(
                [name.replace("+", "\n") for name in config_names],
                rotation=0,
                ha="center",
            )

            # 添加数值标签
            for i, bar in enumerate(bars4):
                height = bar.get_height()
                ax4.text(
                    bar.get_x() + bar.get_width() / 2.0,
                    height + height * 0.01,
                    f"{height:.1f}",
                    ha="center",
                    va="bottom",
                )

            plt.tight_layout()
            plt.savefig(
                os.path.join(output_dir, "performance_comparison.png"),
                dpi=300,
                bbox_inches="tight",
            )
            print(
                f"性能对比图表已保存到: {os.path.join(output_dir, 'performance_comparison.png')}"
            )

        except ImportError:
            print("matplotlib未安装，跳过图表生成")
        except Exception as e:
            print(f"生成图表时出错: {str(e)}")

    def _generate_visualization_report(self, all_results: Dict, output_dir: str):
        """生成完整的可视化报告"""
        try:
            from visualization import VRPVisualizer

            visualizer = VRPVisualizer(output_dir)

            # 获取第一个实例的详细信息用于路径可视化
            first_result = None
            coordinates = None
            demands = None
            capacity = 0

            for config_name, data in all_results.items():
                if (
                    isinstance(data, dict)
                    and "detailed_results" in data
                    and data["detailed_results"]
                ):
                    first_result = data["detailed_results"][0]
                    break

            if first_result:
                # 从数据加载器获取实例详细信息
                from data_loader import DataLoader

                loader = DataLoader()

                # 假设我们能够从结果中重新构建坐标和需求信息
                # 这里需要根据实际情况调整
                print("正在生成完整的可视化报告...")

                # 生成算法对比的详细图表
                comparison_results = {}
                for config_name, data in all_results.items():
                    if isinstance(data, dict) and "detailed_results" in data:
                        comparison_results[config_name] = data["detailed_results"]

                if comparison_results:
                    plot_path = visualizer.plot_algorithm_comparison(comparison_results)
                    print(f"算法对比图已保存: {plot_path}")

                # 生成实例分析图
                all_instance_results = []
                for config_name, data in all_results.items():
                    if isinstance(data, dict) and "detailed_results" in data:
                        all_instance_results.extend(data["detailed_results"])
                        break

                if all_instance_results:
                    analysis_path = visualizer.plot_instance_analysis(
                        all_instance_results
                    )
                    print(f"实例分析图已保存: {analysis_path}")

                print("可视化报告生成完成！")

        except ImportError:
            print("可视化模块未正确导入，跳过可视化报告生成")
        except Exception as e:
            print(f"生成可视化报告时出错: {str(e)}")
            import traceback

            traceback.print_exc()


def main():
    """主函数"""
    import argparse

    parser = argparse.ArgumentParser(description="VRP批量测试工具")
    parser.add_argument("test_file", help="测试文件路径")
    parser.add_argument(
        "--output_dir", "-o", default="results", help="输出目录 (默认: results)"
    )

    args = parser.parse_args()

    if not os.path.exists(args.test_file):
        print(f"错误: 测试文件 '{args.test_file}' 不存在")
        return

    tester = BatchTester()

    try:
        results = tester.run_comparison_test(args.test_file, args.output_dir)

        if results:
            print(f"\n批量测试完成!")
            print(f"结果保存在目录: {args.output_dir}")
            print(f"请查看 comparison_report.txt 获取详细对比分析")
        else:
            print("\n批量测试未获得有效结果")

    except Exception as e:
        print(f"批量测试时发生错误: {str(e)}")
        import traceback

        traceback.print_exc()


if __name__ == "__main__":
    # 如果没有命令行参数，使用默认测试
    if len(sys.argv) == 1:
        test_file = "CVRP-test-5.txt"
        if os.path.exists(test_file):
            print("使用默认测试文件进行批量测试...")
            tester = BatchTester()
            tester.run_comparison_test(test_file)
        else:
            print(f"默认测试文件 {test_file} 不存在")
            print("用法: python batch_test.py <测试文件> [--output_dir 输出目录]")
    else:
        main()
