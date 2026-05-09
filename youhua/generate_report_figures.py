"""
报告图表生成器
专门用于生成学术报告所需的高质量图表
"""

import os
import sys
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
from datetime import datetime

# 添加src目录到Python路径
sys.path.append(os.path.join(os.path.dirname(__file__), "src"))

from src.vrp_solver import VRPSolver
from src.data_loader import DataLoader
from src.visualization import VRPVisualizer


class ReportGenerator:
    """报告图表生成器"""

    def __init__(self, output_dir: str = "report_figures"):
        self.output_dir = output_dir
        if not os.path.exists(output_dir):
            os.makedirs(output_dir)

        # 设置学术论文风格
        plt.style.use("seaborn-v0_8-whitegrid")
        plt.rcParams.update(
            {
                "font.size": 12,
                "axes.titlesize": 14,
                "axes.labelsize": 12,
                "xtick.labelsize": 10,
                "ytick.labelsize": 10,
                "legend.fontsize": 11,
                "figure.titlesize": 16,
                "font.family": ["Times New Roman", "SimSun"],
                "axes.unicode_minus": False,
            }
        )

        self.colors = ["#1f77b4", "#ff7f0e", "#2ca02c", "#d62728", "#9467bd", "#8c564b"]

    def generate_algorithm_performance_comparison(self, test_file: str):
        """生成算法性能对比图表"""
        print("正在生成算法性能对比图表...")

        # 运行算法对比
        solver = VRPSolver(enable_visualization=False)
        loader = DataLoader()
        instances = loader.load_vrp_file(test_file)

        if not instances:
            print("无法加载测试实例")
            return

        # 测试不同算法配置
        algorithms = [
            {"name": "SA+NN", "algorithm": "sa", "initial": "nn"},
            {"name": "SA+Random", "algorithm": "sa", "initial": "random"},
            {"name": "Greedy+NN", "algorithm": "greedy", "initial": "nn"},
            {"name": "Greedy+Random", "algorithm": "greedy", "initial": "random"},
        ]

        results = []

        for algo in algorithms:
            print(f"测试算法: {algo['name']}")
            algo_results = []

            for i, instance in enumerate(instances[:3]):  # 只测试前3个实例以节省时间
                try:
                    solution, cost, stats = solver.solve_instance(
                        instance, algo["algorithm"], algo["initial"], verbose=False
                    )

                    algo_results.append(
                        {
                            "instance": f"Instance {i}",
                            "cost": cost,
                            "time": stats.get("runtime", 0),
                            "algorithm": algo["name"],
                        }
                    )
                except Exception as e:
                    print(f"算法 {algo['name']} 在实例 {i} 上失败: {e}")
                    continue

            results.extend(algo_results)

        # 绘制对比图
        self._plot_performance_comparison(results)

    def _plot_performance_comparison(self, results):
        """绘制性能对比图"""
        import pandas as pd

        df = pd.DataFrame(results)

        fig, ((ax1, ax2), (ax3, ax4)) = plt.subplots(2, 2, figsize=(14, 10))
        fig.suptitle("VRP算法性能对比分析", fontsize=16, fontweight="bold")

        # 1. 成本对比
        algorithms = df["algorithm"].unique()
        costs_by_algo = [
            df[df["algorithm"] == algo]["cost"].values for algo in algorithms
        ]

        bp1 = ax1.boxplot(costs_by_algo, labels=algorithms, patch_artist=True)
        for patch, color in zip(bp1["boxes"], self.colors):
            patch.set_facecolor(color)
            patch.set_alpha(0.7)

        ax1.set_title("解质量对比 (总距离)", fontweight="bold")
        ax1.set_ylabel("总距离")
        ax1.grid(True, alpha=0.3)

        # 2. 时间对比
        times_by_algo = [
            df[df["algorithm"] == algo]["time"].values for algo in algorithms
        ]

        bp2 = ax2.boxplot(times_by_algo, labels=algorithms, patch_artist=True)
        for patch, color in zip(bp2["boxes"], self.colors):
            patch.set_facecolor(color)
            patch.set_alpha(0.7)

        ax2.set_title("求解时间对比", fontweight="bold")
        ax2.set_ylabel("时间 (秒)")
        ax2.grid(True, alpha=0.3)

        # 3. 成本分布直方图
        for i, algo in enumerate(algorithms):
            algo_costs = df[df["algorithm"] == algo]["cost"]
            ax3.hist(algo_costs, alpha=0.7, label=algo, color=self.colors[i], bins=5)

        ax3.set_title("解质量分布", fontweight="bold")
        ax3.set_xlabel("总距离")
        ax3.set_ylabel("频次")
        ax3.legend()
        ax3.grid(True, alpha=0.3)

        # 4. 时间-质量散点图
        for i, algo in enumerate(algorithms):
            algo_data = df[df["algorithm"] == algo]
            ax4.scatter(
                algo_data["time"],
                algo_data["cost"],
                label=algo,
                alpha=0.8,
                s=80,
                color=self.colors[i],
            )

        ax4.set_title("求解时间与解质量关系", fontweight="bold")
        ax4.set_xlabel("求解时间 (秒)")
        ax4.set_ylabel("总距离")
        ax4.legend()
        ax4.grid(True, alpha=0.3)

        plt.tight_layout()

        # 保存图片
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        save_path = os.path.join(
            self.output_dir, f"algorithm_comparison_{timestamp}.png"
        )
        plt.savefig(save_path, dpi=300, bbox_inches="tight", facecolor="white")
        plt.close()

        print(f"算法性能对比图已保存: {save_path}")
        return save_path

    def generate_solution_visualization(self, test_file: str):
        """生成解的可视化图表"""
        print("正在生成解的可视化图表...")

        loader = DataLoader()
        instances = loader.load_vrp_file(test_file)

        if not instances:
            print("无法加载测试实例")
            return

        # 选择一个代表性实例
        instance = instances[0]  # 使用第一个实例

        solver = VRPSolver(enable_visualization=False)

        # 获取不同算法的解
        algorithms = [
            {"name": "模拟退火算法", "algorithm": "sa", "initial": "nn"},
            {"name": "贪心算法", "algorithm": "greedy", "initial": "nn"},
        ]

        solutions = {}

        for algo in algorithms:
            solution, cost, stats = solver.solve_instance(
                instance, algo["algorithm"], algo["initial"], verbose=False
            )
            solutions[algo["name"]] = {
                "solution": solution,
                "cost": cost,
                "stats": stats,
            }

        # 绘制对比图
        self._plot_solution_comparison(instance, solutions)

    def _plot_solution_comparison(self, instance, solutions):
        """绘制解的对比图"""
        from src.utils import calculate_distance_matrix

        distance_matrix = calculate_distance_matrix(instance.coordinates)

        fig, axes = plt.subplots(1, len(solutions), figsize=(6 * len(solutions), 6))
        if len(solutions) == 1:
            axes = [axes]

        colors = plt.cm.Set3(np.linspace(0, 1, 12))

        for idx, (algo_name, sol_data) in enumerate(solutions.items()):
            ax = axes[idx]
            solution = sol_data["solution"]
            cost = sol_data["cost"]

            # 绘制配送中心
            depot_coord = instance.coordinates[1]
            ax.scatter(
                depot_coord[0],
                depot_coord[1],
                c="red",
                s=200,
                marker="s",
                label="配送中心",
                zorder=5,
                edgecolors="black",
                linewidth=2,
            )

            # 绘制客户点
            customer_coords = [
                (coord[0], coord[1])
                for node, coord in instance.coordinates.items()
                if node != 1
            ]
            customer_x = [coord[0] for coord in customer_coords]
            customer_y = [coord[1] for coord in customer_coords]
            ax.scatter(
                customer_x,
                customer_y,
                c="lightblue",
                s=80,
                marker="o",
                label="客户点",
                zorder=3,
                edgecolors="black",
                linewidth=1,
            )

            # 为客户点添加编号
            for node, coord in instance.coordinates.items():
                if node != 1:
                    demand = instance.demands.get(node, 0)
                    ax.annotate(
                        f"{node}",
                        (coord[0], coord[1]),
                        xytext=(3, 3),
                        textcoords="offset points",
                        fontsize=8,
                        ha="left",
                        va="bottom",
                    )

            # 绘制路径
            for i, route in enumerate(solution):
                if len(route) > 2:
                    color = colors[i % len(colors)]

                    # 绘制路径线条
                    for j in range(len(route) - 1):
                        start_coord = instance.coordinates[route[j]]
                        end_coord = instance.coordinates[route[j + 1]]
                        ax.plot(
                            [start_coord[0], end_coord[0]],
                            [start_coord[1], end_coord[1]],
                            color=color,
                            linewidth=2.5,
                            alpha=0.8,
                        )

                        # 添加方向箭头
                        if j < len(route) - 1:
                            dx = end_coord[0] - start_coord[0]
                            dy = end_coord[1] - start_coord[1]
                            length = np.sqrt(dx**2 + dy**2)
                            if length > 0:
                                ax.arrow(
                                    start_coord[0] + 0.6 * dx,
                                    start_coord[1] + 0.6 * dy,
                                    0.2 * dx,
                                    0.2 * dy,
                                    head_width=2,
                                    head_length=2,
                                    fc=color,
                                    ec=color,
                                    alpha=0.8,
                                    zorder=4,
                                )

            ax.set_title(
                f"{algo_name}\n总距离: {cost:.2f}", fontweight="bold", fontsize=12
            )
            ax.set_xlabel("X坐标")
            ax.set_ylabel("Y坐标")
            ax.grid(True, alpha=0.3)
            ax.legend(loc="upper right", fontsize=9)

            # 设置坐标轴范围
            all_x = [coord[0] for coord in instance.coordinates.values()]
            all_y = [coord[1] for coord in instance.coordinates.values()]
            margin = 0.05 * max(max(all_x) - min(all_x), max(all_y) - min(all_y))
            ax.set_xlim(min(all_x) - margin, max(all_x) + margin)
            ax.set_ylim(min(all_y) - margin, max(all_y) + margin)

        plt.suptitle(
            f"VRP解对比 - {instance.name}", fontsize=14, fontweight="bold", y=0.95
        )
        plt.tight_layout()

        # 保存图片
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        save_path = os.path.join(
            self.output_dir, f"solution_comparison_{timestamp}.png"
        )
        plt.savefig(save_path, dpi=300, bbox_inches="tight", facecolor="white")
        plt.close()

        print(f"解对比图已保存: {save_path}")
        return save_path

    def generate_convergence_analysis(self, test_file: str):
        """生成收敛分析图表"""
        print("正在生成收敛分析图表...")

        loader = DataLoader()
        instances = loader.load_vrp_file(test_file)

        if not instances:
            print("无法加载测试实例")
            return

        instance = instances[0]  # 使用第一个实例
        solver = VRPSolver(enable_visualization=False)

        # 运行模拟退火算法获取收敛数据
        solution, cost, stats = solver.solve_instance(
            instance, "sa", "nn", verbose=False
        )

        if "cost_history" in stats and stats["cost_history"]:
            self._plot_convergence_analysis(stats, instance.name)
        else:
            print("未获得收敛历史数据")

    def _plot_convergence_analysis(self, stats, instance_name):
        """绘制收敛分析图"""
        cost_history = stats["cost_history"]
        temp_history = stats["temperature_history"]

        fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(12, 8))

        iterations = range(len(cost_history))

        # 计算最优解历史
        best_cost_history = []
        best_so_far = float("inf")
        for cost in cost_history:
            if cost < best_so_far:
                best_so_far = cost
            best_cost_history.append(best_so_far)

        # 收敛曲线
        ax1.plot(
            iterations, cost_history, "b-", linewidth=1.5, alpha=0.7, label="当前解"
        )
        ax1.plot(iterations, best_cost_history, "r-", linewidth=2, label="最优解")
        ax1.set_xlabel("迭代次数")
        ax1.set_ylabel("目标函数值")
        ax1.set_title(f"模拟退火算法收敛过程 - {instance_name}", fontweight="bold")
        ax1.legend()
        ax1.grid(True, alpha=0.3)

        # 温度变化
        ax2.semilogy(iterations, temp_history, "g-", linewidth=2, label="温度")
        ax2.set_xlabel("迭代次数")
        ax2.set_ylabel("温度 (对数尺度)")
        ax2.set_title("温度变化曲线", fontweight="bold")
        ax2.legend()
        ax2.grid(True, alpha=0.3)

        plt.tight_layout()

        # 保存图片
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        save_path = os.path.join(
            self.output_dir, f"convergence_analysis_{timestamp}.png"
        )
        plt.savefig(save_path, dpi=300, bbox_inches="tight", facecolor="white")
        plt.close()

        print(f"收敛分析图已保存: {save_path}")
        return save_path

    def generate_complete_report(self, test_file: str):
        """生成完整的报告图表"""
        print("=" * 60)
        print("开始生成完整的学术报告图表")
        print("=" * 60)

        generated_files = []

        try:
            # 1. 算法性能对比
            file1 = self.generate_algorithm_performance_comparison(test_file)
            if file1:
                generated_files.append(file1)

            # 2. 解的可视化对比
            file2 = self.generate_solution_visualization(test_file)
            if file2:
                generated_files.append(file2)

            # 3. 收敛分析
            file3 = self.generate_convergence_analysis(test_file)
            if file3:
                generated_files.append(file3)

            print("\n" + "=" * 60)
            print("报告图表生成完成")
            print("=" * 60)
            print(f"共生成 {len(generated_files)} 个图表文件:")
            for file_path in generated_files:
                print(f"  - {os.path.basename(file_path)}")

            print(f"\n所有图表保存在目录: {self.output_dir}")
            print("建议用于学术报告的图表:")
            print("  1. algorithm_comparison_*.png - 算法性能对比分析")
            print("  2. solution_comparison_*.png - 不同算法解的可视化对比")
            print("  3. convergence_analysis_*.png - 模拟退火算法收敛分析")

        except Exception as e:
            print(f"生成报告图表时发生错误: {str(e)}")
            import traceback

            traceback.print_exc()

        return generated_files


def main():
    """主函数"""
    test_file = "CVRP-test-5.txt"

    if not os.path.exists(test_file):
        print(f"错误: 测试文件 {test_file} 不存在")
        return

    generator = ReportGenerator()
    generator.generate_complete_report(test_file)


if __name__ == "__main__":
    main()
