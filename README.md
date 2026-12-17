# DS2 Skylight · 原罪学者路径追踪暗部补光

《黑暗之魂 II：原罪学者》的部分洞穴在开启路径追踪后，岩壁、地面和角色轮廓会暗到难以辨认。这个辅助 Mod 在全局光照合成时补入少量漫反射天光，即使洞穴里的天空探针接近全黑，也能看清脚下的路。它不提高全屏曝光，不负责降噪，也不依赖神经渲染或无缝联机。

**[下载 Windows 安装器 DS2Skylight.exe](https://github.com/ioOvOoi/DS2Skylight/releases/latest/download/DS2Skylight.exe)** · [发行说明](https://github.com/ioOvOoi/DS2Skylight/releases/latest)

## 游戏内对比

| DS2LE 路径追踪原版 | 开启 DS2 Skylight |
| --- | --- |
| ![原版暗走廊](Screenshots/Original.jpg) | ![距离补光后的暗走廊](Screenshots/Skylight.jpg) |

[查看开启后的 2560 × 1440 原图](Screenshots/SkylightFull.png)。以上是封装安装器前的同机位实测，补光增益 0.0015，距离 6。两张预览均为 640 × 360，拍摄时开启了相同的神经渲染设置。可对比右侧柱脚、走廊尽头和地砖。

## 玩家安装与还原

1. 先安装并启用下方链接中的 DS2 Lighting Engine 路径追踪版，然后退出游戏。
2. 下载上方的 EXE，放进 `Game` 文件夹，与 `DarkSoulsII.exe` 放在一起。
3. 双击 `DS2Skylight.exe`，选「是」安装。看到成功提示后照常启动游戏，包括使用 `ds2sc_launcher.exe`。无需安装 Python，也无需每次运行安装器。
4. 要卸载或升级 DS2LE，先退出游戏，再运行安装器选「否」恢复。请保留 `Game\Skylight\Original` 备份目录。直接删除安装器不会撤销效果。

安装器只修改两个本地着色器并保留备份。若版本不匹配，请勿强行覆盖。安装器未进行代码签名。

给 Ganaboy2k 的 [DS2 Lighting Engine](https://www.nexusmods.com/darksouls2/mods/1146) 路径追踪增加少量漫反射天光。只适配脚本列出的两个原始 DXBC 指纹。无需额外 DLL，不分发游戏着色器。

## 自定义参数与开发

仅自定义参数时需要以下命令。退出游戏后，在 Windows 的本目录用 Python 3 运行。第二个参数是线性增益，传 0 恢复原文件。修改后用原启动器启动。

```powershell
$game = 'A:\SteamLibrary\steamapps\common\Dark Souls II Scholar of the First Sin\Game'
python .\Skylight.py $game 0.0015 --distance 6
```

把 `$game` 改成包含 `DarkSoulsII.exe` 的目录。建议从 `0.0015` 开始。`--distance` 默认 6，范围 0.1 到 1000，采用场景单位，未标定为米。距离越大，近处被遮挡表面得到的补光越少。只想保留更多暗部细节可试 4。增益范围为 0 到 1，增益提高十倍不代表屏幕亮度也提高十倍。

退出游戏后运行 `python .\Skylight.py $game 0` 撤回补丁。原文件在 `Game\Skylight\Original`，升级 DS2LE 前先还原。脚本从备份重新生成，重复安装不叠加。遇到未知版本停止。

从源码构建安装器可使用 Python 3.14 和 PyInstaller 6.22.3，运行 `python -m PyInstaller --onefile --windowed --name DS2Skylight Installer.py`。截图使用 Git LFS 存储。

## 计算和限制

在 `gi_resolve_path_tracer.cpo` 和 `gi_resolve_half_res_path_tracer.cpo` 的原有条件天光分支前，沿法线采样 `SkyReflectionCapture` 的 mip 6，逐通道限制到 1 至 2，再乘以非金属漫反射底色、法线半球权重 `0.75 + 0.25 * N.y`、距离遮蔽权重和增益，累加到 `DiffuseCompositeOutput.rgb`。不改镜面输出、背景早退、曝光或 UI。增益以探针原始值为单位，和 UE 滑条没有数值对应关系。

借鉴 Epic 的 [Skylight Leaking](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Engine/Engine/FPostProcessSettings/LumenSkylightLeaking?application_version=5.5) 和 qiutang98 的 [chord](https://github.com/qiutang98/chord/blob/HEAD/install/resource/shader/gi_raytracing.hlsli) 的补光思路。DXBC 长度编码参考 [vkd3d-proton](https://github.com/HansKristian-Work/vkd3d-proton/blob/master/libs/vkd3d-shader/checksum.c)。

参考 NVIDIA [NRD REBLUR](https://github.com/NVIDIA-RTX/NRD/blob/master/Shaders/NRD.hlsli) 的漫反射命中距离归一化。设 `v` 为原天光分支的漫反射 alpha，`Z` 为线性深度。脚本安装时读取 `ds2le_user_settings.ini` 的 `hit_dist_params_a` 和 `hit_dist_params_b`，缺省为 3 和 0.1。修改这两项后请重装补丁。

```hlsl
float estimatedDistance = v * (A + Z * B);
float weight = min(v, smoothstep(0, distance, estimatedDistance));
```

距离在上游已截断、加权、平均和降噪，不能精确还原单条射线。用 `v` 限制补光上限，避免将同一遮挡重复相乘。全尺寸读取 GI 线性深度，半尺寸使用原有中心像素深度重建结果。无额外射线或深度采样。此近似不等同于 Lumen，也未新增短程 AO。

本机同机位暗走廊截图中，原版、旧补光、距离 4、距离 6 的柱脚平均灰度约为 15.5、25.5、24.6、19.9，前景地面约为 43.6、46.4、45.7、45.0。仅代表该机位的屏幕亮度。天空探针全黑时仍可提供中性补光，室外也可能变亮。本机另将 DS2LE 的 film_grain_amount、post_tonemapping_sharpening 和 texture_lod_bias 设为 0。脚本只改着色器，不自动还原这三项。以下为旧版无 AO 补光的测试记录。已验证两种变体可由 D3D11 创建、游戏加载并读档、测试副本可逐字节还原。洞穴读档后，0.003 能看清角色和岩壁。测试同时调整过上述三项设置，无法单独归因。一次测试中出现 HIP 719 错误和黑屏，恢复窗口时 DS2LE 记录崩溃。原因未确定。未验证长期稳定性和性能开销。
