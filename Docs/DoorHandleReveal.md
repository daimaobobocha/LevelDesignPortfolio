# 门把手首次互动显色

- 游戏开始时，所有房门的把手使用黑色材质；进入交互范围或在远处按 E 都不会提前显色。
- 玩家在原有门交互范围内按 E，先恢复该门把手原始材质，再执行原来的开门或拒绝逻辑。开门成功、需要钥匙、不能从这一侧打开，都计为第一次互动。
- 显色记录按门实例保存，本次游戏中离开、返回和重复操作都不会变回黑色。重新开始关卡时重置。
- 钥匙解锁仍沿用原有可见性和红绿状态逻辑；未互动的门即使先被钥匙解锁，把手也保持黑色，直到玩家操作它。
- 保留两侧各自的原始材质，不改变门锁编号、碰撞箱、提示文字、地图 UI 或门板材质。

共享蓝图为 `/Game/Actors/BP_Door`、`BP_Door2`、`BP_Door_OneSide`、`BP_Door_WithKey`，因此两个关卡同步使用。无把手的隐藏门 `BP_Door1` 无须添加显色逻辑。

蓝图增加 `InitializeHandleColors`、`RevealHandleColors` 函数：BeginPlay 缓存各把手 Material 0 后设黑色，原 E Pressed 执行链前插入一次性恢复。实际运行仅使用标准蓝图节点，编辑器中仍显示原始材质，方便布置。

编辑器生成工具：`-run=MapBlueprintAuthoring -DoorHandleReveal -EnablePlugins=MapBlueprintAuthoring`。只修改上述四个共享蓝图，执行前应保存关闭编辑器并备份资产。

验证脚本：`Tools/DoorPrompt/test_handle_reveal.py`，灰盒使用 `-HandleGraybox`。测试通过真实 E 输入检查交互与拒绝行为，通过调用原有 Unlock 事件模拟钥匙通知；这是专项验证，不是拾取钥匙全流程测试。报告与截图保存在仓库外 `%TEMP%/RE01_HandleReveal_*`。
