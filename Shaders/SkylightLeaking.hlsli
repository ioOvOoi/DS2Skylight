#ifndef DS2_SKYLIGHT_LEAKING_HLSLI
#define DS2_SKYLIGHT_LEAKING_HLSLI

// 在路径追踪漫反射合成阶段调用。输入为线性颜色，漫反射材质权重已扣除金属部分。
// 使用正向线性视深和与降噪器一致的 A、B。距离与深度使用相同场景单位。
float3 EvaluateSkylightLeak(
    float3 skyRadiance, float3 diffuseMaterial, float normalY,
    float linearDepth, float diffuseVisibility, float2 hitDistanceAB,
    float strength, float fullDistance)
{
    if (strength <= 0.0 || fullDistance <= 0.0)
        return 0.0;

    // 漫反射 alpha 已经过截断与滤波，只能估算距离。保留原有遮蔽上限。
    float distanceScale = hitDistanceAB.x + linearDepth * hitDistanceAB.y;
    float estimatedDistance = diffuseVisibility * distanceScale;
    float openness = smoothstep(0.0, fullDistance, estimatedDistance);
    float visibility = saturate(saturate(0.75 + 0.25 * normalY)
                                * min(diffuseVisibility, openness));
    float3 sky = clamp(skyRadiance, 1.0, 2.0);
    return sky * diffuseMaterial * visibility * strength;
}

#endif
