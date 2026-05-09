"""
距离计算模块 - 计算节点间距离
"""

import math
import numpy as np


class DistanceCalculator:
    """距离计算器"""

    @staticmethod
    def euclidean_distance(p1, p2):
        """计算两点间的欧几里得距离"""
        return math.sqrt((p1[0] - p2[0]) ** 2 + (p1[1] - p2[1]) ** 2)

    @staticmethod
    def manhattan_distance(p1, p2):
        """计算两点间的曼哈顿距离"""
        return abs(p1[0] - p2[0]) + abs(p1[1] - p2[1])

    @classmethod
    def create_distance_matrix(cls, coordinates, distance_type="euclidean"):
        """创建距离矩阵

        Args:
            coordinates: 节点坐标字典 {node_id: (x, y)}
            distance_type: 距离计算方式 ('euclidean' 或 'manhattan')

        Returns:
            numpy数组形式的距离矩阵
        """
        # 获取节点ID列表并排序
        node_ids = sorted(coordinates.keys())
        n = len(node_ids)

        # 创建节点ID到矩阵索引的映射
        id_to_index = {node_id: i for i, node_id in enumerate(node_ids)}

        # 初始化距离矩阵
        distance_matrix = np.zeros((n, n))

        # 选择距离计算函数
        if distance_type == "euclidean":
            distance_func = cls.euclidean_distance
        elif distance_type == "manhattan":
            distance_func = cls.manhattan_distance
        else:
            raise ValueError(f"不支持的距离类型: {distance_type}")

        # 计算距离矩阵
        for i, node_i in enumerate(node_ids):
            for j, node_j in enumerate(node_ids):
                if i != j:
                    coord_i = coordinates[node_i]
                    coord_j = coordinates[node_j]
                    distance_matrix[i][j] = distance_func(coord_i, coord_j)

        return distance_matrix, node_ids, id_to_index

    @staticmethod
    def calculate_route_distance(route, distance_matrix, return_to_depot=True):
        """计算路径的总距离

        Args:
            route: 路径节点列表（矩阵索引）
            distance_matrix: 距离矩阵
            return_to_depot: 是否返回仓库

        Returns:
            路径总距离
        """
        if len(route) < 2:
            return 0.0

        total_distance = 0.0

        # 计算路径中相邻节点间的距离
        for i in range(len(route) - 1):
            total_distance += distance_matrix[route[i]][route[i + 1]]

        # 如果需要返回仓库，添加最后一个节点到仓库的距离
        if return_to_depot and len(route) > 0:
            total_distance += distance_matrix[route[-1]][route[0]]

        return total_distance

    @staticmethod
    def calculate_solution_distance(solution, distance_matrix):
        """计算整个解决方案的总距离

        Args:
            solution: 解决方案，包含多条路径的列表
            distance_matrix: 距离矩阵

        Returns:
            总距离
        """
        total_distance = 0.0

        for route in solution:
            if len(route) > 1:  # 确保路径至少有2个节点
                route_distance = DistanceCalculator.calculate_route_distance(
                    route, distance_matrix, return_to_depot=True
                )
                total_distance += route_distance

        return total_distance


if __name__ == "__main__":
    # 测试距离计算
    test_coordinates = {
        1: (0, 0),  # 仓库
        2: (1, 1),
        3: (2, 0),
        4: (1, -1),
    }

    calc = DistanceCalculator()

    # 测试单点距离
    dist = calc.euclidean_distance((0, 0), (1, 1))
    print(f"点(0,0)到点(1,1)的距离: {dist:.2f}")

    # 测试距离矩阵
    distance_matrix, node_ids, id_to_index = calc.create_distance_matrix(
        test_coordinates
    )
    print(f"\n节点ID列表: {node_ids}")
    print(f"距离矩阵:\n{distance_matrix}")

    # 测试路径距离
    test_route = [0, 1, 2, 3]  # 矩阵索引
    route_dist = calc.calculate_route_distance(test_route, distance_matrix)
    print(f"\n路径距离: {route_dist:.2f}")
