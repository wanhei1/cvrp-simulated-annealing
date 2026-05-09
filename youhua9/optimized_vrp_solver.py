"""
 车辆路径问题(CVRP)模拟退火算法求解器
作者: [学号-姓名]
日期: 2025年6月27日

该程序使用高度优化的模拟退火算法求解带容量约束的车辆路径问题(Capacitated Vehicle Routing Problem, CVRP)。

优化特性:
1. 数据结构优化 - 预计算距离矩阵
2. 多种邻域操作 - Swap, Relocate, 2-opt, Or-opt
3. 参数自适应 - 动态调整操作概率和温度
4. 多样化策略 - 重启机制和解集维护
5. 局部搜索加速 - 混合优化策略
6. 性能监控 - 详细的算法状态追踪
"""

import random
import math
import matplotlib.pyplot as plt
import time
import json
import copy

# 设置matplotlib中文字体支持
plt.rcParams["font.sans-serif"] = [
    "SimHei",
    "Microsoft YaHei",
    "DejaVu Sans",
]
plt.rcParams["axes.unicode_minus"] = False

# 注释掉固定随机种子，增加随机性以提高找到全局最优解的概率
# random.seed(42)  # 取消固定种子，每次运行使用不同的随机序列


class OptimizedCVRPSolver:
    """CVRP问题求解器类"""

    def __init__(self, coords, demand, num_vehicles, capacity):
        """
        初始化 CVRP求解器

        参数:
        coords (list): 节点坐标列表，第一个为配送中心
        demand (list): 节点需求量列表，第一个为0（配送中心）
        num_vehicles (int): 车辆数量
        capacity (int): 车辆容量
        """
        self.coords = coords
        self.demand = demand
        self.num_vehicles = num_vehicles
        self.capacity = capacity
        self.num_nodes = len(coords)

        # 预计算距离矩阵
        self.distance_matrix = self._precompute_distance_matrix()

        # 邻域操作概率 (自适应调整) - 针对大规模问题优化，增加多样性
        self.operation_probs = {
            "swap": 0.20,  # 减少随机交换，避免破坏好的结构
            "relocate": 0.30,  # 增加重分配概率，更好地优化路径
            "two_opt": 0.25,  # 增加2-opt概率，强化局部优化
            "or_opt": 0.10,  # 减少or-opt，简化搜索
            "cross_exchange": 0.10,  # 跨路径交换，增强全局搜索
            "chain_relocation": 0.05,  # 链式重分配，精细调整
        }

        # 算法状态跟踪
        self.operation_success = {op: 0 for op in self.operation_probs.keys()}
        self.operation_attempts = {op: 0 for op in self.operation_probs.keys()}

        # 多样化策略
        self.elite_solutions = []  # 精英解集
        self.max_elite_size = 10  # 增加精英解集大小，保持更多优质解
        self.restart_threshold = 2000  # 增加重启阈值，给算法更多时间收敛
        self.no_improvement_count = 0

    def _precompute_distance_matrix(self):
        """
        预计算所有节点间的距离矩阵，避免重复计算

        返回:
        list: 距离矩阵（二维列表，避免numpy类型问题）
        """
        print("预计算距离矩阵...")
        matrix = [[0 for _ in range(self.num_nodes)] for _ in range(self.num_nodes)]

        for i in range(self.num_nodes):
            for j in range(i + 1, self.num_nodes):
                dist = round(
                    math.sqrt(
                        (self.coords[i][0] - self.coords[j][0]) ** 2
                        + (self.coords[i][1] - self.coords[j][1]) ** 2
                    )
                )
                matrix[i][j] = matrix[j][i] = dist

        print(f"距离矩阵计算完成: {self.num_nodes}x{self.num_nodes}")
        return matrix

    def calculate_route_distance(self, route):
        """
        快速计算单条路径距离

        参数:
        route (list): 客户节点编号列表

        返回:
        int: 路径总距离
        """
        if not route:
            return 0

        distance = self.distance_matrix[0][route[0]]  # 从配送中心到第一个客户

        for i in range(len(route) - 1):
            distance += self.distance_matrix[route[i]][route[i + 1]]

        distance += self.distance_matrix[route[-1]][0]  # 回到配送中心
        return distance

    def calculate_total_distance(self, routes):
        """
        计算所有路径的总距离 ( )

        参数:
        routes (list): 车辆路径列表

        返回:
        int: 总行驶距离
        """
        return sum(self.calculate_route_distance(route) for route in routes)

    def generate_initial_solution_greedy(self):
        """
        生成高质量初始解：基于最近邻的贪心策略

        返回:
        list: 初始路径解
        """
        routes = [[] for _ in range(self.num_vehicles)]
        unassigned = set(range(1, self.num_nodes))

        for vehicle in range(self.num_vehicles):
            current_load = 0
            current_pos = 0  # 配送中心

            while unassigned:
                # 找到距离当前位置最近且容量允许的客户
                best_customer = None
                best_distance = float("inf")

                for customer in unassigned:
                    if current_load + self.demand[customer] <= self.capacity:
                        dist = self.distance_matrix[current_pos][customer]
                        if dist < best_distance:
                            best_distance = dist
                            best_customer = customer

                if best_customer is None:
                    break  # 当前车辆无法再装载

                routes[vehicle].append(best_customer)
                unassigned.remove(best_customer)
                current_load += self.demand[best_customer]
                current_pos = best_customer

        # 处理剩余未分配的客户
        for customer in list(unassigned):
            # 分配给负载最小的车辆
            min_load_vehicle = min(
                range(self.num_vehicles),
                key=lambda v: sum(self.demand[c] for c in routes[v]),
            )
            routes[min_load_vehicle].append(customer)

        return routes

    def swap_customers(self, routes):
        """
         客户交换操作

        参数:
        routes (list): 当前路径解

        返回:
        bool: 是否成功执行操作
        """
        non_empty_routes = [i for i, route in enumerate(routes) if route]
        if len(non_empty_routes) < 2:
            return False

        vehicle1, vehicle2 = random.sample(non_empty_routes, 2)

        if not routes[vehicle1] or not routes[vehicle2]:
            return False

        customer1 = random.choice(routes[vehicle1])
        customer2 = random.choice(routes[vehicle2])

        # 检查容量约束
        load1 = sum(self.demand[c] for c in routes[vehicle1] if c != customer1)
        load2 = sum(self.demand[c] for c in routes[vehicle2] if c != customer2)

        if (
            load1 + self.demand[customer2] <= self.capacity
            and load2 + self.demand[customer1] <= self.capacity
        ):
            # 执行交换
            routes[vehicle1].remove(customer1)
            routes[vehicle2].remove(customer2)
            routes[vehicle1].append(customer2)
            routes[vehicle2].append(customer1)
            return True

        return False

    def relocate_customer(self, routes):
        """
         客户重分配操作

        参数:
        routes (list): 当前路径解

        返回:
        bool: 是否成功执行操作
        """
        non_empty_routes = [i for i, route in enumerate(routes) if route]
        if not non_empty_routes:
            return False

        source_vehicle = random.choice(non_empty_routes)
        customer = random.choice(routes[source_vehicle])

        # 随机选择目标车辆
        target_vehicles = list(range(self.num_vehicles))
        random.shuffle(target_vehicles)

        for target_vehicle in target_vehicles:
            if target_vehicle == source_vehicle:
                continue

            current_load = sum(self.demand[c] for c in routes[target_vehicle])
            if current_load + self.demand[customer] <= self.capacity:
                routes[source_vehicle].remove(customer)
                routes[target_vehicle].append(customer)
                return True

        return False

    def two_opt(self, routes):
        """
        2-opt局部优化操作：优化单条路径中的边交换

        参数:
        routes (list): 当前路径解

        返回:
        bool: 是否成功执行操作
        """
        non_empty_routes = [i for i, route in enumerate(routes) if len(route) >= 3]
        if not non_empty_routes:
            return False

        vehicle = random.choice(non_empty_routes)
        route = routes[vehicle]

        if len(route) < 3:
            return False

        # 随机选择两个边进行2-opt交换
        i = random.randint(0, len(route) - 2)
        j = random.randint(i + 2, len(route))

        # 计算交换前后的距离差
        old_distance = (
            self.distance_matrix[0 if i == 0 else route[i - 1]][route[i]]
            + self.distance_matrix[route[j - 1]][0 if j == len(route) else route[j]]
        )

        new_distance = (
            self.distance_matrix[0 if i == 0 else route[i - 1]][route[j - 1]]
            + self.distance_matrix[route[i]][0 if j == len(route) else route[j]]
        )

        if new_distance < old_distance:
            # 执行2-opt交换
            routes[vehicle][i:j] = reversed(routes[vehicle][i:j])
            return True

        return False

    def or_opt(self, routes):
        """
        Or-opt操作：将一个或多个连续客户重新插入到路径的其他位置

        参数:
        routes (list): 当前路径解

        返回:
        bool: 是否成功执行操作
        """
        non_empty_routes = [i for i, route in enumerate(routes) if len(route) >= 2]
        if not non_empty_routes:
            return False

        # 可以在同一路径内或不同路径间操作
        if random.random() < 0.5 and len(non_empty_routes) >= 2:
            # 跨路径Or-opt
            source_vehicle = random.choice(non_empty_routes)
            target_vehicle = random.choice(
                [v for v in non_empty_routes if v != source_vehicle]
            )

            source_route = routes[source_vehicle]
            target_route = routes[target_vehicle]

            # 选择要移动的客户段
            segment_length = random.randint(1, min(2, len(source_route)))
            start_idx = random.randint(0, len(source_route) - segment_length)
            segment = source_route[start_idx : start_idx + segment_length]

            # 检查容量约束
            segment_demand = sum(self.demand[c] for c in segment)
            current_load = sum(self.demand[c] for c in target_route)

            if current_load + segment_demand <= self.capacity:
                # 执行移动
                for customer in segment:
                    source_route.remove(customer)

                # 在目标路径中找到最佳插入位置
                insert_pos = random.randint(0, len(target_route))
                for i, customer in enumerate(segment):
                    target_route.insert(insert_pos + i, customer)
                return True
        else:
            # 路径内Or-opt
            vehicle = random.choice(non_empty_routes)
            route = routes[vehicle]

            if len(route) < 3:
                return False

            # 选择要移动的客户段
            segment_length = random.randint(1, min(2, len(route) // 2))
            start_idx = random.randint(0, len(route) - segment_length)

            # 选择插入位置
            possible_positions = list(range(len(route) - segment_length + 1))
            possible_positions = [
                p
                for p in possible_positions
                if p < start_idx or p > start_idx + segment_length
            ]

            if possible_positions:
                insert_pos = random.choice(possible_positions)

                # 执行移动
                segment = route[start_idx : start_idx + segment_length]
                del route[start_idx : start_idx + segment_length]

                # 调整插入位置
                if insert_pos > start_idx:
                    insert_pos -= segment_length

                for i, customer in enumerate(segment):
                    route.insert(insert_pos + i, customer)
                return True

        return False

    def simple_relocate(self, routes):
        """
        简单的重分配操作：随机选择一个客户移动到随机位置

        参数:
        routes (list): 当前路径解

        返回:
        bool: 是否成功执行操作
        """
        # 找到所有非空路径
        non_empty_routes = [i for i, route in enumerate(routes) if route]
        if not non_empty_routes:
            return False

        # 随机选择源路径和客户
        source_vehicle = random.choice(non_empty_routes)
        if len(routes[source_vehicle]) == 0:
            return False

        customer = random.choice(routes[source_vehicle])

        # 随机选择目标路径
        target_vehicle = random.randint(0, self.num_vehicles - 1)

        # 简单检查容量约束
        if target_vehicle != source_vehicle:
            current_load = sum(self.demand[c] for c in routes[target_vehicle])
            if current_load + self.demand[customer] <= self.capacity:
                routes[source_vehicle].remove(customer)
                routes[target_vehicle].append(customer)
                return True
        else:
            # 在同一路径内重新排列
            if len(routes[source_vehicle]) > 1:
                routes[source_vehicle].remove(customer)
                new_pos = random.randint(0, len(routes[source_vehicle]))
                routes[source_vehicle].insert(new_pos, customer)
                return True

        return False

    def cross_route_exchange(self, routes):
        """
        跨路径交换操作：在不同路径间交换客户段

        参数:
        routes (list): 当前路径解

        返回:
        bool: 是否成功执行操作
        """
        non_empty_routes = [i for i, route in enumerate(routes) if len(route) >= 2]
        if len(non_empty_routes) < 2:
            return False

        # 选择两条不同的路径
        route1_idx, route2_idx = random.sample(non_empty_routes, 2)
        route1, route2 = routes[route1_idx], routes[route2_idx]

        # 选择交换段的长度
        max_len1 = min(3, len(route1))
        max_len2 = min(3, len(route2))

        if max_len1 == 0 or max_len2 == 0:
            return False

        len1 = random.randint(1, max_len1)
        len2 = random.randint(1, max_len2)

        # 选择交换段的起始位置
        start1 = random.randint(0, len(route1) - len1)
        start2 = random.randint(0, len(route2) - len2)

        segment1 = route1[start1 : start1 + len1]
        segment2 = route2[start2 : start2 + len2]

        # 检查容量约束
        load1_without_segment = sum(self.demand[c] for c in route1) - sum(
            self.demand[c] for c in segment1
        )
        load2_without_segment = sum(self.demand[c] for c in route2) - sum(
            self.demand[c] for c in segment2
        )

        new_load1 = load1_without_segment + sum(self.demand[c] for c in segment2)
        new_load2 = load2_without_segment + sum(self.demand[c] for c in segment1)

        if new_load1 <= self.capacity and new_load2 <= self.capacity:
            # 执行交换
            # 移除原段
            for c in segment1:
                route1.remove(c)
            for c in segment2:
                route2.remove(c)

            # 插入新段
            for i, c in enumerate(segment2):
                route1.insert(start1 + i, c)
            for i, c in enumerate(segment1):
                route2.insert(start2 + i, c)

            return True

        return False

    def chain_relocation(self, routes):
        """
        链式重分配：移动一个客户链到另一条路径的最佳位置

        参数:
        routes (list): 当前路径解

        返回:
        bool: 是否成功执行操作
        """
        non_empty_routes = [i for i, route in enumerate(routes) if len(route) >= 2]
        if not non_empty_routes:
            return False

        source_idx = random.choice(non_empty_routes)
        source_route = routes[source_idx]

        # 选择要移动的链长度
        chain_length = random.randint(1, min(3, len(source_route)))
        start_pos = random.randint(0, len(source_route) - chain_length)
        chain = source_route[start_pos : start_pos + chain_length]

        # 计算链的需求
        chain_demand = sum(self.demand[c] for c in chain)

        # 尝试所有其他路径
        target_routes = list(range(self.num_vehicles))
        random.shuffle(target_routes)

        for target_idx in target_routes:
            if target_idx == source_idx:
                continue

            target_route = routes[target_idx]
            current_load = sum(self.demand[c] for c in target_route)

            if current_load + chain_demand <= self.capacity:
                # 找到最佳插入位置（最小化距离增加）
                best_position = 0
                best_cost_increase = float("inf")

                for pos in range(len(target_route) + 1):
                    # 计算插入成本
                    cost_increase = 0

                    if pos == 0:
                        if target_route:
                            cost_increase = (
                                self.distance_matrix[0][chain[0]]
                                + self.distance_matrix[chain[-1]][target_route[0]]
                                - self.distance_matrix[0][target_route[0]]
                            )
                        else:
                            cost_increase = (
                                self.distance_matrix[0][chain[0]]
                                + self.distance_matrix[chain[-1]][0]
                            )
                    elif pos == len(target_route):
                        cost_increase = (
                            self.distance_matrix[target_route[-1]][chain[0]]
                            + self.distance_matrix[chain[-1]][0]
                            - self.distance_matrix[target_route[-1]][0]
                        )
                    else:
                        cost_increase = (
                            self.distance_matrix[target_route[pos - 1]][chain[0]]
                            + self.distance_matrix[chain[-1]][target_route[pos]]
                            - self.distance_matrix[target_route[pos - 1]][
                                target_route[pos]
                            ]
                        )

                    if cost_increase < best_cost_increase:
                        best_cost_increase = cost_increase
                        best_position = pos

                # 执行移动
                for c in chain:
                    source_route.remove(c)
                for i, c in enumerate(chain):
                    target_route.insert(best_position + i, c)

                return True

        return False

    def adaptive_neighborhood_selection(self):
        """
        自适应邻域操作选择：根据历史成功率动态调整概率

        返回:
        str: 选择的操作类型
        """
        # 计算成功率
        success_rates = {}
        for op in self.operation_probs.keys():
            attempts = self.operation_attempts[op]
            if attempts > 0:
                success_rates[op] = self.operation_success[op] / attempts
            else:
                success_rates[op] = 0.5  # 默认成功率

        # 使用轮盘赌选择，偏向成功率高的操作
        total_score = sum(success_rates.values())
        if total_score == 0:
            return random.choice(list(self.operation_probs.keys()))

        probs = [success_rates[op] / total_score for op in self.operation_probs.keys()]
        operations = list(self.operation_probs.keys())

        # 使用random.choices代替np.random.choice避免numpy依赖
        return random.choices(operations, weights=probs)[0]

    def generate_neighbor_solution(self, routes):
        """
        生成邻域解：自适应选择邻域操作

        参数:
        routes (list): 当前路径解

        返回:
        bool: 是否成功生成邻域解
        """
        operation = self.adaptive_neighborhood_selection()
        self.operation_attempts[operation] += 1

        success = False
        # 尝试多次以提高成功率
        for attempt in range(3):
            if operation == "swap":
                success = self.swap_customers(routes)
            elif operation == "relocate":
                success = self.relocate_customer(routes)
            elif operation == "two_opt":
                success = self.two_opt(routes)
            elif operation == "or_opt":
                success = self.or_opt(routes)
            elif operation == "cross_exchange":
                success = self.cross_route_exchange(routes)
            elif operation == "chain_relocation":
                success = self.chain_relocation(routes)

            if success:
                break

        # 如果原操作失败，尝试其他操作
        if not success:
            other_operations = [
                op for op in self.operation_probs.keys() if op != operation
            ]
            # 添加简单重分配作为后备操作
            other_operations.append("simple_relocate")

            for other_op in other_operations:
                if other_op == "swap":
                    success = self.swap_customers(routes)
                elif other_op == "relocate":
                    success = self.relocate_customer(routes)
                elif other_op == "two_opt":
                    success = self.two_opt(routes)
                elif other_op == "or_opt":
                    success = self.or_opt(routes)
                elif other_op == "cross_exchange":
                    success = self.cross_route_exchange(routes)
                elif other_op == "chain_relocation":
                    success = self.chain_relocation(routes)
                elif other_op == "simple_relocate":
                    success = self.simple_relocate(routes)

                if success:
                    # 更新统计到实际成功的操作
                    if other_op in self.operation_attempts:
                        self.operation_attempts[other_op] += 1
                        self.operation_success[other_op] += 1
                    break

        if success:
            self.operation_success[operation] += 1

        return success

    def local_search(self, routes, max_iterations=80):  # 增加局部搜索迭代次数
        """
        局部搜索加速：在当前解附近进行密集搜索

        参数:
        routes (list): 当前路径解
        max_iterations (int): 最大局部搜索迭代次数

        返回:
        tuple: (改进的解, 是否有改进)
        """
        current_distance = self.calculate_total_distance(routes)
        best_routes = [route[:] for route in routes]
        best_distance = current_distance
        improved = False

        for _ in range(max_iterations):
            # 尝试所有邻域操作，包括新增的强化操作
            for operation in [
                "two_opt",
                "or_opt",
                "swap",
                "relocate",
                "cross_exchange",
                "chain_relocation",
            ]:
                test_routes = [route[:] for route in best_routes]
                success = False

                if operation == "two_opt":
                    success = self.two_opt(test_routes)
                elif operation == "or_opt":
                    success = self.or_opt(test_routes)
                elif operation == "swap":
                    success = self.swap_customers(test_routes)
                elif operation == "relocate":
                    success = self.relocate_customer(test_routes)
                elif operation == "cross_exchange":
                    success = self.cross_route_exchange(test_routes)
                elif operation == "chain_relocation":
                    success = self.chain_relocation(test_routes)

                if success:
                    test_distance = self.calculate_total_distance(test_routes)
                    if test_distance < best_distance:
                        best_routes = test_routes
                        best_distance = test_distance
                        improved = True

        # 更新原始解
        for i, route in enumerate(best_routes):
            routes[i] = route

        return routes, improved

    def update_elite_solutions(self, solution, distance):
        """
        更新精英解集 - 增强多样性维护

        参数:
        solution (list): 解
        distance (int): 解的目标值
        """
        # 检查是否已存在相似距离的解（更严格的多样性控制）
        similarity_threshold = max(1, distance * 0.001)  # 0.1%的相似度阈值
        if any(
            abs(elite["distance"] - distance) < similarity_threshold
            for elite in self.elite_solutions
        ):
            return

        elite_solution = {
            "solution": [route[:] for route in solution],
            "distance": distance,
        }

        self.elite_solutions.append(elite_solution)

        # 按距离排序并保持精英解集大小
        self.elite_solutions.sort(key=lambda x: x["distance"])

        # 在保持精英解集大小的同时，确保解的多样性
        if len(self.elite_solutions) > self.max_elite_size:
            # 移除最相似的解而不是简单截断
            self._maintain_elite_diversity()

    def _maintain_elite_diversity(self):
        """
        维护精英解集的多样性
        """
        while len(self.elite_solutions) > self.max_elite_size:
            # 计算所有解对之间的相似度
            min_diversity = float("inf")
            most_similar_pair = (0, 1)

            for i in range(len(self.elite_solutions)):
                for j in range(i + 1, len(self.elite_solutions)):
                    # 计算解的结构相似度（基于路径重叠度）
                    similarity = self._calculate_solution_similarity(
                        self.elite_solutions[i]["solution"],
                        self.elite_solutions[j]["solution"],
                    )

                    if similarity < min_diversity:
                        min_diversity = similarity
                        most_similar_pair = (i, j)

            # 移除质量较差的那个解
            if (
                self.elite_solutions[most_similar_pair[0]]["distance"]
                > self.elite_solutions[most_similar_pair[1]]["distance"]
            ):
                self.elite_solutions.pop(most_similar_pair[0])
            else:
                self.elite_solutions.pop(most_similar_pair[1])

    def _calculate_solution_similarity(self, solution1, solution2):
        """
        计算两个解的结构相似度

        参数:
        solution1, solution2: 两个解

        返回:
        float: 相似度分数（越高越相似）
        """
        # 简化的相似度计算：基于客户在相同车辆的比例
        total_customers = self.num_nodes - 1
        same_vehicle_count = 0

        # 为每个解创建客户到车辆的映射
        customer_to_vehicle1 = {}
        customer_to_vehicle2 = {}

        for vehicle_idx, route in enumerate(solution1):
            for customer in route:
                customer_to_vehicle1[customer] = vehicle_idx

        for vehicle_idx, route in enumerate(solution2):
            for customer in route:
                customer_to_vehicle2[customer] = vehicle_idx

        # 计算在同一车辆中的客户对数量
        for customer1 in range(1, self.num_nodes):
            for customer2 in range(customer1 + 1, self.num_nodes):
                if (
                    customer1 in customer_to_vehicle1
                    and customer2 in customer_to_vehicle1
                    and customer1 in customer_to_vehicle2
                    and customer2 in customer_to_vehicle2
                ):
                    if (
                        customer_to_vehicle1[customer1]
                        == customer_to_vehicle1[customer2]
                        and customer_to_vehicle2[customer1]
                        == customer_to_vehicle2[customer2]
                    ):
                        same_vehicle_count += 1

        # 计算相似度比例
        total_pairs = total_customers * (total_customers - 1) // 2
        similarity = same_vehicle_count / total_pairs if total_pairs > 0 else 0

        return similarity

    def restart_from_elite(self):
        """
        从精英解重启：选择一个精英解并进行扰动

        返回:
        list: 重启的解
        """
        if not self.elite_solutions:
            return self.generate_initial_solution_greedy()

        # 选择精英解（偏向较好的解）
        weights = [1.0 / (i + 1) for i in range(len(self.elite_solutions))]
        total_weight = sum(weights)
        normalized_weights = [w / total_weight for w in weights]

        # 使用random.choices代替np.random.choice
        elite_idx = random.choices(
            range(len(self.elite_solutions)), weights=normalized_weights
        )[0]

        base_solution = [
            route[:] for route in self.elite_solutions[elite_idx]["solution"]
        ]

        # 对精英解进行扰动
        for _ in range(random.randint(5, 15)):
            self.generate_neighbor_solution(base_solution)

        print(
            f"从精英解 {elite_idx + 1} 重启 (距离: {self.elite_solutions[elite_idx]['distance']})"
        )
        return base_solution

    def diversified_restart(self):
        """
        多样化重启策略：使用不同的重启方法增加解的多样性

        返回:
        list: 重启的解
        """
        restart_methods = [
            "elite_perturbation",
            "random_destruction",
            "route_merge_split",
        ]
        method = random.choice(restart_methods)

        if method == "elite_perturbation" and self.elite_solutions:
            return self.restart_from_elite()
        elif method == "random_destruction":
            return self.random_destruction_restart()
        elif method == "route_merge_split":
            return self.route_merge_split_restart()
        else:
            return self.generate_initial_solution_greedy()

    def random_destruction_restart(self):
        """
        随机破坏重启：从当前最优解开始，随机破坏部分结构后重构

        返回:
        list: 重启的解
        """
        if not self.elite_solutions:
            return self.generate_initial_solution_greedy()

        # 选择一个较好的精英解作为基础
        base_solution = [route[:] for route in self.elite_solutions[0]["solution"]]

        # 随机选择一些客户重新分配
        all_customers = []
        for route in base_solution:
            all_customers.extend(route)

        if not all_customers:
            return self.generate_initial_solution_greedy()

        # 破坏25%-40%的分配
        destroy_count = random.randint(
            len(all_customers) // 4, len(all_customers) * 2 // 5
        )
        customers_to_destroy = random.sample(
            all_customers, min(destroy_count, len(all_customers))
        )

        # 移除选中的客户
        for customer in customers_to_destroy:
            for route in base_solution:
                if customer in route:
                    route.remove(customer)
                    break

        # 重新分配这些客户
        for customer in customers_to_destroy:
            # 找到容量允许的车辆
            possible_vehicles = []
            for i, route in enumerate(base_solution):
                current_load = sum(self.demand[c] for c in route)
                if current_load + self.demand[customer] <= self.capacity:
                    possible_vehicles.append(i)

            if possible_vehicles:
                chosen_vehicle = random.choice(possible_vehicles)
                base_solution[chosen_vehicle].append(customer)
            else:
                # 如果没有合适的车辆，分配给负载最小的车辆
                min_load_vehicle = min(
                    range(self.num_vehicles),
                    key=lambda v: sum(self.demand[c] for c in base_solution[v]),
                )
                base_solution[min_load_vehicle].append(customer)

        print(f"随机破坏重启: 重新分配了 {len(customers_to_destroy)} 个客户")
        return base_solution

    def route_merge_split_restart(self):
        """
        路径合并分割重启：合并某些路径然后重新分割

        返回:
        list: 重启的解
        """
        if not self.elite_solutions:
            return self.generate_initial_solution_greedy()

        base_solution = [route[:] for route in self.elite_solutions[0]["solution"]]
        non_empty_routes = [i for i, route in enumerate(base_solution) if route]

        if len(non_empty_routes) < 2:
            return base_solution

        # 随机选择2-3条路径进行合并
        merge_count = min(random.randint(2, 3), len(non_empty_routes))
        routes_to_merge = random.sample(non_empty_routes, merge_count)

        # 合并选中的路径
        merged_customers = []
        for route_idx in sorted(routes_to_merge, reverse=True):
            merged_customers.extend(base_solution[route_idx])
            base_solution[route_idx] = []

        # 重新分配合并的客户
        random.shuffle(merged_customers)
        for customer in merged_customers:
            # 使用贪心策略重新分配
            best_vehicle = None
            best_cost = float("inf")

            for i in range(self.num_vehicles):
                current_load = sum(self.demand[c] for c in base_solution[i])
                if current_load + self.demand[customer] <= self.capacity:
                    # 计算插入成本
                    if not base_solution[i]:
                        cost = (
                            self.distance_matrix[0][customer]
                            + self.distance_matrix[customer][0]
                        )
                    else:
                        # 简化：插入到路径末尾的成本
                        last_customer = base_solution[i][-1]
                        cost = (
                            self.distance_matrix[last_customer][customer]
                            + self.distance_matrix[customer][0]
                            - self.distance_matrix[last_customer][0]
                        )

                    if cost < best_cost:
                        best_cost = cost
                        best_vehicle = i

            if best_vehicle is not None:
                base_solution[best_vehicle].append(customer)
            else:
                # 容量约束下找最佳车辆
                min_load_vehicle = min(
                    range(self.num_vehicles),
                    key=lambda v: sum(self.demand[c] for c in base_solution[v]),
                )
                base_solution[min_load_vehicle].append(customer)

        print(
            f"路径合并分割重启: 合并了 {merge_count} 条路径，重新分配了 {len(merged_customers)} 个客户"
        )
        return base_solution

    def dynamic_temperature_adjustment(
        self, temp, iteration, max_iterations, acceptance_rate, target_rate=0.3
    ):
        """
        动态温度调整：根据接受率自适应调整降温速度

        参数:
        temp (float): 当前温度
        iteration (int): 当前迭代次数
        max_iterations (int): 最大迭代次数
        acceptance_rate (float): 当前接受率
        target_rate (float): 目标接受率

        返回:
        float: 调整后的温度
        """
        progress = iteration / max_iterations

        # 基础降温 - 更慢的降温速度用于大规模问题
        base_cooling = 0.998  # 从0.995调整到0.998，降温更慢

        # 根据接受率调整降温速度
        if acceptance_rate > target_rate * 1.5:
            # 接受率过高，加快降温
            cooling_rate = base_cooling * 0.995  # 更保守的加速降温
        elif acceptance_rate < target_rate * 0.5:
            # 接受率过低，减慢降温
            cooling_rate = base_cooling * 1.008  # 更明显的减速降温
        else:
            cooling_rate = base_cooling

        # 在搜索后期进一步调整
        if progress > 0.8:
            cooling_rate *= 0.998  # 后期更慢的降温

        return temp * cooling_rate

    def simulated_annealing(
        self,
        initial_temp=2500,  # 增加初始温度，提供更强的全局搜索能力
        final_temp=0.001,  # 降低终止温度，进行更精细的搜索
        max_iterations=50000,  # 大幅增加迭代次数
        local_search_interval=800,  # 减少局部搜索间隔，增加优化频率
    ):
        """
         模拟退火算法主函数

        参数:
        initial_temp (float): 初始温度
        final_temp (float): 终止温度
        max_iterations (int): 最大迭代次数
        local_search_interval (int): 局部搜索间隔

        返回:
        tuple: (最优解, 最优距离, 收敛历史, 算法统计)
        """
        print("开始 模拟退火算法")
        print(f"参数: 初始温度={initial_temp}, 终止温度={final_temp}")
        print(f"最大迭代={max_iterations}, 局部搜索间隔={local_search_interval}")

        # 生成高质量初始解
        current_solution = self.generate_initial_solution_greedy()
        current_distance = self.calculate_total_distance(current_solution)

        # 初始化最优解
        best_solution = [route[:] for route in current_solution]
        best_distance = current_distance

        # 算法状态
        temp = initial_temp
        iteration = 0
        convergence_history = []
        accepted_solutions = 0
        total_evaluations = 0
        restart_count = 0
        local_search_count = 0

        # 性能统计
        stats = {
            "operation_stats": copy.deepcopy(self.operation_success),
            "restart_points": [],
            "local_search_improvements": 0,
            "temperature_history": [],
            "acceptance_history": [],
        }

        start_time = time.time()
        last_improvement_iter = 0

        print(f"初始解距离: {current_distance}")

        # 主循环
        while temp > final_temp and iteration < max_iterations:
            # 生成邻域解
            new_solution = [route[:] for route in current_solution]
            neighbor_generated = self.generate_neighbor_solution(new_solution)

            if not neighbor_generated:
                iteration += 1
                # 记录收敛历史（即使没有生成邻域解也要记录）
                convergence_history.append(best_distance)
                continue

            new_distance = self.calculate_total_distance(new_solution)
            total_evaluations += 1

            # 计算接受概率
            delta = new_distance - current_distance
            accept = False

            if delta < 0:  # 更好的解
                accept = True
            elif temp > 0:
                accept_prob = math.exp(-delta / temp)
                accept = random.random() < accept_prob

            if accept:
                current_solution = new_solution
                current_distance = new_distance
                accepted_solutions += 1

                # 更新最优解
                if current_distance < best_distance:
                    best_solution = [route[:] for route in current_solution]
                    best_distance = current_distance
                    last_improvement_iter = iteration
                    self.no_improvement_count = 0

                    # 更新精英解集
                    self.update_elite_solutions(best_solution, best_distance)

                    print(f"  新最优解: {best_distance} (迭代 {iteration})")

            # 记录收敛历史
            convergence_history.append(best_distance)

            # 计算当前接受率
            if total_evaluations > 0:
                current_acceptance_rate = accepted_solutions / total_evaluations
            else:
                current_acceptance_rate = 0

            # 动态温度调整
            temp = self.dynamic_temperature_adjustment(
                temp, iteration, max_iterations, current_acceptance_rate
            )

            # 记录统计信息
            if iteration % 100 == 0:
                stats["temperature_history"].append(temp)
                stats["acceptance_history"].append(current_acceptance_rate)

            # 局部搜索
            if iteration % local_search_interval == 0 and iteration > 0:
                print(f"  执行局部搜索 (迭代 {iteration})")
                improved_solution, improved = self.local_search(current_solution)
                if improved:
                    current_distance = self.calculate_total_distance(current_solution)
                    stats["local_search_improvements"] += 1
                    if current_distance < best_distance:
                        best_solution = [route[:] for route in current_solution]
                        best_distance = current_distance
                        last_improvement_iter = iteration
                local_search_count += 1

            # 重启机制
            self.no_improvement_count = iteration - last_improvement_iter
            if self.no_improvement_count >= self.restart_threshold:
                print(f"  触发重启机制 (迭代 {iteration})")
                current_solution = self.diversified_restart()
                current_distance = self.calculate_total_distance(current_solution)
                last_improvement_iter = iteration
                restart_count += 1
                stats["restart_points"].append(iteration)

                # 重置温度 - 针对大规模问题的重启策略
                temp = max(initial_temp * 0.5, temp * 3.0)  # 更强的温度重置

            iteration += 1

            # 进度输出
            if iteration % 2000 == 0:
                elapsed_time = time.time() - start_time
                print(
                    f"  迭代 {iteration}: 最优={best_distance}, 当前={current_distance}"
                )
                print(f"    温度={temp:.3f}, 接受率={current_acceptance_rate:.3f}")
                print(f"    重启次数={restart_count}, 用时={elapsed_time:.1f}s")

        total_time = time.time() - start_time
        final_acceptance_rate = (
            accepted_solutions / total_evaluations if total_evaluations > 0 else 0
        )

        # 最终统计
        stats["operation_stats"] = self.operation_success
        stats["final_acceptance_rate"] = final_acceptance_rate
        stats["restart_count"] = restart_count
        stats["local_search_count"] = local_search_count
        stats["total_time"] = total_time

        print("\n算法完成:")
        print(f"  迭代次数: {iteration}")
        print(f"  总用时: {total_time:.2f}s")
        print(f"  最终接受率: {final_acceptance_rate:.3f}")
        print(f"  重启次数: {restart_count}")
        print(f"  局部搜索次数: {local_search_count}")
        print(f"  精英解数量: {len(self.elite_solutions)}")

        return best_solution, best_distance, convergence_history, stats

    def validate_solution(self, routes):
        """验证解的有效性"""
        all_customers = set()
        for route in routes:
            for customer in route:
                if customer in all_customers:
                    return False, f"客户 {customer} 被访问多次"
                all_customers.add(customer)

        expected_customers = set(range(1, self.num_nodes))
        if all_customers != expected_customers:
            missing = expected_customers - all_customers
            return False, f"客户 {missing} 未被访问"

        for i, route in enumerate(routes):
            route_demand = sum([self.demand[customer] for customer in route])
            if route_demand > self.capacity:
                return False, f"车辆 {i + 1} 超载: {route_demand} > {self.capacity}"

        return True, "解有效"

    def print_solution_details(self, routes):
        """打印解的详细信息"""
        print("\n=== 优化解详细信息 ===")

        is_valid, message = self.validate_solution(routes)
        print(f"解的有效性: {message}")

        if not is_valid:
            return

        total_distance = self.calculate_total_distance(routes)
        total_demand = 0
        used_vehicles = 0

        for i, route in enumerate(routes):
            if len(route) == 0:
                print(f"车辆 {i + 1}: 空闲")
                continue

            used_vehicles += 1
            route_demand = sum([self.demand[customer] for customer in route])
            route_distance = self.calculate_route_distance(route)

            print(f"车辆 {i + 1}: 0 -> {' -> '.join(map(str, route))} -> 0")
            print(
                f"  需求量: {route_demand}/{self.capacity} "
                f"(利用率: {route_demand / self.capacity * 100:.1f}%)"
            )
            print(f"  距离: {route_distance}")

            total_demand += route_demand

        print(f"\n总距离: {total_distance}")
        print(f"总需求: {total_demand}")
        print(
            f"车辆利用率: {used_vehicles}/{self.num_vehicles} "
            f"({used_vehicles / self.num_vehicles * 100:.1f}%)"
        )

        if used_vehicles > 0:
            vehicle_loads = [
                sum([self.demand[c] for c in route])
                for route in routes
                if len(route) > 0
            ]
            avg_load_rate = (
                sum(vehicle_loads) / len(vehicle_loads) / self.capacity * 100
            )
            print(f"平均载重利用率: {avg_load_rate:.1f}%")

    def print_algorithm_stats(self, stats):
        """打印算法统计信息"""
        print("\n=== 算法性能统计 ===")

        print("邻域操作统计:")
        total_attempts = sum(self.operation_attempts.values())
        for op in self.operation_probs.keys():
            attempts = self.operation_attempts[op]
            successes = self.operation_success[op]
            success_rate = successes / attempts if attempts > 0 else 0
            usage_rate = attempts / total_attempts if total_attempts > 0 else 0
            print(f"  {op}: 使用率 {usage_rate:.3f}, 成功率 {success_rate:.3f}")

        print("\n重启统计:")
        print(f"  重启次数: {stats['restart_count']}")
        print(f"  重启点: {stats['restart_points']}")

        print("\n局部搜索统计:")
        print(f"  执行次数: {stats['local_search_count']}")
        print(f"  改进次数: {stats['local_search_improvements']}")

        print(f"\n精英解集: {len(self.elite_solutions)} 个解")
        for i, elite in enumerate(self.elite_solutions):
            print(f"  精英解 {i + 1}: 距离 {elite['distance']}")


def convert_numpy_types(obj):
    """将numpy类型转换为Python原生类型，用于JSON序列化"""
    # 由于移除了numpy依赖，这个函数主要处理其他类型转换
    if isinstance(obj, dict):
        return {key: convert_numpy_types(value) for key, value in obj.items()}
    elif isinstance(obj, list):
        return [convert_numpy_types(item) for item in obj]
    else:
        return obj


def read_vrp_data(filename, instance_num=0):
    """读取CVRP测试数据文件"""
    with open(filename, "r") as file:
        lines = file.readlines()

    instance_start = None
    for i, line in enumerate(lines):
        if f"instance {instance_num}" in line:
            instance_start = i + 1
            break

    if instance_start is None:
        raise ValueError(f"实例 {instance_num} 在文件中未找到")

    nodes_vehicles = lines[instance_start].strip().split()
    num_nodes = int(nodes_vehicles[0])
    num_vehicles = int(nodes_vehicles[1])

    capacity_line = lines[instance_start + 1].strip()
    capacity = int(capacity_line.split(":")[1].strip())

    coords = []
    coord_start = instance_start + 3
    for i in range(num_nodes):
        coord_line = lines[coord_start + i].strip().split()
        x, y = int(coord_line[1]), int(coord_line[2])
        coords.append((x, y))

    demand = []
    demand_start = coord_start + num_nodes + 1
    for i in range(num_nodes):
        demand_line = lines[demand_start + i].strip().split()
        demand_val = int(demand_line[1])
        demand.append(demand_val)

    return num_nodes, num_vehicles, capacity, coords, demand


def plot_optimized_routes(solver, solution, filename, stats=None):
    """绘制优化的车辆路径图"""
    plt.figure(figsize=(16, 12))
    colors = [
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
        "magenta",
        "yellow",
    ]

    # 绘制配送中心
    plt.scatter(
        solver.coords[0][0],
        solver.coords[0][1],
        c="black",
        s=400,
        marker="s",
        label="配送中心",
        zorder=5,
        edgecolors="white",
        linewidth=3,
    )

    total_distance = solver.calculate_total_distance(solution)

    for i, route in enumerate(solution):
        if len(route) == 0:
            continue

        color = colors[i % len(colors)]
        route_distance = solver.calculate_route_distance(route)

        # 构建完整路径
        full_route = [0] + route + [0]
        route_coords = [solver.coords[j] for j in full_route]

        # 绘制路径
        route_x, route_y = zip(*route_coords)
        plt.plot(
            route_x,
            route_y,
            color=color,
            linewidth=3,
            marker="o",
            markersize=10,
            label=f"车辆 {i + 1} (距离: {route_distance})",
            alpha=0.8,
            markeredgecolor="white",
            markeredgewidth=1,
        )

        # 标注客户点
        for customer in route:
            plt.annotate(
                str(customer),
                solver.coords[customer],
                xytext=(8, 8),
                textcoords="offset points",
                fontsize=10,
                fontweight="bold",
                bbox=dict(boxstyle="round,pad=0.3", facecolor=color, alpha=0.7),
            )

    plt.title(
        f" CVRP求解结果 (总距离: {total_distance})", fontsize=18, fontweight="bold"
    )
    plt.xlabel("X 坐标", fontsize=14)
    plt.ylabel("Y 坐标", fontsize=14)
    plt.legend(bbox_to_anchor=(1.05, 1), loc="upper left", fontsize=11)
    plt.grid(True, alpha=0.3)

    # 添加统计信息
    if stats:
        info_text = f"重启次数: {stats['restart_count']}\n"
        info_text += f"局部搜索改进: {stats['local_search_improvements']}\n"
        info_text += f"总用时: {stats['total_time']:.1f}s"
        plt.text(
            0.02,
            0.98,
            info_text,
            transform=plt.gca().transAxes,
            fontsize=10,
            verticalalignment="top",
            bbox=dict(boxstyle="round", facecolor="wheat", alpha=0.8),
        )

    plt.tight_layout()
    plt.savefig(filename, dpi=300, bbox_inches="tight")
    plt.close()

    print(f"优化路径图已保存: {filename}")


def plot_enhanced_convergence(convergence_history, filename, stats=None):
    """绘制增强的算法收敛曲线"""
    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(14, 10))

    # 收敛曲线
    ax1.plot(convergence_history, linewidth=2, color="blue", alpha=0.8)
    best_value = min(convergence_history)
    ax1.axhline(
        y=best_value,
        color="red",
        linestyle="--",
        alpha=0.7,
        label=f"最优值: {best_value}",
    )

    if stats and "restart_points" in stats:
        for restart_point in stats["restart_points"]:
            ax1.axvline(x=restart_point, color="green", linestyle=":", alpha=0.7)

    ax1.set_title(" 模拟退火算法收敛过程", fontsize=16, fontweight="bold")
    ax1.set_xlabel("迭代次数", fontsize=12)
    ax1.set_ylabel("最优距离", fontsize=12)
    ax1.legend()
    ax1.grid(True, alpha=0.3)

    # 温度和接受率曲线
    if stats and "temperature_history" in stats and "acceptance_history" in stats:
        temp_history = stats["temperature_history"]
        acceptance_history = stats["acceptance_history"]

        # 确保温度和接受率历史长度一致
        min_length = min(len(temp_history), len(acceptance_history))
        temp_history = temp_history[:min_length]
        acceptance_history = acceptance_history[:min_length]

        # 生成对应的迭代次数轴
        iterations = list(range(0, min_length * 100, 100))[:min_length]

        ax2_twin = ax2.twinx()
        line1 = ax2.plot(
            iterations,
            temp_history,
            "r-",
            linewidth=2,
            label="温度",
            alpha=0.8,
        )
        line2 = ax2_twin.plot(
            iterations,
            acceptance_history,
            "g-",
            linewidth=2,
            label="接受率",
            alpha=0.8,
        )

        ax2.set_xlabel("迭代次数", fontsize=12)
        ax2.set_ylabel("温度", fontsize=12, color="red")
        ax2_twin.set_ylabel("接受率", fontsize=12, color="green")

        # 合并图例
        lines = line1 + line2
        labels = [line.get_label() for line in lines]
        ax2.legend(lines, labels, loc="upper right")

        ax2.grid(True, alpha=0.3)
        ax2.set_title("温度和接受率变化", fontsize=14)

    plt.tight_layout()
    plt.savefig(filename, dpi=300, bbox_inches="tight")
    plt.close()

    print(f"增强收敛图已保存: {filename}")


def main():
    """主函数：使用优化算法求解所有测试实例"""
    print("=" * 70)
    print(" 车辆路径问题(CVRP)模拟退火算法求解器")
    print("=" * 70)

    filename = "CVRP-test-5.txt"
    results = []
    all_stats = []

    # 求解所有实例
    for instance_num in range(6):
        try:
            print(f"\n{'=' * 60}")
            print(f"正在求解实例 {instance_num}")
            print(f"{'=' * 60}")

            # 读取数据
            num_nodes, num_vehicles, capacity, coords, demand = read_vrp_data(
                filename, instance_num
            )

            print(f"问题规模: {num_nodes} 个节点, {num_vehicles} 辆车, 容量 {capacity}")
            print(
                f"总需求: {sum(demand[1:])}, 理论最少车辆数: {math.ceil(sum(demand[1:]) / capacity)}"
            )

            # 创建优化求解器
            solver = OptimizedCVRPSolver(coords, demand, num_vehicles, capacity)

            # 运行优化算法
            # 根据问题规模调整参数
            if num_nodes <= 20:
                # 小规模问题
                initial_temp = 1500
                max_iter = 25000
                search_interval = 500
            elif num_nodes <= 50:
                # 中等规模问题
                initial_temp = 2500
                max_iter = 40000
                search_interval = 600
            else:
                # 大规模问题 - 增强搜索能力
                initial_temp = 3500  # 更高的初始温度
                max_iter = 80000  # 更多的迭代次数
                search_interval = 400  # 更频繁的局部搜索

            best_solution, best_distance, convergence_history, stats = (
                solver.simulated_annealing(
                    initial_temp=initial_temp,
                    final_temp=0.001,  # 使用更精细的终止温度
                    max_iterations=max_iter,
                    local_search_interval=search_interval,
                )
            )

            # 打印详细结果
            solver.print_solution_details(best_solution)
            solver.print_algorithm_stats(stats)

            # 保存图像
            plot_optimized_routes(
                solver,
                best_solution,
                f"optimized_routes_instance_{instance_num}.png",
                stats,
            )
            plot_enhanced_convergence(
                convergence_history,
                f"optimized_convergence_instance_{instance_num}.png",
                stats,
            )

            # 记录结果
            result = {
                "instance": instance_num,
                "nodes": num_nodes,
                "vehicles": num_vehicles,
                "capacity": capacity,
                "best_distance": best_distance,
                "total_demand": sum(demand[1:]),
                "computation_time": stats["total_time"],
                "restart_count": stats["restart_count"],
                "local_search_improvements": stats["local_search_improvements"],
                "final_acceptance_rate": stats["final_acceptance_rate"],
            }
            results.append(result)
            all_stats.append(stats)

        except Exception as e:
            print(f"实例 {instance_num} 求解失败: {e}")
            import traceback

            traceback.print_exc()

    # 保存结果摘要
    print(f"\n{'=' * 60}")
    print("所有实例求解完成！优化结果摘要:")
    print(f"{'=' * 60}")

    for result in results:
        print(
            f"实例 {result['instance']}: 节点数={result['nodes']}, "
            f"最优距离={result['best_distance']}, "
            f"用时={result['computation_time']:.1f}s, "
            f"重启={result['restart_count']}次"
        )

    # 保存详细结果（转换numpy类型）
    results_to_save = convert_numpy_types(
        {"results": results, "algorithm_stats": all_stats}
    )

    with open("optimized_results.json", "w", encoding="utf-8") as f:
        json.dump(
            results_to_save,
            f,
            ensure_ascii=False,
            indent=2,
        )

    print("\n详细结果已保存到: optimized_results.json")

    # 计算性能提升统计
    if results:
        avg_time = sum(r["computation_time"] for r in results) / len(results)
        total_restarts = sum(r["restart_count"] for r in results)
        total_improvements = sum(r["local_search_improvements"] for r in results)

        print("\n总体性能统计:")
        print(f"  平均求解时间: {avg_time:.1f}s")
        print(f"  总重启次数: {total_restarts}")
        print(f"  总局部搜索改进: {total_improvements}")


if __name__ == "__main__":
    main()
