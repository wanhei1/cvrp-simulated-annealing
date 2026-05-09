"""
CVRP模拟退火求解器
使用模拟退火算法求解带容量约束的车辆路径问题
"""

import math
import random
import time
from copy import deepcopy


class CVRPSolver:
    def __init__(self):
        """初始化CVRP求解器"""
        # 固定的模拟退火参数
        self.initial_temp = 5000.0  # 初始温度
        self.final_temp = 0.01  # 最终温度
        self.cooling_rate = 0.98  # 降温速率

        # 其他参数
        self.max_iterations = 1000  # 每个温度下的最大迭代次数
        self.max_no_improve = 100  # 无改进的最大迭代次数

        # 问题数据
        self.num_nodes = 0
        self.num_vehicles = 0
        self.capacity = 0
        self.coordinates = []
        self.demands = []
        self.distance_matrix = []

    def parse_instance(self, filename):
        """解析CVRP实例文件"""
        with open(filename, "r") as f:
            lines = f.readlines()

        instances = []
        i = 0
        while i < len(lines):
            if lines[i].strip().startswith("instance"):
                instance_data = {}
                i += 1

                # 读取节点数和车辆数
                nums = lines[i].strip().split()
                instance_data["num_nodes"] = int(nums[0])
                instance_data["num_vehicles"] = int(nums[1])
                i += 1

                # 读取容量
                capacity_line = lines[i].strip()
                instance_data["capacity"] = int(capacity_line.split(":")[1].strip())
                i += 1

                # 跳过NODE_COORD_SECTION标题
                i += 1

                # 读取坐标
                coordinates = []
                for j in range(instance_data["num_nodes"]):
                    coords = lines[i].strip().split()
                    coordinates.append((float(coords[1]), float(coords[2])))
                    i += 1

                # 跳过DEMAND_SECTION标题
                i += 1

                # 读取需求
                demands = []
                for j in range(instance_data["num_nodes"]):
                    demand_line = lines[i].strip().split()
                    demands.append(int(demand_line[1]))
                    i += 1

                instance_data["coordinates"] = coordinates
                instance_data["demands"] = demands
                instances.append(instance_data)
            else:
                i += 1

        return instances

    def calculate_distance(self, coord1, coord2):
        """计算两点间的欧氏距离，四舍五入成整数"""
        dx = coord1[0] - coord2[0]
        dy = coord1[1] - coord2[1]
        return round(math.sqrt(dx * dx + dy * dy))

    def build_distance_matrix(self, coordinates):
        """构建距离矩阵"""
        n = len(coordinates)
        matrix = [[0] * n for _ in range(n)]
        for i in range(n):
            for j in range(n):
                if i != j:
                    matrix[i][j] = self.calculate_distance(
                        coordinates[i], coordinates[j]
                    )
        return matrix

    def generate_initial_solution_random(self):
        """初始解方法1：随机分配"""
        customers = list(range(1, self.num_nodes))
        random.shuffle(customers)

        routes = []
        current_route = []
        current_load = 0

        for customer in customers:
            if current_load + self.demands[customer] <= self.capacity:
                current_route.append(customer)
                current_load += self.demands[customer]
            else:
                if current_route:
                    routes.append(current_route)
                current_route = [customer]
                current_load = self.demands[customer]

        if current_route:
            routes.append(current_route)

        # 如果路径数超过车辆数，合并一些路径
        while len(routes) > self.num_vehicles:
            min_total_demand = float("inf")
            merge_idx = -1

            for i in range(len(routes) - 1):
                total_demand = sum(self.demands[c] for c in routes[i]) + sum(
                    self.demands[c] for c in routes[i + 1]
                )
                if total_demand <= self.capacity and total_demand < min_total_demand:
                    min_total_demand = total_demand
                    merge_idx = i

            if merge_idx != -1:
                routes[merge_idx].extend(routes[merge_idx + 1])
                routes.pop(merge_idx + 1)
            else:
                break

        return routes

    def generate_initial_solution_nearest(self):
        """初始解方法2：最近邻贪心算法"""
        customers = set(range(1, self.num_nodes))
        routes = []
        
        while customers and len(routes) < self.num_vehicles:
            current_route = []
            current_load = 0
            current_position = 0  # 从仓库开始
            
            while customers:
                # 找到距离当前位置最近且容量允许的客户
                best_customer = None
                best_distance = float('inf')
                
                for customer in customers:
                    if current_load + self.demands[customer] <= self.capacity:
                        distance = self.distance_matrix[current_position][customer]
                        if distance < best_distance:
                            best_distance = distance
                            best_customer = customer
                
                if best_customer is None:
                    break
                
                current_route.append(best_customer)
                current_load += self.demands[best_customer]
                current_position = best_customer
                customers.remove(best_customer)
            
            if current_route:
                routes.append(current_route)
        
        # 如果还有未分配的客户，用随机方法分配
        if customers:
            remaining = list(customers)
            random.shuffle(remaining)
            for customer in remaining:
                # 找到第一个能容纳的路径
                for route in routes:
                    route_load = sum(self.demands[c] for c in route)
                    if route_load + self.demands[customer] <= self.capacity:
                        route.append(customer)
                        break
        
        return routes

    def generate_initial_solution_savings(self):
        """初始解方法3：节约算法（简化版）"""
        customers = list(range(1, self.num_nodes))
        
        # 计算节约值
        savings = []
        for i in customers:
            for j in customers:
                if i < j:
                    save_value = (self.distance_matrix[0][i] + 
                                self.distance_matrix[0][j] - 
                                self.distance_matrix[i][j])
                    savings.append((save_value, i, j))
        
        # 按节约值降序排序
        savings.sort(reverse=True)
        
        # 初始化：每个客户单独一条路径
        routes = [[customer] for customer in customers]
        
        # 合并路径
        for save_value, i, j in savings:
            if len(routes) <= self.num_vehicles:
                break
                  # 找到包含客户i和j的路径
            route_i = None
            route_j = None
            
            for route in routes:
                if i in route:
                    route_i = route
                if j in route:
                    route_j = route
            
            # 如果i和j在不同路径中，且可以合并
            if (route_i != route_j and route_i is not None and route_j is not None):
                total_demand = (sum(self.demands[c] for c in route_i) + 
                              sum(self.demands[c] for c in route_j))
                
                if total_demand <= self.capacity:
                    # 检查是否可以直接连接（i是route_i的端点，j是route_j的端点）
                    can_merge = False
                    if ((route_i[0] == i or route_i[-1] == i) and 
                        (route_j[0] == j or route_j[-1] == j)):
                        can_merge = True
                    
                    if can_merge:
                        # 合并路径
                        if route_i[-1] == i and route_j[0] == j:
                            new_route = route_i + route_j
                        elif route_i[0] == i and route_j[-1] == j:
                            new_route = route_j + route_i
                        elif route_i[-1] == i and route_j[-1] == j:
                            new_route = route_i + route_j[::-1]
                        elif route_i[0] == i and route_j[0] == j:
                            new_route = route_i[::-1] + route_j
                        else:
                            continue
                        
                        # 更新路径列表
                        routes.remove(route_i)
                        routes.remove(route_j)
                        routes.append(new_route)
        
        return routes

    def generate_initial_solution(self, method="random"):
        """生成初始解 - 支持多种方法"""
        if method == "nearest":
            return self.generate_initial_solution_nearest()
        elif method == "savings":
            return self.generate_initial_solution_savings()
        else:
            return self.generate_initial_solution_random()

    def calculate_route_cost(self, route):
        """计算单条路径的成本"""
        if not route:
            return 0

        cost = self.distance_matrix[0][route[0]]  # 从仓库到第一个客户
        for i in range(len(route) - 1):
            cost += self.distance_matrix[route[i]][route[i + 1]]
        cost += self.distance_matrix[route[-1]][0]  # 从最后一个客户回到仓库
        return cost

    def calculate_total_cost(self, solution):
        """计算解的总成本"""
        return sum(self.calculate_route_cost(route) for route in solution)

    def is_feasible(self, solution):
        """检查解是否可行"""
        # 检查每条路径的容量约束
        for route in solution:
            if sum(self.demands[customer] for customer in route) > self.capacity:
                return False

        # 检查是否所有客户都被访问且只被访问一次
        visited = set()
        for route in solution:
            for customer in route:
                if customer in visited:
                    return False
                visited.add(customer)

        return len(visited) == self.num_nodes - 1  # 除了仓库外的所有客户

    def swap_within_route(self, solution):
        """局部优化1：路径内交换两个客户"""
        new_solution = deepcopy(solution)

        # 随机选择一条非空路径
        non_empty_routes = [
            i for i, route in enumerate(new_solution) if len(route) >= 2
        ]
        if not non_empty_routes:
            return new_solution

        route_idx = random.choice(non_empty_routes)
        route = new_solution[route_idx]

        # 随机选择两个不同的位置
        i, j = random.sample(range(len(route)), 2)
        route[i], route[j] = route[j], route[i]

        return new_solution

    def relocate_customer(self, solution):
        """局部优化2：将客户从一条路径移动到另一条路径"""
        new_solution = deepcopy(solution)

        # 随机选择一个客户
        non_empty_routes = [i for i, route in enumerate(new_solution) if route]
        if len(non_empty_routes) < 2:
            return new_solution

        from_route_idx = random.choice(non_empty_routes)
        from_route = new_solution[from_route_idx]

        if not from_route:
            return new_solution

        customer_idx = random.randint(0, len(from_route) - 1)
        customer = from_route[customer_idx]

        # 选择目标路径
        to_route_idx = random.choice(
            [i for i in range(len(new_solution)) if i != from_route_idx]
        )
        to_route = new_solution[to_route_idx]

        # 检查容量约束
        current_load = sum(self.demands[c] for c in to_route)
        if current_load + self.demands[customer] <= self.capacity:
            # 移动客户
            from_route.pop(customer_idx)
            insert_pos = random.randint(0, len(to_route))
            to_route.insert(insert_pos, customer)

        return new_solution

    def swap_between_routes(self, solution):
        """局部优化3：路径间交换两个客户"""
        new_solution = deepcopy(solution)

        # 找到有客户的路径
        non_empty_routes = [i for i, route in enumerate(new_solution) if route]
        if len(non_empty_routes) < 2:
            return new_solution

        # 随机选择两条不同的路径
        route1_idx, route2_idx = random.sample(non_empty_routes, 2)
        route1 = new_solution[route1_idx]
        route2 = new_solution[route2_idx]

        if not route1 or not route2:
            return new_solution

        # 随机选择每条路径中的一个客户
        customer1_idx = random.randint(0, len(route1) - 1)
        customer2_idx = random.randint(0, len(route2) - 1)

        customer1 = route1[customer1_idx]
        customer2 = route2[customer2_idx]

        # 检查交换后是否满足容量约束
        route1_load = sum(self.demands[c] for c in route1)
        route2_load = sum(self.demands[c] for c in route2)

        new_route1_load = (
            route1_load - self.demands[customer1] + self.demands[customer2]
        )
        new_route2_load = (
            route2_load - self.demands[customer2] + self.demands[customer1]
        )

        if new_route1_load <= self.capacity and new_route2_load <= self.capacity:
            # 执行交换
            route1[customer1_idx] = customer2
            route2[customer2_idx] = customer1

        return new_solution

    def two_opt_improvement(self, solution):
        """全局优化：2-opt改进"""
        new_solution = deepcopy(solution)

        # 对每条路径进行2-opt优化
        for route_idx, route in enumerate(new_solution):
            if len(route) < 4:
                continue

            best_route = route[:]
            best_cost = self.calculate_route_cost(best_route)

            for i in range(len(route) - 1):
                for j in range(i + 2, len(route)):
                    # 创建新路径：反转i+1到j之间的部分
                    new_route = (
                        route[: i + 1] + route[i + 1 : j + 1][::-1] + route[j + 1 :]
                    )
                    new_cost = self.calculate_route_cost(new_route)

                    if new_cost < best_cost:
                        best_route = new_route
                        best_cost = new_cost

            new_solution[route_idx] = best_route

        return new_solution

    def or_opt_improvement(self, solution):
        """全局优化2：Or-opt改进（移动连续的客户序列）"""
        new_solution = deepcopy(solution)

        for route_idx, route in enumerate(new_solution):
            if len(route) < 3:
                continue

            best_route = route[:]
            best_cost = self.calculate_route_cost(best_route)
            improved = True

            while improved:
                improved = False
                current_route = best_route[:]

                # 尝试移动长度为1, 2的子序列
                for length in [1, 2]:
                    if len(current_route) <= length:
                        continue

                    for i in range(len(current_route) - length + 1):
                        # 提取子序列
                        subseq = current_route[i : i + length]
                        remaining = current_route[:i] + current_route[i + length :]

                        # 尝试插入到每个位置
                        for j in range(len(remaining) + 1):
                            new_route = remaining[:j] + subseq + remaining[j:]
                            new_cost = self.calculate_route_cost(new_route)

                            if new_cost < best_cost:
                                best_route = new_route
                                best_cost = new_cost
                                improved = True

            new_solution[route_idx] = best_route

        return new_solution

    def get_neighbor(self, solution):
        """获取邻居解"""
        # 三个局部优化 + 两个全局优化
        operation = random.choice([1, 2, 3, 4, 5])

        if operation == 1:
            return self.swap_within_route(solution)
        elif operation == 2:
            return self.relocate_customer(solution)
        elif operation == 3:
            return self.swap_between_routes(solution)        elif operation == 4:
            return self.two_opt_improvement(solution)
        else:
            return self.or_opt_improvement(solution)

    def simulated_annealing_single_run(self, instance_data, initial_method="random"):
        """单次模拟退火运行"""
        # 设置问题数据（如果还没设置）
        if not hasattr(self, 'distance_matrix') or not self.distance_matrix:
            self.num_nodes = instance_data["num_nodes"]
            self.num_vehicles = instance_data["num_vehicles"]
            self.capacity = instance_data["capacity"]
            self.coordinates = instance_data["coordinates"]
            self.demands = instance_data["demands"]
            self.distance_matrix = self.build_distance_matrix(self.coordinates)

        # 生成初始解
        current_solution = self.generate_initial_solution(initial_method)
        current_cost = self.calculate_total_cost(current_solution)

        # 记录最优解
        best_solution = deepcopy(current_solution)
        best_cost = current_cost

        temperature = self.initial_temp
        no_improve_count = 0

        while temperature > self.final_temp:
            for _ in range(self.max_iterations):
                # 生成邻居解
                neighbor_solution = self.get_neighbor(current_solution)

                # 检查可行性
                if not self.is_feasible(neighbor_solution):
                    continue

                neighbor_cost = self.calculate_total_cost(neighbor_solution)

                # 计算接受概率
                if neighbor_cost < current_cost:
                    # 更好的解，直接接受
                    current_solution = neighbor_solution
                    current_cost = neighbor_cost
                    no_improve_count = 0

                    # 更新最优解
                    if neighbor_cost < best_cost:
                        best_solution = deepcopy(neighbor_solution)
                        best_cost = neighbor_cost
                else:
                    # 较差的解，按概率接受
                    delta = neighbor_cost - current_cost
                    probability = math.exp(-delta / temperature)

                    if random.random() < probability:
                        current_solution = neighbor_solution
                        current_cost = neighbor_cost

                no_improve_count += 1
                if no_improve_count >= self.max_no_improve:
                    break

            # 降温
            temperature *= self.cooling_rate

            if no_improve_count >= self.max_no_improve:
                break

        return best_solution, best_cost

    def simulated_annealing(self, instance_data):
        """多重启模拟退火算法主函数"""
        # 设置问题数据
        self.num_nodes = instance_data["num_nodes"]
        self.num_vehicles = instance_data["num_vehicles"]
        self.capacity = instance_data["capacity"]
        self.coordinates = instance_data["coordinates"]
        self.demands = instance_data["demands"]
        self.distance_matrix = self.build_distance_matrix(self.coordinates)

        # 多重启参数
        num_restarts = 3  # 重启次数
        initial_methods = ["random", "nearest", "savings"]  # 不同的初始解方法
        
        global_best_solution = None
        global_best_cost = float('inf')
        
        print(f"开始多重启模拟退火算法（{num_restarts}次重启）")
        
        for restart in range(num_restarts):
            method = initial_methods[restart % len(initial_methods)]
            print(f"\n--- 第{restart + 1}次重启 (使用{method}初始解) ---")
            
            # 单次运行
            solution, cost = self.simulated_annealing_single_run(instance_data, method)
            
            print(f"重启{restart + 1}结果: {cost}")
            
            # 更新全局最优解
            if cost < global_best_cost:
                global_best_solution = deepcopy(solution)
                global_best_cost = cost
                print(f"找到新的全局最优解: {global_best_cost}")
        
        print(f"\n多重启完成，最终最优解: {global_best_cost}")
        return global_best_solution, global_best_cost

    def solve_all_instances(self, filename):
        """求解所有实例"""
        instances = self.parse_instance(filename)

        # 已知最优值
        known_optimal = [450, 784, 1010, 1763, 510, 1598]

        results = []

        for i, instance in enumerate(instances):
            print(f"\n=== 求解实例 {i} ===")
            print(
                f"节点数: {instance['num_nodes']}, 车辆数: {instance['num_vehicles']}, 容量: {instance['capacity']}"
            )

            start_time = time.time()
            solution, cost = self.simulated_annealing(instance)
            end_time = time.time()

            # 计算结果
            optimal_value = known_optimal[i]
            gap = (cost - optimal_value) / optimal_value * 100
            score = max(0, 3 - cost / optimal_value)

            result = {
                "instance": i,
                "cost": cost,
                "optimal": optimal_value,
                "gap": gap,
                "score": score,
                "time": end_time - start_time,
                "routes": len(solution),
            }
            results.append(result)

            print(f"最终成本: {cost}")
            print(f"已知最优值: {optimal_value}")
            print(f"相对误差: {gap:.2f}%")
            print(f"预期得分: {score:.3f}/2.0")
            print(f"求解时间: {end_time - start_time:.2f}秒")
            print(f"使用车辆数: {len(solution)}")

            # 输出路径详情
            print("路径详情:")
            for j, route in enumerate(solution):
                if route:
                    route_demand = sum(self.demands[c] for c in route)
                    route_cost = self.calculate_route_cost(route)
                    print(
                        f"  车辆{j + 1}: {route} (需求: {route_demand}, 成本: {route_cost})"
                    )

        # 输出总结
        print("\n=== 总结 ===")
        total_score = sum(r["score"] for r in results)
        avg_gap = sum(r["gap"] for r in results) / len(results)

        print(f"总得分: {total_score:.3f}/12.0 ({total_score / 12 * 100:.1f}%)")
        print(f"平均相对误差: {avg_gap:.2f}%")

        return results


def main():
    """主函数"""
    solver = CVRPSolver()
    solver.solve_all_instances("CVRP-test-5.txt")


if __name__ == "__main__":
    main()
