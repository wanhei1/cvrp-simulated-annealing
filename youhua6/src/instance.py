"""
CVRP Instance Data Structure
Handles the problem definition and distance calculations
"""

import math


class CVRPInstance:
    """CVRP问题实例类"""

    def __init__(self):
        self.num_nodes = 0
        self.num_vehicles = 0
        self.capacity = 0
        self.coordinates = []  # [(x, y), ...]
        self.demands = []  # [demand, ...]
        self.distance_matrix = []

    def calculate_distance(self, i: int, j: int) -> int:
        """计算两点间的欧氏距离（四舍五入为整数）"""
        x1, y1 = self.coordinates[i]
        x2, y2 = self.coordinates[j]
        distance = math.sqrt((x1 - x2) ** 2 + (y1 - y2) ** 2)
        return round(distance)

    def build_distance_matrix(self):
        """构建距离矩阵"""
        n = self.num_nodes
        self.distance_matrix = [[0] * n for _ in range(n)]
        for i in range(n):
            for j in range(n):
                if i != j:
                    self.distance_matrix[i][j] = self.calculate_distance(i, j)
