# DS2 Skylight · 原罪学者路径追踪暗部补光

这是给 Ganaboy 的 [DS2 Lighting Engine 路径追踪版](https://www.nexusmods.com/darksouls2/mods/1146) 制作的辅助补丁。在漫反射合成阶段给暗部补入少量天光，借助已有的命中距离信号保留墙角和柱脚的阴影。需要先安装对应版本的 DS2LE。

[补光 HLSL 源码](Shaders/SkylightLeaking.hlsli) · [作者的问题追踪仓库](https://github.com/Ganaboy2k/le-issues) · [本地生成工具 v1.0.0](https://github.com/ioOvOoi/DS2Skylight/releases/tag/v1.0.0)

## 游戏内对比

| DS2LE 路径追踪原版 | 开启 DS2 Skylight |
| --- | --- |
| ![原版暗走廊](Screenshots/Original.jpg) | ![距离补光后的暗走廊](Screenshots/Skylight.jpg) |

[查看开启后的 2560 × 1440 原图](Screenshots/SkylightFull.png)。以上是封装安装器前的同机位实测，补光增益 0.0015，距离 6。两张预览均为 640 × 360，拍摄时开启了相同的神经渲染设置。可对比右侧柱脚、走廊尽头和地砖。

## 游戏加载方式

游戏运行时只需两份着色器，路径相对于 DarkSoulsII.exe 所在目录。DS2LE 启动时自动加载它们。

- `shader/addon_shaders/gi_resolve_path_tracer.cpo`
- `shader/addon_shaders/gi_resolve_half_res_path_tracer.cpo`

上游 Nexus 页面限制修改和再分发。此仓库不提供上游着色器或其修改版。已获授权的本地覆盖包可在退出游戏并备份原文件后解压到 Game 目录，还原时放回原文件。不要跨 DS2LE 版本混用。

没有覆盖包时，v1.0.0 的 Windows 工具可以在本地生成这两份文件。退出游戏，将 DS2Skylight.exe 放在 DarkSoulsII.exe 旁，双击选「是」应用，选「否」还原。保留 Game/Skylight/Original 备份。工具未签名，玩家无需安装 Python。应用后照常启动游戏。

## 给上游开发者

[EvaluateSkylightLeak](Shaders/SkylightLeaking.hlsli) 是独立的 HLSL 参考实现。建议在全尺寸和半尺寸 GI 合成中，跳过背景后、写出漫反射之前调用。沿世界法线采样天空探针 mip 6，传入已扣除金属成分的漫反射材质权重、正线性视深、滤波后的漫反射 alpha 和当前 REBLUR 的 A、B。仅将返回值累加到漫反射 RGB。保留原有镜面、alpha 与 AO 输出。上游可以将强度设为 0 以默认关闭该功能。

该函数通过独立 cs_5_0 编译。实机截图来自等价思路的 DXBC 补丁，未在上游源码树中编译。Tools 下的脚本直接改写本地 DXBC，不编译此头文件。作者公开的 le-issues 仅供问题追踪。

## 自定义参数与开发

仅自定义参数时需要以下命令。退出游戏后，在 Windows 的本目录用 Python 3 运行。第二个参数是线性增益，传 0 恢复原文件。修改后用原启动器启动。

```powershell
$game = 'A:\SteamLibrary\steamapps\common\Dark Souls II Scholar of the First Sin\Game'
python .\Tools\Skylight.py $game 0.0015 --distance 6
```

把 `$game` 改成包含 `DarkSoulsII.exe` 的目录。建议从 `0.0015` 开始。`--distance` 默认 6，范围 0.1 到 1000，采用场景单位，未标定为米。距离越大，近处被遮挡表面得到的补光越少。只想保留更多暗部细节可试 4。增益范围为 0 到 1，增益提高十倍不代表屏幕亮度也提高十倍。

退出游戏后运行 `python .\Tools\Skylight.py $game 0` 撤回补丁。原文件在 `Game\Skylight\Original`，升级 DS2LE 前先还原。脚本从备份重新生成，重复安装不叠加。遇到未知版本停止。

从源码构建安装器可使用 Python 3.14 和 PyInstaller 6.22.3，运行 `python -m PyInstaller --onefile --windowed --name DS2Skylight Tools\Installer.py`。截图使用 Git LFS 存储。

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
