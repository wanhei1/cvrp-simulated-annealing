"""
可视化模块 - 绘制CVRP解决方案
"""

import matplotlib.pyplot as plt
import matplotlib.colors as mcolors
import numpy as np
from typing import Dict, List, Tuple


class CVRPVisualizer:
    """CVRP可视化器"""

    def __init__(self):
        # 预定义颜色列表
        self.colors = [
            "red",
            "blue",
            "green",
            "orange",
            "purple",
            "brown",
            "pink",
            "gray",
            "olive",
            "cyan",
        ]

    def plot_instance(
        self,
        coordinates: Dict[int, Tuple[float, float]],
        demands: Dict[int, int],
        title: str = "CVRP Instance",
    ):
        """绘制CVRP实例的节点分布

        Args:
            coordinates: 节点坐标字典
            demands: 节点需求字典
            title: 图表标题
        """
        fig, ax = plt.subplots(1, 1, figsize=(10, 8))

        # 分离仓库和客户节点
        depot_coords = []
        customer_coords = []
        customer_demands = []

        for node_id, coord in coordinates.items():
            if demands.get(node_id, 0) == 0:  # 仓库
                depot_coords.append(coord)
            else:  # 客户
                customer_coords.append(coord)
                customer_demands.append(demands[node_id])

        # 绘制客户节点
        if customer_coords:
            x_coords, y_coords = zip(*customer_coords)
            scatter = ax.scatter(
                x_coords,
                y_coords,
                c=customer_demands,
                s=100,
                cmap="YlOrRd",
                alpha=0.7,
                edgecolors="black",
                linewidth=1,
            )

            # 添加需求量标签
            for i, (x, y) in enumerate(customer_coords):
                ax.annotate(
                    f"{customer_demands[i]}",
                    (x, y),
                    xytext=(5, 5),
                    textcoords="offset points",
                    fontsize=8,
                )

            # 添加颜色条
            plt.colorbar(scatter, ax=ax, label="Demand")

        # 绘制仓库
        if depot_coords:
            depot_x, depot_y = zip(*depot_coords)
            ax.scatter(
                depot_x,
                depot_y,
                c="red",
                s=200,
                marker="s",
                edgecolors="black",
                linewidth=2,
                label="Depot",
            )

            # 添加仓库标签
            for x, y in depot_coords:
                ax.annotate(
                    "Depot",
                    (x, y),
                    xytext=(10, 10),
                    textcoords="offset points",
                    fontsize=10,
                    fontweight="bold",
                )

        ax.set_xlabel("X Coordinate")
        ax.set_ylabel("Y Coordinate")
        ax.set_title(title)
        ax.grid(True, alpha=0.3)
        ax.legend()

        plt.tight_layout()
        return fig

    def plot_solution(
        self,
        coordinates: Dict[int, Tuple[float, float]],
        solution: List[List[int]],
        node_ids: List[int],
        total_distance: float = None,
        title: str = "CVRP Solution",
    ):
        """绘制CVRP解决方案

        Args:
            coordinates: 节点坐标字典
            solution: 解决方案路径列表（使用矩阵索引）
            node_ids: 节点ID列表（矩阵索引对应的实际节点ID）
            total_distance: 总距离
            title: 图表标题
        """
        fig, ax = plt.subplots(1, 1, figsize=(12, 10))

        # 绘制所有节点
        x_coords = [coordinates[node_id][0] for node_id in node_ids]
        y_coords = [coordinates[node_id][1] for node_id in node_ids]

        # 仓库通常是第一个节点
        depot_idx = 0
        depot_coord = (x_coords[depot_idx], y_coords[depot_idx])

        # 绘制客户节点
        ax.scatter(
            x_coords[1:],
            y_coords[1:],
            c="lightblue",
            s=80,
            alpha=0.7,
            edgecolors="black",
            linewidth=1,
        )

        # 绘制仓库
        ax.scatter(
            [depot_coord[0]],
            [depot_coord[1]],
            c="red",
            s=200,
            marker="s",
            edgecolors="black",
            linewidth=2,
            label="Depot",
        )

        # 添加节点标签
        for i, node_id in enumerate(node_ids):
            ax.annotate(
                f"{node_id}",
                (x_coords[i], y_coords[i]),
                xytext=(3, 3),
                textcoords="offset points",
                fontsize=8,
            )

        # 绘制路径
        route_legends = []
        for route_idx, route in enumerate(solution):
            if len(route) < 2:
                continue

            color = self.colors[route_idx % len(self.colors)]

            # 构建完整路径（包括返回仓库）
            full_route = [depot_idx] + route + [depot_idx]

            # 绘制路径线段
            for i in range(len(full_route) - 1):
                start_idx = full_route[i]
                end_idx = full_route[i + 1]

                ax.plot(
                    [x_coords[start_idx], x_coords[end_idx]],
                    [y_coords[start_idx], y_coords[end_idx]],
                    color=color,
                    linewidth=2,
                    alpha=0.7,
                )

            route_legends.append(f"Route {route_idx + 1}")

        # 创建图例
        legend_elements = [
            plt.Line2D(
                [0],
                [0],
                color=self.colors[i % len(self.colors)],
                lw=2,
                label=route_legends[i],
            )
            for i in range(len(solution))
        ]
        legend_elements.append(
            plt.scatter(
                [], [], c="red", s=200, marker="s", edgecolors="black", label="Depot"
            )
        )

        ax.legend(handles=legend_elements, loc="upper right")

        # 设置标题
        if total_distance is not None:
            title += f" (Total Distance: {total_distance:.2f})"

        ax.set_xlabel("X Coordinate")
        ax.set_ylabel("Y Coordinate")
        ax.set_title(title)
        ax.grid(True, alpha=0.3)

        plt.tight_layout()
        return fig

    def plot_convergence(
        self,
        iterations: List[int],
        best_distances: List[float],
        title: str = "Algorithm Convergence",
    ):
        """绘制算法收敛曲线

        Args:
            iterations: 迭代次数列表
            best_distances: 每次迭代的最佳距离
            title: 图表标题
        """
        fig, ax = plt.subplots(1, 1, figsize=(10, 6))

        ax.plot(iterations, best_distances, "b-", linewidth=2, marker="o", markersize=4)
        ax.set_xlabel("Iteration")
        ax.set_ylabel("Best Distance")
        ax.set_title(title)
        ax.grid(True, alpha=0.3)

        # 添加最终结果标注
        if best_distances:
            final_distance = best_distances[-1]
            ax.annotate(
                f"Final: {final_distance:.2f}",
                xy=(iterations[-1], final_distance),
                xytext=(10, 10),
                textcoords="offset points",
                bbox=dict(boxstyle="round,pad=0.3", facecolor="yellow", alpha=0.7),
                arrowprops=dict(arrowstyle="->", connectionstyle="arc3,rad=0"),
            )

        plt.tight_layout()
        return fig

    def save_plot(self, fig, filename: str, dpi: int = 300):
        """保存图表到文件

        Args:
            fig: matplotlib图表对象
            filename: 保存文件名
            dpi: 图片分辨率
        """
        fig.savefig(filename, dpi=dpi, bbox_inches="tight")
        print(f"图表已保存到: {filename}")


if __name__ == "__main__":
    # 测试可视化
    visualizer = CVRPVisualizer()

    # 测试数据
    test_coordinates = {
        1: (30, 40),  # 仓库
        2: (37, 52),
        3: (49, 49),
        4: (52, 64),
        5: (31, 62),
    }

    test_demands = {
        1: 0,  # 仓库
        2: 19,
        3: 30,
        4: 16,
        5: 23,
    }

    # 绘制实例
    fig1 = visualizer.plot_instance(test_coordinates, test_demands, "Test Instance")

    # 测试解决方案
    test_solution = [[1, 2], [3, 4]]  # 矩阵索引
    test_node_ids = [1, 2, 3, 4, 5]

    fig2 = visualizer.plot_solution(
        test_coordinates, test_solution, test_node_ids, 150.5, "Test Solution"
    )

    plt.show()
