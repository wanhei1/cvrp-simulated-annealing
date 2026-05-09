import numpy as np

# 解析CVRP数据文件，提取节点坐标、需求、车辆数、容量等
def parse_cvrp_data(data):
    # 过滤掉空行和分隔符行
    lines = [l for l in data.strip().split('\n') if l.strip() and not l.strip().startswith('+')]
    idx = 0
    # 跳过无关行，找到第一个有效实例的节点和车辆数
    while idx < len(lines) and not lines[idx].strip().replace(' ', '').isdigit():
        idx += 1
    n, m = map(int, lines[idx].split())  # n+1个节点，m辆车
    idx += 1
    # 兼容 CAPACITY : 35 或 35
    if idx < len(lines) and 'CAPACITY' in lines[idx]:
        capacity = int(lines[idx].split(':')[-1].strip())
        idx += 1
    else:
        capacity = int(lines[idx])
        idx += 1
    # 跳到 NODE_COORD_SECTION
    while idx < len(lines) and 'NODE_COORD_SECTION' not in lines[idx]:
        idx += 1
    idx += 1
    coords = []
    # 读取每个节点的坐标（编号 x y），遇到非数据行提前终止
    for _ in range(n+1):
        if idx >= len(lines) or 'DEMAND_SECTION' in lines[idx]:
            break
        parts = lines[idx].split()
        # 坐标行格式：编号 x y
        if len(parts) >= 3:
            coords.append((float(parts[1]), float(parts[2])))
        else:
            coords.append((0.0, 0.0))
        idx += 1
    # 跳到 DEMAND_SECTION
    while idx < len(lines) and 'DEMAND_SECTION' not in lines[idx]:
        idx += 1
    idx += 1
    demands = []
    # 读取每个节点的需求量（编号 需求），遇到非数据行提前终止
    for _ in range(n+1):
        if idx >= len(lines):
            break
        parts = lines[idx].split()
        # 需求行格式：编号 需求
        if len(parts) >= 2:
            demands.append(int(parts[1]))
        else:
            demands.append(0)
        idx += 1
    # 若数据不足，补齐
    while len(coords) < n+1:
        coords.append((0.0, 0.0))
    while len(demands) < n+1:
        demands.append(0)
    depot = 0  # 仓库编号为0
    return coords, demands, m, capacity, depot

# 计算一组路径的总距离
# routes: [[0, 2, 5, 0], [0, 3, 4, 0], ...]
# coords: 节点坐标列表
def calculate_total_distance(routes, coords):
    def dist(a, b):
        # 计算节点a和b的欧氏距离
        if a >= len(coords) or b >= len(coords):
            return 0
        return np.linalg.norm(np.array(coords[a]) - np.array(coords[b]))
    total = 0
    for route in routes:
        for i in range(len(route)-1):
            total += dist(route[i], route[i+1])  # 累加每段距离
    return total

# 路径扰动：随机交换或插入客户，生成新解
# 保证扰动后不超载
def perturb_solution(routes, demands, capacity):
    import copy
    new_routes = copy.deepcopy(routes)
    if np.random.rand() < 0.5:
        # 交换两个客户
        r1, r2 = np.random.choice(len(new_routes), 2, replace=False)
        # 只有路径长度大于2（含仓库）才可交换
        if len(new_routes[r1]) > 2 and len(new_routes[r2]) > 2:
            i = np.random.randint(1, len(new_routes[r1])-1)
            j = np.random.randint(1, len(new_routes[r2])-1)
            c1, c2 = new_routes[r1][i], new_routes[r2][j]
            # 检查交换后两车载重是否超载
            load1 = sum(demands[x] for x in new_routes[r1][1:-1]) - demands[c1] + demands[c2]
            load2 = sum(demands[x] for x in new_routes[r2][1:-1]) - demands[c2] + demands[c1]
            if load1 <= capacity and load2 <= capacity:
                new_routes[r1][i], new_routes[r2][j] = c2, c1
    else:
        # 插入操作：将一个客户从一条路径插入到另一条
        r1, r2 = np.random.choice(len(new_routes), 2, replace=False)
        if len(new_routes[r1]) > 2:
            i = np.random.randint(1, len(new_routes[r1])-1)
            c = new_routes[r1].pop(i)
            load2 = sum(demands[x] for x in new_routes[r2][1:-1]) + demands[c]
            if load2 <= capacity:
                j = np.random.randint(1, len(new_routes[r2]))
                new_routes[r2].insert(j, c)
            else:
                new_routes[r1].insert(i, c)  # 插入失败则还原
    return new_routes
