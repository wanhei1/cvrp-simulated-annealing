# 导入必要的模块
import time
from suanfa import simulated_annealing  # 模拟退火算法
from huatu import plot_convergence, plot_routes  # 绘图函数


def read_instance(filename, instance_id):
    """从文件中读取指定的CVRP实例数据"""
    # 打开并读取文件内容
    with open(filename, "r", encoding="utf-8") as f:
        lines = f.readlines()

    # 初始化数据结构
    instances = []
    current_instance = None
    current_section = None

    # 逐行解析文件内容
    for line in lines:
        line = line.strip()
        if not line:
            continue

        # 识别新实例的开始
        if line.startswith("instance"):
            if current_instance:
                instances.append(current_instance)
            current_instance = {"id": int(line.split()[1]), "nodes": [], "demands": []}
            current_section = None
        elif line.startswith("CAPACITY") and current_instance:
            current_instance["capacity"] = int(line.split()[-1])
        elif line.startswith("NODE_COORD_SECTION"):
            current_section = "nodes"
        elif line.startswith("DEMAND_SECTION"):
            current_section = "demands"
        elif line.startswith("+++++++++++++++++++++++++++++"):
            if current_instance:
                instances.append(current_instance)
                current_instance = None
            current_section = None
        else:
            parts = line.split()
            if len(parts) >= 3 and current_section == "nodes" and current_instance:
                try:
                    x = int(parts[1])
                    y = int(parts[2])
                    current_instance["nodes"].append((x, y))
                except (ValueError, IndexError):
                    continue
            elif len(parts) >= 2 and current_section == "demands" and current_instance:
                try:
                    demand = int(parts[1])
                    current_instance["demands"].append(demand)
                except (ValueError, IndexError):
                    continue

    # 处理文件末尾的最后一个实例
    if current_instance:
        instances.append(current_instance)

    # 根据instance_id查找并返回对应的实例数据
    for instance in instances:
        if instance["id"] == instance_id:
            depot = instance["nodes"][0]
            customers = [
                (
                    instance["nodes"][i][0],
                    instance["nodes"][i][1],
                    instance["demands"][i],
                )
                for i in range(1, len(instance["nodes"]))
            ]
            return depot, customers, instance["capacity"]

    raise ValueError(f"Instance {instance_id} not found in {filename}")


def main():
    """主函数：运行所有CVRP实例的模拟退火算法"""
    config = "config.json"

    print("CVRP 模拟退火算法 - 运行所有实例")
    print("=" * 50)

    # 循环运行所有实例（0到5）
    for instance_id in range(6):
        try:
            print(f"\n=== 实例 {instance_id} ===")
            depot, customers, capacity = read_instance("CVRP-test-5.txt", instance_id)

            print(f"仓库位置: {depot}")
            print(f"客户数量: {len(customers)}")
            print(f"车辆容量: {capacity}")

            start_time = time.time()
            best_solution, best_distance, distances = simulated_annealing(
                depot, customers, capacity, config
            )
            end_time = time.time()

            print(f"最优距离: {best_distance}")
            print(f"计算时间: {end_time - start_time:.2f} 秒")
            print(f"使用车辆数: {len([route for route in best_solution if route])}")

            # 显示每条路径的详细信息
            for i, route in enumerate(best_solution):
                if route:
                    total_demand = sum(customer[2] for customer in route)
                    route_str = " -> ".join(
                        [f"({c[0]},{c[1]},需求{c[2]})" for c in route]
                    )
                    print(
                        f"路径 {i + 1}: {route_str} (总需求: {total_demand}/{capacity})"
                    )

            # 为每个实例生成独立的可视化图像
            plot_convergence(
                range(len(distances)),
                distances,
                f"convergence_instance_{instance_id}.png",
            )
            plot_routes(
                depot, customers, best_solution, f"routes_instance_{instance_id}.png"
            )

        except Exception as e:
            print(f"实例 {instance_id} 运行失败: {e}")

    print("\n所有实例运行完成！")
    print("图像文件已保存:")
    for i in range(6):
        print(f"  - convergence_instance_{i}.png")
        print(f"  - routes_instance_{i}.png")


# 程序入口点
if __name__ == "__main__":
    main()
