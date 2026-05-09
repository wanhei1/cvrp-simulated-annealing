@echo off
echo ============================================
echo    CVRP模拟退火求解器 - 快速启动
echo ============================================
echo.
echo 选择运行模式：
echo 1. 快速验证（单个实例）
echo 2. 完整测试（所有实例）
echo 3. 交互式求解
echo.
set /p choice=请输入选择(1-3): 

if "%choice%"=="1" (
    echo.
    echo 正在运行快速验证...
    python quick_verify.py
) else if "%choice%"=="2" (
    echo.
    echo 正在运行完整测试...
    python test_improved.py
) else if "%choice%"=="3" (
    echo.
    echo 启动交互式求解器...
    python -c "from cvrp_solver_improved import CVRPSolver; solver = CVRPSolver(); solver.parse_instance('CVRP-test-5.txt'); print('求解器已加载，使用solver.solve()开始求解'); import code; code.interact(local=locals())"
) else (
    echo 无效选择！
)

echo.
pause
