# cvrp_solver.py
import math
import random
import matplotlib.pyplot as plt
from distance_calculator import (
    DistanceCalculator,
    total_distance as calc_total_distance,
)


def euclidean(p1, p2):
    """计算标准欧几里得距离（四舍五入取整）"""
    return int(round(math.hypot(p1[0] - p2[0], p1[1] - p2[1])))


def total_distance(routes, coords, calculator=None):
    """
    计算路线总距离
    如果提供了calculator参数，则使用给定计算器
    否则使用标准欧几里得距离
    """
    if calculator:
        # 使用提供的计算器
        return calc_total_distance(routes, coords, calculator)
    else:
        # 使用原始计算方法
        distance = 0
        for route in routes:
            if len(route) == 0:
                continue
            prev = 0
            for node in route:
                distance += euclidean(coords[prev], coords[node])
                prev = node
            distance += euclidean(coords[prev], coords[0])
        return distance


def generate_initial_solution(n_customers, capacity, demands, coords):
    """使用最近邻启发式生成初始解"""
    routes = []
    unvisited = list(range(1, n_customers + 1))

    while unvisited:
        load = 0
        route = []
        curr = 0  # 从仓库开始

        while unvisited:
            # 找到最近的未访问节点
            nearest = None
            min_dist = float("inf")

            for node in unvisited:
                if load + demands[node] <= capacity:  # 检查容量约束
                    dist = euclidean(coords[curr], coords[node])
                    if dist < min_dist:
                        min_dist = dist
                        nearest = node

            if nearest is None:  # 没有可行的节点
                break

            route.append(nearest)
            load += demands[nearest]
            curr = nearest
            unvisited.remove(nearest)

        if route:  # 只添加非空路径
            routes.append(route)

    return routes


def get_neighbors(solution, demands, capacity):
    """生成邻域解，使用更高效的方法"""
    neighbors = []

    # 限制邻域搜索次数，避免性能问题
    max_neighbors = 10
    attempts = 0

    while len(neighbors) < max_neighbors and attempts < 50:
        attempts += 1
        neighbor_type = random.choice(["swap_within", "swap_between", "relocate"])

        if neighbor_type == "swap_within":
            # 路径内节点交换
            route_idx = random.randint(0, len(solution) - 1)
            route = solution[route_idx]
            if len(route) >= 2:
                i, j = random.sample(range(len(route)), 2)
                new_solution = [route[:] for route in solution]  # 浅拷贝
                new_solution[route_idx][i], new_solution[route_idx][j] = (
                    new_solution[route_idx][j],
                    new_solution[route_idx][i],
                )
                neighbors.append(new_solution)

        elif neighbor_type == "swap_between" and len(solution) >= 2:
            # 路径间节点交换
            i, j = random.sample(range(len(solution)), 2)
            if solution[i] and solution[j]:
                node_i = random.randint(0, len(solution[i]) - 1)
                node_j = random.randint(0, len(solution[j]) - 1)

                # 检查容量约束
                load_i = (
                    sum(demands[node] for node in solution[i])
                    - demands[solution[i][node_i]]
                    + demands[solution[j][node_j]]
                )
                load_j = (
                    sum(demands[node] for node in solution[j])
                    - demands[solution[j][node_j]]
                    + demands[solution[i][node_i]]
                )

                if load_i <= capacity and load_j <= capacity:
                    new_solution = [route[:] for route in solution]
                    new_solution[i][node_i], new_solution[j][node_j] = (
                        new_solution[j][node_j],
                        new_solution[i][node_i],
                    )
                    neighbors.append(new_solution)

        elif neighbor_type == "relocate":
            # 节点重新分配
            from_route = random.randint(0, len(solution) - 1)
            if solution[from_route]:
                node_idx = random.randint(0, len(solution[from_route]) - 1)
                node = solution[from_route][node_idx]

                to_route = random.randint(0, len(solution) - 1)
                if from_route != to_route:
                    target_load = sum(demands[n] for n in solution[to_route])
                    if target_load + demands[node] <= capacity:
                        new_solution = [route[:] for route in solution]
                        new_solution[from_route].pop(node_idx)
                        new_solution[to_route].append(node)
                        # 移除空路径
                        new_solution = [r for r in new_solution if r]
                        neighbors.append(new_solution)

    return neighbors


def simulated_annealing(coords, demands, capacity, config, distance_calculator=None):
    """
    模拟退火算法求解CVRP

    参数：
        coords: 节点坐标列表
        demands: 需求列表
        capacity: 车辆容量限制
        config: 算法参数配置
        distance_calculator: 可选的距离计算器，用于支持不同的距离计算方法

    返回：
        最优解, 最优解成本, 收敛曲线
    """
    T_init = config["T_initial"]
    T_end = config["T_end"]
    alpha = config["alpha"]
    max_iter = config["max_iter"]
    restart_threshold = config["restart_threshold"]

    n_customers = len(coords) - 1
    best_solution = generate_initial_solution(n_customers, capacity, demands, coords)
    best_cost = total_distance(best_solution, coords, distance_calculator)
    current_solution = [route[:] for route in best_solution]  # 浅拷贝
    current_cost = best_cost
    T = T_init
    no_improve = 0
    convergence = [best_cost]

    iteration = 0
    max_total_iterations = 1000  # 限制总迭代次数

    while T > T_end and iteration < max_total_iterations:
        inner_iterations = 0
        while inner_iterations < max_iter and iteration < max_total_iterations:
            iteration += 1
            inner_iterations += 1

            neighbors = get_neighbors(current_solution, demands, capacity)
            if not neighbors:  # 如果没有邻域解，重启
                current_solution = generate_initial_solution(
                    n_customers, capacity, demands, coords
                )
                current_cost = total_distance(current_solution, coords, distance_calculator)
                no_improve = 0
                continue

            next_solution = random.choice(neighbors)
            next_cost = total_distance(next_solution, coords, distance_calculator)
            delta = next_cost - current_cost

            if delta < 0 or (T > 0 and random.random() < math.exp(-delta / T)):
                current_solution = next_solution
                current_cost = next_cost
                if current_cost < best_cost:
                    best_solution = [route[:] for route in current_solution]
                    best_cost = current_cost
                    no_improve = 0
                else:
                    no_improve += 1
            else:
                no_improve += 1

            if no_improve > restart_threshold:
                current_solution = generate_initial_solution(
                    n_customers, capacity, demands, coords
                )
                current_cost = total_distance(current_solution, coords, distance_calculator)
                no_improve = 0

        T *= alpha
        convergence.append(best_cost)

        # 每10次降温输出一次进度
        if len(convergence) % 10 == 0:
            print(f"  温度: {T:.4f}, 当前最优: {best_cost}, 迭代: {iteration}")

    return best_solution, best_cost, convergence


def plot_solution(coords, routes, path):
    """绘制解决方案的路径图"""
    plt.figure(figsize=(10, 8))

    # 设置字体为英文，避免中文乱码
    plt.rcParams["font.family"] = "DejaVu Sans"

    # 不同颜色的线条
    colors = [
        "red",
        "blue",
        "green",
        "orange",
        "purple",
        "brown",
        "pink",
        "gray",
        "cyan",
        "magenta",
    ]

    for i, route in enumerate(routes):
        if not route:  # 跳过空路径
            continue

        color = colors[i % len(colors)]

        # 构建完整路径：仓库 -> 客户 -> 仓库
        x = [coords[0][0]] + [coords[node][0] for node in route] + [coords[0][0]]
        y = [coords[0][1]] + [coords[node][1] for node in route] + [coords[0][1]]

        plt.plot(
            x,
            y,
            marker="o",
            color=color,
            linewidth=2,
            markersize=6,
            label=f"Vehicle {i + 1}",
        )

    # 突出显示仓库
    plt.plot(
        coords[0][0],
        coords[0][1],
        marker="s",
        color="black",
        markersize=12,
        label="Depot",
    )

    plt.title("CVRP Optimal Solution Routes", fontsize=14, fontweight="bold")
    plt.xlabel("X Coordinate")
    plt.ylabel("Y Coordinate")
    plt.legend()
    plt.grid(True, alpha=0.3)
    plt.tight_layout()
    plt.savefig(path, dpi=300, bbox_inches="tight")
    plt.close()


def plot_convergence(convergence, path):
    """绘制收敛曲线"""
    plt.figure(figsize=(10, 6))

    # 设置字体为英文，避免中文乱码
    plt.rcParams["font.family"] = "DejaVu Sans"

    plt.plot(convergence, linewidth=2, color="blue")
    plt.title("Simulated Annealing Convergence Curve", fontsize=14, fontweight="bold")
    plt.xlabel("Iteration")
    plt.ylabel("Total Distance")
    plt.grid(True, alpha=0.3)
    plt.tight_layout()
    plt.savefig(path, dpi=300, bbox_inches="tight")
    plt.close()
