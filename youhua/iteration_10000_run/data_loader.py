"""
数据加载模块
用于解析VRP测试用例文件
"""

import re
from typing import List, Tuple, Dict, Any


class VRPInstance:
    """VRP问题实例类"""

    def __init__(self):
        self.name = ""
        self.num_nodes = 0
        self.num_vehicles = 0
        self.capacity = 0
        self.coordinates = {}  # {node_id: (x, y)}
        self.demands = {}  # {node_id: demand}

    def __str__(self):
        return f"VRP Instance: {self.name}, Nodes: {self.num_nodes}, Vehicles: {self.num_vehicles}, Capacity: {self.capacity}"


class DataLoader:
    """VRP数据加载器"""

    @staticmethod
    def load_vrp_file(file_path: str) -> List[VRPInstance]:
        """
        从文件加载VRP实例

        Args:
            file_path: 文件路径

        Returns:
            VRP实例列表
        """
        instances = []

        with open(file_path, "r", encoding="utf-8") as file:
            content = file.read()

        # 按分割线分割实例
        instance_blocks = content.split("+++++++++++++++++++++++++++++")

        for block in instance_blocks:
            block = block.strip()
            if not block:
                continue

            instance = DataLoader._parse_instance(block)
            if instance:
                instances.append(instance)

        return instances

    @staticmethod
    def _parse_instance(block: str) -> VRPInstance:
        """解析单个实例"""
        lines = [line.strip() for line in block.split("\n") if line.strip()]

        if len(lines) < 3:
            return None

        instance = VRPInstance()

        # 解析实例名称
        if lines[0].startswith("instance"):
            instance.name = lines[0]
            lines = lines[1:]

        # 解析第一行：节点数和车辆数
        try:
            parts = lines[0].split()
            instance.num_nodes = int(parts[0])
            instance.num_vehicles = int(parts[1])
        except (ValueError, IndexError):
            return None

        # 解析容量
        capacity_line = next(
            (line for line in lines if line.startswith("CAPACITY")), None
        )
        if capacity_line:
            try:
                instance.capacity = int(capacity_line.split(":")[1].strip())
            except (ValueError, IndexError):
                return None

        # 解析坐标
        coord_start = -1
        demand_start = -1

        for i, line in enumerate(lines):
            if line == "NODE_COORD_SECTION":
                coord_start = i + 1
            elif line == "DEMAND_SECTION":
                demand_start = i + 1
                break

        # 读取坐标
        if coord_start != -1:
            for i in range(coord_start, len(lines)):
                line = lines[i]
                if line == "DEMAND_SECTION":
                    break

                parts = line.split()
                if len(parts) >= 3:
                    try:
                        node_id = int(parts[0])
                        x = float(parts[1])
                        y = float(parts[2])
                        instance.coordinates[node_id] = (x, y)
                    except ValueError:
                        continue

        # 读取需求量
        if demand_start != -1:
            for i in range(demand_start, len(lines)):
                line = lines[i]
                parts = line.split()
                if len(parts) >= 2:
                    try:
                        node_id = int(parts[0])
                        demand = int(parts[1])
                        instance.demands[node_id] = demand
                    except ValueError:
                        continue

        # 验证数据完整性
        if (
            len(instance.coordinates) == instance.num_nodes
            and len(instance.demands) == instance.num_nodes
            and instance.capacity > 0
        ):
            return instance

        return None


def main():
    """测试数据加载功能"""
    loader = DataLoader()
    instances = loader.load_vrp_file("../CVRP-test-5.txt")

    print(f"加载了 {len(instances)} 个VRP实例:")
    for i, instance in enumerate(instances):
        print(f"  {i}: {instance}")
        print(f"      坐标示例: {list(instance.coordinates.items())[:3]}")
        print(f"      需求示例: {list(instance.demands.items())[:3]}")
        print()


if __name__ == "__main__":
    main()
