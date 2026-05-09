"""
数据解析模块 - 解析CVRP测试数据
"""

import re


class CVRPDataParser:
    """CVRP数据解析器"""

    def __init__(self):
        self.instances = []

    def parse_file(self, filename):
        """解析CVRP测试文件"""
        with open(filename, "r", encoding="utf-8") as file:
            content = file.read()

        # 分割不同的实例
        instances_text = content.split("+++++++++++++++++++++++++++++")

        for i, instance_text in enumerate(instances_text):
            if instance_text.strip():
                instance_data = self._parse_instance(instance_text.strip(), i)
                if instance_data:
                    self.instances.append(instance_data)

        return self.instances

    def _parse_instance(self, instance_text, instance_id):
        """解析单个实例数据"""
        lines = instance_text.strip().split("\n")

        if len(lines) < 3:
            return None

        # 解析基本信息
        try:
            # 跳过 "instance X" 行
            basic_info = lines[1].strip().split()
            num_nodes = int(basic_info[0])
            num_vehicles = int(basic_info[1])

            # 解析容量
            capacity_line = lines[2].strip()
            capacity = int(capacity_line.split(":")[1].strip())

            # 初始化数据结构
            coordinates = {}
            demands = {}

            # 查找坐标段
            coord_start = -1
            demand_start = -1

            for i, line in enumerate(lines):
                if "NODE_COORD_SECTION" in line:
                    coord_start = i + 1
                elif "DEMAND_SECTION" in line:
                    demand_start = i + 1
                    break

            # 解析坐标
            if coord_start != -1:
                for i in range(coord_start, len(lines)):
                    line = lines[i].strip()
                    if not line or "DEMAND_SECTION" in line:
                        break

                    parts = line.split()
                    if len(parts) == 3:
                        node_id = int(parts[0])
                        x = float(parts[1])
                        y = float(parts[2])
                        coordinates[node_id] = (x, y)

            # 解析需求
            if demand_start != -1:
                for i in range(demand_start, len(lines)):
                    line = lines[i].strip()
                    if not line:
                        break

                    parts = line.split()
                    if len(parts) == 2:
                        node_id = int(parts[0])
                        demand = int(parts[1])
                        demands[node_id] = demand

            return {
                "instance_id": instance_id,
                "num_nodes": num_nodes,
                "num_vehicles": num_vehicles,
                "capacity": capacity,
                "coordinates": coordinates,
                "demands": demands,
            }

        except (ValueError, IndexError) as e:
            print(f"解析实例 {instance_id} 时出错: {e}")
            return None

    def get_instance(self, instance_id):
        """获取指定实例的数据"""
        for instance in self.instances:
            if instance["instance_id"] == instance_id:
                return instance
        return None

    def print_instance_summary(self):
        """打印所有实例的摘要信息"""
        print("CVRP实例摘要:")
        print("=" * 60)
        for instance in self.instances:
            print(f"实例 {instance['instance_id']}:")
            print(f"  节点数: {instance['num_nodes']}")
            print(f"  车辆数: {instance['num_vehicles']}")
            print(f"  容量: {instance['capacity']}")

            # 计算总需求
            total_demand = sum(
                demand
                for node_id, demand in instance["demands"].items()
                if node_id != 1
            )
            print(f"  总需求: {total_demand}")
            print(
                f"  理论最少车辆: {(total_demand + instance['capacity'] - 1) // instance['capacity']}"
            )
            print("-" * 40)


if __name__ == "__main__":
    # 测试数据解析
    import os

    parser = CVRPDataParser()
    # 获取正确的数据文件路径
    current_dir = os.path.dirname(os.path.abspath(__file__))
    data_file = os.path.join(
        os.path.dirname(os.path.dirname(current_dir)), "CVRP-test-5.txt"
    )
    instances = parser.parse_file(data_file)
    parser.print_instance_summary()
