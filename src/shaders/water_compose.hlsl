#include "common.hlsl"

struct VS_OUTPUT {
	float4 pos       : POSITION;
	half2  texCoord  : TEXCOORD1;
	half2  maskCoord : TEXCOORD2;
	half2  texCoordR : TEXCOORD6;
	half2  texCoordB : TEXCOORD7;
#ifdef _GAPI_GXM
	half4  viewVec   : TEXCOORD3; // (in units of 4096, that half can square)
	half3  lightVec  : TEXCOORD4;
#else
	float4 viewVec   : TEXCOORD3;
	float3 lightVec  : TEXCOORD4;
#endif
#ifdef _GAPI_GXM
	float4 scene     : TEXCOORD5; // (projected here: the GPU reads the textures before the shader starts)
#else
	float3 hpos      : TEXCOORD5;
#endif
};

#ifdef VERTEX
VS_OUTPUT main(VS_INPUT In) {
	VS_OUTPUT Out;

	float3 coord = In.aCoord.xyz * INV_SHORT_HALF;

	float4 uv = float4(coord.x, coord.y, coord.x, -coord.y) * 0.5 + 0.5;
	Out.maskCoord = uv.xy * uRoomSize.zw;
	Out.texCoord  = uv.zw * uTexParam.zw;

#ifdef _GAPI_D3D9
	Out.texCoord += 0.5 * uTexParam.xy;
#endif

	coord           = float3(coord.x, 0.0, coord.y) * uPosScale[1].xyz + uPosScale[0].xyz;

	Out.pos         = mul(uViewProj, float4(coord, 1.0));
#ifdef _GAPI_GXM
	Out.scene       = float4((Out.pos.x * 0.5 + Out.pos.w * 0.5) * uParam.x, (-Out.pos.y * 0.5 + Out.pos.w * 0.5) * uParam.y, 0.0, Out.pos.w); // (the scene may fill only a part of its texture)
#else
	Out.hpos        = Out.pos.xyw;
#endif
	Out.viewVec.xyz = uViewPos.xyz - coord;
	Out.lightVec    = uLightPos[0].xyz - coord;
	Out.viewVec.y   = abs(Out.viewVec.y);
	Out.lightVec.y  = abs(Out.lightVec.y);

	Out.viewVec.w   = step(uPosScale[0].y, uViewPos.y);

#ifdef _GAPI_GXM
	Out.viewVec.xyz *= 1.0 / 4096.0;
	Out.lightVec    *= 1.0 / 4096.0;
#endif

	Out.texCoordR = Out.texCoord + float2(uTexParam.x, 0.0);
	Out.texCoordB = Out.texCoord + float2(0.0, uTexParam.y);

	return Out;
}

#elif defined(_GAPI_GXM) // PIXEL

#define MIRROR_WAVES 0.12 // how far the waves bend the reflection

// the same picture with half the instructions: this shader may have to fill the screen.
// The refraction is the scene itself: its alpha says which surface is seen in every
// pixel (1 = none).
half4 main(VS_OUTPUT In, float2 wpos : WPOS) : COLOR0 {
	half4 scene = h4tex2Dproj(sDiffuse, In.scene.xyw);
	half  seen  = saturate((half)1.0 - abs(scene.w - (half)uParam.w) * (half)85.0);

	half  value  = h1tex2D(sNormal, In.texCoord);
	half3 normal = half3(h1tex2D(sNormal, In.texCoordR), h1tex2D(sNormal, In.texCoordB), 0.0).xzy;
	normal = half3(normal.x - value, 1.0 / 128.0, normal.z - value) * (half)128.0; // (the slope: 1024 * 8 / 64)
	normal *= rsqrt(dot(normal, normal));

	half  ilen     = rsqrt(dot(In.viewVec.xyz, In.viewVec.xyz));
	half3 viewVec  = In.viewVec.xyz * ilen;
	half3 lightVec = In.lightVec * rsqrt(dot(In.lightVec, In.lightVec));
	half  NdotV    = dot(normal, viewVec);

	half2  dudv  = half2(dot((half2)uViewProj[0].xz, normal.xz), dot((half2)uViewProj[1].xz, normal.xz));
	float2 tc    = wpos * float2(1.0 / 960.0, 1.0 / 544.0);
	half4  color = h4tex2D(sDiffuse, min(tc * uParam.xy + dudv * float2(uParam.z, -uParam.z), uParam.xy * 0.998));
	color.xyz = lerp(color.xyz, scene.xyz, saturate(color.w * (half)4.0 - (half)1.0));

	half f  = (half)1.0 - abs(NdotV);
	half f2 = f * f;
	color.xyz = lerp(color.xyz, h3tex2D(sReflect, half2(tc.x, 1.0 - tc.y) + dudv * (half)MIRROR_WAVES), f2 * f2 * (half)0.78 + (half)0.22); // (a little more mirror than the other platforms: 0.88 and 0.12, ^5)

	half spec = saturate(((half)2.0 * NdotV * dot(normal, lightVec) - dot(viewVec, lightVec)) * (half)8.0 - (half)7.0); // ^8 = dot(reflect(-viewVec, normal), lightVec) ^ 64
	spec *= spec; spec *= spec;
	color.xyz += spec * spec * (half)0.75;

	if (In.viewVec.w > (half)0.5) { // seen from below: the water in between
		half dist = (half)1.0 / ilen;
		half fog  = exp2(dist * (half)(-4096.0 * WATER_FOG_DIST * 1.442695));
		color.xyz *= ((half3)1.0 - ((half3)1.0 - UNDERWATER_COLOR_H) * min(dist * (half)(4096.0 * WATER_COLOR_DIST), (half)2.0)) * fog;
		color.xyz += UNDERWATER_COLOR_H * (half)0.2 * ((half)1.0 - fog);
	}

	return half4(lerp(scene.xyz, color.xyz, seen), seen);
}

#else // PIXEL

half4 main(VS_OUTPUT In) : COLOR0 {
	float3 viewVec = normalize(In.viewVec.xyz);

	float  value  = SAMPLE_2D_LINEAR(sNormal, In.texCoord).x;
	float3 normal = calcHeightMapNormal(In.texCoordR, In.texCoordB, value);

	float2 dudv = mul(uViewProj, float4(normal.x, 0.0, normal.z, 0.0)).xy;
	float3 rv = reflect(-viewVec, normal);
	float3 lv = normalize(In.lightVec);

	half spec = pow(max(0.0, dot(rv, lv)), 64.0) * 0.5;

	float2 tc = In.hpos.xy / In.hpos.z * 0.5 + 0.5;

	half4 refrA = SAMPLE_2D_LINEAR(sDiffuse, clamp(tc + dudv * uParam.z, 0.0, 0.999));
	half4 refrB = SAMPLE_2D_POINT(sDiffuse, tc);
	half3 refr  = lerp(refrA.xyz, refrB.xyz, refrA.w);

#ifdef _GAPI_D3D11_9_3 // TODO scale reflection matrix
	tc.x = 1.0 - tc.x;
	tc.y = 1.0 - tc.y;
#endif

	half3 refl  = SAMPLE_2D_LINEAR(sReflect, float2(tc.x, tc.y) + dudv * uParam.w).xyz;

	half fresnel = calcFresnel(abs(dot(normal, viewVec)), 0.12);

	half  mask  = SAMPLE_2D_POINT(sMask, In.maskCoord).r;
	half4 color = half4(lerp(refr, refl, fresnel), mask);
	color.xyz += spec * 1.5;

	float dist = (In.viewVec.y / viewVec.y) * In.viewVec.w;
	color.xyz *= lerp((half3)1.0, UNDERWATER_COLOR_H, (half)clamp(dist * WATER_COLOR_DIST, 0.0, 2.0));

	half fog = saturate(1.0h / exp(dist * WATER_FOG_DIST));
	color.xyz = lerp(UNDERWATER_COLOR_H * 0.2, color.xyz, fog);

	return color;
}

#endif
