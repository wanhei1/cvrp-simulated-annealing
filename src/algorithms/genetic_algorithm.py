"""
遗传算法 - 解决CVRP问题
"""

import random
import numpy as np
from typing import List, Tuple, Dict
import copy


class GeneticAlgorithm:
    """遗传算法求解CVRP"""

    def __init__(
        self,
        distance_matrix: np.ndarray,
        demands: Dict[int, int],
        capacity: int,
        num_vehicles: int,
        node_ids: List[int],
        population_size: int = 100,
        generations: int = 500,
        mutation_rate: float = 0.1,
        crossover_rate: float = 0.8,
        elite_rate: float = 0.1,
    ):
        """
        初始化遗传算法参数

        Args:
            distance_matrix: 距离矩阵
            demands: 节点需求字典
            capacity: 车辆容量
            num_vehicles: 车辆数量
            node_ids: 节点ID列表
            population_size: 种群大小
            generations: 迭代代数
            mutation_rate: 变异率
            crossover_rate: 交叉率
            elite_rate: 精英比例
        """
        self.distance_matrix = distance_matrix
        self.demands = demands
        self.capacity = capacity
        self.num_vehicles = num_vehicles
        self.node_ids = node_ids
        self.population_size = population_size
        self.generations = generations
        self.mutation_rate = mutation_rate
        self.crossover_rate = crossover_rate
        self.elite_size = int(population_size * elite_rate)

        # 客户节点（除仓库外）
        self.customers = [
            i for i in range(1, len(node_ids))
        ]  # 矩阵索引，跳过仓库(索引0)
        self.num_customers = len(self.customers)

        # 历史记录
        self.best_distances = []
        self.best_solution = None
        self.best_distance = float("inf")

    def create_initial_population(self) -> List[List[List[int]]]:
        """创建初始种群"""
        population = []

        for _ in range(self.population_size):
            # 随机打乱客户顺序
            shuffled_customers = self.customers.copy()
            random.shuffle(shuffled_customers)

            # 构造可行解
            solution = self._construct_feasible_solution(shuffled_customers)
            population.append(solution)

        return population

    def _construct_feasible_solution(self, customers: List[int]) -> List[List[int]]:
        """根据客户顺序构造可行解"""
        solution = []
        current_route = []
        current_load = 0

        for customer in customers:
            customer_demand = self.demands.get(self.node_ids[customer], 0)

            # 检查是否可以加入当前路径
            if current_load + customer_demand <= self.capacity:
                current_route.append(customer)
                current_load += customer_demand
            else:
                # 开始新路径
                if current_route:
                    solution.append(current_route)
                current_route = [customer]
                current_load = customer_demand

        # 添加最后一条路径
        if current_route:
            solution.append(current_route)

        return solution

    def calculate_fitness(self, solution: List[List[int]]) -> float:
        """计算解的适应度（距离的倒数）"""
        total_distance = self._calculate_solution_distance(solution)
        return 1.0 / (1.0 + total_distance)

    def _calculate_solution_distance(self, solution: List[List[int]]) -> float:
        """计算解的总距离"""
        total_distance = 0.0
        depot_idx = 0  # 仓库索引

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

    def selection(
        self, population: List[List[List[int]]], fitness_scores: List[float]
    ) -> List[List[List[int]]]:
        """锦标赛选择"""
        selected = []
        tournament_size = 3

        for _ in range(self.population_size - self.elite_size):
            # 锦标赛选择
            tournament_indices = random.sample(range(len(population)), tournament_size)
            tournament_fitness = [fitness_scores[i] for i in tournament_indices]
            winner_idx = tournament_indices[
                tournament_fitness.index(max(tournament_fitness))
            ]
            selected.append(copy.deepcopy(population[winner_idx]))

        return selected

    def crossover(
        self, parent1: List[List[int]], parent2: List[List[int]]
    ) -> Tuple[List[List[int]], List[List[int]]]:
        """顺序交叉（Order Crossover, OX）"""
        if random.random() > self.crossover_rate:
            return copy.deepcopy(parent1), copy.deepcopy(parent2)

        # 将解转换为客户序列
        seq1 = []
        seq2 = []
        for route in parent1:
            seq1.extend(route)
        for route in parent2:
            seq2.extend(route)

        # 顺序交叉
        size = len(seq1)
        start, end = sorted(random.sample(range(size), 2))

        child1_seq = [None] * size
        child2_seq = [None] * size

        # 复制交叉段
        child1_seq[start:end] = seq1[start:end]
        child2_seq[start:end] = seq2[start:end]

        # 填充剩余位置
        self._fill_remaining_positions(child1_seq, seq2, start, end)
        self._fill_remaining_positions(child2_seq, seq1, start, end)

        # 转换回解的格式
        child1 = self._construct_feasible_solution(child1_seq)
        child2 = self._construct_feasible_solution(child2_seq)

        return child1, child2

    def _fill_remaining_positions(
        self, child_seq: List[int], parent_seq: List[int], start: int, end: int
    ):
        """填充交叉后剩余的位置"""
        used = set(child_seq[start:end])
        fill_idx = end
        parent_idx = end

        while None in child_seq:
            if parent_seq[parent_idx % len(parent_seq)] not in used:
                child_seq[fill_idx % len(child_seq)] = parent_seq[
                    parent_idx % len(parent_seq)
                ]
                used.add(parent_seq[parent_idx % len(parent_seq)])
                fill_idx += 1
            parent_idx += 1

    def mutate(self, solution: List[List[int]]) -> List[List[int]]:
        """变异操作"""
        if random.random() > self.mutation_rate:
            return solution

        mutated = copy.deepcopy(solution)

        # 随机选择变异类型
        mutation_type = random.choice(["swap", "insert", "reverse"])

        if mutation_type == "swap":
            self._swap_mutation(mutated)
        elif mutation_type == "insert":
            self._insert_mutation(mutated)
        else:  # reverse
            self._reverse_mutation(mutated)

        return mutated

    def _swap_mutation(self, solution: List[List[int]]):
        """交换变异"""
        # 收集所有客户
        all_customers = []
        for route in solution:
            all_customers.extend(route)

        if len(all_customers) < 2:
            return

        # 随机选择两个位置交换
        idx1, idx2 = random.sample(range(len(all_customers)), 2)
        all_customers[idx1], all_customers[idx2] = (
            all_customers[idx2],
            all_customers[idx1],
        )

        # 重新构造解
        new_solution = self._construct_feasible_solution(all_customers)
        solution.clear()
        solution.extend(new_solution)

    def _insert_mutation(self, solution: List[List[int]]):
        """插入变异"""
        all_customers = []
        for route in solution:
            all_customers.extend(route)

        if len(all_customers) < 2:
            return

        # 随机选择一个客户插入到新位置
        from_idx = random.randint(0, len(all_customers) - 1)
        to_idx = random.randint(0, len(all_customers) - 1)

        customer = all_customers.pop(from_idx)
        all_customers.insert(to_idx, customer)

        # 重新构造解
        new_solution = self._construct_feasible_solution(all_customers)
        solution.clear()
        solution.extend(new_solution)

    def _reverse_mutation(self, solution: List[List[int]]):
        """逆转变异"""
        if not solution:
            return

        # 随机选择一条路径进行逆转
        route_idx = random.randint(0, len(solution) - 1)
        route = solution[route_idx]

        if len(route) > 2:
            start = random.randint(0, len(route) - 2)
            end = random.randint(start + 1, len(route) - 1)
            route[start : end + 1] = route[start : end + 1][::-1]

    def solve(self) -> Tuple[List[List[int]], float, List[float]]:
        """求解CVRP问题"""
        print("开始遗传算法求解...")

        # 创建初始种群
        population = self.create_initial_population()

        for generation in range(self.generations):
            # 计算适应度
            fitness_scores = [
                self.calculate_fitness(solution) for solution in population
            ]
            distances = [
                self._calculate_solution_distance(solution) for solution in population
            ]

            # 更新最佳解
            best_idx = distances.index(min(distances))
            current_best_distance = distances[best_idx]

            if current_best_distance < self.best_distance:
                self.best_distance = current_best_distance
                self.best_solution = copy.deepcopy(population[best_idx])

            self.best_distances.append(self.best_distance)

            # 输出进度
            if generation % 50 == 0:
                print(f"第 {generation} 代，最佳距离: {self.best_distance:.2f}")

            # 精英保留
            elite_indices = sorted(
                range(len(fitness_scores)),
                key=lambda i: fitness_scores[i],
                reverse=True,
            )[: self.elite_size]
            elite_population = [copy.deepcopy(population[i]) for i in elite_indices]

            # 选择
            selected_population = self.selection(population, fitness_scores)

            # 交叉和变异
            new_population = elite_population.copy()

            while len(new_population) < self.population_size:
                parent1 = random.choice(selected_population)
                parent2 = random.choice(selected_population)

                child1, child2 = self.crossover(parent1, parent2)
                child1 = self.mutate(child1)
                child2 = self.mutate(child2)

                new_population.extend([child1, child2])

            # 保持种群大小
            population = new_population[: self.population_size]

        print(f"遗传算法完成，最佳距离: {self.best_distance:.2f}")
        return self.best_solution, self.best_distance, self.best_distances


if __name__ == "__main__":
    # 测试遗传算法
    print("测试遗传算法模块...")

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

    # 创建遗传算法实例
    ga = GeneticAlgorithm(
        distance_matrix=test_distance_matrix,
        demands=test_demands,
        capacity=test_capacity,
        num_vehicles=test_num_vehicles,
        node_ids=test_node_ids,
        population_size=20,
        generations=50,
    )

    # 求解
    best_solution, best_distance, convergence = ga.solve()

    print(f"最佳解: {best_solution}")
    print(f"最佳距离: {best_distance:.2f}")
    print("测试完成！")
