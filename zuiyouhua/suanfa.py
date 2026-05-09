import json
import random
import math
from huatu import euclidean_distance


def generate_initial_solution(depot, customers, capacity):
    """
    生成CVRP问题的初始解
    使用最近邻启发式算法构造初始路径

    Args:
        depot: 仓库坐标 (x, y)
        customers: 客户列表，每个客户包含 (x, y, demand)
        capacity: 车辆最大载重量

    Returns:
        routes: 初始路径列表，每条路径包含访问的客户点
    """
    routes = []
    remaining_customers = customers.copy()

    while remaining_customers:
        route = []
        current_load = 0
        current_node = depot

        while remaining_customers:
            # 找到距离当前位置最近的客户
            nearest = min(
                remaining_customers, key=lambda x: euclidean_distance(current_node, x)
            )
            # 检查是否能装下该客户的需求
            if current_load + nearest[2] <= capacity:
                route.append(nearest)
                current_load += nearest[2]  # 更新载重
                current_node = nearest  # 移动到该客户位置
                remaining_customers.remove(nearest)
            else:
                break  # 当前车辆装不下，结束该路径
        routes.append(route)
    return routes


def calculate_total_distance(routes, depot):
    """
    计算所有路径的总距离
    每条路径都从仓库出发，访问客户后返回仓库

    Args:
        routes: 路径列表
        depot: 仓库坐标

    Returns:
        total_distance: 所有路径的总距离
    """
    total_distance = 0
    for route in routes:
        # 构建完整路径：仓库 -> 客户们 -> 仓库
        path = [depot] + route + [depot]
        # 计算路径中相邻节点间的距离
        for i in range(len(path) - 1):
            total_distance += euclidean_distance(path[i], path[i + 1])
    return total_distance


def is_feasible(solution, capacity):
    """
    检查解是否满足容量约束
    验证每条路径的总需求量不超过车辆容量

    Args:
        solution: 路径解
        capacity: 车辆容量限制

    Returns:
        bool: 解是否可行
    """
    for route in solution:
        total_demand = sum(customer[2] for customer in route)  # 计算路径总需求
        if total_demand > capacity:
            return False
    return True


def generate_neighbor(solution, capacity):
    max_attempts = 20  # 最大尝试次数
    for _ in range(max_attempts):
        # 创建解的深拷贝
        new_solution = [route.copy() for route in solution]

        # 插入操作：将客户从一个路径移动到另一个路径
        routes_with_customers = [i for i, route in enumerate(new_solution) if route]
        if routes_with_customers:
            r1 = random.choice(routes_with_customers)  # 选择源路径
            # 随机移除一个客户
            customer_idx = random.randint(0, len(new_solution[r1]) - 1)
            customer = new_solution[r1].pop(customer_idx)
            # 选择目标路径并随机插入位置
            r2 = random.randint(0, len(new_solution) - 1)
            pos = random.randint(0, len(new_solution[r2]))
            new_solution[r2].insert(pos, customer)
            # 检查新解是否满足容量约束
            if is_feasible(new_solution, capacity):
                return new_solution

    # 如果所有尝试都失败，返回原解
    return solution


def simulated_annealing(depot, customers, capacity, config):
    """
    模拟退火算法求解CVRP问题

    Args:
        depot: 仓库位置坐标
        customers: 客户列表
        capacity: 车辆容量
        config: 配置文件路径

    Returns:
        best_solution: 最优解
        best_distance: 最优距离
        distances: 收敛过程中的距离记录
    """
    # 读取算法参数配置
    with open(config, "r") as f:
        params = json.load(f)

    T = params["T_initial"]  # 初始温度
    T_final = params["T_final"]  # 终止温度
    alpha = params["alpha"]  # 降温系数
    iterations_per_temp = params["iterations_per_temp"]  # 每个温度的迭代次数
    max_no_improve = params["max_no_improve"]  # 最大无改进次数

    # 初始化解和距离
    current_solution = generate_initial_solution(depot, customers, capacity)
    best_solution = current_solution
    current_distance = calculate_total_distance(current_solution, depot)
    best_distance = current_distance

    # 初始化算法状态变量
    no_improve_count = 0  # 无改进计数器
    iteration = 0  # 总迭代次数
    distances = []  # 记录收敛过程

    # 主循环：温度逐渐降低
    while T > T_final:
        # 在当前温度下进行多次迭代
        for _ in range(iterations_per_temp):
            # 生成邻域解并计算距离
            new_solution = generate_neighbor(current_solution, capacity)
            new_distance = calculate_total_distance(new_solution, depot)
            delta = new_distance - current_distance  # 距离差值

            # 接受准则：更好的解总是接受，较差的解按概率接受
            if delta < 0 or random.random() < math.exp(-delta / T):
                current_solution = new_solution
                current_distance = new_distance
                # 更新最优解
                if new_distance < best_distance:
                    best_solution = new_solution
                    best_distance = new_distance
                    no_improve_count = 0
                else:
                    no_improve_count += 1
            else:
                no_improve_count += 1

            # 重启机制：长时间无改进时重新生成初始解
            if no_improve_count >= max_no_improve:
                current_solution = generate_initial_solution(depot, customers, capacity)
                current_distance = calculate_total_distance(current_solution, depot)
                no_improve_count = 0

            iteration += 1
            distances.append(best_distance)  # 记录当前最优距离

        T *= alpha  # 降温

    return best_solution, best_distance, distances
