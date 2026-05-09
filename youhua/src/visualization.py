"""
可视化模块
用于生成VRP求解过程和结果的各种图表
"""

from typing import List, Dict, Tuple, Optional
import matplotlib.pyplot as plt
import numpy as np
import os
from datetime import datetime

# 可选依赖
try:
    import seaborn as sns
    import pandas as pd

    HAS_ADVANCED_PLOTS = True
except ImportError:
    sns = None
    pd = None
    HAS_ADVANCED_PLOTS = False


class VRPVisualizer:
    """VRP可视化器"""

    def __init__(self, output_dir: str = "results"):
        """
        初始化可视化器

        Args:
            output_dir: 输出目录
        """
        self.output_dir = output_dir
        if not os.path.exists(output_dir):
            os.makedirs(output_dir)

        # 设置中文字体
        plt.rcParams["font.sans-serif"] = ["SimHei", "Microsoft YaHei", "DejaVu Sans"]
        plt.rcParams["axes.unicode_minus"] = False

        # 设置颜色方案
        self.colors = [
            "#1f77b4",
            "#ff7f0e",
            "#2ca02c",
            "#d62728",
            "#9467bd",
            "#8c564b",
            "#e377c2",
            "#7f7f7f",
            "#bcbd22",
            "#17becf",
        ]

    def plot_vrp_solution(
        self,
        solution: Optional[List[List[int]]] = None,
        coordinates: Optional[Dict[int, Tuple[float, float]]] = None,
        demands: Optional[Dict[int, int]] = None,
        total_cost: float = 0.0,
        save_path: Optional[str] = None,
        title: str = "VRP Solution Visualization",
        # 兼容旧接口的参数
        capacity: Optional[int] = None,
        instance_name: Optional[str] = None,
        total_distance: Optional[float] = None,
    ) -> str:
        """
        绘制VRP解的路径图

        Args:
            solution: 解路径
            coordinates: 节点坐标字典
            demands: 需求量字典
            total_cost: 总成本
            save_path: 保存路径
            title: 图表标题
            capacity: 车辆容量 (兼容参数)
            instance_name: 实例名称 (兼容参数)
            total_distance: 总距离 (兼容参数)

        Returns:
            保存的文件路径
        """
        # 处理兼容性参数
        if total_distance is not None:
            total_cost = total_distance
        if instance_name is not None:
            title = f"{title} - {instance_name}"
        if solution is None:
            raise ValueError("solution参数不能为None")

        if coordinates is None:
            # 生成默认坐标
            coordinates = {}
            for i, route in enumerate(solution):
                for j, node in enumerate(route):
                    if node not in coordinates:
                        coordinates[node] = (float(j + i * 3), float(i))

        if demands is None:
            # 生成默认需求
            demands = {}
            for route in solution:
                for node in route:
                    if node not in demands:
                        demands[node] = 1 if node != 1 else 0

        fig, ax = plt.subplots(1, 1, figsize=(12, 10))

        # 绘制配送中心
        if 1 in coordinates:
            depot_coord = coordinates[1]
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
        customer_x = [coord[0] for node, coord in coordinates.items() if node != 1]
        customer_y = [coord[1] for node, coord in coordinates.items() if node != 1]
        if customer_x and customer_y:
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

        # 绘制路径
        route_info = []
        for i, route in enumerate(solution):
            if len(route) > 2:  # 至少包含起点、一个客户和终点
                color = self.colors[i % len(self.colors)]

                # 计算路径载重
                route_demand = sum(demands.get(node, 0) for node in route if node != 1)

                # 绘制路径线条
                route_coords = [
                    coordinates[node] for node in route if node in coordinates
                ]
                if len(route_coords) > 1:
                    x_coords = [coord[0] for coord in route_coords]
                    y_coords = [coord[1] for coord in route_coords]
                    ax.plot(
                        x_coords,
                        y_coords,
                        color=color,
                        linewidth=2,
                        alpha=0.7,
                        zorder=2,
                    )

                route_info.append(f"车辆{i + 1}: 载重{route_demand}")

        # 添加节点标签
        for node, coord in coordinates.items():
            if node != 1:
                demand = demands.get(node, 0)
                ax.annotate(
                    f"{node}\n({demand})",
                    (coord[0], coord[1]),
                    xytext=(5, 5),
                    textcoords="offset points",
                    fontsize=8,
                    ha="left",
                    va="bottom",
                    bbox=dict(boxstyle="round,pad=0.2", facecolor="white", alpha=0.7),
                )

        # 设置图表属性
        ax.set_title(
            f"{title}\n总成本: {total_cost:.2f}", fontsize=14, fontweight="bold", pad=20
        )
        ax.set_xlabel("X坐标", fontsize=12)
        ax.set_ylabel("Y坐标", fontsize=12)
        ax.legend(loc="upper right", fontsize=10)
        ax.grid(True, alpha=0.3)

        # 添加路径信息文本框
        if route_info:
            info_text = "\n".join(route_info)
            ax.text(
                0.02,
                0.98,
                info_text,
                transform=ax.transAxes,
                verticalalignment="top",
                fontsize=9,
                bbox=dict(boxstyle="round,pad=0.5", facecolor="lightyellow", alpha=0.8),
            )

        plt.tight_layout()

        # 保存图片
        if save_path is None:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"vrp_solution_{timestamp}.png"
            if instance_name:
                filename = f"vrp_solution_{instance_name}_{timestamp}.png"
            save_path = os.path.join(self.output_dir, filename)

        plt.savefig(save_path, dpi=300, bbox_inches="tight", facecolor="white")
        plt.close()

        return save_path

    def plot_convergence_curve(
        self,
        cost_history: List[float],
        temperature_history: Optional[List[float]] = None,
        save_path: Optional[str] = None,
        title: str = "Algorithm Convergence",
        instance_name: Optional[str] = None,
    ) -> str:
        """
        绘制算法收敛曲线

        Args:
            cost_history: 成本历史记录
            temperature_history: 温度历史记录
            save_path: 保存路径
            title: 图表标题
            instance_name: 实例名称

        Returns:
            保存的文件路径
        """
        if temperature_history is None:
            # 单图：只显示成本收敛
            fig, ax = plt.subplots(1, 1, figsize=(12, 6))

            iterations = range(len(cost_history))
            ax.plot(
                iterations,
                cost_history,
                "b-",
                linewidth=2,
                alpha=0.8,
                label="当前解成本",
            )

            # 计算最优解历史
            best_cost_history = []
            best_so_far = float("inf")
            for cost in cost_history:
                if cost < best_so_far:
                    best_so_far = cost
                best_cost_history.append(best_so_far)

            ax.plot(
                iterations, best_cost_history, "r-", linewidth=2, label="最优解成本"
            )
            ax.set_xlabel("迭代次数", fontsize=12)
            ax.set_ylabel("成本", fontsize=12)
            ax.set_title(title, fontsize=14, fontweight="bold")
            ax.legend(fontsize=10)
            ax.grid(True, alpha=0.3)
        else:
            # 双图：成本和温度
            fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(12, 10))

            iterations = range(len(cost_history))

            # 绘制成本收敛曲线
            ax1.plot(
                iterations,
                cost_history,
                "b-",
                linewidth=2,
                alpha=0.8,
                label="当前解成本",
            )

            # 计算最优解历史
            best_cost_history = []
            best_so_far = float("inf")
            for cost in cost_history:
                if cost < best_so_far:
                    best_so_far = cost
                best_cost_history.append(best_so_far)

            ax1.plot(
                iterations, best_cost_history, "r-", linewidth=2, label="最优解成本"
            )
            ax1.set_xlabel("迭代次数", fontsize=12)
            ax1.set_ylabel("成本", fontsize=12)
            ax1.set_title(f"{title} - 成本收敛", fontsize=14, fontweight="bold")
            ax1.legend(fontsize=10)
            ax1.grid(True, alpha=0.3)

            # 绘制温度变化曲线
            temp_iterations = range(len(temperature_history))
            ax2.plot(
                temp_iterations,
                temperature_history,
                "g-",
                linewidth=2,
                alpha=0.8,
                label="温度",
            )
            ax2.set_xlabel("迭代次数", fontsize=12)
            ax2.set_ylabel("温度", fontsize=12)
            ax2.set_title("温度变化曲线", fontsize=14, fontweight="bold")
            ax2.legend(fontsize=10)
            ax2.grid(True, alpha=0.3)
            ax2.set_yscale("log")  # 对数坐标更好地显示温度变化

        plt.tight_layout()

        # 保存图片
        if save_path is None:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"convergence_{timestamp}.png"
            if instance_name:
                filename = f"convergence_{instance_name}_{timestamp}.png"
            save_path = os.path.join(self.output_dir, filename)

        plt.savefig(save_path, dpi=300, bbox_inches="tight", facecolor="white")
        plt.close()

        return save_path

    def plot_algorithm_comparison(
        self, results: Dict[str, List[Dict]], save_path: Optional[str] = None
    ) -> str:
        """
        绘制算法性能对比图（简化版）

        Args:
            results: 不同算法的结果字典
            save_path: 保存路径

        Returns:
            保存的文件路径
        """
        fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12, 6))
        fig.suptitle("算法性能对比", fontsize=16, fontweight="bold")

        algorithms = list(results.keys())
        avg_costs = []
        avg_runtimes = []

        for algorithm in algorithms:
            result_list = results[algorithm]
            costs = [r.get("cost", 0) for r in result_list]
            runtimes = [r.get("statistics", {}).get("runtime", 0) for r in result_list]

            avg_costs.append(np.mean(costs) if costs else 0)
            avg_runtimes.append(np.mean(runtimes) if runtimes else 0)

        # 平均成本对比
        ax1.bar(algorithms, avg_costs, alpha=0.7, color="skyblue")
        ax1.set_title("平均成本对比", fontsize=12, fontweight="bold")
        ax1.set_ylabel("平均成本", fontsize=10)
        ax1.tick_params(axis="x", rotation=45)

        # 平均运行时间对比
        ax2.bar(algorithms, avg_runtimes, alpha=0.7, color="lightcoral")
        ax2.set_title("平均运行时间对比", fontsize=12, fontweight="bold")
        ax2.set_ylabel("平均运行时间 (秒)", fontsize=10)
        ax2.tick_params(axis="x", rotation=45)

        plt.tight_layout()

        if save_path is None:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            save_path = os.path.join(
                self.output_dir, f"algorithm_comparison_{timestamp}.png"
            )

        plt.savefig(save_path, dpi=300, bbox_inches="tight", facecolor="white")
        plt.close()

        return save_path

    def plot_instance_analysis(
        self, results: List[Dict], save_path: Optional[str] = None
    ) -> str:
        """
        绘制实例分析图

        Args:
            results: 实例结果列表
            save_path: 保存路径

        Returns:
            保存的文件路径
        """
        # 准备数据
        instance_names = [r["instance_name"] for r in results]
        costs = [r["cost"] for r in results]
        runtimes = [r["statistics"].get("runtime", 0) for r in results]
        node_counts = [r.get("num_nodes", 0) for r in results]
        vehicle_counts = [r.get("num_vehicles", 0) for r in results]

        fig, ((ax1, ax2), (ax3, ax4)) = plt.subplots(2, 2, figsize=(16, 12))
        fig.suptitle("实例特征分析", fontsize=16, fontweight="bold")

        # 1. 成本分布
        ax1.bar(range(len(instance_names)), costs, alpha=0.7, color="skyblue")
        ax1.set_title("各实例解成本", fontsize=12, fontweight="bold")
        ax1.set_xlabel("实例", fontsize=10)
        ax1.set_ylabel("总成本", fontsize=10)
        ax1.set_xticks(range(len(instance_names)))
        ax1.set_xticklabels(instance_names, rotation=45)

        # 2. 运行时间分布
        ax2.bar(range(len(instance_names)), runtimes, alpha=0.7, color="lightcoral")
        ax2.set_title("各实例求解时间", fontsize=12, fontweight="bold")
        ax2.set_xlabel("实例", fontsize=10)
        ax2.set_ylabel("运行时间 (秒)", fontsize=10)
        ax2.set_xticks(range(len(instance_names)))
        ax2.set_xticklabels(instance_names, rotation=45)

        # 3. 问题规模 vs 成本
        scatter = ax3.scatter(
            node_counts, costs, c=vehicle_counts, cmap="viridis", s=100, alpha=0.7
        )
        ax3.set_xlabel("节点数", fontsize=10)
        ax3.set_ylabel("总成本", fontsize=10)
        ax3.set_title("问题规模与成本关系", fontsize=12, fontweight="bold")

        # 添加颜色条
        cbar = plt.colorbar(scatter, ax=ax3)
        cbar.set_label("车辆数", fontsize=10)

        # 4. 问题规模 vs 时间
        scatter2 = ax4.scatter(
            node_counts, runtimes, c=vehicle_counts, cmap="plasma", s=100, alpha=0.7
        )
        ax4.set_xlabel("节点数", fontsize=10)
        ax4.set_ylabel("运行时间 (秒)", fontsize=10)
        ax4.set_title("问题规模与求解时间关系", fontsize=12, fontweight="bold")

        # 添加颜色条
        cbar2 = plt.colorbar(scatter2, ax=ax4)
        cbar2.set_label("车辆数", fontsize=10)

        plt.tight_layout()

        # 保存图片
        if save_path is None:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            save_path = os.path.join(
                self.output_dir, f"instance_analysis_{timestamp}.png"
            )

        plt.savefig(save_path, dpi=300, bbox_inches="tight", facecolor="white")
        plt.close()

        return save_path


def main():
    """测试可视化功能"""
    # 创建可视化器
    visualizer = VRPVisualizer()

    # 模拟数据
    coordinates = {
        1: (0.0, 0.0),
        2: (1.0, 1.0),
        3: (2.0, 0.0),
        4: (1.0, -1.0),
        5: (-1.0, 1.0),
    }
    solution = [[1, 2, 3, 1], [1, 4, 5, 1]]
    demands = {1: 0, 2: 10, 3: 15, 4: 12, 5: 8}

    # 测试路径绘制
    plot_path = visualizer.plot_vrp_solution(
        solution=solution,
        coordinates=coordinates,
        demands=demands,
        total_cost=10.5,
        title="测试实例",
    )

    print(f"测试图表已保存到: {plot_path}")


if __name__ == "__main__":
    main()
