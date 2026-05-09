import os
from zuiyouhua import jiexi_wenti_wenjian, MoniTuihuoQiuJieQi
import csv

dai_qiujie_wenjian = "CVRP-test-5.txt"
shuchu_wenjian_jia = "result"
if not os.path.exists(shuchu_wenjian_jia):
    os.makedirs(shuchu_wenjian_jia)

# 默认参数（来自zuiyouhua.py）
DEFAULT_CHU_SHI_WEN_DU = 10000.0
DEFAULT_ZUI_ZHONG_WEN_DU = 1e-3
DEFAULT_JIANG_WEN_XI_SHU = 0.98
DEFAULT_MEI_WEN_DU_DIEDAI_CI_SHU = 200

# 单变量实验的参数范围
CHU_SHI_WEN_DU_list = [100000, 50000, 10000, 5000, 1000]
ZUI_ZHONG_WEN_DU_list = [1e-4, 1e-3, 1e-2, 1e-1, 1e-0]
JIANG_WEN_XI_SHU_list = [0.995, 0.99, 0.98, 0.95, 0.9]
MEI_WEN_DU_DIEDAI_CI_SHU_list = [400, 300, 200, 100, 10]

# 创建单变量实验的参数组合
param_grid = []

# 实验1: 改变初始温度，其他参数保持默认
for chu_shi_wen_du in CHU_SHI_WEN_DU_list:
    param_grid.append(
        (
            chu_shi_wen_du,
            DEFAULT_ZUI_ZHONG_WEN_DU,
            DEFAULT_JIANG_WEN_XI_SHU,
            DEFAULT_MEI_WEN_DU_DIEDAI_CI_SHU,
            "初始温度",
        )
    )

# 实验2: 改变最终温度，其他参数保持默认
for zui_zhong_wen_du in ZUI_ZHONG_WEN_DU_list:
    param_grid.append(
        (
            DEFAULT_CHU_SHI_WEN_DU,
            zui_zhong_wen_du,
            DEFAULT_JIANG_WEN_XI_SHU,
            DEFAULT_MEI_WEN_DU_DIEDAI_CI_SHU,
            "最终温度",
        )
    )

# 实验3: 改变降温系数，其他参数保持默认
for jiang_wen_xi_shu in JIANG_WEN_XI_SHU_list:
    param_grid.append(
        (
            DEFAULT_CHU_SHI_WEN_DU,
            DEFAULT_ZUI_ZHONG_WEN_DU,
            jiang_wen_xi_shu,
            DEFAULT_MEI_WEN_DU_DIEDAI_CI_SHU,
            "降温系数",
        )
    )

# 实验4: 改变每温度迭代次数，其他参数保持默认
for mei_wen_du_diedai_ci_shu in MEI_WEN_DU_DIEDAI_CI_SHU_list:
    param_grid.append(
        (
            DEFAULT_CHU_SHI_WEN_DU,
            DEFAULT_ZUI_ZHONG_WEN_DU,
            DEFAULT_JIANG_WEN_XI_SHU,
            mei_wen_du_diedai_ci_shu,
            "每温度迭代次数",
        )
    )

print(f"--- 开始解析文件: {dai_qiujie_wenjian} ---")
try:
    suoyou_shili = jiexi_wenti_wenjian(dai_qiujie_wenjian)
    print(f"成功解析 {len(suoyou_shili)} 个问题实例。\n")
except FileNotFoundError:
    print(f"错误: 文件 '{dai_qiujie_wenjian}' 未找到。请确保文件在正确的路径下。")
    exit()
except Exception as e:
    print(f"解析文件时发生错误: {e}")
    exit()

results = []
for idx, (
    CHU_SHI_WEN_DU,
    ZUI_ZHONG_WEN_DU,
    JIANG_WEN_XI_SHU,
    MEI_WEN_DU_DIEDAI_CI_SHU,
    bian_hua_canshu,
) in enumerate(param_grid):
    print(f"\n==== 实验 {idx + 1} / {len(param_grid)} ====")
    print(f"变化参数: {bian_hua_canshu}")
    print(
        f"参数: 初始温度={CHU_SHI_WEN_DU}, 最终温度={ZUI_ZHONG_WEN_DU}, 降温系数={JIANG_WEN_XI_SHU}, 每温度迭代次数={MEI_WEN_DU_DIEDAI_CI_SHU}"
    )
    for shili in suoyou_shili:
        print(f"  求解: {shili.mingcheng}")
        qiujieqi = MoniTuihuoQiuJieQi(
            shili,
            CHU_SHI_WEN_DU,
            ZUI_ZHONG_WEN_DU,
            JIANG_WEN_XI_SHU,
            MEI_WEN_DU_DIEDAI_CI_SHU,
        )
        zui_you_jie_xu_lie, zhaodao_de_zuiyou_chengben, shoulian_lishi = (
            qiujieqi.qiujie()
        )
        results.append(
            {
                "实例": shili.mingcheng,
                "变化参数": bian_hua_canshu,
                "初始温度": CHU_SHI_WEN_DU,
                "最终温度": ZUI_ZHONG_WEN_DU,
                "降温系数": JIANG_WEN_XI_SHU,
                "每温度迭代次数": MEI_WEN_DU_DIEDAI_CI_SHU,
                "最优总距离": zhaodao_de_zuiyou_chengben,
            }
        )
        print(f"    最优总距离: {zhaodao_de_zuiyou_chengben}")


csv_path = os.path.join(shuchu_wenjian_jia, "multi_param_experiment_results.csv")
with open(csv_path, "w", newline="", encoding="utf-8-sig") as f:
    writer = csv.DictWriter(f, fieldnames=results[0].keys())
    writer.writeheader()
    writer.writerows(results)
print(f"\n全部实验完成，结果已保存至: {csv_path}")
