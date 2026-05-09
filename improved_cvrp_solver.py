#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
车辆路径问题(CVRP)模拟退火算法求解器
Vehicle Routing Problem Solver using Simulated Annealing

基于模拟退火算法的CVRP求解器，包含多种邻域搜索策略和优化技术。
该实现支持标准CVRP格式文件的读取和求解。

作者: [学号-姓名]
日期: 2025年6月
版本: 2.0
"""

import math
import random
import sys
import time
from typing import List, Dict, Optional, Set
import matplotlib.pyplot as plt
import matplotlib.colors as mcolors
import numpy as np


class CVRPInstance:
    """
    CVRP问题实例类，存储问题的所有输入数据

    该类负责管理CVRP实例的所有基本信息，包括节点坐标、需求量、
    车辆容量等，并提供距离计算功能。
    """

    def __init__(self):
        """初始化CVRP实例"""
        self.num_nodes = 0  # 节点总数（包括depot）
        self.num_vehicles = 0  # 车辆数量
        self.capacity = 0  # 车辆容量
        self.coordinates = {}  # 节点坐标字典 {节点id: (x, y)}
        self.demands = {}  # 节点需求量字典 {节点id: demand}
        self.distances = {}  # 距离矩阵 {(i, j): distance}

    def add_node(self, node_id: int, x: float, y: float, demand: int):
        """
        添加节点信息

        Args:
            node_id: 节点编号
            x: x坐标
            y: y坐标
            demand: 需求量
        """
        self.coordinates[node_id] = (x, y)
        self.demands[node_id] = demand

    def calculate_distances(self):
        """
        计算所有节点对之间的欧氏距离

        使用欧氏距离公式计算并缓存所有节点对的距离，
        避免重复计算以提高算法效率。
        """
        for i in self.coordinates:
            for j in self.coordinates:
                if i != j:
                    x1, y1 = self.coordinates[i]
                    x2, y2 = self.coordinates[j]
                    # 欧氏距离公式: sqrt((x1-x2)^2 + (y1-y2)^2)
                    distance = math.sqrt((x1 - x2) ** 2 + (y1 - y2) ** 2)
                    self.distances[(i, j)] = distance
                else:
                    self.distances[(i, j)] = 0.0

    def get_customer_nodes(self) -> Set[int]:
        """
        获取所有客户节点（排除depot）

        Returns:
            包含所有客户节点编号的集合
        """
        return set(range(2, self.num_nodes + 1))


class CVRPSolution:
    """
    CVRP解类，表示一个完整的车辆路径方案

    该类封装了CVRP问题的一个解，包含路径信息、距离计算、
    可行性检查等功能。
    """

    def __init__(self, instance: CVRPInstance):
        """
        初始化CVRP解

        Args:
            instance: CVRP问题实例
        """
        self.instance = instance
        self.routes = []  # 路径列表，每个路径是节点序列
        self.total_distance = 0.0  # 总距离
        self._distance_cache = {}  # 路径距离缓存

    def add_route(self, route: List[int]):
        """
        添加一条路径（不包括起点和终点depot）

        Args:
            route: 客户节点序列
        """
        self.routes.append(route)

    def calculate_total_distance(self) -> float:
        """
        计算解的总距离

        Returns:
            总距离值
        """
        total = 0.0
        for i, route in enumerate(self.routes):
            route_distance = self.get_route_distance(route)
            total += route_distance
        self.total_distance = total
        return total

    def is_feasible(self) -> bool:
        """
        检查解是否可行（满足容量约束和访问约束）

        Returns:
            True if solution is feasible, False otherwise
        """
        # 检查每条路径的容量约束
        for route in self.routes:
            total_demand = sum(self.instance.demands[node] for node in route)
            if total_demand > self.instance.capacity:
                return False

        # 检查所有客户是否被访问且只访问一次
        visited_customers = set()
        for route in self.routes:
            for node in route:
                if node in visited_customers or node == 1:  # depot不应在路径中
                    return False
                visited_customers.add(node)

        # 检查是否所有客户都被访问
        all_customers = self.instance.get_customer_nodes()
        return visited_customers == all_customers

    def get_route_distance(self, route: List[int]) -> float:
        """
        计算单条路径的距离

        Args:
            route: 客户节点序列

        Returns:
            路径距离
        """
        if not route:
            return 0.0

        # 使用缓存提高效率
        route_key = tuple(route)
        if route_key in self._distance_cache:
            return self._distance_cache[route_key]

        # 计算距离：depot -> 第一个客户 -> ... -> 最后一个客户 -> depot
        distance = self.instance.distances[(1, route[0])]
        for i in range(len(route) - 1):
            distance += self.instance.distances[(route[i], route[i + 1])]
        distance += self.instance.distances[(route[-1], 1)]

        # 缓存结果
        self._distance_cache[route_key] = distance
        return distance

    def get_route_demand(self, route: List[int]) -> int:
        """
        计算路径的总需求量

        Args:
            route: 客户节点序列

        Returns:
            路径总需求量
        """
        return sum(self.instance.demands[node] for node in route)

    def copy(self):
        """
        创建解的深拷贝

        Returns:
            新的解实例
        """
        new_solution = CVRPSolution(self.instance)
        new_solution.routes = [route[:] for route in self.routes]
        new_solution.total_distance = self.total_distance
        new_solution._distance_cache = self._distance_cache.copy()
        return new_solution

    def remove_empty_routes(self):
        """移除空路径"""
        self.routes = [route for route in self.routes if route]

    def get_solution_stats(self) -> Dict:
        """
        获取解的统计信息

        Returns:
            包含统计信息的字典
        """
        stats = {
            "num_routes": len([r for r in self.routes if r]),
            "total_distance": self.total_distance,
            "avg_route_length": 0,
            "max_route_demand": 0,
            "avg_route_demand": 0,
            "vehicle_utilization": 0,
        }

        active_routes = [r for r in self.routes if r]
        if active_routes:
            route_demands = [self.get_route_demand(route) for route in active_routes]
            stats["avg_route_length"] = sum(
                len(route) for route in active_routes
            ) / len(active_routes)
            stats["max_route_demand"] = max(route_demands)
            stats["avg_route_demand"] = sum(route_demands) / len(route_demands)
            stats["vehicle_utilization"] = (
                stats["avg_route_demand"] / self.instance.capacity * 100
            )

        return stats


class CVRPSolver:
    """
    CVRP模拟退火求解器

    实现了基于模拟退火的CVRP求解算法，包含多种邻域搜索策略、
    局部优化算法和自适应参数调整机制。
    """

    def __init__(self, instance: CVRPInstance):
        """
        初始化求解器

        Args:
            instance: CVRP问题实例
        """
        self.instance = instance
        self.best_solution = None
        self.current_solution = None
        self.iteration_count = 0
        self.best_iteration = 0

        # 收敛追踪数据
        self.convergence_data = {
            "iterations": [],
            "best_distances": [],
            "current_distances": [],
            "temperatures": [],
            "acceptance_rates": [],
        }

        # 算法参数（可根据问题规模自适应调整）
        self.max_iterations = self._calculate_max_iterations()
        self.initial_temp_factor = 0.1
        self.cooling_rate = 0.95
        self.min_temp = 0.01
        self.local_search_prob = 0.3

    def _calculate_max_iterations(self) -> int:
        """
        根据问题规模计算最大迭代次数

        Returns:
            建议的最大迭代次数
        """
        n = self.instance.num_nodes
        if n <= 20:
            return 5000
        elif n <= 50:
            return 10000
        elif n <= 100:
            return 15000
        else:
            return 20000

    def generate_initial_solution(self) -> CVRPSolution:
        """
        使用改进的最近邻贪心算法生成初始解

        该方法结合了多种启发式策略来生成高质量的初始解：
        1. 最近邻策略
        2. 容量约束检查
        3. 路径负载均衡考虑

        Returns:
            初始可行解
        """
        solution = CVRPSolution(self.instance)
        unvisited = self.instance.get_customer_nodes()

        while unvisited:
            current_route = []
            current_capacity = 0
            current_node = 1  # 从depot开始

            # 选择起始客户：优先选择距离depot较远的客户
            if len(current_route) == 0:
                start_customer = self._select_start_customer(unvisited)
                if start_customer:
                    current_route.append(start_customer)
                    current_capacity += self.instance.demands[start_customer]
                    current_node = start_customer
                    unvisited.remove(start_customer)

            # 使用最近邻策略构建路径
            while True:
                nearest_node = self._find_nearest_feasible_customer(
                    current_node, unvisited, current_capacity
                )

                if nearest_node is None:
                    break  # 没有可行的客户，结束当前路径

                # 添加最近的客户到当前路径
                current_route.append(nearest_node)
                current_capacity += self.instance.demands[nearest_node]
                current_node = nearest_node
                unvisited.remove(nearest_node)

            if current_route:
                solution.add_route(current_route)

        solution.calculate_total_distance()
        return solution

    def _select_start_customer(self, unvisited: Set[int]) -> Optional[int]:
        """
        为新路径选择起始客户

        Args:
            unvisited: 未访问的客户集合

        Returns:
            选中的起始客户编号
        """
        if not unvisited:
            return None

        # 优先选择距离depot较远的客户，有助于路径多样性
        max_distance = 0
        best_customer = None

        for customer in unvisited:
            distance = self.instance.distances[(1, customer)]
            if distance > max_distance:
                max_distance = distance
                best_customer = customer

        return best_customer

    def _find_nearest_feasible_customer(
        self, current_node: int, unvisited: Set[int], current_capacity: int
    ) -> Optional[int]:
        """
        寻找最近的可行客户

        Args:
            current_node: 当前节点
            unvisited: 未访问的客户集合
            current_capacity: 当前路径已用容量

        Returns:
            最近的可行客户编号
        """
        nearest_node = None
        min_distance = float("inf")

        for node in unvisited:
            node_demand = self.instance.demands[node]
            # 检查容量约束
            if current_capacity + node_demand <= self.instance.capacity:
                distance = self.instance.distances[(current_node, node)]
                if distance < min_distance:
                    min_distance = distance
                    nearest_node = node

        return nearest_node

    def two_opt(self, route: List[int]) -> List[int]:
        """
        在单条路径上执行2-opt优化

        2-opt是一种经典的路径优化技术，通过逆转路径中的边来寻找更短的路径。

        Args:
            route: 待优化的路径

        Returns:
            优化后的路径
        """
        if len(route) < 4:
            return route

        best_route = route[:]
        temp_solution = CVRPSolution(self.instance)
        temp_solution.routes = [route]
        best_distance = temp_solution.get_route_distance(route)
        improved = True

        # 持续优化直到无法改进
        while improved:
            improved = False
            for i in range(len(route) - 1):
                for j in range(i + 2, len(route)):
                    # 创建新路径：逆转i+1到j之间的段
                    new_route = (
                        route[: i + 1] + route[i + 1 : j + 1][::-1] + route[j + 1 :]
                    )
                    new_distance = temp_solution.get_route_distance(new_route)

                    if new_distance < best_distance:
                        best_route = new_route
                        best_distance = new_distance
                        route = new_route
                        improved = True
                        break
                if improved:
                    break

        return best_route

    def or_opt(self, route: List[int]) -> List[int]:
        """
        Or-opt操作：移动连续的1-3个客户到其他位置

        Or-opt是2-opt的扩展，允许移动连续的客户序列。

        Args:
            route: 待优化的路径

        Returns:
            优化后的路径
        """
        if len(route) < 3:
            return route

        best_route = route[:]
        temp_solution = CVRPSolution(self.instance)
        temp_solution.routes = [route]
        best_distance = temp_solution.get_route_distance(route)

        # 尝试移动长度为1到3的子序列
        for length in range(1, min(4, len(route))):
            for i in range(len(route) - length + 1):
                # 提取子序列
                subseq = route[i : i + length]
                remaining = route[:i] + route[i + length :]

                # 尝试将子序列插入到其他位置
                for j in range(len(remaining) + 1):
                    if j == i:  # 跳过原位置
                        continue

                    new_route = remaining[:j] + subseq + remaining[j:]
                    new_distance = temp_solution.get_route_distance(new_route)

                    if new_distance < best_distance:
                        best_route = new_route
                        best_distance = new_distance

        return best_route

    def three_opt(self, route: List[int]) -> List[int]:
        """
        3-opt优化：更强力的路径内优化

        Args:
            route: 待优化的路径

        Returns:
            优化后的路径
        """
        if len(route) < 6:
            return route

        best_route = route[:]
        temp_solution = CVRPSolution(self.instance)
        temp_solution.routes = [route]
        best_distance = temp_solution.get_route_distance(route)

        # 限制搜索范围以控制计算复杂度
        max_size = min(len(route), 15)

        for i in range(max_size - 2):
            for j in range(i + 2, max_size - 1):
                for k in range(j + 2, max_size):
                    # 尝试不同的3-opt重连方式
                    new_routes = self._generate_3opt_moves(route, i, j, k)

                    for new_route in new_routes:
                        new_distance = temp_solution.get_route_distance(new_route)
                        if new_distance < best_distance:
                            best_route = new_route
                            best_distance = new_distance

        return best_route

    def _generate_3opt_moves(
        self, route: List[int], i: int, j: int, k: int
    ) -> List[List[int]]:
        """
        生成3-opt的所有可能移动

        Args:
            route: 原路径
            i, j, k: 三个切割点

        Returns:
            所有可能的3-opt路径
        """
        moves = []

        # 原路径段
        seg1 = route[: i + 1]
        seg2 = route[i + 1 : j + 1]
        seg3 = route[j + 1 : k + 1]
        seg4 = route[k + 1 :]

        # 生成不同的重连方式
        moves.append(seg1 + seg2[::-1] + seg3 + seg4)  # 逆转seg2
        moves.append(seg1 + seg2 + seg3[::-1] + seg4)  # 逆转seg3
        moves.append(seg1 + seg3 + seg2 + seg4)  # 交换seg2和seg3
        moves.append(seg1 + seg3[::-1] + seg2[::-1] + seg4)  # 逆转并交换

        return moves

    def relocate_customer(self, solution: CVRPSolution) -> CVRPSolution:
        """
        客户重定位：将一个客户从一条路径移动到另一条路径

        这是一种路径间的邻域操作，通过重新分配客户来优化解。

        Args:
            solution: 当前解

        Returns:
            邻域解
        """
        if len(solution.routes) < 2:
            return solution

        new_solution = solution.copy()

        # 随机选择源路径和目标路径
        non_empty_routes = [i for i, route in enumerate(new_solution.routes) if route]
        if len(non_empty_routes) < 2:
            return solution

        source_idx = random.choice(non_empty_routes)
        source_route = new_solution.routes[source_idx]

        if not source_route:
            return solution

        # 随机选择要移动的客户
        customer_idx = random.randint(0, len(source_route) - 1)
        customer = source_route[customer_idx]
        customer_demand = self.instance.demands[customer]

        # 寻找最佳目标路径
        best_target_idx = None
        best_position = None
        best_cost_change = float("inf")

        for target_idx in range(len(new_solution.routes)):
            if target_idx == source_idx:
                continue

            target_route = new_solution.routes[target_idx]

            # 检查容量约束
            target_demand = sum(self.instance.demands[node] for node in target_route)
            if target_demand + customer_demand > self.instance.capacity:
                continue

            # 计算移除成本
            removal_cost = self._calculate_removal_cost(source_route, customer_idx)

            # 寻找最佳插入位置
            best_insert_cost = float("inf")
            best_pos = 0

            for pos in range(len(target_route) + 1):
                insert_cost = self._calculate_insertion_cost(
                    target_route, customer, pos
                )
                if insert_cost < best_insert_cost:
                    best_insert_cost = insert_cost
                    best_pos = pos

            total_cost_change = best_insert_cost - removal_cost
            if total_cost_change < best_cost_change:
                best_cost_change = total_cost_change
                best_target_idx = target_idx
                best_position = best_pos

        # 执行最佳移动
        if best_target_idx is not None and best_cost_change < 0:
            new_solution.routes[source_idx].pop(customer_idx)
            new_solution.routes[best_target_idx].insert(best_position, customer)
            new_solution.calculate_total_distance()
            return new_solution

        return solution

    def _calculate_removal_cost(self, route: List[int], customer_idx: int) -> float:
        """
        计算移除客户的成本节省

        Args:
            route: 路径
            customer_idx: 客户在路径中的索引

        Returns:
            移除成本（负值表示节省）
        """
        if not route or customer_idx >= len(route):
            return 0.0

        customer = route[customer_idx]

        if len(route) == 1:
            # 移除路径中唯一的客户
            return 2 * self.instance.distances[(1, customer)]
        elif customer_idx == 0:
            # 移除第一个客户
            old_cost = (
                self.instance.distances[(1, customer)]
                + self.instance.distances[(customer, route[1])]
            )
            new_cost = self.instance.distances[(1, route[1])]
            return old_cost - new_cost
        elif customer_idx == len(route) - 1:
            # 移除最后一个客户
            old_cost = (
                self.instance.distances[(route[-2], customer)]
                + self.instance.distances[(customer, 1)]
            )
            new_cost = self.instance.distances[(route[-2], 1)]
            return old_cost - new_cost
        else:
            # 移除中间客户
            prev_node = route[customer_idx - 1]
            next_node = route[customer_idx + 1]
            old_cost = (
                self.instance.distances[(prev_node, customer)]
                + self.instance.distances[(customer, next_node)]
            )
            new_cost = self.instance.distances[(prev_node, next_node)]
            return old_cost - new_cost

    def _calculate_insertion_cost(
        self, route: List[int], customer: int, position: int
    ) -> float:
        """
        计算将客户插入到指定位置的成本增加

        Args:
            route: 目标路径
            customer: 要插入的客户
            position: 插入位置

        Returns:
            插入成本
        """
        if not route:
            # 空路径，插入成本是往返depot的距离
            return 2 * self.instance.distances[(1, customer)]

        if position == 0:
            # 插入到路径开始
            old_cost = self.instance.distances[(1, route[0])]
            new_cost = (
                self.instance.distances[(1, customer)]
                + self.instance.distances[(customer, route[0])]
            )
            return new_cost - old_cost
        elif position == len(route):
            # 插入到路径结束
            old_cost = self.instance.distances[(route[-1], 1)]
            new_cost = (
                self.instance.distances[(route[-1], customer)]
                + self.instance.distances[(customer, 1)]
            )
            return new_cost - old_cost
        else:
            # 插入到路径中间
            prev_node = route[position - 1]
            next_node = route[position]
            old_cost = self.instance.distances[(prev_node, next_node)]
            new_cost = (
                self.instance.distances[(prev_node, customer)]
                + self.instance.distances[(customer, next_node)]
            )
            return new_cost - old_cost

    def swap_customers(self, solution: CVRPSolution) -> CVRPSolution:
        """
        客户交换：交换两条不同路径中的客户

        Args:
            solution: 当前解

        Returns:
            邻域解
        """
        if len(solution.routes) < 2:
            return solution

        new_solution = solution.copy()

        # 随机选择两条非空路径
        non_empty_routes = [i for i, route in enumerate(new_solution.routes) if route]
        if len(non_empty_routes) < 2:
            return solution

        route1_idx, route2_idx = random.sample(non_empty_routes, 2)
        route1 = new_solution.routes[route1_idx]
        route2 = new_solution.routes[route2_idx]

        # 随机选择要交换的客户
        customer1_idx = random.randint(0, len(route1) - 1)
        customer2_idx = random.randint(0, len(route2) - 1)

        customer1 = route1[customer1_idx]
        customer2 = route2[customer2_idx]

        # 检查交换后的容量约束
        route1_demand = (
            sum(self.instance.demands[node] for node in route1)
            - self.instance.demands[customer1]
            + self.instance.demands[customer2]
        )
        route2_demand = (
            sum(self.instance.demands[node] for node in route2)
            - self.instance.demands[customer2]
            + self.instance.demands[customer1]
        )

        if (
            route1_demand <= self.instance.capacity
            and route2_demand <= self.instance.capacity
        ):
            # 执行交换
            new_solution.routes[route1_idx][customer1_idx] = customer2
            new_solution.routes[route2_idx][customer2_idx] = customer1
            new_solution.calculate_total_distance()
            return new_solution

        return solution

    def cross_exchange(self, solution: CVRPSolution) -> CVRPSolution:
        """
        交叉交换：交换两条路径中的子序列

        这是一种更强力的路径间操作，可以同时移动多个客户。

        Args:
            solution: 当前解

        Returns:
            邻域解
        """
        if len(solution.routes) < 2:
            return solution

        new_solution = solution.copy()
        non_empty_routes = [i for i, route in enumerate(new_solution.routes) if route]

        if len(non_empty_routes) < 2:
            return solution

        # 随机选择两条路径
        route1_idx, route2_idx = random.sample(non_empty_routes, 2)
        route1 = new_solution.routes[route1_idx]
        route2 = new_solution.routes[route2_idx]

        # 随机选择交换的子序列长度（1-2个客户）
        max_len1 = min(2, len(route1))
        max_len2 = min(2, len(route2))

        len1 = random.randint(1, max_len1)
        len2 = random.randint(1, max_len2)

        if len(route1) < len1 or len(route2) < len2:
            return solution

        # 随机选择起始位置
        start1 = random.randint(0, len(route1) - len1)
        start2 = random.randint(0, len(route2) - len2)

        # 提取子序列
        subseq1 = route1[start1 : start1 + len1]
        subseq2 = route2[start2 : start2 + len2]

        # 计算交换后的需求量
        demand_change1 = sum(self.instance.demands[node] for node in subseq2) - sum(
            self.instance.demands[node] for node in subseq1
        )
        demand_change2 = sum(self.instance.demands[node] for node in subseq1) - sum(
            self.instance.demands[node] for node in subseq2
        )

        route1_demand = (
            sum(self.instance.demands[node] for node in route1) + demand_change1
        )
        route2_demand = (
            sum(self.instance.demands[node] for node in route2) + demand_change2
        )

        # 检查容量约束
        if (
            route1_demand <= self.instance.capacity
            and route2_demand <= self.instance.capacity
        ):
            # 执行交换
            new_route1 = route1[:start1] + subseq2 + route1[start1 + len1 :]
            new_route2 = route2[:start2] + subseq1 + route2[start2 + len2 :]

            new_solution.routes[route1_idx] = new_route1
            new_solution.routes[route2_idx] = new_route2
            new_solution.calculate_total_distance()
            return new_solution

        return solution

    def local_search(self, solution: CVRPSolution) -> CVRPSolution:
        """
        综合局部搜索：结合多种邻域操作的局部优化

        该方法整合了路径内和路径间的多种优化策略，
        以获得更高质量的局部最优解。

        Args:
            solution: 当前解

        Returns:
            局部优化后的解
        """
        current_solution = solution.copy()
        improved = True

        while improved:
            improved = False
            old_distance = current_solution.total_distance

            # 路径内优化：对每条路径进行2-opt和Or-opt
            for i, route in enumerate(current_solution.routes):
                if len(route) > 2:
                    # 尝试2-opt优化
                    optimized_route = self.two_opt(route)
                    if optimized_route != route:
                        current_solution.routes[i] = optimized_route
                        current_solution.calculate_total_distance()

                    # 尝试Or-opt优化
                    optimized_route = self.or_opt(current_solution.routes[i])
                    if optimized_route != current_solution.routes[i]:
                        current_solution.routes[i] = optimized_route
                        current_solution.calculate_total_distance()

            # 路径间优化
            if len(current_solution.routes) > 1:
                # 尝试客户重定位
                new_solution = self.relocate_customer(current_solution)
                if new_solution.total_distance < current_solution.total_distance:
                    current_solution = new_solution

                # 尝试客户交换
                new_solution = self.swap_customers(current_solution)
                if new_solution.total_distance < current_solution.total_distance:
                    current_solution = new_solution

            # 检查是否有改进
            if current_solution.total_distance < old_distance:
                improved = True

        return current_solution

    def apply_neighborhood_operation(self, solution: CVRPSolution) -> CVRPSolution:
        """
        随机应用一种邻域操作

        这是模拟退火算法中生成邻域解的核心函数，
        随机选择并应用不同的邻域操作策略。

        Args:
            solution: 当前解

        Returns:
            邻域解
        """
        operations = [
            ("relocate", 0.4),  # 客户重定位
            ("swap", 0.3),  # 客户交换
            ("cross_exchange", 0.2),  # 交叉交换
            ("2opt_all", 0.1),  # 对所有路径进行2-opt
        ]

        # 根据权重随机选择操作
        rand_val = random.random()
        cumulative_prob = 0.0

        for operation, prob in operations:
            cumulative_prob += prob
            if rand_val <= cumulative_prob:
                if operation == "relocate":
                    return self.relocate_customer(solution)
                elif operation == "swap":
                    return self.swap_customers(solution)
                elif operation == "cross_exchange":
                    return self.cross_exchange(solution)
                elif operation == "2opt_all":
                    new_solution = solution.copy()
                    for i, route in enumerate(new_solution.routes):
                        if len(route) > 3:
                            new_solution.routes[i] = self.two_opt(route)
                    new_solution.calculate_total_distance()
                    return new_solution
                break

        # 默认操作：客户重定位
        return self.relocate_customer(solution)

    def solve(self) -> CVRPSolution:
        """
        使用模拟退火算法求解CVRP问题

        这是求解器的核心方法，实现了完整的模拟退火算法流程，
        包括初始解生成、邻域搜索、接受准则和温度调度。

        Returns:
            最优解
        """
        print("开始求解CVRP问题...")
        start_time = time.time()

        # 生成初始解
        print("生成初始解...")
        self.current_solution = self.generate_initial_solution()

        if not self.current_solution.is_feasible():
            print("警告：生成的初始解不可行！")
            # 尝试重新生成初始解
            for _ in range(3):
                self.current_solution = self.generate_initial_solution()
                if self.current_solution.is_feasible():
                    break
            if not self.current_solution.is_feasible():
                print("错误：无法生成可行的初始解")
                return self.current_solution

        # 应用局部搜索改进初始解
        print("优化初始解...")
        self.current_solution = self.local_search(self.current_solution)
        self.best_solution = self.current_solution.copy()

        print(f"初始解距离: {self.current_solution.total_distance:.2f}")

        # 设置模拟退火参数
        initial_temp = self.initial_temp_factor * self.current_solution.total_distance
        current_temp = initial_temp

        print(f"开始模拟退火算法 (初始温度: {initial_temp:.2f})")

        # 统计信息
        accepted_moves = 0
        total_moves = 0
        no_improvement_count = 0

        # 主循环
        for iteration in range(self.max_iterations):
            self.iteration_count = iteration

            # 生成邻域解
            neighbor_solution = self.apply_neighborhood_operation(self.current_solution)

            if not neighbor_solution.is_feasible():
                continue

            total_moves += 1
            delta = (
                neighbor_solution.total_distance - self.current_solution.total_distance
            )

            # 接受准则
            accept = False
            if delta < 0:
                # 更好的解，直接接受
                accept = True
            elif current_temp > self.min_temp:
                # 概率接受较差的解
                probability = math.exp(-delta / current_temp)
                if random.random() < probability:
                    accept = True

            if accept:
                self.current_solution = neighbor_solution
                accepted_moves += 1

                # 更新最优解
                if (
                    self.current_solution.total_distance
                    < self.best_solution.total_distance
                ):
                    self.best_solution = self.current_solution.copy()
                    self.best_iteration = iteration
                    no_improvement_count = 0
                    print(
                        f"迭代 {iteration}: 发现更优解 {self.best_solution.total_distance:.2f}"
                    )
                else:
                    no_improvement_count += 1
            else:
                no_improvement_count += 1

            # 温度冷却
            current_temp *= self.cooling_rate

            # 收集收敛数据（每100次迭代收集一次）
            if iteration % 100 == 0:
                acceptance_rate = accepted_moves / max(total_moves, 1) * 100
                self.convergence_data["iterations"].append(iteration)
                self.convergence_data["best_distances"].append(
                    self.best_solution.total_distance
                )
                self.convergence_data["current_distances"].append(
                    self.current_solution.total_distance
                )
                self.convergence_data["temperatures"].append(current_temp)
                self.convergence_data["acceptance_rates"].append(acceptance_rate)

            # 进度报告
            if iteration % 1000 == 0:
                acceptance_rate = accepted_moves / max(total_moves, 1) * 100
                print(
                    f"迭代 {iteration}: 当前解={self.current_solution.total_distance:.2f}, "
                    f"最优解={self.best_solution.total_distance:.2f}, "
                    f"温度={current_temp:.4f}, 接受率={acceptance_rate:.1f}%"
                )

            # 局部搜索增强
            if iteration % 2000 == 0 and random.random() < self.local_search_prob:
                enhanced_solution = self.local_search(self.current_solution)
                if (
                    enhanced_solution.total_distance
                    < self.current_solution.total_distance
                ):
                    self.current_solution = enhanced_solution
                    if (
                        self.current_solution.total_distance
                        < self.best_solution.total_distance
                    ):
                        self.best_solution = self.current_solution.copy()
                        self.best_iteration = iteration
                        print(f"局部搜索改进: {self.best_solution.total_distance:.2f}")

            # 早停条件
            if no_improvement_count > self.max_iterations // 10:
                print(f"连续 {no_improvement_count} 次迭代无改进，提前停止")
                break

        # 最终局部搜索
        print("执行最终局部搜索...")
        self.best_solution = self.local_search(self.best_solution)

        end_time = time.time()
        solve_time = end_time - start_time

        print("\n求解完成!")
        print(f"最优解距离: {self.best_solution.total_distance:.2f}")
        print(f"最优解发现于第 {self.best_iteration} 次迭代")
        print(f"总耗时: {solve_time:.2f} 秒")
        print(f"总接受移动数: {accepted_moves}/{total_moves}")

        return self.best_solution


def parse_cvrp_file(filename: str) -> List[CVRPInstance]:
    """
    解析CVRP测试文件

    解析包含多个测试实例的CVRP文件，支持标准格式的数据文件。

    Args:
        filename: 测试文件路径

    Returns:
        CVRP实例列表
    """
    instances = []

    try:
        with open(filename, "r", encoding="utf-8") as f:
            lines = f.readlines()
    except FileNotFoundError:
        print(f"错误：找不到文件 {filename}")
        return instances
    except Exception as e:
        print(f"错误：读取文件时发生异常 {e}")
        return instances

    i = 0
    while i < len(lines):
        line = lines[i].strip()

        # 查找实例开始标记
        if line.startswith("instance"):
            instance = CVRPInstance()
            instance_id = int(line.split()[1])
            print(f"解析实例 {instance_id}...")
            i += 1

            # 读取基本信息
            if i < len(lines):
                parts = lines[i].strip().split()
                instance.num_nodes = int(parts[0])
                instance.num_vehicles = int(parts[1])
                i += 1

            # 读取容量信息
            if i < len(lines) and lines[i].strip().startswith("CAPACITY"):
                capacity_line = lines[i].strip()
                instance.capacity = int(capacity_line.split(":")[1].strip())
                i += 1

            # 读取节点坐标
            if i < len(lines) and "NODE_COORD_SECTION" in lines[i]:
                i += 1
                while i < len(lines) and not lines[i].strip().startswith(
                    "DEMAND_SECTION"
                ):
                    coord_line = lines[i].strip()
                    if coord_line and not coord_line.startswith("+"):
                        parts = coord_line.split()
                        if len(parts) >= 3:
                            node_id = int(parts[0])
                            x = float(parts[1])
                            y = float(parts[2])
                            instance.coordinates[node_id] = (x, y)
                    i += 1

            # 读取需求信息
            if i < len(lines) and "DEMAND_SECTION" in lines[i]:
                i += 1
                while i < len(lines) and not lines[i].strip().startswith("+"):
                    demand_line = lines[i].strip()
                    if demand_line and not demand_line.startswith("+"):
                        parts = demand_line.split()
                        if len(parts) >= 2:
                            node_id = int(parts[0])
                            demand = int(parts[1])
                            instance.demands[node_id] = demand
                    i += 1

            # 验证并完善实例数据
            if (
                len(instance.coordinates) == instance.num_nodes
                and len(instance.demands) == instance.num_nodes
            ):
                instance.calculate_distances()
                instances.append(instance)
                print(
                    f"实例 {instance_id} 解析成功：{instance.num_nodes} 个节点，{instance.num_vehicles} 辆车，容量 {instance.capacity}"
                )
            else:
                print(f"警告：实例 {instance_id} 数据不完整，跳过")
        else:
            i += 1

    return instances


def print_solution(solution: CVRPSolution, instance_id: int):
    """
    打印解的详细信息

    Args:
        solution: CVRP解
        instance_id: 实例编号
    """
    print(f"\n{'=' * 50}")
    print(f"Instance {instance_id}:")
    print(f"Total Distance: {solution.total_distance:.2f}")
    print(f"Number of Routes: {len([r for r in solution.routes if r])}")
    print(f"{'=' * 50}")

    for i, route in enumerate(solution.routes):
        if route:  # 只显示非空路径
            route_distance = solution.get_route_distance(route)
            route_demand = solution.get_route_demand(route)
            utilization = route_demand / solution.instance.capacity * 100

            route_str = " -> ".join(["1"] + [str(node) for node in route] + ["1"])
            print(f"Route {i + 1}: {route_str}")
            print(
                f"  Distance: {route_distance:.2f}, Demand: {route_demand}/{solution.instance.capacity} ({utilization:.1f}%)"
            )

    # 显示解的统计信息
    stats = solution.get_solution_stats()
    print("\nSolution Statistics:")
    print(f"  Average route length: {stats['avg_route_length']:.1f} customers")
    print(f"  Average vehicle utilization: {stats['vehicle_utilization']:.1f}%")
    print(f"  Maximum route demand: {stats['max_route_demand']}")


class CVRPVisualizer:
    """
    CVRP解可视化类

    提供CVRP问题解的图形化显示功能，包括路径图、收敛曲线等。
    """

    def __init__(self):
        """初始化可视化器"""
        # 设置中文字体以支持中文显示
        plt.rcParams["font.sans-serif"] = [
            "SimHei",
            "Microsoft YaHei",
            "Arial Unicode MS",
        ]
        plt.rcParams["axes.unicode_minus"] = False

        # 预定义颜色列表用于不同路径
        self.colors = [
            "#FF6B6B",
            "#4ECDC4",
            "#45B7D1",
            "#96CEB4",
            "#FFEAA7",
            "#DDA0DD",
            "#98D8C8",
            "#F7DC6F",
            "#BB8FCE",
            "#85C1E9",
            "#F8C471",
            "#82E0AA",
            "#F1948A",
            "#85C1E9",
            "#F4D03F",
        ]

    def plot_solution(
        self,
        solution: CVRPSolution,
        instance_id: int = 0,
        title: Optional[str] = None,
        save_path: Optional[str] = None,
    ):
        """
        绘制CVRP解的路径图

        Args:
            solution: CVRP解
            instance_id: 实例编号
            title: 图表标题
            save_path: 保存路径（可选）
        """
        fig, ax = plt.subplots(1, 1, figsize=(12, 8))

        # 获取所有节点坐标
        coordinates = solution.instance.coordinates
        demands = solution.instance.demands

        # 绘制depot（配送中心）
        depot_x, depot_y = coordinates[1]
        ax.scatter(
            depot_x,
            depot_y,
            c="red",
            s=200,
            marker="s",
            label="配送中心",
            zorder=5,
            edgecolors="black",
            linewidth=2,
        )
        ax.annotate(
            "Depot",
            (depot_x, depot_y),
            xytext=(5, 5),
            textcoords="offset points",
            fontsize=10,
            fontweight="bold",
        )

        # 绘制客户节点
        customer_nodes = solution.instance.get_customer_nodes()
        for node in customer_nodes:
            x, y = coordinates[node]
            demand = demands[node]
            ax.scatter(
                x,
                y,
                c="lightblue",
                s=100,
                marker="o",
                edgecolors="navy",
                linewidth=1,
                zorder=3,
            )
            ax.annotate(
                f"{node}\n({demand})",
                (x, y),
                xytext=(0, -15),
                textcoords="offset points",
                ha="center",
                fontsize=8,
            )

        # 绘制路径
        route_distances = []
        for i, route in enumerate(solution.routes):
            if not route:
                continue

            color = self.colors[i % len(self.colors)]
            route_distance = solution.get_route_distance(route)
            route_demand = solution.get_route_demand(route)
            route_distances.append(route_distance)

            # 构建完整路径（包括起点和终点depot）
            full_route = [1] + route + [1]
            route_coords = [coordinates[node] for node in full_route]

            # 绘制路径线
            xs, ys = zip(*route_coords)
            ax.plot(
                xs,
                ys,
                color=color,
                linewidth=2,
                alpha=0.7,
                label=f"路径 {i + 1} (距离: {route_distance:.1f}, 需求: {route_demand})",
            )

            # 添加方向箭头
            for j in range(len(route_coords) - 1):
                x1, y1 = route_coords[j]
                x2, y2 = route_coords[j + 1]
                dx, dy = x2 - x1, y2 - y1
                length = math.sqrt(dx * dx + dy * dy)
                if length > 0:
                    dx, dy = dx / length, dy / length
                    mid_x, mid_y = (x1 + x2) / 2, (y1 + y2) / 2
                    ax.annotate(
                        "",
                        xy=(mid_x + 2 * dx, mid_y + 2 * dy),
                        xytext=(mid_x - 2 * dx, mid_y - 2 * dy),
                        arrowprops=dict(
                            arrowstyle="->", color=color, lw=1.5, alpha=0.8
                        ),
                    )

        # 设置图表属性
        if title is None:
            title = f"CVRP解可视化 - 实例 {instance_id}"
        ax.set_title(
            f"{title}\n总距离: {solution.total_distance:.2f}, "
            f"路径数: {len([r for r in solution.routes if r])}",
            fontsize=14,
            fontweight="bold",
        )
        ax.set_xlabel("X坐标", fontsize=12)
        ax.set_ylabel("Y坐标", fontsize=12)
        ax.grid(True, alpha=0.3)
        ax.legend(bbox_to_anchor=(1.05, 1), loc="upper left", fontsize=10)

        # 调整布局
        plt.tight_layout()

        # 保存图片
        if save_path:
            plt.savefig(save_path, dpi=300, bbox_inches="tight")
            print(f"路径图已保存到: {save_path}")

        plt.show()

    def plot_convergence(
        self,
        solver: CVRPSolver,
        instance_id: int = 0,
        title: Optional[str] = None,
        save_path: Optional[str] = None,
    ):
        """
        绘制算法收敛曲线

        Args:
            solver: CVRP求解器
            instance_id: 实例编号
            title: 图表标题
            save_path: 保存路径（可选）
        """
        if not solver.convergence_data["iterations"]:
            print("没有收敛数据可用于绘图")
            return

        fig, ((ax1, ax2), (ax3, ax4)) = plt.subplots(2, 2, figsize=(15, 10))

        iterations = solver.convergence_data["iterations"]
        best_distances = solver.convergence_data["best_distances"]
        current_distances = solver.convergence_data["current_distances"]
        temperatures = solver.convergence_data["temperatures"]
        acceptance_rates = solver.convergence_data["acceptance_rates"]

        # 1. 距离收敛曲线
        ax1.plot(
            iterations,
            best_distances,
            "b-",
            linewidth=2,
            label="最优解距离",
            marker="o",
            markersize=3,
            alpha=0.8,
        )
        ax1.plot(
            iterations,
            current_distances,
            "r-",
            linewidth=1,
            label="当前解距离",
            alpha=0.6,
        )
        ax1.set_xlabel("迭代次数")
        ax1.set_ylabel("距离")
        ax1.set_title("距离收敛曲线")
        ax1.grid(True, alpha=0.3)
        ax1.legend()

        # 2. 温度变化曲线
        ax2.plot(
            iterations,
            temperatures,
            "g-",
            linewidth=2,
            label="温度",
            marker="s",
            markersize=3,
        )
        ax2.set_xlabel("迭代次数")
        ax2.set_ylabel("温度")
        ax2.set_title("温度冷却曲线")
        ax2.grid(True, alpha=0.3)
        ax2.legend()

        # 3. 接受率变化曲线
        ax3.plot(
            iterations,
            acceptance_rates,
            "purple",
            linewidth=2,
            label="接受率",
            marker="^",
            markersize=3,
        )
        ax3.set_xlabel("迭代次数")
        ax3.set_ylabel("接受率 (%)")
        ax3.set_title("接受率变化曲线")
        ax3.grid(True, alpha=0.3)
        ax3.legend()

        # 4. 改进统计
        improvements = []
        improvement_iterations = []
        best_so_far = float("inf")

        for i, distance in enumerate(best_distances):
            if distance < best_so_far:
                improvements.append(distance)
                improvement_iterations.append(iterations[i])
                best_so_far = distance

        ax4.step(
            improvement_iterations,
            improvements,
            "orange",
            linewidth=2,
            marker="*",
            markersize=6,
            where="post",
            label="解改进过程",
        )
        ax4.set_xlabel("迭代次数")
        ax4.set_ylabel("最优解距离")
        ax4.set_title("解改进历史")
        ax4.grid(True, alpha=0.3)
        ax4.legend()

        # 设置总标题
        if title is None:
            title = f"算法收敛分析 - 实例 {instance_id}"
        fig.suptitle(title, fontsize=16, fontweight="bold")

        # 调整布局
        plt.tight_layout()

        # 保存图片
        if save_path:
            plt.savefig(save_path, dpi=300, bbox_inches="tight")
            print(f"收敛图已保存到: {save_path}")

        plt.show()

    def plot_solution_comparison(
        self,
        solutions: List[CVRPSolution],
        labels: List[str],
        title: Optional[str] = None,
        save_path: Optional[str] = None,
    ):
        """
        绘制多个解的对比图

        Args:
            solutions: 解列表
            labels: 标签列表
            title: 图表标题
            save_path: 保存路径（可选）
        """
        if len(solutions) != len(labels):
            raise ValueError("解的数量必须与标签数量相同")

        num_solutions = len(solutions)
        cols = min(3, num_solutions)
        rows = (num_solutions + cols - 1) // cols

        fig, axes = plt.subplots(rows, cols, figsize=(6 * cols, 5 * rows))
        if num_solutions == 1:
            axes = [axes]
        elif rows == 1:
            axes = axes.reshape(1, -1)

        for idx, (solution, label) in enumerate(zip(solutions, labels)):
            row, col = idx // cols, idx % cols
            ax = axes[row][col] if rows > 1 else axes[col]

            # 绘制单个解
            self._plot_single_solution(solution, ax, label)

        # 隐藏多余的子图
        for idx in range(num_solutions, rows * cols):
            row, col = idx // cols, idx % cols
            ax = axes[row][col] if rows > 1 else axes[col]
            ax.set_visible(False)

        if title:
            fig.suptitle(title, fontsize=16, fontweight="bold")

        plt.tight_layout()

        if save_path:
            plt.savefig(save_path, dpi=300, bbox_inches="tight")
            print(f"对比图已保存到: {save_path}")

        plt.show()

    def _plot_single_solution(self, solution: CVRPSolution, ax, title: str):
        """在指定轴上绘制单个解"""
        coordinates = solution.instance.coordinates

        # 绘制depot
        depot_x, depot_y = coordinates[1]
        ax.scatter(
            depot_x,
            depot_y,
            c="red",
            s=150,
            marker="s",
            zorder=5,
            edgecolors="black",
            linewidth=2,
        )

        # 绘制客户节点
        customer_nodes = solution.instance.get_customer_nodes()
        for node in customer_nodes:
            x, y = coordinates[node]
            ax.scatter(
                x,
                y,
                c="lightblue",
                s=80,
                marker="o",
                edgecolors="navy",
                linewidth=1,
                zorder=3,
            )

        # 绘制路径
        for i, route in enumerate(solution.routes):
            if not route:
                continue
            color = self.colors[i % len(self.colors)]
            full_route = [1] + route + [1]
            route_coords = [coordinates[node] for node in full_route]
            xs, ys = zip(*route_coords)
            ax.plot(xs, ys, color=color, linewidth=2, alpha=0.7)

        ax.set_title(f"{title}\n距离: {solution.total_distance:.2f}", fontsize=12)
        ax.grid(True, alpha=0.3)
        ax.set_aspect("equal", adjustable="box")


def visualize_solution_with_convergence(
    solver: CVRPSolver, solution: CVRPSolution, instance_id: int = 0
):
    """
    综合可视化函数：同时显示解的路径图和收敛曲线

    Args:
        solver: CVRP求解器
        solution: CVRP解
        instance_id: 实例编号
    """
    visualizer = CVRPVisualizer()

    print(f"\n{'=' * 50}")
    print(f"正在生成实例 {instance_id} 的可视化图表...")
    print(f"{'=' * 50}")

    # 绘制解的路径图
    visualizer.plot_solution(
        solution, instance_id, save_path=f"cvrp_solution_instance_{instance_id}.png"
    )

    # 绘制收敛曲线
    visualizer.plot_convergence(
        solver, instance_id, save_path=f"cvrp_convergence_instance_{instance_id}.png"
    )


def main():
    """
    主程序入口

    处理命令行参数，读取测试文件，求解所有实例并输出结果。
    """
    # 检查命令行参数
    if len(sys.argv) < 2:
        print(
            "使用方法: python improved_cvrp_solver.py <测试文件路径> [--no-visualize]"
        )
        print("示例: python improved_cvrp_solver.py CVRP-test-5.txt")
        print(
            "禁用可视化: python improved_cvrp_solver.py CVRP-test-5.txt --no-visualize"
        )
        return

    filename = sys.argv[1]
    # 默认启用可视化，除非明确指定不可视化
    visualize = not ("--no-visualize" in sys.argv or "--no-vis" in sys.argv)

    # 解析测试文件
    print("解析测试文件...")
    instances = parse_cvrp_file(filename)

    if not instances:
        print("未找到有效的测试实例")
        return

    print(f"成功解析 {len(instances)} 个测试实例")
    if visualize:
        print("可视化模式已启用（默认）")
    else:
        print("可视化模式已禁用")

    # 求解所有实例
    total_start_time = time.time()
    solvers = []  # 保存求解器以用于可视化

    for i, instance in enumerate(instances):
        print(f"\n{'#' * 60}")
        print(f"开始求解实例 {i}")
        print(
            f"问题规模: {instance.num_nodes} 个节点, {instance.num_vehicles} 辆车, 容量 {instance.capacity}"
        )
        print(f"{'#' * 60}")

        # 创建求解器并求解
        solver = CVRPSolver(instance)
        solution = solver.solve()
        solvers.append((solver, solution))

        if solution and solution.is_feasible():
            print_solution(solution, i)

            # 如果启用可视化，则生成图表
            if visualize:
                try:
                    visualize_solution_with_convergence(solver, solution, i)
                except Exception as e:
                    print(f"生成实例 {i} 的可视化图表时出错: {e}")
        else:
            print(f"实例 {i} 求解失败或得到不可行解")

    total_end_time = time.time()
    total_time = total_end_time - total_start_time

    print(f"\n{'#' * 60}")
    print(f"所有实例求解完成，总耗时: {total_time:.2f} 秒")
    if visualize:
        print("所有可视化图表已生成完成")
    print(f"{'#' * 60}")


if __name__ == "__main__":
    # 设置随机种子以获得可重现的结果
    random.seed(42)
    main()
