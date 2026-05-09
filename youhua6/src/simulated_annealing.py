"""
Simulated Annealing Algorithm
Main algorithm implementation with convergence tracking
"""

import math
import random
import time
from typing import Optional, List, Tuple
from .instance import CVRPInstance
from .solution import CVRPSolution
from .initial_solution import InitialSolutionGenerator
from .local_search import LocalSearchOperators
from .restart_mechanisms import RestartMechanisms


class SimulatedAnnealing:
    """模拟退火算法主类"""

    def __init__(self, instance: CVRPInstance):
        self.instance = instance

        # 固定参数
        self.initial_temp = 5000.0
        self.final_temp = 0.1
        self.cooling_rate = 0.98
        self.max_iterations = 10000
        self.markov_chain_length = 100

        # 重启参数
        self.restart_threshold = 500  # 无改进迭代次数阈值
        self.max_restarts = 5  # 统计信息
        self.best_solution = None
        self.best_distance = float("inf")
        self.iteration_count = 0
        self.restart_count = 0
        self.convergence_history = []  # 记录收敛历史 (iteration, best_distance)
        self.record_interval = 5  # 每5次迭代记录一次

    def acceptance_probability(
        self, current_cost: float, new_cost: float, temperature: float
    ) -> float:
        """接受概率计算"""
        if new_cost < current_cost:
            return 1.0
        return math.exp(-(new_cost - current_cost) / temperature)

    def get_neighbor(self, solution: CVRPSolution) -> CVRPSolution:
        """获取邻居解（随机选择一个局部搜索算子）"""
        operators = [
            LocalSearchOperators.two_opt,
            LocalSearchOperators.relocate,
            LocalSearchOperators.swap,
        ]

        operator = random.choice(operators)
        return operator(solution, self.instance)

    def solve(self) -> Optional[CVRPSolution]:
        """模拟退火求解"""
        print("开始模拟退火求解...")
        start_time = time.time()

        # 生成多个初始解，选择最好的
        initial_solutions = [
            InitialSolutionGenerator.generate_nearest_neighbor(self.instance),
            InitialSolutionGenerator.generate_savings(self.instance),
            InitialSolutionGenerator.generate_random(self.instance),
        ]

        best_initial = None
        best_initial_distance = float("inf")

        for sol in initial_solutions:
            if sol.check_feasibility(self.instance):
                distance = sol.calculate_total_distance(self.instance)
                if distance < best_initial_distance:
                    best_initial_distance = distance
                    best_initial = sol

        if best_initial is None:
            print("无法生成可行的初始解")
            return None

        current_solution = best_initial
        self.best_solution = current_solution.copy()
        self.best_distance = best_initial_distance

        # 记录初始解
        self.convergence_history.append((0, self.best_distance))

        print(f"初始解距离: {self.best_distance}")

        temperature = self.initial_temp
        no_improvement_count = 0

        while (
            temperature > self.final_temp
            and self.iteration_count < self.max_iterations
            and self.restart_count < self.max_restarts
        ):
            for _ in range(self.markov_chain_length):
                # 生成邻居解
                neighbor = self.get_neighbor(current_solution)

                if neighbor.check_feasibility(self.instance):
                    neighbor_distance = neighbor.calculate_total_distance(self.instance)

                    # 接受准则
                    if (
                        neighbor_distance < current_solution.total_distance
                        or random.random()
                        < self.acceptance_probability(
                            current_solution.total_distance,
                            neighbor_distance,
                            temperature,
                        )
                    ):
                        current_solution = neighbor  # 更新最优解
                        if neighbor_distance < self.best_distance:
                            self.best_solution = neighbor.copy()
                            self.best_distance = neighbor_distance
                            no_improvement_count = 0
                            print(f"找到更好解: {self.best_distance}")
                        else:
                            no_improvement_count += 1
                    else:
                        no_improvement_count += 1
                else:
                    no_improvement_count += 1

                self.iteration_count += 1

                # 定期记录收敛历史
                if self.iteration_count % self.record_interval == 0:
                    self.convergence_history.append(
                        (self.iteration_count, self.best_distance)
                    )

                # 检查是否需要重启
                if no_improvement_count >= self.restart_threshold:
                    print(f"执行重启 #{self.restart_count + 1}")
                    if random.random() < 0.5:
                        current_solution = RestartMechanisms.random_restart(
                            self.best_solution, self.instance
                        )
                    else:
                        current_solution = RestartMechanisms.diversification_restart(
                            self.best_solution, self.instance
                        )

                    no_improvement_count = 0
                    self.restart_count += 1
                    temperature = self.initial_temp  # 重置温度
                    break  # 降温
            temperature *= self.cooling_rate

        # 记录最终状态
        if self.convergence_history[-1][0] != self.iteration_count:
            self.convergence_history.append((self.iteration_count, self.best_distance))

        end_time = time.time()
        print(f"求解完成，用时: {end_time - start_time:.2f}秒")
        print(f"最终最优距离: {self.best_distance}")
        print(f"总迭代次数: {self.iteration_count}")
        print(f"重启次数: {self.restart_count}")

        return self.best_solution
