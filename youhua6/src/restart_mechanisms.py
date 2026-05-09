"""
Restart Mechanisms
Contains different restart strategies for diversification
"""

import random
from .instance import CVRPInstance
from .solution import CVRPSolution


class RestartMechanisms:
    """重启机制"""

    @staticmethod
    def random_restart(
        solution: CVRPSolution, instance: CVRPInstance, perturbation_rate: float = 0.3
    ) -> CVRPSolution:
        """随机重启：随机扰动当前解"""
        new_solution = solution.copy()

        # 收集所有客户
        all_customers = []
        for route in new_solution.routes:
            all_customers.extend(route)

        # 随机选择一定比例的客户进行重新分配
        num_to_perturb = max(1, int(len(all_customers) * perturbation_rate))
        customers_to_perturb = random.sample(all_customers, num_to_perturb)

        # 从原路径中移除这些客户
        for route in new_solution.routes:
            for customer in customers_to_perturb:
                if customer in route:
                    route.remove(customer)

        # 随机重新插入这些客户
        random.shuffle(customers_to_perturb)
        for customer in customers_to_perturb:
            best_route_idx = 0
            best_position = 0
            best_increase = float("inf")

            for route_idx, route in enumerate(new_solution.routes):
                # 检查容量约束
                current_load = sum(instance.demands[c] for c in route)
                if current_load + instance.demands[customer] > instance.capacity:
                    continue

                for pos in range(len(route) + 1):
                    # 计算插入成本
                    if len(route) == 0:
                        increase = (
                            instance.distance_matrix[0][customer]
                            + instance.distance_matrix[customer][0]
                        )
                    elif pos == 0:
                        increase = (
                            instance.distance_matrix[0][customer]
                            + instance.distance_matrix[customer][route[0]]
                            - instance.distance_matrix[0][route[0]]
                        )
                    elif pos == len(route):
                        increase = (
                            instance.distance_matrix[route[-1]][customer]
                            + instance.distance_matrix[customer][0]
                            - instance.distance_matrix[route[-1]][0]
                        )
                    else:
                        increase = (
                            instance.distance_matrix[route[pos - 1]][customer]
                            + instance.distance_matrix[customer][route[pos]]
                            - instance.distance_matrix[route[pos - 1]][route[pos]]
                        )

                    if increase < best_increase:
                        best_increase = increase
                        best_route_idx = route_idx
                        best_position = pos

            new_solution.routes[best_route_idx].insert(best_position, customer)

        new_solution.calculate_total_distance(instance)
        new_solution.check_feasibility(instance)
        return new_solution

    @staticmethod
    def diversification_restart(
        solution: CVRPSolution, instance: CVRPInstance
    ) -> CVRPSolution:
        """多样化重启：基于距离的客户重新分配"""
        new_solution = solution.copy()

        # 计算每个客户到depot的距离
        customers_by_distance = []
        for route in new_solution.routes:
            for customer in route:
                distance_to_depot = instance.distance_matrix[0][customer]
                customers_by_distance.append((distance_to_depot, customer))

        customers_by_distance.sort()

        # 清空所有路径
        new_solution.routes = [[] for _ in range(instance.num_vehicles)]

        # 按距离重新分配客户
        for _, customer in customers_by_distance:
            best_route_idx = 0
            best_load = float("inf")

            for route_idx, route in enumerate(new_solution.routes):
                current_load = sum(instance.demands[c] for c in route)
                if (
                    current_load + instance.demands[customer] <= instance.capacity
                    and current_load < best_load
                ):
                    best_load = current_load
                    best_route_idx = route_idx

            new_solution.routes[best_route_idx].append(customer)

        new_solution.calculate_total_distance(instance)
        new_solution.check_feasibility(instance)
        return new_solution
