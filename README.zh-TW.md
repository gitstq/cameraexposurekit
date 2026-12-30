# CameraExposureKit

零依賴 Python 3 攝影曝光計算工具：EV 曝光值、光圈/快門/ISO 等效曝光組合、ND 濾鏡檔數換算、景深（彌散圓 / 超焦距 / 近遠界）、焦距視角與畫幅係數、安全快門。附 CLI。

[简体中文](README.md) · [English](README.en.md)

## 安裝

無需安裝第三方套件，Python ≥ 3.8 即可。複製後在倉庫目錄直接執行，或把 `cameraexposurekit.py` 拷到你的專案裡：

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

# 等效曝光組合（同曝光量下各光圈對應的快門）
python3 -m cameraexposurekit equiv --aperture 8 --shutter 1/125 --isos 100,400

# ND 濾鏡換算與補償快門（ND1000 ≈ 9.97 檔）
python3 -m cameraexposurekit nd ND1000 --shutter 1/125
# ND1000: 9.97 stops, factor 1000.0, density 3.00
# compensated shutter: 8s (8.000s)

# 景深與超焦距
python3 -m cameraexposurekit dof --focal 50 --aperture 2.8 --focus 3
# hyperfocal: 30.838 m
# near limit: 2.738 m
# far limit:  3.318 m
# total DOF:  0.580 m

# 焦距視角與等效焦距（畫幅：full_frame / aps_c / aps_c_canon / m43 / medium_format / one_inch）
python3 -m cameraexposurekit fov --focal 25 --sensor m43

# 安全快門（倒數法則，可計防手震檔數）
python3 -m cameraexposurekit safe --focal 50 --sensor aps_c --stabilization 3
```

快門寫法支援 `1/125`、`2s`、`30"`、`1m30s`；光圈支援 `2.8`、`f/2.8`、`F8`；ND 支援倍數寫法 `ND64`/`ND1000` 與光學密度寫法 `ND0.9`/`ND3.0`。

## 範例（函式庫）

```python
import cameraexposurekit as cek

cek.ev100(16, 1/100)                      # 14.64 —— 晴天十六法則
cek.exposure_value(8, 1/125, iso=400)     # 10.97
cek.shutter_for_ev(12, aperture=5.6)      # 目標 EV 反推快門（秒）
cek.equivalent_exposures(8, 1/125)        # 等效組合列表
cek.parse_nd("ND1000")                    # 9.97 檔
cek.apply_nd(1/125, 10)                   # 8.192 秒
cek.hyperfocal_distance(50, 8)            # 10.83 公尺（全畫幅）
dof = cek.depth_of_field(50, 2.8, 3.0)    # near/far/total/hyperfocal（公尺）
cek.angle_of_view(50)                     # 46.8 度（對角線）
cek.equivalent_focal_length(25, "m43")    # 50.0 mm
cek.safe_shutter_seconds(50, "aps_c")     # 約 1/77 秒
```

## API

| 函數 | 說明 |
|---|---|
| `parse_aperture(text)` / `parse_shutter(text)` | 解析光圈 / 快門寫法 |
| `format_aperture(n)` / `format_shutter(seconds)` | 格式化為 `f/2.8` / `1/125` |
| `ev100(aperture, shutter)` | ISO 100 基準曝光值 `log2(N²/t)` |
| `exposure_value(aperture, shutter, iso=100)` | 該組合能正確曝光的場景 EV |
| `shutter_for_ev(ev, aperture, iso)` / `aperture_for_ev(...)` / `iso_for_ev(...)` | 由目標 EV 反推三要素之一 |
| `equivalent_exposures(aperture, shutter, iso, apertures, isos)` | 等效曝光組合列表 |
| `nd_stops_from_factor` / `nd_factor_from_stops` | ND 倍數 ↔ 檔數 |
| `nd_density_to_stops` / `nd_stops_to_density` | 光學密度 ↔ 檔數 |
| `parse_nd(text)` / `apply_nd(shutter, stops)` | 解析 ND 標稱 / 補償快門 |
| `crop_factor(sensor)` / `circle_of_confusion(sensor)` | 畫幅係數 / 彌散圓（mm） |
| `equivalent_focal_length(focal, sensor)` | 全畫幅等效焦距 |
| `angle_of_view(focal, sensor, orientation)` | 視角（度），diagonal/horizontal/vertical |
| `hyperfocal_distance(focal, aperture, sensor)` | 超焦距（公尺） |
| `depth_of_field(focal, aperture, focus_m, sensor)` | 景深近遠界（公尺，遠界可為 inf） |
| `safe_shutter_seconds(focal, sensor, stabilization_stops)` | 安全快門（秒） |
| `nearest_standard_shutter` / `nearest_standard_aperture` | 取最接近的標準檔位 |

畫幅表 `SENSORS`：`full_frame`（36×24）、`aps_c`（23.5×15.6）、`aps_c_canon`（22.3×14.9）、`m43`（17.3×13）、`medium_format`（43.8×32.9）、`one_inch`（13.2×8.8），別名如 `ff`、`dx`、`mft` 亦可。

## 測試

```bash
python3 -m unittest discover -s tests -v
```

## 授權

MIT
