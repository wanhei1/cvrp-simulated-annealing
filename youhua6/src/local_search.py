"""
Local Search Operators
Contains neighborhood search operators for solution improvement
"""

from .instance import CVRPInstance
from .solution import CVRPSolution


class LocalSearchOperators:
    """局部搜索算子"""

    @staticmethod
    def two_opt(solution: CVRPSolution, instance: CVRPInstance) -> CVRPSolution:
        """2-opt局部搜索"""
        new_solution = solution.copy()

        for route_idx, route in enumerate(new_solution.routes):
            if len(route) < 2:
                continue

            for i in range(len(route)):
                for j in range(i + 2, len(route)):
                    # 交换边
                    new_route = (
                        route[: i + 1] + route[i + 1 : j + 1][::-1] + route[j + 1 :]
                    )
                    new_solution.routes[route_idx] = new_route

                    if new_solution.check_feasibility(instance):
                        new_distance = new_solution.calculate_total_distance(instance)
                        if new_distance < solution.total_distance:
                            return new_solution

                    # 恢复原路径
                    new_solution.routes[route_idx] = route

        return solution

    @staticmethod
    def relocate(solution: CVRPSolution, instance: CVRPInstance) -> CVRPSolution:
        """重定位算子：将一个客户移动到另一个位置"""
        new_solution = solution.copy()

        for route_idx, route in enumerate(new_solution.routes):
            if len(route) == 0:
                continue

            for customer_idx, customer in enumerate(route):
                # 尝试移动到同一路径的其他位置
                for new_pos in range(len(route)):
                    if new_pos == customer_idx:
                        continue

                    new_route = route.copy()
                    new_route.pop(customer_idx)
                    new_route.insert(new_pos, customer)
                    new_solution.routes[route_idx] = new_route

                    if new_solution.check_feasibility(instance):
                        new_distance = new_solution.calculate_total_distance(instance)
                        if new_distance < solution.total_distance:
                            return new_solution

                    # 恢复原路径
                    new_solution.routes[route_idx] = route

                # 尝试移动到其他路径
                for other_route_idx, other_route in enumerate(new_solution.routes):
                    if other_route_idx == route_idx:
                        continue

                    for insert_pos in range(len(other_route) + 1):
                        # 移除客户
                        new_route1 = route.copy()
                        new_route1.remove(customer)

                        # 插入客户
                        new_route2 = other_route.copy()
                        new_route2.insert(insert_pos, customer)

                        new_solution.routes[route_idx] = new_route1
                        new_solution.routes[other_route_idx] = new_route2

                        if new_solution.check_feasibility(instance):
                            new_distance = new_solution.calculate_total_distance(
                                instance
                            )
                            if new_distance < solution.total_distance:
                                return new_solution

                        # 恢复原路径
                        new_solution.routes[route_idx] = route
                        new_solution.routes[other_route_idx] = other_route

        return solution

    @staticmethod
    def swap(solution: CVRPSolution, instance: CVRPInstance) -> CVRPSolution:
        """交换算子：交换两个客户的位置"""
        new_solution = solution.copy()

        # 路径内交换
        for route_idx, route in enumerate(new_solution.routes):
            if len(route) < 2:
                continue

            for i in range(len(route)):
                for j in range(i + 1, len(route)):
                    new_route = route.copy()
                    new_route[i], new_route[j] = new_route[j], new_route[i]
                    new_solution.routes[route_idx] = new_route

                    if new_solution.check_feasibility(instance):
                        new_distance = new_solution.calculate_total_distance(instance)
                        if new_distance < solution.total_distance:
                            return new_solution

                    # 恢复原路径
                    new_solution.routes[route_idx] = route

        # 路径间交换
        for route_idx1, route1 in enumerate(new_solution.routes):
            for route_idx2, route2 in enumerate(new_solution.routes):
                if route_idx1 >= route_idx2 or not route1 or not route2:
                    continue

                for i in range(len(route1)):
                    for j in range(len(route2)):
                        new_route1 = route1.copy()
                        new_route2 = route2.copy()
                        new_route1[i], new_route2[j] = new_route2[j], new_route1[i]

                        new_solution.routes[route_idx1] = new_route1
                        new_solution.routes[route_idx2] = new_route2

                        if new_solution.check_feasibility(instance):
                            new_distance = new_solution.calculate_total_distance(
                                instance
                            )
                            if new_distance < solution.total_distance:
                                return new_solution

                        # 恢复原路径
                        new_solution.routes[route_idx1] = route1
                        new_solution.routes[route_idx2] = route2

        return solution
