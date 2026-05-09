#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
车辆路径问题(CVRP)模拟退火算法求解器
Vehicle Routing Problem Solver using Simulated Annealing

作者: [学号-姓名]
日期: 2025年6月
"""

import math
import random
import copy
import sys
from typing import List, Tuple, Dict, Optional


class CVRPInstance:
    """CVRP问题实例类，存储问题的所有输入数据"""
    
    def __init__(self):
        self.num_nodes = 0  # 节点总数（包括depot）
        self.num_vehicles = 0  # 车辆数量
        self.capacity = 0  # 车辆容量
        self.coordinates = {}  # 节点坐标字典 {节点id: (x, y)}
        self.demands = {}  # 节点需求量字典 {节点id: demand}
        self.distances = {}  # 距离矩阵 {(i, j): distance}
        
    def add_node(self, node_id: int, x: float, y: float, demand: int):
        """添加节点信息"""
        self.coordinates[node_id] = (x, y)
        self.demands[node_id] = demand
        
    def calculate_distances(self):
        """计算所有节点对之间的欧氏距离"""
        for i in self.coordinates:
            for j in self.coordinates:
                if i != j:
                    x1, y1 = self.coordinates[i]
                    x2, y2 = self.coordinates[j]
                    # 欧氏距离公式
                    distance = math.sqrt((x1 - x2) ** 2 + (y1 - y2) ** 2)
                    self.distances[(i, j)] = distance
                else:
                    self.distances[(i, j)] = 0.0


class CVRPSolution:
    """CVRP解类，表示一个完整的车辆路径方案"""
    
    def __init__(self, instance: CVRPInstance):
        self.instance = instance
        self.routes = []  # 路径列表，每个路径是节点序列
        self.total_distance = 0.0
        
    def add_route(self, route: List[int]):
        """添加一条路径（不包括起点和终点depot）"""
        self.routes.append(route)
        
    def calculate_total_distance(self) -> float:
        """计算解的总距离"""
        total = 0.0
        for route in self.routes:
            route_distance = 0.0
            if len(route) > 0:
                # 从depot到第一个客户
                route_distance += self.instance.distances[(1, route[0])]
                # 客户之间的距离
                for i in range(len(route) - 1):
                    route_distance += self.instance.distances[(route[i], route[i + 1])]
                # 最后一个客户回到depot
                route_distance += self.instance.distances[(route[-1], 1)]
            total += route_distance
        self.total_distance = total
        return total
        
    def is_feasible(self) -> bool:
        """检查解是否可行（满足容量约束和访问约束）"""
        # 检查每条路径的容量约束
        for route in self.routes:
            total_demand = sum(self.instance.demands[node] for node in route)
            if total_demand > self.instance.capacity:
                return False
                
        # 检查所有客户是否被访问且只访问一次
        visited_customers = set()
        for route in self.routes:
            for node in route:
                if node in visited_customers or node == 1:  # depot不应在路径中
                    return False
                visited_customers.add(node)
                
        # 检查是否所有客户都被访问
        all_customers = set(range(2, self.instance.num_nodes + 1))
        return visited_customers == all_customers
        
    def get_route_distance(self, route: List[int]) -> float:
        """计算单条路径的距离"""
        if not route:
            return 0.0
        distance = self.instance.distances[(1, route[0])]
        for i in range(len(route) - 1):
            distance += self.instance.distances[(route[i], route[i + 1])]
        distance += self.instance.distances[(route[-1], 1)]
        return distance
        
    def copy(self):
        """创建解的深拷贝"""
        new_solution = CVRPSolution(self.instance)
        new_solution.routes = [route[:] for route in self.routes]
        new_solution.total_distance = self.total_distance
        return new_solution


class CVRPSolver:
    """CVRP模拟退火求解器"""
    
    def __init__(self, instance: CVRPInstance):
        self.instance = instance
        self.best_solution = None
        self.current_solution = None
        
    def generate_initial_solution(self) -> CVRPSolution:
        """使用最近邻贪心算法生成初始解"""
        solution = CVRPSolution(self.instance)
        unvisited = set(range(2, self.instance.num_nodes + 1))  # 除了depot外的所有客户
        
        while unvisited:
            current_route = []
            current_capacity = 0
            current_node = 1  # 从depot开始
            
            while True:
                # 寻找最近的可行客户
                nearest_node = None
                min_distance = float('inf')
                
                for node in unvisited:
                    node_demand = self.instance.demands[node]
                    if current_capacity + node_demand <= self.instance.capacity:
                        distance = self.instance.distances[(current_node, node)]
                        if distance < min_distance:
                            min_distance = distance
                            nearest_node = node
                            
                if nearest_node is None:
                    break  # 没有可行的客户，结束当前路径
                    
                # 添加最近的客户到当前路径
                current_route.append(nearest_node)
                current_capacity += self.instance.demands[nearest_node]
                current_node = nearest_node
                unvisited.remove(nearest_node)
                
            if current_route:
                solution.add_route(current_route)
                
        solution.calculate_total_distance()
        return solution
        
    def two_opt(self, route: List[int]) -> List[int]:
        """在单条路径上执行2-opt优化"""
        if len(route) < 4:
            return route
            
        best_route = route[:]
        best_distance = self.current_solution.get_route_distance(route)
        
        for i in range(len(route) - 1):
            for j in range(i + 2, len(route)):
                # 创建新路径：逆转i+1到j之间的段
                new_route = route[:i+1] + route[i+1:j+1][::-1] + route[j+1:]
                new_distance = self.current_solution.get_route_distance(new_route)
                
                if new_distance < best_distance:
                    best_route = new_route
                    best_distance = new_distance
                    
        return best_route
        
    def or_opt(self, route: List[int]) -> List[int]:
        """Or-opt操作：移动连续的1-3个客户到其他位置"""
        if len(route) < 3:
            return route
            
        best_route = route[:]
        best_distance = self.current_solution.get_route_distance(route)
        
        # 尝试移动长度为1到3的子序列
        for length in range(1, min(4, len(route))):
            for i in range(len(route) - length + 1):
                # 提取子序列
                subseq = route[i:i+length]
                remaining = route[:i] + route[i+length:]
                
                # 尝试将子序列插入到其他位置
                for j in range(len(remaining) + 1):
                    new_route = remaining[:j] + subseq + remaining[j:]
                    new_distance = self.current_solution.get_route_distance(new_route)
                    
                    if new_distance < best_distance:
                        best_route = new_route
                        best_distance = new_distance
                        
        return best_route
        
    def relocate_customer(self, solution: CVRPSolution) -> CVRPSolution:
        """客户重定位：将一个客户从一条路径移动到另一条路径"""
        if len(solution.routes) < 2:
            return solution
            
        new_solution = solution.copy()
        
        # 随机选择源路径和目标路径
        route_indices = list(range(len(new_solution.routes)))
        random.shuffle(route_indices)
        
        for i in range(len(route_indices)):
            source_idx = route_indices[i]
            source_route = new_solution.routes[source_idx]
            
            if not source_route:
                continue
                
            # 随机选择要移动的客户
            customer_idx = random.randint(0, len(source_route) - 1)
            customer = source_route[customer_idx]
            customer_demand = self.instance.demands[customer]
            
            # 尝试将客户移动到其他路径
            for j in range(len(route_indices)):
                if i == j:
                    continue
                    
                target_idx = route_indices[j]
                target_route = new_solution.routes[target_idx]
                
                # 检查容量约束
                target_demand = sum(self.instance.demands[node] for node in target_route)
                if target_demand + customer_demand <= self.instance.capacity:
                    # 执行移动
                    new_solution.routes[source_idx].pop(customer_idx)
                    
                    # 找到最佳插入位置
                    best_position = 0
                    best_increase = float('inf')
                    
                    for pos in range(len(target_route) + 1):
                        # 计算插入成本
                        increase = self.calculate_insertion_cost(target_route, customer, pos)
                        if increase < best_increase:
                            best_increase = increase
                            best_position = pos
                            
                    new_solution.routes[target_idx].insert(best_position, customer)
                    new_solution.calculate_total_distance()
                    return new_solution
                    
        return solution
        
    def calculate_insertion_cost(self, route: List[int], customer: int, position: int) -> float:
        """计算将客户插入到指定位置的成本增加"""
        if not route:
            # 空路径，插入成本是往返depot的距离
            return 2 * self.instance.distances[(1, customer)]
            
        if position == 0:
            # 插入到路径开始
            old_cost = self.instance.distances[(1, route[0])]
            new_cost = self.instance.distances[(1, customer)] + self.instance.distances[(customer, route[0])]
            return new_cost - old_cost
        elif position == len(route):
            # 插入到路径结束
            old_cost = self.instance.distances[(route[-1], 1)]
            new_cost = self.instance.distances[(route[-1], customer)] + self.instance.distances[(customer, 1)]
            return new_cost - old_cost
        else:
            # 插入到路径中间
            prev_node = route[position - 1]
            next_node = route[position]
            old_cost = self.instance.distances[(prev_node, next_node)]
            new_cost = self.instance.distances[(prev_node, customer)] + self.instance.distances[(customer, next_node)]
            return new_cost - old_cost
            
    def swap_customers(self, solution: CVRPSolution) -> CVRPSolution:
        """客户交换：交换两条不同路径中的客户"""
        if len(solution.routes) < 2:
            return solution
            
        new_solution = solution.copy()
        
        # 随机选择两条非空路径
        non_empty_routes = [i for i, route in enumerate(new_solution.routes) if route]
        if len(non_empty_routes) < 2:
            return solution
            
        route1_idx, route2_idx = random.sample(non_empty_routes, 2)
        route1 = new_solution.routes[route1_idx]
        route2 = new_solution.routes[route2_idx]
        
        # 随机选择要交换的客户
        customer1_idx = random.randint(0, len(route1) - 1)
        customer2_idx = random.randint(0, len(route2) - 1)
        
        customer1 = route1[customer1_idx]
        customer2 = route2[customer2_idx]
        
        # 检查交换后的容量约束
        route1_demand = sum(self.instance.demands[node] for node in route1) - self.instance.demands[customer1] + self.instance.demands[customer2]
        route2_demand = sum(self.instance.demands[node] for node in route2) - self.instance.demands[customer2] + self.instance.demands[customer1]
        
        if route1_demand <= self.instance.capacity and route2_demand <= self.instance.capacity:
            # 执行交换
            new_solution.routes[route1_idx][customer1_idx] = customer2
            new_solution.routes[route2_idx][customer2_idx] = customer1
            new_solution.calculate_total_distance()
            return new_solution
            
        return solution
        
    def local_search(self, solution: CVRPSolution) -> CVRPSolution:
        """局部搜索优化"""
        improved_solution = solution.copy()
        
        # 对每条路径进行2-opt和Or-opt优化
        for i, route in enumerate(improved_solution.routes):
            if len(route) >= 2:
                # 应用2-opt
                optimized_route = self.two_opt(route)
                improved_solution.routes[i] = optimized_route
                
                # 应用Or-opt
                optimized_route = self.or_opt(improved_solution.routes[i])
                improved_solution.routes[i] = optimized_route
                
        improved_solution.calculate_total_distance()
        return improved_solution
        
    def generate_neighbor(self, solution: CVRPSolution) -> CVRPSolution:
        """生成邻域解"""
        # 随机选择邻域操作
        operations = [self.relocate_customer, self.swap_customers]
        operation = random.choice(operations)
        neighbor = operation(solution)
        
        # 应用局部搜索优化
        if random.random() < 0.3:  # 30%的概率进行局部搜索
            neighbor = self.local_search(neighbor)
            
        return neighbor
        
    def simulated_annealing(self, max_iterations: int = 10000, 
                          initial_temp_factor: float = 0.1,
                          cooling_rate: float = 0.95,
                          min_temp: float = 0.01) -> CVRPSolution:
        """模拟退火主算法"""
        # 生成初始解
        current_solution = self.generate_initial_solution()
        best_solution = current_solution.copy()
        
        # 设置初始温度
        initial_temp = initial_temp_factor * current_solution.total_distance
        temperature = initial_temp
        
        # 统计信息
        accepted_moves = 0
        total_moves = 0
        
        print(f"初始解距离: {current_solution.total_distance:.2f}")
        print(f"初始温度: {initial_temp:.2f}")
        
        for iteration in range(max_iterations):
            # 生成邻域解
            neighbor_solution = self.generate_neighbor(current_solution)
            
            if not neighbor_solution.is_feasible():
                continue
                
            # 计算目标函数差值
            delta = neighbor_solution.total_distance - current_solution.total_distance
            total_moves += 1
            
            # 接受准则
            if delta < 0 or random.random() < math.exp(-delta / temperature):
                current_solution = neighbor_solution
                accepted_moves += 1
                
                # 更新最优解
                if current_solution.total_distance < best_solution.total_distance:
                    best_solution = current_solution.copy()
                    print(f"迭代 {iteration}: 新最优解 {best_solution.total_distance:.2f}")
                    
            # 温度衰减
            temperature *= cooling_rate
            
            # 终止条件
            if temperature < min_temp:
                break
                
            # 定期输出进度
            if iteration % 1000 == 0 and iteration > 0:
                acceptance_rate = accepted_moves / total_moves * 100
                print(f"迭代 {iteration}: 当前解 {current_solution.total_distance:.2f}, "
                      f"最优解 {best_solution.total_distance:.2f}, "
                      f"温度 {temperature:.4f}, "
                      f"接受率 {acceptance_rate:.1f}%")
                accepted_moves = 0
                total_moves = 0
                
        self.best_solution = best_solution
        return best_solution


def parse_cvrp_file(filename: str) -> List[CVRPInstance]:
    """解析CVRP测试文件，返回所有实例"""
    instances = []
    
    with open(filename, 'r', encoding='utf-8') as file:
        content = file.read()
        
    # 按实例分割
    instance_blocks = content.split('+++++++++++++++++++++++++++++')[1:-1]
    
    for block in instance_blocks:
        lines = [line.strip() for line in block.strip().split('\n') if line.strip()]
        
        if not lines:
            continue
            
        # 解析实例头部信息
        instance_info = lines[0].split()
        if len(instance_info) < 2:
            continue
            
        instance = CVRPInstance()
        instance.num_nodes = int(instance_info[1])  # 第一个数字是实例编号
        instance.num_vehicles = int(instance_info[2])
        
        # 解析容量
        capacity_line = next((line for line in lines if line.startswith('CAPACITY')), None)
        if capacity_line:
            instance.capacity = int(capacity_line.split(':')[1].strip())
            
        # 解析坐标
        coord_start = None
        demand_start = None
        
        for i, line in enumerate(lines):
            if line == 'NODE_COORD_SECTION':
                coord_start = i + 1
            elif line == 'DEMAND_SECTION':
                demand_start = i + 1
                break
                
        if coord_start and demand_start:
            # 解析坐标
            for i in range(coord_start, demand_start - 1):
                if i < len(lines):
                    parts = lines[i].split()
                    if len(parts) >= 3:
                        node_id = int(parts[0])
                        x = float(parts[1])
                        y = float(parts[2])
                        instance.coordinates[node_id] = (x, y)
                        
            # 解析需求
            for i in range(demand_start, len(lines)):
                parts = lines[i].split()
                if len(parts) >= 2:
                    node_id = int(parts[0])
                    demand = int(parts[1])
                    instance.demands[node_id] = demand
                    
            # 计算距离矩阵
            instance.calculate_distances()
            instances.append(instance)
            
    return instances


def solve_all_instances(filename: str):
    """求解文件中的所有实例"""
    instances = parse_cvrp_file(filename)
    
    for i, instance in enumerate(instances):
        print(f"\n{'='*50}")
        print(f"求解实例 {i}")
        print(f"节点数: {instance.num_nodes}, 车辆数: {instance.num_vehicles}, 容量: {instance.capacity}")
        print(f"{'='*50}")
        
        # 创建求解器并求解
        solver = CVRPSolver(instance)
        
        # 根据问题规模调整参数
        if instance.num_nodes <= 20:
            max_iter = 5000
        elif instance.num_nodes <= 50:
            max_iter = 10000
        else:
            max_iter = 20000
            
        solution = solver.simulated_annealing(max_iterations=max_iter)
        
        # 输出结果
        print(f"\n最终结果:")
        print(f"总距离: {solution.total_distance:.2f}")
        print(f"路径数: {len(solution.routes)}")
        
        for j, route in enumerate(solution.routes):
            if route:
                route_distance = solution.get_route_distance(route)
                route_demand = sum(instance.demands[node] for node in route)
                route_str = " -> ".join([str(1)] + [str(node) for node in route] + [str(1)])
                print(f"路径 {j+1}: {route_str} (距离: {route_distance:.2f}, 需求: {route_demand})")
                
        print(f"解可行性: {'是' if solution.is_feasible() else '否'}")


if __name__ == "__main__":
    # 设置随机种子以保证结果可重现
    random.seed(42)
    
    # 如果提供了命令行参数，使用指定的文件
    if len(sys.argv) > 1:
        filename = sys.argv[1]
    else:
        filename = "CVRP-test-5.txt"  # 默认文件名
        
    try:
        solve_all_instances(filename)
    except FileNotFoundError:
        print(f"错误: 找不到文件 '{filename}'")
        print("请确保文件存在于当前目录中，或提供正确的文件路径。")
    except Exception as e:
        print(f"运行时错误: {e}")
