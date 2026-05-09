"""
Initial Solution Generators
Contains different heuristics for generating initial solutions
"""

import random
from .instance import CVRPInstance
from .solution import CVRPSolution


class InitialSolutionGenerator:
    """初始解生成器"""

    @staticmethod
    def generate_nearest_neighbor(instance: CVRPInstance) -> CVRPSolution:
        """最近邻启发式生成初始解"""
        unvisited = set(range(1, instance.num_nodes))
        routes = []

        for _ in range(instance.num_vehicles):
            if not unvisited:
                break

            route = []
            current_load = 0
            current_node = 0  # 从depot开始

            while unvisited:
                # 找到最近的可行客户
                best_customer = None
                best_distance = float("inf")

                for customer in unvisited:
                    if (
                        current_load + instance.demands[customer] <= instance.capacity
                        and instance.distance_matrix[current_node][customer]
                        < best_distance
                    ):
                        best_customer = customer
                        best_distance = instance.distance_matrix[current_node][customer]

                if best_customer is None:
                    break

                route.append(best_customer)
                current_load += instance.demands[best_customer]
                current_node = best_customer
                unvisited.remove(best_customer)

            if route:
                routes.append(route)

        return CVRPSolution(routes)

    @staticmethod
    def generate_savings(instance: CVRPInstance) -> CVRPSolution:
        """Clarke-Wright节约算法生成初始解"""
        # 计算节约值
        savings = []
        for i in range(1, instance.num_nodes):
            for j in range(i + 1, instance.num_nodes):
                saving = (
                    instance.distance_matrix[0][i]
                    + instance.distance_matrix[0][j]
                    - instance.distance_matrix[i][j]
                )
                savings.append((saving, i, j))

        # 按节约值排序
        savings.sort(reverse=True)

        # 初始化每个客户为单独的路径
        routes = [[i] for i in range(1, instance.num_nodes)]
        route_loads = [instance.demands[i] for i in range(1, instance.num_nodes)]

        # 合并路径
        for saving, i, j in savings:
            if len(routes) <= instance.num_vehicles:
                break

            # 找到包含i和j的路径
            route_i, route_j = None, None
            idx_i, idx_j = -1, -1

            for idx, route in enumerate(routes):
                if i in route:
                    route_i, idx_i = route, idx
                if j in route:
                    route_j, idx_j = route, idx

            # 检查是否可以合并
            if (
                route_i
                and route_j
                and route_i != route_j
                and route_loads[idx_i] + route_loads[idx_j] <= instance.capacity
            ):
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

                # 更新路径和负载
                new_load = route_loads[idx_i] + route_loads[idx_j]
                routes.append(new_route)
                route_loads.append(new_load)

                # 移除原路径（从后往前删除）
                if idx_i > idx_j:
                    routes.pop(idx_i)
                    route_loads.pop(idx_i)
                    routes.pop(idx_j)
                    route_loads.pop(idx_j)
                else:
                    routes.pop(idx_j)
                    route_loads.pop(idx_j)
                    routes.pop(idx_i)
                    route_loads.pop(idx_i)

        return CVRPSolution(routes[: instance.num_vehicles])

    @staticmethod
    def generate_random(instance: CVRPInstance) -> CVRPSolution:
        """随机生成初始解"""
        customers = list(range(1, instance.num_nodes))
        random.shuffle(customers)

        routes = []
        current_route = []
        current_load = 0

        for customer in customers:
            if current_load + instance.demands[customer] <= instance.capacity:
                current_route.append(customer)
                current_load += instance.demands[customer]
            else:
                if current_route:
                    routes.append(current_route)
                current_route = [customer]
                current_load = instance.demands[customer]

        if current_route:
            routes.append(current_route)

        # 确保不超过车辆数量限制
        while len(routes) > instance.num_vehicles:
            # 合并最后两个路径
            if len(routes) >= 2:
                last_route = routes.pop()
                routes[-1].extend(last_route)

        return CVRPSolution(routes)
