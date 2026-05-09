"""
Visualization Module
Handles plotting convergence curves and route visualizations
Only saves files, does not display plots
"""

import matplotlib

matplotlib.use("Agg")  # 设置后端为非交互式，避免显示图形
import matplotlib.pyplot as plt
import matplotlib.colors as mcolors
import numpy as np
from typing import List, Tuple, Optional
from .instance import CVRPInstance
from .solution import CVRPSolution

plt.rcParams["font.sans-serif"] = ["SimHei", "Microsoft YaHei"]  # 支持中文显示
plt.rcParams["axes.unicode_minus"] = False  # 正确显示负号


class Visualizer:
    """可视化工具类"""

    @staticmethod
    def plot_convergence(
        convergence_history: List[Tuple[int, float]],
        instance_idx: int,
        reference_value: Optional[float] = None,
        save_path: Optional[str] = None,
    ):
        """绘制收敛曲线"""
        if not convergence_history:
            print("没有收敛历史数据")
            return

        iterations = [x[0] for x in convergence_history]
        distances = [x[1] for x in convergence_history]

        plt.figure(figsize=(12, 8))
        plt.plot(
            iterations, distances, "b-", linewidth=2, alpha=0.8, label="算法收敛曲线"
        )

        # 添加参考值线
        if reference_value:
            plt.axhline(
                y=reference_value,
                color="r",
                linestyle="--",
                linewidth=2,
                alpha=0.7,
                label=f"参考最优值: {reference_value}",
            )

        # 标记最终最优值
        final_distance = distances[-1]
        plt.axhline(
            y=final_distance,
            color="g",
            linestyle=":",
            linewidth=2,
            alpha=0.7,
            label=f"算法最优值: {final_distance}",
        )

        plt.xlabel("迭代次数", fontsize=12)
        plt.ylabel("目标函数值（总距离）", fontsize=12)
        plt.title(
            f"实例 {instance_idx} 模拟退火算法收敛曲线", fontsize=14, fontweight="bold"
        )
        plt.grid(True, alpha=0.3)
        plt.legend(fontsize=11)

        # 设置y轴范围，使图形更清晰
        y_min = min(distances)
        y_max = max(distances)
        y_range = y_max - y_min
        if y_range > 0:
            plt.ylim(y_min - y_range * 0.05, y_max + y_range * 0.05)

        plt.tight_layout()

        if save_path:
            plt.savefig(save_path, dpi=300, bbox_inches="tight")
            print(f"收敛图已保存到: {save_path}")

        plt.close()  # 关闭图形，不显示

    @staticmethod
    def plot_routes(
        instance: CVRPInstance,
        solution: CVRPSolution,
        instance_idx: int,
        save_path: Optional[str] = None,
    ):
        """绘制路径图"""
        if not solution or not solution.routes:
            print("没有有效的解决方案可以绘制")
            return

        plt.figure(figsize=(14, 10))

        # 提取坐标
        coordinates = instance.coordinates
        depot_x, depot_y = coordinates[0]

        # 定义颜色列表
        colors = list(mcolors.TABLEAU_COLORS.values())
        if len(solution.routes) > len(colors):
            colors = colors * ((len(solution.routes) // len(colors)) + 1)

        # 绘制depot
        plt.scatter(
            depot_x,
            depot_y,
            c="red",
            s=200,
            marker="s",
            zorder=5,
            label="仓库/配送中心",
            edgecolors="black",
            linewidth=2,
        )

        # 绘制每条路径
        for route_idx, route in enumerate(solution.routes):
            if not route:  # 跳过空路径
                continue

            color = colors[route_idx % len(colors)]

            # 构建完整路径（包括从depot出发和返回depot）
            full_route = [0] + route + [0]

            # 提取路径坐标
            route_x = [coordinates[node][0] for node in full_route]
            route_y = [coordinates[node][1] for node in full_route]

            # 绘制路径线
            plt.plot(
                route_x,
                route_y,
                c=color,
                linewidth=2,
                alpha=0.8,
                label=f"车辆 {route_idx + 1}",
            )

            # 绘制客户点
            customer_x = [coordinates[node][0] for node in route]
            customer_y = [coordinates[node][1] for node in route]
            plt.scatter(customer_x, customer_y, c=color, s=80, alpha=0.8, zorder=3)

            # 添加客户编号
            for node in route:
                x, y = coordinates[node]
                plt.annotate(
                    str(node),
                    (x, y),
                    xytext=(5, 5),
                    textcoords="offset points",
                    fontsize=8,
                    bbox=dict(boxstyle="round,pad=0.2", facecolor="white", alpha=0.7),
                )

        plt.xlabel("X 坐标", fontsize=12)
        plt.ylabel("Y 坐标", fontsize=12)
        plt.title(
            f"实例 {instance_idx} CVRP路径解决方案\n"
            f"总距离: {solution.total_distance}, 车辆数: {len([r for r in solution.routes if r])}",
            fontsize=14,
            fontweight="bold",
        )
        plt.grid(True, alpha=0.3)
        plt.legend(bbox_to_anchor=(1.05, 1), loc="upper left", fontsize=9)
        plt.axis("equal")  # 保持坐标轴比例一致

        plt.tight_layout()

        if save_path:
            plt.savefig(save_path, dpi=300, bbox_inches="tight")
            print(f"路径图已保存到: {save_path}")

        plt.close()  # 关闭图形，不显示

    @staticmethod
    def plot_solution_comparison(
        results: List[Tuple[int, float, float]], save_path: Optional[str] = None
    ):
        """绘制所有实例的解决方案比较图"""
        if not results:
            return

        instances = [r[0] for r in results]
        algorithm_values = [r[1] for r in results]
        reference_values = [r[2] for r in results]

        x = np.arange(len(instances))
        width = 0.35

        plt.figure(figsize=(12, 8))

        bars1 = plt.bar(
            x - width / 2,
            algorithm_values,
            width,
            label="算法结果",
            alpha=0.8,
            color="skyblue",
        )
        bars2 = plt.bar(
            x + width / 2,
            reference_values,
            width,
            label="参考最优值",
            alpha=0.8,
            color="lightcoral",
        )

        # 添加数值标签
        for bar in bars1:
            height = bar.get_height()
            if height != float("inf"):
                plt.text(
                    bar.get_x() + bar.get_width() / 2.0,
                    height + height * 0.01,
                    f"{int(height)}",
                    ha="center",
                    va="bottom",
                    fontsize=10,
                )

        for bar in bars2:
            height = bar.get_height()
            plt.text(
                bar.get_x() + bar.get_width() / 2.0,
                height + height * 0.01,
                f"{int(height)}",
                ha="center",
                va="bottom",
                fontsize=10,
            )

        plt.xlabel("实例编号", fontsize=12)
        plt.ylabel("目标函数值（总距离）", fontsize=12)
        plt.title("各实例求解结果对比", fontsize=14, fontweight="bold")
        plt.xticks(x, [f"实例 {i}" for i in instances])
        plt.legend(fontsize=11)
        plt.grid(True, alpha=0.3, axis="y")

        plt.tight_layout()

        if save_path:
            plt.savefig(save_path, dpi=300, bbox_inches="tight")
            print(f"结果对比图已保存到: {save_path}")

        plt.close()  # 关闭图形，不显示
