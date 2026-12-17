# DS2 Skylight

给 Ganaboy2k 的 [DS2 Lighting Engine](https://www.nexusmods.com/darksouls2/mods/1146) 路径追踪增加少量漫反射天光。只适配脚本列出的两个原始 DXBC 指纹。无需额外 DLL，不分发游戏着色器。

退出游戏后，在 Windows 的本目录用 Python 3 运行。第二个参数是线性增益，传 0 恢复原文件。修改后用原启动器启动。

```powershell
$game = 'A:\SteamLibrary\steamapps\common\Dark Souls II Scholar of the First Sin\Game'
python .\Skylight.py $game 0.003
python .\Skylight.py $game 0
```

第一行命令设置目录，第二行安装，第三行仅在需要撤回时运行。原文件在 `Game\Skylight\Original`，升级 DS2LE 前先还原。脚本从备份重新生成，重复安装不叠加。遇到未知版本停止。

## 计算和限制

在 `gi_resolve_path_tracer.cpo` 和 `gi_resolve_half_res_path_tracer.cpo` 的原有条件天光分支前，沿法线采样 `SkyReflectionCapture` 的 mip 6，逐通道限制到 1 至 2，再乘以非金属漫反射底色、法线半球权重 `0.75 + 0.25 * N.y` 和增益，累加到 `DiffuseCompositeOutput.rgb`。不改镜面输出、背景早退、曝光或 UI。增益以探针原始值为单位，和 UE 滑条没有数值对应关系。

借鉴 Epic 的 [Skylight Leaking](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Engine/Engine/FPostProcessSettings/LumenSkylightLeaking?application_version=5.5) 和 qiutang98 的 [chord](https://github.com/qiutang98/chord/blob/HEAD/install/resource/shader/gi_raytracing.hlsli) 的补光思路。DXBC 长度编码参考 [vkd3d-proton](https://github.com/HansKristian-Work/vkd3d-proton/blob/master/libs/vkd3d-shader/checksum.c)。

补光不随逐帧 AO 波动，没有按射线长度控制衰减。天空探针全黑时仍有中性补光，室外也可能变亮。本机另将 DS2LE 的 film_grain_amount、post_tonemapping_sharpening 和 texture_lod_bias 设为 0。脚本只改着色器，不自动还原这三项。已验证两种变体可由 D3D11 创建、游戏加载并读档、测试副本可逐字节还原。洞穴读档后，0.003 能看清角色和岩壁。测试同时调整过上述三项设置，无法单独归因。一次测试中出现 HIP 719 错误和黑屏，恢复窗口时 DS2LE 记录崩溃。原因未确定。未验证长期稳定性和性能开销。
