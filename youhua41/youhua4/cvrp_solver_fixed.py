import math
import random
import matplotlib.pyplot as plt
from typing import List, Dict, Tuple
import time
import configparser
import os
import re
from datetime import datetime


# 设置matplotlib中文字体
def setup_chinese_font():
    """设置matplotlib中文字体，避免中文乱码"""
    import warnings

    # 常见中文字体，按优先级排序
    fonts = ["SimHei", "Microsoft YaHei", "Microsoft JhengHei", "PingFang SC"]

    plt.rcParams["font.sans-serif"] = fonts
    plt.rcParams["axes.unicode_minus"] = False
    plt.rcParams["mathtext.default"] = "regular"

    # 抑制字体警告
    warnings.filterwarnings("ignore", category=UserWarning, module="matplotlib")


# 初始化字体设置
setup_chinese_font()


def load_config(config_file="config.ini"):
    """加载配置文件"""
    if not os.path.exists(config_file):
        print(f"错误：配置文件 {config_file} 不存在！")
        exit(1)

    config = configparser.ConfigParser()
    try:
        config.read(config_file, encoding="utf-8")
    except Exception as e:
        print(f"错误：无法读取配置文件: {e}")
        exit(1)

    # 检查必需部分
    required_sections = ["DEFAULT", "EXPERIMENTS", "OUTPUT"]
    for section in required_sections:
        if section not in config:
            print(f"错误：配置文件缺少[{section}]部分！")
            exit(1)

    # 解析基本参数
    params = {}
    try:
        params["T0"] = float(config.get("DEFAULT", "T0"))
        params["Tn"] = float(config.get("DEFAULT", "Tn"))
        params["dT"] = float(config.get("DEFAULT", "dT"))
        params["LOOPT"] = int(config.get("DEFAULT", "LOOPT"))
    except Exception as e:
        print(f"错误：基本参数解析失败: {e}")
        exit(1)

    # 解析实验参数
    experiments = {}
    for key in config["EXPERIMENTS"]:
        if key.endswith("_values"):
            param_name = key.replace("_values", "").upper()
            values_str = config.get("EXPERIMENTS", key)
            try:
                if param_name in ["T0", "TN", "DT"]:
                    experiments[param_name] = [
                        float(x.strip()) for x in values_str.split(",")
                    ]
                else:
                    experiments[param_name] = [
                        int(x.strip()) for x in values_str.split(",")
                    ]
            except ValueError as e:
                print(f"错误：实验参数 {param_name} 解析失败: {e}")
                exit(1)

    # 解析输出设置
    try:
        output_config = {
            "save_images": config.getboolean("OUTPUT", "save_images"),
            "save_results": config.getboolean("OUTPUT", "save_results"),
            "output_dir": config.get("OUTPUT", "output_dir"),
            "image_format": config.get("OUTPUT", "image_format"),
            "image_dpi": config.getint("OUTPUT", "image_dpi"),
        }
    except Exception as e:
        print(f"错误：输出配置解析失败: {e}")
        exit(1)

    return params, experiments, output_config


def parse_instances_file(filename):
    """解析包含多个实例的文件"""
    with open(filename, "r", encoding="utf-8") as f:
        content = f.read()

    # 按实例分割
    instances = []
    instance_pattern = r"instance (\d+)\n(.*?)(?=\+{20,}|\Z)"
    matches = re.findall(instance_pattern, content, re.DOTALL)

    for instance_id, instance_text in matches:
        instance_text = instance_text.strip()
        if instance_text:
            instances.append({"id": int(instance_id), "data": instance_text})

    return instances


def ensure_output_directory(output_dir):
    """确保输出目录存在"""
    if not os.path.exists(output_dir):
        os.makedirs(output_dir)
        print(f"创建输出目录: {output_dir}")


def save_results_to_file(results, instance_id, output_dir, timestamp):
    """保存实验结果到文件"""
    filename = os.path.join(
        output_dir, f"instance_{instance_id}_results_{timestamp}.txt"
    )

    with open(filename, "w", encoding="utf-8") as f:
        f.write(f"CVRP Instance {instance_id} 实验结果\n")
        f.write(f"生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
        f.write("=" * 60 + "\n\n")

        for param_name, param_results in results.items():
            f.write(f"{param_name} 参数实验结果:\n")
            f.write("-" * 40 + "\n")

            for result in param_results:
                f.write(f"参数值: {result['param_value']}\n")
                f.write(f"成本: {result['mean_cost']:.2f}\n")
                f.write(f"时间: {result['mean_time']:.2f}s\n\n")

            # 最佳参数
            best_result = min(param_results, key=lambda x: x["mean_cost"])
            f.write(f"最佳参数值: {best_result['param_value']}\n")
            f.write(f"最佳成本: {best_result['mean_cost']:.2f}\n")
            f.write("\n" + "=" * 60 + "\n\n")

    print(f"结果已保存到: {filename}")
    return filename


class Customer:
    """客户节点类"""

    def __init__(self, id: int, x: float, y: float, demand: int):
        self.id = id
        self.x = x
        self.y = y
        self.demand = demand

    def distance_to(self, other) -> float:
        """计算到另一个节点的欧氏距离"""
        return round(math.sqrt((self.x - other.x) ** 2 + (self.y - other.y) ** 2))


class Route:
    """路径类"""

    def __init__(self, depot: Customer):
        self.depot = depot
        self.customers = []  # 不包含depot
        self.total_demand = 0
        self.total_distance = 0

    def add_customer(self, customer: Customer):
        """添加客户到路径"""
        self.customers.append(customer)
        self.total_demand += customer.demand
        self._calculate_distance()

    def remove_customer(self, customer_id: int):
        """从路径中移除客户"""
        for i, customer in enumerate(self.customers):
            if customer.id == customer_id:
                self.total_demand -= customer.demand
                self.customers.pop(i)
                self._calculate_distance()
                break

    def _calculate_distance(self):
        """重新计算路径总距离"""
        if not self.customers:
            self.total_distance = 0
            return

        # depot -> 第一个客户
        distance = self.depot.distance_to(self.customers[0])

        # 客户之间的距离
        for i in range(len(self.customers) - 1):
            distance += self.customers[i].distance_to(self.customers[i + 1])

        # 最后一个客户 -> depot
        distance += self.customers[-1].distance_to(self.depot)

        self.total_distance = distance

    def is_feasible(self, capacity: int) -> bool:
        """检查路径是否满足容量约束"""
        return self.total_demand <= capacity


class Solution:
    """解类"""

    def __init__(self, depot: Customer, capacity: int):
        self.depot = depot
        self.capacity = capacity
        self.routes = []
        self.total_distance = 0

    def add_route(self, route: Route):
        """添加路径"""
        self.routes.append(route)
        self.total_distance += route.total_distance

    def calculate_total_distance(self):
        """重新计算总距离"""
        self.total_distance = sum(route.total_distance for route in self.routes)
        return self.total_distance

    def is_feasible(self) -> bool:
        """检查解是否可行"""
        return all(route.is_feasible(self.capacity) for route in self.routes)

    def copy(self):
        """深拷贝解"""
        new_solution = Solution(self.depot, self.capacity)
        for route in self.routes:
            new_route = Route(self.depot)
            new_route.customers = route.customers.copy()
            new_route.total_demand = route.total_demand
            new_route.total_distance = route.total_distance
            new_solution.routes.append(new_route)
        new_solution.total_distance = self.total_distance
        return new_solution


class CVRPInstance:
    """CVRP实例类"""

    def __init__(self):
        self.customers = []  # 包含depot(index=0)
        self.depot: Customer = None  # type: ignore
        self.capacity = 0
        self.num_vehicles = 0

    def load_from_text(self, text: str):
        """从文本加载实例数据"""
        lines = text.strip().split("\n")

        # 解析第一行：节点数和车辆数
        first_line = lines[0].split()
        self.num_vehicles = int(first_line[1])

        # 解析容量
        capacity_line = lines[1]
        self.capacity = int(capacity_line.split(":")[1].strip())

        # 找到坐标部分
        coord_start = -1
        demand_start = -1
        for i, line in enumerate(lines):
            if "NODE_COORD_SECTION" in line:
                coord_start = i + 1
            elif "DEMAND_SECTION" in line:
                demand_start = i + 1
                break

        # 解析坐标
        coords = {}
        for i in range(coord_start, demand_start - 1):
            parts = lines[i].split()
            node_id = int(parts[0])
            x, y = float(parts[1]), float(parts[2])
            coords[node_id] = (x, y)

        # 解析需求
        demands = {}
        for i in range(demand_start, len(lines)):
            if lines[i].strip():
                parts = lines[i].split()
                node_id = int(parts[0])
                demand = int(parts[1])
                demands[node_id] = demand

        # 创建客户对象
        self.customers = []
        for node_id in sorted(coords.keys()):
            x, y = coords[node_id]
            demand = demands[node_id]
            customer = Customer(node_id, x, y, demand)
            self.customers.append(customer)

        # depot是第一个节点
        self.depot = self.customers[0]


class SimulatedAnnealing:
    """模拟退火算法类"""

    def __init__(self, instance: CVRPInstance):
        self.instance = instance
        self.depot = instance.depot
        self.customers = instance.customers[1:]  # 除depot外的客户
        self.capacity = instance.capacity

    def construct_initial_solution(self) -> Solution:
        """构造初始解 - 使用最近邻算法"""
        solution = Solution(self.depot, self.capacity)
        unvisited = self.customers.copy()

        while unvisited:
            route = Route(self.depot)
            current_load = 0
            current_pos = self.depot

            while unvisited:
                # 找到最近的可行客户
                best_customer = None
                best_distance = float("inf")

                for customer in unvisited:
                    if current_load + customer.demand <= self.capacity:
                        distance = current_pos.distance_to(customer)
                        if distance < best_distance:
                            best_distance = distance
                            best_customer = customer

                if best_customer is None:
                    break

                # 添加客户到当前路径
                route.add_customer(best_customer)
                current_load += best_customer.demand
                current_pos = best_customer
                unvisited.remove(best_customer)

            if route.customers:  # 只添加非空路径
                solution.add_route(route)

        return solution

    def generate_neighbor(self, solution: Solution) -> Solution:
        """生成邻域解"""
        neighbor = solution.copy()

        # 随机选择邻域操作
        operations = ["relocate", "2opt", "exchange"]
        operation = random.choice(operations)

        if operation == "relocate":
            self._relocate(neighbor)
        elif operation == "2opt":
            self._two_opt(neighbor)
        elif operation == "exchange":
            self._exchange(neighbor)

        neighbor.calculate_total_distance()
        return neighbor

    def _relocate(self, solution: Solution):
        """重定位操作：将客户从一条路径移到另一条路径"""
        if len(solution.routes) < 2:
            return

        # 随机选择源路径和目标路径
        route1 = random.choice(solution.routes)
        route2 = random.choice([r for r in solution.routes if r != route1])

        if not route1.customers:
            return

        # 随机选择一个客户
        customer = random.choice(route1.customers)

        # 检查移动后是否可行
        if route2.total_demand + customer.demand <= self.capacity:
            # 执行移动
            route1.remove_customer(customer.id)
            route2.add_customer(customer)

    def _two_opt(self, solution: Solution):
        """2-opt操作：反转路径中的一段"""
        if not solution.routes:
            return

        route = random.choice(solution.routes)
        if len(route.customers) < 2:
            return

        # 随机选择两个位置
        i = random.randint(0, len(route.customers) - 1)
        j = random.randint(0, len(route.customers) - 1)
        if i > j:
            i, j = j, i

        # 反转i到j之间的客户顺序
        if i != j:
            route.customers[i : j + 1] = reversed(route.customers[i : j + 1])
            route._calculate_distance()

    def _exchange(self, solution: Solution):
        """交换操作：交换两条路径中的客户"""
        if len(solution.routes) < 2:
            return

        route1 = random.choice(solution.routes)
        route2 = random.choice([r for r in solution.routes if r != route1])

        if not route1.customers or not route2.customers:
            return

        customer1 = random.choice(route1.customers)
        customer2 = random.choice(route2.customers)

        # 检查交换后是否可行
        new_load1 = route1.total_demand - customer1.demand + customer2.demand
        new_load2 = route2.total_demand - customer2.demand + customer1.demand

        if new_load1 <= self.capacity and new_load2 <= self.capacity:
            # 执行交换
            route1.remove_customer(customer1.id)
            route2.remove_customer(customer2.id)
            route1.add_customer(customer2)
            route2.add_customer(customer1)

    def accept_solution(
        self, current_cost: float, new_cost: float, temperature: float
    ) -> bool:
        """接受准则"""
        if new_cost < current_cost:
            return True

        if temperature > 0:
            probability = math.exp(-(new_cost - current_cost) / temperature)
            return random.random() < probability

        return False

    def solve(self, params: Dict) -> Tuple[Solution, float, List]:
        """模拟退火主算法"""
        # 构造初始解
        current_solution = self.construct_initial_solution()
        best_solution = current_solution.copy()
        current_cost = current_solution.total_distance
        best_cost = current_cost

        # 算法参数
        temperature = params["T0"]
        final_temp = params["Tn"]
        cooling_rate = params["dT"]
        inner_loop = params["LOOPT"]

        # 记录收敛历史
        convergence_history = []
        iteration = 0

        while temperature > final_temp:
            for _ in range(inner_loop):
                # 生成邻域解
                neighbor = self.generate_neighbor(current_solution)
                neighbor_cost = neighbor.total_distance

                # 接受准则
                if self.accept_solution(current_cost, neighbor_cost, temperature):
                    current_solution = neighbor
                    current_cost = neighbor_cost

                    # 更新最优解
                    if current_cost < best_cost:
                        best_solution = current_solution.copy()
                        best_cost = current_cost

                iteration += 1

            # 记录当前状态
            convergence_history.append(
                {
                    "iteration": iteration,
                    "temperature": temperature,
                    "current_cost": current_cost,
                    "best_cost": best_cost,
                }
            )

            # 降温
            temperature *= cooling_rate

        return best_solution, best_cost, convergence_history


def run_single_experiment(instance: CVRPInstance, params: Dict):
    """运行单次参数实验"""
    print("  运行实验...")
    start_time = time.time()
    solution, cost, history = SimulatedAnnealing(instance).solve(params)

    return {
        "cost": cost,
        "time": time.time() - start_time,
        "convergence_history": history,
        "num_routes": len(solution.routes),
    }


def analyze_results(result: Dict, param_name: str, param_value) -> Dict:
    """分析实验结果"""
    return {
        "param_name": param_name,
        "param_value": param_value,
        "mean_cost": result["cost"],
        "best_cost": result["cost"],
        "worst_cost": result["cost"],
        "std_cost": 0.0,
        "mean_time": result["time"],
        "success_rate": 1.0,
    }


def save_plot(fig, filename_prefix, instance_id, output_config, suffix=""):
    """统一的图片保存函数"""
    if output_config and output_config.get("save_images", False):
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = os.path.join(
            output_config["output_dir"],
            f"instance_{instance_id}_{filename_prefix}{suffix}_{timestamp}.{output_config['image_format']}",
        )
        plt.savefig(filename, dpi=output_config["image_dpi"], bbox_inches="tight")
        print(f"图片已保存到: {filename}")
    plt.close()


def visualize_results(all_results: Dict, instance_id=0, output_config=None):
    """可视化实验结果"""
    fig, axes = plt.subplots(2, 2, figsize=(15, 12))
    axes = axes.flatten()

    param_names = ["T0", "TN", "DT", "LOOPT"]
    param_display_names = {"T0": "T0", "TN": "Tn", "DT": "dT", "LOOPT": "LOOPT"}

    for i, param_name in enumerate(param_names):
        if param_name not in all_results:
            continue

        results = all_results[param_name]
        param_values = [r["param_value"] for r in results]
        costs = [r["mean_cost"] for r in results]
        display_name = param_display_names[param_name]

        axes[i].plot(param_values, costs, "o-", linewidth=2, markersize=8)
        axes[i].set_xlabel(display_name)
        axes[i].set_ylabel("总距离")
        axes[i].set_title(f"{display_name}对解质量的影响")
        axes[i].grid(True, alpha=0.3)  # Tn参数使用对数刻度和自定义标签
        if param_name == "TN":
            axes[i].set_xscale("log")
            axes[i].set_xticks(param_values)
            tick_labels = []
            for x in param_values:
                if x >= 0.1:
                    tick_labels.append(f"{x:.1f}")
                else:
                    # 对于科学计数法，使用更清晰的格式
                    exponent = int(math.log10(x))
                    mantissa = x / (10**exponent)
                    if mantissa == 1.0:
                        tick_labels.append(f"1e{exponent}")
                    else:
                        tick_labels.append(f"{mantissa:.1f}e{exponent}")
            axes[i].set_xticklabels(tick_labels)

    fig.suptitle(f"Instance {instance_id} 参数敏感性分析", fontsize=16, y=0.98)
    plt.tight_layout()
    save_plot(fig, "sensitivity", instance_id, output_config)


def visualize_baseline_results(
    solution: Solution, convergence_history: List, instance_id: int, output_config=None
):
    """可视化基准参数运行结果，分别保存收敛图和路径图"""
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

    # 收敛历史图
    fig1, ax1 = plt.subplots(1, 1, figsize=(10, 6))
    iterations = [h["iteration"] for h in convergence_history]
    best_costs = [h["best_cost"] for h in convergence_history]
    current_costs = [h["current_cost"] for h in convergence_history]

    ax1.plot(iterations, best_costs, "b-", label="最优成本", linewidth=2)
    ax1.plot(iterations, current_costs, "r-", alpha=0.7, label="当前成本", linewidth=1)
    ax1.set_xlabel("迭代次数")
    ax1.set_ylabel("总距离")
    ax1.set_title(f"Instance {instance_id} 算法收敛过程")
    ax1.legend()
    ax1.grid(True, alpha=0.3)
    plt.tight_layout()
    save_plot(fig1, "convergence", instance_id, output_config)

    # 路径可视化图
    fig2, ax2 = plt.subplots(1, 1, figsize=(10, 8))
    ax2.scatter(
        solution.depot.x,
        solution.depot.y,
        c="black",
        s=200,
        marker="s",
        label="仓库",
        zorder=5,
    )

    for i, route in enumerate(solution.routes):
        if route.customers:
            color = colors[i % len(colors)]
            xs = [c.x for c in route.customers]
            ys = [c.y for c in route.customers]
            ax2.scatter(xs, ys, c=color, s=100, alpha=0.7, label=f"路径{i + 1}")

            all_x = [solution.depot.x] + xs + [solution.depot.x]
            all_y = [solution.depot.y] + ys + [solution.depot.y]
            ax2.plot(all_x, all_y, c=color, linewidth=2, alpha=0.7)

    ax2.set_xlabel("X坐标")
    ax2.set_ylabel("Y坐标")
    ax2.set_title(
        f"Instance {instance_id} 路径规划结果 (总距离: {solution.total_distance:.2f})"
    )
    ax2.legend()
    ax2.grid(True, alpha=0.3)
    ax2.set_aspect("equal", adjustable="box")
    plt.tight_layout()
    save_plot(fig2, "routes", instance_id, output_config)


def save_baseline_results_to_file(
    solution: Solution,
    cost: float,
    runtime: float,
    params: Dict,
    instance_id: int,
    output_dir: str,
    timestamp: str,
):
    """保存基准参数测试结果到文件"""
    filename = os.path.join(
        output_dir, f"instance_{instance_id}_baseline_{timestamp}.txt"
    )

    with open(filename, "w", encoding="utf-8") as f:
        f.write(f"CVRP Instance {instance_id} 基准参数测试结果\n")
        f.write(f"生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
        f.write("=" * 60 + "\n\n")

        # 基准参数信息
        f.write("基准参数配置:\n")
        f.write("-" * 30 + "\n")
        f.write(f"初始温度 (T0): {params['T0']}\n")
        f.write(f"终止温度 (Tn): {params['Tn']}\n")
        f.write(f"降温系数 (dT): {params['dT']}\n")
        f.write(f"内循环次数 (LOOPT): {params['LOOPT']}\n\n")

        # 求解结果
        f.write("求解结果:\n")
        f.write("-" * 30 + "\n")
        f.write(f"总距离: {cost:.2f}\n")
        f.write(f"使用车辆数: {len(solution.routes)}\n")
        f.write(f"运行时间: {runtime:.2f}秒\n")
        f.write(f"车辆容量: {solution.capacity}\n\n")

        # 详细路径信息
        f.write("详细路径信息:\n")
        f.write("-" * 30 + "\n")
        total_demand = 0
        for i, route in enumerate(solution.routes):
            f.write(f"路径 {i + 1}:\n")
            if route.customers:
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
                total_demand += route.total_demand
            else:
                f.write("  空路径\n")
            f.write("\n")  # 统计信息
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

        # 验证信息
        f.write(f"\n解的可行性验证: {'可行' if solution.is_feasible() else '不可行'}\n")

    print(f"基准参数测试结果已保存到: {filename}")
    return filename


# 主程序
if __name__ == "__main__":
    # 加载配置
    print("正在加载配置文件...")
    params, experiments, output_config = load_config("config.ini")
    print("配置文件加载成功!")

    # 确保输出目录存在
    ensure_output_directory(output_config["output_dir"])

    # 读取实例文件
    instances_file = "CVRP-test-5.txt"
    print(f"\n正在读取实例文件: {instances_file}")

    if not os.path.exists(instances_file):
        print(f"错误：实例文件 {instances_file} 不存在！")
        exit(1)

    instances = parse_instances_file(instances_file)
    if not instances:
        print("错误：实例文件中未找到有效的实例数据！")
        exit(1)

    print(f"成功读取 {len(instances)} 个实例")

    # 运行实验
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

    for instance_data in instances:
        instance_id = instance_data["id"]
        print(f"\n{'=' * 60}")
        print(f"正在处理 Instance {instance_id}")
        print(f"{'=' * 60}")  # 加载实例
        instance = CVRPInstance()
        instance.load_from_text(instance_data["data"])

        print(f"客户数量: {len(instance.customers) - 1}")
        print(f"车辆容量: {instance.capacity}")

        # 基准参数测试
        print("\n=== 基准参数测试 ===")
        start_time = time.time()
        solution, cost, history = SimulatedAnnealing(instance).solve(params.copy())
        runtime = time.time() - start_time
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

        # 可视化基准结果
        visualize_baseline_results(solution, history, instance_id, output_config)
        print(f"\n=== Instance {instance_id} 参数敏感性实验 ===")
        all_results = {}

        for param_name, param_values in experiments.items():
            print(f"\n--- 实验参数: {param_name} ---")
            param_results = []

            for param_value in param_values:
                print(f"测试 {param_name} = {param_value}")
                current_params = params.copy()
                current_params[param_name] = param_value

                result = run_single_experiment(instance, current_params)
                analysis = analyze_results(result, param_name, param_value)
                param_results.append(analysis)

                print(f"  成本: {analysis['mean_cost']:.2f}")

            all_results[param_name] = param_results

        # 输出实验总结
        print(f"\n=== Instance {instance_id} 实验结果总结 ===")
        for param_name, results in all_results.items():
            best_result = min(results, key=lambda x: x["mean_cost"])
            print(
                f"{param_name} 最佳参数值: {best_result['param_value']} (成本: {best_result['mean_cost']:.2f})"
            )

        # 保存结果
        if output_config.get("save_results", False):
            save_results_to_file(
                all_results, instance_id, output_config["output_dir"], timestamp
            )

        # 可视化结果
        visualize_results(all_results, instance_id, output_config)

    print(f"\n{'=' * 60}")
    print("所有实验完成!")
    print(f"结果保存在目录: {output_config['output_dir']}")
    print(f"{'=' * 60}")
