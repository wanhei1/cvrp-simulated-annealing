"""
工具函数模块
包含VRP求解过程中需要的各种工具函数
"""

import math
import random
from typing import List, Tuple, Dict
import numpy as np


def euclidean_distance(
    coord1: Tuple[float, float], coord2: Tuple[float, float]
) -> float:
    """
    计算两点间的欧氏距离

    Args:
        coord1: 点1坐标 (x, y)
        coord2: 点2坐标 (x, y)

    Returns:
        欧氏距离
    """
    return math.sqrt((coord1[0] - coord2[0]) ** 2 + (coord1[1] - coord2[1]) ** 2)


def calculate_distance_matrix(
    coordinates: Dict[int, Tuple[float, float]],
) -> Dict[Tuple[int, int], float]:
    """
    计算所有节点间的距离矩阵

    Args:
        coordinates: 节点坐标字典 {node_id: (x, y)}

    Returns:
        距离矩阵 {(node1, node2): distance}
    """
    distance_matrix = {}
    nodes = list(coordinates.keys())

    for i in range(len(nodes)):
        for j in range(len(nodes)):
            node1, node2 = nodes[i], nodes[j]
            if i == j:
                distance_matrix[(node1, node2)] = 0.0
            else:
                dist = euclidean_distance(coordinates[node1], coordinates[node2])
                distance_matrix[(node1, node2)] = dist

    return distance_matrix


def calculate_route_distance(
    route: List[int], distance_matrix: Dict[Tuple[int, int], float]
) -> float:
    """
    计算单条路径的总距离

    Args:
        route: 路径节点列表，包含起点和终点
        distance_matrix: 距离矩阵

    Returns:
        路径总距离
    """
    if len(route) < 2:
        return 0.0

    total_distance = 0.0
    for i in range(len(route) - 1):
        total_distance += distance_matrix[(route[i], route[i + 1])]

    return total_distance


def calculate_total_distance(
    routes: List[List[int]], distance_matrix: Dict[Tuple[int, int], float]
) -> float:
    """
    计算所有路径的总距离

    Args:
        routes: 所有路径列表
        distance_matrix: 距离矩阵

    Returns:
        总距离
    """
    total_distance = 0.0
    for route in routes:
        if len(route) > 2:  # 至少包含起点、一个客户点和终点
            total_distance += calculate_route_distance(route, distance_matrix)

    return total_distance


def calculate_route_demand(route: List[int], demands: Dict[int, int]) -> int:
    """
    计算路径的总需求量

    Args:
        route: 路径节点列表
        demands: 需求量字典

    Returns:
        路径总需求量
    """
    total_demand = 0
    for node in route:
        if node in demands:
            total_demand += demands[node]
    return total_demand


def is_route_feasible(route: List[int], demands: Dict[int, int], capacity: int) -> bool:
    """
    检查路径是否满足容量约束

    Args:
        route: 路径节点列表
        demands: 需求量字典
        capacity: 车辆容量

    Returns:
        是否可行
    """
    return calculate_route_demand(route, demands) <= capacity


def is_solution_feasible(
    routes: List[List[int]], demands: Dict[int, int], capacity: int
) -> bool:
    """
    检查解是否可行

    Args:
        routes: 所有路径
        demands: 需求量字典
        capacity: 车辆容量

    Returns:
        是否可行
    """
    # 检查每条路径的容量约束
    for route in routes:
        if not is_route_feasible(route, demands, capacity):
            return False

    # 检查所有客户是否都被访问且只被访问一次
    visited_customers = set()
    for route in routes:
        for node in route:
            if node != 1:  # 假设节点1是配送中心
                if node in visited_customers:
                    return False  # 客户被重复访问
                visited_customers.add(node)

    # 检查是否所有客户都被访问
    all_customers = set(
        node for node in demands.keys() if node != 1 and demands[node] > 0
    )
    return visited_customers == all_customers


def generate_nearest_neighbor_solution(
    coordinates: Dict[int, Tuple[float, float]],
    demands: Dict[int, int],
    capacity: int,
    num_vehicles: int,
) -> List[List[int]]:
    """
    使用最近邻算法生成初始解

    Args:
        coordinates: 节点坐标
        demands: 需求量
        capacity: 车辆容量
        num_vehicles: 车辆数量

    Returns:
        初始路径解
    """
    depot = 1  # 配送中心
    customers = [node for node in demands.keys() if node != depot and demands[node] > 0]
    unvisited = set(customers)
    routes = []

    distance_matrix = calculate_distance_matrix(coordinates)

    for vehicle in range(num_vehicles):
        if not unvisited:
            break

        route = [depot]
        current_load = 0
        current_node = depot

        while unvisited:
            # 找到最近的可访问客户
            best_customer = None
            best_distance = float("inf")

            for customer in unvisited:
                if current_load + demands[customer] <= capacity:
                    dist = distance_matrix[(current_node, customer)]
                    if dist < best_distance:
                        best_distance = dist
                        best_customer = customer

            if best_customer is None:
                break  # 没有可访问的客户

            # 访问最近的客户
            route.append(best_customer)
            current_load += demands[best_customer]
            current_node = best_customer
            unvisited.remove(best_customer)

        route.append(depot)  # 返回配送中心
        if len(route) > 2:  # 至少有一个客户
            routes.append(route)

    return routes


def generate_random_solution(
    coordinates: Dict[int, Tuple[float, float]],
    demands: Dict[int, int],
    capacity: int,
    num_vehicles: int,
) -> List[List[int]]:
    """
    生成随机初始解

    Args:
        coordinates: 节点坐标
        demands: 需求量
        capacity: 车辆容量
        num_vehicles: 车辆数量

    Returns:
        随机路径解
    """
    depot = 1
    customers = [node for node in demands.keys() if node != depot and demands[node] > 0]
    random.shuffle(customers)

    routes = []
    current_route = [depot]
    current_load = 0

    for customer in customers:
        if current_load + demands[customer] <= capacity:
            current_route.append(customer)
            current_load += demands[customer]
        else:
            # 完成当前路径
            current_route.append(depot)
            routes.append(current_route)

            # 开始新路径
            current_route = [depot, customer]
            current_load = demands[customer]

    # 完成最后一条路径
    if len(current_route) > 1:
        current_route.append(depot)
        routes.append(current_route)

    return routes


def print_solution(
    routes: List[List[int]],
    distance_matrix: Dict[Tuple[int, int], float],
    demands: Dict[int, int],
    instance_name: str = "",
):
    """
    打印解的详细信息

    Args:
        routes: 路径列表
        distance_matrix: 距离矩阵
        demands: 需求量
        instance_name: 实例名称
    """
    if instance_name:
        print(f"\n=== {instance_name} 解决方案 ===")
    else:
        print("\n=== 解决方案 ===")

    total_distance = 0.0
    total_demand = 0

    for i, route in enumerate(routes, 1):
        if len(route) > 2:
            route_distance = calculate_route_distance(route, distance_matrix)
            route_demand = calculate_route_demand(
                route[1:-1], demands
            )  # 排除起点和终点

            print(f"车辆 {i}: {' -> '.join(map(str, route))}")
            print(f"  距离: {route_distance:.2f}")
            print(f"  载重: {route_demand}")

            total_distance += route_distance
            total_demand += route_demand

    print(f"\n总距离: {total_distance:.2f}")
    print(f"总载重: {total_demand}")
    print(f"使用车辆数: {len([r for r in routes if len(r) > 2])}")


if __name__ == "__main__":
    # 简单测试
    coords = {1: (0, 0), 2: (1, 1), 3: (2, 0), 4: (1, -1)}
    demands = {1: 0, 2: 10, 3: 15, 4: 12}

    dist_matrix = calculate_distance_matrix(coords)
    print("距离矩阵:")
    for key, value in dist_matrix.items():
        print(f"{key}: {value:.2f}")

    nn_solution = generate_nearest_neighbor_solution(coords, demands, 25, 2)
    print("\n最近邻解:")
    print_solution(nn_solution, dist_matrix, demands)
