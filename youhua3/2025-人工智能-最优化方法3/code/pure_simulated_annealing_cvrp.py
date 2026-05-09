"""
纯模拟退火CVRP求解器
专注于模拟退火算法的全局优化能力，不结合其他算法
"""

import random
import math
import matplotlib.pyplot as plt
from typing import List, Tuple
from dataclasses import dataclass
import time
import configparser
import os


class SAConfig:
    """模拟退火配置类"""

    def __init__(self, config_file: str = "pure_sa_config.ini"):
        self.config = configparser.ConfigParser()

        # 设置默认值
        self._set_defaults()

        # 读取配置文件
        if os.path.exists(config_file):
            self.config.read(config_file, encoding="utf-8")
            print(f"成功加载配置文件: {config_file}")
        else:
            print(f"配置文件 {config_file} 不存在，使用默认配置")

    def _set_defaults(self):
        """设置默认配置值"""
        self.config["ALGORITHM"] = {
            "max_iterations": "15000",
            "initial_temp_ratio": "0.2",
            "final_temp": "0.001",
            "cooling_rate": "0.9996",
            "fast_cooling_rate": "0.995",
            "temp_restart_ratio": "0.15",
            "temp_restart_interval_ratio": "0.333",
        }

        self.config["INITIALIZATION"] = {
            "num_initial_solutions": "5",
            "strategies": "nearest,farthest,random",
        }

        self.config["NEIGHBORHOOD"] = {
            "high_temp_threshold": "10.0",
            "mid_temp_threshold": "1.0",
            "high_temp_operations": "relocate,swap,2opt,or_opt,route_merge",
            "high_temp_weights": "0.3,0.25,0.2,0.15,0.1",
            "mid_temp_operations": "2opt,relocate,swap,or_opt",
            "mid_temp_weights": "0.3,0.4,0.2,0.1",
            "low_temp_operations": "2opt,relocate,swap",
            "low_temp_weights": "0.5,0.3,0.2",
        }

        self.config["OPTIMIZATION"] = {
            "adaptive_cooling_threshold": "0.7",
            "history_record_interval": "50",
            "early_stop_enabled": "true",
        }

        self.config["OUTPUT"] = {
            "result_dir": "results_pure_sa",
            "save_images": "true",
            "save_convergence": "true",
            "image_dpi": "300",
            "random_seed": "42",
            "verbose": "true",
        }

        self.config["FILES"] = {
            "input_file": "CVRP-test-5.txt",
        }

    def get_int(self, section: str, key: str) -> int:
        """获取整数配置值"""
        return self.config.getint(section, key)

    def get_float(self, section: str, key: str) -> float:
        """获取浮点数配置值"""
        return self.config.getfloat(section, key)

    def get_bool(self, section: str, key: str) -> bool:
        """获取布尔配置值"""
        return self.config.getboolean(section, key)

    def get_str(self, section: str, key: str) -> str:
        """获取字符串配置值"""
        return self.config.get(section, key)

    def get_list(self, section: str, key: str) -> List[str]:
        """获取列表配置值"""
        return [item.strip() for item in self.get_str(section, key).split(",")]

    def get_float_list(self, section: str, key: str) -> List[float]:
        """获取浮点数列表配置值"""
        return [float(item.strip()) for item in self.get_str(section, key).split(",")]

    def print_config(self):
        """打印当前配置"""
        print("\n=== 当前配置参数 ===")
        for section_name in self.config.sections():
            print(f"\n[{section_name}]")
            for key, value in self.config[section_name].items():
                print(f"{key} = {value}")


@dataclass
class CVRPData:
    """CVRP问题数据"""

    n_customers: int
    vehicle_capacity: int
    coordinates: List[Tuple[float, float]]
    demands: List[int]

    def __post_init__(self):
        """验证数据一致性"""
        if len(self.coordinates) != self.n_customers + 1:
            raise ValueError("坐标数量与客户数量不匹配")
        if len(self.demands) != self.n_customers + 1:
            raise ValueError("需求数量与客户数量不匹配")


class CVRPSolution:
    """CVRP解"""

    def __init__(self, data: CVRPData, routes: List[List[int]]):
        self.data = data
        self.routes = routes
        self.total_distance = self._calculate_total_distance()
        self.is_feasible = self._check_feasibility()

    def _calculate_total_distance(self) -> float:
        """计算总距离"""
        total = 0.0
        for route in self.routes:
            if not route:
                continue

            # 从depot到第一个客户
            prev = 0
            total += self._distance(prev, route[0])

            # 客户间距离
            for i in range(1, len(route)):
                total += self._distance(
                    route[i - 1], route[i]
                )  # 从最后一个客户回到depot
            total += self._distance(route[-1], 0)

        return total

    def _distance(self, i: int, j: int) -> float:
        """计算两点间距离（四舍五入的欧几里得距离）"""
        x1, y1 = self.data.coordinates[i]
        x2, y2 = self.data.coordinates[j]
        return round(math.sqrt((x1 - x2) ** 2 + (y1 - y2) ** 2))

    def _check_feasibility(self) -> bool:
        """检查解的可行性"""
        # 检查每条路径的容量约束
        for route in self.routes:
            if (
                sum(self.data.demands[customer] for customer in route)
                > self.data.vehicle_capacity
            ):
                return False

        # 检查是否覆盖所有客户
        visited = set()
        for route in self.routes:
            for customer in route:
                if customer in visited:
                    return False
                visited.add(customer)

        expected_customers = set(range(1, self.data.n_customers + 1))
        return visited == expected_customers

    def copy(self) -> "CVRPSolution":
        """创建解的副本"""
        return CVRPSolution(self.data, [route[:] for route in self.routes])


class PureSimulatedAnnealingCVRP:
    """纯模拟退火CVRP求解器"""

    def __init__(self, data: CVRPData, config: SAConfig):
        self.data = data
        self.config = config
        self.max_iterations = config.get_int("ALGORITHM", "max_iterations")
        self.best_solution = None
        self.best_distance = float("inf")
        self.distance_history = []
        self.distance_cache = {}  # 距离缓存

    def solve(self) -> CVRPSolution:
        """纯模拟退火求解CVRP"""
        if self.config.get_bool("OUTPUT", "verbose"):
            print(f"开始纯模拟退火求解CVRP问题: {self.data.n_customers}个客户")

        # 生成多个初始解，选择最好的作为起点
        best_initial = None
        best_initial_distance = float("inf")

        num_initial = self.config.get_int("INITIALIZATION", "num_initial_solutions")
        for _ in range(num_initial):  # 从配置文件读取尝试次数
            initial_solution = self._generate_initial_solution()
            if (
                initial_solution
                and initial_solution.total_distance < best_initial_distance
            ):
                best_initial = initial_solution
                best_initial_distance = initial_solution.total_distance

        if best_initial is None:
            raise RuntimeError("无法生成有效的初始解")

        current_solution = best_initial
        current_distance = current_solution.total_distance

        self.best_solution = current_solution.copy()
        self.best_distance = current_distance

        # 从配置文件读取模拟退火参数
        initial_temp_ratio = self.config.get_float("ALGORITHM", "initial_temp_ratio")
        final_temp = self.config.get_float("ALGORITHM", "final_temp")
        cooling_rate = self.config.get_float("ALGORITHM", "cooling_rate")
        fast_cooling_rate = self.config.get_float("ALGORITHM", "fast_cooling_rate")
        temp_restart_ratio = self.config.get_float("ALGORITHM", "temp_restart_ratio")
        temp_restart_interval_ratio = self.config.get_float(
            "ALGORITHM", "temp_restart_interval_ratio"
        )
        adaptive_cooling_threshold = self.config.get_float(
            "OPTIMIZATION", "adaptive_cooling_threshold"
        )
        history_record_interval = self.config.get_int(
            "OPTIMIZATION", "history_record_interval"
        )
        early_stop_enabled = self.config.get_bool("OPTIMIZATION", "early_stop_enabled")
        verbose = self.config.get_bool("OUTPUT", "verbose")

        # 优化的模拟退火参数
        initial_temp = current_distance * initial_temp_ratio
        temperature = initial_temp

        if verbose:
            print(f"初始解距离: {current_distance:.2f}")
            print(f"初始温度: {initial_temp:.2f}")

        # 统计信息
        accepted_count = 0
        total_attempts = 0
        improvement_iterations = []

        for iteration in range(self.max_iterations):
            # 生成邻域解
            neighbor = self._generate_neighbor(current_solution, temperature)
            neighbor_distance = neighbor.total_distance
            total_attempts += 1

            # 决定是否接受新解
            if self._accept_solution(current_distance, neighbor_distance, temperature):
                current_solution = neighbor
                current_distance = neighbor_distance
                accepted_count += 1

                # 更新最优解
                if current_distance < self.best_distance:
                    self.best_solution = current_solution.copy()
                    self.best_distance = current_distance
                    improvement_iterations.append(iteration)
                    if verbose:
                        print(
                            f"找到更好解 (迭代 {iteration}): {self.best_distance:.2f}, 温度: {temperature:.4f}"
                        )

            # 自适应降温策略
            if iteration < self.max_iterations * adaptive_cooling_threshold:
                # 前adaptive_cooling_threshold比例迭代：慢速降温，保持全局搜索能力
                temperature *= cooling_rate
            else:
                # 后期迭代：快速降温，增强局部搜索
                temperature *= fast_cooling_rate

            # 记录历史
            if iteration % history_record_interval == 0:
                self.distance_history.append(self.best_distance)

            # 早停条件
            if early_stop_enabled and temperature < final_temp:
                if verbose:
                    print(f"达到最低温度，提前结束于迭代 {iteration}")
                break

            # 温度重启机制
            restart_interval = int(self.max_iterations * temp_restart_interval_ratio)
            if iteration % restart_interval == 0 and iteration > 0:
                temperature = max(temperature, initial_temp * temp_restart_ratio)
                if verbose:
                    print(f"温度重启于迭代 {iteration}, 新温度: {temperature:.4f}")

        # 输出统计信息
        if verbose:
            acceptance_rate = (
                accepted_count / total_attempts if total_attempts > 0 else 0
            )
            print(f"接受率: {acceptance_rate:.2%}")
            print(f"改进次数: {len(improvement_iterations)}")
            print(f"求解完成，最优距离: {self.best_distance:.2f}")

        return self.best_solution

    def _get_distance(self, i: int, j: int) -> float:
        """获取两点间距离，使用缓存优化（四舍五入的欧几里得距离）"""
        if i == j:
            return 0.0

        # 确保缓存键的一致性
        key = (min(i, j), max(i, j))
        if key not in self.distance_cache:
            x1, y1 = self.data.coordinates[i]
            x2, y2 = self.data.coordinates[j]
            self.distance_cache[key] = round(math.sqrt((x1 - x2) ** 2 + (y1 - y2) ** 2))

        return self.distance_cache[key]

    def _generate_initial_solution(self) -> CVRPSolution:
        """生成多样化的初始解"""
        routes = []
        unvisited = set(range(1, self.data.n_customers + 1))

        # 从配置文件读取策略列表
        strategies = self.config.get_list("INITIALIZATION", "strategies")

        while unvisited:
            route = []
            current_load = 0
            current_node = 0  # 从depot开始            # 随机选择起始策略
            strategy = random.choice(strategies)

            if strategy == "nearest":
                # 最近邻策略
                first_customer = min(unvisited, key=lambda c: self._get_distance(0, c))
            elif strategy == "farthest":
                # 最远邻策略
                first_customer = max(unvisited, key=lambda c: self._get_distance(0, c))
            else:
                # 随机选择
                first_customer = random.choice(list(unvisited))

            if self.data.demands[first_customer] <= self.data.vehicle_capacity:
                route.append(first_customer)
                current_load += self.data.demands[first_customer]
                current_node = first_customer
                unvisited.remove(first_customer)

            # 使用最近邻策略构建剩余路径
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

    def _generate_neighbor(
        self, solution: CVRPSolution, temperature: float = 1.0
    ) -> CVRPSolution:
        """生成邻域解，基于温度调整操作强度"""
        neighbor = solution.copy()

        # 从配置文件读取温度阈值
        high_temp_threshold = self.config.get_float(
            "NEIGHBORHOOD", "high_temp_threshold"
        )
        mid_temp_threshold = self.config.get_float("NEIGHBORHOOD", "mid_temp_threshold")

        # 根据温度调整操作选择策略
        if temperature > high_temp_threshold:  # 高温时，更多破坏性操作
            operations = self.config.get_list("NEIGHBORHOOD", "high_temp_operations")
            weights = self.config.get_float_list("NEIGHBORHOOD", "high_temp_weights")
        elif temperature > mid_temp_threshold:  # 中温时，平衡操作
            operations = self.config.get_list("NEIGHBORHOOD", "mid_temp_operations")
            weights = self.config.get_float_list("NEIGHBORHOOD", "mid_temp_weights")
        else:  # 低温时，更多细微调整
            operations = self.config.get_list("NEIGHBORHOOD", "low_temp_operations")
            weights = self.config.get_float_list("NEIGHBORHOOD", "low_temp_weights")

        operation = random.choices(operations, weights=weights)[0]

        if operation == "2opt":
            self._apply_2opt(neighbor)
        elif operation == "relocate":
            self._apply_relocate(neighbor)
        elif operation == "swap":
            self._apply_swap(neighbor)
        elif operation == "or_opt":
            self._apply_or_opt(neighbor)
        elif operation == "route_merge":
            self._apply_route_merge(neighbor)

        return neighbor

    def _apply_2opt(self, solution: CVRPSolution):
        """应用2-opt操作"""
        if not solution.routes:
            return

        # 随机选择一条路径
        route_idx = random.randint(0, len(solution.routes) - 1)
        route = solution.routes[route_idx]

        if len(route) < 4:
            return

        # 随机选择两个位置进行2-opt
        i = random.randint(0, len(route) - 3)
        j = random.randint(i + 2, len(route) - 1)

        # 执行2-opt反转
        route[i + 1 : j + 1] = route[i + 1 : j + 1][::-1]

        # 重新计算距离
        solution.total_distance = solution._calculate_total_distance()

    def _apply_relocate(self, solution: CVRPSolution):
        """应用重定位操作"""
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

        # 选择目标路径
        target_idx = random.choice(
            [i for i in range(len(solution.routes)) if i != source_idx]
        )
        target_route = solution.routes[target_idx]

        # 检查容量约束
        current_load = sum(self.data.demands[c] for c in target_route)
        if current_load + self.data.demands[customer] <= self.data.vehicle_capacity:
            # 执行移动
            source_route.pop(customer_idx)
            insert_pos = random.randint(0, len(target_route))
            target_route.insert(insert_pos, customer)

            # 移除空路径
            solution.routes = [r for r in solution.routes if r]

        # 重新计算距离
        solution.total_distance = solution._calculate_total_distance()

    def _apply_swap(self, solution: CVRPSolution):
        """应用交换操作"""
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
            # 执行交换
            route1[customer1_idx] = customer2
            route2[customer2_idx] = customer1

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

        # 随机选择插入位置
        insert_pos = random.randint(0, len(remaining_route))

        # 应用Or-opt
        solution.routes[route_idx] = (
            remaining_route[:insert_pos] + sequence + remaining_route[insert_pos:]
        )

        # 重新计算距离
        solution.total_distance = solution._calculate_total_distance()

    def _apply_route_merge(self, solution: CVRPSolution):
        """应用路径合并操作"""
        if len(solution.routes) < 2:
            return

        # 选择两条路径
        route_indices = random.sample(range(len(solution.routes)), 2)
        route1 = solution.routes[route_indices[0]]
        route2 = solution.routes[route_indices[1]]

        # 检查合并后的容量约束
        total_demand = sum(self.data.demands[c] for c in route1) + sum(
            self.data.demands[c] for c in route2
        )

        if total_demand <= self.data.vehicle_capacity:
            # 合并路径
            merged_route = route1 + route2

            # 更新解
            solution.routes[route_indices[0]] = merged_route
            solution.routes.pop(route_indices[1])

        # 重新计算距离
        solution.total_distance = solution._calculate_total_distance()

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


class CVRPVisualizer:
    """CVRP可视化器"""

    def __init__(self):
        self.colors = [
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

    def plot_solution(
        self, solution: CVRPSolution, title: str = "CVRP Solution", filename: str = ""
    ):
        """绘制解的路径图"""
        plt.figure(figsize=(12, 8))

        data = solution.data

        # 绘制depot
        depot_x, depot_y = data.coordinates[0]
        plt.plot(depot_x, depot_y, "s", color="black", markersize=12, label="Depot")

        # 绘制每条路径
        for i, route in enumerate(solution.routes):
            if not route:
                continue

            color = self.colors[i % len(self.colors)]

            # 收集路径坐标
            x_coords = [depot_x]
            y_coords = [depot_y]

            for customer in route:
                x, y = data.coordinates[customer]
                x_coords.append(x)
                y_coords.append(y)

                # 绘制客户点
                plt.plot(x, y, "o", color=color, markersize=8)
                plt.text(x, y + 2, str(customer), ha="center", fontsize=8)

            x_coords.append(depot_x)
            y_coords.append(depot_y)

            # 绘制路径线
            plt.plot(
                x_coords,
                y_coords,
                "-",
                color=color,
                linewidth=2,
                label=f"Route {i + 1} (Demand: {sum(data.demands[c] for c in route)})",
            )

        plt.title(f"{title}\nTotal Distance: {solution.total_distance:.2f}")
        plt.xlabel("X Coordinate")
        plt.ylabel("Y Coordinate")
        plt.legend()
        plt.grid(True, alpha=0.3)

        if filename:
            plt.savefig(filename, dpi=300, bbox_inches="tight")
            print(f"解的路径图已保存为: {filename}")
        else:
            plt.show()

        plt.close()

    def plot_convergence(
        self, history: List[float], title: str = "Convergence", filename: str = ""
    ):
        """绘制收敛曲线"""
        plt.figure(figsize=(10, 6))
        plt.plot(history, "b-", linewidth=2)
        plt.title(title)
        plt.xlabel("Iteration (x50)")
        plt.ylabel("Best Distance Found")
        plt.grid(True, alpha=0.3)

        if filename:
            plt.savefig(filename, dpi=300, bbox_inches="tight")
            print(f"收敛曲线已保存为: {filename}")
        else:
            plt.show()

        plt.close()


def parse_cvrp_file(filename: str) -> List[CVRPData]:
    """解析CVRP文件"""
    instances = []

    try:
        with open(filename, "r") as file:
            lines = [line.strip() for line in file.readlines() if line.strip()]

        print(f"文件共有 {len(lines)} 行")

        i = 0
        while i < len(lines):
            line = lines[i]

            # 寻找实例开始标记
            if line.startswith("instance"):
                print(f"找到实例标记: {line}")
                i += 1
                if i >= len(lines):
                    break

                # 读取基本信息 (n_customers, n_vehicles)
                basic_info = lines[i].split()
                n_customers = int(basic_info[0])
                print(f"客户数: {n_customers}")
                i += 1

                # 读取容量信息
                capacity_line = lines[i]
                capacity = int(capacity_line.split(":")[1].strip())
                print(f"容量: {capacity}")
                i += 1

                # 跳到坐标部分
                while i < len(lines) and not lines[i].startswith("NODE_COORD_SECTION"):
                    i += 1
                i += 1  # 跳过NODE_COORD_SECTION                # 读取坐标
                coordinates_dict = {}
                while i < len(lines) and not lines[i].startswith("DEMAND_SECTION"):
                    parts = lines[i].split()
                    if len(parts) >= 3 and parts[0].isdigit():
                        node_id = int(parts[0])
                        x, y = float(parts[1]), float(parts[2])
                        coordinates_dict[node_id] = (x, y)
                    i += 1

                print(f"读取到 {len(coordinates_dict)} 个坐标")

                # 跳过DEMAND_SECTION标题
                if i < len(lines) and lines[i].startswith("DEMAND_SECTION"):
                    i += 1

                # 读取需求
                demands_dict = {}
                while (
                    i < len(lines)
                    and not lines[i].startswith("DEPOT_SECTION")
                    and not lines[i].startswith("+")
                ):
                    parts = lines[i].split()
                    if len(parts) >= 2 and parts[0].isdigit():
                        node_id = int(parts[0])
                        demand = int(parts[1])
                        demands_dict[node_id] = demand
                    i += 1

                print(
                    f"读取到 {len(demands_dict)} 个需求"
                )  # 创建按索引排序的坐标和需求列表
                # 节点编号从1开始，其中1是depot，2到n是客户
                if (
                    len(coordinates_dict) == n_customers
                    and len(demands_dict) == n_customers
                ):
                    # 按节点编号排序，确保索引0对应节点1（depot），索引1对应节点2（第一个客户），以此类推
                    coordinates = []
                    demands = []

                    # 检查数据完整性
                    all_data_complete = True
                    for node_id in range(1, n_customers + 1):
                        if node_id in coordinates_dict and node_id in demands_dict:
                            coordinates.append(coordinates_dict[node_id])
                            demands.append(demands_dict[node_id])
                        else:
                            print(f"错误：缺少节点 {node_id} 的数据")
                            all_data_complete = False
                            break

                    # 检查数据完整性并创建CVRPData实例
                    if (
                        all_data_complete
                        and len(coordinates) == n_customers
                        and len(demands) == n_customers
                    ):
                        # 实际客户数 = 总节点数 - 1 (depot)
                        # 注意：这里depot在索引0，客户在索引1到n_customers-1
                        actual_customers = n_customers - 1
                        cvrp_data = CVRPData(
                            actual_customers, capacity, coordinates, demands
                        )
                        instances.append(cvrp_data)
                        print(
                            f"成功解析实例: {actual_customers}个客户, 容量: {capacity}"
                        )
                    else:
                        print("错误：坐标和需求数据不完整")
                else:
                    print(
                        f"数据不匹配: 坐标{len(coordinates_dict)}, 需求{len(demands_dict)}, 期望{n_customers}"
                    )
            else:
                i += 1

        return instances

    except Exception as e:
        print(f"解析文件时出错: {e}")
        import traceback

        traceback.print_exc()
        return []


def main():
    """主函数"""
    import os  # 加载配置

    config = SAConfig("pure_sa_config.ini")
    config.print_config()

    # 创建结果保存目录
    result_dir = config.get_str("OUTPUT", "result_dir")
    if not os.path.exists(result_dir):
        os.makedirs(result_dir)
        print(f"创建结果目录: {result_dir}")

    # 设置随机种子
    random.seed(config.get_int("OUTPUT", "random_seed"))

    # 解析测试文件
    filename = config.get_str("FILES", "input_file")
    instances = parse_cvrp_file(filename)

    if not instances:
        print("没有找到有效的CVRP实例")
        return

    # 创建可视化器
    visualizer = CVRPVisualizer()

    # 求解每个实例
    for i, data in enumerate(instances):
        print(f"\n=== 求解实例 {i} ===")
        print(f"客户数: {data.n_customers}, 车辆容量: {data.vehicle_capacity}")

        # 创建纯模拟退火求解器
        solver = PureSimulatedAnnealingCVRP(data, config)

        # 求解
        start_time = time.time()
        solution = solver.solve()
        solve_time = time.time() - start_time

        # 输出结果
        print(f"求解时间: {solve_time:.2f}秒")
        print(f"最优距离: {solution.total_distance:.2f}")
        print(f"车辆数: {len(solution.routes)}")
        print(f"解的可行性: {solution.is_feasible}")

        # 输出路径详情
        for j, route in enumerate(solution.routes):
            load = sum(data.demands[customer] for customer in route)
            print(f"路径 {j + 1}: {route} (需求: {load})")

        # 可视化并保存图表
        visualizer.plot_solution(
            solution,
            f"Pure SA CVRP Instance {i} Solution",
            filename=os.path.join(result_dir, f"pure_sa_solution_instance_{i}.png"),
        )

        # 绘制收敛曲线并保存
        if solver.distance_history:
            visualizer.plot_convergence(
                solver.distance_history,
                f"Pure SA Instance {i + 1} Convergence",
                filename=os.path.join(
                    result_dir, f"pure_sa_convergence_instance_{i}.png"
                ),
            )


if __name__ == "__main__":
    main()
