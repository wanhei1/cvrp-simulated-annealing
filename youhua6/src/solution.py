"""
CVRP Solution Representation
Handles solution operations and feasibility checking
"""

from typing import List, Optional
from .instance import CVRPInstance


class CVRPSolution:
    """CVRP解的表示类"""

    def __init__(self, routes: Optional[List[List[int]]] = None):
        self.routes = routes if routes else []
        self.total_distance = 0
        self.is_feasible = True

    def copy(self):
        """深拷贝解"""
        new_routes = [route.copy() for route in self.routes]
        new_solution = CVRPSolution(new_routes)
        new_solution.total_distance = self.total_distance
        new_solution.is_feasible = self.is_feasible
        return new_solution

    def calculate_total_distance(self, instance: CVRPInstance):
        """计算总距离"""
        total = 0
        for route in self.routes:
            if len(route) == 0:
                continue
            # 从depot到第一个客户
            total += instance.distance_matrix[0][route[0]]
            # 客户之间的距离
            for i in range(len(route) - 1):
                total += instance.distance_matrix[route[i]][route[i + 1]]
            # 从最后一个客户回到depot
            total += instance.distance_matrix[route[-1]][0]
        self.total_distance = total
        return total

    def check_feasibility(self, instance: CVRPInstance):
        """检查解的可行性"""
        # 检查容量约束
        for route in self.routes:
            load = sum(instance.demands[customer] for customer in route)
            if load > instance.capacity:
                self.is_feasible = False
                return False

        # 检查是否所有客户都被访问
        visited_customers = set()
        for route in self.routes:
            for customer in route:
                if customer in visited_customers:
                    self.is_feasible = False
                    return False
                visited_customers.add(customer)

        # 检查是否遗漏客户（除了depot）
        expected_customers = set(range(1, instance.num_nodes))
        if visited_customers != expected_customers:
            self.is_feasible = False
            return False

        self.is_feasible = True
        return True
