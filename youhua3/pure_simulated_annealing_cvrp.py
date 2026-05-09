"""
纯模拟退火CVRP求解器
专注于模拟退火算法的全局优化能力，不结合其他算法

CVRP = 车辆路径问题 (Capacitated Vehicle Routing Problem)
模拟退火 = 一种基于物理退火过程的优化算法，通过逐渐降低"温度"来寻找最优解
"""

# 导入必要的库
import random  # 随机数生成，用于随机选择和概率计算
import math  # 数学函数，特别是指数函数exp用于模拟退火接受概率计算
import matplotlib.pyplot as plt  # 绘图库，用于可视化解决方案和收敛曲线
from typing import List, Tuple  # 类型提示，让代码更清晰易懂
from dataclasses import dataclass  # 数据类装饰器，简化数据结构定义
import time  # 时间模块，用于计算求解时间
import configparser  # 配置文件解析器，用于读取参数配置
import os  # 操作系统接口，用于文件和目录操作


class SAConfig:
    """模拟退火配置类 - 管理算法的所有参数设置"""

    def __init__(self, config_file: str = "pure_sa_config.ini"):
        """
        初始化配置对象
        config_file: 配置文件路径，默认为pure_sa_config.ini
        """
        self.config = configparser.ConfigParser()  # 创建配置解析器对象

        # 设置默认值 - 确保即使没有配置文件也能运行
        self._set_defaults()

        # 读取配置文件 - 如果存在的话
        if os.path.exists(config_file):  # 检查配置文件是否存在
            self.config.read(
                config_file, encoding="utf-8"
            )  # 读取配置文件，指定UTF-8编码
            print(f"成功加载配置文件: {config_file}")
        else:
            print(f"配置文件 {config_file} 不存在，使用默认配置")

    def _set_defaults(self):
        """设置默认配置值 - 所有算法参数的默认设置"""
        # 算法核心参数配置
        self.config["ALGORITHM"] = {
            "max_iterations": "15000",  # 最大迭代次数 - 控制算法运行时长
            "initial_temp": "50.0",  # 初始温度 - 高温时更容易接受差解
            "final_temp": "0.01",  # 最终温度 - 低温时只接受好解
            "cooling_rate": "0.995",  # 降温速率 - 每次迭代温度乘以此值
            "temp_restart_ratio": "0.15",  # 温度重启比例 - 重启时的温度水平
            "temp_restart_interval_ratio": "0.333",  # 温度重启间隔比例 - 多久重启一次
        }

        # 初始解生成策略配置
        self.config["INITIALIZATION"] = {
            "num_initial_solutions": "5",  # 生成初始解的数量 - 选择最好的作为起点
            "strategies": "nearest,farthest,random",  # 初始解生成策略组合
        }

        # 邻域操作配置 - 根据温度选择不同的操作
        self.config["NEIGHBORHOOD"] = {
            "high_temp_threshold": "10.0",  # 高温阈值 - 超过此温度使用激进操作
            "mid_temp_threshold": "1.0",  # 中温阈值 - 中等温度使用平衡操作
            # 高温时的操作类型和权重 - 更多破坏性操作帮助跳出局部最优
            "high_temp_operations": "relocate,swap,2opt,or_opt,route_merge",
            "high_temp_weights": "0.3,0.25,0.2,0.15,0.1",
            # 中温时的操作类型和权重 - 平衡探索和利用
            "mid_temp_operations": "2opt,relocate,swap,or_opt",
            "mid_temp_weights": "0.3,0.4,0.2,0.1",
            # 低温时的操作类型和权重 - 精细调整为主
            "low_temp_operations": "2opt,relocate,swap",
            "low_temp_weights": "0.5,0.3,0.2",
        }

        # 优化过程控制配置
        self.config["OPTIMIZATION"] = {
            "history_record_interval": "50",  # 历史记录间隔 - 每50次迭代记录一次
            "early_stop_enabled": "true",  # 是否启用早停 - 达到最低温度时停止
        }

        # 输出和可视化配置
        self.config["OUTPUT"] = {
            "result_dir": "results_pure_sa",  # 结果保存目录
            "save_images": "true",  # 是否保存图像
            "save_convergence": "true",  # 是否保存收敛曲线
            "image_dpi": "300",  # 图像分辨率
            "random_seed": "42",  # 随机种子 - 确保结果可重现
            "verbose": "true",  # 是否显示详细输出信息
        }  # 输入文件配置
        self.config["FILES"] = {
            "input_file": "CVRP-test-5.txt",  # 输入的CVRP问题文件
        }

    def get_int(self, section: str, key: str) -> int:
        """获取整数配置值 - 从配置文件中读取整数参数"""
        return self.config.getint(section, key)

    def get_float(self, section: str, key: str) -> float:
        """获取浮点数配置值 - 从配置文件中读取小数参数"""
        return self.config.getfloat(section, key)

    def get_bool(self, section: str, key: str) -> bool:
        """获取布尔配置值 - 从配置文件中读取真/假参数"""
        return self.config.getboolean(section, key)

    def get_str(self, section: str, key: str) -> str:
        """获取字符串配置值 - 从配置文件中读取文本参数"""
        return self.config.get(section, key)

    def get_list(self, section: str, key: str) -> List[str]:
        """获取列表配置值 - 将逗号分隔的字符串转换为字符串列表"""
        return [item.strip() for item in self.get_str(section, key).split(",")]

    def get_float_list(self, section: str, key: str) -> List[float]:
        """获取浮点数列表配置值 - 将逗号分隔的字符串转换为浮点数列表"""
        return [float(item.strip()) for item in self.get_str(section, key).split(",")]

    def print_config(self):
        """打印当前配置 - 显示所有配置参数供用户查看"""
        print("\n=== 当前配置参数 ===")
        for section_name in self.config.sections():  # 遍历所有配置段
            print(f"\n[{section_name}]")  # 显示段名
            for key, value in self.config[
                section_name
            ].items():  # 遍历每个段中的所有参数
                print(f"{key} = {value}")  # 显示参数名和值


@dataclass
class CVRPData:
    """
    CVRP问题数据类 - 存储车辆路径问题的所有基础数据
    使用@dataclass装饰器自动生成初始化和其他方法
    """

    n_customers: int  # 客户数量（不包括配送中心depot）
    vehicle_capacity: int  # 车辆载重量限制
    coordinates: List[
        Tuple[float, float]
    ]  # 所有节点的坐标列表，索引0是depot，其余是客户
    demands: List[int]  # 所有节点的需求量列表，depot需求为0，客户需求>0

    def __post_init__(self):
        """
        数据初始化后的验证 - 确保数据的一致性和正确性
        这个方法在@dataclass自动生成的__init__方法之后自动调用
        """
        if len(self.coordinates) != self.n_customers + 1:
            # 坐标数量应该等于客户数量+1（depot）
            raise ValueError("坐标数量与客户数量不匹配")
        if len(self.demands) != self.n_customers + 1:
            # 需求数量应该等于客户数量+1（depot）
            raise ValueError("需求数量与客户数量不匹配")


class CVRPSolution:
    """
    CVRP解类 - 表示一个完整的车辆路径问题解决方案
    包含多条路径，每条路径代表一辆车的行驶路线
    """

    def __init__(self, data: CVRPData, routes: List[List[int]]):
        """
        初始化CVRP解
        data: CVRP问题数据
        routes: 路径列表，每个路径是客户编号的列表（不包含depot）
        """
        self.data = data  # 保存问题数据的引用
        self.routes = routes  # 路径列表，每条路径是客户ID的序列
        self.total_distance = self._calculate_total_distance()  # 计算总行驶距离
        self.is_feasible = self._check_feasibility()  # 检查解是否可行

    def _calculate_total_distance(self) -> float:
        """
        计算总距离 - 所有车辆路径的距离总和
        每条路径都是：depot -> 客户1 -> 客户2 -> ... -> depot
        """
        total = 0.0  # 总距离初始化为0
        for route in self.routes:  # 遍历每条路径
            if not route:  # 如果路径为空，跳过
                continue

            # 从depot(节点0)到第一个客户的距离
            prev = 0  # 前一个节点，开始是depot
            total += self._distance(prev, route[0])  # 累加距离

            # 计算路径中客户之间的距离
            for i in range(1, len(route)):
                total += self._distance(route[i - 1], route[i])  # 累加相邻客户间的距离

            # 从最后一个客户回到depot的距离
            total += self._distance(route[-1], 0)

        return total  # 返回总距离

    def _distance(self, i: int, j: int) -> float:
        """
        计算两点间距离（四舍五入的欧几里得距离）
        i, j: 节点编号（0是depot，1-n是客户）
        返回: 两点间的欧几里得距离，结果四舍五入到整数
        """
        x1, y1 = self.data.coordinates[i]  # 获取第一个点的坐标
        x2, y2 = self.data.coordinates[j]  # 获取第二个点的坐标
        # 计算欧几里得距离：sqrt((x1-x2)² + (y1-y2)²)
        return round(math.sqrt((x1 - x2) ** 2 + (y1 - y2) ** 2))

    def _check_feasibility(self) -> bool:
        """
        检查解的可行性 - 验证容量约束和客户覆盖约束
        返回: True表示解可行，False表示解不可行
        """
        # 检查每条路径的容量约束 - 确保每辆车的载重不超过限制
        for route in self.routes:
            # 计算这条路径上所有客户的需求总和
            route_demand = sum(self.data.demands[customer] for customer in route)
            if route_demand > self.data.vehicle_capacity:  # 如果超过车辆容量
                return False  # 解不可行

        # 检查是否覆盖所有客户 - 确保每个客户都被服务且只被服务一次
        visited = set()  # 用集合记录已访问的客户
        for route in self.routes:  # 遍历所有路径
            for customer in route:  # 遍历路径中的每个客户
                if customer in visited:  # 如果客户已被访问过
                    return False  # 解不可行（客户被重复访问）
                visited.add(customer)  # 将客户标记为已访问

        # 检查是否所有客户都被访问
        expected_customers = set(
            range(1, self.data.n_customers + 1)
        )  # 期望访问的客户集合
        return visited == expected_customers  # 如果访问的客户集合等于期望集合，则可行

    def copy(self) -> "CVRPSolution":
        """
        创建解的副本 - 深度复制，修改副本不会影响原解
        返回: 新的CVRPSolution对象，与原对象内容相同但独立
        """
        # 创建路径的深度副本：每条路径都是新的列表
        return CVRPSolution(self.data, [route[:] for route in self.routes])


class PureSimulatedAnnealingCVRP:
    """
    纯模拟退火CVRP求解器 - 使用模拟退火算法求解车辆路径问题

    模拟退火算法原理：
    1. 从初始解开始，设定高温
    2. 在当前解的邻域中随机选择新解
    3. 如果新解更好，接受它；如果更差，以一定概率接受（概率随温度降低而减小）
    4. 逐渐降低温度，直到达到停止条件
    """

    def __init__(self, data: CVRPData, config: SAConfig):
        """
        初始化模拟退火求解器
        data: CVRP问题数据
        config: 算法配置参数
        """
        self.data = data  # 保存问题数据
        self.config = config  # 保存配置参数
        self.max_iterations = config.get_int(
            "ALGORITHM", "max_iterations"
        )  # 最大迭代次数
        self.best_solution = None  # 目前找到的最优解
        self.best_distance = float("inf")  # 目前找到的最优距离（初始化为无穷大）
        self.distance_history = []  # 距离历史记录，用于绘制收敛曲线
        self.distance_cache = {}  # 距离缓存，避免重复计算相同两点间的距离    def solve(self) -> CVRPSolution:
        """
        纯模拟退火求解CVRP - 算法的主要流程
        
        求解步骤：
        1. 生成多个初始解，选择最好的
        2. 设置初始温度和其他参数
        3. 迭代过程：生成邻域解，决定是否接受，降温
        4. 返回最优解
        
        返回: 找到的最优CVRPSolution
        """
        # 显示求解开始信息
        if self.config.get_bool("OUTPUT", "verbose"):
            print(f"开始纯模拟退火求解CVRP问题: {self.data.n_customers}个客户")

        # 第一步：生成多个初始解，选择最好的作为起点
        # 这样做是为了有一个较好的起始点，提高算法效率
        best_initial = None  # 最佳初始解
        best_initial_distance = float("inf")  # 最佳初始解的距离

        num_initial = self.config.get_int("INITIALIZATION", "num_initial_solutions")
        for _ in range(num_initial):  # 生成指定数量的初始解
            initial_solution = self._generate_initial_solution()  # 生成一个初始解
            # 如果这个初始解比之前的更好，就更新最佳初始解
            if (
                initial_solution
                and initial_solution.total_distance < best_initial_distance
            ):
                best_initial = initial_solution
                best_initial_distance = initial_solution.total_distance

        # 如果无法生成有效的初始解，抛出异常
        if best_initial is None:
            raise RuntimeError("无法生成有效的初始解")

        # 第二步：初始化算法状态
        current_solution = best_initial  # 当前解设为最佳初始解
        current_distance = current_solution.total_distance  # 当前解的距离
        self.best_solution = current_solution.copy()  # 全局最优解
        self.best_distance = current_distance  # 全局最优距离

        # 从配置文件读取模拟退火参数
        initial_temp = self.config.get_float("ALGORITHM", "initial_temp")  # 初始温度
        final_temp = self.config.get_float("ALGORITHM", "final_temp")  # 最终温度
        cooling_rate = self.config.get_float("ALGORITHM", "cooling_rate")  # 降温速率
        temp_restart_ratio = self.config.get_float(
            "ALGORITHM", "temp_restart_ratio"
        )  # 温度重启比例
        temp_restart_interval_ratio = self.config.get_float(
            "ALGORITHM", "temp_restart_interval_ratio"
        )  # 温度重启间隔比例
        history_record_interval = self.config.get_int(
            "OPTIMIZATION", "history_record_interval"
        )  # 历史记录间隔
        early_stop_enabled = self.config.get_bool(
            "OPTIMIZATION", "early_stop_enabled"
        )  # 是否启用早停
        verbose = self.config.get_bool("OUTPUT", "verbose")  # 是否显示详细信息

        # 设置初始温度
        temperature = initial_temp

        if verbose:
            print(f"初始解距离: {current_distance:.2f}")
            print(f"初始温度: {initial_temp:.2f}")

        # 统计信息初始化
        accepted_count = 0  # 接受的解的数量
        total_attempts = 0  # 总尝试次数
        improvement_iterations = []  # 记录找到改进解的迭代次数

        # 第三步：主要迭代循环 - 模拟退火的核心
        for iteration in range(self.max_iterations):
            # 3.1 生成邻域解（在当前解附近寻找新解）
            neighbor = self._generate_neighbor(current_solution, temperature)
            neighbor_distance = neighbor.total_distance
            total_attempts += 1  # 增加尝试计数

            # 3.2 决定是否接受新解（模拟退火的核心决策）
            if self._accept_solution(current_distance, neighbor_distance, temperature):
                current_solution = neighbor  # 接受新解
                current_distance = neighbor_distance
                accepted_count += 1  # 增加接受计数

                # 3.3 如果新解是全局最优，更新全局最优解
                if current_distance < self.best_distance:
                    self.best_solution = current_solution.copy()
                    self.best_distance = current_distance
                    improvement_iterations.append(iteration)  # 记录改进的迭代次数
                    if verbose:
                        print(
                            f"找到更好解 (迭代 {iteration}): {self.best_distance:.2f}, 温度: {temperature:.4f}"
                        )

            # 3.4 降温（模拟退火的关键：逐渐降低接受差解的概率）
            temperature *= cooling_rate

            # 3.5 记录历史数据（用于后续分析和可视化）
            if iteration % history_record_interval == 0:
                self.distance_history.append(self.best_distance)

            # 3.6 早停条件检查
            if early_stop_enabled and temperature < final_temp:
                if verbose:
                    print(f"达到最低温度，提前结束于迭代 {iteration}")
                break

            # 3.7 温度重启机制（防止算法过早收敛到局部最优）
            restart_interval = int(self.max_iterations * temp_restart_interval_ratio)
            if iteration % restart_interval == 0 and iteration > 0:
                temperature = max(temperature, initial_temp * temp_restart_ratio)
                if verbose:
                    print(f"温度重启于迭代 {iteration}, 新温度: {temperature:.4f}")

        # 第四步：输出统计信息
        if verbose:
            acceptance_rate = (
                accepted_count / total_attempts if total_attempts > 0 else 0
            )  # 计算接受率
            print(f"接受率: {acceptance_rate:.2%}")
            print(f"改进次数: {len(improvement_iterations)}")
            print(f"求解完成，最优距离: {self.best_distance:.2f}")

        return self.best_solution  # 返回找到的最优解

    def _get_distance(self, i: int, j: int) -> float:
        """
        获取两点间距离，使用缓存优化（四舍五入的欧几里得距离）

        为什么使用缓存？
        - 在算法运行过程中，相同两点间的距离会被反复计算
        - 使用缓存可以避免重复的数学运算，提高效率

        参数:
        i, j: 节点编号（0是depot，1-n是客户）

        返回: 两点间的欧几里得距离（四舍五入到整数）
        """
        if i == j:  # 如果是同一个点，距离为0
            return 0.0

        # 确保缓存键的一致性：总是用较小的索引作为第一个元素
        # 这样(i,j)和(j,i)会使用同一个缓存项
        key = (min(i, j), max(i, j))

        # 检查缓存中是否已经计算过这个距离
        if key not in self.distance_cache:
            # 如果没有缓存，计算距离并存入缓存
            x1, y1 = self.data.coordinates[i]  # 获取第一个点的坐标
            x2, y2 = self.data.coordinates[j]  # 获取第二个点的坐标
            # 计算欧几里得距离并四舍五入
            self.distance_cache[key] = round(math.sqrt((x1 - x2) ** 2 + (y1 - y2) ** 2))

        return self.distance_cache[
            key
        ]  # 返回缓存中的距离    def _generate_initial_solution(self) -> CVRPSolution:
        """
        生成多样化的初始解 - 使用多种策略构建初始路径
        
        初始解构建策略：
        1. 使用不同的第一个客户选择策略（最近邻、最远邻、随机）
        2. 然后用最近邻策略完成路径构建
        3. 重复直到所有客户都被分配到路径
        
        为什么需要多样化？
        - 不同的初始解可能导向不同的局部最优
        - 通过生成多个初始解并选择最好的，提高起始点质量
        
        返回: 一个可行的CVRPSolution，如果无法生成则返回None
        """
        routes = []  # 存储所有路径的列表
        unvisited = set(range(1, self.data.n_customers + 1))  # 未访问的客户集合

        # 从配置文件读取可用的初始化策略列表
        strategies = self.config.get_list("INITIALIZATION", "strategies")

        # 持续构建路径直到所有客户都被访问
        while unvisited:
            route = []  # 当前路径的客户列表
            current_load = 0  # 当前路径的载重
            current_node = 0  # 当前位置（开始时在depot）

            # 随机选择一个起始策略来选择第一个客户
            strategy = random.choice(strategies)

            # 根据选择的策略确定第一个客户
            if strategy == "nearest":
                # 最近邻策略：选择距离depot最近的客户
                first_customer = min(unvisited, key=lambda c: self._get_distance(0, c))
            elif strategy == "farthest":
                # 最远邻策略：选择距离depot最远的客户（增加多样性）
                first_customer = max(unvisited, key=lambda c: self._get_distance(0, c))
            else:
                # 随机选择策略：随机选择一个客户
                first_customer = random.choice(list(unvisited))

            # 检查第一个客户是否可以被当前车辆服务（容量约束）
            if self.data.demands[first_customer] <= self.data.vehicle_capacity:
                route.append(first_customer)  # 将客户添加到路径
                current_load += self.data.demands[first_customer]  # 更新载重
                current_node = first_customer  # 更新当前位置
                unvisited.remove(first_customer)  # 从未访问集合中移除

            # 使用最近邻策略构建剩余路径
            # 这是一个贪心策略：总是选择距离当前位置最近且满足容量约束的客户
            while unvisited:
                best_customer = None  # 最佳下一个客户
                best_distance = float("inf")  # 最佳距离初始化为无穷大

                # 遍历所有未访问的客户，寻找最佳选择
                for customer in unvisited:
                    # 检查容量约束：当前载重+客户需求 <= 车辆容量
                    if (
                        current_load + self.data.demands[customer]
                        <= self.data.vehicle_capacity
                    ):
                        distance = self._get_distance(current_node, customer)
                        # 如果这个客户更近，就选择它
                        if distance < best_distance:
                            best_distance = distance
                            best_customer = customer

                # 如果找不到满足容量约束的客户，结束当前路径
                if best_customer is None:
                    break

                # 将最佳客户添加到路径
                route.append(best_customer)
                current_load += self.data.demands[best_customer]  # 更新载重
                current_node = best_customer  # 更新当前位置
                unvisited.remove(best_customer)  # 从未访问集合中移除

            # 如果路径不为空，将其添加到解中
            if route:
                routes.append(route)  # 返回构建好的CVRP解
        return CVRPSolution(self.data, routes)

    def _generate_neighbor(
        self, solution: CVRPSolution, temperature: float = 1.0
    ) -> CVRPSolution:
        """
        生成邻域解，基于温度调整操作强度 - 模拟退火算法的关键组件

        邻域操作原理：
        - 在当前解的"邻域"中寻找新解
        - 邻域 = 通过小的修改（如交换客户、重新安排路径）得到的相似解
        - 温度影响操作选择：高温时使用更激进的操作，低温时使用更保守的操作

        温度与操作策略的关系：
        - 高温：更多破坏性操作（如路径合并），帮助跳出局部最优
        - 中温：平衡的操作组合
        - 低温：精细调整操作（如2-opt），在局部最优附近搜索

        参数:
        solution: 当前解
        temperature: 当前温度，影响操作选择策略

        返回: 新的邻域解
        """
        # 多次尝试生成不同的邻域解，选择最好的
        # 这样可以在邻域中进行更好的选择
        best_neighbor = None
        best_distance = float("inf")

        # 根据温度调整尝试次数：高温时少试几次，低温时多试几次
        num_attempts = 3 if temperature > 1.0 else 5

        for _ in range(num_attempts):
            neighbor = solution.copy()  # 创建当前解的副本

            # 从配置文件读取温度阈值，用于决定操作策略
            high_temp_threshold = self.config.get_float(
                "NEIGHBORHOOD", "high_temp_threshold"
            )
            mid_temp_threshold = self.config.get_float(
                "NEIGHBORHOOD", "mid_temp_threshold"
            )

            # 根据当前温度选择操作类型和权重
            if temperature > high_temp_threshold:  # 高温时，更多破坏性操作
                operations = self.config.get_list(
                    "NEIGHBORHOOD", "high_temp_operations"
                )
                weights = self.config.get_float_list(
                    "NEIGHBORHOOD", "high_temp_weights"
                )
            elif temperature > mid_temp_threshold:  # 中温时，平衡操作
                operations = self.config.get_list("NEIGHBORHOOD", "mid_temp_operations")
                weights = self.config.get_float_list("NEIGHBORHOOD", "mid_temp_weights")
            else:  # 低温时，更多细微调整
                operations = self.config.get_list("NEIGHBORHOOD", "low_temp_operations")
                weights = self.config.get_float_list("NEIGHBORHOOD", "low_temp_weights")

            # 根据温度决定执行操作的数量
            # 高温时执行单个操作，低温时可能执行多个操作进行精细调整
            num_operations = 1 if temperature > mid_temp_threshold else 2

            for _ in range(num_operations):
                # 根据权重随机选择一个操作
                operation = random.choices(operations, weights=weights)[0]

                # 执行选中的邻域操作
                if operation == "2opt":
                    self._apply_2opt(neighbor)  # 2-opt：路径内部优化
                elif operation == "relocate":
                    self._apply_relocate(neighbor)  # 重定位：移动客户到不同路径
                elif operation == "swap":
                    self._apply_swap(neighbor)  # 交换：交换两个路径中的客户
                elif operation == "or_opt":
                    self._apply_or_opt(neighbor)  # Or-opt：移动连续客户序列
                elif operation == "route_merge":
                    self._apply_route_merge(neighbor)  # 路径合并：合并两条路径

            # 检查是否找到更好的邻域解
            if neighbor.total_distance < best_distance:
                best_neighbor = neighbor
                best_distance = (
                    neighbor.total_distance
                )  # 返回最佳邻域解，如果没有找到更好的就返回原解的副本
        return best_neighbor if best_neighbor else solution.copy()

    def _apply_2opt(self, solution: CVRPSolution):
        """
        应用2-opt操作 - 经典的路径优化方法

        2-opt原理：
        - 在一条路径中选择两个边，移除它们
        - 重新连接路径，消除交叉
        - 例如：路径 A-B-C-D-E，选择边 B-C 和 D-E
        - 变成：A-B-D-C-E（C-D段被反转）

        为什么有效？
        - 可以消除路径中的交叉，减少总距离
        - 是TSP和CVRP中最常用的局部搜索操作

        参数:
        solution: 要修改的CVRP解
        """
        if not solution.routes:  # 如果没有路径，直接返回
            return

        # 随机选择一条路径进行2-opt操作
        route_idx = random.randint(0, len(solution.routes) - 1)
        route = solution.routes[route_idx]

        # 路径长度至少为4才能进行2-opt（需要至少2条边）
        if len(route) < 4:
            return

        # 随机选择两个位置进行2-opt
        # i和j是两个切点，i+1到j的部分会被反转
        i = random.randint(0, len(route) - 3)  # 第一个切点
        j = random.randint(i + 2, len(route) - 1)  # 第二个切点，至少距离i两个位置

        # 执行2-opt反转：将i+1到j的部分反转
        # 例如：[A,B,C,D,E] i=0,j=3 -> [A,D,C,B,E]
        route[i + 1 : j + 1] = route[i + 1 : j + 1][::-1]  # 重新计算解的总距离
        solution.total_distance = solution._calculate_total_distance()

    def _apply_relocate(self, solution: CVRPSolution):
        """
        应用重定位操作 - 将客户从一条路径移动到另一条路径

        重定位原理：
        - 从一条路径中选择一个客户
        - 将该客户移动到另一条路径的某个位置
        - 需要检查目标路径的容量约束

        为什么有效？
        - 可以在路径间重新分配客户，改善负载平衡
        - 有时将客户移到更近的路径可以减少总距离
        - 是CVRP中重要的路径间优化操作

        参数:
        solution: 要修改的CVRP解
        """
        # 至少需要2条路径才能进行重定位
        if len(solution.routes) < 2:
            return

        # 选择有客户的路径（非空路径）
        non_empty_routes = [i for i, r in enumerate(solution.routes) if r]
        if len(non_empty_routes) < 2:  # 如果非空路径少于2条，无法操作
            return

        # 随机选择源路径
        source_idx = random.choice(non_empty_routes)
        source_route = solution.routes[source_idx]

        if not source_route:  # 双重检查源路径非空
            return

        # 在源路径中随机选择一个客户
        customer_idx = random.randint(0, len(source_route) - 1)
        customer = source_route[customer_idx]

        # 随机选择目标路径（不能是源路径）
        target_idx = random.choice(
            [i for i in range(len(solution.routes)) if i != source_idx]
        )
        target_route = solution.routes[target_idx]

        # 检查容量约束：目标路径加上新客户后是否超过容量限制
        current_load = sum(self.data.demands[c] for c in target_route)
        if current_load + self.data.demands[customer] <= self.data.vehicle_capacity:
            # 如果容量允许，执行移动操作
            source_route.pop(customer_idx)  # 从源路径移除客户
            insert_pos = random.randint(0, len(target_route))  # 随机选择插入位置
            target_route.insert(insert_pos, customer)  # 插入到目标路径

            # 移除空路径（如果源路径变空了）
            solution.routes = [r for r in solution.routes if r]

        # 重新计算总距离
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
            solution.routes.pop(route_indices[1])  # 重新计算距离
        solution.total_distance = solution._calculate_total_distance()

    def _accept_solution(
        self, current_cost: float, new_cost: float, temperature: float
    ) -> bool:
        """
        决定是否接受新解 - 模拟退火算法的核心决策机制

        接受准则（Metropolis准则）：
        1. 如果新解更好（成本更低），总是接受
        2. 如果新解更差，以概率 exp(-Δ/T) 接受
           其中：Δ = new_cost - current_cost（成本差），T = temperature（温度）

        这个机制的意义：
        - 高温时：即使差解也有较高概率被接受，利于探索
        - 低温时：只接受很小的恶化，利于局部搜索
        - 温度逐渐降低，算法从全局探索转向局部利用

        参数:
        current_cost: 当前解的成本（距离）
        new_cost: 新解的成本（距离）
        temperature: 当前温度

        返回: True表示接受新解，False表示拒绝
        """
        # 如果新解更好，直接接受
        if new_cost < current_cost:
            return True

        # 如果温度为0或负数，不接受差解
        if temperature <= 0:
            return False

        # 计算接受概率：exp(-成本差/温度)
        # 成本差越大，接受概率越小
        # 温度越高，接受概率越大
        cost_difference = new_cost - current_cost
        probability = math.exp(-cost_difference / temperature)

        # 生成随机数，如果小于接受概率就接受
        return random.random() < probability


class CVRPVisualizer:
    """
    CVRP可视化器 - 负责绘制解决方案图表和收敛曲线

    可视化功能：
    1. 绘制CVRP解的路径图：显示depot、客户、路径
    2. 绘制算法收敛曲线：显示优化过程

    为什么需要可视化？
    - 直观地查看解的质量和路径合理性
    - 分析算法的收敛过程和性能
    - 帮助调试和参数调优
    """

    def __init__(self):
        """初始化可视化器，定义用于不同路径的颜色"""
        # 定义颜色列表，用于区分不同的车辆路径
        # 当路径数量超过颜色数量时，会循环使用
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
            "magenta",  # 洋红色
            "yellow",  # 黄色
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
    """
    主函数 - 程序的入口点，协调整个求解流程

    主要流程：
    1. 加载配置参数
    2. 创建结果保存目录
    3. 设置随机种子（确保结果可重现）
    4. 解析CVRP测试文件
    5. 对每个问题实例进行求解
    6. 保存结果和可视化图表

    这个函数展示了如何完整地使用模拟退火算法求解CVRP问题
    """
    import os  # 导入os模块用于文件和目录操作

    # 第一步：加载配置参数
    config = SAConfig("pure_sa_config.ini")  # 创建配置对象
    config.print_config()  # 打印配置信息供用户查看

    # 第二步：创建结果保存目录
    result_dir = config.get_str("OUTPUT", "result_dir")  # 获取结果目录路径
    if not os.path.exists(result_dir):  # 如果目录不存在
        os.makedirs(result_dir)  # 创建目录
        print(f"创建结果目录: {result_dir}")

    # 第三步：设置随机种子，确保实验结果可重现
    # 这对于算法比较和调试非常重要
    random.seed(config.get_int("OUTPUT", "random_seed"))

    # 第四步：解析测试文件，读取CVRP问题实例
    filename = config.get_str("FILES", "input_file")  # 获取输入文件名
    instances = parse_cvrp_file(filename)  # 解析文件，得到问题实例列表

    # 检查是否成功读取到问题实例
    if not instances:
        print("没有找到有效的CVRP实例")
        return  # 如果没有实例，退出程序

    # 第五步：创建可视化器，用于生成图表
    visualizer = CVRPVisualizer()

    # 第六步：求解每个问题实例
    for i, data in enumerate(instances):  # 遍历所有问题实例
        print(f"\n=== 求解实例 {i + 1} ===")
        print(f"客户数: {data.n_customers}, 车辆容量: {data.vehicle_capacity}")

        # 6.1 创建纯模拟退火求解器
        solver = PureSimulatedAnnealingCVRP(data, config)

        # 6.2 开始求解（这是核心步骤）
        start_time = time.time()  # 记录开始时间
        solution = solver.solve()  # 执行模拟退火算法
        solve_time = time.time() - start_time  # 计算求解时间

        # 6.3 输出求解结果
        print(f"求解时间: {solve_time:.2f}秒")
        print(f"最优距离: {solution.total_distance:.2f}")
        print(f"车辆数: {len(solution.routes)}")
        print(f"解的可行性: {solution.is_feasible}")

        # 6.4 输出每条路径的详细信息
        for j, route in enumerate(solution.routes):
            # 计算这条路径的总需求量
            load = sum(data.demands[customer] for customer in route)
            print(f"路径 {j + 1}: {route} (需求: {load})")

        # 6.5 可视化并保存解的路径图
        visualizer.plot_solution(
            solution,
            f"Pure SA CVRP Instance {i + 1} Solution",  # 图表标题
            filename=os.path.join(
                result_dir, f"pure_sa_solution_instance_{i}.png"
            ),  # 保存路径
        )

        # 6.6 绘制并保存收敛曲线（如果有历史数据）
        if solver.distance_history:
            visualizer.plot_convergence(
                solver.distance_history,
                f"Pure SA Instance {i + 1} Convergence",  # 图表标题
                filename=os.path.join(
                    result_dir, f"pure_sa_convergence_instance_{i}.png"
                ),  # 保存路径
            )


if __name__ == "__main__":
    """
    程序入口点 - 当直接运行此脚本时执行main函数
    
    Python的标准写法：
    - 当脚本被直接运行时，__name__ == "__main__"
    - 当脚本被其他模块导入时，__name__ 是模块名
    - 这样可以确保main函数只在直接运行脚本时执行
    """
    main()  # 调用主函数开始程序
