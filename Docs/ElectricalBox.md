# 外门配电箱

- 配电箱位于原编号 0 的东侧外门 `BP_Door_WithKey_C_2` 旁，安装在房间内侧墙面。两个关卡 `/Game/LVL_LevelBuild`、`/Game/LVL_LevelBuild_Graybox` 均为位置 `(1959.5, -25, 350)`、Yaw 180°。
- 共享蓝图 `/Game/Props/ElectricalBox/BP_ElectricalBox`；Outliner 标签 `Electrical Box - Main Exit`，文件夹 `Props/Electrical`。
- 金属箱体约 52 厘米宽、72 厘米高、18 厘米深，带雨檐、铰链、锁扣、电气警示三角标、标签、通风槽和两根回墙走线管。箱体有碰撞，细节无碰撞；门板挂在独立的 `PanelHinge` 下。
- 小门用两条斜贴的黄色胶带封住。准心对准配电箱、无遮挡且距离不超过 2 米时，显示 `press F to open`；按 F 会重新检查射线，移除胶带，并用约 0.5 秒将小门向外打开至 105°，露出两排共 12 个断路器及总开关。
- 开门后提示消失，保持打开；重复 F 不重复触发。门板打开时关闭自身碰撞，箱体的背板与四周仍有碰撞。运行逻辑是配电箱蓝图中的 `RefreshInteraction`、`TryOpenPanel` 和 Tick 门轴动画，只有正在瞄准且未打开的箱子启用 F 输入。
- 当前只实现开箱，内部断路器尚未接供电或外门控制；外门仍为编号 0，车库独占编号 2。
- `GenerateElectricalBox.inl` 仅用于编辑器生成蓝图、美术资产；项目运行无需该编辑器插件。`place_electrical_box.py` 先备份两个关卡，再独立放置，验证其他 Actor 的位置、材质及门/钥匙编号不变。
- `check_electrical_box.py` 在两个已保存关卡中运行 PIE，检查远近视角、门前步行、原锁门提示；仅在临时 PIE 中调用匹配编号解锁，以检查开门及玩家胶囊双向通过门洞。运行时解锁不保存到关卡。
- 结果见 `Saved/ElectricalBox/placement.json`、`check_*.json`；游戏截图保存在报告记录的仓库外临时目录。
- 交互升级由 `GenerateElectricalBoxInteraction.inl`（commandlet 参数 `-ElectricalBoxInteraction`）写入共享蓝图，两个关卡自动使用同一逻辑。`check_electrical_box_interaction.py` 分别测试实际 F 开门、黄色胶带移除、距离/瞄准/遮挡限制、E 不触发、门轴动画与重复按键、邻近密码箱 F 交互及开箱后门前通行。报告为 `Saved/ElectricalBox/interaction_LVL*.json`。
