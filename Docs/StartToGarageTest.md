# 开局到车库流程测试

## 当前测试路线

运行 `Tools/DeathCheckpoint/test_start_to_garage.py`。从开始菜单步行入屋，经过侧室、大厅、手电房与楼梯，上二楼取钥匙，回一楼打开锁门。随后在保险箱前按 F，先验证英文错误提示，再输入正确密码，按 E 取出车库钥匙并进入车库。两张图中的手电和二楼钥匙位置不同，测试按物件位置选择路线。每次运行的地图截图和结果写入系统临时目录下独立的 `RE01_GaragePlaytest_*` 文件夹。

## 旧版柜上钥匙测试（历史记录）

两个关卡均通过完整流程：开始菜单 → 入屋 → 拿手电 → 上二楼 → 按 E 拾取 KeyIndex 1 → 返回一楼打开对应锁门 → 站在柜子旁按 E 拾取 KeyIndex 0 → 按 E 打开车库入口 → 走入车库。全程正常步行，不需要跳柜子，没有传送或强制解锁。

手电更新为桌面模型后，已再次在两图从新开局跑通同一路线。现在从 `(400,1310)` 附近对准桌上手电按 E 拾取；结果保存在同一结果 JSON，本次运行日志为 `Saved/FlashlightPickup/progression_main.log` 与 `progression_graybox.log`。

共享 `BP_Key` 已改为准心对准、可见表面在 150 cm 内按 E 拾取；触碰不再自动拾取。拾取前重新检查射线，设置防重复标记并隐藏提示，再复用原有 KeyIndex 解锁链和 0.2 秒销毁延迟。运行逻辑仍为蓝图。

车库钥匙保留主关卡 `(1720,1350,260)` 的柜上放置，灰盒关卡同步此变换。`key_sync.json` 验证两图位置及编号一致，并检查灰盒其他 Actor 的变换和数量不变；未替换关卡或材质。

交互回归检查每图 11 项、共 22 项全部通过：未对准、超出距离、隔着障碍物时 E 不拾取；身体触碰和仅瞄准都不自动拾取；有效瞄准按 E 后钥匙销毁，只有匹配 KeyIndex 的门解锁。报告为 `Saved/ProgressionTest/interaction_LVL_LevelBuild.json` 和 `interaction_LVL_LevelBuild_Graybox.json`。

## 修复前结果（历史记录）

- `LVL_LevelBuild_Graybox`：通过。开始菜单 → 进入房子 → 拿手电 → 上二楼 → 经阳台及单向门拿 KeyIndex 1 → 返回一楼打开锁门 → 拿 KeyIndex 0 → 按 E 打开车库入口并走入车库。
- `LVL_LevelBuild`：未通过完整流程。前述路线可以推进到一楼钥匙房，但柜子上的 KeyIndex 0 未能拾取，车库仍未解锁。正常步行被柜体挡住；另测试了短按跳跃、持续跳跃同时向前移动，后一种越过柜边后再次被挡住。此结果不证明所有可能路线均无法拾取，但足以说明当前测试路线不顺畅。

## 修复前复现的问题

1. 两个关卡的钥匙都有 `press E` 提示，但通过玩家输入栈按下/松开 E 后，钥匙仍存在。现有拾取行为依赖接触。灰盒关卡随后步行接触钥匙，钥匙消失，车库成功解锁。
2. 两个关卡的车库钥匙位置没有同步。主关卡 Actor 位置 `(1720, 1350, 260)`，在柜子上；灰盒原先为 `(1840, 1240, 240)`，步行可以接触。两者 KeyIndex 都为 0。
3. 主关卡最后一次跳跃的角色中心从 Z=298.15 升到 Z=389.91；停止推进时位于约 `(1679.64, 1349.55, 389.91)`，游戏未暂停，移动模式为 Walking，钥匙仍存在，车库 `Unlocked?` 为 false。

## 方法与范围

在 UE 5.6 的真实 PIE 游戏世界中分别从新开局运行，开启离屏渲染并查看截图。路线使用角色正常移动输入，保留移动组件与碰撞；门交互和跳跃使用玩家输入栈的 E/SpaceBar 按下与松开。没有传送、直接解锁、直接调用拾取事件或修改碰撞。开始按钮通过现有菜单的 Enter 处理函数触发。

门打开由实际门体碰撞状态核验，拾取由钥匙 Actor 消失核验，最后核验角色已进入车库范围。这里测试的是房子通往车库的锁门，不是外侧卷帘门。自动路线不等于人工盲玩，也未穷举所有交互方向。

工具包括 `Tools/DeathCheckpoint/inspect_progression.py`、`test_start_to_garage.py`、`sync_garage_key.py`，以及编辑器插件 `MenuValidationLibrary` 的玩家输入适配器。编辑器插件编译成功，修改后的 BP_Key 编译为 0 错误、0 警告。本次保存了共享钥匙蓝图和灰盒地图的钥匙变换，主关卡使用相同的共享蓝图。

结果文件：

- `Saved/ProgressionTest/result_LVL_LevelBuild.json`
- `Saved/ProgressionTest/result_LVL_LevelBuild_Graybox.json`
- 修复后运行日志 `Saved/ProgressionTest/fixed_main.log` 和 `fixed_graybox.log`

截图保存在仓库之外的系统临时目录 `RE01_GaragePlaytest_*`，具体路径记录于结果 JSON。本次未录制视频。

两份最终运行日志未检出 `Accessed None`、`Blueprint Runtime Error` 或 `Fatal error`。仍有矩阵不可逆及虚拟阴影贴图溢出日志，因此不把流程测试通过解读为项目完全无错误。
