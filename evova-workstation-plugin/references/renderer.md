# 렌더러 참고

splat을 그리는 방법을 Slang 셰이더 하나로 바꾸는 플러그인입니다. 셰이더는 splat 하나를 읽어 화면의 타원과 색으로 바꾸는 전처리만 하고, 정렬, 래스터, 합성은 앱이 합니다. Vulkan과 D3D12에서 모두 돌며 CUDA를 쓰지 않습니다.

## manifest

```yaml
permissions: [shaders]
requirements:
  backend: [vulkan]
renderer:
  interface: 1
  shader: shaders/sample_render.slang
  entry_point: preprocessSampleRender
  compositing: weighted_sum
  properties:
    required: [x, y, z, f_dc_0, f_dc_1, f_dc_2, opacity, scale_0, scale_1, scale_2, rot_0, rot_1, rot_2, rot_3, weight, info]
    optional:
      - {prefix: f_rest_, count: 45}
  globals:
    - {name: background_weight, property: info, row: 0}
  params:
    gain: {type: float, default: 1, min: 0, max: 10, step: 0.1, label: sample-render.params.gain}
```

| 필드 | 뜻 |
|---|---|
| `interface` | 쓰는 렌더러 인터페이스 버전입니다. 앱은 `1`부터 `3`까지 받습니다. 필요한 기능이 있는 가장 낮은 버전을 적습니다 |
| `compositing` | `sorted_alpha`(기본)는 멀리서부터 알파 합성, `weighted_sum`은 정렬 없는 가중합입니다 |
| `projection` | 2판부터. `ewa`(기본)나 `unscented`(픽셀 값을 3D 커널로 평가) |
| `mode` | 2판부터. `raster`(기본)나 `ray_traced`. `ray_traced`는 `sorted_alpha`여야 하고, `projection`을 함께 적을 수 없고, `requirements.backend`에 `ray_tracing`이 필요합니다 |
| `shading` | 3판부터. `per_splat`(기본)이나 `per_pixel`. `per_pixel`은 `sorted_alpha`와 `raster`여야 합니다 |
| `properties.required` | 필요한 열입니다. **적은 순서가 셰이더의 슬롯 번호**입니다 |
| `properties.optional` | 있으면 읽는 `<prefix>0`부터 `<prefix><count-1>`까지의 열입니다. 필수 열 다음의 슬롯을 차지합니다 |
| `globals` | splat마다가 아니라 모델에 하나인 값입니다. 필수 열 `property`의 `row`번째(0~15) splat에서 읽습니다 |
| `params` | 사용자가 씬 요소마다 바꾸는 값입니다. `bool`, `int`, `float`이고 `label`은 번역 키입니다. `int`와 `float`에는 `default`, `min`, `max`가 모두 필요하고, `step`은 선택입니다(기본은 `int` 1, `float` 범위의 1/100). 불리언은 셰이더에 0이나 1로 옵니다 |

- 파라미터에는 색 타입, `description`, `visible_when`, `toggle`이 없습니다. 색은 0~1의 `float` 세 개로 나눕니다. 입력은 수 칸이며 `step`은 한 번에 바뀌는 크기입니다.
- 사용자는 씬 요소를 고르고 "속성"의 "렌더러"에서 렌더러와 파라미터를 바꿉니다. 노드 미리보기에서는 렌더러만 고를 수 있습니다.
- 표준 3DGS 열만 요구하는 렌더러는 앱의 표준 렌더러와 필수 열 수가 같아, 저절로 기본값이 되지 않습니다. 사용자가 요소마다 고르거나 설정의 "렌더러 기본값"에서 정합니다.

`source.constant(i)`의 순서는 선택 열 묶음마다 실제로 있는 열의 수, `globals`, `params`입니다. 위 예에서는 0이 `f_rest_`의 열 수, 1이 `background_weight`, 2가 `gain`입니다. 슬롯은 128개, 상수는 256개까지입니다.

## 셰이더

`import splat_preprocess;`로 앱의 모듈을 가져옵니다. `ISplatRenderer`를 구현하고 진입점에서 `preprocessSplats`를 부릅니다.

```hlsl
import splat_preprocess;

static const uint SLOT_WEIGHT = STANDARD_SLOT_COUNT;         // 표준 14열 다음
static const uint SLOT_F_REST_0 = STANDARD_SLOT_COUNT + 2;   // weight, info 다음
static const uint CONSTANT_F_REST_COUNT = 0;
static const uint CONSTANT_BACKGROUND_WEIGHT = 1;
static const uint CONSTANT_GAIN = 2;

struct SampleRender : ISplatRenderer
{
    static bool preprocess(SplatSource source, uint index, SplatView view, out ProjectedSplat result)
    {
        result = hiddenSplat();
        StandardGaussian g = readStandardGaussian(source, index);
        float weight = source.property(SLOT_WEIGHT, index) * source.constant(CONSTANT_GAIN);
        if (!(weight > 0.0))
            return false;
        float3x3 covariance = covarianceFromScaleRotation(g.scale, g.rotation);
        if (!projectGaussian(view, g.center, covariance, g.opacity, result))
            return false;
        uint restCount = uint(source.constant(CONSTANT_F_REST_COUNT));
        float3 sh = evaluateSh3(source, index, g.dc, SLOT_F_REST_0, restCount, view.localViewDirection(g.center));
        result.color = float4(max(sh + 0.5, 0.0), g.opacity * weight);
        // 아래 두 줄은 weighted_sum에서만 쓰고, sorted_alpha면 빼고 a에는 불투명도만 넣음.
        setCutoffOpacity(result, g.opacity);
        result.extra.y = source.constant(CONSTANT_BACKGROUND_WEIGHT);
        return true;
    }
}

[shader("compute")]
[numthreads(PREPROCESS_GROUP_SIZE, 1, 1)]
void preprocessSampleRender(uint3 threadId: SV_DispatchThreadID)
{
    preprocessSplats<SampleRender>(threadId);
}
```

- `readStandardGaussian`은 필수 열의 앞 14개가 표준 3DGS 순서(`x y z`, `f_dc_0..2`, `opacity`, `scale_0..2`, `rot_0..3`)일 때 씁니다. 불투명도의 sigmoid와 크기의 지수를 이미 적용한 값을 돌려줍니다.
- 그리지 않을 splat은 `false`를 돌려줍니다. 비교는 `!(weight > 0.0)`처럼 써서 NaN도 거르게 합니다.
- 모델 좌표의 길이를 쓰는 식(깊이에 따른 가중치 등)은 카메라 공간의 길이를 `view.worldScale`로 나눕니다. 그러지 않으면 사용자가 요소의 크기를 바꿀 때 그림이 달라집니다.
- splat의 위치를 옮기는 렌더러는 옮긴 중심을 `projectGaussian`에 넘깁니다. 정렬도 그 위치로 합니다.

### 함수 목록

| 함수 | 하는 일 |
|---|---|
| `source.property(슬롯, index)`, `source.hasProperty(슬롯)` | 열의 값. 파일에 없는 선택 열은 0을 돌려줍니다 |
| `source.constant(i)` | 열 묶음의 수, 전역 값, 파라미터 |
| `projectGaussian(view, 중심, 공분산, 불투명도, result)` | 선언한 `projection`과 `mode`에 맞춰 위치와 모양을 채웁니다. 화면 밖이면 `false`입니다 |
| `projectGaussianScaled(view, 중심, 크기, 회전, 불투명도, 차수, result)` | 위와 같고 크기와 회전을 바로 받습니다. `unscented`와 `ray_traced`에서는 커널의 차수(0~8, 2가 보통의 Gaussian)도 정합니다 |
| `evaluateSh3(source, index, dc, 첫 슬롯, 열 수, 방향)` | 3채널 SH의 값. 끝에 최대 차수를 더 줄 수 있습니다 |
| `evaluateSh1(source, index, dc, 첫 슬롯, 열 수, 방향)` | 1채널 SH의 값 |
| `view.localViewDirection(중심)` | 카메라에서 splat으로 가는 방향 (모델 좌표) |
| `worldNormal(view, normal)`, `shortestAxis(크기, 회전)`, `toViewerAt(view, 월드 위치)`, `faceTowards(normal, 방향)` | 조명 계산에 쓰는 방향들 |

`SplatView view`의 필드입니다. 모든 인터페이스 판에서 읽을 수 있습니다.

| 필드 | 뜻 |
|---|---|
| `world`, `worldToLocal` (`float4x4`) | 모델 좌표에서 월드 좌표로, 그 반대로 가는 변환. 월드 위치는 `mul(view.world, float4(g.center, 1.0)).xyz`이고 단위는 미터입니다 |
| `worldScale` (`float`) | `world`의 길이 배율 |
| `cameraPosition`, `cameraForward` (`float3`) | 월드 좌표의 카메라 위치와 보는 방향(단위 벡터) |
| `orthographic` (`uint`) | 직교 투영이면 1 |
| `view`, `projection` (`float4x4`) | 월드에서 카메라로, 카메라에서 화면으로 가는 변환 |
| `imageSize` (`float2`) | 그림의 크기 (픽셀) |

- 조명을 받지 않는 렌더러의 `result.color.rgb`는 화면에 보이는 sRGB 값입니다. 학습한 SH의 색과 직접 정한 색을 그대로 섞습니다.
- 씬의 위쪽 축은 셰이더에 오지 않습니다. 높이를 쓰는 렌더러는 축을 고르는 파라미터를 둡니다. 새 씬은 Z가 위입니다.
- 색은 splat마다 하나입니다. 등고선처럼 픽셀 단위의 무늬는 splat 크기만큼 번집니다.

`f_rest_` 열은 3DGS PLY처럼 채널마다 이어진 순서(R의 계수 전부, G, B)로 읽습니다.

## 3D 커널로 그리기 (`unscented`, `ray_traced`)

3DGUT이나 3DGRT로 학습한 모델은 `interface: 2`로 그립니다. 픽셀 값을 화면의 타원이 아니라 3D Gaussian과 광선으로 구합니다. manifest에 `projection: unscented`나 `mode: ray_traced`를 적고, 전처리에서 `projectGaussian` 대신 `projectGaussianScaled`를 부르면 됩니다. 나머지 코드는 같습니다.

```hlsl
uint degree = min(uint(max(source.constant(CONSTANT_KERNEL_DEGREE), 0.0) + 0.5), MAX_KERNEL_DEGREE);
if (!projectGaussianScaled(view, g.center, g.scale, g.rotation, g.opacity, degree, result))
    return false;
```

차수는 PLY에 남지 않는 학습 설정이므로 렌더러 파라미터로 둡니다.

## 씬의 조명 받기 (`interface: 3`)

splat이 색 대신 재질(albedo, normal, roughness, metallic)을 가지면 앱의 라이트와 환경 맵으로 비출 수 있습니다.

| `shading` | 조명을 계산하는 곳 | 구현하는 것 |
|---|---|---|
| `per_splat` | splat마다 전처리에서. 빠르지만 반사가 뭉툭합니다 | `ISplatRenderer`, `preprocessSplats` |
| `per_pixel` | 재질을 픽셀로 합성한 뒤 앱이 픽셀마다 | `ISurfaceSplatRenderer`, `preprocessSurfaceSplats` |

`per_pixel`은 색을 정하지 않고 표면만 냅니다. `result.color.rgb`는 조명과 상관없이 더하는 색이라 보통 0이고, `a`는 불투명도입니다. 아래 예의 필수 열은 표준 14열에서 `f_dc_0..2` 자리에 `albedo_0..2`를 두고, 뒤에 `nx, ny, nz, roughness, metallic`을 더한 것입니다.

```hlsl
import splat_preprocess;

static const uint SLOT_NORMAL = STANDARD_SLOT_COUNT;
static const uint SLOT_ROUGHNESS = STANDARD_SLOT_COUNT + 3;
static const uint SLOT_METALLIC = STANDARD_SLOT_COUNT + 4;
static const float SPECULAR = 0.5;   // 비금속의 반사율 배율. 0.5면 F0 = 0.04

struct SampleSurface : ISurfaceSplatRenderer
{
    static bool preprocess(SplatSource source, uint index, SplatView view, out ProjectedSplat result, out SplatSurface surface)
    {
        surface = emissiveSurface();
        StandardGaussian g = readStandardGaussian(source, index);   // g.dc에 albedo가 들어옴
        float3x3 covariance = covarianceFromScaleRotation(g.scale, g.rotation);
        if (!projectGaussian(view, g.center, covariance, g.opacity, result))
            return false;
        float3 localNormal = float3(source.property(SLOT_NORMAL, index), source.property(SLOT_NORMAL + 1, index), source.property(SLOT_NORMAL + 2, index));
        if (!(length(localNormal) > 1e-12))
            localNormal = shortestAxis(g.scale, g.rotation);
        float3 position = mul(view.world, float4(g.center, 1.0)).xyz;
        float3 toViewer = toViewerAt(view, position);
        float3 normal = faceTowards(worldNormal(view, localNormal), toViewer);
        surface = litSurface(g.dc, normal, source.property(SLOT_ROUGHNESS, index), source.property(SLOT_METALLIC, index), SPECULAR);
        result.color = float4(0.0, 0.0, 0.0, g.opacity);
        return true;
    }
}

[shader("compute")]
[numthreads(PREPROCESS_GROUP_SIZE, 1, 1)]
void preprocessSampleSurface(uint3 threadId: SV_DispatchThreadID)
{
    preprocessSurfaceSplats<SampleSurface>(threadId);
}
```

`per_splat`이면 같은 값으로 직접 비춘 색을 넣습니다. albedo와 `shadeScene`의 결과는 선형 값이므로 화면 색으로 바꿉니다.

```hlsl
SurfaceSample s;
s.albedo = g.dc;
s.normal = normal;
s.roughness = source.property(SLOT_ROUGHNESS, index);
s.metallic = source.property(SLOT_METALLIC, index);
s.specular = SPECULAR;
result.color = float4(linearToSrgb(shadeScene(s, position, toViewer)), g.opacity);
```

그림자는 아직 없습니다.

## 가중합 합성 (`weighted_sum`)

픽셀마다 `(Σ c_i · a_i + C_bg · w_bg) / (Σ a_i + w_bg)`를 계산합니다. `a_i`는 `result.color.a`에 화면 Gaussian 값 `g_i`를 곱한 값, `C_bg`는 뒤의 메시와 정렬 splat이 그려진 색, `w_bg`는 `result.extra.y`입니다. `result.color.a`는 1보다 커도 됩니다.

- 기본으로 `a_i`가 1/255보다 작은 픽셀은 그리지 않습니다. 학습할 때의 래스터라이저가 가중치를 곱하기 **전**의 불투명도로 자른다면 `setCutoffOpacity(result, 불투명도)`를 부릅니다. 그러면 `불투명도 · g_i`가 1/255보다 작은 픽셀을 자릅니다. 이것이 어긋나면 가중치가 작은 splat이 앱에서만 사라져 색이 달라집니다.
- `setCutoffOpacity`를 쓸 때는 `projectGaussian`에도 같은 불투명도를 넘깁니다. 화면에서 그리는 넓이를 이 값으로 정하기 때문입니다.

## 확인

- 플러그인 창의 개발자 모드에서 폴더를 개발용으로 연결합니다. 셰이더가 컴파일되지 않으면 플러그인이 꺼지고 컴파일러 메시지가 꺼진 이유에 보입니다. `splat_preprocess` 모듈은 앱에 들어 있어 앱 없이는 컴파일을 확인할 수 없습니다.
- 필수 열이 있는 PLY를 넣어 렌더러가 저절로 골라지는지, 파라미터를 바꾸면 바로 반영되는지, 요소를 옮기고 돌리고 크기를 바꿔도 모양이 유지되는지 봅니다.
