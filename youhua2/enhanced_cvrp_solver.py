"""
高性能简化版CVRP模拟退火求解器
保留核心功能，优化性能，提高可读性和可维护性

CVRP (Capacitated Vehicle Routing Problem) - 带容量约束的车辆路径问题
模拟退火 (Simulated Annealing) - 一种全局优化算法
"""

import random
import math
import matplotlib.pyplot as plt
from typing import List, Tuple
from dataclasses import dataclass

# 模拟退火算法参数
INITIAL_TEMPERATURE = 1000.0
COOLING_RATE = 0.998
MAX_ITERATIONS = 10000


@dataclass
class CVRPData:
    """CVRP问题数据类"""

    n_customers: int
    vehicle_capacity: int
    coordinates: List[Tuple[float, float]]
    demands: List[int]

    def __post_init__(self):
        """数据验证"""
        if len(self.coordinates) != self.n_customers + 1:
            raise ValueError("坐标数量与客户数量不匹配")
        if len(self.demands) != self.n_customers + 1:
            raise ValueError("需求数量与客户数量不匹配")


class CVRPSolution:
    """CVRP解类"""

    def __init__(self, data: CVRPData, routes: List[List[int]]):
        self.data = data
        self.routes = routes
        self.total_distance = self._calculate_total_distance()

    def _calculate_total_distance(self) -> float:
        """计算总距离"""
        total = 0.0
        for route in self.routes:
            if not route:
                continue
            prev = 0
            total += self._distance(prev, route[0])
            for i in range(1, len(route)):
                total += self._distance(route[i - 1], route[i])
            total += self._distance(route[-1], 0)
        return total

    def _distance(self, i: int, j: int) -> float:
        """计算欧几里得距离"""
        x1, y1 = self.data.coordinates[i]
        x2, y2 = self.data.coordinates[j]
        return math.sqrt((x1 - x2) ** 2 + (y1 - y2) ** 2)

    def copy(self) -> "CVRPSolution":
        """创建深拷贝"""
        return CVRPSolution(self.data, [route[:] for route in self.routes])


class CVRPSolver:
    """增强版CVRP模拟退火求解器"""

    def __init__(self, data: CVRPData):
        self.data = data
        self.best_solution = None
        self.best_distance = float("inf")
        self.distance_history = []
        self.distance_cache = {}
        self.global_best_solution = None
        self.global_best_distance = float("inf")

    def solve(self) -> CVRPSolution:
        """标准求解方法"""
        current_solution = self._generate_initial_solution()
        current_solution = self._local_search(current_solution)
        current_distance = current_solution.total_distance

        self.best_solution = current_solution.copy()
        self.best_distance = current_distance
        temperature = INITIAL_TEMPERATURE

        for iteration in range(MAX_ITERATIONS):
            neighbor = self._generate_neighbor(current_solution)
            neighbor_distance = neighbor.total_distance

            if self._accept_solution(current_distance, neighbor_distance, temperature):
                current_solution = neighbor
                current_distance = neighbor_distance

                if current_distance < self.best_distance:
                    self.best_solution = current_solution.copy()
                    self.best_distance = current_distance

            temperature *= COOLING_RATE

            if iteration % 100 == 0:
                self.distance_history.append(self.best_distance)

            if iteration % 1000 == 0 and iteration > 0:
                current_solution = self._local_search(current_solution)
                current_distance = current_solution.total_distance

        self.best_solution = self._local_search(self.best_solution)
        self.best_distance = self.best_solution.total_distance
        return self.best_solution

    def solve_with_global_optimization(self, num_restarts: int = 5) -> CVRPSolution:
        """全局优化求解方法"""
        self.global_best_solution = None
        self.global_best_distance = float("inf")

        for restart in range(num_restarts):
            self.best_solution = None
            self.best_distance = float("inf")
            self.distance_history = []
            solution = self._solve_single_run(restart)

            if solution.total_distance < self.global_best_distance:
                self.global_best_solution = solution.copy()
                self.global_best_distance = solution.total_distance

        if self.global_best_solution is None:
            raise RuntimeError("全局优化失败，未找到有效解")

        return self.global_best_solution

    def _solve_single_run(self, restart_id: int = 0) -> CVRPSolution:
        """单次求解运行"""
        random.seed(42 + restart_id * 100)

        if restart_id % 3 == 0:
            current_solution = self._generate_initial_solution()
        elif restart_id % 3 == 1:
            current_solution = self._generate_random_initial_solution()
        else:
            current_solution = self._generate_greedy_initial_solution()

        current_solution = self._local_search(current_solution)
        current_distance = current_solution.total_distance

        self.best_solution = current_solution.copy()
        self.best_distance = current_distance
        temperature = INITIAL_TEMPERATURE

        for iteration in range(MAX_ITERATIONS):
            neighbor = self._generate_neighbor(current_solution)
            neighbor_distance = neighbor.total_distance

            if self._accept_solution(current_distance, neighbor_distance, temperature):
                current_solution = neighbor
                current_distance = neighbor_distance

                if current_distance < self.best_distance:
                    self.best_solution = current_solution.copy()
                    self.best_distance = current_distance

            temperature *= COOLING_RATE

            if iteration % 100 == 0:
                self.distance_history.append(self.best_distance)

            if iteration % 1000 == 0 and iteration > 0:
                current_solution = self._local_search(current_solution)
                current_distance = current_solution.total_distance

        self.best_solution = self._local_search(self.best_solution)
        self.best_distance = self.best_solution.total_distance
        return self.best_solution

    def _get_distance(self, i: int, j: int) -> float:
        """获取两点间距离（带缓存）"""
        if i == j:
            return 0.0
        key = (min(i, j), max(i, j))
        if key not in self.distance_cache:
            x1, y1 = self.data.coordinates[i]
            x2, y2 = self.data.coordinates[j]
            self.distance_cache[key] = math.sqrt((x1 - x2) ** 2 + (y1 - y2) ** 2)
        return self.distance_cache[key]

    def _calculate_route_distance(self, route: List[int]) -> float:
        """计算单条路径总距离"""
        if not route:
            return 0.0
        distance = self._get_distance(0, route[0])
        for i in range(len(route) - 1):
            distance += self._get_distance(route[i], route[i + 1])
        distance += self._get_distance(route[-1], 0)
        return distance

    def _generate_initial_solution(self) -> CVRPSolution:
        """生成初始解（改进最近邻算法）"""
        routes = []
        unvisited = set(range(1, self.data.n_customers + 1))

        while unvisited:
            route = []
            current_load = 0
            current_node = 0

            if not route:
                farthest_customer = max(
                    unvisited, key=lambda c: self._get_distance(0, c)
                )
                if self.data.demands[farthest_customer] <= self.data.vehicle_capacity:
                    route.append(farthest_customer)
                    current_load += self.data.demands[farthest_customer]
                    current_node = farthest_customer
                    unvisited.remove(farthest_customer)

            # 使用最近邻策略构建路径
            while unvisited:
                best_customer = None
                best_distance = float("inf")

                for customer in unvisited:
                    if (
                        current_load + self.data.demands[customer]
                        <= self.data.vehicle_capacity
                    ):
                        distance = self._get_distance(current_node, customer)
                        if distance < best_distance:
                            best_distance = distance
                            best_customer = customer

                if best_customer is None:
                    break

                route.append(best_customer)
                current_load += self.data.demands[best_customer]
                current_node = best_customer
                unvisited.remove(best_customer)

            if route:
                routes.append(route)

        return CVRPSolution(self.data, routes)

    def _generate_random_initial_solution(self) -> CVRPSolution:
        """生成随机初始解"""
        routes = []
        customers = list(range(1, self.data.n_customers + 1))
        random.shuffle(customers)  # 随机打乱客户顺序

        current_route = []
        current_load = 0

        for customer in customers:
            demand = self.data.demands[customer]

            # 检查是否可以添加到当前路径
            if current_load + demand <= self.data.vehicle_capacity:
                current_route.append(customer)
                current_load += demand
            else:
                # 开始新路径
                if current_route:
                    routes.append(current_route)
                current_route = [customer]
                current_load = demand

        # 添加最后一条路径
        if current_route:
            routes.append(current_route)

        return CVRPSolution(self.data, routes)

    def _generate_greedy_initial_solution(self) -> CVRPSolution:
        """生成贪心初始解 - 总是选择需求最大的客户"""
        routes = []
        unvisited = set(range(1, self.data.n_customers + 1))

        while unvisited:
            route = []
            current_load = 0

            # 按需求降序排列未访问客户
            sorted_customers = sorted(
                unvisited, key=lambda c: self.data.demands[c], reverse=True
            )

            for customer in sorted_customers:
                if (
                    current_load + self.data.demands[customer]
                    <= self.data.vehicle_capacity
                ):
                    route.append(customer)
                    current_load += self.data.demands[customer]
                    unvisited.remove(customer)

            if route:
                routes.append(route)
            else:
                # 如果没有可添加的客户，强制添加需求最小的
                min_customer = min(unvisited, key=lambda c: self.data.demands[c])
                routes.append([min_customer])
                unvisited.remove(min_customer)

        return CVRPSolution(self.data, routes)

    def _generate_neighbor(self, solution: CVRPSolution) -> CVRPSolution:
        """生成邻域解"""
        neighbor = solution.copy()

        # 加权随机选择操作类型
        operations = ["2opt", "relocate", "swap", "or_opt"]
        weights = [0.3, 0.4, 0.2, 0.1]
        operation = random.choices(operations, weights=weights)[0]

        if operation == "2opt":
            self._apply_2opt(neighbor)
        elif operation == "relocate":
            self._apply_relocate(neighbor)
        elif operation == "swap":
            self._apply_swap(neighbor)
        elif operation == "or_opt":
            self._apply_or_opt(neighbor)

        return neighbor

    def _apply_2opt(self, solution: CVRPSolution):
        """应用改进的2-opt操作"""
        if not solution.routes:
            return

        # 随机选择一条路径
        route_idx = random.randint(0, len(solution.routes) - 1)
        route = solution.routes[route_idx]

        if len(route) < 4:
            return

        # 改进的2-opt，寻找最佳改进
        best_improvement = 0
        best_i, best_j = -1, -1

        for i in range(len(route) - 2):
            for j in range(i + 2, len(route)):
                # 计算改进量
                if j + 1 < len(route):
                    current_edges = self._get_distance(
                        route[i], route[i + 1]
                    ) + self._get_distance(route[j], route[j + 1])
                    new_edges = self._get_distance(
                        route[i], route[j]
                    ) + self._get_distance(route[i + 1], route[j + 1])
                else:
                    current_edges = self._get_distance(
                        route[i], route[i + 1]
                    ) + self._get_distance(route[j], 0)
                    new_edges = self._get_distance(
                        route[i], route[j]
                    ) + self._get_distance(route[i + 1], 0)

                improvement = current_edges - new_edges

                if improvement > best_improvement:
                    best_improvement = improvement
                    best_i, best_j = i, j

        # 应用最佳改进
        if best_improvement > 0:
            route[best_i + 1 : best_j + 1] = route[best_i + 1 : best_j + 1][::-1]

        # 重新计算距离
        solution.total_distance = solution._calculate_total_distance()

    def _apply_relocate(self, solution: CVRPSolution):
        """应用智能重定位操作"""
        if len(solution.routes) < 2:
            return

        # 选择非空路径
        non_empty_routes = [i for i, r in enumerate(solution.routes) if r]
        if len(non_empty_routes) < 2:
            return

        source_idx = random.choice(non_empty_routes)
        source_route = solution.routes[source_idx]

        if not source_route:
            return

        # 选择要移动的客户
        customer_idx = random.randint(0, len(source_route) - 1)
        customer = source_route[customer_idx]

        # 计算移除客户的成本节省
        removal_savings = self._calculate_removal_savings(source_route, customer_idx)

        # 寻找最佳插入位置
        best_target_idx = None
        best_position = None
        best_cost_change = 0  # 只接受有改进的移动

        for target_idx in range(len(solution.routes)):
            target_route = solution.routes[target_idx]

            # 检查容量约束
            current_load = sum(self.data.demands[c] for c in target_route)
            if current_load + self.data.demands[customer] > self.data.vehicle_capacity:
                continue

            # 尝试所有插入位置
            for pos in range(len(target_route) + 1):
                insertion_cost = self._calculate_insertion_cost(
                    target_route, customer, pos
                )
                total_cost_change = removal_savings - insertion_cost

                if total_cost_change > best_cost_change:
                    best_cost_change = total_cost_change
                    best_target_idx = target_idx
                    best_position = pos  # 执行最佳移动
        if (
            best_target_idx is not None
            and best_position is not None
            and best_cost_change > 0
        ):
            source_route.pop(customer_idx)
            solution.routes[best_target_idx].insert(best_position, customer)

            # 移除空路径
            solution.routes = [r for r in solution.routes if r]

        # 重新计算距离
        solution.total_distance = solution._calculate_total_distance()

    def _apply_swap(self, solution: CVRPSolution):
        """应用智能交换操作"""
        if len(solution.routes) < 2:
            return

        # 选择两条不同的非空路径
        non_empty_routes = [i for i, r in enumerate(solution.routes) if r]
        if len(non_empty_routes) < 2:
            return

        route_indices = random.sample(non_empty_routes, 2)
        route1, route2 = (
            solution.routes[route_indices[0]],
            solution.routes[route_indices[1]],
        )

        # 选择要交换的客户
        customer1_idx = random.randint(0, len(route1) - 1)
        customer2_idx = random.randint(0, len(route2) - 1)

        customer1 = route1[customer1_idx]
        customer2 = route2[customer2_idx]

        # 检查容量约束
        load1 = (
            sum(self.data.demands[c] for c in route1)
            - self.data.demands[customer1]
            + self.data.demands[customer2]
        )
        load2 = (
            sum(self.data.demands[c] for c in route2)
            - self.data.demands[customer2]
            + self.data.demands[customer1]
        )

        if load1 <= self.data.vehicle_capacity and load2 <= self.data.vehicle_capacity:
            # 计算交换的成本变化
            old_cost = self._calculate_customer_cost_in_route(
                route1, customer1_idx
            ) + self._calculate_customer_cost_in_route(route2, customer2_idx)

            # 执行交换
            route1[customer1_idx] = customer2
            route2[customer2_idx] = customer1

            new_cost = self._calculate_customer_cost_in_route(
                route1, customer1_idx
            ) + self._calculate_customer_cost_in_route(route2, customer2_idx)

            # 如果交换没有改进，撤销
            if new_cost >= old_cost:
                route1[customer1_idx] = customer1
                route2[customer2_idx] = customer2

        # 重新计算距离
        solution.total_distance = solution._calculate_total_distance()

    def _apply_or_opt(self, solution: CVRPSolution):
        """应用Or-opt操作：移动连续的客户序列"""
        if not solution.routes:
            return

        route_idx = random.randint(0, len(solution.routes) - 1)
        route = solution.routes[route_idx]

        if len(route) < 3:
            return

        # 随机选择序列长度和起始位置
        seq_length = random.randint(1, min(3, len(route) - 1))
        start_pos = random.randint(0, len(route) - seq_length)

        # 提取序列
        sequence = route[start_pos : start_pos + seq_length]
        remaining_route = route[:start_pos] + route[start_pos + seq_length :]

        # 寻找最佳插入位置
        best_position = start_pos
        best_distance = self._calculate_route_distance(route)

        for pos in range(len(remaining_route) + 1):
            new_route = remaining_route[:pos] + sequence + remaining_route[pos:]
            new_distance = self._calculate_route_distance(new_route)

            if new_distance < best_distance:
                best_distance = new_distance
                best_position = pos

        # 应用最佳插入
        if best_position != start_pos:
            solution.routes[route_idx] = (
                remaining_route[:best_position]
                + sequence
                + remaining_route[best_position:]
            )

        # 重新计算距离
        solution.total_distance = solution._calculate_total_distance()

    def _calculate_removal_savings(self, route: List[int], customer_idx: int) -> float:
        """计算移除客户的成本节省"""
        if len(route) == 1:
            return self._get_distance(0, route[0]) * 2

        customer = route[customer_idx]

        if customer_idx == 0:
            # 第一个客户
            old_cost = self._get_distance(0, customer) + self._get_distance(
                customer, route[1]
            )
            new_cost = self._get_distance(0, route[1])
        elif customer_idx == len(route) - 1:
            # 最后一个客户
            old_cost = self._get_distance(route[-2], customer) + self._get_distance(
                customer, 0
            )
            new_cost = self._get_distance(route[-2], 0)
        else:
            # 中间客户
            prev_customer = route[customer_idx - 1]
            next_customer = route[customer_idx + 1]
            old_cost = self._get_distance(prev_customer, customer) + self._get_distance(
                customer, next_customer
            )
            new_cost = self._get_distance(prev_customer, next_customer)

        return old_cost - new_cost

    def _calculate_insertion_cost(
        self, route: List[int], customer: int, position: int
    ) -> float:
        """计算在指定位置插入客户的成本"""
        if not route:
            return self._get_distance(0, customer) * 2

        if position == 0:
            # 插入到开头
            old_cost = self._get_distance(0, route[0])
            new_cost = self._get_distance(0, customer) + self._get_distance(
                customer, route[0]
            )
        elif position == len(route):
            # 插入到末尾
            old_cost = self._get_distance(route[-1], 0)
            new_cost = self._get_distance(route[-1], customer) + self._get_distance(
                customer, 0
            )
        else:
            # 插入到中间
            prev_customer = route[position - 1]
            next_customer = route[position]
            old_cost = self._get_distance(prev_customer, next_customer)
            new_cost = self._get_distance(prev_customer, customer) + self._get_distance(
                customer, next_customer
            )

        return new_cost - old_cost

    def _calculate_customer_cost_in_route(
        self, route: List[int], customer_idx: int
    ) -> float:
        """计算客户在路径中的成本贡献"""
        if len(route) == 1:
            return self._get_distance(0, route[0]) * 2

        customer = route[customer_idx]

        if customer_idx == 0:
            return self._get_distance(0, customer) + self._get_distance(
                customer, route[1]
            )
        elif customer_idx == len(route) - 1:
            return self._get_distance(route[-2], customer) + self._get_distance(
                customer, 0
            )
        else:
            return self._get_distance(
                route[customer_idx - 1], customer
            ) + self._get_distance(customer, route[customer_idx + 1])

    def _accept_solution(
        self, current_cost: float, new_cost: float, temperature: float
    ) -> bool:
        """决定是否接受新解"""
        if new_cost < current_cost:
            return True

        if temperature <= 0:
            return False

        probability = math.exp(-(new_cost - current_cost) / temperature)
        return random.random() < probability

    def _local_search(self, solution: CVRPSolution) -> CVRPSolution:
        """局部搜索优化"""
        improved_solution = solution.copy()
        improved = True

        max_iterations = 10  # 限制局部搜索迭代次数
        iteration = 0

        while improved and iteration < max_iterations:
            improved = False
            iteration += 1

            # 对每条路径应用2-opt
            for i, route in enumerate(improved_solution.routes):
                if len(route) >= 4:
                    optimized_route = self._optimize_route_2opt(route)
                    route_distance = self._calculate_route_distance(route)
                    optimized_distance = self._calculate_route_distance(optimized_route)
                    if optimized_distance < route_distance:
                        improved_solution.routes[i] = optimized_route
                        improved = True

            # 重新计算总距离
            improved_solution.total_distance = (
                improved_solution._calculate_total_distance()
            )

        return improved_solution

    def _optimize_route_2opt(self, route: List[int]) -> List[int]:
        """优化单条路径的2-opt"""
        if len(route) < 4:
            return route[:]

        best_route = route[:]
        best_distance = self._calculate_route_distance(best_route)
        improved = True

        while improved:
            improved = False
            for i in range(len(route) - 2):
                for j in range(i + 2, len(route)):
                    # 尝试2-opt交换
                    new_route = (
                        route[: i + 1] + route[i + 1 : j + 1][::-1] + route[j + 1 :]
                    )
                    new_distance = self._calculate_route_distance(new_route)

                    if new_distance < best_distance:
                        best_route = new_route
                        best_distance = new_distance
                        route = new_route[:]
                        improved = True
                        break
                if improved:
                    break

        return best_route


class CVRPVisualizer:
    """CVRP解可视化器

    这个类负责将CVRP的解以图形化方式展示，包括：
    - 绘制路径图：显示所有车辆的路径和客户分布
    - 绘制收敛曲线：显示算法优化过程中的距离变化
    - 自动保存图片：支持将图表保存为文件

    可视化有助于：
    1. 直观理解解的质量
    2. 分析算法收敛性能
    3. 调试和优化算法参数
    4. 结果展示和报告
    """

    def __init__(self):
        """初始化可视化器

        设置用于区分不同车辆路径的颜色列表
        """
        # 预定义颜色列表，用于区分不同的车辆路径
        self.colors = [
            "red",  # 红色
            "blue",  # 蓝色
            "green",  # 绿色
            "orange",  # 橙色
            "purple",  # 紫色
            "brown",  # 棕色
            "pink",  # 粉色
            "gray",  # 灰色
            "olive",  # 橄榄色
            "cyan",  # 青色
        ]

    def plot_solution(
        self, solution: CVRPSolution, title: str = "CVRP Solution", filename: str = ""
    ):
        """绘制CVRP解的路径图

        创建一个二维图表，显示：
        - Depot（配送中心）位置
        - 所有客户位置和编号
        - 每辆车的路径（用不同颜色线条表示）
        - 每条路径的需求总量
        - 解的总距离

        Args:
            solution: 要可视化的CVRP解
            title: 图表标题
            filename: 保存文件名，为空则显示图表不保存"""
        plt.figure(figsize=(12, 8))
        data = solution.data

        depot_x, depot_y = data.coordinates[0]
        # 用黑色正方形标记depot，大小为12
        plt.plot(depot_x, depot_y, "s", color="black", markersize=12, label="Depot")

        # 第二步：绘制每条车辆路径
        for i, route in enumerate(solution.routes):
            # 跳过空路径
            if not route:
                continue

            # 为每条路径选择不同的颜色（循环使用颜色列表）
            color = self.colors[i % len(self.colors)]

            # 收集路径上所有点的坐标（包括depot）
            x_coords = [depot_x]  # 路径起点：depot
            y_coords = [depot_y]

            # 添加路径上每个客户的坐标
            for customer in route:
                x, y = data.coordinates[customer]
                x_coords.append(x)
                y_coords.append(y)

                # 绘制客户点（圆形标记）
                plt.plot(x, y, "o", color=color, markersize=8)
                # 在客户点上方显示客户编号
                plt.text(x, y + 2, str(customer), ha="center", fontsize=8)

            # 路径终点：返回depot
            x_coords.append(depot_x)
            y_coords.append(depot_y)

            route_demand = sum(data.demands[c] for c in route)
            plt.plot(
                x_coords,
                y_coords,
                "-",
                color=color,
                linewidth=2,
                label=f"Route {i + 1} (Demand: {route_demand})",
            )

        plt.title(f"{title}\nTotal Distance: {solution.total_distance:.2f}")
        plt.xlabel("X Coordinate")
        plt.ylabel("Y Coordinate")
        plt.legend()
        plt.grid(True, alpha=0.3)

        if filename:
            plt.savefig(filename, dpi=300, bbox_inches="tight")
        else:
            plt.show()
        plt.close()

    def plot_convergence(
        self, history: List[float], title: str = "Convergence", filename: str = ""
    ):
        """绘制算法收敛曲线

        显示算法在优化过程中最优距离的变化趋势，帮助分析：
        - 算法收敛速度
        - 优化效果
        - 是否存在早熟或震荡问题
        - 参数设置的合理性

        Args:
            history: 距离历史记录列表，每个元素是某个迭代点的最优距离
            title: 图表标题
            filename: 保存文件名，为空则显示图表不保存
        """
        # 创建10x6英寸的图表
        plt.figure(figsize=(10, 6))

        # 绘制蓝色实线收敛曲线，线宽为2
        plt.plot(history, "b-", linewidth=2)

        # 设置图表标题和坐标轴标签        plt.title(title)
        plt.xlabel("Iteration (x100)")
        plt.ylabel("Best Distance Found")
        plt.grid(True, alpha=0.3)

        if filename:
            plt.savefig(filename, dpi=300, bbox_inches="tight")
        else:
            plt.show()
        plt.close()


def parse_cvrp_file(filename: str) -> List[CVRPData]:
    """解析CVRP文件"""
    instances = []

    try:
        with open(filename, "r") as file:
            lines = [line.strip() for line in file.readlines() if line.strip()]

        i = 0
        while i < len(lines):
            line = lines[i]

            if line.startswith("instance"):
                i += 1
                if i >= len(lines):
                    break

                basic_info = lines[i].split()
                n_customers = int(basic_info[0])
                i += 1

                capacity_line = lines[i]
                capacity = int(capacity_line.split(":")[1].strip())
                i += 1

                while i < len(lines) and not lines[i].startswith("NODE_COORD_SECTION"):
                    i += 1
                i += 1

                coordinates = []
                while i < len(lines) and not lines[i].startswith("DEMAND_SECTION"):
                    parts = lines[i].split()
                    if len(parts) >= 3 and parts[0].isdigit():
                        coordinates.append((float(parts[1]), float(parts[2])))
                    i += 1

                if i < len(lines) and lines[i].startswith("DEMAND_SECTION"):
                    i += 1

                demands = []
                while (
                    i < len(lines)
                    and not lines[i].startswith("DEPOT_SECTION")
                    and not lines[i].startswith("+")
                ):
                    parts = lines[i].split()
                    if len(parts) >= 2 and parts[0].isdigit():
                        demands.append(int(parts[1]))
                    i += 1

                if len(coordinates) == n_customers and len(demands) == n_customers:
                    actual_customers = n_customers - 1
                    cvrp_data = CVRPData(
                        actual_customers, capacity, coordinates, demands
                    )
                    instances.append(cvrp_data)
            else:
                i += 1

        return instances

    except Exception:
        import traceback

        traceback.print_exc()
        return []


def main():
    """主函数"""
    import os

    result_dir = "results"
    if not os.path.exists(result_dir):
        os.makedirs(result_dir)

    filename = "CVRP-test-5.txt"
    instances = parse_cvrp_file(filename)

    if not instances:
        return

    visualizer = CVRPVisualizer()

    for i, data in enumerate(instances):
        solver = CVRPSolver(data)
        solution = solver.solve_with_global_optimization(num_restarts=10)

        visualizer.plot_solution(
            solution,
            f"CVRP Instance {i + 1} Solution",
            filename=os.path.join(result_dir, f"cvrp_solution_instance_{i}.png"),
        )

        if solver.distance_history:
            visualizer.plot_convergence(
                solver.distance_history,
                f"Instance {i + 1} Convergence",
                filename=os.path.join(result_dir, f"cvrp_convergence_instance_{i}.png"),
            )


if __name__ == "__main__":
    """程序入口点
    
    设置随机种子确保结果可重现，然后调用主函数开始求解。
    随机种子的作用：
    - 确保每次运行产生相同的结果
    - 便于调试和比较不同算法版本
    - 在研究和实验中保证结果的可重现性
    """
    random.seed(42)  # 设置随机种子为42，确保结果可重现
    main()  # 调用主函数开始程序执行
