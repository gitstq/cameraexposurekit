# CameraExposureKit

零依赖 Python 3 摄影曝光计算工具：EV 曝光值、光圈/快门/ISO 等效曝光组合、ND 滤镜档数换算、景深（弥散圆 / 超焦距 / 近远界）、焦距视角与画幅系数、安全快门。附 CLI。

[繁體中文](README.zh-TW.md) · [English](README.en.md)

## 安装

无需安装第三方包，Python ≥ 3.8 即可。克隆后在仓库目录直接运行，或把 `cameraexposurekit.py` 拷到你的项目里：

```bash
git clone <repo-url>
cd cameraexposurekit
python3 -m cameraexposurekit --help
```

## 用法（CLI）

```bash
# EV 曝光值
python3 -m cameraexposurekit ev --aperture f/8 --shutter 1/125 --iso 100
# EV100 = 12.97
# EV at ISO 100 = 12.97

# 等效曝光组合（同曝光量下各光圈对应的快门）
python3 -m cameraexposurekit equiv --aperture 8 --shutter 1/125 --isos 100,400

# ND 滤镜换算与补偿快门（ND1000 ≈ 9.97 档）
python3 -m cameraexposurekit nd ND1000 --shutter 1/125
# ND1000: 9.97 stops, factor 1000.0, density 3.00
# compensated shutter: 8s (8.000s)

# 景深与超焦距
python3 -m cameraexposurekit dof --focal 50 --aperture 2.8 --focus 3
# hyperfocal: 30.838 m
# near limit: 2.738 m
# far limit:  3.318 m
# total DOF:  0.580 m

# 焦距视角与等效焦距（画幅：full_frame / aps_c / aps_c_canon / m43 / medium_format / one_inch）
python3 -m cameraexposurekit fov --focal 25 --sensor m43

# 安全快门（倒数法则，可计防抖档数）
python3 -m cameraexposurekit safe --focal 50 --sensor aps_c --stabilization 3
```

快门写法支持 `1/125`、`2s`、`30"`、`1m30s`；光圈支持 `2.8`、`f/2.8`、`F8`；ND 支持倍数写法 `ND64`/`ND1000` 与光学密度写法 `ND0.9`/`ND3.0`。

## 示例（库）

```python
import cameraexposurekit as cek

cek.ev100(16, 1/100)                      # 14.64 —— 晴天十六法则
cek.exposure_value(8, 1/125, iso=400)     # 10.97
cek.shutter_for_ev(12, aperture=5.6)      # 目标 EV 反推快门（秒）
cek.equivalent_exposures(8, 1/125)        # 等效组合列表
cek.parse_nd("ND1000")                    # 9.97 档
cek.apply_nd(1/125, 10)                   # 8.192 秒
cek.hyperfocal_distance(50, 8)            # 10.83 米（全画幅）
dof = cek.depth_of_field(50, 2.8, 3.0)    # near/far/total/hyperfocal（米）
cek.angle_of_view(50)                     # 46.8 度（对角线）
cek.equivalent_focal_length(25, "m43")    # 50.0 mm
cek.safe_shutter_seconds(50, "aps_c")     # 约 1/77 秒
```

## API

| 函数 | 说明 |
|---|---|
| `parse_aperture(text)` / `parse_shutter(text)` | 解析光圈 / 快门写法 |
| `format_aperture(n)` / `format_shutter(seconds)` | 格式化为 `f/2.8` / `1/125` |
| `ev100(aperture, shutter)` | ISO 100 基准曝光值 `log2(N²/t)` |
| `exposure_value(aperture, shutter, iso=100)` | 该组合能正确曝光的场景 EV |
| `shutter_for_ev(ev, aperture, iso)` / `aperture_for_ev(...)` / `iso_for_ev(...)` | 由目标 EV 反推三要素之一 |
| `equivalent_exposures(aperture, shutter, iso, apertures, isos)` | 等效曝光组合列表 |
| `nd_stops_from_factor` / `nd_factor_from_stops` | ND 倍数 ↔ 档数 |
| `nd_density_to_stops` / `nd_stops_to_density` | 光学密度 ↔ 档数 |
| `parse_nd(text)` / `apply_nd(shutter, stops)` | 解析 ND 标称 / 补偿快门 |
| `crop_factor(sensor)` / `circle_of_confusion(sensor)` | 画幅系数 / 弥散圆（mm） |
| `equivalent_focal_length(focal, sensor)` | 全画幅等效焦距 |
| `angle_of_view(focal, sensor, orientation)` | 视角（度），diagonal/horizontal/vertical |
| `hyperfocal_distance(focal, aperture, sensor)` | 超焦距（米） |
| `depth_of_field(focal, aperture, focus_m, sensor)` | 景深近远界（米，远界可为 inf） |
| `safe_shutter_seconds(focal, sensor, stabilization_stops)` | 安全快门（秒） |
| `nearest_standard_shutter` / `nearest_standard_aperture` | 取最接近的标准档位 |

画幅表 `SENSORS`：`full_frame`（36×24）、`aps_c`（23.5×15.6）、`aps_c_canon`（22.3×14.9）、`m43`（17.3×13）、`medium_format`（43.8×32.9）、`one_inch`（13.2×8.8），别名如 `ff`、`dx`、`mft` 亦可。

## 测试

```bash
python3 -m unittest discover -s tests -v
```

## 许可证

MIT
