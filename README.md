<div align="center">

# DS2 Skylight

**黑暗之魂 II · 原罪学者**　 /　 暗部天光补丁

[实机对比](#走廊尽头)　·　[使用与还原](#使用与还原)　·　[技术原理](#技术原理)　·　[HLSL](Shaders/SkylightLeaking.hlsli)

</div>

有些走廊里，火把一放下，连前面是墙还是路都看不清。我喜欢魂二的昏暗，但也想看清下一步踩在哪里。

我借鉴了 UE5 Lumen 的 **Skylight Leaking**，给暗处补一点天光。远墙能看见了，柱脚下的阴影也还在。

## 走廊尽头

| 关闭补光 | 开启补光 · 强度 0.0015，距离 6 |
| --- | --- |
| ![关闭补光时，走廊尽头接近全黑](Screenshots/Original.jpg) | ![开启补光后，可辨认远墙、右侧柱脚和地砖](Screenshots/Skylight.jpg) |

[查看开启补光后的 2560 × 1440 原图](Screenshots/SkylightFull.png) · [阅读 HLSL 参考实现](Shaders/SkylightLeaking.hlsli)

先看人物右上方的远墙，再看右侧柱脚与前景地砖。固定强度的补光能照亮远墙，也容易把柱脚一起照亮。加入距离衰减后，近处遮挡越强，表面得到的补光就越少。

## 使用与还原

适用于 Ganaboy 的 [DS2 Lighting Engine 路径追踪版](https://www.nexusmods.com/darksouls2/mods/1146)。

仓库只提供自主编写的代码与观测截图，不分发游戏或第三方着色器。请先确认本机版本及使用许可。生成工具只识别两份已验证的原始 DXBC 指纹，遇到未知版本会停止。

1. 退出游戏，将 [Windows 本地生成工具 v1.0.0](https://github.com/ioOvOoi/DS2Skylight/releases/tag/v1.0.0) 放在 `DarkSoulsII.exe` 旁。该工具未签名。
2. 双击工具，选择「是」应用默认参数。之后照常启动游戏，无需安装 Python 或再次运行工具。
3. 保留 `Game\Skylight\Original` 备份。要撤销补丁或升级基础模组，先退出游戏，再运行工具选「否」还原。

游戏实际加载的是 `Game\shader\addon_shaders` 下的 `gi_resolve_path_tracer.cpo` 和 `gi_resolve_half_res_path_tracer.cpo`。本机已验证两种着色器均可创建，恢复后的文件与原始文件逐字节一致。长期稳定性尚未验证。

<details>
<summary>开发与自定义参数</summary>

实机截图来自 [DXBC 生成脚本](Tools/Skylight.py) 修改的本地着色器。[HLSL 参考实现](Shaders/SkylightLeaking.hlsli) 用于审阅计算逻辑，已通过独立 `cs_5_0` 编译。脚本不会编译该头文件。

在 Windows 下从仓库根目录运行以下命令，将示例路径换成本机游戏目录。第二个参数设为 `0` 可还原原文件。

```powershell
$game = 'A:\SteamLibrary\steamapps\common\Dark Souls II Scholar of the First Sin\Game'
python .\Tools\Skylight.py $game 0.0015 --distance 6
```

工具读取 `ds2le_user_settings.ini` 中的 `hit_dist_params_a` 和 `hit_dist_params_b`，缺省值分别为 3 和 0.1。修改后需重新生成。每次生成都从原始备份开始，效果不会叠加。截图使用 Git LFS 存储。

</details>

## 技术原理

补丁在漫反射合成时沿表面法线采样低频天空颜色。天空探针接近全黑时，使用中性的最低补光值。再根据材质、法线朝向和遮挡程度计算新增光照。镜面反射、原有 AO 输出和全屏曝光保持不变。

距离估算复用已降噪的漫反射 alpha 和线性视深，无需新增射线。以下是距离权重的简化计算，假设 `fullDistance` 大于零。

```hlsl
float estimatedDistance = diffuseVisibility * (A + linearDepth * B);
float openness = smoothstep(0.0, fullDistance, estimatedDistance);
float weight = min(diffuseVisibility, openness);
```

- **强度**控制新增漫反射的幅度。天空颜色下限也可能让室外阴影变亮。
- **距离**控制补光达到全强度的尺度。数值越大，近处补光越弱。单位沿用场景坐标，尚未标定为米。
- **遮蔽**沿用原有可见度作为上限。距离信号经过截断、平均和滤波，无法还原单条射线的命中距离。补丁没有额外计算短程 AO。

<details>
<summary>为什么选距离 6？查看同机位亮度数据</summary>

下表取自同一机位的 640 × 360 截图。各组使用相同的神经渲染设置，开启补光的三组均使用 0.0015 的强度。数值为对应区域的平均灰度，范围 0–255，越高越亮。

| 补光设置 | 远墙 | 右侧柱脚 | 前景地面 | 地面与柱脚的灰度差 |
| --- | ---: | ---: | ---: | ---: |
| 关闭 | 1.65 | 15.52 | 43.57 | 28.05 |
| 仅用原有遮蔽权重 | 8.13 | 25.54 | 46.39 | 20.85 |
| 距离 4 | 8.02 | 24.57 | 45.72 | 21.15 |
| **距离 6** | **7.48** | **19.91** | **44.98** | **25.07** |

在这个机位，距离从 4 增到 6，远墙只暗了 0.54 个灰度级，柱脚暗了 4.66 个灰度级。因此选用 6 作为实验默认值。这些数据只描述截图亮度，无法据此推断其他场景的最佳参数或 GPU 开销。

</details>

## 参考与致谢

- Epic Games 的 [Lumen 文档](https://dev.epicgames.com/documentation/en-us/unreal-engine/lumen-global-illumination-and-reflections-in-unreal-engine) 介绍了天光泄露强度与距离对空间遮蔽的影响。
- qiutang98 的 [chord](https://github.com/qiutang98/chord/blob/HEAD/install/resource/shader/gi_raytracing.hlsli) 提供了漫反射补光思路。
- NVIDIA 的 [NRD REBLUR](https://github.com/NVIDIA-RTX/NRD/blob/master/Shaders/NRD.hlsli) 提供了命中距离归一化的参考。
- [vkd3d-proton](https://github.com/HansKristian-Work/vkd3d-proton/blob/master/libs/vkd3d-shader/checksum.c) 提供了 DXBC 校验和计算的参考。
