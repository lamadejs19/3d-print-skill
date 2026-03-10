# 3d-print-skill

[English](#3d-print-skill-1) | [中文](#中文)

---

## 中文

给 Claude Code 的 3D 打印 skill。建模前先搜索真实规格，用 `manifold3d` 生成流形网格，支持 Bambu Studio、PrusaSlicer、Cura。

### 解决什么问题

AI 辅助建模有两个坑：尺寸是编的，网格不是流形的。这个 skill 强制执行一套工作流，先查尺寸再建模，用 `manifold3d` 保证几何合法，切片前跑验证。

### 安装

```bash
pip install manifold3d trimesh numpy requests

ln -sf /path/to/3d-print-skill ~/.claude/skills/3d-print
```

装好后 Claude Code 自动识别。跟它说"帮我打印一个镜头盖"或"设计一个可打印支架"，工作流就启动了。

### 工作流

**1. 搜索真实规格**
```bash
python3 scripts/search_specs.py "Canon EF 40mm f2.8 外径"
```
结果缓存到 `specs_cache.json`，有效期 30 天。

**2. 生成模型**
```bash
python3 scripts/generate_model.py \
  --outer-diameter 67.5 \
  --inner-diameter 58.0 \
  --height 8.0 \
  --name lens_ring \
  --output output/
```
输出 `lens_ring.3mf`（主要格式）和 `lens_ring.stl`（备用）。

**3. 验证网格**
```bash
python3 scripts/validate_mesh.py output/lens_ring.stl
```
检查项：watertight、法线一致、体积为正、无退化面、无重复面、尺寸合理。

**4. 切片**
把 `.3mf` 导入 Bambu Studio / PrusaSlicer / Cura，预期结果：0 错误。

### 预设形状

```bash
python3 scripts/generate_model.py --preset cube    # 20mm 标定方块
python3 scripts/generate_model.py --preset tube    # 空心圆柱
python3 scripts/generate_model.py --preset bracket # 带孔矩形块
```

### 为什么用 manifold3d

`numpy-stl` 和原始 STL 布尔运算不保证输出是 watertight 的。`manifold3d` 从数学上保证。这直接消灭了 Bambu Studio 里"244 non-manifold edges"这类报错。

### 参考文档

| 文件 | 内容 |
|------|------|
| `references/formats.md` | STL vs 3MF vs STEP 对比 |
| `references/tolerances.md` | FDM 精度、收缩率、配合间隙 |
| `references/design-rules.md` | 流形要求、壁厚、悬臂限制 |

FDM 常用公差（0.4mm 喷嘴，PLA/PETG）：
- 孔：半径补偿 +0.1–0.2mm
- 过盈配合：孔减小 0.1–0.3mm
- 滑动配合：每侧留 0.2mm 间隙
- 无支撑最大悬臂：45°（PETG），50°（PLA）
- 最小壁厚：1.2mm（3 圈）

### 标定

先打印 `assets/calibration_cube.scad`，用游标卡尺量，算出你的打印机实际补偿量，更新到 `references/tolerances.md`。

### 依赖

```
manifold3d   — 保证流形的布尔运算
trimesh      — 网格验证与修复
numpy        — 几何计算
requests     — 规格搜索
```

### 许可证

MIT

---

## 3d-print-skill

A Claude Code skill for 3D printing workflows. Searches for real specs before modeling, generates manifold-safe output for Bambu Studio, PrusaSlicer, and Cura.

## The problem it solves

AI-assisted modeling has two failure modes: fabricated dimensions, and non-manifold geometry. This skill enforces a workflow that avoids both — search first, build with `manifold3d`, validate before slicing.

## Install

```bash
pip install manifold3d trimesh numpy requests

ln -sf /path/to/3d-print-skill ~/.claude/skills/3d-print
```

After installing, Claude Code picks up the skill automatically. Say "3D print a lens cap" or "make a printable bracket" and the workflow starts.

## Workflow

**1. Search for real specs**
```bash
python3 scripts/search_specs.py "Canon EF 40mm f2.8 outer diameter"
```
Results are cached to `specs_cache.json` for 30 days.

**2. Generate the model**
```bash
python3 scripts/generate_model.py \
  --outer-diameter 67.5 \
  --inner-diameter 58.0 \
  --height 8.0 \
  --name lens_ring \
  --output output/
```
Outputs `lens_ring.3mf` (primary) and `lens_ring.stl` (fallback).

**3. Validate**
```bash
python3 scripts/validate_mesh.py output/lens_ring.stl
```
Checks: watertight, consistent normals, positive volume, no degenerate faces, no duplicates, reasonable size.

**4. Slice**
Import the `.3mf` into Bambu Studio / PrusaSlicer / Cura. Expected: 0 errors.

## Presets

```bash
python3 scripts/generate_model.py --preset cube    # 20mm calibration cube
python3 scripts/generate_model.py --preset tube    # hollow cylinder
python3 scripts/generate_model.py --preset bracket # box with through-hole
```

## Why manifold3d

`numpy-stl` and raw STL boolean operations don't guarantee watertight output. `manifold3d` does — mathematically. This eliminates the "244 non-manifold edges" class of errors in Bambu Studio.

## Reference files

| File | Contents |
|------|----------|
| `references/formats.md` | STL vs 3MF vs STEP |
| `references/tolerances.md` | FDM accuracy, shrinkage, fit clearances |
| `references/design-rules.md` | Manifold rules, wall thickness, overhang limits |

Key tolerances for FDM (0.4mm nozzle, PLA/PETG):
- Holes: add +0.1–0.2mm radius compensation
- Press fit: reduce mating hole by 0.1–0.3mm
- Sliding fit: add +0.2mm clearance per side
- Max overhang without supports: 45° (PETG), 50° (PLA)
- Min wall: 1.2mm (3 perimeters)

## Calibration

Print `assets/calibration_cube.scad` first. Measure with calipers, calculate your printer's actual hole compensation, update `references/tolerances.md` with real values.

## Dependencies

```
manifold3d   — guaranteed manifold boolean operations
trimesh      — mesh validation and repair
numpy        — geometry math
requests     — spec search
```

## License

MIT
