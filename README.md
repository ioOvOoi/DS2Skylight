# DS2 Skylight · 原罪学者路径追踪暗部补光

《黑暗之魂 II：原罪学者》的部分洞穴在开启路径追踪后，岩壁、地面和角色轮廓会暗到难以辨认。这个辅助 Mod 在全局光照合成时补入少量漫反射天光，即使洞穴里的天空探针接近全黑，也能看清脚下的路。它不提高全屏曝光，不负责降噪，也不依赖神经渲染或无缝联机。

## 安装与还原

给 Ganaboy2k 的 [DS2 Lighting Engine](https://www.nexusmods.com/darksouls2/mods/1146) 路径追踪增加少量漫反射天光。只适配脚本列出的两个原始 DXBC 指纹。无需额外 DLL，不分发游戏着色器。

退出游戏后，在 Windows 的本目录用 Python 3 运行。第二个参数是线性增益，传 0 恢复原文件。修改后用原启动器启动。

```powershell
$game = 'A:\SteamLibrary\steamapps\common\Dark Souls II Scholar of the First Sin\Game'
python .\Skylight.py $game 0.003
```

把 `$game` 改成包含 `DarkSoulsII.exe` 的目录。建议从 `0.003` 开始。旧版无 AO 补光在 `0.03` 时容易削弱接触阴影。增益范围为 0 到 1，增益提高十倍不代表屏幕亮度也提高十倍。

退出游戏后运行 `python .\Skylight.py $game 0` 撤回补丁。原文件在 `Game\Skylight\Original`，升级 DS2LE 前先还原。脚本从备份重新生成，重复安装不叠加。遇到未知版本停止。

## 计算和限制

在 `gi_resolve_path_tracer.cpo` 和 `gi_resolve_half_res_path_tracer.cpo` 的原有条件天光分支前，沿法线采样 `SkyReflectionCapture` 的 mip 6，逐通道限制到 1 至 2，再乘以非金属漫反射底色、法线半球权重 `0.75 + 0.25 * N.y` 、漫反射 AO 可见度和增益，累加到 `DiffuseCompositeOutput.rgb`。不改镜面输出、背景早退、曝光或 UI。增益以探针原始值为单位，和 UE 滑条没有数值对应关系。

借鉴 Epic 的 [Skylight Leaking](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Engine/Engine/FPostProcessSettings/LumenSkylightLeaking?application_version=5.5) 和 qiutang98 的 [chord](https://github.com/qiutang98/chord/blob/HEAD/install/resource/shader/gi_raytracing.hlsli) 的补光思路。DXBC 长度编码参考 [vkd3d-proton](https://github.com/HansKristian-Work/vkd3d-proton/blob/master/libs/vkd3d-shader/checksum.c)。

补光使用原天光分支读取的 AO 可见度，完全遮挡处不补光。AO 波动可能影响补光，未按射线长度控制衰减。天空探针全黑时仍可提供中性补光，室外也可能变亮。本机另将 DS2LE 的 film_grain_amount、post_tonemapping_sharpening 和 texture_lod_bias 设为 0。脚本只改着色器，不自动还原这三项。以下为旧版无 AO 补光的测试记录。已验证两种变体可由 D3D11 创建、游戏加载并读档、测试副本可逐字节还原。洞穴读档后，0.003 能看清角色和岩壁。测试同时调整过上述三项设置，无法单独归因。一次测试中出现 HIP 719 错误和黑屏，恢复窗口时 DS2LE 记录崩溃。原因未确定。未验证长期稳定性和性能开销。
