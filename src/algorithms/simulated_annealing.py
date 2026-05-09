"""
模拟退火算法 - 解决CVRP问题
"""

import random
import math
import numpy as np
from typing import List, Tuple, Dict
import copy


class SimulatedAnnealing:
    """模拟退火算法求解CVRP"""

    def __init__(
        self,
        distance_matrix: np.ndarray,
        demands: Dict[int, int],
        capacity: int,
        num_vehicles: int,
        node_ids: List[int],
        initial_temp: float = 1000.0,
        final_temp: float = 0.1,
        cooling_rate: float = 0.95,
        max_iterations: int = 1000,
    ):
        """
        初始化模拟退火算法参数

        Args:
            distance_matrix: 距离矩阵
            demands: 节点需求字典
            capacity: 车辆容量
            num_vehicles: 车辆数量
            node_ids: 节点ID列表
            initial_temp: 初始温度
            final_temp: 终止温度
            cooling_rate: 降温速率
            max_iterations: 最大迭代次数
        """
        self.distance_matrix = distance_matrix
        self.demands = demands
        self.capacity = capacity
        self.num_vehicles = num_vehicles
        self.node_ids = node_ids
        self.initial_temp = initial_temp
        self.final_temp = final_temp
        self.cooling_rate = cooling_rate
        self.max_iterations = max_iterations

        # 客户节点（除仓库外）
        self.customers = [i for i in range(1, len(node_ids))]

        # 历史记录
        self.best_distances = []
        self.temperatures = []
        self.acceptance_rates = []

    def generate_initial_solution(self) -> List[List[int]]:
        """生成初始解 - 使用最近邻算法"""
        depot_idx = 0
        unvisited = set(self.customers)
        solution = []

        while unvisited:
            current_route = []
            current_load = 0
            current_pos = depot_idx

            while unvisited:
                # 找到最近的可行客户
                best_customer = None
                min_distance = float("inf")

                for customer in unvisited:
                    customer_demand = self.demands.get(self.node_ids[customer], 0)

                    # 检查容量约束
                    if current_load + customer_demand <= self.capacity:
                        distance = self.distance_matrix[current_pos][customer]
                        if distance < min_distance:
                            min_distance = distance
                            best_customer = customer

                if best_customer is None:
                    break

                # 添加到当前路径
                current_route.append(best_customer)
                current_load += self.demands.get(self.node_ids[best_customer], 0)
                current_pos = best_customer
                unvisited.remove(best_customer)

            if current_route:
                solution.append(current_route)

        return solution

    def calculate_solution_distance(self, solution: List[List[int]]) -> float:
        """计算解的总距离"""
        total_distance = 0.0
        depot_idx = 0

        for route in solution:
            if not route:
                continue

            # 从仓库到第一个客户
            total_distance += self.distance_matrix[depot_idx][route[0]]

            # 路径中相邻客户间的距离
            for i in range(len(route) - 1):
                total_distance += self.distance_matrix[route[i]][route[i + 1]]

            # 从最后一个客户回到仓库
            total_distance += self.distance_matrix[route[-1]][depot_idx]

        return total_distance

    def generate_neighbor(self, solution: List[List[int]]) -> List[List[int]]:
        """生成邻域解"""
        neighbor = copy.deepcopy(solution)

        # 随机选择邻域操作
        operations = [
            "swap_within_route",
            "swap_between_routes",
            "relocate_within_route",
            "relocate_between_routes",
            "reverse_segment",
        ]

        operation = random.choice(operations)

        if operation == "swap_within_route":
            self._swap_within_route(neighbor)
        elif operation == "swap_between_routes":
            self._swap_between_routes(neighbor)
        elif operation == "relocate_within_route":
            self._relocate_within_route(neighbor)
        elif operation == "relocate_between_routes":
            self._relocate_between_routes(neighbor)
        else:  # reverse_segment
            self._reverse_segment(neighbor)

        return neighbor

    def _swap_within_route(self, solution: List[List[int]]):
        """路径内交换两个客户"""
        if not solution:
            return

        # 选择一条非空路径
        non_empty_routes = [i for i, route in enumerate(solution) if len(route) >= 2]
        if not non_empty_routes:
            return

        route_idx = random.choice(non_empty_routes)
        route = solution[route_idx]

        # 交换两个位置
        i, j = random.sample(range(len(route)), 2)
        route[i], route[j] = route[j], route[i]

    def _swap_between_routes(self, solution: List[List[int]]):
        """路径间交换客户"""
        if len(solution) < 2:
            return

        # 选择两条不同的路径
        route_indices = random.sample(range(len(solution)), 2)
        route1 = solution[route_indices[0]]
        route2 = solution[route_indices[1]]

        if not route1 or not route2:
            return

        # 选择要交换的客户
        customer1_idx = random.randint(0, len(route1) - 1)
        customer2_idx = random.randint(0, len(route2) - 1)

        customer1 = route1[customer1_idx]
        customer2 = route2[customer2_idx]

        # 检查交换后的容量约束
        demand1 = self.demands.get(self.node_ids[customer1], 0)
        demand2 = self.demands.get(self.node_ids[customer2], 0)

        load1 = sum(self.demands.get(self.node_ids[c], 0) for c in route1)
        load2 = sum(self.demands.get(self.node_ids[c], 0) for c in route2)

        new_load1 = load1 - demand1 + demand2
        new_load2 = load2 - demand2 + demand1

        if new_load1 <= self.capacity and new_load2 <= self.capacity:
            route1[customer1_idx] = customer2
            route2[customer2_idx] = customer1

    def _relocate_within_route(self, solution: List[List[int]]):
        """路径内重新定位客户"""
        if not solution:
            return

        # 选择一条路径
        non_empty_routes = [i for i, route in enumerate(solution) if len(route) >= 2]
        if not non_empty_routes:
            return

        route_idx = random.choice(non_empty_routes)
        route = solution[route_idx]

        # 选择要移动的客户和目标位置
        from_idx = random.randint(0, len(route) - 1)
        to_idx = random.randint(0, len(route) - 1)

        if from_idx != to_idx:
            customer = route.pop(from_idx)
            route.insert(to_idx, customer)

    def _relocate_between_routes(self, solution: List[List[int]]):
        """路径间重新定位客户"""
        if len(solution) < 2:
            return

        # 选择源路径和目标路径
        source_routes = [i for i, route in enumerate(solution) if len(route) > 0]
        if not source_routes:
            return

        source_route_idx = random.choice(source_routes)
        target_route_idx = random.choice(range(len(solution)))

        if source_route_idx == target_route_idx:
            return

        source_route = solution[source_route_idx]
        target_route = solution[target_route_idx]

        # 选择要移动的客户
        customer_idx = random.randint(0, len(source_route) - 1)
        customer = source_route[customer_idx]
        customer_demand = self.demands.get(self.node_ids[customer], 0)

        # 检查目标路径的容量约束
        target_load = sum(self.demands.get(self.node_ids[c], 0) for c in target_route)

        if target_load + customer_demand <= self.capacity:
            # 移动客户
            source_route.pop(customer_idx)

            # 如果目标路径为空，直接添加
            if not target_route:
                target_route.append(customer)
            else:
                # 随机选择插入位置
                insert_pos = random.randint(0, len(target_route))
                target_route.insert(insert_pos, customer)

    def _reverse_segment(self, solution: List[List[int]]):
        """逆转路径段"""
        if not solution:
            return

        # 选择一条路径
        non_empty_routes = [i for i, route in enumerate(solution) if len(route) >= 2]
        if not non_empty_routes:
            return

        route_idx = random.choice(non_empty_routes)
        route = solution[route_idx]

        # 选择要逆转的段
        if len(route) >= 2:
            start = random.randint(0, len(route) - 2)
            end = random.randint(start + 1, len(route) - 1)
            route[start : end + 1] = route[start : end + 1][::-1]

    def accept_solution(
        self, current_distance: float, new_distance: float, temperature: float
    ) -> bool:
        """接受准则"""
        if new_distance < current_distance:
            return True

        if temperature <= 0:
            return False

        # Metropolis准则
        probability = math.exp(-(new_distance - current_distance) / temperature)
        return random.random() < probability

    def solve(self) -> Tuple[List[List[int]], float, List[float]]:
        """求解CVRP问题"""
        print("开始模拟退火算法求解...")

        # 生成初始解
        current_solution = self.generate_initial_solution()
        current_distance = self.calculate_solution_distance(current_solution)

        # 初始化最佳解
        best_solution = copy.deepcopy(current_solution)
        best_distance = current_distance

        # 初始化参数
        temperature = self.initial_temp
        iteration = 0
        accepted_moves = 0
        total_moves = 0

        self.best_distances = [best_distance]
        self.temperatures = [temperature]

        print(f"初始解距离: {current_distance:.2f}")

        while temperature > self.final_temp and iteration < self.max_iterations:
            # 在当前温度下进行多次尝试
            moves_at_temp = 0
            accepted_at_temp = 0
            max_moves_at_temp = 100

            while moves_at_temp < max_moves_at_temp:
                # 生成邻域解
                neighbor_solution = self.generate_neighbor(current_solution)
                neighbor_distance = self.calculate_solution_distance(neighbor_solution)

                # 接受判断
                if self.accept_solution(
                    current_distance, neighbor_distance, temperature
                ):
                    current_solution = neighbor_solution
                    current_distance = neighbor_distance
                    accepted_moves += 1
                    accepted_at_temp += 1

                    # 更新最佳解
                    if current_distance < best_distance:
                        best_solution = copy.deepcopy(current_solution)
                        best_distance = current_distance

                total_moves += 1
                moves_at_temp += 1

            # 记录历史
            self.best_distances.append(best_distance)
            self.temperatures.append(temperature)

            # 计算接受率
            if moves_at_temp > 0:
                acceptance_rate = accepted_at_temp / moves_at_temp
                self.acceptance_rates.append(acceptance_rate)

            # 降温
            temperature *= self.cooling_rate
            iteration += 1

            # 输出进度
            if iteration % 50 == 0:
                print(
                    f"迭代 {iteration}, 温度: {temperature:.2f}, "
                    f"当前距离: {current_distance:.2f}, 最佳距离: {best_distance:.2f}"
                )

        # 计算总接受率
        total_acceptance_rate = accepted_moves / total_moves if total_moves > 0 else 0

        print(f"模拟退火算法完成:")
        print(f"  最佳距离: {best_distance:.2f}")
        print(f"  总迭代次数: {iteration}")
        print(f"  总接受率: {total_acceptance_rate:.2%}")

        return best_solution, best_distance, self.best_distances


if __name__ == "__main__":
    # 测试模拟退火算法
    print("测试模拟退火算法模块...")

    # 创建测试数据
    test_distance_matrix = np.array(
        [
            [0.0, 1.41, 2.0, 1.41],
            [1.41, 0.0, 1.41, 2.0],
            [2.0, 1.41, 0.0, 1.41],
            [1.41, 2.0, 1.41, 0.0],
        ]
    )

    test_demands = {1: 0, 2: 10, 3: 15, 4: 12}
    test_capacity = 20
    test_num_vehicles = 2
    test_node_ids = [1, 2, 3, 4]

    # 创建模拟退火算法实例
    sa = SimulatedAnnealing(
        distance_matrix=test_distance_matrix,
        demands=test_demands,
        capacity=test_capacity,
        num_vehicles=test_num_vehicles,
        node_ids=test_node_ids,
        initial_temp=100.0,
        final_temp=0.1,
        cooling_rate=0.95,
        max_iterations=200,
    )

    # 求解
    best_solution, best_distance, convergence = sa.solve()

    print(f"最佳解: {best_solution}")
    print(f"最佳距离: {best_distance:.2f}")
    print("测试完成！")
