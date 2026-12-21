# 桌面手电拾取物

现有 `/Game/Actors/BP_FlashLight` 现在使用专门制作的手电网格：防滑握柄、尾盖、金属灯头、镜片与顶部按钮。灯头向前投射 SpotLight，并附带渐淡的透明光束。视觉资产位于 `/Game/Gameplay/Flashlight/`。

两个关卡都把原有唯一的手电 Actor 横放在原房间靠墙桌面上：世界位置 `(400,1410,309.6)`，Yaw `-145`。桌面为原有 `Brush_286`，顶部 Z=305；没有新增桌子或替换地图。保存时核验除手电外所有 Actor 的数量和变换未变。

玩家站在桌边，准心对准手电，摄像机到可见表面不超过 150 cm 时显示 `press E`。按 E 重新验证视线和距离，提示立即隐藏；约 0.2 秒后整个拾取物及其灯光、光束消失，玩家才获得手电。碰到、仅瞄准、超距或未对准时不会拾取。

外观、提示和 E 输入保留在 `BP_FlashLight` 蓝图。蓝图通过现有 `DarkAreaFlashlightComponent.RequestFlashlightPickup` 小接口请求原有延迟拾取逻辑；该接口再次校验摄像机射线、对象和重复请求。带 `FlashlightInteractPickup` 标签的新版拾取物不走旧的接触拾取分支。保留角色蓝图、父类及身上的原 SpotLight。

拾取后仍按原规则控制玩家灯光：任意暗区 Box 内开灯，接缝/重叠区持续亮，离开全部暗区后等待 0.15 秒再次确认才关闭，额外开灯条件保持有效。

验证工具：

- `Tools/DeathCheckpoint/test_flashlight_pickup.py`：每图 20 项真实 PIE 检查，涵盖外观组件、桌面高度、瞄准/距离、非自动触碰拾取、0.2 秒延迟、拾取销毁、原玩家灯光、二楼右转暗区与离区延迟；两图均通过。截图保存在系统临时目录，路径在 `Saved/FlashlightPickup/test_*.json` 中。
- `Tools/DeathCheckpoint/test_start_to_garage.py`：两图均正常步行到桌边按 E 拾取，再拿两把钥匙，打开车库入口并进入；不传送或强制解锁。最终报告位于 `Saved/ProgressionTest/result_*.json`，本次日志位于 `Saved/FlashlightPickup/progression_*.log`。
- `Source/RE01/Tests/DarkAreaFlashlightTests.cpp`：状态机与真实资产集成测试已适配新的交互请求，3 项全部通过，0 失败、0 测试警告。报告为 `Saved/FlashlightPickup/Automation/index.json`。

制作工具为 `GenerateFlashlightPickup.inl`、`place_flashlight_table.py`、`tune_flashlight_materials.py`。工程与编辑器工具已编译，BP_FlashLight 编译 0 错误、0 警告。
