"""
File Parser for CVRP Test Instances
Handles parsing of CVRP test files
"""

from typing import List
from .instance import CVRPInstance


def parse_instance(content: str) -> List[CVRPInstance]:
    """解析测试用例文件"""
    instances = []
    lines = content.strip().split("\n")
    i = 0

    while i < len(lines):
        if lines[i].startswith("instance"):
            instance = CVRPInstance()
            i += 1

            # 解析第一行：节点数 车辆数
            parts = lines[i].split()
            instance.num_nodes = int(parts[0])
            instance.num_vehicles = int(parts[1])
            i += 1

            # 解析容量
            capacity_line = lines[i].split(":")
            instance.capacity = int(capacity_line[1].strip())
            i += 1

            # 跳过NODE_COORD_SECTION标识
            if "NODE_COORD_SECTION" in lines[i]:
                i += 1  # 解析坐标
            instance.coordinates = [(0, 0)] * instance.num_nodes
            for j in range(instance.num_nodes):
                parts = lines[i].split()
                node_id = int(parts[0]) - 1  # 转换为0-based索引
                x, y = int(parts[1]), int(parts[2])
                instance.coordinates[node_id] = (x, y)
                i += 1

            # 跳过DEMAND_SECTION标识
            if "DEMAND_SECTION" in lines[i]:
                i += 1

            # 解析需求
            instance.demands = [0] * instance.num_nodes
            for j in range(instance.num_nodes):
                parts = lines[i].split()
                node_id = int(parts[0]) - 1  # 转换为0-based索引
                demand = int(parts[1])
                instance.demands[node_id] = demand
                i += 1

            # 构建距离矩阵
            instance.build_distance_matrix()
            instances.append(instance)
        else:
            i += 1

    return instances
