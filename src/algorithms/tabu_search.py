"""
禁忌搜索算法 - 解决CVRP问题
"""

import random
import numpy as np
from typing import List, Tuple, Dict, Set
import copy
from collections import deque


class TabuSearch:
    """禁忌搜索算法求解CVRP"""

    def __init__(
        self,
        distance_matrix: np.ndarray,
        demands: Dict[int, int],
        capacity: int,
        num_vehicles: int,
        node_ids: List[int],
        tabu_tenure: int = 10,
        max_iterations: int = 1000,
        aspiration_criterion: bool = True,
    ):
        """
        初始化禁忌搜索算法参数

        Args:
            distance_matrix: 距离矩阵
            demands: 节点需求字典
            capacity: 车辆容量
            num_vehicles: 车辆数量
            node_ids: 节点ID列表
            tabu_tenure: 禁忌长度
            max_iterations: 最大迭代次数
            aspiration_criterion: 是否使用渴望准则
        """
        self.distance_matrix = distance_matrix
        self.demands = demands
        self.capacity = capacity
        self.num_vehicles = num_vehicles
        self.node_ids = node_ids
        self.tabu_tenure = tabu_tenure
        self.max_iterations = max_iterations
        self.aspiration_criterion = aspiration_criterion

        # 客户节点（除仓库外）
        self.customers = [i for i in range(1, len(node_ids))]

        # 禁忌表
        self.tabu_list = deque(maxlen=tabu_tenure)

        # 历史记录
        self.best_distances = []
        self.current_distances = []

    def generate_initial_solution(self) -> List[List[int]]:
        """生成初始解 - 使用贪心最近邻算法"""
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

    def generate_neighborhood(
        self, solution: List[List[int]]
    ) -> List[Tuple[List[List[int]], str]]:
        """生成邻域解"""
        neighborhood = []

        # 2-opt 路径内优化
        for route_idx, route in enumerate(solution):
            if len(route) >= 4:  # 至少需要4个节点才能进行2-opt
                for i in range(len(route) - 2):
                    for j in range(i + 2, len(route)):
                        neighbor = copy.deepcopy(solution)
                        # 执行2-opt操作
                        neighbor[route_idx][i + 1 : j + 1] = reversed(
                            neighbor[route_idx][i + 1 : j + 1]
                        )
                        move_description = f"2-opt_route_{route_idx}_({i},{j})"
                        neighborhood.append((neighbor, move_description))

        # Or-opt 路径内重新定位
        for route_idx, route in enumerate(solution):
            if len(route) >= 3:
                for i in range(len(route)):
                    for j in range(len(route)):
                        if i != j and abs(i - j) > 1:
                            neighbor = copy.deepcopy(solution)
                            customer = neighbor[route_idx].pop(i)
                            if j > i:
                                j -= 1  # 调整索引
                            neighbor[route_idx].insert(j, customer)
                            move_description = f"or-opt_route_{route_idx}_({i},{j})"
                            neighborhood.append((neighbor, move_description))

        # 客户重新分配（路径间）
        for i in range(len(solution)):
            for j in range(len(solution)):
                if i != j and solution[i]:  # 确保源路径不为空
                    for customer_idx in range(len(solution[i])):
                        customer = solution[i][customer_idx]
                        customer_demand = self.demands.get(self.node_ids[customer], 0)

                        # 检查目标路径容量
                        target_load = sum(
                            self.demands.get(self.node_ids[c], 0) for c in solution[j]
                        )

                        if target_load + customer_demand <= self.capacity:
                            # 尝试所有插入位置
                            for insert_pos in range(len(solution[j]) + 1):
                                neighbor = copy.deepcopy(solution)
                                moved_customer = neighbor[i].pop(customer_idx)
                                neighbor[j].insert(insert_pos, moved_customer)
                                move_description = (
                                    f"relocate_{i}_{j}_({customer_idx},{insert_pos})"
                                )
                                neighborhood.append((neighbor, move_description))

        # 客户交换（路径间）
        for i in range(len(solution)):
            for j in range(i + 1, len(solution)):
                if solution[i] and solution[j]:  # 确保两条路径都不为空
                    for ci in range(len(solution[i])):
                        for cj in range(len(solution[j])):
                            customer_i = solution[i][ci]
                            customer_j = solution[j][cj]

                            demand_i = self.demands.get(self.node_ids[customer_i], 0)
                            demand_j = self.demands.get(self.node_ids[customer_j], 0)

                            # 计算交换后的容量
                            load_i = sum(
                                self.demands.get(self.node_ids[c], 0)
                                for c in solution[i]
                            )
                            load_j = sum(
                                self.demands.get(self.node_ids[c], 0)
                                for c in solution[j]
                            )

                            new_load_i = load_i - demand_i + demand_j
                            new_load_j = load_j - demand_j + demand_i

                            if (
                                new_load_i <= self.capacity
                                and new_load_j <= self.capacity
                            ):
                                neighbor = copy.deepcopy(solution)
                                neighbor[i][ci], neighbor[j][cj] = (
                                    neighbor[j][cj],
                                    neighbor[i][ci],
                                )
                                move_description = f"swap_{i}_{j}_({ci},{cj})"
                                neighborhood.append((neighbor, move_description))

        return neighborhood

    def is_tabu(self, move_description: str) -> bool:
        """检查移动是否在禁忌表中"""
        return move_description in self.tabu_list

    def add_to_tabu_list(self, move_description: str):
        """添加移动到禁忌表"""
        self.tabu_list.append(move_description)

    def solve(self) -> Tuple[List[List[int]], float, List[float]]:
        """求解CVRP问题"""
        print("开始禁忌搜索算法求解...")

        # 生成初始解
        current_solution = self.generate_initial_solution()
        current_distance = self.calculate_solution_distance(current_solution)

        # 初始化最佳解
        best_solution = copy.deepcopy(current_solution)
        best_distance = current_distance

        # 初始化历史记录
        self.best_distances = [best_distance]
        self.current_distances = [current_distance]

        print(f"初始解距离: {current_distance:.2f}")

        no_improvement_count = 0
        max_no_improvement = 100  # 最大无改进迭代次数

        for iteration in range(self.max_iterations):
            # 生成邻域
            neighborhood = self.generate_neighborhood(current_solution)

            if not neighborhood:
                print("没有可行的邻域解，算法终止")
                break

            # 寻找最佳非禁忌解
            best_neighbor = None
            best_neighbor_distance = float("inf")
            best_move_description = None

            for neighbor_solution, move_description in neighborhood:
                neighbor_distance = self.calculate_solution_distance(neighbor_solution)

                # 检查是否是最佳邻域解
                is_best_neighbor = neighbor_distance < best_neighbor_distance

                # 检查禁忌状态
                is_tabu_move = self.is_tabu(move_description)

                # 渴望准则：如果移动产生的解比历史最佳解更好，则接受
                aspiration = (
                    self.aspiration_criterion and neighbor_distance < best_distance
                )

                # 接受条件：非禁忌或满足渴望准则
                if is_best_neighbor and (not is_tabu_move or aspiration):
                    best_neighbor = neighbor_solution
                    best_neighbor_distance = neighbor_distance
                    best_move_description = move_description

            # 如果没有找到可接受的邻域解
            if best_neighbor is None:
                print("没有可接受的邻域解，算法终止")
                break

            # 更新当前解
            current_solution = best_neighbor
            current_distance = best_neighbor_distance

            # 添加移动到禁忌表
            if best_move_description:
                self.add_to_tabu_list(best_move_description)

            # 更新最佳解
            if current_distance < best_distance:
                best_solution = copy.deepcopy(current_solution)
                best_distance = current_distance
                no_improvement_count = 0
                print(f"迭代 {iteration + 1}: 找到更好解，距离 = {best_distance:.2f}")
            else:
                no_improvement_count += 1

            # 记录历史
            self.best_distances.append(best_distance)
            self.current_distances.append(current_distance)

            # 输出进度
            if (iteration + 1) % 50 == 0:
                print(
                    f"迭代 {iteration + 1}: 当前距离 = {current_distance:.2f}, "
                    f"最佳距离 = {best_distance:.2f}, "
                    f"禁忌表长度 = {len(self.tabu_list)}"
                )

            # 早停准则
            if no_improvement_count >= max_no_improvement:
                print(f"连续 {max_no_improvement} 次迭代无改进，算法终止")
                break

        print(f"禁忌搜索算法完成:")
        print(f"  最佳距离: {best_distance:.2f}")
        print(f"  总迭代次数: {iteration + 1}")
        print(f"  最终禁忌表长度: {len(self.tabu_list)}")

        return best_solution, best_distance, self.best_distances


if __name__ == "__main__":
    # 测试禁忌搜索算法
    print("测试禁忌搜索算法模块...")

    # 创建测试数据
    test_distance_matrix = np.array(
        [
            [0.0, 1.41, 2.0, 1.41, 2.24],
            [1.41, 0.0, 1.41, 2.0, 1.0],
            [2.0, 1.41, 0.0, 1.41, 1.41],
            [1.41, 2.0, 1.41, 0.0, 1.0],
            [2.24, 1.0, 1.41, 1.0, 0.0],
        ]
    )

    test_demands = {1: 0, 2: 10, 3: 15, 4: 12, 5: 8}
    test_capacity = 25
    test_num_vehicles = 2
    test_node_ids = [1, 2, 3, 4, 5]

    # 创建禁忌搜索算法实例
    ts = TabuSearch(
        distance_matrix=test_distance_matrix,
        demands=test_demands,
        capacity=test_capacity,
        num_vehicles=test_num_vehicles,
        node_ids=test_node_ids,
        tabu_tenure=7,
        max_iterations=200,
    )

    # 求解
    best_solution, best_distance, convergence = ts.solve()

    print(f"最佳解: {best_solution}")
    print(f"最佳距离: {best_distance:.2f}")
    print("测试完成！")
