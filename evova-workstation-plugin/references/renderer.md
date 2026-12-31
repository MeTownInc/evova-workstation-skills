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
| `mode` | 2판부터. `raster`(기본)나 `ray_traced`. `ray_traced`는 `sorted_alpha`여야 하고 `requirements.backend`에 `ray_tracing`이 필요합니다 |
| `shading` | 3판부터. `per_splat`(기본)이나 `per_pixel`. `per_pixel`은 `sorted_alpha`와 `raster`여야 합니다 |
| `properties.required` | 필요한 열입니다. **적은 순서가 셰이더의 슬롯 번호**입니다 |
| `properties.optional` | 있으면 읽는 `<prefix>0`부터 `<prefix><count-1>`까지의 열입니다. 필수 열 다음의 슬롯을 차지합니다 |
| `globals` | splat마다가 아니라 모델에 하나인 값입니다. 필수 열 `property`의 `row`번째(0~15) splat에서 읽습니다 |
| `params` | 사용자가 씬 요소마다 바꾸는 값입니다. `bool`, `int`, `float`이고 `label`은 번역 키입니다 |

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
        // 아래 두 줄은 weighted_sum에서만 씀.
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

## 가중합 합성 (`weighted_sum`)

픽셀마다 `(Σ c_i · a_i + C_bg · w_bg) / (Σ a_i + w_bg)`를 계산합니다. `a_i`는 `result.color.a`에 화면 Gaussian 값 `g_i`를 곱한 값, `C_bg`는 뒤의 메시와 정렬 splat이 그려진 색, `w_bg`는 `result.extra.y`입니다. `result.color.a`는 1보다 커도 됩니다.

- 기본으로 `a_i`가 1/255보다 작은 픽셀은 그리지 않습니다. 학습할 때의 래스터라이저가 가중치를 곱하기 **전**의 불투명도로 자른다면 `setCutoffOpacity(result, 불투명도)`를 부릅니다. 그러면 `불투명도 · g_i`가 1/255보다 작은 픽셀을 자릅니다. 이것이 어긋나면 가중치가 작은 splat이 앱에서만 사라져 색이 달라집니다.
- `setCutoffOpacity`를 쓸 때는 `projectGaussian`에도 같은 불투명도를 넘깁니다. 화면에서 그리는 넓이를 이 값으로 정하기 때문입니다.

## 확인

- 플러그인 창의 개발자 모드에서 폴더를 개발용으로 연결합니다. 셰이더가 컴파일되지 않으면 플러그인이 꺼지고 컴파일러 메시지가 꺼진 이유에 보입니다.
- 필수 열이 있는 PLY를 넣어 렌더러가 저절로 골라지는지, 파라미터를 바꾸면 바로 반영되는지, 요소를 옮기고 돌리고 크기를 바꿔도 모양이 유지되는지 봅니다.
