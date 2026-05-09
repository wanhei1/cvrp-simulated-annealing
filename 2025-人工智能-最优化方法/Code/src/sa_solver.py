import numpy as np
from utils import parse_cvrp_data, calculate_total_distance, perturb_solution

# 主函数：模拟退火算法求解CVRP
# 参数说明见下方注释

def solve_cvrp(data, max_iter=10000, init_temp=1000, alpha=0.995, min_temp=1e-3, log_interval=500):
    """
    使用模拟退火算法求解带容量限制的车辆路径问题（CVRP）。
    参数:
        data: 输入数据字符串，包含节点数、车辆数、容量、坐标、需求等
        max_iter: 最大外层迭代次数（温度更新次数）
        init_temp: 初始温度，温度越高越容易接受较差解
        alpha: 降温系数，每轮温度乘以alpha，控制降温速度
        min_temp: 最小温度，低于该温度停止退火
        log_interval: 日志输出间隔（多少轮输出一次日志）
    返回:
        dict, 包含最优路径、各路径距离、总距离和日志
    """
    # 解析输入数据，获取坐标、需求、车辆数、容量、仓库编号
    coords, demands, vehicle_count, capacity, depot = parse_cvrp_data(data)
    n = len(demands)  # 客户点数量+1（含仓库）
    # 生成初始解（贪心+随机）
    solution = initial_solution(demands, vehicle_count, capacity)
    # 记录当前最优解和最优距离
    best_solution = [route[:] for route in solution]
    best_distance = calculate_total_distance(best_solution, coords)
    # 当前解和距离
    curr_solution = [route[:] for route in solution]
    curr_distance = best_distance
    temp = init_temp  # 当前温度
    iter_count = 0    # 迭代计数
    log = []          # 日志列表，记录收敛过程
    # 外层循环：温度逐步降低
    while temp > min_temp and iter_count < max_iter:
        # 内层循环：在当前温度下多次扰动解
        for _ in range(100):
            # 路径扰动，生成新解
            new_solution = perturb_solution(curr_solution, demands, capacity)
            # 计算新解的总距离
            new_distance = calculate_total_distance(new_solution, coords)
            delta = new_distance - curr_distance
            # 模拟退火接受准则：更优解必接受，较差解有概率接受
            if delta < 0 or np.random.rand() < np.exp(-delta / temp):
                curr_solution = [route[:] for route in new_solution]
                curr_distance = new_distance
                # 如果新解更优则更新最优解
                if curr_distance < best_distance:
                    best_solution = [route[:] for route in curr_solution]
                    best_distance = curr_distance
        # 日志输出
        if iter_count % log_interval == 0:
            print(f"[迭代 {iter_count}] 温度: {temp:.4f} 当前最优距离: {best_distance:.2f}")
        log.append((iter_count, temp, best_distance))
        temp *= alpha  # 降温
        iter_count += 1
    # 统计每条路径的距离
    route_distances = [calculate_total_distance([route], coords) for route in best_solution]
    return {
        'routes': best_solution,           # 最优路径（每辆车的客户访问顺序）
        'route_distances': route_distances,# 每条路径的距离
        'total_distance': best_distance,   # 总距离
        'log': log                        # 收敛日志
    }

# 生成初始解：贪心+随机分配客户到车辆
# 保证每辆车不超载

def initial_solution(demands, vehicle_count, capacity):
    """
    生成初始解：贪心法将客户分配到车辆，保证不超载。
    参数：
        demands: 各节点需求量列表
        vehicle_count: 车辆数
        capacity: 车辆最大容量
    返回：
        routes: 每辆车的客户访问顺序（含仓库）
    """
    n = len(demands)
    customers = list(range(1, n))  # 客户编号（不含仓库0）
    np.random.shuffle(customers)    # 随机打乱客户顺序
    routes = [[] for _ in range(vehicle_count)]  # 每辆车的客户列表
    loads = [0] * vehicle_count    # 每辆车当前载重
    for c in customers:
        for i in range(vehicle_count):
            # 如果当前车辆还能装下该客户需求，则分配给该车
            if loads[i] + demands[c] <= capacity:
                routes[i].append(c)
                loads[i] += demands[c]
                break
    # 每条路径首尾加上仓库（0）
    for route in routes:
        route.insert(0, 0)
        route.append(0)
    return routes
