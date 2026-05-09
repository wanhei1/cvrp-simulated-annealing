# 导入必要的库
import math
import matplotlib.pyplot as plt
import matplotlib

# 配置matplotlib以支持中文显示
matplotlib.rcParams["font.sans-serif"] = ["SimHei", "Microsoft YaHei", "DejaVu Sans"]
matplotlib.rcParams["axes.unicode_minus"] = False


def euclidean_distance(point1, point2):
    """计算两点之间的欧几里得距离"""
    dx = point1[0] - point2[0]
    dy = point1[1] - point2[1]
    return round(math.sqrt(dx**2 + dy**2))


def plot_convergence(iterations, distances, filename="convergence.png"):
    """绘制算法收敛过程图"""
    plt.figure(figsize=(10, 6))
    plt.plot(iterations, distances)
    plt.xlabel("迭代次数")
    plt.ylabel("总距离")
    plt.title("收敛图")
    plt.grid(True)
    plt.savefig(filename, dpi=300, bbox_inches="tight")
    plt.close()
    print(f"收敛图已保存为 {filename}")


def plot_routes(depot, customers, routes, filename="routes.png"):
    """绘制车辆路径图，显示仓库、客户点和各条路径"""
    plt.figure(figsize=(12, 8))

    # 绘制仓库位置（红色方块）
    plt.scatter(depot[0], depot[1], c="red", s=200, marker="s", label="仓库", zorder=5)

    # 绘制所有客户点（蓝色圆点）
    customer_coords = [(c[0], c[1]) for c in customers]
    if customer_coords:
        x_coords, y_coords = zip(*customer_coords)
        plt.scatter(x_coords, y_coords, c="blue", s=50, label="客户", zorder=3)

    # 为不同路径定义颜色
    colors = ["green", "orange", "purple", "brown", "pink", "gray", "olive", "cyan"]

    # 绘制每条车辆路径
    for i, route in enumerate(routes):
        if route:
            color = colors[i % len(colors)]
            path = [depot] + route + [depot]
            x = [p[0] for p in path]
            y = [p[1] for p in path]
            plt.plot(
                x,
                y,
                color=color,
                linewidth=2,
                marker="o",
                markersize=4,
                label=f"路径 {i + 1}",
                alpha=0.7,
            )

    plt.xlabel("X坐标")
    plt.ylabel("Y坐标")
    plt.title("车辆路径图")
    plt.legend()
    plt.grid(True, alpha=0.3)
    plt.axis("equal")
    plt.savefig(filename, dpi=300, bbox_inches="tight")
    plt.close()
    print(f"路径图已保存为 {filename}")
