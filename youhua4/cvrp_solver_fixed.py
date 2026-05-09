# 导入必要的库
import math  # 数学函数库，用于计算距离、指数等
import random  # 随机数生成库，用于模拟退火算法中的随机选择
import matplotlib.pyplot as plt  # 绘图库，用于生成图表和可视化结果
from typing import List, Dict, Tuple  # 类型提示，提高代码可读性
import time  # 时间库，用于计算程序运行时间
import configparser  # 配置文件解析库，读取.ini格式的配置文件
import os  # 操作系统接口库，用于文件和目录操作
import re  # 正则表达式库，用于文本模式匹配
from datetime import datetime  # 日期时间库，用于生成时间戳


# 设置matplotlib中文字体，避免图表中文字乱码
def setup_chinese_font():
    """设置matplotlib中文字体，避免中文乱码"""
    import warnings  # 导入警告模块

    # 常见中文字体列表，按优先级排序（从高到低）
    fonts = ["SimHei", "Microsoft YaHei", "Microsoft JhengHei", "PingFang SC"]

    # 设置matplotlib使用的中文字体
    plt.rcParams["font.sans-serif"] = fonts
    # 设置坐标轴负号显示（防止负号显示为方块）
    plt.rcParams["axes.unicode_minus"] = False
    # 设置数学文本的默认字体
    plt.rcParams["mathtext.default"] = "regular"

    # 抑制matplotlib字体相关的警告信息，避免控制台输出过多警告
    warnings.filterwarnings("ignore", category=UserWarning, module="matplotlib")


# 程序开始时就初始化字体设置，确保所有图表都能正确显示中文
setup_chinese_font()


def load_config(config_file="config.ini"):
    """加载配置文件，读取算法参数和实验设置"""
    # 检查配置文件是否存在
    if not os.path.exists(config_file):
        print(f"错误：配置文件 {config_file} 不存在！")
        exit(1)  # 退出程序

    # 创建配置文件解析器对象
    config = configparser.ConfigParser()
    try:
        # 尝试读取配置文件，使用UTF-8编码
        config.read(config_file, encoding="utf-8")
    except Exception as e:
        print(f"错误：无法读取配置文件: {e}")
        exit(1)  # 如果读取失败，退出程序

    # 检查配置文件中是否包含所有必需的部分
    required_sections = ["DEFAULT", "EXPERIMENTS", "OUTPUT"]
    for section in required_sections:
        if section not in config:
            print(f"错误：配置文件缺少[{section}]部分！")
            exit(1)  # 如果缺少必需部分，退出程序

    # 解析基本算法参数
    params = {}  # 创建空字典存储参数
    try:
        # 读取模拟退火算法的基本参数
        params["T0"] = float(config.get("DEFAULT", "T0"))  # 初始温度
        params["Tn"] = float(config.get("DEFAULT", "Tn"))  # 终止温度
        params["dT"] = float(config.get("DEFAULT", "dT"))  # 降温系数
        params["LOOPT"] = int(config.get("DEFAULT", "LOOPT"))  # 内循环次数
    except Exception as e:
        print(f"错误：基本参数解析失败: {e}")
        exit(1)  # 如果参数解析失败，退出程序    # 解析实验参数（用于参数敏感性分析）
    experiments = {}  # 创建空字典存储实验参数
    for key in config["EXPERIMENTS"]:  # 遍历EXPERIMENTS部分的所有键
        if key.endswith("_values"):  # 只处理以"_values"结尾的键
            # 获取参数名（去掉"_values"后缀并转为大写）
            param_name = key.replace("_values", "").upper()
            # 读取参数值字符串
            values_str = config.get("EXPERIMENTS", key)
            try:
                # 根据参数类型解析数值
                if param_name in ["T0", "TN", "DT"]:  # 浮点数参数
                    experiments[param_name] = [
                        float(x.strip()) for x in values_str.split(",")
                    ]
                else:  # 整数参数
                    experiments[param_name] = [
                        int(x.strip()) for x in values_str.split(",")
                    ]
            except ValueError as e:
                print(f"错误：实验参数 {param_name} 解析失败: {e}")
                exit(1)  # 如果参数解析失败，退出程序

    # 解析输出设置（控制结果保存和图片生成）
    try:
        output_config = {
            # 是否保存图片文件
            "save_images": config.getboolean("OUTPUT", "save_images"),
            # 是否保存结果文件
            "save_results": config.getboolean("OUTPUT", "save_results"),
            # 输出目录路径
            "output_dir": config.get("OUTPUT", "output_dir"),
            # 图片格式（如jpg、png等）
            "image_format": config.get("OUTPUT", "image_format"),
            # 图片分辨率（DPI）
            "image_dpi": config.getint("OUTPUT", "image_dpi"),
        }
    except Exception as e:
        print(f"错误：输出配置解析失败: {e}")
        exit(1)  # 如果配置解析失败，退出程序

    # 返回三个配置对象：基本参数、实验参数、输出配置
    return params, experiments, output_config


def parse_instances_file(filename):
    """解析包含多个CVRP实例的文件"""
    # 打开文件并读取所有内容
    with open(filename, "r", encoding="utf-8") as f:
        content = f.read()  # 读取整个文件内容到字符串

    # 按实例分割文件内容
    instances = []  # 创建空列表存储所有实例
    # 使用正则表达式匹配实例模式：
    # - instance (\d+)：匹配"instance"后跟数字
    # - (.*?)：非贪婪匹配实例内容
    # - (?=\+{20,}|\Z)：前瞻匹配20个以上加号或文件结尾
    instance_pattern = r"instance (\d+)\n(.*?)(?=\+{20,}|\Z)"
    matches = re.findall(instance_pattern, content, re.DOTALL)

    # 处理每个匹配到的实例
    for instance_id, instance_text in matches:
        instance_text = instance_text.strip()  # 去除前后空白字符
        if instance_text:  # 如果实例内容不为空
            instances.append({"id": int(instance_id), "data": instance_text})

    return instances  # 返回实例列表


def ensure_output_directory(output_dir):
    """确保输出目录存在，如果不存在则创建"""
    if not os.path.exists(output_dir):  # 检查目录是否存在
        os.makedirs(output_dir)  # 创建目录（包括所有父目录）
        print(f"创建输出目录: {output_dir}")


def save_results_to_file(results, instance_id, output_dir, timestamp):
    """保存实验结果到文本文件"""
    # 构造文件名：实例ID_结果类型_时间戳.txt
    filename = os.path.join(
        output_dir, f"instance_{instance_id}_results_{timestamp}.txt"
    )

    # 打开文件并写入结果
    with open(filename, "w", encoding="utf-8") as f:
        # 写入文件头部信息
        f.write(f"CVRP Instance {instance_id} 实验结果\n")
        f.write(f"生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
        f.write("=" * 60 + "\n\n")  # 分隔线

        # 遍历每个参数的实验结果
        for param_name, param_results in results.items():
            f.write(f"{param_name} 参数实验结果:\n")
            f.write("-" * 40 + "\n")  # 子分隔线

            # 写入每个参数值的结果
            for result in param_results:
                f.write(f"参数值: {result['param_value']}\n")
                f.write(f"成本: {result['mean_cost']:.2f}\n")
                f.write(f"时间: {result['mean_time']:.2f}s\n\n")

            # 找到最佳参数并写入
            best_result = min(param_results, key=lambda x: x["mean_cost"])
            f.write(f"最佳参数值: {best_result['param_value']}\n")
            f.write(f"最佳成本: {best_result['mean_cost']:.2f}\n")
            f.write("\n" + "=" * 60 + "\n\n")

    print(f"结果已保存到: {filename}")
    return filename  # 返回保存的文件名


class Customer:
    """客户节点类 - 表示CVRP问题中的一个客户点或仓库"""

    def __init__(self, id: int, x: float, y: float, demand: int):
        """
        初始化客户节点
        参数:
            id: 客户编号
            x: x坐标
            y: y坐标
            demand: 需求量（仓库的需求量为0）
        """
        self.id = id  # 客户编号
        self.x = x  # x坐标
        self.y = y  # y坐标
        self.demand = demand  # 需求量

    def distance_to(self, other) -> float:
        """
        计算到另一个节点的欧氏距离
        参数:
            other: 另一个Customer对象
        返回:
            两点间的欧氏距离（向下取整）
        """
        # 使用欧氏距离公式：sqrt((x1-x2)^2 + (y1-y2)^2)
        return round(math.sqrt((self.x - other.x) ** 2 + (self.y - other.y) ** 2))


class Route:
    """路径类 - 表示一辆车的配送路径"""

    def __init__(self, depot: Customer):
        """
        初始化路径
        参数:
            depot: 仓库节点
        """
        self.depot = depot  # 仓库节点（起点和终点）
        self.customers = []  # 客户列表（不包含仓库）
        self.total_demand = 0  # 路径总需求量
        self.total_distance = 0  # 路径总距离

    def add_customer(self, customer: Customer):
        """
        添加客户到路径末尾
        参数:
            customer: 要添加的客户节点
        """
        self.customers.append(customer)  # 将客户添加到列表末尾
        self.total_demand += customer.demand  # 更新总需求量
        self._calculate_distance()  # 重新计算路径距离

    def remove_customer(self, customer_id: int):
        """
        从路径中移除指定客户
        参数:
            customer_id: 要移除的客户编号
        """
        # 遍历客户列表寻找要移除的客户
        for i, customer in enumerate(self.customers):
            if customer.id == customer_id:  # 找到匹配的客户
                self.total_demand -= customer.demand  # 减少总需求量
                self.customers.pop(i)  # 从列表中移除客户
                self._calculate_distance()  # 重新计算路径距离
                break  # 找到后立即退出循环

    def _calculate_distance(self):
        """重新计算路径总距离（私有方法）"""
        if not self.customers:  # 如果没有客户
            self.total_distance = 0  # 距离为0
            return

        # 计算仓库到第一个客户的距离
        distance = self.depot.distance_to(self.customers[0])

        # 计算客户之间的距离
        for i in range(len(self.customers) - 1):
            distance += self.customers[i].distance_to(self.customers[i + 1])

        # 计算最后一个客户回到仓库的距离
        distance += self.customers[-1].distance_to(self.depot)

        self.total_distance = distance  # 更新总距离

    def is_feasible(self, capacity: int) -> bool:
        """
        检查路径是否满足容量约束
        参数:
            capacity: 车辆容量
        返回:
            True表示可行，False表示不可行
        """
        return self.total_demand <= capacity


class Solution:
    """解类 - 表示CVRP问题的一个完整解（所有车辆的路径组合）"""

    def __init__(self, depot: Customer, capacity: int):
        """
        初始化解
        参数:
            depot: 仓库节点
            capacity: 车辆容量
        """
        self.depot = depot  # 仓库节点
        self.capacity = capacity  # 车辆容量
        self.routes = []  # 路径列表（每个路径代表一辆车）
        self.total_distance = 0  # 所有路径的总距离

    def add_route(self, route: Route):
        """
        添加一条路径到解中
        参数:
            route: 要添加的路径对象
        """
        self.routes.append(route)  # 将路径添加到列表中
        self.total_distance += route.total_distance  # 累加总距离

    def calculate_total_distance(self):
        """重新计算所有路径的总距离"""
        # 遍历所有路径，累加每条路径的距离
        self.total_distance = sum(route.total_distance for route in self.routes)
        return self.total_distance

    def is_feasible(self) -> bool:
        """
        检查解是否可行（所有路径都满足容量约束）
        返回:
            True表示可行，False表示不可行
        """
        # 检查每条路径是否都满足容量约束
        return all(route.is_feasible(self.capacity) for route in self.routes)

    def copy(self):
        """
        深拷贝解对象（创建一个完全独立的副本）
        返回:
            新的Solution对象
        """
        new_solution = Solution(self.depot, self.capacity)  # 创建新解对象

        # 拷贝每条路径
        for route in self.routes:
            new_route = Route(self.depot)  # 创建新路径
            new_route.customers = route.customers.copy()  # 拷贝客户列表
            new_route.total_demand = route.total_demand  # 拷贝总需求量
            new_route.total_distance = route.total_distance  # 拷贝总距离
            new_solution.routes.append(new_route)  # 添加到新解中

        new_solution.total_distance = self.total_distance  # 拷贝总距离
        return new_solution


class CVRPInstance:
    """CVRP实例类 - 存储一个CVRP问题的所有数据"""

    def __init__(self):
        """初始化CVRP实例"""
        self.customers = []  # 客户列表（包含仓库，索引0为仓库）
        self.depot = None  # 仓库节点，初始化为None，稍后会设置为Customer对象
        self.capacity = 0  # 车辆容量
        self.num_vehicles = 0  # 车辆数量

    def load_from_text(self, text: str):
        """
        从文本数据加载CVRP实例
        参数:
            text: 包含实例数据的文本字符串
        """
        lines = text.strip().split("\n")  # 按行分割文本

        # 解析第一行：获取节点数和车辆数
        first_line = lines[0].split()  # 分割第一行
        self.num_vehicles = int(first_line[1])  # 车辆数量

        # 解析第二行：获取车辆容量
        capacity_line = lines[1]
        self.capacity = int(capacity_line.split(":")[1].strip())  # 提取容量数值

        # 寻找坐标部分和需求部分的起始位置
        coord_start = -1  # 坐标部分开始行号
        demand_start = -1  # 需求部分开始行号
        for i, line in enumerate(lines):
            if "NODE_COORD_SECTION" in line:  # 找到坐标部分标记
                coord_start = i + 1
            elif "DEMAND_SECTION" in line:  # 找到需求部分标记
                demand_start = i + 1
                break

        # 解析坐标数据
        coords = {}  # 字典存储每个节点的坐标
        for i in range(coord_start, demand_start - 1):
            parts = lines[i].split()  # 分割坐标行
            node_id = int(parts[0])  # 节点编号
            x, y = float(parts[1]), float(parts[2])  # x和y坐标
            coords[node_id] = (x, y)  # 存储坐标

        # 解析需求数据
        demands = {}  # 字典存储每个节点的需求量
        for i in range(demand_start, len(lines)):
            if lines[i].strip():  # 跳过空行
                parts = lines[i].split()  # 分割需求行
                node_id = int(parts[0])  # 节点编号
                demand = int(parts[1])  # 需求量
                demands[node_id] = demand  # 存储需求量

        # 创建客户对象
        self.customers = []
        for node_id in sorted(coords.keys()):  # 按节点编号排序
            x, y = coords[node_id]  # 获取坐标
            demand = demands[node_id]  # 获取需求量
            customer = Customer(node_id, x, y, demand)  # 创建客户对象
            self.customers.append(customer)  # 添加到客户列表

        # 设置仓库（第一个节点，编号为1，索引为0）
        self.depot = self.customers[0]


class SimulatedAnnealing:
    """模拟退火算法类 - 实现求解CVRP问题的模拟退火算法"""

    def __init__(self, instance: CVRPInstance):
        """
        初始化模拟退火算法
        参数:
            instance: CVRP实例对象
        """
        self.instance = instance  # 存储CVRP实例
        self.depot = instance.depot  # 仓库节点
        self.customers = instance.customers[1:]  # 除仓库外的所有客户
        self.capacity = instance.capacity  # 车辆容量

    def construct_initial_solution(self) -> Solution:
        """
        构造初始解 - 使用最近邻算法生成初始配送方案
        返回:
            Solution对象，包含初始的配送路径
        """
        solution = Solution(self.depot, self.capacity)  # 创建空解
        unvisited = self.customers.copy()  # 创建未访问客户列表的拷贝

        # 当还有未访问的客户时，继续构造路径
        while unvisited:
            route = Route(self.depot)  # 创建新路径（从仓库开始）
            current_load = 0  # 当前路径的载货量
            current_pos = self.depot  # 当前位置（初始为仓库）

            # 为当前路径添加客户，直到无法再添加
            while unvisited:
                # 寻找最近的可行客户
                best_customer = None  # 最佳客户
                best_distance = float("inf")  # 最短距离（初始为无穷大）

                # 遍历所有未访问的客户
                for customer in unvisited:
                    # 检查容量约束：当前载货量 + 客户需求量 <= 车辆容量
                    if current_load + customer.demand <= self.capacity:
                        distance = current_pos.distance_to(customer)  # 计算距离
                        if distance < best_distance:  # 如果找到更近的客户
                            best_distance = distance
                            best_customer = customer

                # 如果没有找到可行的客户，结束当前路径
                if best_customer is None:
                    break

                # 将最佳客户添加到当前路径
                route.add_customer(best_customer)
                current_load += best_customer.demand  # 更新载货量
                current_pos = best_customer  # 更新当前位置
                unvisited.remove(best_customer)  # 从未访问列表中移除

            # 只有当路径包含客户时才添加到解中
            if route.customers:
                solution.add_route(route)

        return solution  # 返回构造的初始解    def generate_neighbor(self, solution: Solution) -> Solution:
        """
        生成邻域解 - 通过对当前解进行小幅改动产生新解
        参数:
            solution: 当前解
        返回:
            邻域解（新的Solution对象）
        """
        neighbor = solution.copy()  # 创建当前解的副本

        # 随机选择一种邻域操作
        operations = ["relocate", "2opt", "exchange"]  # 三种邻域操作
        operation = random.choice(operations)  # 随机选择一种操作

        # 根据选择的操作类型执行相应的邻域变换
        if operation == "relocate":  # 重定位操作
            self._relocate(neighbor)
        elif operation == "2opt":  # 2-opt操作
            self._two_opt(neighbor)
        elif operation == "exchange":  # 交换操作
            self._exchange(neighbor)

        # 重新计算邻域解的总距离
        neighbor.calculate_total_distance()
        return neighbor

    def _relocate(self, solution: Solution):
        """
        重定位操作：将一个客户从一条路径移到另一条路径
        这是一种路径间的邻域操作
        参数:
            solution: 要修改的解对象
        """
        if len(solution.routes) < 2:  # 如果路径数少于2，无法进行路径间操作
            return

        # 随机选择两条不同的路径
        route1 = random.choice(solution.routes)  # 源路径
        route2 = random.choice([r for r in solution.routes if r != route1])  # 目标路径

        if not route1.customers:  # 如果源路径没有客户，无法移动
            return

        # 从源路径随机选择一个客户
        customer = random.choice(route1.customers)

        # 检查移动后目标路径是否满足容量约束
        if route2.total_demand + customer.demand <= self.capacity:
            # 执行移动操作
            route1.remove_customer(customer.id)  # 从源路径移除客户
            route2.add_customer(customer)  # 添加到目标路径

    def _two_opt(self, solution: Solution):
        """
        2-opt操作：反转路径中两个位置之间的客户访问顺序
        这是一种路径内的邻域操作，可以改善路径的几何结构
        参数:
            solution: 要修改的解对象
        """
        if not solution.routes:  # 如果没有路径，直接返回
            return

        route = random.choice(solution.routes)  # 随机选择一条路径
        if len(route.customers) < 2:  # 如果客户数少于2，无法进行2-opt
            return

        # 随机选择两个位置进行2-opt操作
        i = random.randint(0, len(route.customers) - 1)  # 第一个位置
        j = random.randint(0, len(route.customers) - 1)  # 第二个位置
        if i > j:  # 确保i <= j
            i, j = j, i

        # 反转i到j之间的客户顺序（包含i和j）
        if i != j:
            route.customers[i : j + 1] = reversed(route.customers[i : j + 1])
            route._calculate_distance()  # 重新计算路径距离

    def _exchange(self, solution: Solution):
        """
        交换操作：交换两条不同路径中的客户
        这是一种路径间的邻域操作
        参数:
            solution: 要修改的解对象
        """
        if len(solution.routes) < 2:  # 如果路径数少于2，无法进行交换
            return

        # 随机选择两条不同的路径
        route1 = random.choice(solution.routes)
        route2 = random.choice([r for r in solution.routes if r != route1])

        # 检查两条路径是否都有客户
        if not route1.customers or not route2.customers:
            return

        # 从每条路径随机选择一个客户
        customer1 = random.choice(route1.customers)
        customer2 = random.choice(route2.customers)

        # 计算交换后的载货量
        new_load1 = route1.total_demand - customer1.demand + customer2.demand
        new_load2 = route2.total_demand - customer2.demand + customer1.demand

        # 检查交换后两条路径是否都满足容量约束
        if new_load1 <= self.capacity and new_load2 <= self.capacity:
            # 执行交换操作
            route1.remove_customer(customer1.id)  # 从路径1移除客户1
            route2.remove_customer(customer2.id)  # 从路径2移除客户2
            route1.add_customer(customer2)  # 将客户2添加到路径1
            route2.add_customer(
                customer1
            )  # 将客户1添加到路径2    def accept_solution(self, current_cost: float, new_cost: float, temperature: float) -> bool:
        """
        接受准则 - 决定是否接受新解
        这是模拟退火算法的核心：好解一定接受，差解有概率接受
        参数:
            current_cost: 当前解的成本
            new_cost: 新解的成本
            temperature: 当前温度
        返回:
            True表示接受新解，False表示拒绝
        """
        # 如果新解更好，直接接受
        if new_cost < current_cost:
            return True

        # 如果新解更差，根据温度和成本差异计算接受概率
        if temperature > 0:
            # 使用玻尔兹曼分布计算接受概率
            # 温度越高，接受差解的概率越大
            # 成本差异越小，接受概率越大
            probability = math.exp(-(new_cost - current_cost) / temperature)
            return random.random() < probability  # 根据概率随机决定是否接受

        return False  # 温度为0时，只接受更好的解

    def solve(self, params: Dict) -> Tuple[Solution, float, List]:
        """
        模拟退火主算法 - 求解CVRP问题
        参数:
            params: 算法参数字典，包含T0, Tn, dT, LOOPT
        返回:
            元组(最优解, 最优成本, 收敛历史)
        """
        # 构造初始解作为算法起点
        current_solution = self.construct_initial_solution()
        best_solution = current_solution.copy()  # 记录迄今为止的最优解
        current_cost = current_solution.total_distance  # 当前解成本
        best_cost = current_cost  # 最优解成本

        # 从参数字典中提取算法参数
        temperature = params["T0"]  # 初始温度
        final_temp = params["Tn"]  # 终止温度
        cooling_rate = params["dT"]  # 降温系数（每次温度乘以此值）
        inner_loop = params["LOOPT"]  # 内循环次数（每个温度下的迭代次数）

        # 记录算法收敛过程的历史数据
        convergence_history = []
        iteration = 0  # 迭代计数器

        # 外循环：温度控制循环，当温度降到终止温度以下时停止
        while temperature > final_temp:
            # 内循环：在当前温度下进行多次邻域搜索
            for _ in range(inner_loop):
                # 生成当前解的邻域解
                neighbor = self.generate_neighbor(current_solution)
                neighbor_cost = neighbor.total_distance

                # 使用接受准则决定是否接受邻域解
                if self.accept_solution(current_cost, neighbor_cost, temperature):
                    current_solution = neighbor  # 接受邻域解作为新的当前解
                    current_cost = neighbor_cost

                    # 如果当前解比历史最优解更好，更新最优解
                    if current_cost < best_cost:
                        best_solution = current_solution.copy()
                        best_cost = current_cost

                iteration += 1  # 增加迭代计数

            # 记录当前温度下的算法状态（用于后续分析和可视化）
            convergence_history.append(
                {
                    "iteration": iteration,  # 当前迭代次数
                    "temperature": temperature,  # 当前温度
                    "current_cost": current_cost,  # 当前解成本
                    "best_cost": best_cost,  # 最优解成本
                }
            )

            # 降温：温度乘以降温系数
            temperature *= cooling_rate

        # 返回求解结果：最优解、最优成本、收敛历史
        return best_solution, best_cost, convergence_history


def run_single_experiment(instance: CVRPInstance, params: Dict):
    """
    运行单次参数实验 - 用指定参数求解CVRP实例
    参数:
        instance: CVRP实例对象
        params: 算法参数字典
    返回:
        实验结果字典，包含成本、时间、收敛历史等信息
    """
    print("  运行实验...")
    start_time = time.time()  # 记录开始时间

    # 使用模拟退火算法求解
    solution, cost, history = SimulatedAnnealing(instance).solve(params)

    # 返回实验结果
    return {
        "cost": cost,  # 解的总成本
        "time": time.time() - start_time,  # 运行时间
        "convergence_history": history,  # 收敛历史
        "num_routes": len(solution.routes),  # 使用的车辆数量
    }


def analyze_results(result: Dict, param_name: str, param_value) -> Dict:
    """
    分析实验结果 - 将单次实验结果转换为统计格式
    参数:
        result: 单次实验的结果字典
        param_name: 参数名称
        param_value: 参数值
    返回:
        分析后的结果字典
    """
    return {
        "param_name": param_name,  # 参数名称
        "param_value": param_value,  # 参数值
        "mean_cost": result["cost"],  # 平均成本（单次实验就是本身）
        "best_cost": result["cost"],  # 最佳成本
        "worst_cost": result["cost"],  # 最差成本
        "std_cost": 0.0,  # 成本标准差（单次实验为0）
        "mean_time": result["time"],  # 平均时间
        "success_rate": 1.0,  # 成功率（单次实验为100%）
    }


def save_plot(fig, filename_prefix, instance_id, output_config, suffix=""):
    """
    统一的图片保存函数 - 保存matplotlib图片到文件
    参数:
        fig: matplotlib图形对象
        filename_prefix: 文件名前缀
        instance_id: 实例编号
        output_config: 输出配置字典
        suffix: 文件名后缀（可选）
    """
    # 检查是否需要保存图片
    if output_config and output_config.get("save_images", False):
        # 生成时间戳
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        # 构造完整文件名
        filename = os.path.join(
            output_config["output_dir"],
            f"instance_{instance_id}_{filename_prefix}{suffix}_{timestamp}.{output_config['image_format']}",
        )
        # 保存图片到文件
        plt.savefig(filename, dpi=output_config["image_dpi"], bbox_inches="tight")
        print(f"图片已保存到: {filename}")

    plt.close()  # 关闭图形，释放内存


def visualize_results(all_results: Dict, instance_id=0, output_config=None):
    """
    可视化实验结果 - 生成参数敏感性分析图表
    参数:
        all_results: 所有参数的实验结果字典
        instance_id: 实例编号
        output_config: 输出配置字典
    """
    # 创建2x2的子图布局
    fig, axes = plt.subplots(2, 2, figsize=(15, 12))
    axes = axes.flatten()  # 将2D数组展平为1D数组，便于索引

    # 定义要分析的参数及其显示名称
    param_names = ["T0", "TN", "DT", "LOOPT"]
    param_display_names = {"T0": "T0", "TN": "Tn", "DT": "dT", "LOOPT": "LOOPT"}

    # 为每个参数创建一个子图
    for i, param_name in enumerate(param_names):
        if param_name not in all_results:  # 如果没有该参数的结果，跳过
            continue

        results = all_results[param_name]  # 获取该参数的实验结果
        param_values = [r["param_value"] for r in results]  # 参数值列表
        costs = [r["mean_cost"] for r in results]  # 对应的成本列表
        display_name = param_display_names[param_name]  # 显示名称

        # 绘制线图：参数值 vs 成本
        axes[i].plot(param_values, costs, "o-", linewidth=2, markersize=8)
        axes[i].set_xlabel(display_name)  # 设置x轴标签
        axes[i].set_ylabel("总距离")  # 设置y轴标签
        axes[i].set_title(f"{display_name}对解质量的影响")  # 设置子图标题
        axes[i].grid(True, alpha=0.3)  # 添加网格线

        # 对Tn参数使用对数刻度和自定义标签（因为Tn值通常很小）
        if param_name == "TN":
            axes[i].set_xscale("log")  # 设置x轴为对数刻度
            axes[i].set_xticks(param_values)  # 设置刻度位置
            tick_labels = []  # 自定义刻度标签
            for x in param_values:
                if x >= 0.1:  # 大于等于0.1的用小数表示
                    tick_labels.append(f"{x:.1f}")
                else:  # 小于0.1的用科学计数法
                    # 计算指数和尾数
                    exponent = int(math.log10(x))
                    mantissa = x / (10**exponent)
                    if mantissa == 1.0:  # 如果尾数为1，简化表示
                        tick_labels.append(f"1e{exponent}")
                    else:
                        tick_labels.append(f"{mantissa:.1f}e{exponent}")
            axes[i].set_xticklabels(tick_labels)  # 设置自定义标签

    # 设置整个图形的标题
    fig.suptitle(f"Instance {instance_id} 参数敏感性分析", fontsize=16, y=0.98)
    plt.tight_layout()  # 自动调整子图布局
    save_plot(fig, "sensitivity", instance_id, output_config)  # 保存图片


def visualize_baseline_results(
    solution: Solution, convergence_history: List, instance_id: int, output_config=None
):
    """
    可视化基准参数运行结果，分别保存收敛图和路径图
    参数:
        solution: 最优解对象
        convergence_history: 算法收敛历史数据
        instance_id: 实例编号
        output_config: 输出配置字典
    """
    # 定义用于不同路径的颜色列表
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
    ]

    # === 创建收敛历史图 ===
    fig1, ax1 = plt.subplots(1, 1, figsize=(10, 6))

    # 从收敛历史中提取数据
    iterations = [h["iteration"] for h in convergence_history]  # 迭代次数
    best_costs = [h["best_cost"] for h in convergence_history]  # 最优成本历程
    current_costs = [h["current_cost"] for h in convergence_history]  # 当前成本历程

    # 绘制收敛曲线
    ax1.plot(iterations, best_costs, "b-", label="最优成本", linewidth=2)
    ax1.plot(iterations, current_costs, "r-", alpha=0.7, label="当前成本", linewidth=1)
    ax1.set_xlabel("迭代次数")  # x轴标签
    ax1.set_ylabel("总距离")  # y轴标签
    ax1.set_title(f"Instance {instance_id} 算法收敛过程")  # 图标题
    ax1.legend()  # 显示图例
    ax1.grid(True, alpha=0.3)  # 添加网格线
    plt.tight_layout()  # 调整布局
    save_plot(fig1, "convergence", instance_id, output_config)  # 保存收敛图

    # === 创建路径可视化图 ===
    fig2, ax2 = plt.subplots(1, 1, figsize=(10, 8))

    # 绘制仓库位置（用黑色方块表示）
    ax2.scatter(
        solution.depot.x,
        solution.depot.y,  # 仓库坐标
        c="black",
        s=200,
        marker="s",  # 黑色，大小200，方形
        label="仓库",
        zorder=5,  # 标签和层级
    )

    # 为每条路径绘制客户点和路径线
    for i, route in enumerate(solution.routes):
        if route.customers:  # 只处理非空路径
            color = colors[i % len(colors)]  # 循环使用颜色

            # 提取该路径所有客户的坐标
            xs = [c.x for c in route.customers]
            ys = [c.y for c in route.customers]

            # 绘制客户点
            ax2.scatter(xs, ys, c=color, s=100, alpha=0.7, label=f"路径{i + 1}")

            # 绘制完整路径：仓库 -> 客户们 -> 仓库
            all_x = [solution.depot.x] + xs + [solution.depot.x]  # 完整x坐标序列
            all_y = [solution.depot.y] + ys + [solution.depot.y]  # 完整y坐标序列
            ax2.plot(all_x, all_y, c=color, linewidth=2, alpha=0.7)  # 绘制路径线

    # 设置图形属性
    ax2.set_xlabel("X坐标")  # x轴标签
    ax2.set_ylabel("Y坐标")  # y轴标签
    ax2.set_title(
        f"Instance {instance_id} 路径规划结果 (总距离: {solution.total_distance:.2f})"
    )  # 图标题，包含总距离
    ax2.legend()  # 显示图例
    ax2.grid(True, alpha=0.3)  # 添加网格线
    ax2.set_aspect("equal", adjustable="box")  # 设置坐标轴比例相等
    plt.tight_layout()  # 调整布局
    save_plot(fig2, "routes", instance_id, output_config)  # 保存路径图


def save_baseline_results_to_file(
    solution: Solution,
    cost: float,
    runtime: float,
    params: Dict,
    instance_id: int,
    output_dir: str,
    timestamp: str,
):
    """
    保存基准参数测试结果到文件
    参数:
        solution: 最优解对象
        cost: 解的总成本
        runtime: 算法运行时间
        params: 算法参数字典
        instance_id: 实例编号
        output_dir: 输出目录
        timestamp: 时间戳字符串
    返回:
        保存的文件名
    """
    # 构造文件名
    filename = os.path.join(
        output_dir, f"instance_{instance_id}_baseline_{timestamp}.txt"
    )

    # 写入结果到文件
    with open(filename, "w", encoding="utf-8") as f:
        # === 文件头部信息 ===
        f.write(f"CVRP Instance {instance_id} 基准参数测试结果\n")
        f.write(f"生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
        f.write("=" * 60 + "\n\n")

        # === 基准参数配置 ===
        f.write("基准参数配置:\n")
        f.write("-" * 30 + "\n")
        f.write(f"初始温度 (T0): {params['T0']}\n")
        f.write(f"终止温度 (Tn): {params['Tn']}\n")
        f.write(f"降温系数 (dT): {params['dT']}\n")
        f.write(f"内循环次数 (LOOPT): {params['LOOPT']}\n\n")

        # === 求解结果概览 ===
        f.write("求解结果:\n")
        f.write("-" * 30 + "\n")
        f.write(f"总距离: {cost:.2f}\n")  # 总配送距离
        f.write(f"使用车辆数: {len(solution.routes)}\n")  # 使用的车辆数量
        f.write(f"运行时间: {runtime:.2f}秒\n")  # 算法运行时间
        f.write(f"车辆容量: {solution.capacity}\n\n")  # 车辆容量限制

        # === 详细路径信息 ===
        f.write("详细路径信息:\n")
        f.write("-" * 30 + "\n")
        total_demand = 0  # 总需求量统计

        # 遍历每条路径
        for i, route in enumerate(solution.routes):
            f.write(f"路径 {i + 1}:\n")
            if route.customers:  # 如果路径有客户
                # 构造访问顺序字符串
                customer_ids = [str(c.id) for c in route.customers]
                f.write(
                    f"  访问顺序: 仓库({solution.depot.id}) -> {' -> '.join(customer_ids)} -> 仓库({solution.depot.id})\n"
                )
                f.write(f"  路径距离: {route.total_distance:.2f}\n")
                f.write(f"  载货量: {route.total_demand}/{solution.capacity}\n")
                f.write(f"  容量利用率: {route.total_demand / solution.capacity:.2%}\n")

                # 客户详细信息
                f.write("  客户详情:\n")
                for customer in route.customers:
                    f.write(
                        f"    客户{customer.id}: 坐标({customer.x:.1f}, {customer.y:.1f}), 需求量{customer.demand}\n"
                    )
                total_demand += route.total_demand  # 累加总需求量
            else:
                f.write("  空路径\n")
            f.write("\n")

        # === 统计信息 ===
        f.write("统计信息:\n")
        f.write("-" * 30 + "\n")
        f.write(f"总需求量: {total_demand}\n")
        if len(solution.routes) > 0:
            f.write(f"平均每车载货量: {total_demand / len(solution.routes):.2f}\n")
            f.write(f"平均每车距离: {cost / len(solution.routes):.2f}\n")
            f.write(
                f"车辆平均利用率: {total_demand / (len(solution.routes) * solution.capacity):.2%}\n"
            )
        else:
            f.write("无有效路径\n")

        # === 解的可行性验证 ===
        f.write(f"\n解的可行性验证: {'可行' if solution.is_feasible() else '不可行'}\n")

    print(f"基准参数测试结果已保存到: {filename}")
    return filename


# ========== 主程序入口 ==========
if __name__ == "__main__":
    # === 第1步：加载配置文件 ===
    print("正在加载配置文件...")
    params, experiments, output_config = load_config("config.ini")  # 读取配置
    print("配置文件加载成功!")

    # === 第2步：确保输出目录存在 ===
    ensure_output_directory(output_config["output_dir"])

    # === 第3步：读取CVRP实例文件 ===
    instances_file = "CVRP-test-5.txt"  # 实例文件名
    print(f"\n正在读取实例文件: {instances_file}")

    # 检查文件是否存在
    if not os.path.exists(instances_file):
        print(f"错误：实例文件 {instances_file} 不存在！")
        exit(1)

    # 解析实例文件
    instances = parse_instances_file(instances_file)
    if not instances:  # 如果没有找到实例
        print("错误：实例文件中未找到有效的实例数据！")
        exit(1)

    print(f"成功读取 {len(instances)} 个实例")

    # === 第4步：运行实验 ===
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")  # 生成时间戳

    # 遍历每个CVRP实例
    for instance_data in instances:
        instance_id = instance_data["id"]  # 实例编号
        print(f"\n{'=' * 60}")
        print(f"正在处理 Instance {instance_id}")
        print(f"{'=' * 60}")

        # === 第4.1步：加载实例数据 ===
        instance = CVRPInstance()  # 创建实例对象
        instance.load_from_text(instance_data["data"])  # 从文本加载数据

        print(f"客户数量: {len(instance.customers) - 1}")  # 减1是因为包含仓库
        print(f"车辆容量: {instance.capacity}")

        # === 第4.2步：基准参数测试 ===
        print("\n=== 基准参数测试 ===")
        start_time = time.time()  # 记录开始时间

        # 使用基准参数运行模拟退火算法
        solution, cost, history = SimulatedAnnealing(instance).solve(params.copy())
        runtime = time.time() - start_time  # 计算运行时间

        print(f"基准解成本: {cost:.2f}, 使用车辆数: {len(solution.routes)}")

        # 保存基准结果到文件
        if output_config.get("save_results", False):
            save_baseline_results_to_file(
                solution,
                cost,
                runtime,
                params,
                instance_id,
                output_config["output_dir"],
                timestamp,
            )

        # 可视化基准结果（生成收敛图和路径图）
        visualize_baseline_results(solution, history, instance_id, output_config)

        # === 第4.3步：参数敏感性实验 ===
        print(f"\n=== Instance {instance_id} 参数敏感性实验 ===")
        all_results = {}  # 存储所有参数的实验结果

        # 遍历每个要测试的参数
        for param_name, param_values in experiments.items():
            print(f"\n--- 实验参数: {param_name} ---")
            param_results = []  # 存储当前参数的所有结果

            # 测试当前参数的每个值
            for param_value in param_values:
                print(f"测试 {param_name} = {param_value}")

                # 创建当前参数配置（复制基准参数并修改当前参数）
                current_params = params.copy()
                current_params[param_name] = param_value

                # 运行单次实验
                result = run_single_experiment(instance, current_params)
                # 分析结果
                analysis = analyze_results(result, param_name, param_value)
                param_results.append(analysis)

                print(f"  成本: {analysis['mean_cost']:.2f}")

            all_results[param_name] = param_results  # 保存当前参数的所有结果

        # === 第4.4步：输出实验总结 ===
        print(f"\n=== Instance {instance_id} 实验结果总结 ===")
        for param_name, results in all_results.items():
            # 找到每个参数的最佳值
            best_result = min(results, key=lambda x: x["mean_cost"])
            print(
                f"{param_name} 最佳参数值: {best_result['param_value']} "
                f"(成本: {best_result['mean_cost']:.2f})"
            )

        # === 第4.5步：保存结果 ===
        if output_config.get("save_results", False):
            save_results_to_file(
                all_results, instance_id, output_config["output_dir"], timestamp
            )

        # === 第4.6步：可视化结果 ===
        visualize_results(all_results, instance_id, output_config)

    # === 第5步：程序完成 ===
    print(f"\n{'=' * 60}")
    print("所有实验完成!")
    print(f"结果保存在目录: {output_config['output_dir']}")
    print(f"{'=' * 60}")
