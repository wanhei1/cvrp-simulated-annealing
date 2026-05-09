"""
模拟退火算法实现
用于求解车辆路径问题(VRP)
"""

import math
import random
import copy
import time
from typing import List, Dict, Tuple, Any, Optional
from utils import calculate_total_distance, is_solution_feasible


class SimulatedAnnealing:
    """模拟退火算法求解器"""

    def __init__(
        self,
        coordinates: Dict[int, Tuple[float, float]],
        demands: Dict[int, int],
        capacity: int,
        num_vehicles: int,
        distance_matrix: Dict[Tuple[int, int], float],
        initial_temp: float = 1000.0,
        final_temp: float = 0.1,
        cooling_rate: float = 0.95,
        max_iterations_per_temp: Optional[int] = None,
        max_time: float = 300.0,
    ):
        """
        初始化模拟退火求解器

        Args:
            coordinates: 节点坐标字典
            demands: 需求量字典
            capacity: 车辆容量
            num_vehicles: 车辆数量
            distance_matrix: 距离矩阵
            initial_temp: 初始温度            final_temp: 最终温度
            cooling_rate: 冷却率
            max_iterations_per_temp: 每个温度的最大迭代次数
            max_time: 最大运行时间(秒)
        """
        self.coordinates = coordinates
        self.demands = demands
        self.capacity = capacity
        self.num_vehicles = num_vehicles
        self.distance_matrix = distance_matrix

        # 算法参数
        self.initial_temp = initial_temp
        self.final_temp = final_temp
        self.cooling_rate = cooling_rate
        self.max_iterations_per_temp = max_iterations_per_temp or 10000
        self.max_time = max_time

        # 运行状态
        self.current_solution = []
        self.best_solution = []
        self.current_cost = float("inf")
        self.best_cost = float("inf")
        self.temperature = initial_temp

        # 统计信息
        self.iterations = 0
        self.accepted_moves = 0
        self.rejected_moves = 0
        self.start_time = 0

        # 历史记录
        self.cost_history = []
        self.temperature_history = []
        self.best_cost_history = []

        # 配送中心（假设为节点1）
        self.depot = 1

    def solve(self, initial_solution: List[List[int]]) -> Tuple[List[List[int]], float]:
        """
        使用模拟退火算法求解VRP

        Args:
            initial_solution: 初始解

        Returns:
            (最优解, 最优成本)
        """
        self.start_time = time.time()

        # 初始化
        self.current_solution = copy.deepcopy(initial_solution)
        self.best_solution = copy.deepcopy(initial_solution)
        self.current_cost = calculate_total_distance(
            self.current_solution, self.distance_matrix
        )
        self.best_cost = self.current_cost
        self.temperature = self.initial_temp

        print(f"初始解成本: {self.current_cost:.2f}")
        print("开始模拟退火优化...")

        # 主循环
        while (
            self.temperature > self.final_temp
            and time.time() - self.start_time < self.max_time
        ):
            self._perform_temperature_iterations()
            self._cool_down()

            # 输出进度
            if self.iterations % 1000 == 0:
                elapsed_time = time.time() - self.start_time
                accept_rate = self.accepted_moves / max(
                    1, self.accepted_moves + self.rejected_moves
                )
                print(
                    f"迭代: {self.iterations}, 温度: {self.temperature:.2f}, "
                    f"当前成本: {self.current_cost:.2f}, 最优成本: {self.best_cost:.2f}, "
                    f"接受率: {accept_rate:.3f}, 时间: {elapsed_time:.1f}s"
                )

        elapsed_time = time.time() - self.start_time
        print(f"优化完成! 最终成本: {self.best_cost:.2f}, 用时: {elapsed_time:.2f}s")

        return self.best_solution, self.best_cost

    def _perform_temperature_iterations(self):
        """在当前温度下执行迭代"""
        for _ in range(self.max_iterations_per_temp):
            if time.time() - self.start_time >= self.max_time:
                break

            # 生成邻域解
            new_solution = self._generate_neighbor()

            if new_solution is None:
                continue

            # 检查可行性
            if not is_solution_feasible(new_solution, self.demands, self.capacity):
                continue

            # 计算成本
            new_cost = calculate_total_distance(new_solution, self.distance_matrix)

            # 决定是否接受新解
            if self._accept_solution(new_cost):
                self.current_solution = new_solution
                self.current_cost = new_cost
                self.accepted_moves += 1

                # 更新最优解
                if new_cost < self.best_cost:
                    self.best_solution = copy.deepcopy(new_solution)
                    self.best_cost = new_cost
            else:
                self.rejected_moves += 1

            self.iterations += 1

            # 记录历史
            if self.iterations % 10 == 0:  # 每10次迭代记录一次
                self.cost_history.append(self.current_cost)
                self.temperature_history.append(self.temperature)
                self.best_cost_history.append(self.best_cost)

    def _generate_neighbor(self) -> List[List[int]]:
        """生成邻域解"""
        # 随机选择邻域操作
        operations = [
            self._two_opt_intra_route,
            self._relocate_customer,
            self._swap_customers,
            self._or_opt,
        ]

        operation = random.choice(operations)
        return operation()

    def _two_opt_intra_route(self) -> List[List[int]]:
        """路径内2-opt操作"""
        new_solution = copy.deepcopy(self.current_solution)

        # 选择一条路径
        non_empty_routes = [i for i, route in enumerate(new_solution) if len(route) > 4]
        if not non_empty_routes:
            return None

        route_idx = random.choice(non_empty_routes)
        route = new_solution[route_idx]

        # 选择两个边进行交换（排除起点和终点）
        if len(route) <= 4:
            return None

        i = random.randint(1, len(route) - 3)
        j = random.randint(i + 1, len(route) - 2)

        # 执行2-opt
        new_solution[route_idx] = route[:i] + route[i : j + 1][::-1] + route[j + 1 :]

        return new_solution

    def _relocate_customer(self) -> List[List[int]]:
        """客户重定位操作"""
        new_solution = copy.deepcopy(self.current_solution)

        # 找到有客户的路径
        routes_with_customers = []
        for i, route in enumerate(new_solution):
            if len(route) > 2:  # 除了起点和终点还有客户
                routes_with_customers.append(i)

        if len(routes_with_customers) < 1:
            return None

        # 选择源路径和客户
        from_route_idx = random.choice(routes_with_customers)
        from_route = new_solution[from_route_idx]

        # 选择要移动的客户（排除起点和终点）
        if len(from_route) <= 2:
            return None

        customer_pos = random.randint(1, len(from_route) - 2)
        customer = from_route[customer_pos]

        # 选择目标路径
        to_route_idx = random.choice(range(len(new_solution)))
        to_route = new_solution[to_route_idx]

        # 检查容量约束
        if to_route_idx != from_route_idx:
            to_route_demand = sum(
                self.demands.get(node, 0) for node in to_route if node != self.depot
            )
            if to_route_demand + self.demands[customer] > self.capacity:
                return None

        # 移动客户
        new_solution[from_route_idx] = (
            from_route[:customer_pos] + from_route[customer_pos + 1 :]
        )

        # 选择插入位置
        insert_pos = random.randint(1, len(to_route) - 1)
        new_solution[to_route_idx] = (
            to_route[:insert_pos] + [customer] + to_route[insert_pos:]
        )

        return new_solution

    def _swap_customers(self) -> List[List[int]]:
        """客户交换操作"""
        new_solution = copy.deepcopy(self.current_solution)

        # 收集所有客户位置
        customer_positions = []
        for route_idx, route in enumerate(new_solution):
            for pos in range(1, len(route) - 1):  # 排除起点和终点
                customer_positions.append((route_idx, pos))

        if len(customer_positions) < 2:
            return None

        # 随机选择两个客户
        pos1, pos2 = random.sample(customer_positions, 2)
        route1_idx, customer1_pos = pos1
        route2_idx, customer2_pos = pos2

        customer1 = new_solution[route1_idx][customer1_pos]
        customer2 = new_solution[route2_idx][customer2_pos]

        # 检查容量约束
        if route1_idx != route2_idx:
            route1_demand = sum(
                self.demands.get(node, 0)
                for node in new_solution[route1_idx]
                if node != self.depot
            )
            route2_demand = sum(
                self.demands.get(node, 0)
                for node in new_solution[route2_idx]
                if node != self.depot
            )

            new_route1_demand = (
                route1_demand - self.demands[customer1] + self.demands[customer2]
            )
            new_route2_demand = (
                route2_demand - self.demands[customer2] + self.demands[customer1]
            )

            if new_route1_demand > self.capacity or new_route2_demand > self.capacity:
                return None

        # 执行交换
        new_solution[route1_idx][customer1_pos] = customer2
        new_solution[route2_idx][customer2_pos] = customer1

        return new_solution

    def _or_opt(self) -> List[List[int]]:
        """Or-opt操作（移动连续的1-3个客户）"""
        new_solution = copy.deepcopy(self.current_solution)

        # 选择一条有足够客户的路径
        suitable_routes = []
        for i, route in enumerate(new_solution):
            if len(route) > 3:  # 至少有2个客户
                suitable_routes.append(i)

        if not suitable_routes:
            return None

        route_idx = random.choice(suitable_routes)
        route = new_solution[route_idx]

        # 选择要移动的客户段长度（1-3个客户）
        max_length = min(3, len(route) - 2)
        segment_length = random.randint(1, max_length)

        # 选择起始位置
        max_start = len(route) - 1 - segment_length
        if max_start < 1:
            return None

        start_pos = random.randint(1, max_start)
        segment = route[start_pos : start_pos + segment_length]

        # 移除客户段
        new_route = route[:start_pos] + route[start_pos + segment_length :]

        # 选择新的插入位置
        insert_pos = random.randint(1, len(new_route) - 1)

        # 插入客户段
        new_solution[route_idx] = (
            new_route[:insert_pos] + segment + new_route[insert_pos:]
        )

        return new_solution

    def _accept_solution(self, new_cost: float) -> bool:
        """判断是否接受新解"""
        if new_cost < self.current_cost:
            return True

        # 计算接受概率
        delta = new_cost - self.current_cost
        probability = math.exp(-delta / self.temperature)

        return random.random() < probability

    def _cool_down(self):
        """降低温度"""
        self.temperature *= self.cooling_rate

    def get_statistics(self) -> Dict[str, Any]:
        """获取算法运行统计信息"""
        total_moves = self.accepted_moves + self.rejected_moves
        accept_rate = self.accepted_moves / max(1, total_moves)

        return {
            "iterations": self.iterations,
            "accepted_moves": self.accepted_moves,
            "rejected_moves": self.rejected_moves,
            "accept_rate": accept_rate,
            "best_cost": self.best_cost,
            "final_temperature": self.temperature,
            "runtime": time.time() - self.start_time if self.start_time > 0 else 0,
            "cost_history": self.cost_history,
            "temperature_history": self.temperature_history,
            "best_cost_history": self.best_cost_history,
        }
